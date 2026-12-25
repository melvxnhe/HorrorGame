"""shell_parts.py - parts both station shells use: walls with an inside and an outside, the platform roof, the shell of a street stair, dados on slopes, downlights, downpipes."""
import math

import numpy as np

from shell_kit import CANOPY, CEIL, DECK, GROUND, PLAZA, PTOP, SLAB, TOP, UP, WALL_T, Batch, Face, V, gable_roof, lean_roof, letters, lit_uv, pane, reveal, sash, sill, unit, wall, window  # noqa: F401


# ------------------------------------------------------------------------------------------------ walls of the upper floor
class Hall:
    """What the walls of a hall are made of."""

    def __init__(self, outside, inside, y0=SLAB, y1=TOP, frame="t.black", reveal="t.black", skirt="t.steel", skirt_h=0.15, depth=0.17):
        self.outside, self.inside, self.y0, self.y1, self.frame, self.reveal, self.skirt, self.skirt_h, self.depth = outside, inside, y0, y1, frame, reveal, skirt, skirt_h, depth


def hall_wall(b, glass, H, axis, face_in, a0, a1, side, holes=(), doors=(), inside=None, outside=None, bars=(1, 1), frame=0.045, corner=(True, True)):
    """A wall of a hall. axis "x": runs along x and stands at z = face_in (its inner face); side: +1 / -1 = where the hall lies on the other axis. Its outer face is WALL_T
    away from the hall. holes: windows (a0, a1, y0, y1); doors: open or filled from elsewhere, down to the slab. inside / outside: (a0, a1) where that face is seen."""
    N = V(0, 0, side) if axis == "x" else V(side, 0, 0); at = lambda a, p: V(a, 0, p) if axis == "x" else V(p, 0, a); I = Face(at(0, face_in), N); O = Face(at(0, face_in - side * WALL_T), -N)
    ua = lambda F, a: float(at(a, 0) @ F.U)                          # coordinate along the wall -> u of that face
    def conv(F, h):
        p, q = ua(F, h[0]), ua(F, h[1]); return (min(p, q), max(p, q), h[2], h[3])
    i0, i1 = inside or (a0, a1); o0, o1 = outside or (a0, a1); hi = [conv(I, h) for h in holes]; ho = [conv(O, h) for h in holes]; di = [conv(I, h) for h in doors]; do = [conv(O, h) for h in doors]
    r = conv(I, (i0, i1, 0, 0)); wall(b, I, r[0], r[1], DECK, CEIL, [h for h in hi + di if h[1] > r[0] and h[0] < r[1]], H.inside); s = conv(O, (o0, o1, 0, 0)); wall(b, O, s[0], s[1], H.y0, H.y1, [h for h in ho + do if h[1] > s[0] and h[0] < s[1]], H.outside)
    # skirting, broken at the doors and where glass goes down to the floor
    if H.skirt:
        low = sorted((h[0], h[1]) for h in hi + di if h[2] < DECK + H.skirt_h); u = r[0]
        for p, q in low + [(r[1], r[1])]:
            if min(p, r[1]) > u + 0.02:
                e = min(p, r[1]); b.quad(I.at(u, DECK, 0.012), I.at(u, DECK + H.skirt_h, 0.012), I.at(e, DECK + H.skirt_h, 0.012), I.at(e, DECK, 0.012), N, H.skirt); b.quad(I.at(u, DECK + H.skirt_h, 0.012), I.at(e, DECK + H.skirt_h, 0.012), I.at(e, DECK + H.skirt_h, 0), I.at(u, DECK + H.skirt_h, 0), UP, H.skirt)
            u = max(u, q)
    for h, g in zip(hi, ho):
        floor = h[2] <= DECK + 0.01; reveal(b, I, h, 0, -WALL_T, H.reveal, "lrt" if floor else "lrtb"); sash(b, I, h, -H.depth + 0.02, *bars, frame, H.frame)
        pane(glass, I, h, -H.depth, "Glass", both=True)
        if not floor:
            sill(b, O, g, 0.04)
    return I, O


def row(a0, a1, pitch, w, y0, y1, skip=()):
    """Upright windows in an even row, as many as fit into every free stretch of the wall."""
    out = []; edges = [a0] + [q for s in sorted(skip) for q in s] + [a1]
    for p, q in zip(edges[::2], edges[1::2]):
        n = int((q - p - 0.5) / pitch); m = (p + q) / 2; out += [(m + (i - (n - 1) / 2) * pitch - w / 2, m + (i - (n - 1) / 2) * pitch + w / 2, y0, y1) for i in range(n)]
    return out


def corner_guard(b, x, z, sx, sz, y0=DECK, h=1.2, w=0.05):
    """Stainless angle on a corner that points towards (sx, sz)."""
    d = 0.006; b.quad(V(x + sx * d, y0, z + sz * d), V(x + sx * d, y0 + h, z + sz * d), V(x + sx * d, y0 + h, z - sz * w), V(x + sx * d, y0, z - sz * w), V(sx, 0, 0), "t.steel"); b.quad(V(x + sx * d, y0, z + sz * d), V(x + sx * d, y0 + h, z + sz * d), V(x - sx * w, y0 + h, z + sz * d), V(x - sx * w, y0, z + sz * d), V(0, 0, sz), "t.steel")


def block(b, lo, hi, mat, faces="xXzZ", skirt="t.steel", guards=()):
    """A closed piece of the hall (office, partition) between floor and ceiling."""
    b.box(V(lo[0], DECK, lo[1]), V(hi[0], CEIL, hi[1]), mat, faces)
    for f in faces:
        n = {"x": V(-1, 0, 0), "X": V(1, 0, 0), "z": V(0, 0, -1), "Z": V(0, 0, 1)}[f]; p = {"x": (V(lo[0], 0, lo[1]), V(lo[0], 0, hi[1])), "X": (V(hi[0], 0, lo[1]), V(hi[0], 0, hi[1])), "z": (V(lo[0], 0, lo[1]), V(hi[0], 0, lo[1])), "Z": (V(lo[0], 0, hi[1]), V(hi[0], 0, hi[1]))}[f]
        if skirt and np.linalg.norm(p[1] - p[0]) > 0.15:
            q = [k + n * 0.012 for k in p]; b.quad(q[0] + UP * DECK, q[0] + UP * (DECK + 0.15), q[1] + UP * (DECK + 0.15), q[1] + UP * DECK, n, skirt)
    for x, z, sx, sz in guards:
        corner_guard(b, x, z, sx, sz)


def downlight(b, x, z, y=CEIL, on=True, r=0.095):
    b.disc(V(x, y - 0.006, z), r, -UP, lit_uv("down" if on else "downoff"))


def bulkhead(b, lo, hi, mat="t.ivory", under="t.ivory"):
    """Wide beam over the gates: closed box below the ceiling."""
    b.box(V(*lo), V(*hi), mat, "xX"); b.box(V(*lo), V(*hi), under, "y"); b.box(V(*lo), V(*hi), mat, "zZ")


def downpipe(b, pts, r=0.045, mat="t.pipe", hooks=True, n=None):
    """White pipe with a clip every 2.6 m on its upright parts."""
    b.tube(pts, r, mat, 5)
    if hooks:
        for p, q in zip(pts, pts[1:]):
            if abs(p[1] - q[1]) > 1.2 and abs(p[0] - q[0]) + abs(p[2] - q[2]) < 0.01:
                for y in np.arange(min(p[1], q[1]) + 0.5, max(p[1], q[1]) - 0.2, 2.6):
                    b.box(V(p[0] - r - 0.008, y, p[2] - r - 0.008), V(p[0] + r + 0.008, y + 0.03, p[2] + r + 0.008), "t.steel", "xXzZ")


# ------------------------------------------------------------------------------------------------ slopes
class Slope:
    """A stair as the walls beside it see it: top edge at `top`, going down along `d` (unit) over `run`, dropping `drop`, with a landing in the middle."""

    def __init__(self, top, d, run, drop, landing):
        self.top, self.d, self.run, self.drop, self.landing = np.asarray(top, float), np.asarray(d, float), run, drop, landing; self.fr = (run - landing) / 2

    def line(self):
        """Nosing line: [(a, y)] """
        y = self.top[1]; return [(0.0, y), (self.fr, y - self.drop / 2), (self.fr + self.landing, y - self.drop / 2), (self.run, y - self.drop)]

    def at(self, a, y, s):
        q = self.top + self.d * a; side = np.cross(UP, self.d); q = q + side * s; q[1] = y; return q


def slope_dado(b, S, s, n, lift0=-0.40, h=1.0, mat="t.dado", rail="t.steel", d=0.015):
    """Dark band along a stair wall: from below the steps to h over the nosings, with a steel cap and the wall brackets of the handrail. s: place across the stair (the wall's
    face), n: +1 / -1 = where the stair lies from it."""
    L = S.line(); side = np.cross(UP, S.d) * n; o = side * d
    for (a0, y0), (a1, y1) in zip(L, L[1:]):
        P = [S.at(a0, y0 + lift0, s) + o, S.at(a0, y0 + h, s) + o, S.at(a1, y1 + h, s) + o, S.at(a1, y1 + lift0, s) + o]; b.quad(*P, side, mat); b.quad(P[1], P[2], P[2] - o, P[1] - o, UP, rail); b.quad(P[1], P[2], P[2] - UP * 0.035 + side * 0.004, P[1] - UP * 0.035 + side * 0.004, side, rail)
        for a in np.arange(a0 + 0.45, a1 - 0.1, 1.5):                # brackets: from the wall to the rail that StairSet hangs at 0.07 m and 0.85 m over the nosings
            y = float(np.interp(a, [q[0] for q in L], [q[1] for q in L])) + 0.80; q = S.at(a, y, s); b.beam(q + o, q + side * 0.075 + UP * 0.045, 0.018, 0.018, rail, faces="lrb")


def sloped_window(b, F, line, v0, v1, mat, uv=None, w=0.07, posts=4, out=0.02, frame="t.black"):
    """Long slanted window that follows a stair, laid on a wall: line = [(u, y of the nosing) x 2]; v0, v1 over the nosings."""
    (ua, ya), (ub, yb) = line; P = lambda t, v, d: F.at(ua + (ub - ua) * t, ya + (yb - ya) * t + v, d); u = [(0, 0), (0, 1), (1, 1), (1, 0)] if uv is None else [(uv[0], uv[1]), (uv[0], uv[3]), (uv[2], uv[3]), (uv[2], uv[1])]
    b.quad(P(0, v0, out * 0.4), P(0, v1, out * 0.4), P(1, v1, out * 0.4), P(1, v0, out * 0.4), F.N, mat, uv=u if uv else None); L = abs(ub - ua)
    for a, c in ((v0 - w, v0), (v1, v1 + w)):
        b.quad(P(0, a, out), P(0, c, out), P(1, c, out), P(1, a, out), F.N, frame)
    b.quad(P(0, v1 + w, out), P(1, v1 + w, out), P(1, v1 + w, 0), P(0, v1 + w, 0), UP, frame)
    for i in range(posts + 1):
        t = i / posts; g = w / 2 / L; t0, t1 = (0 - 2 * g, 0) if i == 0 else (1, 1 + 2 * g) if i == posts else (t - g, t + g); b.quad(P(t0, v0 - w, out), P(t0, v1 + w, out), P(t1, v1 + w, out), P(t1, v0 - w, out), F.N, frame)


# ------------------------------------------------------------------------------------------------ platform roof
def _spans(x0, x1, holes):
    """Pieces of x0..x1 between holes [(a, b)]."""
    out = []; x = x0
    for a, c in sorted(holes):
        if a > x:
            out.append((x, min(a, x1)))
        x = max(x, c)
    if x < x1:
        out.append((x, x1))
    return out


BAND = {"clean": 0, "rusty": 1, "rib": 2, "ribrust": 3, "columnI": 4, "columnH": 5, "columnH2": 6, "plate": 7}


def deck_uv(band, u, w0, w1):
    """Lower half of T_ShellTrim: 4 m along (repeats) x eight bands across, counted from below; w 0..1 across a band. For a quad (u0 w0, u0 w1, u1 w1, u1 w0)."""
    v = lambda w: (BAND[band] + 0.04 + 0.92 * w) / 8; return [(u[0] / 4, v(w0)), (u[0] / 4, v(w1)), (u[1] / 4, v(w1)), (u[1] / 4, v(w0))]


def platform_roof(b, x0, x1, z0, z1, mid, holes, columns, beams, rust, band="columnI", pitch=0.6, high=0.15, beam_gap=0.3, pipes=(), top=CANOPY):
    """Folded-plate roof of a platform on one row of columns: ribs across the platform, purlins along it, tapered arms, a centre beam, gutter and fascia at both edges.
    holes: [(x0, x1, z0, z1)] over the stairs. rust: which beams show much rust, 0..1. Its lowest plane is `top`, where the C# code hangs the tubes."""
    y = top; rng = np.random.default_rng(11); W = z1 - z0; rz = lambda a, c, i: rust > 0 and rng.random() < rust
    # ---- the folded plate: ribs across the platform (z), two faces per rib; the flats of the real profile are drawn in the picture (the third band)
    def plate(a, c, za, zb):
        n = max(1, round((c - a) / pitch)); p = (c - a) / n
        for i in range(n):
            x = a + i * p; q = [(x, y), (x + 0.5 * p, y + high), (x + p, y)]; r = rz(x, c, i); s = rng.uniform(0, 4)
            for (xa, ya), (xb, yb) in zip(q, q[1:]):
                w = ((xa - x) / p, (xb - x) / p); b.quad(V(xa, ya, za), V(xb, yb, za), V(xb, yb, zb), V(xa, ya, zb), V(yb - ya, -(xb - xa), 0), "ShellDeck", uv=deck_uv("ribrust" if r else "rib", (za + s, zb + s), *w))
    xs = sorted({x0, x1} | {q for h in holes for q in h[:2]})
    for a, c in zip(xs, xs[1:]):
        h = next((h for h in holes if h[0] < (a + c) / 2 < h[1]), None)
        for za, zb in ([(z0, h[2]), (h[3], z1)] if h else [(z0, z1)]):
            if zb - za > 0.05:
                plate(a, c, za, zb); b.quad(V(a, y + 0.2, za), V(c, y + 0.2, za), V(c, y + 0.2, zb), V(a, y + 0.2, zb), UP, "t.zinc")
        if h:                                                       # rim round the hole
            for z, n in ((h[2], 1), (h[3], -1)):
                b.quad(V(a, y - 0.10, z), V(a, y + 0.2, z), V(c, y + 0.2, z), V(c, y - 0.10, z), V(0, 0, n), "t.cream"); b.quad(V(a, y - 0.10, z), V(c, y - 0.10, z), V(c, y - 0.10, z - n * 0.12), V(a, y - 0.10, z - n * 0.12), -UP, "t.cream"); b.quad(V(a, y - 0.10, z - n * 0.12), V(a, y + 0.02, z - n * 0.12), V(c, y + 0.02, z - n * 0.12), V(c, y - 0.10, z - n * 0.12), V(0, 0, -n), "t.cream")
            for x, n in ((h[0], 1), (h[1], -1)):
                b.quad(V(x, y - 0.10, h[2]), V(x, y + 0.2, h[2]), V(x, y + 0.2, h[3]), V(x, y - 0.10, h[3]), V(n, 0, 0), "t.cream"); b.quad(V(x, y - 0.10, h[2]), V(x, y - 0.10, h[3]), V(x - n * 0.12, y - 0.10, h[3]), V(x - n * 0.12, y - 0.10, h[2]), -UP, "t.cream"); b.quad(V(x - n * 0.12, y - 0.10, h[2]), V(x - n * 0.12, y + 0.02, h[2]), V(x - n * 0.12, y + 0.02, h[3]), V(x - n * 0.12, y - 0.10, h[3]), V(-n, 0, 0), "t.cream")
    # ---- edges: gutter channel along both sides (outer face, bottom, inner lip), end fascias
    for z, n in ((z0, -1), (z1, 1)):
        zo, zi = z + n * 0.06, z - n * 0.10; b.quad(V(x0, y - 0.15, zo), V(x0, y + 0.23, zo), V(x1, y + 0.23, zo), V(x1, y - 0.15, zo), V(0, 0, n), "t.creamrust" if rust > 0.25 else "t.cream"); b.quad(V(x0, y - 0.15, zo), V(x1, y - 0.15, zo), V(x1, y - 0.15, zi), V(x0, y - 0.15, zi), -UP, "t.creamrust" if rust > 0.1 else "t.cream")
        b.quad(V(x0, y - 0.15, zi), V(x0, y + 0.0, zi), V(x1, y + 0.0, zi), V(x1, y - 0.15, zi), V(0, 0, -n), "t.cream"); b.quad(V(x0, y + 0.23, zo), V(x1, y + 0.23, zo), V(x1, y + 0.23, z - n * 0.02), V(x0, y + 0.23, z - n * 0.02), UP, "t.gutter")
    for x, n in ((x0, -1), (x1, 1)):
        b.quad(V(x, y - 0.15, z0 - 0.06), V(x, y + 0.23, z0 - 0.06), V(x, y + 0.23, z1 + 0.06), V(x, y - 0.15, z1 + 0.06), V(n, 0, 0), "t.cream"); b.quad(V(x, y - 0.15, z0), V(x, y + 0.02, z0), V(x, y + 0.02, z1), V(x, y - 0.15, z1), V(-n, 0, 0), "t.cream")
    # ---- centre beam: an I with flanges, broken at the stairs
    for a, c in _spans(x0, x1, [(h[0] - beam_gap, h[1] + beam_gap) for h in holes]):
        t = "t.creamrust" if rust > 0.25 else "t.cream"; yb, yt = y - 0.35, y; f = 0.03
        b.quad(V(a, yb, mid - 0.13), V(c, yb, mid - 0.13), V(c, yb, mid + 0.13), V(a, yb, mid + 0.13), -UP, t)
        for s in (-1, 1):
            b.quad(V(a, yb, mid + s * 0.13), V(c, yb, mid + s * 0.13), V(c, yb + f, mid + s * 0.13), V(a, yb + f, mid + s * 0.13), V(0, 0, s), t); b.quad(V(a, yb + f, mid + s * 0.02), V(a, yt, mid + s * 0.02), V(c, yt, mid + s * 0.02), V(c, yb + f, mid + s * 0.02), V(0, 0, s), "t.cream")
        b.beam(V(a, yb + 0.075, mid + 0.075), V(c, yb + 0.075, mid + 0.075), 0.03, 0.03, "t.steel", faces="rtb")            # conduit in the beam
        for e, n in ((a, -1), (c, 1)):
            b.quad(V(e, yb, mid - 0.13), V(e, yt, mid - 0.13), V(e, yt, mid + 0.13), V(e, yb, mid + 0.13), V(n, 0, 0), "t.cream")
    # ---- purlins along the platform, on the arms
    for z in (z0 + W * 0.12, z1 - W * 0.12):
        for a, c in _spans(x0, x1, [(h[0], h[1]) for h in holes if h[2] - 0.1 < z < h[3] + 0.1]):
            b.quad(V(a, y - 0.10, z - 0.04), V(c, y - 0.10, z - 0.04), V(c, y - 0.10, z + 0.04), V(a, y - 0.10, z + 0.04), -UP, "t.cream")
            for s in (-1, 1):
                b.quad(V(a, y - 0.10, z + s * 0.04), V(a, y + 0.01, z + s * 0.04), V(c, y + 0.01, z + s * 0.04), V(c, y - 0.10, z + s * 0.04), V(0, 0, s), "t.cream")
    # ---- arms: from the centre beam out to the gutters, tapered; the lower flange carries the rust
    for x in beams:
        for s, ze in ((-1, z0 + 0.10), (1, z1 - 0.10)):
            a, c = V(x, 0, mid + s * 0.13), V(x, 0, ze); h0, h1 = y - 0.30, y - 0.13; r = "t.creamrust" if rng.random() < rust * 1.6 else "t.cream"; f = V(0.065, 0, 0)
            b.quad(a - f + UP * h0, c - f + UP * h1, c + f + UP * h1, a + f + UP * h0, V(0, -1, 0), r)
            for n in (-1, 1):
                w = V(0.012 * n, 0, 0); b.quad(a + w + UP * h0, a + w + UP * y, c + w + UP * y, c + w + UP * h1, V(n, 0, 0), r)
    # ---- columns: box section 0.32, blue foot, ring, concrete block; plates at the head
    for k, x in enumerate(columns):
        column(b, x, mid, PTOP, y - 0.35, band if k % 2 == 0 or band != "columnH" else "columnH2")
        if k in pipes:                                               # rain pipe: from the gutter along the arm, down the column
            s = 1 if k % 2 else -1; ze = z1 if s > 0 else z0; px = x + 0.21; downpipe(b, [V(px, y - 0.12, ze - s * 0.15), V(px, y - 0.30, ze - s * 0.32), V(px, y - 0.40, mid + s * 0.32), V(px, y - 0.68, mid + s * 0.10), V(px, PTOP + 2.35, mid + s * 0.10), V(x + 0.1, PTOP + 2.2, mid + s * 0.10)], 0.04)      # into the column over head height: its collider is the column alone


def column(b, x, z, y0, y1, band="columnI", w=0.16, block=True, head=True):
    """Box column out of one picture (painted steel: rubbed foot, ring, rust at the plates), a concrete block under it, the bolted plate and two gussets at its head."""
    lo = y0 + (0.10 if block else 0.0); bw = w + 0.05; r = abs(x * 0.37 + z) % 1
    if block:
        b.box(V(x - bw, y0, z - bw), V(x + bw, y0 + 0.10, z + bw), "t.concrete", "xXzZY")
    for k, (n, s) in enumerate(((V(1, 0, 0), V(0, 0, 1)), (V(-1, 0, 0), V(0, 0, 1)), (V(0, 0, 1), V(1, 0, 0)), (V(0, 0, -1), V(1, 0, 0)))):
        c = V(x, 0, z) + n * w; P = [c - s * w + UP * lo, c + s * w + UP * lo, c + s * w + UP * y1, c - s * w + UP * y1]; f = (k + int(r * 4)) % 4; a, e = (0.5, 1.0) if f % 2 else (0.0, 0.5); a, e = (e, a) if f > 1 else (a, e); uv = deck_uv(band, (lo - y0, y1 - y0), a, e); b.quad(*P, n, "ShellDeck", uv=[uv[0], uv[1], uv[2], uv[3]])
    if head:
        for s in (-1, 1):
            for n in (-1, 1):
                b.face([V(x + s * w, y1 - 0.26, z + n * 0.012), V(x + s * (w + 0.24), y1, z + n * 0.012), V(x + s * w, y1, z + n * 0.012)], V(0, 0, n), "t.cream")
        b.box(V(x - w - 0.05, y1 - 0.02, z - w - 0.01), V(x + w + 0.05, y1, z + w + 0.01), "t.cream", "xXy")


# ------------------------------------------------------------------------------------------------ stair of a platform
def platform_stair(b, x0, run, z0, z1, wall_t, drop, landing, outside, inside, foot, ceiling="ShellStrip", flip=1.0, glass_band=True, lights=True, dado="t.dado"):
    """Enclosure of a platform stair that goes down along +x (flip = -1: along -x) from the hall floor at x0: two walls, sloped roof, portal at the foot, closed back."""
    X = lambda a: x0 + flip * a; zc = (z0 + z1) / 2; hi, lo = CEIL + 0.25, CANOPY + 0.25; yr = lambda a: hi + (lo - hi) * a / run
    for s, zo in ((-1, z0), (1, z1)):
        O = Face(V(0, 0, zo), V(0, 0, s)); I = Face(V(0, 0, zo - s * wall_t), V(0, 0, -s)); uo = lambda x: x * O.U[0]; ui = lambda x: x * I.U[0]
        a, c = sorted((uo(X(0)), uo(X(run)))); tp = sorted([(uo(X(0)), yr(0) - 0.02), (uo(X(run)), yr(run) - 0.02)]); wall(b, O, a, c, PTOP, tp, [], outside); b.quad(O.at(a, PTOP, 0.015), O.at(a, PTOP + 1.0, 0.015), O.at(c, PTOP + 1.0, 0.015), O.at(c, PTOP, 0.015), O.N, foot); b.quad(O.at(a, PTOP + 1.0, 0.015), O.at(c, PTOP + 1.0, 0.015), O.at(c, PTOP + 1.0, 0), O.at(a, PTOP + 1.0, 0), UP, "t.cap")
        S = Slope(V(X(0), DECK, zc), V(flip, 0, 0), run, drop, landing); a, c = sorted((ui(X(0)), ui(X(run)))); ln = S.line(); low = sorted([(ui(X(q)), y - 0.45) for q, y in ln]); wall_between(b, I, low, sorted([(ui(X(0)), CEIL - 0.0), (ui(X(run)), CANOPY)]), inside); slope_dado(b, S, side_of(S, zo - s * wall_t), 1 if np.cross(UP, S.d)[2] * -s > 0 else -1, mat=dado)
        if glass_band:                                               # a slanted window on both faces of the wall, on the upper flight
            for F, u in ((O, uo), (I, ui)):
                sloped_window(b, F, [(u(X(1.2)), DECK - 0.6 * drop / run), (u(X(6.6)), DECK - 6.0 * drop / run)], 1.35, 2.05, "ShellLit", uv=lit_uv("glass"), posts=4)
        b.quad(V(X(run), PTOP, zo), V(X(run), yr(run), zo), V(X(run), yr(run), zo - s * wall_t), V(X(run), PTOP, zo - s * wall_t), V(flip, 0, 0), "t.cap")
    # roof: skin with a fascia, strip ceiling under it
    e = 0.15; r0, r1 = -0.0, run + 0.35; q = lambda a, dy, z: V(X(a), yr(a) + dy, z); n = V(flip * (hi - lo) / run, 1, 0)
    b.quad(q(r0, 0.16, z0 - e), q(r1, 0.16, z0 - e), q(r1, 0.16, z1 + e), q(r0, 0.16, z1 + e), n, "t.roofdark"); L = run * 1.12
    b.quad(q(r0, -0.25, z0 + wall_t), q(run, -0.25, z0 + wall_t), q(run, -0.25, z1 - wall_t), q(r0, -0.25, z1 - wall_t), -n, ceiling, uv=[(z0, 0), (z0, L), (z1, L), (z1, 0)])
    for z, s in ((z0 - e, -1), (z1 + e, 1)):
        b.quad(q(r0, -0.06, z), q(r0, 0.16, z), q(r1, 0.16, z), q(r1, -0.06, z), V(0, 0, s), "t.roofdark"); b.quad(q(r0, -0.06, z), q(r1, -0.06, z), q(r1, -0.06, z - s * e), q(r0, -0.06, z - s * e), -n, "t.soffit")
    b.quad(q(r1, -0.10, z0 - e), q(r1, 0.16, z0 - e), q(r1, 0.16, z1 + e), q(r1, -0.10, z1 + e), V(flip, 0, 0), "t.roofdark"); b.quad(q(r1, -0.10, z0 - e), q(r1, -0.10, z1 + e), V(X(run), yr(run) - 0.25, z1 + e), V(X(run), yr(run) - 0.25, z0 - e), -UP, "t.soffit"); b.quad(V(X(run), yr(run) - 0.25, z0), V(X(run), yr(run), z0), V(X(run), yr(run), z1), V(X(run), yr(run) - 0.25, z1), V(flip, 0, 0), "t.cap")
    if lights:
        for a in (2.0, run * 0.5, run - 2.0):
            for z in (zc - 0.7, zc + 0.7):
                c = V(X(a), yr(a) - 0.256, z); b.disc(c, 0.085, -n, lit_uv("down"))
    # the closed back under the hall floor
    b.box(V(min(X(-0.2), X(0)), PTOP, z0), V(max(X(-0.2), X(0)), SLAB, z1), outside, "x" if flip > 0 else "X")


def side_of(S, z):
    """Place across the stair of a wall face at z (for stairs that run along x)."""
    return (z - S.top[2]) * np.cross(UP, S.d)[2]


def wall_between(b, F, low, high, mat):
    """Wall face between two lines [(u, v)]."""
    cuts = sorted({round(q[0], 5) for q in low + high}); f = lambda L, u: float(np.interp(u, [q[0] for q in L], [q[1] for q in L]))
    for a, c in zip(cuts, cuts[1:]):
        if c - a > 1e-4:
            b.quad(F.at(a, f(low, a)), F.at(a, f(high, a)), F.at(c, f(high, c)), F.at(c, f(low, c)), F.N, mat)


# ------------------------------------------------------------------------------------------------ stair to the street
def street_stair(b, zt, zb, s0, s1, e0, e1, drop, landing, inside, ceiling, low=3.4, ground=GROUND, lights=True, dado="t.dado", glow_rows=2):
    """The inside of a street stair between the hall (top edge at zt) and the street (zb): two side walls (s0 = left face of the stair, e1 = right face of the escalator side), the
    dado along the steps, the sloped ceiling from the hall ceiling to `low` over the street. The outside belongs to the building round it."""
    down = -1 if zb < zt else 1; run = abs(zb - zt); xc = (s0 + s1) / 2; S = Slope(V(xc, DECK, zt), V(0, 0, down), run, drop, landing); hi, lo = CEIL, PLAZA + low
    for x, n in ((s0, 1), (e1, -1)):
        F = Face(V(x, 0, 0), V(n, 0, 0)); u = lambda z: z * F.U[2]; ln = [(u(zt + down * a), y - 0.5) for a, y in S.line()]; wall_between(b, F, sorted(ln), sorted([(u(zt), hi), (u(zb), lo)]), inside)
        side = np.cross(UP, S.d)[0]; slope_dado(b, S, (x - xc) * side, 1 if side * n > 0 else -1, mat=dado) if x == s0 or abs(e1 - s1) < 0.01 else slope_dado(b, S, (x - xc) * side, 1 if side * n > 0 else -1, h=1.15, mat=dado)
    n = V(0, -1, down * -(hi - lo) / run); L = math.hypot(run, hi - lo); b.quad(V(s0, hi, zt), V(e1, hi, zt), V(e1, lo, zb), V(s0, lo, zb), n, ceiling, uv=[(s0, 0), (e1, 0), (e1, L), (s0, L)])
    if lights:
        rows = [s0 + (e1 - s0) * (i + 0.5) / glow_rows for i in range(glow_rows)]
        for a in (1.2, run * 0.25, run * 0.5, run * 0.75, run - 1.2):
            for x in rows:
                b.disc(V(x, hi + (lo - hi) * a / run - 0.006, zt + down * a), 0.085, n, lit_uv("down"))
    return S
