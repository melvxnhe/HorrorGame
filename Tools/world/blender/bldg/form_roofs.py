"""form_roofs.py - the shape of roofs over plans that are more than one rectangle: several roof bodies become one skin with hips, valleys, hip-and-gable ends, lower
roofs that wrap a corner and die against the wall of the upper floor. forms.py says which bodies a house has.

A Body stands on a rectangle of the plan. Each side of it is one of
    ("eave", pitch, overhang)         a slope that falls to this side; it passes through the wall line at plate height z
    ("verge", overhang)               a gable end, or the upper edge of a single slope
    ("wall",)                         the roof ends there against something
and its height at a point is the lowest of its slopes. Where bodies overlap the higher one is seen, so valleys and dormers come by themselves; `blocks` are
rectangles of the plan where the walls of the floor above stand: no roof there, flashing round them.

skin(bodies, blocks) -> faces (one per slope, as convex pieces) and lines (eave, verge, ridge, hip, valley, wall, top). draw(...) gives them tiles, eaves, gutters.
"""
import math

from .core import CTX, M, MB, Z, add, cross, dmb, dot, mul, norm, pipe4, slots, sub, tube
from .roofs import COURSE, ROOF_STYLE, eave_lips, ridge_stack, roll

M("IW_Bldg_Flashing", (0.42, 0.42, 0.42), None, None, 0.35, 0.2, finish="steel_paint", note="folded sheet: roof against wall, valleys, drip strips")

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
                f.polys = [p for p in f.polys if area(p) > 1e-5]
                if f.polys:
                    faces.append(f)
    return faces, outline(faces, blocks)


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


# ---------------------------------------------------------------------------------------------- drawing            # stand-in until P3 (his engine draws the same skin)
class Look:
    """How a roof is made: mat, style (jtile slate metal), fascia, soffit, pipe, layers of the ridge, size of the end tiles, gutter radius, thickness."""

    def __init__(self, mat, fascia="IW_Bldg_Fascia", pipe="IW_Bldg_PipeGrey", soffit="IW_Bldg_Soffit", layers=3, oni=0.6, gutter=0.055, fh=None):
        self.mat, self.fascia, self.pipe, self.soffit, self.layers, self.oni, self.gutter = mat, fascia, pipe, soffit, layers, oni, gutter
        self.style = ROOF_STYLE.get(mat, "metal")
        self.t = {"jtile": 0.075, "slate": 0.045}.get(self.style, 0.05)
        self.h = COURSE.get(self.style, (0, 0.0))[1]
        self.fi = {"jtile": 0.05, "slate": 0.02}.get(self.style, 0.015)
        self.fh = fh or 0.18

    def drop(self, pitch):
        """From the roof plane at the eave line down to the soffit."""
        return self.fh


def soffit_z(body, side, look):
    s = body.spec[side]
    return body.z - s[1] * s[2] - look.fh


def draw(mb, bodies, blocks, look, gutters=True, gables=None):
    """Tiles, undersides, eaves, verges, ridges of one group of bodies. Returns (faces, lines). gables: (material) for the inner gable walls of the bodies."""
    faces, lines = skin(bodies, blocks)
    det = dmb(mb)
    for f in faces:
        cover(mb, f, look, lines)
        under(mb, f, look)
    ends = corner_ends(lines)
    for l in lines:
        if l.kind == "eave":
            eave(mb, det, l, look, ends, gutters)
        elif l.kind in ("verge", "top"):
            verge(mb, det, l, look)
        elif l.kind in ("ridge", "hip"):
            cap(mb, l, look, lines)
        elif l.kind in ("valley", "fold"):
            valley(mb, l, look)
        elif l.kind == "wall":
            flash(det, l, look)
    for b in bodies:
        for side, mat in b.inner:
            inner_gable(mb, b, side, [o for o in bodies if o is not b], mat)
    return faces, lines


def cover(mb, f, look, lines):
    """Courses over the pieces of a slope; all pieces of one slope share their rows."""
    c, h = COURSE.get(look.style, (99.0, 0.0))
    cw = c * f.cos
    val = [l for l in lines if l.kind == "valley" and (l.face is f or l.other is f)]
    for poly in f.polys:
        for l in val:                                       # tiles stop short of the valley sheet
            dx, dy = l.b[0] - l.a[0], l.b[1] - l.a[1]; n = math.hypot(dx, dy)
            a, b = -dy / n, dx / n
            if l.other is f:
                a, b = -a, -b
            poly = half(poly, a, b, -(a * l.a[0] + b * l.a[1]) - 0.06) if edge_on(poly, l) else poly
        if area(poly) < 1e-4:
            continue
        q = [f.uw(p) for p in poly]
        lo, hi = min(p[1] for p in q), max(p[1] for p in q)
        k = max(0, int((lo + f.over) / cw - 1e-6))
        while k * cw - f.over < hi - 1e-5:
            w0, w1 = k * cw - f.over, min(hi, (k + 1) * cw - f.over)
            cp = half(half(q, 0, 1, -w0), 0, -1, w1)
            if area(cp) > 1e-6:
                def up(w): return h * (1.0 - (w - w0) / cw) if h else 0.0
                mb.poly_n([f.P(u, w, up(w)) for u, w in cp], f.n, look.mat, [(u, (w + f.over) / f.cos) for u, w in cp])
                if h:
                    low = sorted(u for u, w in cp if abs(w - w0) < 1e-6)
                    if len(low) > 1 and low[-1] - low[0] > 1e-3:
                        v = (w0 + f.over) / f.cos
                        mb.poly_n([f.P(low[0], w0), f.P(low[-1], w0), f.P(low[-1], w0, h), f.P(low[0], w0, h)], mul(f.s, -1), look.mat,
                                  [(low[0], v - 0.03), (low[-1], v - 0.03), (low[-1], v), (low[0], v)])
            k += 1


def edge_on(poly, l):
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if all(abs((c[0] - l.a[0]) * (l.b[1] - l.a[1]) - (c[1] - l.a[1]) * (l.b[0] - l.a[0])) / max(1e-9, l.L()) < 1e-4 for c in (a, b)) and \
           math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-3:
            return True
    return False


def under(mb, f, look):
    """What is seen from below: the slab outside the walls; over an eave the level soffit hides it, so only the parts past a gable wall."""
    b = f.body
    for poly in f.polys:
        for side in ("F", "B", "L", "R"):
            if side == f.side or b.spec[side][0] != "verge" or b.over[side] < 0.02:
                continue
            nx, ny = SIDES[side]
            at = {"F": b.y0, "B": b.y1, "L": b.x0, "R": b.x1}[side]
            strip = half(poly, nx, ny, -(nx + ny) * at)
            if area(strip) > 1e-5:
                mb.poly_n([(p[0], p[1], f.H(*p) - look.t) for p in strip], (0, 0, -1), look.soffit)


def corner_ends(lines):
    """What the ends of the eave runs meet: {(x, y): number of eave runs} rounded to centimetres."""
    out = {}
    for l in lines:
        if l.kind == "eave":
            for p in (l.a, l.b):
                k = (round(p[0], 2), round(p[1], 2)); out[k] = out.get(k, 0) + 1
    return out


def turn(l, end, lines_ends, look):
    """+1 hip corner, -1 inner corner, 0 straight end at the start (end = 0) or finish of an eave run, judged by how the face runs on above it."""
    f = l.face; p = l.a if end == 0 else l.b
    if lines_ends.get((round(p[0], 2), round(p[1], 2)), 0) < 2:
        return 0
    u, w = f.uw(p)
    e = 0.02
    s = 1 if end == 0 else -1
    if any(inside(q, *f.xy(u - s * e * 0.5, w + e)) for q in f.polys):
        return -1
    return 1


def eave(mb, det, l, look, ends, gutters):
    f = l.face; o = f.over
    u0, u1 = f.uw(l.a)[0], f.uw(l.b)[0]
    if u1 - u0 < 0.05:
        return
    we = f.uw(l.a)[1]                       # -over
    ze = f.z + f.pitch * we
    b = f.body
    # edge of the slab under the first course
    mb.poly_n([f.D(u0, we, -look.t), f.D(u1, we, -look.t), f.D(u1, we), f.D(u0, we)], (-f.g[0], -f.g[1], 0.0), look.mat)
    zs, fi = ze - look.fh, look.fi
    if o < 0.10:                            # hardly any eave: a trim strip on the wall
        fi = 0.006
    # board behind the tile edge, then the level soffit back to the wall; both cut out of the face itself, so mitres and inner corners are right
    for a, c in clipped_spans(f, we + fi, u0, u1):
        pts = [f.xy(a, we + fi), f.xy(c, we + fi)]
        mb.poly_n([(*pts[0], zs), (*pts[1], zs), (*pts[1], ze - look.t * 0.5), (*pts[0], ze - look.t * 0.5)], (-f.g[0], -f.g[1], 0.0), look.fascia)
        mb.poly_n([(*pts[0], ze - look.t * 0.6), (*pts[1], ze - look.t * 0.6), (*f.xy(c, we), ze - look.t), (*f.xy(a, we), ze - look.t)], (0, 0, -1), look.mat)
    cuts = []
    for side in ("F", "B", "L", "R"):       # the box of the eave ends 90 mm past a gable wall
        if side != f.side and b.spec[side][0] == "verge" and b.over[side] > 0.12:
            cuts.append((side, {"F": b.y0, "B": b.y1, "L": b.x0, "R": b.x1}[side], 0.09))
    for poly in f.polys:
        q = half(half([f.uw(p) for p in poly], 0, 1, -(we + fi)), 0, -1, 0.0)
        if area(q) < 1e-5:
            continue
        s = [f.xy(*p) for p in q]
        for side, at, past in cuts:
            nx, ny = SIDES[side]
            s = half(s, -nx, -ny, (nx + ny) * at + past)
        if area(s) > 1e-5:
            uv = [f.uw(p) for p in s]
            mb.poly_n([(*p, zs) for p in s], (0, 0, -1), look.soffit, [(a, c) for a, c in uv])
    for side, at, past in cuts:             # its closed end
        nx, ny = SIDES[side]
        line = at + past * (nx + ny)
        x, y = (line, f.o[1]) if nx else (f.o[0], line)
        u = f.uw((x, y))[0]
        if u0 - 1e-3 <= u <= u1 + 1e-3 and height([b], *f.xy(u, 0.0)) is not None:
            mb.poly_n([(*f.xy(u, we + fi), zs), (*f.xy(u, 0.0), zs), f.D(u, 0.0, -look.t), f.D(u, we + fi, -look.t)], (nx, ny, 0.0), look.soffit)
    if o > 0.3:                             # vent strip
        w = -0.09
        for a, c in clipped_spans(f, w, u0, u1):
            a, c = a + 0.35, c - 0.35
            if c - a > 0.4:
                mb.poly_n([(*f.xy(a, w), zs - 0.002), (*f.xy(c, w), zs - 0.002), (*f.xy(c, w + 0.03), zs - 0.002), (*f.xy(a, w + 0.03), zs - 0.002)], (0, 0, -1), "IW_Bldg_SteelDark")
    if look.style == "jtile":
        eave_lips(det, [f.D(u0, we), f.D(u1, we), f.D(u1, we + 1.0), f.D(u0, we + 1.0)], look.mat)
    if gutters and u1 - u0 > 0.5:
        gutter(det, l, look, ends, we, ze, u0, u1)


def clipped_spans(f, w, u0, u1):
    return [(max(a, u0 - 2.0), min(c, u1 + 2.0)) for a, c in f.spans(w) if c > u0 - 0.05 and a < u1 + 0.05 and min(c, u1 + 2.0) - max(a, u0 - 2.0) > 0.02]


def gutter(det, l, look, ends, we, ze, u0, u1):
    f = l.face; r = look.gutter
    wg = we - 0.012
    zg = ze - min(look.t, 0.1) - 0.032 - 0.003 * (f.side in "LR")       # crossing runs lie 3 mm apart
    e0, e1 = turn(l, 0, ends, look), turn(l, 1, ends, look)
    g0, g1 = u0 - e0 * (0.012 + r), u1 + e1 * (0.012 + r)
    def G(u, d, z): return (*f.xy(u, wg - d), z)
    tube(det, [G(g0, 0, zg), G(g1, 0, zg)], r, look.pipe, sides=5, half=True)
    pipe4(det, G(g0, r + 0.005, zg + 0.004), G(g1, r + 0.005, zg + 0.004), 0.013, look.pipe)
    for u, k, s in ((g0, e0, -1), (g1, e1, 1)):
        if k == 0:
            det.poly_n([G(u, r * math.cos(math.pi * i / 4), zg - r * math.sin(math.pi * i / 4)) for i in range(5)], (f.e[0] * s, f.e[1] * s, 0.0), look.pipe)
    for x in slots(u1 - u0, 0.25, 0.62):
        pipe4(det, G(u0 + x, r + 0.012, zg - 0.002), (*f.xy(u0 + x, we + look.fi), zg - 0.002), 0.011, look.pipe)


def verge(mb, det, l, look):
    """Free edge up a slope: edge of the slab, barge board, roll tiles; the upper edge of a single slope the same way."""
    f = l.face
    a, b = (l.a, l.b) if l.za() <= l.zb() else (l.b, l.a)
    d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d)
    if L < 0.03:
        return
    n = ((l.b[1] - l.a[1]) / l.L(), -(l.b[0] - l.a[0]) / l.L(), 0.0)                                    # outward
    pa, pb = (*a, f.H(*a)), (*b, f.H(*b))
    t = look.t
    mb.poly_n([add(pa, (0, 0, -t)), add(pb, (0, 0, -t)), add(pb, (0, 0, look.h * 0.5)), add(pa, (0, 0, look.h * 0.5))], n, look.mat)
    dn = norm(sub(pb, pa))
    if look.style == "jtile":
        q0, q1 = sub(pa, mul(n, 0.07)), sub(pb, mul(n, 0.07))
        roll(det, add(q0, (0, 0, look.h)), add(q1, (0, 0, look.h * 0.6)), 0.07, f.n, look.mat, segs=4, cap0=True)
    top, bh = t * 0.35, 0.17 if look.style != "metal" else 0.15                                         # barge board 4 mm proud, 5 mm past the eave line
    A0, A1 = add(add(pa, mul(n, 0.004)), add(mul(dn, -0.005), (0, 0, -top))), add(add(pb, mul(n, 0.004)), (0, 0, -top))
    inn = mul(n, -0.030)
    B0, B1 = add(A0, (0, 0, -bh)), add(A1, (0, 0, -bh))
    mb.poly_n([A0, A1, B1, B0], n, look.fascia)
    mb.poly_n([add(A0, inn), add(A1, inn), add(B1, inn), add(B0, inn)], mul(n, -1), look.fascia)
    mb.poly_n([B0, B1, add(B1, inn), add(B0, inn)], (0, 0, -1), look.fascia)
    mb.poly_n([A0, B0, add(B0, inn), add(A0, inn)], mul(dn, -1), look.fascia)


def cap(mb, l, look, lines):
    """Ridge or hip."""
    a, b = (l.a, l.b) if l.za() <= l.zb() else (l.b, l.a)
    f = l.face
    pa, pb = (*a, f.H(*a) + look.h), (*b, f.H(*b) + look.h)
    if l.L() < 0.12:
        return
    def free(p):                            # the end of a ridge at a gable, the foot of a hip at an eave corner
        return any(k.kind in ("verge", "eave", "top") and min(math.hypot(k.a[0] - p[0], k.a[1] - p[1]), math.hypot(k.b[0] - p[0], k.b[1] - p[1])) < 0.02 for k in lines)
    if look.style == "jtile":
        if l.kind == "ridge":
            ridge_stack(mb, pa, pb, look.mat, "jtile", layers=look.layers, oni_a=look.oni if free(a) else look.oni * 0.75, oni_b=look.oni if free(b) else look.oni * 0.75)
        else:
            ridge_stack(mb, pa, pb, look.mat, "jtile", layers=2, w0=0.22, oni_a=look.oni * 0.62 if free(a) else 0.0, sink=0.04)
    else:
        ridge_stack(mb, pa, pb, look.mat, look.style)


def valley(mb, l, look):
    """Channel of folded sheet under the cut tiles."""
    a, b = (l.a, l.b) if l.za() <= l.zb() else (l.b, l.a)
    d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d)
    if L < 0.05:
        return
    s = (-d[1] / L, d[0] / L)
    for f in (l.face, l.other):
        sg = 1 if any(inside(p, (a[0] + b[0]) / 2 + s[0] * 0.01, (a[1] + b[1]) / 2 + s[1] * 0.01, 1e-4) for p in f.polys) else -1
        q = [a, b, (b[0] + s[0] * sg * 0.16, b[1] + s[1] * sg * 0.16), (a[0] + s[0] * sg * 0.16, a[1] + s[1] * sg * 0.16)]
        mb.poly_n([(p[0], p[1], f.H(*p) - 0.004) for p in q], Z, "IW_Bldg_Flashing")
        w = [(a[0] + s[0] * sg * 0.06, a[1] + s[1] * sg * 0.06), (b[0] + s[0] * sg * 0.06, b[1] + s[1] * sg * 0.06)]        # cut edge of the tiles
        mb.poly_n([(*w[0], f.H(*w[0]) - 0.004), (*w[1], f.H(*w[1]) - 0.004), (*w[1], f.H(*w[1]) + look.h), (*w[0], f.H(*w[0]) + look.h)], (-s[0] * sg, -s[1] * sg, 0), look.mat)


def flash(det, l, look):
    """Folded sheet where a roof meets a wall: 100 mm up the wall, 90 mm over the tiles."""
    f = l.face
    a, b = l.a, l.b; L = l.L()
    if L < 0.05:
        return
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); n = (d[1], -d[0])           # n: to the wall
    a, b = (a[0] + d[0] * 0.012, a[1] + d[1] * 0.012), (b[0] - d[0] * 0.012, b[1] - d[1] * 0.012)
    def Q(p, back, dz): return (p[0] - n[0] * back, p[1] - n[1] * back, f.H(p[0] - n[0] * back, p[1] - n[1] * back) + dz)
    h = look.h * 0.9 + 0.012
    nn = (-n[0], -n[1], 0.0)
    det.poly_n([Q(a, 0.012, -0.03), Q(b, 0.012, -0.03), (*Q(b, 0.012, 0)[:2], f.H(*b) + 0.115), (*Q(a, 0.012, 0)[:2], f.H(*a) + 0.115)], nn, "IW_Bldg_Flashing")
    det.poly_n([(*Q(a, 0.012, 0)[:2], f.H(*a) + 0.115), (*Q(b, 0.012, 0)[:2], f.H(*b) + 0.115), (*b, f.H(*b) + 0.125), (*a, f.H(*a) + 0.125)], Z, "IW_Bldg_Flashing")
    det.poly_n([Q(a, 0.0, h), Q(b, 0.0, h), Q(b, 0.10, h), Q(a, 0.10, h)], Z, "IW_Bldg_Flashing")
    det.poly_n([Q(a, 0.10, h), Q(b, 0.10, h), Q(b, 0.10, 0.0), Q(a, 0.10, 0.0)], nn, "IW_Bldg_Flashing")


def inner_gable(mb, b, side, others, mat):
    """Wall under the gable end of a body that stands on other roofs (hip-and-gable end, clerestory): from the roof below up to its own slopes."""
    p, q = {"F": ((b.x0, b.y0), (b.x1, b.y0)), "R": ((b.x1, b.y0), (b.x1, b.y1)), "B": ((b.x1, b.y1), (b.x0, b.y1)), "L": ((b.x0, b.y1), (b.x0, b.y0))}[side]
    own, low = profile([b], p, q), profile(others, p, q) if others else []
    L = math.hypot(q[0] - p[0], q[1] - p[1]); d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0], 0.0)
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
