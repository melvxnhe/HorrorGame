"""nature_shrine.py - the shrine on the Atago mound, close up (graphics loop r2, P6; DECISIONS FR-340..): own chunk Nature_Shrine.fbx.

  Nature_Shrine         solid and lightmapped (10 texels per metre): the worn steps between two cheek walls, the dry stone wall that holds the foot
                        of the mound beside them, torii, plinth and hall, two stone lanterns, the 1894-95 memorial, three old wayside stones.
  Nature_Shrine_detail  thin things without collider, light from probes: rafters, lattice, slats, ropes, hand rail, paper lanterns.

Every solid stands where it stood (WORLD.md: colliders and paths stay): the steps have the same treads, torii posts, plinth, lantern feet and
memorial the same footprint. New for the feet are only the cheek walls outside of the 1.5 m of the steps and the dry stone wall under the edge of
the mound: until now the lower steps hung in the air.
All faces lie on the trim sheet Nature_ShrineAtlas (Tools/world/textures/nature_shrine_textures.py: ROWS, CELLS).
Local frame: x to the right of somebody who looks at the hall from the FRONT mirrored to the frame of nature_mound.frame: front = -Y, z = 0 is the
height of the platform.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
from mathutils import Vector  # noqa: E402

import nature_lib as NL  # noqa: E402

sys.path.insert(0, os.path.join(wlib.REPO, "Tools", "world", "textures"))
from nature_shrine_textures import CELLS, ROWS, PPM, cell_uv, row_uv  # noqa: E402

MAT, CLOTH, GLOW = "IW_Nature_Shrine", "IW_Nature_ShrineCloth", "IW_Lamp_LanternShrine"
Z = Vector((0, 0, 1))
STEP_W = 1.5
CHEEK = 0.20            # width of the cheek walls
MOSSY = 3.02            # where the mossy tops start on the row "tread" (metres)


class Trim:
    """Lays faces on the trim sheet. All points go through xf (local -> world)."""

    def __init__(self, mb, xf, rng):
        self.mb, self.xf, self.rng = mb, xf, rng

    def at(self, xf):
        return Trim(self.mb, xf, self.rng)

    def face(self, pts, uv, mat=MAT, ln=None, col=None):
        self.mb.face([self.mb.v(self.xf(p)) for p in pts], uv, mat, ln, col)

    def quad(self, a, b, c, d, row, u=None, v=(0.0, 1.0), mat=MAT, flip=False):
        """a-b runs along the row, a-d across it (v[0] .. v[1]); CCW seen from outside. u = start in metres (None = anywhere)."""
        a, b, c, d = (Vector(p) for p in (a, b, c, d))
        L = max((b - a).length, (c - d).length)
        u = self.rng.uniform(0, 4) if u is None else u
        u0, u1 = (u + L, u) if flip else (u, u + L)
        self.face([a, b, c, d], [row_uv(row, u0, v[0]), row_uv(row, u1, v[0]), row_uv(row, u1, v[1]), row_uv(row, u0, v[1])], mat)

    def poly(self, pts, row, u=None, v0=0.5, mat=MAT):
        """Any small flat polygon, projected on the row in metres."""
        pts = [Vector(p) for p in pts]
        n = NL.poly_normal(pts)
        e = (pts[1] - pts[0]).normalized()
        f = n.cross(e)
        u = self.rng.uniform(0, 3) if u is None else u
        h = ROWS[row][1] / PPM
        fs = [(p - pts[0]).dot(f) for p in pts]
        lo, span = min(fs), max(max(fs) - min(fs), 1e-3)
        k = min(1.0 / h, 1.0 / span)
        off = max(0.0, min(1.0 - span * k, v0 - span * k / 2))
        self.face(pts, [row_uv(row, u + (p - pts[0]).dot(e), off + (q - lo) * k) for p, q in zip(pts, fs)], mat)

    def cell(self, a, b, c, d, name, r=(0, 0, 1, 1), mat=MAT, col=None, ln=None):
        self.face([a, b, c, d], [cell_uv(name, r[0], r[1]), cell_uv(name, r[2], r[1]), cell_uv(name, r[2], r[3]), cell_uv(name, r[0], r[3])], mat, ln, col)

    def bar(self, p, q, w, h, row="beam", up=Z, ends=True, skip=(), u=None, v=None):
        """Square timber from p to q: w across, h along `up`. skip: faces that nobody sees (0 bottom, 1 side, 2 top, 3 side)."""
        p, q, up = Vector(p), Vector(q), Vector(up)
        d = (q - p).normalized()
        s = d.cross(up).normalized()
        t = s.cross(d).normalized()
        c = [(-s * w - t * h) / 2, (s * w - t * h) / 2, (s * w + t * h) / 2, (-s * w + t * h) / 2]
        H = ROWS[row][1] / PPM
        for i in range(4):
            if i in skip:
                continue
            j = (i + 1) % 4
            k = min(1.0, (w if i in (0, 2) else h) / H)
            o = self.rng.uniform(0, 1 - k) if v is None else v
            self.quad(p + c[i], q + c[i], q + c[j], p + c[j], row, u=u, v=(o + k, o))
        if ends:
            for e, cc in ((p, c), (q, c[::-1])):
                self.poly([e + k for k in cc], row, v0=self.rng.random())

    def box(self, c, size, row, top="tread", top_u=None, skip=(), v=None, bevel=0.0):
        """Upright box: sides on `row` (v from the foot up in metres), top on `top`. skip: '-y', '+y', '+x', '-x', 'top'. bevel cuts the upper arris."""
        x, y, z = c
        a, b, h = size[0] / 2, size[1] / 2, size[2]
        z0, z1 = z - h / 2, z + h / 2
        H = ROWS[row][1] / PPM
        v = (0.0, min(1.0, (h - bevel) / H)) if v is None else v
        lo = [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)]
        hi = [(x - a + bevel, y - b + bevel), (x + a - bevel, y - b + bevel), (x + a - bevel, y + b - bevel), (x - a + bevel, y + b - bevel)]
        for i, name in enumerate(("-y", "+x", "+y", "-x")):
            j = (i + 1) % 4
            if name in skip:
                continue
            u = self.rng.uniform(0, 3)
            self.quad((*lo[i], z0), (*lo[j], z0), (*lo[j], z1 - bevel), (*lo[i], z1 - bevel), row, u=u, v=v)
            if bevel:
                self.quad((*lo[i], z1 - bevel), (*lo[j], z1 - bevel), (*hi[j], z1), (*hi[i], z1), row, u=u, v=(min(0.98, v[1]), min(1.0, v[1] + 0.05)))
        if "top" not in skip:
            pts = [(*p, z1) for p in (hi if bevel else lo)]
            if top == "tread":
                self.poly(pts, "tread", u=MOSSY + self.rng.uniform(0, 0.25) if top_u is None else top_u)
            else:
                self.poly(pts, top)

    def lathe(self, rings, n, row, phase=0.0, smooth=False, sy=1.0, vz=None, top=True):
        """Stack of n-sided rings (r, z) about the local axis; faces that look up go on the mossy tops, the others on `row`."""
        H = ROWS[row][1] / PPM
        z0 = rings[0][1]
        u0 = self.rng.uniform(0, 3)
        P = [[Vector((math.cos(phase + 2 * math.pi * k / n) * r, math.sin(phase + 2 * math.pi * k / n) * r * sy, z)) for k in range(n + 1)] for r, z in rings]
        slope = []
        for i in range(len(rings) - 1):
            dr, dz = rings[i][0] - rings[i + 1][0], rings[i + 1][1] - rings[i][1]
            slope.append(Vector((dz, dr)).normalized() if abs(dz) + abs(dr) > 1e-6 else Vector((1, 0)))
        for i in range(len(rings) - 1):
            (ra, za), (rb, zb) = rings[i], rings[i + 1]
            flat = slope[i].y > 0.75
            for k in range(n):
                a, b, c, d = P[i][k], P[i][k + 1], P[i + 1][k + 1], P[i + 1][k]
                pts = [a, b, c, d]
                if rb < 1e-4:
                    pts = [a, b, c]
                elif ra < 1e-4:
                    pts = [a, c, d]
                w = 2 * math.pi * max(ra, rb) / n
                if flat:
                    uv = [row_uv("tread", MOSSY + 0.47 + max(-0.45, min(0.45, p.x)), 0.5 + max(-0.24, min(0.24, p.y / 2)) * 2 * 0.98) for p in pts]
                else:
                    vs = [((p.z - z0) if vz is None else vz(p.z)) / H for p in pts]
                    us = [u0 + k * w, u0 + (k + 1) * w, u0 + (k + 1) * w, u0 + k * w]
                    if len(pts) == 3:
                        us = us[:3] if rb < 1e-4 else [us[0], us[2], us[3]]
                    uv = [row_uv(row, u, min(1.0, max(0.0, v))) for u, v in zip(us, vs)]
                ln = None
                if smooth:
                    ln = []
                    for p in pts:
                        a2 = math.atan2(p.y / sy, p.x)
                        q = Vector((math.cos(a2) * slope[i].x, math.sin(a2) * slope[i].x / sy, slope[i].y)).normalized()
                        ln.append(tuple((self.xf(q) - self.xf((0, 0, 0))).normalized()))
                self.face(pts, uv, MAT, ln)
        if top and rings[-1][0] > 1e-4:
            self.poly([p for p in P[-1][:-1]], "tread", u=MOSSY + 0.1)

    def tube(self, pts, radii, n, row=None, cell=None, mat=MAT, reps=1.0, u0=None, cols=None, foot=False):
        """Round thing along a polyline, smooth. row: U along it in metres (foot = U 0 at the first point); cell: the whole cell once per `reps` metres."""
        pts = [Vector(p) for p in pts]
        m = len(pts)
        tang = [(pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(m)]
        nrm = tang[0].cross(Vector((0.31, 0.95, 0.05))).normalized()
        s, rings = 0.0, []
        u0 = (0.0 if foot else self.rng.uniform(0, 3)) if u0 is None else u0
        for i in range(m):
            if i:
                s += (pts[i] - pts[i - 1]).length
                nrm = (nrm - tang[i] * nrm.dot(tang[i])).normalized()
            bn = tang[i].cross(nrm)
            ring = []
            for j in range(n + 1):
                th = 2 * math.pi * j / n
                d = nrm * math.cos(th) + bn * math.sin(th)
                w = abs(1 - 2 * j / n) if row != "rope" else j / n               # no seam: the row runs up one side and down the other
                ring.append((pts[i] + d * radii[i], d, w, s))
            rings.append(ring)
        o = self.xf((0, 0, 0))
        for i in range(m - 1):
            for j in range(n):
                q = (rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j])
                if row:
                    uv = [row_uv(row, u0 + x[3], x[2] if row != "rope" else x[2] * 0.999) for x in q]
                else:
                    k = math.floor((q[0][3] + 1e-6) / reps)
                    uv = [cell_uv(cell, x[2], min(1.0, max(0.0, x[3] / reps - k))) for x in q]
                self.face([x[0] for x in q], uv, mat, [tuple((self.xf(x[1]) - o).normalized()) for x in q],
                          None if cols is None else [cols[i], cols[i], cols[i + 1], cols[i + 1]])


# ---------------------------------------------------------------- stone

def step(T, xf, top, h, run, k, rng):
    """One granite step of 1.5 m: nose rounded and hollowed by feet (up to 14 mm), the ends chipped, moss where nobody treads. The tread behind the
    nose lies at `top` as before. h: height of the front. It ends 3 cm under the tread before it, so that the picture of the row (0.25 m high) lies on it
    at its own size: until r8 the front went on for 0.35 m behind that tread and the 0.2 m one sees showed 8 cm of the picture, drawn out to 2.5 times (FR-711)."""
    nx = 6
    D = run + 0.02
    chip = [rng.uniform(0.0, 0.012) for _ in range(nx + 1)]
    chip[rng.choice((0, nx))] += rng.uniform(0.01, 0.03)
    u0, half = 1.5 * (k % 2), (k // 2) % 2
    mir = rng.random() < 0.5
    Q = []
    for i in range(nx + 1):
        a = i / nx
        x = (a - 0.5) * STEP_W
        wear = 0.014 * math.exp(-((a - 0.5 + rng.uniform(-0.05, 0.05)) / 0.22) ** 2) + 0.4 * chip[i]
        y = -D / 2
        Q.append([(x, y + 0.004 + chip[i] * 0.3, top - h), (x, y + 0.004 + chip[i] * 0.3, top - 0.030 - wear), (x, y + 0.012 + chip[i], top - 0.010 - wear),
                  (x, y + 0.036 + chip[i], top - wear * 0.8), (x, y + 0.13, top - wear * 0.25), (x, D / 2, top)])
    t = T.at(xf)
    vr = [0.0, 0.86, 1.0]                                                   # riser row: foot .. under the nose
    vt = [0.02, 0.06, 0.15, 0.55, 0.98]                                     # tread half row: nose .. back

    def U(i):
        a = i / nx
        return u0 + 1.5 * (1 - a if mir else a)

    def V(j):
        return (vt[j] + (1 - half)) / 2.0
    for i in range(nx):
        a, b = Q[i], Q[i + 1]
        t.face([a[0], b[0], b[1], a[1]], [row_uv("riser", U(i), vr[0]), row_uv("riser", U(i + 1), vr[0]), row_uv("riser", U(i + 1), vr[1]), row_uv("riser", U(i), vr[1])])
        for j in range(1, 5):
            t.face([a[j], b[j], b[j + 1], a[j + 1]], [row_uv("tread", U(i), V(j - 1)), row_uv("tread", U(i + 1), V(j - 1)), row_uv("tread", U(i + 1), V(j)), row_uv("tread", U(i), V(j))])


def field_stones(T, a, b, z_lo, z_hi, out, size, rng):
    """Dry stone wall (野面積み) on the line a -> b (2D, seen from `out` the line runs to the right): courses of rounded blocks of unlike length,
    each a cushion of nine faces, over a dark ground 6 cm behind them. z_lo / z_hi: functions of the way along the line."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    d = (b - a) / L
    o3 = Vector((out[0], out[1], 0))

    def P(s, z, e):
        q = a + d * s
        return Vector((q.x, q.y, z)) + o3 * e
    n = max(1, int(L / 0.5))
    for i in range(n):                                                      # the dark behind the joints
        s0, s1 = L * i / n, L * (i + 1) / n
        T.quad(P(s0, z_lo(s0) - 0.1, 0.0), P(s1, z_lo(s1) - 0.1, 0.0), P(s1, z_hi(s1), 0.0), P(s0, z_hi(s0), 0.0), "beam", v=(0.35, 0.45))
    z = min(z_lo(0), z_lo(L)) - 0.12
    top = max(z_hi(0), z_hi(L), z_hi(L / 2))
    count = 0
    while z < top - 0.05:
        h = size * rng.uniform(0.75, 1.2)
        s = -rng.uniform(0.0, 0.3)
        while s < L:
            w = size * rng.uniform(1.0, 2.1)
            s0, s1 = max(0.0, s), min(L, s + w)
            s += w
            if s1 - s0 < 0.07:
                continue
            g = 0.012
            c = [[s0 + g, z + g], [s1 - g, z + g], [s1 - g, z + h - g], [s0 + g, z + h - g]]
            for q in c:                                                     # uneven corners, cut off at the top line and under the ground
                q[0] = min(L, max(0.0, q[0] + rng.uniform(-0.02, 0.02)))
                q[1] = min(q[1] + rng.uniform(-0.02, 0.02), z_hi(q[0]) - 0.005)
            if c[3][1] - c[0][1] < 0.03 and c[2][1] - c[1][1] < 0.03 or c[2][1] < min(z_lo(s0), z_lo(s1)) - 0.05:
                continue
            e = rng.uniform(0.05, 0.10)
            m = [sum(q[0] for q in c) / 4, sum(q[1] for q in c) / 4]
            f = [[q[0] + (m[0] - q[0]) * 0.24, q[1] + (m[1] - q[1]) * 0.24] for q in c]
            tilt = [e * rng.uniform(0.8, 1.15) for _ in range(4)]
            u = rng.uniform(0, 3.4)
            low = max(0.0, 1 - (m[1] - z_lo(m[0])) / 0.7)
            v0 = rng.uniform(0.30, 0.55) * (1 - low)

            def uv(q):
                return row_uv("stone", u + (q[0] - s0), min(1.0, max(0.0, v0 + (q[1] - z))))
            F = [P(q[0], q[1], x) for q, x in zip(f, tilt)]
            C = [P(q[0], q[1], 0.012) for q in c]
            T.face(F, [uv(q) for q in f])
            for i in range(4):
                j = (i + 1) % 4
                if i == 2:                                                  # the upper cushion carries moss
                    uu = MOSSY + rng.uniform(0, 0.4)
                    T.face([C[i], C[j], F[j], F[i]], [row_uv("tread", uu + s1 - s0, 0.2), row_uv("tread", uu, 0.2), row_uv("tread", uu, 0.4), row_uv("tread", uu + s1 - s0, 0.4)])
                else:
                    T.face([C[i], C[j], F[j], F[i]], [uv(c[i]), uv(c[j]), uv(f[j]), uv(f[i])])
            count += 1
        z += h
    return count


def stone_lantern(T, xf, rng, jewel=True, turn=0.0):
    """Kasuga lantern, 1.62 m: six-sided foot, round shaft with a ring, platform, fire box with two windows, wide roof with curled corners."""
    t = T.at(xf)
    h6 = math.pi / 6
    t.lathe([(0.31, -0.10), (0.31, 0.12), (0.275, 0.155), (0.21, 0.17), (0.17, 0.235)], 6, "stone", phase=h6)
    t.lathe([(0.108, 0.22), (0.098, 0.30), (0.092, 0.49), (0.118, 0.51), (0.118, 0.555), (0.092, 0.575), (0.098, 0.76), (0.112, 0.82)], 9, "stone", smooth=True, vz=lambda z: z * 0.9, top=False)
    t.lathe([(0.12, 0.80), (0.255, 0.885), (0.265, 0.95), (0.20, 0.965)], 6, "stone", phase=h6, vz=lambda z: 0.45 + (z - 0.8))
    r = 0.165                                                               # fire box: six posts between six panes, front and back open
    for k in range(6):
        a0, a1 = h6 + k * math.pi / 3, h6 + (k + 1) * math.pi / 3
        p, q = Vector((math.cos(a0) * r, math.sin(a0) * r, 0)), Vector((math.cos(a1) * r, math.sin(a1) * r, 0))
        mid = (a0 + a1) / 2
        window = abs(math.sin(mid)) > 0.9
        n = Vector((math.cos(mid), math.sin(mid), 0))
        z0, z1 = 0.955, 1.215
        if not window:
            t.quad(p + Z * z0, q + Z * z0, q + Z * z1, p + Z * z1, "stone", v=(0.45, 0.71))
            continue
        i, j = p.lerp(q, 0.2), p.lerp(q, 0.8)
        w0, w1 = z0 + 0.045, z1 - 0.045
        for A, B, a, b in ((p, i, z0, z1), (j, q, z0, z1), (i, j, z0, w0), (i, j, w1, z1)):
            t.quad(A + Z * a, B + Z * a, B + Z * b, A + Z * b, "stone", v=(0.5, 0.5 + b - a))
        e = -n * 0.07
        for A, B, C, D in ((i + Z * w0, j + Z * w0, j + e + Z * w0, i + e + Z * w0), (i + e + Z * w0, i + e + Z * w1, i + Z * w1, i + Z * w0)[::-1], (j + e + Z * w0, j + e + Z * w1, j + Z * w1, j + Z * w0)):
            t.quad(A, B, C, D, "stone", v=(0.1, 0.17))
        t.quad(i + e + Z * w0, j + e + Z * w0, j + e + Z * w1, i + e + Z * w1, "beam", v=(0.40, 0.48))
    c, s = math.cos(turn), math.sin(turn)
    tr = T.at(lambda p: xf((p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])))
    tr.lathe([(0.15, 1.205), (0.355, 1.225), (0.365, 1.270), (0.25, 1.335), (0.13, 1.420), (0.085, 1.445)], 6, "stone", phase=h6, vz=lambda z: 0.55 + (z - 1.2), top=not jewel)
    for k in range(6):                                                      # warabite: the curls at the corners
        a = h6 + k * math.pi / 3
        d = Vector((math.cos(a), math.sin(a), 0))
        if rng.random() < 0.12:
            continue                                                        # one has broken off
        tr.tube([d * 0.30 + Z * 1.300, d * 0.375 + Z * 1.300, d * 0.395 + Z * 1.350, d * 0.350 + Z * 1.375], [0.036, 0.034, 0.026, 0.010], 5, "stone", u0=rng.uniform(0, 3))
    if jewel:
        tr.lathe([(0.075, 1.440), (0.088, 1.470), (0.055, 1.500), (0.078, 1.545), (0.062, 1.600), (0.0, 1.665)], 7, "stone", smooth=True, vz=lambda z: 0.7 + (z - 1.44), top=False)


def jizo(T, xf, h, rng, bib=True):
    """Small wayside Jizō, worn round: block, body in one mass with the hands together, head with a face that is nearly gone, bleached red bib."""
    t = T.at(xf)
    k = h / 0.60
    t.box((0, 0, 0.02 * k), (0.34 * k, 0.28 * k, 0.24 * k), "stone", bevel=0.02 * k)
    b = 0.14 * k
    rings = [(0.105, 0.0), (0.118, 0.05), (0.108, 0.16), (0.112, 0.24), (0.108, 0.29), (0.074, 0.335), (0.040, 0.352)]
    t.lathe([(r * k, b + z * k) for r, z in rings], 10, "stone", smooth=True, sy=0.82, vz=lambda z: 0.08 + (z - b) * 1.3, top=False)
    t.lathe([(0.0, b + 0.195 * k), (0.034 * k, b + 0.205 * k), (0.034 * k, b + 0.255 * k), (0.0, b + 0.275 * k)], 6, "stone", smooth=True, vz=lambda z: 0.5, top=False)  # a core for the hands
    c0 = Vector((0, -0.088 * k, b + 0.215 * k))
    t.tube([c0 + Vector((-0.070 * k, 0.026 * k, 0.02 * k)), c0, c0 + Vector((0.070 * k, 0.026 * k, 0.02 * k))], [0.030 * k, 0.036 * k, 0.030 * k], 6, "stone")
    c, r = Vector((0, -0.006 * k, b + 0.425 * k)), 0.084 * k
    n, m = 10, 7
    o = t.xf((0, 0, 0))
    for i in range(m):
        for j in range(n):
            q = []
            for ii, jj in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
                th, ph = math.pi * (1 - ii / m), 2 * math.pi * jj / n - math.pi / 2 - math.pi / n
                q.append(Vector((math.cos(ph) * math.sin(th), math.sin(ph) * math.sin(th) * 0.96, math.cos(th) * 1.08)))
            pts = [c + v * r for v in q]
            front = sum(v.y for v in q) / 4 < -0.25
            if front:
                uv = [cell_uv("face", min(1, max(0, 0.5 + v.x * 0.40)), min(1, max(0, 0.5 + v.z * 0.60))) for v in q]
            else:
                uv = [row_uv("stone", 1.0 + 0.3 * v.x, 0.72 + 0.12 * v.z) for v in q]
            ln = [tuple((t.xf(v) - o).normalized()) for v in q]
            if i == 0:
                pts, uv, ln = pts[1:], uv[1:], ln[1:]
            elif i == m - 1:
                pts, uv, ln = pts[:3], uv[:3], ln[:3]
            t.face(pts, uv, MAT, ln)
    if bib:
        zt, w = b + 0.348 * k, 7
        for i in range(w):                                                  # a half apron that stands off the chest a little
            a0, a1 = (-math.pi / 2 + (i - w / 2) * 0.30, -math.pi / 2 + (i + 1 - w / 2) * 0.30)

            def B(a, z, r_):
                return Vector((math.cos(a) * r_ * k, math.sin(a) * r_ * 0.86 * k, z))
            drop0, drop1 = 0.165 * k * math.cos((i - w / 2) * 0.33), 0.165 * k * math.cos((i + 1 - w / 2) * 0.33)
            n0, n1 = (math.cos(a0), math.sin(a0), 0.4), (math.cos(a1), math.sin(a1), 0.4)
            pts = [B(a0, zt - drop0, 0.138), B(a1, zt - drop1, 0.138), B(a1, zt, 0.066), B(a0, zt, 0.066)]
            o3 = [tuple((t.xf(q) - o).normalized()) for q in (n0, n1, n1, n0)]
            t.cell(*pts, "bib", (i / w, 0.0, (i + 1) / w, 1.0), mat=CLOTH, ln=o3, col=[(0.85, 0.75, 1.0), (0.85, 0.75, 1.0), (0.7, 1.0, 1.0), (0.7, 1.0, 1.0)])


def koshin(T, xf, rng):
    """Kōshin stone (庚申塔) as they stand at every old road of the plain: tapered pillar with a round head on a block, cut letters on the front."""
    t = T.at(xf)
    t.box((0, 0, 0.03), (0.46, 0.36, 0.26), "stone", bevel=0.02)
    w0, w1, d0, d1, z0, z1 = 0.145, 0.135, 0.095, 0.085, 0.16, 0.80
    t.cell((-w0, -d0, z0), (w0, -d0, z0), (w1, -d1, z1), (-w1, -d1, z1), "koshin")
    head = [(-w1, z1), (-w1 * 0.72, z1 + 0.055), (0, z1 + 0.085), (w1 * 0.72, z1 + 0.055), (w1, z1)]
    t.poly([(x, -d1, z) for x, z in reversed(head)], "stone", v0=0.8)
    for sx in (1, -1):
        q = [(sx * w0, -d0 * 1, z0), (sx * w0, d0, z0), (sx * w1, d1, z1), (sx * w1, -d1, z1)]
        t.quad(*(q if sx > 0 else [q[1], q[0], q[3], q[2]]), "stone", v=(0.1, 0.74))
    t.quad((w0, d0, z0), (-w0, d0, z0), (-w1, d1, z1), (w1, d1, z1), "stone", v=(0.1, 0.74))
    t.poly([(x, d1, z) for x, z in head], "stone", v0=0.8)
    for (xa, za), (xb, zb) in zip(head, head[1:]):
        t.quad((xa, -d1, za), (xb, -d1, zb), (xb, d1, zb), (xa, d1, za), "tread", u=MOSSY + 0.2, v=(0.1, 0.45))


def memorial(T, xf):
    """Memorial stone of the 1894-95 war (W§3.5 [V on the map]): two-step base, tall stele, no inscription."""
    t = T.at(xf)
    t.box((0, 0, 0.08), (1.5, 1.1, 0.36), "stone", bevel=0.02)
    t.box((0, 0, 0.41), (1.0, 0.76, 0.32), "stone", bevel=0.03, v=(0.15, 0.45))
    a, d, z0, z1 = 0.31, 0.12, 0.55, 2.35
    for p, q in (((-a, -d), (a, -d)), ((a, -d), (a, d)), ((a, d), (-a, d)), ((-a, d), (-a, -d))):
        u = T.rng.uniform(0, 3)
        for k in range(2):
            za, zb = z0 + 0.9 * k, z0 + 0.9 * (k + 1)
            t.quad((*p, za), (*q, za), (*q, zb), (*p, zb), "stone", u=u, v=(0.10, 0.99) if k == 0 else (0.99, 0.35))
    A, B = [(-a, -d, z1), (a, -d, z1), (0, -d, z1 + 0.17)], [(-a, d, z1), (a, d, z1), (0, d, z1 + 0.17)]
    t.poly(A, "stone", v0=0.8)
    t.poly(B[::-1], "stone", v0=0.8)
    t.quad(A[1], B[1], B[2], A[2], "tread", u=MOSSY, v=(0.1, 0.5))
    t.quad(B[0], A[0], A[2], B[2], "tread", u=MOSSY + 0.4, v=(0.1, 0.5))


# ---------------------------------------------------------------- wood, straw and paper

def shide(T, top, side, out, w=0.075, h=0.095, n=4, sway=1.0, rope=0.0):
    """Zigzag paper: n leaves, each half a width further out and lower than the last; hangs from `top` and moves in the wind. rope: radius of the
    rope it is tucked into; the first leaf then begins on the front of the rope (r8: bright paper under a dark rope seemed to float)."""
    p, s, o = Vector(top), Vector(side).normalized(), Vector(out).normalized()
    ln = tuple((T.xf(o + Z * 0.25) - T.xf((0, 0, 0))).normalized())
    for k in range(n):
        a = p + s * (w * 0.52 * k) - Z * (h * 0.80 * k) + o * (0.012 * (-1) ** k)
        tilt = o * (0.020 * (-1) ** k)
        g0, g1 = 1.0 - sway * 0.75 * k / n, 1.0 - sway * 0.75 * (k + 1) / n
        up = Z * (rope * 1.7) + o * (rope + 0.004) if k == 0 and rope else Vector((0, 0, 0))
        T.cell(a - Z * h + tilt, a + s * w - Z * (h * 0.86) + tilt, a + s * w + Z * (h * 0.14) + up, a + up, "paper", (0.1, 0.2 * k, 0.9, 0.2 * k + 0.2), mat=CLOTH, ln=ln,
               col=[(1, g1, 1), (1, g1, 1), (1, g0, 1), (1, g0, 1)])


def shimenawa(S, D, a, b, r_end, r_mid, sag, out, n_shide=4, tassels=3, seg=9, side=None):
    """Straw rope from a to b, thick in the middle, with paper and straw ends between the turns. S: solid trim (none), D: detail trim."""
    a, b = Vector(a), Vector(b)
    pts, rad = [], []
    for i in range(seg + 1):
        f = i / seg
        pts.append(a.lerp(b, f) - Z * (sag * 4 * f * (1 - f)))
        rad.append(r_end + (r_mid - r_end) * math.sin(math.pi * f) ** 1.5)
    D.tube(pts, rad, 7, "rope")
    along = (b - a).normalized() if side is None else side
    m = n_shide + tassels
    for k in range(m):
        f = (k + 0.5) / m
        r = r_end + (r_mid - r_end) * math.sin(math.pi * f) ** 1.5
        p = a.lerp(b, f) - Z * (sag * 4 * f * (1 - f) + r - 0.01) + Vector(out) * 0.01
        if k % 2 == (0 if n_shide > tassels else 1):
            shide(D, p, along, out, rope=r)
        else:
            tassel(D, p, 0.20, 0.034)


def tassel(D, p, L, r, n=5):
    p = Vector(p)
    o = D.xf((0, 0, 0))
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        q = [Vector((math.cos(a1) * r, math.sin(a1) * r, -L)), Vector((math.cos(a0) * r, math.sin(a0) * r, -L)),
             Vector((math.cos(a0) * r * 0.4, math.sin(a0) * r * 0.4, 0.0)), Vector((math.cos(a1) * r * 0.4, math.sin(a1) * r * 0.4, 0.0))]
        ln = [tuple((D.xf(Vector((v.x, v.y, 0.2 * r))) - o).normalized()) for v in q]
        D.cell(*[p + v for v in q][::-1], "straw", (0.0, 1.0, 1.0, 0.0), ln=ln[::-1])


def torii(S, D, xf):
    """Myōjin torii, 2.8 m to the lintel as before: posts that lean in, a curved double lintel with a black cap, name board, rope with paper."""
    s, d = S.at(xf), D.at(xf)
    for x in (-0.95, 0.95):
        s.at(lambda p, x=x: xf((p[0] + x * 1.02, p[1], p[2]))).lathe([(0.215, -0.12), (0.215, 0.07), (0.185, 0.125), (0.130, 0.150)], 10, "stone")
        s.tube([(x * 1.02, 0, 0.0), (x * 1.013, 0, 0.55), (x * 1.007, 0, 1.4), (x, 0, 2.62)], [0.122, 0.117, 0.112, 0.105], 10, "paint", foot=True)
        s.tube([(x, 0, 2.55), (x, 0, 2.60)], [0.135, 0.135], 10, "beam")            # daiwa, the ring under the lintel
    s.bar((-1.27, 0, 2.2), (1.27, 0, 2.2), 0.11, 0.17, "paint", u=0.75)                # nuki
    for x in (-0.95, 0.95):                                                            # wedges
        for g in (-1, 1):
            s.bar((x + g * 0.125, -0.10, 2.295), (x + g * 0.125, 0.10, 2.295), 0.05, 0.035, "beam")
    # shimaki + kasagi, bent upwards to both ends, the ends cut slanting
    N = 8

    def zc(x):
        return 0.125 * (abs(x) / 1.62) ** 2.2
    for i in range(N):
        x0, x1 = -1.0 + 2.0 * i / N, -1.0 + 2.0 * (i + 1) / N
        A, B = x0 * 1.46, x1 * 1.46
        for g in (-1, 1):                                                              # shimaki sides
            q = [(A, g * 0.105, 2.60 + zc(A)), (B, g * 0.105, 2.60 + zc(B)), (B, g * 0.115, 2.735 + zc(B)), (A, g * 0.115, 2.735 + zc(A))]
            s.quad(*(q if g < 0 else [q[1], q[0], q[3], q[2]]), "paint", u=0.8 + (A + 1.46 if g < 0 else 1.46 - B), v=(0.1, 0.46))
        s.quad((B, -0.105, 2.60 + zc(B)), (A, -0.105, 2.60 + zc(A)), (A, 0.105, 2.60 + zc(A)), (B, 0.105, 2.60 + zc(B)), "paint", u=1.0, v=(0.5, 0.9))
        A2, B2 = x0 * 1.66, x1 * 1.66
        for g in (-1, 1):                                                              # kasagi sides, then the black roof boards
            q = [(A2, g * 0.125, 2.735 + zc(A2)), (B2, g * 0.125, 2.735 + zc(B2)), (B2 * 1.012, g * 0.140, 2.835 + zc(B2)), (A2 * 1.012, g * 0.140, 2.835 + zc(A2))]
            s.quad(*(q if g < 0 else [q[1], q[0], q[3], q[2]]), "paint", u=0.9 + (A2 + 1.66 if g < 0 else 1.66 - B2), v=(0.5, 0.80))
            e = [(A2 * 1.035, g * 0.185, 2.835 + zc(A2)), (B2 * 1.035, g * 0.185, 2.835 + zc(B2)), (B2 * 1.035, g * 0.185, 2.865 + zc(B2)), (A2 * 1.035, g * 0.185, 2.865 + zc(A2))]
            s.quad(*(e if g < 0 else [e[1], e[0], e[3], e[2]]), "beam", v=(0.0, 0.14))
            r = [e[3], e[2], (B2 * 1.035, 0, 2.925 + zc(B2)), (A2 * 1.035, 0, 2.925 + zc(A2))]
            s.quad(*(r if g < 0 else [r[1], r[0], r[3], r[2]]), "copper", v=(0.0, 0.5))
            u_ = [(A2 * 1.035, g * 0.185, 2.835 + zc(A2)), (B2 * 1.035, g * 0.185, 2.835 + zc(B2)), (B2 * 1.012, g * 0.140, 2.835 + zc(B2)), (A2 * 1.012, g * 0.140, 2.835 + zc(A2))]
            s.quad(*(u_[::-1] if g < 0 else [u_[2], u_[3], u_[0], u_[1]][::1]), "beam", v=(0.3, 0.36))
        s.quad((B2, -0.125, 2.735 + zc(B2)), (A2, -0.125, 2.735 + zc(A2)), (A2, 0.125, 2.735 + zc(A2)), (B2, 0.125, 2.735 + zc(B2)), "paint", u=2.0, v=(0.2, 0.7))
    for g in (-1, 1):                                                                  # the cut ends
        x1, x2, x3 = g * 1.46, g * 1.66, g * 1.66 * 1.035
        q = [(x1, -0.105, 2.60 + zc(x1)), (x1, 0.105, 2.60 + zc(x1)), (x1, 0.115, 2.735 + zc(x1)), (x1, -0.115, 2.735 + zc(x1))]
        s.poly(q if g > 0 else q[::-1], "beam")
        q = [(x2, -0.125, 2.735 + zc(x2)), (x2, 0.125, 2.735 + zc(x2)), (x2 * 1.012, 0.14, 2.835 + zc(x2)), (x2 * 1.012, -0.14, 2.835 + zc(x2))]
        s.poly(q if g > 0 else q[::-1], "beam")
        q = [(x3, -0.185, 2.835 + zc(x2)), (x3, 0.185, 2.835 + zc(x2)), (x3, 0.185, 2.865 + zc(x2)), (x3, 0, 2.925 + zc(x2)), (x3, -0.185, 2.865 + zc(x2))]
        s.poly(q if g > 0 else q[::-1], "beam")
    d.bar((0, 0, 2.285), (0, 0, 2.60), 0.10, 0.09, "paint", up=(0, 1, 0), ends=False, u=1.2)            # gakuzuka
    f0, f1, w = Vector((0, -0.10, 2.245)), Vector((0, -0.185, 2.625)), 0.115                              # name board, tipped forward
    n = (f1 - f0).cross(Vector((1, 0, 0))).normalized() * -0.03
    if n.y > 0:
        n = -n
    x = Vector((w, 0, 0))
    d.cell(f0 - x + n, f0 + x + n, f1 + x + n, f1 - x + n, "gaku")
    for p, q in ((f0 + x, f1 + x), (f1 + x, f1 - x), (f1 - x, f0 - x), (f0 - x, f0 + x)):
        d.quad(p + n, p, q, q + n, "beam", v=(0.2, 0.32))
    d.poly([f0 + x, f0 - x, f1 - x, f1 + x], "beam")
    shimenawa(s, d, (-0.88, -0.125, 2.055), (0.88, -0.125, 2.035), 0.020, 0.048, 0.055, (0, -1, 0))


ROOF = [(0.30, 2.800), (0.02, 2.585), (-0.34, 2.385), (-0.74, 2.235), (-1.14, 2.130), (-1.50, 2.065)]        # y, z of the front slope, ridge to eave
ROOF_B = [(0.30, 2.800), (0.62, 2.560), (0.95, 2.375), (1.28, 2.245)]


def hall(S, D, xf, rng):
    """One-bay shrine with the long front slope (一間社流造) on the old plinth: veranda, lattice doors with a weak light behind them, porch with a
    bent beam, rafters, copper roof with billets and crossed finials, rope, bell, offertory box, two paper lanterns (one of them out)."""
    s, d = S.at(xf), D.at(xf)
    # plinth: blocks with a coping, x +-1.45, y -1.4 .. 1.6, top at 0.45 as before
    for (xa, ya), (xb, yb) in (((-1.45, -1.4), (1.45, -1.4)), ((1.45, -1.4), (1.45, 1.6)), ((1.45, 1.6), (-1.45, 1.6)), ((-1.45, 1.6), (-1.45, -1.4))):
        a, b = Vector((xa, ya, 0)), Vector((xb, yb, 0))
        e, L = (b - a).normalized(), (b - a).length
        o = Vector((e.y, -e.x, 0))
        cut = [0.0, L * rng.uniform(0.28, 0.36), L * rng.uniform(0.62, 0.70), L]
        for i in range(3):
            p, q = a + e * cut[i], a + e * cut[i + 1]
            inn = o * -0.03
            s.quad(p + inn - Z * 0.12, q + inn - Z * 0.12, q + inn + Z * 0.33, p + inn + Z * 0.33, "stone", v=(0.0, 0.45))
            s.quad(p + inn + Z * 0.33, q + inn + Z * 0.33, q + Z * 0.33, p + Z * 0.33, "beam", v=(0.2, 0.26))
            s.quad(p + Z * 0.33, q + Z * 0.33, q + Z * 0.435, p + Z * 0.435, "stone", v=(0.5, 0.605))
            s.quad(p + Z * 0.435, q + Z * 0.435, q - o * 0.016 + Z * 0.45, p - o * 0.016 + Z * 0.45, "tread", u=MOSSY + 0.3, v=(0.0, 0.06))
    for i in range(3):
        for j in range(3):                                                              # paving of the top, nine slabs
            x0, y0 = -1.434 + 0.956 * i, -1.384 + 0.99 * j
            s.quad((x0, y0, 0.45), (x0 + 0.956, y0, 0.45), (x0 + 0.956, y0 + 0.99, 0.45), (x0, y0 + 0.99, 0.45), "tread", u=MOSSY + 0.01, v=(0.0, 1.0) if (i + j) % 2 else (1.0, 0.0))
    # body: x +-0.72, y -0.36 .. 0.98, floor at 0.74, walls up to 1.98; a dark skirt under the floor
    X, Y0, Y1, F, H = 0.72, -0.36, 0.98, 0.74, 1.98
    c = [(-X, Y0), (X, Y0), (X, Y1), (-X, Y1)]
    for i in range(4):
        p, q = Vector((*c[i], 0)), Vector((*c[(i + 1) % 4], 0))
        s.quad(p * 0.9 + Z * 0.45, q * 0.9 + Z * 0.45, q * 0.9 + Z * F, p * 0.9 + Z * F, "beam", v=(0.42, 0.50))
        if i == 0:
            continue                                                                     # the front is made of doors
        for k in range(3):
            z0, z1 = F + (H - F) * k / 3, F + (H - F) * (k + 1) / 3
            s.quad(p + Z * z0, q + Z * z0, q + Z * z1, p + Z * z1, "wood", v=(0.02, 0.86))
    for x, y in c:                                                                       # corner posts, sill and wall plate
        s.bar((x, y, 0.45), (x, y, H + 0.10), 0.11, 0.11, "beam", up=(0, 1, 0), ends=False)
    for z, h in ((F + 0.02, 0.09), (1.86, 0.10), (2.02, 0.10)):
        for i in range(4):
            p, q = Vector((*c[i], z)), Vector((*c[(i + 1) % 4], z))
            e = (q - p).normalized() * 0.10
            s.bar(p - e, q + e, 0.13, h, "beam", ends=True)
    # doors
    s.quad((-0.56, Y0 + 0.09, F + 0.06), (0.56, Y0 + 0.09, F + 0.06), (0.56, Y0 + 0.09, 1.81), (-0.56, Y0 + 0.09, 1.81), "beam", v=(0.40, 0.48))
    d.cell((-0.54, Y0 + 0.055, F + 0.08), (0.54, Y0 + 0.055, F + 0.08), (0.54, Y0 + 0.055, 1.80), (-0.54, Y0 + 0.055, 1.80), "glow", mat=GLOW)
    for g in (-1, 1):
        s.quad((g * 0.615 - 0.055, Y0 + 0.005, F), (g * 0.615 + 0.055, Y0 + 0.005, F), (g * 0.615 + 0.055, Y0 + 0.005, 1.86), (g * 0.615 - 0.055, Y0 + 0.005, 1.86), "wood", v=(0.05, 0.27))
        x0, x1 = (g * 0.012, g * 0.555)
        xa, xb = min(x0, x1), max(x0, x1)
        y = Y0 + 0.012
        zb, zt = F + 0.07, 1.81
        for x in (xa + 0.028, xb - 0.028):
            d.bar((x, y, zb), (x, y, zt), 0.056, 0.034, "beam", up=(0, 1, 0), ends=False)
        for z in (zb + 0.03, zb + 0.30, zt - 0.03):
            d.bar((xa + 0.05, y, z), (xb - 0.05, y, z), 0.032, 0.056, "beam", ends=False)
        d.quad((xa + 0.05, y - 0.002, zb + 0.05), (xb - 0.05, y - 0.002, zb + 0.05), (xb - 0.05, y - 0.002, zb + 0.28), (xa + 0.05, y - 0.002, zb + 0.28), "wood", v=(0.03, 0.47))
        nb = 8
        for k in range(nb):                                                              # the lattice: upright laths, two rails behind them
            x = xa + 0.056 + (xb - xa - 0.112) * (k + 0.5) / nb
            d.bar((x, y, zb + 0.32), (x, y, zt - 0.05), 0.020, 0.022, "beam", up=(0, 1, 0), ends=False, skip=(2,))
        for z in (zb + 0.55, zb + 0.78):
            d.bar((xa + 0.05, y + 0.012, z), (xb - 0.05, y + 0.012, z), 0.012, 0.020, "beam", ends=False, skip=(3,))
    d.box((0.03, Y0 - 0.012, 1.30), (0.075, 0.03, 0.05), "beam", top="beam")                  # the lock
    # veranda on short posts, two steps up to it
    s.quad((-1.13, -0.76, F), (1.13, -0.76, F), (1.13, Y0 - 0.04, F), (-1.13, Y0 - 0.04, F), "wood", v=(0.02, 0.76))
    for g in (-1, 1):
        q = [(g * 0.76, Y0 - 0.04, F), (g * 1.13, Y0 - 0.04, F), (g * 1.13, 0.98, F), (g * 0.76, 0.98, F)]
        q = q if g > 0 else [q[1], q[0], q[3], q[2]]
        s.quad(q[1], q[2], q[3], q[0], "wood", v=(0.02, 0.72))
        s.bar((g * 1.13, -0.76, F - 0.045), (g * 1.13, 0.98, F - 0.045), 0.06, 0.09, "beam", skip=(2,))
        for y in (-0.70, 0.15, 0.92):
            s.bar((g * 1.07, y, 0.45), (g * 1.07, y, F - 0.05), 0.08, 0.08, "beam", up=(0, 1, 0), ends=False)
    s.bar((-1.16, -0.76, F - 0.045), (1.16, -0.76, F - 0.045), 0.06, 0.09, "beam", skip=(2,))
    for y, z in ((-0.93, 0.645), (-1.08, 0.545)):
        s.bar((-0.48, y, z), (0.48, y, z), 0.17, 0.05, "wood")
    for g in (-1, 1):                                                                      # railing posts at the front corners and one rail to the wall
        s.bar((g * 1.07, -0.70, F), (g * 1.07, -0.70, F + 0.36), 0.06, 0.06, "beam", up=(0, 1, 0))
        for z in (0.16, 0.30):
            d.bar((g * 1.07, -0.70, F + z), (g * 1.07, 0.90, F + z), 0.035, 0.04, "beam", ends=False)
            d.bar((g * 1.10, -0.70, F + z), (g * 0.60, -0.70, F + z), 0.035, 0.04, "beam")
        d.bar((g * 0.60, -0.70, F), (g * 0.60, -0.70, F + 0.34), 0.045, 0.045, "beam", up=(0, 1, 0))
    # porch: two posts on stones, bent beam with noses, curved ties back to the body
    for g in (-1, 1):
        s.box((g * 0.82, -0.98, 0.475), (0.22, 0.22, 0.06), "stone", v=(0.5, 0.56))
        s.bar((g * 0.82, -0.98, 0.50), (g * 0.82, -0.98, 2.02), 0.105, 0.105, "beam", up=(0, 1, 0), ends=False)
        pts = [Vector((g * 0.82, -0.95, 1.84)), Vector((g * 0.80, -0.70, 1.965)), Vector((g * 0.77, -0.42, 1.945))]
        for p, q in zip(pts, pts[1:]):
            d.bar(p, q, 0.075, 0.13, "beam", ends=False)
        d.bar((g * 0.86, -0.98, 1.835), (g * 1.03, -0.98, 1.875), 0.085, 0.13, "beam")       # nose
        s.box((g * 0.82, -0.98, 2.045), (0.20, 0.20, 0.08), "beam", top="beam", v=(0.1, 0.4))
    arch = [(-0.80, 1.815), (-0.45, 1.850), (0.0, 1.862), (0.45, 1.850), (0.80, 1.815)]
    for (xa, za), (xb, zb) in zip(arch, arch[1:]):
        s.bar((xa, -0.98, za), (xb, -0.98, zb), 0.095, 0.155, "beam", ends=False)
    s.bar((-1.12, -0.98, 2.115), (1.12, -0.98, 2.115), 0.10, 0.09, "beam")                   # purlin
    for g in (-1, 1):                                                                       # frog leg strut
        d.bar((g * 0.035, -0.98, 2.055), (g * 0.17, -0.98, 1.965), 0.06, 0.055, "beam", ends=False)
    # roof: curved skin, the ends of the eaves lifted a little, 9 cm thick
    XR = 1.24

    def rp(t, y, z, eave):
        x = XR * t * (1.0 + 0.03 * eave)
        return Vector((x, y - 0.03 * eave * t * t if y < 0.3 else y + 0.03 * eave * t * t, z + 0.065 * eave * abs(t) ** 3))
    NX = 6
    for prof, front in ((ROOF, True), (ROOF_B, False)):
        m = len(prof) - 1
        for i in range(m):
            (ya, za), (yb, zb) = prof[i], prof[i + 1]
            ea, eb = i / m, (i + 1) / m
            for k in range(NX):
                t0, t1 = -1 + 2 * k / NX, -1 + 2 * (k + 1) / NX
                q = [rp(t0, yb, zb, eb), rp(t1, yb, zb, eb), rp(t1, ya, za, ea), rp(t0, ya, za, ea)]
                uu = 0.3 + 0.413 * k + (0.7 if i % 2 else 0)
                s.quad(*(q if front else [q[1], q[0], q[3], q[2]]), "copper", u=uu)
                lo = [p - Z * 0.085 for p in q]
                s.quad(*([lo[1], lo[0], lo[3], lo[2]] if front else lo), "beam", v=(0.5, 0.95))
        yb, zb = prof[-1]
        for k in range(NX):                                                                  # eave edge: copper over boards
            t0, t1 = -1 + 2 * k / NX, -1 + 2 * (k + 1) / NX
            p, q = rp(t0, yb, zb, 1.0), rp(t1, yb, zb, 1.0)
            if not front:
                p, q = q, p
            s.quad(p - Z * 0.040, q - Z * 0.040, q, p, "copper", v=(0.02, 0.10))
            s.quad(p - Z * 0.085, q - Z * 0.085, q - Z * 0.040, p - Z * 0.040, "wood", v=(0.1, 0.2))
        for i in range(m):                                                                   # gable boards
            (ya, za), (yb, zb) = prof[i], prof[i + 1]
            for g in (-1, 1):
                a, b = rp(g, ya, za, i / m), rp(g, yb, zb, (i + 1) / m)
                q = [b - Z * 0.17, a - Z * 0.17, a + Z * 0.012, b + Z * 0.012]
                if (g > 0) != front:
                    q = [q[1], q[0], q[3], q[2]]
                o = Vector((g * 0.022, 0, 0))
                s.quad(*[p + o for p in q], "beam", v=(0.05, 0.75))
                r = [q[1] - o, q[0] - o, q[3] - o, q[2] - o]
                s.quad(*r, "beam", v=(0.05, 0.75))
                s.quad(q[0] - o, q[1] - o, q[1] + o, q[0] + o, "beam", v=(0.3, 0.5))
        nr = 12
        for k in range(nr):                                                                  # rafters under the eaves
            t = -0.93 + 1.86 * k / (nr - 1)
            seg = prof[-3:] if front else prof[-2:]
            e0 = (m - len(seg) + 1) / m
            P = [rp(t, y, z, min(1.0, e0 + j / m)) - Z * 0.108 for j, (y, z) in enumerate(seg)]
            P[-1] += (P[-2] - P[-1]).normalized() * 0.07
            for a, b in zip(P, P[1:]):
                d.bar(a, b, 0.042, 0.045, "beam", ends=False, skip=(2,))
            e = P[-1]
            y_ = -1 if front else 1
            q = [e + Vector((-0.021 * -y_, 0, -0.022)), e + Vector((0.021 * -y_, 0, -0.022)), e + Vector((0.021 * -y_, 0, 0.022)), e + Vector((-0.021 * -y_, 0, 0.022))]
            d.poly(q, "wood", v0=0.8)
    for g in (-1, 1):                                                                        # gable walls and the pendant under the ridge
        w = [(g * X, Y0 - 0.02, 2.05), (g * X, Y1 + 0.02, 2.05), (g * X, 0.62, 2.47), (g * X, 0.30, 2.71), (g * X, 0.02, 2.50), (g * X, -0.34, 2.30)]
        s.poly(w if g > 0 else w[::-1], "wood", v0=0.4)
        x = g * (XR + 0.045)
        q = [(x, 0.30, 2.48), (x, 0.375, 2.56), (x, 0.355, 2.66), (x, 0.30, 2.70), (x, 0.245, 2.66), (x, 0.225, 2.56)]
        d.poly(q if g > 0 else q[::-1], "beam", v0=0.3)
        d.poly((q if g < 0 else q[::-1]), "beam", v0=0.3)
    # ridge box, billets, crossed finials: the outline that says shrine
    s.bar((-1.27, 0.30, 2.845), (1.27, 0.30, 2.845), 0.21, 0.15, "copper", u=0.2)
    s.bar((-1.31, 0.30, 2.935), (1.31, 0.30, 2.935), 0.30, 0.035, "copper", u=1.2)
    for x in (-0.72, 0.0, 0.72):
        s.tube([(x, 0.05, 3.005), (x, 0.10, 3.005), (x, 0.50, 3.005), (x, 0.55, 3.005)], [0.045, 0.058, 0.058, 0.045], 7, "beam")
        for y, f in ((0.05, -1), (0.55, 1)):
            q = [(x + math.cos(2 * math.pi * k / 7) * 0.045, y, 3.005 + math.sin(2 * math.pi * k / 7) * 0.045) for k in range(7)]
            s.poly(q if f < 0 else q[::-1], "wood", v0=0.7)
    for g in (-1, 1):
        for f in (-1, 1):
            a = Vector((g * 1.17 + f * 0.017, 0.30 - f * 0.27, 2.83))
            b = Vector((g * 1.17 + f * 0.017, 0.30 + f * 0.34, 3.46))
            s.bar(a, b, 0.032, 0.085, "beam", up=(0, -f, 1))
    # rope with paper across the porch, bell and its rope, the two lanterns
    shimenawa(s, d, (-0.79, -1.065, 1.735), (0.79, -1.065, 1.735), 0.022, 0.062, 0.030, (0, -1, 0), n_shide=4, tassels=3)
    d.at(lambda p: xf((p[0], p[1] - 1.20, p[2] + 1.905))).lathe([(0.0, -0.085), (0.052, -0.072), (0.082, -0.020), (0.076, 0.030), (0.040, 0.070), (0.0, 0.082)], 8, "beam", smooth=True, top=False)
    d.bar((0, -1.20, 1.97), (0, -1.20, 2.03), 0.02, 0.02, "beam", up=(0, 1, 0), ends=False)
    k = 6
    d.tube([(0.004 * math.sin(i * 1.3), -1.215 - 0.004 * i, 1.83 - 1.13 * i / k) for i in range(k + 1)], [0.027, 0.029, 0.029, 0.030, 0.030, 0.031, 0.026], 7, cell="bellrope",
           reps=0.62, mat=CLOTH, cols=[(0.9, 1.0 - 0.35 * i / k, 1.0) for i in range(k + 1)])
    for i in range(6):                                                                       # tassel of the bell rope
        a0, a1 = 2 * math.pi * i / 6, 2 * math.pi * (i + 1) / 6
        o = Vector((0.003, -1.24, 0.70))
        q = [o + Vector((math.cos(a) * r, math.sin(a) * r, z)) for a, r, z in ((a0, 0.050, -0.15), (a1, 0.050, -0.15), (a1, 0.024, 0.02), (a0, 0.024, 0.02))]
        ln = [tuple((d.xf(Vector((math.cos(a), math.sin(a), 0.1))) - d.xf((0, 0, 0))).normalized()) for a in (a0, a1, a1, a0)]
        d.cell(*q, "bellrope", (0.1, 0.70, 0.9, 0.98), mat=CLOTH, ln=ln, col=[(0.8, 0.55, 1), (0.8, 0.55, 1), (0.8, 0.65, 1), (0.8, 0.65, 1)])
    for x, cell, mat in ((-1.03, "chochin", GLOW), (1.03, "chochin_old", MAT)):
        paper_lantern(d, (x, -1.12, 1.645), cell, mat)


def paper_lantern(D, c, cell, mat, h=0.36, r=0.125):
    """Paper lantern on a hook, letters to the front: black rings above and below, the paper bellied between them."""
    c = Vector(c)
    n, m = 10, 6
    o = D.xf((0, 0, 0))

    def R(f):
        return r * (0.62 + 0.38 * math.sin(math.pi * (0.10 + 0.80 * f)) ** 0.8)
    for i in range(m):
        for j in range(n):
            q, uv, ln = [], [], []
            for ii, jj in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
                f, a = ii / m, 2 * math.pi * jj / n + math.pi / 2
                v = Vector((math.cos(a), math.sin(a), 0))
                q.append(c + v * R(f) + Z * (h * (f - 0.5)))
                uv.append(cell_uv(cell, jj / n, f))
                ln.append(tuple((D.xf(v + Z * (0.9 * (f - 0.5))) - o).normalized()))
            D.face(q, uv, mat, ln)
    for z, f, rr in ((-h / 2, -1, R(0)), (h / 2, 1, R(1))):
        q = [c + Vector((math.cos(2 * math.pi * k / n) * rr, math.sin(2 * math.pi * k / n) * rr, z)) for k in range(n)]
        D.poly(q if f > 0 else q[::-1], "beam", v0=0.45)
    D.bar(c + Z * (h / 2), c + Z * (h / 2 + 0.155), 0.008, 0.008, "beam", up=(0, 1, 0), ends=False)


def offertory(S, D, xf):
    """Offertory box 0.72 x 0.44 x 0.47 on the old spot: planks, posts at the corners, slats that let a coin through, 奉納 on the front."""
    s, d = S.at(xf), D.at(xf)
    y0, y1, x, z0, z1 = -1.95, -1.55, 0.34, 0.05, 0.44
    s.cell((-x, y0, z0), (x, y0, z0), (x, y0, z1), (-x, y0, z1), "hono")
    for a, b in (((x, y0), (x, y1)), ((x, y1), (-x, y1)), ((-x, y1), (-x, y0))):
        s.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), "wood", v=(0.0, 0.78))
    s.quad((-x, y0, z1 - 0.07), (x, y0, z1 - 0.07), (x, y1, z1 - 0.07), (-x, y1, z1 - 0.07), "beam", v=(0.42, 0.47))
    for g in (-1, 1):
        for y in (y0, y1):
            s.bar((g * x, y, -0.03), (g * x, y, z1 + 0.02), 0.05, 0.05, "beam", up=(0, 1, 0))
        s.bar((g * x, y0 - 0.02, z1 + 0.01), (g * x, y1 + 0.02, z1 + 0.01), 0.06, 0.045, "beam")
    for y in (y0, y1):
        s.bar((-x, y, z1 + 0.01), (x, y, z1 + 0.01), 0.06, 0.045, "beam", ends=False)
        s.bar((-x, y, z0 + 0.02), (x, y, z0 + 0.02), 0.055, 0.05, "beam", ends=False)
    for k in range(6):
        y = y0 + (y1 - y0) * (k + 1) / 7
        p, q = Vector((-x, y, z1 + 0.005)), Vector((x, y, z1 + 0.005))
        e, t = Vector((0, 0.020, -0.018)), Vector((0, 0, 0.018))
        d.quad(p + Vector((0, -0.020, -0.018)), q + Vector((0, -0.020, -0.018)), q + t, p + t, "beam", v=(0.1, 0.2))
        d.quad(q + e, p + e, p + t, q + t, "beam", v=(0.6, 0.7))


def tree_rope(D, M, trunk, rng):
    """The old tree behind the hall wears a rope with paper (御神木)."""
    x, y = trunk["pos"]
    r = trunk["trunk_radius"] / 1.25 * 1.08
    z = trunk["ground_y"] + 1.52
    n = 12
    pts = [Vector((x + math.cos(2 * math.pi * k / n) * (r + 0.025), y + math.sin(2 * math.pi * k / n) * (r + 0.025), z + 0.05 * math.sin(2 * math.pi * k / n + 0.7))) for k in range(n + 1)]
    D.tube(pts, [0.036] * (n + 1), 6, "rope")
    for k in range(6):
        a = 2 * math.pi * (k + 0.3) / 6
        o = Vector((math.cos(a), math.sin(a), 0))
        shide(D, Vector((x, y, z - 0.03 + 0.05 * math.sin(a + 0.7))) + o * (r + 0.065), (-o.y, o.x, 0), o, w=0.085, h=0.11)


def rail(D, M, perp):
    """Hand rail of galvanised pipe on the right of the climb, bolted to the cheek wall. Both ends are bent down to the ground and are the first and
    the last post (until r8 they stopped in the air beside a post); every post stands on a bolted plate in a collar of mortar."""
    S0, d = M.stairs_from, M.stair_dir
    k = M.h_shrine / M.stair_run

    def P(t, up):
        q = S0 + d * t + perp * (STEP_W / 2 + CHEEK / 2)
        return Vector((q.x, q.y, max(0.0, min(M.h_shrine, k * t)) + up))
    t1 = M.stair_run - 0.05
    foot = lambda t: min(M.h_top_stairs, max(0.0, M.h_top_stairs / M.stair_run * t) + 0.20) - k * max(0.0, min(M.stair_run, t))            # noqa: E731   the coping over the line of P
    ends = (0.0, t1 + 0.24)
    for _ in range(6):                                                                       # the numbers of everything that follows stay
        D.rng.uniform(0, 3)
    D = Trim(D.mb, D.xf, random.Random("nature:shrine:rail"))
    line = [P(ends[0], foot(0.0) - 0.05), P(ends[0], 0.78), P(0.03, 0.87), P(0.12, 0.92)] + [P(0.12 + (t1 - 0.12) * i / 7, 0.92) for i in range(1, 8)] + [P(t1 + 0.17, 0.92), P(ends[1], 0.84), P(ends[1], foot(ends[1]) - 0.05)]
    D.tube(line, [0.021] * len(line), 6, cell="metal", reps=0.55)
    for i in range(1, 4):
        t = 0.05 + (t1 - 0.05) * i / 4
        D.tube([P(t, foot(t) - 0.05), P(t, 0.92)], [0.017, 0.017], 5, cell="metal", reps=0.95)
    for t in (ends[0], *(0.05 + (t1 - 0.05) * i / 4 for i in range(1, 4)), ends[1]):
        a, b = P(t - 0.055, foot(t - 0.055)), P(t + 0.055, foot(t + 0.055))
        D.bar(a + Z * 0.006, b + Z * 0.006, 0.13, 0.030, "stone", v=0.6)
        D.tube([(a + b) / 2 + Z * 0.016, (a + b) / 2 + Z * 0.038], [0.045, 0.026], 6, cell="metal", reps=0.3)


def build(M, trunks, frame):
    """All objects of the chunk. frame = nature_mound.frame. Returns (objects, stats)."""
    rng = random.Random("nature:shrine")
    ident = lambda p: Vector(p)                                                            # noqa: E731
    sm, dm = NL.MB(), NL.MB()
    S, D = Trim(sm, ident, rng), Trim(dm, ident, rng)
    S0, d = M.stairs_from, M.stair_dir
    perp = Vector((d.y, -d.x))
    fac = (90.0 - math.degrees(math.atan2(d.y, d.x))) % 360
    n = max(6, int(round(M.h_top_stairs / 0.2)))
    rise, run = M.h_top_stairs / n, M.stair_run / n
    for i in range(n):
        r = random.Random("nature:mound:step:%d" % i)
        c = S0 + d * (run * (i + 0.5)) + perp * r.uniform(-0.008, 0.008)
        step(S, frame((c.x, c.y, 0.0), fac + 180.0 + r.uniform(-0.5, 0.5)), rise * (i + 1), rise + 0.03, run, r.randrange(4), r)
    tri = {"steps": sm.tris()}
    # cheek walls: coping stones along the slope, field stones under them
    k = M.h_top_stairs / M.stair_run
    for g in (-1, 1):
        o = perp * g
        inner, outer = STEP_W / 2 + 0.004, STEP_W / 2 + CHEEK

        def C(t, lat, z):
            q = S0 + d * t + o * lat
            return Vector((q.x, q.y, z))

        def ztop(t):
            return min(M.h_top_stairs, max(0.0, k * t) + 0.20)
        t = -0.10
        while t < M.stair_run + 0.35:                                                         # coping blocks 0.5-0.8 m
            t2 = min(t + rng.uniform(0.5, 0.8), M.stair_run + 0.45)
            j = rng.uniform(-0.012, 0.012)
            za, zb = ztop(t) + j, ztop(t2) + j
            a, b, e, f = C(t + 0.006, inner, za), C(t2 - 0.006, inner, zb), C(t2 - 0.006, outer + 0.03, zb), C(t + 0.006, outer + 0.03, za)
            uu = MOSSY + rng.uniform(0, 0.3) / 0.3 * (0.96 - (b - a).length)                       # the mossy part of the row is 0.98 m long
            along = (b - a).normalized()
            top = [a, f, e, b] if g < 0 else [a, b, e, f]
            if NL.poly_normal(top).z < 0:
                top = top[::-1]
            S.face(top, [row_uv("tread", uu + (p - a).dot(along), 0.04 + 0.92 * (t * 7 % 1) * 0.55 + (p - a).dot(Vector((o.x, o.y, 0))) * PPM / ROWS["tread"][1]) for p in top])
            for p, q in ((a, b), (e, f), (f, a), (b, e)):
                h = 0.38 if p is a else 0.20                                                  # beside the treads down behind them: see INNER below
                quad = [p - Z * h, q - Z * h, q, p]
                mid = (p + q) / 2 - (a + b + e + f) / 4
                if NL.poly_normal(quad).dot(mid) < 0:
                    quad = [quad[1], quad[0], quad[3], quad[2]]
                S.quad(*quad, "stone", v=(0.65 - h, 0.65))
            t = t2
        a, b = S0 + d * -0.08 + o * outer, S0 + d * (M.stair_run + 0.3) + o * outer
        L = (b - a).length
        ground = lambda s, g=g: (M.height(tuple(S0 + d * (s - 0.08) + perp * g * (outer + 0.12))))      # noqa: E731
        hi = lambda s: ztop(s - 0.08) - 0.19                                                     # noqa: E731
        lo = lambda s: min(ground(s), hi(s))                                                     # noqa: E731
        if g > 0:
            field_stones(S, tuple(a), tuple(b), lo, hi, tuple(o), 0.33, rng)
        else:
            field_stones(S, tuple(b), tuple(a), lambda s: lo(L - s), lambda s: hi(L - s), tuple(o), 0.46, rng)
        # INNER: the side of the coping beside the treads is one face that goes on behind them. There was a second sheet under it, 2 mm further out and
        # hidden by the treads over its whole height; the side of the coping, 0.20 m high, was too narrow for texels of its own (IwLightmapUv.ThinWidth)
        # and read the light of that hidden sheet: a grey-blue strip along the warm stone (C5C-4, FR-640).
        for _ in range(10):                                                                  # the numbers of everything that follows stay
            S.rng.uniform(0, 4)
    tri["cheeks"] = sm.tris()
    # the dry stone wall under the cut edge of the mound on both sides of the steps
    tri["wall"] = edge_wall(S, M, perp, rng)
    tp = M.stair_top + d * 0.7
    torii(S, D, frame((tp.x, tp.y, M.height(tuple(tp))), M.facing))
    xf = frame((M.shrine.x, M.shrine.y, M.h_shrine), M.facing)
    hall(S, D, xf, rng)
    offertory(S, D, xf)
    for x, lean, jewel, turn in ((-1.45, (0.030, 0.012), True, 0.05), (1.45, (-0.022, 0.040), False, -0.16)):

        def lx(p, x=x, lean=lean):
            p = Vector(p)
            return xf((p.x + x + lean[0] * p.z, p.y - 2.2 + lean[1] * p.z, p.z))
        stone_lantern(S, lx, rng, jewel, turn)
    for i in range(2):                                                                        # stepping stones torii -> box
        p = tp + d * (0.4 + 0.46 * i)
        S.at(frame((p.x, p.y, M.height(tuple(p)) + 0.02), M.facing + (-3, 4)[i])).box((0, 0, 0.0), (0.9, 0.42, 0.1), "stone", top_u=0.3 + 1.5 * i, bevel=0.015)
    # a squared stone let into the bank: the wooden lantern of package P1 stands on it (lights_r2.py, lamp_g2_shrine_top; the bank falls 0.3 m under its foot)
    p = S0 + d * 4.75 - perp * 1.40
    Trim(sm, ident, random.Random("nature:shrine:lampbase")).at(frame((p.x, p.y, 4.35), M.facing)).box((0, 0, 0), (0.44, 0.44, 0.37), "stone", bevel=0.02)
    memorial(S, frame((M.memorial.x, M.memorial.y, M.h_memorial), M.facing))
    # three old wayside stones that somebody once carried up here, on the right behind the torii post, looking at the steps
    f2 = M.facing
    for x, y, kind, h, turn, lean in ((1.98, -2.62, "koshin", 0, 8, (0.045, 0.03)), (2.42, -2.30, "jizo", 0.62, 14, (-0.03, 0.05)), (2.80, -2.02, "jizo", 0.46, 24, (0.09, -0.02))):
        q = xf((x, y, 0))
        base = frame((q.x, q.y, M.height((q.x, q.y)) + 0.02), f2 - turn)

        def lf(p, base=base, lean=lean):
            p = Vector(p)
            return base((p.x + lean[0] * p.z, p.y + lean[1] * p.z, p.z))
        if kind == "koshin":
            koshin(S, lf, rng)
        else:
            js = S.at(lf)
            jizo(js, lf, h, rng)
    old = [t for t in trunks if t["kind"] == "broadleaf"]
    v = [(Vector(t["pos"]) - M.shrine) for t in old]
    best = min(range(len(old)), key=lambda i: (v[i] - (d * 5.0 + perp * 2.4)).length)
    tree_rope(D, M, old[best], rng)
    rail(D, M, perp)
    # cloth faces that the solid builder made (bibs) belong to the detail object
    move = [i for i, m_ in enumerate(sm.mats) if m_ == CLOTH]
    for i in move:
        dm.face([dm.v(sm.co[a]) for a in sm.faces[i]], sm.uvs[i], CLOTH, sm.lnor[i], sm.cols[i])
    keep = [i for i in range(len(sm.faces)) if sm.mats[i] != CLOTH]
    for a in ("faces", "uvs", "mats", "lnor", "cols"):
        setattr(sm, a, [getattr(sm, a)[i] for i in keep])
    tri.update(solid=sm.tris(), detail=dm.tris(), tree=old[best]["id"])
    lamp = xf((-1.03, -1.12, 1.645))
    return [sm.to_object("Nature_Shrine"), dm.to_object("Nature_Shrine_detail")], tri, lamp


def edge_wall(S, M, perp, rng):
    """Where the steps cut into the mound its edge stands up to 3.7 m sheer: field stones along the outline until the bank is under 0.5 m."""
    poly = [Vector(p) for p in M.outline]
    cen = sum(poly, Vector((0, 0))) / len(poly)
    f0 = S.mb.tris()
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        d = (b - a).normalized()
        out = Vector((d.y, -d.x))
        if (cen - a).dot(out) > 0:
            out = -out
        L = (b - a).length

        def top(s, a=a, d=d, out=out):
            return M.height(tuple(a + d * s - out * 0.05)) + 0.06
        ss = [L * j / int(L / 0.25) for j in range(int(L / 0.25) + 1)]
        for g in (-1, 1):
            q = [s for s in ss if top(s) > 0.45 and (a + d * s - M.stairs_from).length < 7.0 and g * (a + d * s - M.stairs_from).dot(perp) > STEP_W / 2 + CHEEK - 0.05 and abs((a + d * s - M.stairs_from).dot(perp)) < 4.5]
            if len(q) < 3:
                continue
            p0, p1 = a + d * q[0], a + d * q[-1]
            if out.dot(Vector((-d.y, d.x))) > 0:                                             # seen from outside the line has to run to the right
                p0, p1 = p1, p0
            e = (p1 - p0).normalized()
            hgt = lambda s, p0=p0, e=e, out=out: M.height(tuple(p0 + e * s - out * 0.05)) + 0.06      # noqa: E731
            wlib.log("edge wall", i, g, "len %.1f" % (p1 - p0).length, "top %.1f..%.1f" % (hgt(0), hgt((p1 - p0).length)))
            field_stones(S, tuple(p0 + out * 0.02), tuple(p1 + out * 0.02), lambda s: 0.0, hgt, tuple(out), 0.40 if g > 0 else 0.55, rng)
    return S.mb.tris() - f0
