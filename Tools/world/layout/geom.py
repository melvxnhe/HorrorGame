"""geom.py - small 2D geometry helpers for the Iwatsuki layout (owner: layout).

World grid of WORLD.md: x east, z north, metres. Bearings are compass degrees (0 = north, 90 = east).
Pure numpy, no shapely (not in the bpy venv).
"""
import math

import numpy as np


def bdir(b):
    """Unit vector (x, z) for compass bearing b."""
    r = math.radians(b)
    return np.array([math.sin(r), math.cos(r)])


def bearing_of(v):
    return (math.degrees(math.atan2(v[0], v[1])) + 360.0) % 360.0


def norm_b(b):
    return round((b + 360.0) % 360.0, 2)


class Frame:
    """Straight local frame: a along the bearing, o to the RIGHT (bearing + 90)."""

    def __init__(self, origin, bearing):
        self.o = np.array(origin, float)
        self.b = bearing
        self.d = bdir(bearing)
        self.n = bdir(bearing + 90.0)

    def __call__(self, a, off=0.0):
        return self.o + a * self.d + off * self.n

    def inv(self, p):
        v = np.asarray(p, float) - self.o
        return float(v @ self.d), float(v @ self.n)


def fillet(pts, radius, steps=6):
    """Round every interior corner of a polyline with a quadratic Bezier of tangent length ~ radius*tan(turn/2)."""
    pts = [np.asarray(p, float) for p in pts]
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u1 = (b - a) / np.linalg.norm(b - a)
        u2 = (c - b) / np.linalg.norm(c - b)
        cosang = float(np.clip(u1 @ u2, -1, 1))
        turn = math.acos(cosang)
        if turn < 1e-3:
            out.append(b)
            continue
        L = min(radius * math.tan(turn / 2), 0.45 * np.linalg.norm(b - a), 0.45 * np.linalg.norm(c - b))
        t1, t2 = b - u1 * L, b + u2 * L
        for k in range(steps + 1):
            s = k / steps
            out.append((1 - s) ** 2 * t1 + 2 * (1 - s) * s * b + s * s * t2)
    out.append(pts[-1])
    return out


class Poly:
    """Polyline with arc-length access."""

    def __init__(self, pts):
        self.p = np.array([np.asarray(q, float) for q in pts])
        seg = np.diff(self.p, axis=0)
        self.seglen = np.linalg.norm(seg, axis=1)
        self.cum = np.concatenate([[0.0], np.cumsum(self.seglen)])
        self.length = float(self.cum[-1])

    def at(self, s):
        s = min(max(s, 0.0), self.length)
        i = int(np.searchsorted(self.cum, s, side="right") - 1)
        i = min(max(i, 0), len(self.seglen) - 1)
        t = (s - self.cum[i]) / max(self.seglen[i], 1e-9)
        p = self.p[i] + t * (self.p[i + 1] - self.p[i])
        tan = (self.p[i + 1] - self.p[i]) / max(self.seglen[i], 1e-9)
        return p, tan

    def right(self, s):
        _, t = self.at(s)
        return np.array([t[1], -t[0]])


def rect_poly(center, size, facing):
    """Footprint corners. size = [width along the front, depth]; the front points to bearing `facing`."""
    w, d = size
    f = bdir(facing)
    r = bdir(facing + 90.0)
    c = np.asarray(center, float)
    return np.array([c + f * d / 2 + r * w / 2, c + f * d / 2 - r * w / 2,
                     c - f * d / 2 - r * w / 2, c - f * d / 2 + r * w / 2])


def point_in_poly(pt, poly):
    x, z = pt
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if (zi > z) != (zj > z):
            xc = (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi
            if x < xc:
                inside = not inside
        j = i
    return inside


def points_in_poly(pts, poly):
    pts = np.asarray(pts, float)
    x, z = pts[:, 0], pts[:, 1]
    inside = np.zeros(len(pts), bool)
    poly = np.asarray(poly, float)
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        cond = (zi > z) != (zj > z)
        xc = (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi
        inside ^= cond & (x < xc)
        j = i
    return inside


def _seg_inter(p1, p2, q1, q2):
    def cr(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2 = cr(q1, q2, p1), cr(q1, q2, p2)
    d3, d4 = cr(p1, p2, q1), cr(p1, p2, q2)
    return (d1 * d2 < -1e-9) and (d3 * d4 < -1e-9)


def poly_overlap(p, q, shrink=0.05):
    """True if two simple polygons overlap by more than touching (works for concave ones too).
    `shrink` pulls p towards its centroid first so that shared edges count as touching."""
    p = np.asarray(p, float)
    q = np.asarray(q, float)
    if shrink:
        c = p.mean(axis=0)
        v = p - c
        ln = np.linalg.norm(v, axis=1, keepdims=True)
        p = c + v * np.maximum(ln - shrink, 0.01) / np.maximum(ln, 1e-9)
    if (p[:, 0].max() < q[:, 0].min() or q[:, 0].max() < p[:, 0].min() or
            p[:, 1].max() < q[:, 1].min() or q[:, 1].max() < p[:, 1].min()):
        return False
    for i in range(len(p)):
        for j in range(len(q)):
            if _seg_inter(p[i], p[(i + 1) % len(p)], q[j], q[(j + 1) % len(q)]):
                return True
    if points_in_poly(p, q).any() or points_in_poly(q, p).any():
        return True
    return False


def sample_perimeter(poly, step=0.5):
    poly = np.asarray(poly, float)
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        n = max(1, int(np.linalg.norm(b - a) / step))
        for k in range(n):
            out.append(a + (b - a) * k / n)
    return np.array(out)


def signed_dist_to_polyline(pts, line):
    """For each point: (unsigned distance, side) to a polyline; side +1 = left of travel, -1 = right."""
    pts = np.asarray(pts, float)
    A = line[:-1]
    B = line[1:]
    AB = B - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    AP = pts[:, None, :] - A[None, :, :]
    t = np.clip((AP * AB[None]).sum(2) / L2[None], 0, 1)
    C = A[None] + t[..., None] * AB[None]
    D = np.linalg.norm(pts[:, None, :] - C, axis=2)
    k = D.argmin(1)
    dist = D[np.arange(len(pts)), k]
    abk = AB[k]
    apk = AP[np.arange(len(pts)), k]
    cross = abk[:, 0] * apk[:, 1] - abk[:, 1] * apk[:, 0]
    side = np.where(cross > 0, 1, -1)
    return dist, side


def dist_point_polyline(p, line):
    d, _ = signed_dist_to_polyline(np.array([p]), np.asarray(line, float))
    return float(d[0])
