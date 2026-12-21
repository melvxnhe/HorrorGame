"""build_lanes.py - the traffic lane graph of the Iwatsuki world (Living Iwatsuki, stage M0; plan Pillar 3, build prompt 4.2).

Reads Assets/Iwatsuki/Layout/iwatsuki_layout.json (roads, junctions, markings, railway, boundaries, signal props) and
Tools/world/traffic/traffic_config.json (speeds, priorities, closures, vehicle classes), writes
Assets/Iwatsuki/Layout/iwatsuki_lanes.json, the only lane data the runtime (Iwatsuki.IwLaneGraph) reads.

Model (WORLD.md grid: x east, z north, metres; bearings compass degrees):
  nodes       every junction of the layout plus every road end; a road end that lies on another road splits that road there.
  edges       a road piece between two nodes (the road polyline, corners rounded with geom.fillet).
  lanes       one per travel direction and vehicle class on an edge. LEFT-HAND TRAFFIC: a lane runs on the left of the centre
              line in its own direction of travel. Two-lane roads: car lane centre half-way between the centre line and the kerb
              side's edge (inside a painted strip on that side); one-lane roads (lanes == 1): both directions share the
              carriageway (`shared` = the edge id, the runtime lets one direction in at a time), cars keep 0.35 m left.
              Bicycles ride at the left edge (inside the strip when there is one).
  connectors  smooth cubic curves through a node from every incoming lane to every outgoing lane of another edge (no U-turns),
              tagged left / straight / right (left = the short turn in Japan). Where a road ends at a closure the config can ask
              for a turn-round (`turn_rounds`, tagged round): back down the same road, for kei cars and two-wheelers (FR-50).
  stops       per lane, at its distance s: `signal` (stop line of a signal junction, with the signal group), `stop` (止まれ line:
              stop, look, go), `yield` (minor road into a major one without a line), `rail` (before the level crossing,
              Road Traffic Act art. 33), `closure` (end of the road at a full closure).
  conflicts   connector pairs at a node whose paths cross or merge; with `priority` the runtime decides who waits.
  signals     junctions with signal: true get a fixed cycle (traffic_config.json) and the signal head props (layout props
              Prop_TrafficSignalArm / Prop_PedSignal) mapped to their group by facing.
  portals     where vehicles appear and disappear (lane starts / ends at world-edge nodes that the config does not close).

  python3 Tools/world/traffic/build_lanes.py                 # write the JSON + a summary
  python3 Tools/world/traffic/build_lanes.py --preview out.png   # also a top-down preview (needs Pillow)
Deterministic: the same inputs give byte-identical output.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "layout"))
import geom  # noqa: E402

LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
CONFIG = os.path.join(HERE, "traffic_config.json")
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_lanes.json")

NODE_MERGE = 1.0          # road ends closer than this are one node
ON_ROAD = 0.6             # a point this close to a road polyline splits it
SAMPLE = 1.0              # lane polyline spacing (m)
CONN_SAMPLE = 0.5         # connector spacing (m)


def r2(v):
    return round(float(v), 2)


def pts_out(a):
    return [[r2(p[0]), r2(p[1])] for p in a]


def resample(pts, step):
    """Polyline resampled at equal spacing of at most `step` metres (vectorised)."""
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    L = cum[-1]
    if L < 1e-6:
        return np.array([pts[0], pts[-1]], float)
    n = max(1, int(math.ceil(L / step)))
    s = np.linspace(0.0, L, n + 1)
    return np.stack([np.interp(s, cum, pts[:, 0]), np.interp(s, cum, pts[:, 1])], 1)


def offset_left(pts, off):
    """Offset a polyline to the LEFT of its direction by `off` metres (negative = right). Left of (dx, dz) is (-dz, dx)."""
    pts = np.asarray(pts, float)
    n = len(pts)
    out = np.empty_like(pts)
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t1 = pts[i] - pts[i - 1]
            t2 = pts[i + 1] - pts[i]
            t = t1 / max(np.linalg.norm(t1), 1e-9) + t2 / max(np.linalg.norm(t2), 1e-9)
        t = t / max(np.linalg.norm(t), 1e-9)
        out[i] = pts[i] + off * np.array([-t[1], t[0]])
    return out


def cut(pts, s0, s1):
    """Sub-polyline of pts between arc lengths s0 and s1."""
    P = geom.Poly(pts)
    s0 = max(0.0, s0)
    s1 = min(P.length, s1)
    if s1 - s0 < 0.05:
        return None
    out = [P.at(s0)[0]]
    for k in range(1, len(P.p) - 1):
        if s0 < P.cum[k] < s1:
            out.append(P.p[k])
    out.append(P.at(s1)[0])
    return np.array(out)


def project(pts, p):
    """(s, distance) of point p on polyline pts."""
    P = geom.Poly(pts)
    best = (0.0, 1e9)
    for i in range(len(P.p) - 1):
        a, b = P.p[i], P.p[i + 1]
        ab = b - a
        t = float(np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1))
        d = float(np.linalg.norm(a + t * ab - p))
        if d < best[1]:
            best = (P.cum[i] + t * P.seglen[i], d)
    return best


def seg_intersections(A, B):
    """Arc lengths along A where polyline A crosses polyline B."""
    PA = geom.Poly(A)
    out = []
    for i in range(len(A) - 1):
        p, r = A[i], A[i + 1] - A[i]
        for j in range(len(B) - 1):
            q, s = B[j], B[j + 1] - B[j]
            den = r[0] * s[1] - r[1] * s[0]
            if abs(den) < 1e-12:
                continue
            qp = q - p
            t = (qp[0] * s[1] - qp[1] * s[0]) / den
            u = (qp[0] * r[1] - qp[1] * r[0]) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                out.append(PA.cum[i] + t * PA.seglen[i])
    return sorted(out)


def bearing(v):
    return geom.bearing_of(v)


def ang_diff(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def smooth_shift(need, s, slope):
    """A smooth (C1) non-negative shift profile >= need at every station: dilate need by L, then two passes of a moving
    average of width L (a triangle kernel of width 2L, which never drops below the dilated plateau's value at the
    centre). L = max(4 m, peak / slope / 2): easing in and out over about peak/slope metres."""
    need = np.asarray(need, float)
    if need.max() <= 0:
        return np.zeros_like(need)
    Lw = max(4.0, need.max() / slope / 2.0)
    ds = np.abs(s[:, None] - s[None])
    D = np.where(ds <= Lw, need[None], 0.0).max(1)
    for _ in range(2):
        W = (ds <= Lw / 2.0).astype(float)
        D = (W @ D) / W.sum(1)
    return D


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def turn_path(p0, t0, p3, t3, side, delta, R, taper=6.0, step=0.5):
    """A driver's turn: from the lane end p0 (heading t0) ease `delta` metres away from the inner side (side +1 = the turn
    goes left) over a 1:`taper` lateral slope, turn on a circular arc of radius R between the two shifted lane lines,
    ease back onto the outgoing lane line and reach its start p3 (heading t3). None if the arc's tangent points do not
    leave room for the easing on either side."""
    nA = np.array([-t0[1], t0[0]]) * side            # toward the inner side
    nB = np.array([-t3[1], t3[0]]) * side
    a0 = p0 - nA * delta                              # shifted incoming line through a0, direction t0
    b0 = p3 - nB * delta
    den = t0[0] * t3[1] - t0[1] * t3[0]
    if abs(den) < 1e-6:
        return None
    w = b0 - a0
    lam = (w[0] * t3[1] - w[1] * t3[0]) / den
    X = a0 + t0 * lam                                 # corner of the shifted lines
    theta = math.acos(max(-1.0, min(1.0, float(t0 @ t3))))
    T = R * math.tan(theta / 2.0)
    TA, TB = X - t0 * T, X + t3 * T
    ease = max(delta * taper, 0.0)
    la = float((TA - p0) @ t0)
    lb = float((p3 - TB) @ t3)
    if la < ease + 0.25 or lb < ease + 0.25:
        return None
    out = []
    # incoming straight with easing
    for x in np.arange(0.0, la, step):
        f = smoothstep(x / ease) if ease > 1e-6 else 1.0
        out.append(p0 + t0 * x - nA * delta * f)
    # arc: centre on the inner side of the shifted lines
    Cc = TA + nA * R
    v0 = TA - Cc
    n_arc = max(3, int(R * theta / step))
    for k in range(n_arc + 1):
        ang = side * theta * k / n_arc
        c, s_ = math.cos(ang), math.sin(ang)
        out.append(Cc + np.array([c * v0[0] - s_ * v0[1], s_ * v0[0] + c * v0[1]]))
    # outgoing straight with easing back
    for x in np.arange(step, lb + 1e-6, step):
        f = smoothstep((lb - x) / ease) if ease > 1e-6 else 0.0
        out.append(TB + t3 * x + nB * delta * (1.0 - f))       # TB lies on the shifted line: ease back onto the lane
    out[-1] = p3
    return np.array(out)


def round_path(p0, t0, p3, R, a1, b, step=0.25):
    """A turn-round in one go: from the lane end p0 (heading t0) straight on, swing left by the angle a1, round to the right,
    swing back to the left and `b` metres straight to p3 on the opposite lane (heading -t0). All arcs have radius R. The swing
    back follows from the lane distance; None if there is none or the way in would have to run backwards."""
    n = np.array([-t0[1], t0[0]])
    w = p3 - p0
    along, across = float(w @ t0), -float(w @ n)             # across: how far right the opposite lane lies
    c2 = 1.0 + across / (2.0 * R) - math.cos(a1)
    if across <= 0.0 or not 0.0 <= c2 <= 1.0:
        return None
    a2 = math.acos(c2)
    a = along + b - 2.0 * R * (math.sin(a1) - math.sin(a2))
    if a < 0.2:
        return None
    legs = [(a, 0.0), (R * a1, 1.0 / R), (R * (math.pi + a1 + a2), -1.0 / R), (R * a2, 1.0 / R), (b, 0.0)]
    out, x, z, h = [p0], 0.0, 0.0, 0.0                       # x along t0, z to the left, h heading to the left
    for length, k in legs:
        m = max(1, int(math.ceil(length / step)))
        for i in range(1, m + 1):
            d = length * i / m
            if k == 0.0:
                px, pz = x + math.cos(h) * d, z + math.sin(h) * d
            else:
                px, pz = x + (math.sin(h + k * d) - math.sin(h)) / k, z - (math.cos(h + k * d) - math.cos(h)) / k
            if length > 1e-6:
                out.append(p0 + t0 * px + n * pz)
        x, z = float((out[-1] - p0) @ t0), float((out[-1] - p0) @ n)
        h += k * length
    out[-1] = p3
    return np.array(out)


def runs_of(mask, s):
    """[[s0, s1], ...] of the True runs of mask along stations s."""
    out, start = [], None
    for k, m in enumerate(mask):
        if m and start is None:
            start = s[k]
        if not m and start is not None:
            out.append([r2(start), r2(s[k])])
            start = None
    if start is not None:
        out.append([r2(start), r2(s[-1])])
    return out


def cubic(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n + 1)[:, None]
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + (t ** 3) * p3


def closest_on_polyline(P, line):
    """Closest points on polyline `line` for every point of P (vectorised); returns (points, distances)."""
    A, B = line[:-1], line[1:]
    AB = B - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    AP = P[:, None, :] - A[None]
    t = np.clip((AP * AB[None]).sum(2) / L2[None], 0, 1)
    C = A[None] + t[..., None] * AB[None]
    D = np.linalg.norm(P[:, None, :] - C, axis=2)
    k = D.argmin(1)
    idx = np.arange(len(P))
    return C[idx, k], D[idx, k]


def smooth_in_corridor(pts, slack, step=1.0, rounds=60, pin_weight=1.0):
    """Least-curvature path near a cranked centre line (real drivers use the whole carriageway of a narrow lane).
    Minimises the summed squared second differences of the resampled line, end points and end tangents fixed, with a
    weak pull to the original line. Points that ever left the `slack` corridor around the original polyline stay in an
    active set and are pulled (softly, `pin_weight`) to their projection into the corridor; solved again each round.
    A hard pin makes kinks at the pinned points, a soft one lets the curve slide along the corridor edge."""
    base = np.asarray(pts, float)
    p = resample(base, step)
    n = len(p)
    if n < 6:
        return p
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = (1.0, -2.0, 1.0)
    K = D.T @ D
    w = np.full(n, 1e-3)
    w[[0, 1, -2, -1]] = 1e6
    target = p.copy()
    active = np.zeros(n, bool)
    active[[0, 1, -2, -1]] = False
    x = p
    for _ in range(rounds):
        x = np.linalg.solve(K + np.diag(w), w[:, None] * target)
        c, d = closest_on_polyline(x, base)
        active |= d > slack
        active[[0, 1, -2, -1]] = False
        lim = np.minimum(d, slack * 0.97)
        proj = c + (x - c) * (lim / np.maximum(d, 1e-9))[:, None]
        target[active] = proj[active]
        w[active] = pin_weight
    return x


def min_radius(pts):
    """Smallest turning radius along a polyline (circumradius of consecutive point triples of the line resampled every
    0.5 m)."""
    p = resample(pts, 0.5)
    if len(p) < 3:
        return 1e9
    A, B, C = p[:-2], p[1:-1], p[2:]
    ab = np.linalg.norm(B - A, axis=1)
    bc = np.linalg.norm(C - B, axis=1)
    ca = np.linalg.norm(A - C, axis=1)
    area2 = np.abs((B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0]))
    ok = area2 > 1e-6
    if not ok.any():
        return 1e9
    return float((ab[ok] * bc[ok] * ca[ok] / (2 * area2[ok])).min())


class Clearance:
    """Where a vehicle may be: on a road carriageway (centre line +- width/2, any road of the layout) and off every
    obstacle of check_walkable.py's raster (buildings, walls, props, blocking plants, poles, lamp posts). Works props and
    the crossing barrier arms do not block (see check_lanes.py). Outside the core raster everything counts as free."""
    PASS = ("Prop_CrossingBarrier", "Prop_RoadworksBarrier", "Prop_Cone", "Prop_RoadworksSign", "Prop_BlueSheet")
    BOX = {"car": (1.9, 4.7), "kei": (1.48, 3.4), "bike": (0.7, 1.9)}
    PAD = {"car": 0.15, "kei": 0.05, "bike": 0.05}
    STEP = 0.1
    EDGE = 0.2               # gutter / edge strip beyond the road width a wheel may use

    def __init__(self, L):
        sys.path.insert(0, os.path.join(REPO, "Tools", "world", "layout"))
        from check_walkable import build_shapes, Shapes
        S = build_shapes(L)
        blocked = S.occ > 0
        site_props = {p["id"] for p in L["props"] if p.get("site")}
        self.passable = set()
        for i, (oid, kind, _) in enumerate(S.items):
            # works props (and the works vans of a site) stay passable until the road-works layout for traffic is
            # decided (TL-4); the crossing barrier arms lift
            if kind in self.PASS or oid in site_props:
                blocked &= S.occ != i + 1
                self.passable.add(oid)
        R = Shapes(L)
        for r in L["roads"]:
            R.line(r["id"], "road", r["polyline"], r["width"] / 2.0 + self.EDGE)
        self.bad = blocked | (R.occ == 0)
        self.x0, self.z0, self.res = S.x0, S.z0, 0.1
        self.H, self.W = self.bad.shape
        self.items = S.items
        self.occ = S.occ
        self.local = {}
        for cls, (w, l) in self.BOX.items():
            w, l = w + 2 * self.PAD[cls], l + 2 * self.PAD[cls]
            U, V = np.meshgrid(np.arange(-l / 2, l / 2 + 1e-6, self.STEP), np.arange(-w / 2, w / 2 + 1e-6, self.STEP))
            self.local[cls] = (U.ravel(), V.ravel())

    def hits(self, pts, cls, step=0.5):
        """Number of footprint samples on blocked cells for a box swept along pts (every `step` m)."""
        cs = resample(pts, step)
        if len(cs) < 2:
            return 0
        ts = np.gradient(cs, axis=0)
        ts /= np.maximum(np.linalg.norm(ts, axis=1), 1e-9)[:, None]
        ns = np.stack([-ts[:, 1], ts[:, 0]], 1)
        U, V = self.local[cls]
        X = cs[:, None, 0] + U[None] * ts[:, None, 0] + V[None] * ns[:, None, 0]
        Z = cs[:, None, 1] + U[None] * ts[:, None, 1] + V[None] * ns[:, None, 1]
        j = ((X.ravel() - self.x0) / self.res).astype(int)
        i = ((Z.ravel() - self.z0) / self.res).astype(int)
        ok = (i >= 0) & (i < self.H) & (j >= 0) & (j < self.W)
        return int(self.bad[i[ok], j[ok]].sum())

    def lateral_need(self, c, t, cls, max_left, max_right, step=0.1):
        """Smallest signed lateral shift (left +) that clears a box at pose (c, t); None if no shift within the limits
        does."""
        n = np.array([-t[1], t[0]])
        ds = np.arange(-max_right, max_left + 1e-6, step)
        ds = ds[np.argsort(np.abs(ds), kind="stable")]
        U, V = self.local[cls]
        X = c[0] + ds[:, None] * n[0] + U[None] * t[0] + V[None] * n[0]
        Z = c[1] + ds[:, None] * n[1] + U[None] * t[1] + V[None] * n[1]
        j = ((X - self.x0) / self.res).astype(int)
        i = ((Z - self.z0) / self.res).astype(int)
        ok = (i >= 0) & (i < self.H) & (j >= 0) & (j < self.W)
        bad = np.zeros(X.shape, bool)
        bad[ok] = self.bad[i[ok], j[ok]]
        free = ~bad.any(1)
        if not free.any():
            return None
        return float(ds[np.argmax(free)])

    def avoid(self, pts, cls, max_left, max_right, slope=1.0 / 6.0):
        """Shift a path sideways around obstacles: per station (every 1 m) the smallest clearing shift, then a taper
        envelope (lateral slope `slope`, about a lane change over 6 m per metre) so the path eases out and back.
        Returns (pts, shift per station, stations, feasible)."""
        P = resample(pts, 1.0)
        if len(P) < 3:
            return pts, np.zeros(len(P)), np.zeros(len(P)), True
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
        N = np.stack([-T[:, 1], T[:, 0]], 1)
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        extra_p = np.zeros(len(P))
        extra_m = np.zeros(len(P))
        feasible = True
        d = np.zeros(len(P))
        for _ in range(12):
            need = []
            Q = P + N * d[:, None]
            TQ = np.gradient(Q, axis=0)
            TQ /= np.maximum(np.linalg.norm(TQ, axis=1), 1e-9)[:, None]
            for k in range(len(P)):
                need.append(self.lateral_need(Q[k], TQ[k], cls, max_left - d[k], max_right + d[k]))
            if all(x is not None and abs(x) < 1e-9 for x in need):
                break
            for k, x in enumerate(need):
                if x is None:
                    feasible = False
                    continue
                # 0.1 m beyond the clearing shift: the 1 m stations and the box's swing between them
                if x > 0:
                    extra_p[k] = max(extra_p[k], (d[k] + x if d[k] >= 0 else x) + 0.1)
                elif x < 0:
                    extra_m[k] = max(extra_m[k], (-(d[k] + x) if d[k] <= 0 else -x) + 0.1)
            d = smooth_shift(extra_p, s, slope) - smooth_shift(extra_m, s, slope)
        out = P + N * d[:, None]
        return out, d, s, feasible and self.hits(out, cls) == 0

    def hit_ids(self, pts, cls, step=0.5):
        """Debug: ids of the obstacles (or "offroad") a box swept along pts touches."""
        cs = resample(pts, step)
        ts = np.gradient(cs, axis=0)
        ts /= np.maximum(np.linalg.norm(ts, axis=1), 1e-9)[:, None]
        ns = np.stack([-ts[:, 1], ts[:, 0]], 1)
        U, V = self.local[cls]
        X = cs[:, None, 0] + U[None] * ts[:, None, 0] + V[None] * ns[:, None, 0]
        Z = cs[:, None, 1] + U[None] * ts[:, None, 1] + V[None] * ns[:, None, 1]
        j = ((X.ravel() - self.x0) / self.res).astype(int)
        i = ((Z.ravel() - self.z0) / self.res).astype(int)
        ok = (i >= 0) & (i < self.H) & (j >= 0) & (j < self.W)
        i, j = i[ok], j[ok]
        b = self.bad[i, j]
        out = set()
        for o in self.occ[i[b], j[b]]:
            out.add(self.items[o - 1][0] if o > 0 else "offroad")
        return sorted(out)


class Builder:
    def __init__(self, L, C, extra=None):
        self.L, self.C = L, C
        self.extra = extra or {}     # (node id, edge id) -> extra setback from the widening loop in build()
        self.roads = {r["id"]: r for r in L["roads"] if r["id"] not in C.get("ignore_roads", [])}
        self.nodes = []          # {id, pos, junction, signal, roads:set}
        self.edges = []          # {id, road, a, b, pts}
        self.lanes = []
        self.connectors = []
        self.conflicts = []
        self.notes = []
        self.dropped_sharp = 0
        self.blocked_lanes = []  # (edge, direction, cls) of lanes that could not be cleared
        self.blocked_conn = []   # (node, from edge, to edge, cls) of turns no clear curve was found for
        self.clear = None        # Clearance raster, set by build()

    # ------------------------------------------------------------------ nodes and edges
    def node_at(self, p, junction=None):
        p = np.asarray(p, float)
        for n in self.nodes:
            if np.linalg.norm(n["pos"] - p) < NODE_MERGE:
                if junction and not n["junction"]:
                    n["junction"] = junction
                return n
        n = {"id": "n%02d" % len(self.nodes), "pos": p, "junction": junction, "signal": False}
        self.nodes.append(n)
        return n

    def build_graph(self):
        for j in self.L["junctions"]:
            n = self.node_at(j["pos"], j["id"])
            n["signal"] = bool(j.get("signal"))
        for r in self.roads.values():
            self.node_at(r["polyline"][0])
            self.node_at(r["polyline"][-1])
        for rid in sorted(self.roads):
            r = self.roads[rid]
            pts = np.array(r["polyline"], float)
            P = geom.Poly(pts)
            cuts = []
            for n in self.nodes:
                s, d = project(pts, n["pos"])
                if d < ON_ROAD:
                    cuts.append((s, n))
            cuts.sort(key=lambda c: c[0])
            # the polyline ends are always nodes
            if not cuts or cuts[0][0] > 0.5:
                cuts.insert(0, (0.0, self.node_at(pts[0])))
            if cuts[-1][0] < P.length - 0.5:
                cuts.append((P.length, self.node_at(pts[-1])))
            for (s0, n0), (s1, n1) in zip(cuts[:-1], cuts[1:]):
                if s1 - s0 < 1.0 or n0 is n1:
                    continue
                seg = cut(pts, s0, s1)
                seg[0], seg[-1] = n0["pos"], n1["pos"]
                cfg = self.road_cfg(rid)
                seg = np.array(geom.fillet(seg, cfg["fillet"], steps=10))
                if cfg.get("smooth_slack"):
                    W = self.roads[rid]["width"]
                    slack = min(cfg["smooth_slack"], W / 2.0 - Clearance.BOX["kei"][0] / 2.0 - 0.1)
                    seg = smooth_in_corridor(seg, max(slack, 0.3))
                self.edges.append({"id": "e%02d_%s" % (len(self.edges), rid), "road": rid, "a": n0, "b": n1,
                                   "pts": resample(seg, SAMPLE)})
        for n in self.nodes:
            n["edges"] = [e for e in self.edges if e["a"] is n or e["b"] is n]
        self.merge_short_edges()

    def merge_short_edges(self):
        """Two junctions closer than cluster_len (r122 between the lane_mound and lane_a_w junctions: 10.5 m) leave no
        room for lanes between their stop lines: drop the short edge and treat both as one junction (connectors then
        run straight across the cluster). The merged node keeps both junction ids."""
        lim = self.C.get("cluster_len", 0.0)
        while True:
            short = [e for e in self.edges if geom.Poly(e["pts"]).length < lim
                     and len(e["a"]["edges"]) >= 3 and len(e["b"]["edges"]) >= 3]
            if not short:
                return
            e = min(short, key=lambda x: geom.Poly(x["pts"]).length)
            a, b = e["a"], e["b"]
            self.edges.remove(e)
            for x in self.edges:
                if x["a"] is b:
                    x["a"] = a
                if x["b"] is b:
                    x["b"] = a
            a["pos"] = (np.asarray(a["pos"]) + np.asarray(b["pos"])) / 2.0
            a["signal"] = a["signal"] or b["signal"]
            a["cluster"] = sorted(set(a.get("cluster", [a["junction"]]) + b.get("cluster", [b["junction"]])) - {None})
            self.nodes.remove(b)
            self.notes.append("merged junctions %s (edge %s, %.1f m)" % ("+".join(a["cluster"]), e["id"],
                                                                         geom.Poly(e["pts"]).length))
            for n in self.nodes:
                n["edges"] = [x for x in self.edges if x["a"] is n or x["b"] is n]

    def road_cfg(self, rid):
        r = self.roads[rid]
        cfg = dict(self.C["road_kinds"].get(r["kind"], self.C["road_kinds"]["lane"]))
        cfg.update(self.C["roads"].get(rid, {}))
        return cfg

    # ------------------------------------------------------------------ setbacks
    def setback(self, node, edge):
        """Distance from the node along `edge` where lanes stop / start (the conflict area of the junction)."""
        return self._setback(node, edge) + self.extra.get((node["id"], edge["id"]), 0.0)

    def _setback(self, node, edge):
        deg = len(node["edges"])
        if deg <= 1:
            return 0.0
        if deg == 2 and node["edges"][0]["road"] == node["edges"][1]["road"]:
            return 0.0
        r = self.roads[edge["road"]]
        pts = edge["pts"] if edge["a"] is node else edge["pts"][::-1]
        best = None
        for m in r.get("markings", []):
            if m["kind"] != "stop_line":
                continue
            p = np.array(m["at"], float)
            s, d = project(pts, p)
            if d < r["width"] / 2 + 1.5 and s < min(25.0, geom.Poly(pts).length / 2) and (best is None or s < best):
                best = s
        others = [self.roads[e["road"]] for e in node["edges"] if e["road"] != edge["road"]]
        if not others:
            return best if best is not None else 0.0
        # a left turn (the inside turn in left-hand traffic) runs from this lane's end to the other road's lane start:
        # its tangent length on this side is about setback - (other lane's lateral offset), so the setback must leave
        # turn_radius_min of it (cars behind a painted stop line simply stop a little further back)
        need_turn = 0.0
        R = self.C.get("turn_radius_min", 0.0)
        u = self.dir_from(node, edge)
        for e2 in node["edges"]:
            if e2["road"] == edge["road"]:
                continue
            v = self.dir_from(node, e2)
            phi = math.degrees(math.acos(max(-1.0, min(1.0, float(u @ v)))))   # angle between the two arms
            theta = 180.0 - phi                                                # turn angle between them
            if theta < 35.0 or theta > self.C.get("max_turn_deg", 125.0):
                continue
            # the lane lines cross about o/sin(phi) from the node; an arc of radius R through a turn of theta needs
            # R*tan(theta/2) of straight lane on each side of that corner
            need_turn = max(need_turn, self.car_offset(self.roads[e2["road"]]) / math.sin(math.radians(phi))
                            + R * math.tan(math.radians(theta / 2.0)))
        if best is not None:
            return max(best, need_turn)
        return max(max(o["width"] for o in others) / 2.0 + self.C["junction_margin"], self.C.get("min_setback", 0.0),
                   need_turn)

    @staticmethod
    def dir_from(node, edge, reach=6.0):
        """Unit direction of `edge` leaving `node` (chord to the point `reach` metres along)."""
        pts = edge["pts"] if edge["a"] is node else edge["pts"][::-1]
        P = geom.Poly(pts)
        q = np.asarray(P.at(min(reach, P.length))[0], float)
        d = q - np.asarray(pts[0], float)
        return d / max(np.linalg.norm(d), 1e-9)

    @staticmethod
    def car_offset(r):
        """Largest lateral offset of a car lane of road r from its centre line (strip ignored: upper bound)."""
        return 0.35 if r.get("lanes", 2) == 1 else r["width"] / 4.0

    # ------------------------------------------------------------------ lanes
    def build_lanes(self):
        for e in self.edges:
            r = self.roads[e["road"]]
            cfg = self.road_cfg(e["road"])
            W = r["width"]
            strip = r.get("strip") or {}
            sa, sb = self.setback(e["a"], e), self.setback(e["b"], e)
            P = geom.Poly(e["pts"])
            if P.length - sa - sb < 2.0:
                self.notes.append("edge %s too short for lanes after setbacks (%.1f m)" % (e["id"], P.length))
                continue
            for direction in (1, -1):
                if direction == 1:
                    base, s0, s1, frm, to = e["pts"], sa, P.length - sb, e["a"], e["b"]
                    strip_w = strip.get("width", 0.0) if strip.get("side") == "left" else 0.0
                else:
                    base, s0, s1, frm, to = e["pts"][::-1], sb, P.length - sa, e["b"], e["a"]
                    strip_w = strip.get("width", 0.0) if strip.get("side") == "right" else 0.0
                one_way = cfg.get("one_way")
                if one_way and one_way != direction:
                    continue
                shared = r.get("lanes", 2) == 1
                for cls in ("car", "bike"):
                    if cls not in cfg.get("vehicles", ("car", "bike")):
                        continue
                    if cls == "car":
                        off = 0.35 if shared else (W / 2.0 - strip_w) / 2.0
                    else:
                        off = (W / 2.0 - max(strip_w / 2.0, 0.6)) if not shared else W / 2.0 - 0.6
                    pts = cut(offset_left(base, off), s0, s1)
                    if pts is None:
                        continue
                    # narrow lanes (the town's 3.8-4.5 m residential lanes with their cranks): kei cars, scooters
                    # and bikes only, as in the real streets (TL-5)
                    box = cls if cls == "bike" else ("kei" if W < self.C.get("kei_width", 5.5) else "car")
                    shift = None
                    if self.clear is not None:
                        # round parked cars, signal poles, garbage cages sticking into the road: to the right up to
                        # the far edge of the road, to the left up to 1 m
                        mr = (off + W / 2.0) if cls == "car" else 2.5
                        pts2, d, sst, feas = self.clear.avoid(pts, box, 1.0, mr)
                        if np.abs(d).max() > 0.05:
                            pts = pts2
                            shift = (d, sst)
                        if not feas:
                            self.blocked_lanes.append((e["id"], direction, cls))
                    pts = resample(pts, SAMPLE)
                    lane = {"id": "%s_%s%s" % (e["id"], "f" if direction == 1 else "b", "c" if cls == "car" else "k"),
                            "edge": e["id"], "road": e["road"], "cls": cls, "dir": direction, "from": frm["id"],
                            "to": to["id"], "pts": pts, "speed": cfg["bike_speed"] if cls == "bike" else cfg["speed"],
                            "priority": cfg["priority"], "width": W / 2.0 if not shared else W,
                            "shared": e["id"] if (shared and cls == "car") else None, "stops": [], "offset": off,
                            "box": box}
                    if shift is not None and cls == "car" and not shared:
                        # stretches where the shifted car's right side crosses the centre line: the M3 sim treats them
                        # as a one-car-at-a-time pinch with the opposing lane (the side with the obstacle waits)
                        d, sst = shift
                        into = (off + d) - 0.95 < 0.0
                        lane["pinch"] = runs_of(into, sst)
                    self.lanes.append(lane)

    def lanes_at(self, node, incoming, cls):
        key = "to" if incoming else "from"
        return [l for l in self.lanes if l[key] == node["id"] and l["cls"] == cls]

    # ------------------------------------------------------------------ connectors
    def build_connectors(self):
        cid = 0
        for n in self.nodes:
            for cls in ("car", "bike"):
                ins, outs = self.lanes_at(n, True, cls), self.lanes_at(n, False, cls)
                for li in ins:
                    for lo in outs:
                        if lo["edge"] == li["edge"]:
                            continue                       # no U-turns
                        if self.closed_turn(n, li, lo):
                            continue
                        p0, p3 = li["pts"][-1], lo["pts"][0]
                        t0 = li["pts"][-1] - li["pts"][-2]
                        t0 /= np.linalg.norm(t0)
                        t3 = lo["pts"][1] - lo["pts"][0]
                        t3 /= np.linalg.norm(t3)
                        d = float(np.linalg.norm(p3 - p0))
                        cr = t0[0] * t3[1] - t0[1] * t3[0]
                        ang = math.degrees(math.atan2(cr, float(t0 @ t3)))
                        turn = "straight" if abs(ang) < 35 else ("left" if ang > 0 else "right")
                        if abs(ang) > self.C.get("max_turn_deg", 125.0):
                            self.dropped_sharp += 1      # hairpin into an acute arm: no car can make it (TL-3)
                            continue
                        k0 = k3 = d * 0.38
                        if turn != "straight":
                            # control points toward the corner where the two lane tangents meet (a near-circular arc, the
                            # widest curve the two lane ends allow)
                            den = t0[0] * (-t3[1]) - t0[1] * (-t3[0])
                            if abs(den) > 1e-6:
                                w = p3 - p0
                                a = (w[0] * (-t3[1]) - w[1] * (-t3[0])) / den
                                b = -(t0[0] * w[1] - t0[1] * w[0]) / den     # corner X = p0 + a*t0 = p3 - b*t3
                                if a > 0.5 and b > 0.5:
                                    k0, k3 = a * 0.56, b * 0.56
                                else:
                                    k0 = k3 = d * 0.52
                        pts = cubic(p0, p0 + t0 * k0, p3 - t3 * k3, p3, max(6, int(d / CONN_SAMPLE)))
                        box = "bike" if cls == "bike" else ("kei" if "kei" in (li["box"], lo["box"]) else "car")
                        pts, ok = self.fit_connector(pts, li, lo, t0, t3, turn, box)
                        if not ok:
                            self.blocked_conn.append((n["id"], li["edge"], lo["edge"], cls))
                            continue
                        c = {"id": "c%03d" % cid, "node": n["id"], "cls": cls, "from": li["id"], "to": lo["id"],
                             "turn": turn, "pts": pts, "priority": self.turn_priority(li, turn), "box": box,
                             "speed": min(li["speed"], lo["speed"], self.C["turn_speed"][turn] if cls == "car"
                                          else li["speed"])}
                        self.connectors.append(c)
                        cid += 1

    def build_turn_rounds(self):
        """Config `turn_rounds`: [{junction, road}]: one kei-size connector from the road's lane into the junction back to its
        opposite lane (FR-50: at the closed level crossing the cars queued up for good). The widest, then the shortest turn
        that keeps clear of every obstacle, on the road surface, and off the closure's barrier. After prune(): the road end is a
        lane nothing leads on from, so the new connector meets no other one."""
        shut = [np.array(b["polyline"], float) for b in self.L["boundaries"]
                if b["kind"] in ("road_closed", "hoarding", "crossing_closed")]
        half = Clearance.BOX["kei"][0] / 2.0 + 0.25
        for tr in self.C.get("turn_rounds", []):
            n = next((x for x in self.nodes if x["junction"] == tr["junction"]), None)
            li = next((l for l in self.lanes if n and l["cls"] == "car" and l["road"] == tr["road"] and l["to"] == n["id"]
                       and any(o["edge"] == l["edge"] and o["from"] == n["id"] for o in self.lanes)
                       and not any(c["from"] == l["id"] for c in self.connectors)), None)
            if li is None:
                self.notes.append("turn-round at %s: no such road end" % tr["junction"])
                continue
            lo = next(o for o in self.lanes if o["edge"] == li["edge"] and o["from"] == n["id"] and o["cls"] == "car")
            p0, p3 = li["pts"][-1], lo["pts"][0]
            t0 = li["pts"][-1] - li["pts"][-2]
            t0 /= np.linalg.norm(t0)
            best = None
            R = self.C.get("round_radius_min", 3.5)               # full lock: 4.5 m at a kei's outer front wheel is about 3.3 m at its middle
            for k in (1.2, 1.1, 1.05, 1.0):
                for a1 in np.radians(np.arange(0.0, 61.0, 2.0)):
                    for b in np.arange(0.5, 14.0, 0.25):
                        cand = round_path(p0, t0, p3, R * k, float(a1), float(b))
                        if cand is None or (best is not None and geom.Poly(cand).length >= best[0]):
                            continue
                        if self.clear is not None and self.clear.hits(cand, "kei") > 0:
                            continue
                        if any(closest_on_polyline(cand, line)[1].min() < half for line in shut):
                            continue
                        best = (geom.Poly(cand).length, cand)
                if best is not None:
                    break
            if best is None:
                self.notes.append("turn-round at %s: no clear path" % tr["junction"])
                continue
            cid = 1 + max(int(c["id"][1:]) for c in self.connectors)
            self.connectors.append({"id": "c%03d" % cid, "node": n["id"], "cls": "car", "from": li["id"], "to": lo["id"],
                                    "turn": "round", "pts": best[1], "priority": li["priority"] * 3, "box": "kei",
                                    "speed": self.C["turn_speed"].get("round", 2.5)})

    def radius_min(self, box):
        return {"car": self.C.get("turn_radius_min", 0.0), "kei": self.C.get("kei_turn_radius_min", 3.8),
                "bike": self.C.get("bike_turn_radius_min", 2.0)}[box]

    def fit_connector(self, pts, li, lo, t0, t3, turn, cls):
        """Keep the default curve if it is clear of obstacles and the road edge and (cars) at least turn_radius_min;
        else swing it out: two cubics through an apex on the bisector of the turn's inner kerb corner, the apex `q` metres
        out from that corner, q growing from the footprint's half width until the curve is clear and wide enough (real
        drivers in a narrow lane swing toward the centre for a turn). Returns (pts, feasible)."""
        CL = self.clear
        if CL is None:
            return pts, True
        R = self.radius_min(cls)                                # cls is the footprint: car / kei / bike
        if CL.hits(pts, cls) == 0 and (turn == "straight" or min_radius(pts) >= R * 0.97):
            return pts, True
        if turn == "straight":
            out, d, _, feas = CL.avoid(pts, cls, 1.5, 2.5)
            ends_kept = abs(d[0]) < 0.02 and abs(d[-1]) < 0.02      # a connector must still meet its two lanes
            return (out, True) if feas and ends_kept else (pts, False)
        p0, p3 = li["pts"][-1], lo["pts"][0]
        side = 1.0 if turn == "left" else -1.0                 # inner side: left for a left turn
        # 1) a driver's turn: ease away from the inner corner by delta, arc of radius R, ease back (smallest delta,
        #    then the widest arc that is clear)
        for delta in np.arange(0.0, 3.01, 0.1):
            for Rk in (R * 1.6, R * 1.3, R):
                cand = turn_path(p0, t0, p3, t3, side, delta, Rk)
                if cand is not None and CL.hits(cand, cls) == 0:
                    return cand, True
        # 2) fallback: an apex on the bisector of the inner kerb corner
        ra, rb = self.roads[li["road"]], self.roads[lo["road"]]
        oa = self.lane_offset(li)
        ob = self.lane_offset(lo)
        na = np.array([-t0[1], t0[0]]) * side
        nb = np.array([-t3[1], t3[0]]) * side
        # inner kerb lines: the lane line moved to the inner road edge
        ka = p0 + na * (ra["width"] / 2.0 - side * oa)
        kb = p3 + nb * (rb["width"] / 2.0 - side * ob)
        den = t0[0] * t3[1] - t0[1] * t3[0]
        if abs(den) < 1e-6:
            return pts, False
        w = kb - ka
        a = (w[0] * t3[1] - w[1] * t3[0]) / den
        K = ka + t0 * a                                        # inner kerb corner
        u = t0 - t3
        u /= max(np.linalg.norm(u), 1e-9)                      # from the inner corner out over the turn
        tm = t0 + t3
        tm /= max(np.linalg.norm(tm), 1e-9)
        half = Clearance.BOX[cls][0] / 2.0 + Clearance.PAD[cls]
        best = None
        for q in np.arange(half, 14.0, 0.25):
            M = K + u * q
            for lam in (0.35, 0.5, 0.65):
                h0 = np.linalg.norm(M - p0) * lam
                h3 = np.linalg.norm(p3 - M) * lam
                if (M - p0) @ t0 <= 0.3 or (p3 - M) @ t3 <= 0.3:
                    continue
                c1 = cubic(p0, p0 + t0 * h0, M - tm * h0, M, max(4, int(np.linalg.norm(M - p0) / CONN_SAMPLE)))
                c2 = cubic(M, M + tm * h3, p3 - t3 * h3, p3, max(4, int(np.linalg.norm(p3 - M) / CONN_SAMPLE)))
                cand = np.vstack([c1, c2[1:]])
                r = min_radius(cand)
                if r < R * 0.97:
                    continue
                if CL.hits(cand, cls) == 0:
                    if best is None or r > best[0]:
                        best = (r, cand)
            if best is not None:
                return best[1], True
        # no clean swing: shift the default curve sideways round what it touches (a signal pole on the corner)
        out, d, _, feas = CL.avoid(pts, cls, 1.5, 2.5)
        if feas and abs(d[0]) < 0.02 and abs(d[-1]) < 0.02 and (cls == "bike" or min_radius(out) >= R * 0.97):
            return out, True
        return pts, False

    @staticmethod
    def lane_offset(lane):
        """Signed offset of a lane line left of its road's centre line (from build_lanes)."""
        return lane.get("offset", 0.0)

    def closed_turn(self, n, li, lo):
        for ct in self.C.get("forbidden_turns", []):
            if ct.get("node_junction") == n.get("junction") and ct["from_road"] == li["road"] and ct["to_road"] == lo["road"]:
                return True
        return False

    def turn_priority(self, li, turn):
        base = li["priority"] * 3
        return base + {"straight": 2, "left": 1, "right": 0}[turn]

    def build_conflicts(self):
        by_node = {}
        for c in self.connectors:
            if c["cls"] != "car":
                continue
            by_node.setdefault(c["node"], []).append(c)
        for nid, cs in sorted(by_node.items()):
            for i in range(len(cs)):
                for j in range(i + 1, len(cs)):
                    a, b = cs[i], cs[j]
                    if a["from"] == b["from"]:
                        continue
                    kind = None
                    if a["to"] == b["to"]:
                        kind = "merge"
                    elif seg_intersections(a["pts"], b["pts"]):
                        kind = "cross"
                    if kind:
                        self.conflicts.append({"a": a["id"], "b": b["id"], "kind": kind})

    # ------------------------------------------------------------------ stops
    def build_stops(self):
        rail = np.array(self.L["railway"]["polyline"], float)
        for l in self.lanes:
            node = next(n for n in self.nodes if n["id"] == l["to"])
            P = geom.Poly(l["pts"])
            deg = len(node["edges"])
            if deg >= 3 or (deg == 2 and node["edges"][0]["road"] != node["edges"][1]["road"]):
                if node["signal"]:
                    l["stops"].append({"s": r2(P.length), "kind": "signal", "group": self.signal_group(node, l)})
                else:
                    top = max(self.roads[e["road"]] and self.road_cfg(e["road"])["priority"] for e in node["edges"])
                    if l["priority"] < top:
                        kind = "stop" if self.has_stop_marking(l) else "yield"
                        l["stops"].append({"s": r2(P.length), "kind": kind})
            for s in seg_intersections(l["pts"], rail):
                if self.C.get("rail_crossing_road_open", True):
                    l["stops"].append({"s": r2(max(0.0, s - self.C["rail_stop_before"])), "kind": "rail",
                                       "crossing": self.L["railway"]["crossing"]["id"]})
                else:   # the road beyond the tracks is closed (works fence): the lane ends before the crossing
                    l["stops"].append({"s": r2(max(0.0, s - self.C["rail_stop_before"])), "kind": "closure",
                                       "closure": self.L["railway"]["crossing"]["id"]})
                    l["closed_at"] = s
            l["stops"].sort(key=lambda st: st["s"])

    def has_stop_marking(self, l):
        r = self.roads[l["road"]]
        end = l["pts"][-1]
        for m in r.get("markings", []):
            if m["kind"] == "stop_line" and np.linalg.norm(np.array(m["at"]) - end) < 6.0:
                return True
        return False

    def signal_group(self, node, lane):
        j = node["junction"]
        groups = self.C["signals"].get(j, {}).get("groups", {})
        for g, roads in groups.items():
            if lane["road"] in roads:
                return g
        return "A"

    # ------------------------------------------------------------------ signals
    def build_signals(self):
        out = []
        for n in self.nodes:
            if not n["signal"]:
                continue
            j = n["junction"]
            cfg = self.C["signals"].get(j)
            if not cfg:
                self.notes.append("signal junction %s has no cycle in traffic_config.json" % j)
                continue
            heads = []
            for p in self.L["props"]:
                if p["kit"] not in ("Prop_TrafficSignalArm", "Prop_PedSignal"):
                    continue
                pos = np.array([p["pos"][0], p["pos"][2]])
                if np.linalg.norm(pos - n["pos"]) > 30:
                    continue
                if p["kit"] == "Prop_TrafficSignalArm":
                    # a vehicle head faces the drivers: their travel bearing = facing + 180
                    travel = (p["facing"] + 180.0) % 360.0
                    g = self.group_for_bearing(n, travel, incoming=True)
                    heads.append({"prop": p["id"], "kind": "vehicle", "group": g})
                else:
                    # a pedestrian head faces the walkers on the far kerb; it shows WALK while the road it crosses is red
                    g = self.group_for_bearing(n, p["facing"], incoming=False, crossing=True)
                    heads.append({"prop": p["id"], "kind": "ped", "group": g})
            out.append({"junction": j, "node": n["id"], "phases": cfg["phases"], "offset": cfg.get("offset", 0.0),
                        "heads": heads})
        self.signals = out

    def group_for_bearing(self, n, b, incoming, crossing=False):
        groups = self.C["signals"][n["junction"]]["groups"]
        best, bd = "A", 1e9
        for l in self.lanes:
            if l["cls"] != "car" or l["to"] != n["id"]:
                continue
            tb = bearing(l["pts"][-1] - l["pts"][-2])
            d = ang_diff(tb, b)
            if crossing:
                d = abs(d - 90.0)          # a walker crosses the lanes at right angles
            if d < bd:
                bd = d
                best = next((g for g, rs in groups.items() if l["road"] in rs), "A")
        if crossing:
            # walkers cross the road of group `best`: they may walk while the OTHER group has green
            others = [g for g in groups if g != best]
            return others[0] if others else best
        return best

    # ------------------------------------------------------------------ closures and portals
    def apply_closures(self):
        mode = self.C["closure_mode"]
        self.closures = []
        for b in self.L["boundaries"]:
            if b["kind"] not in ("road_closed", "hoarding", "crossing_closed"):
                continue
            line = np.array(b["polyline"], float)
            rule = self.C["closures"].get(b["id"], {"mode": "full"})
            m = rule["mode"] if rule["mode"] != "default" else mode
            hit = []
            for l in self.lanes:
                xs = seg_intersections(l["pts"], line)
                if xs:
                    hit.append((l, xs[0]))
            entry = {"id": b["id"], "mode": m, "lanes": [], "connectors": []}
            for c in list(self.connectors):
                if not seg_intersections(c["pts"], line):
                    continue
                if m == "full":
                    self.connectors.remove(c)
                else:
                    li = next(l for l in self.lanes if l["id"] == c["from"])
                    if not any(st["kind"] == "alternating" and st.get("closure") == b["id"] for st in li["stops"]):
                        li["stops"].append({"s": r2(geom.Poly(li["pts"]).length), "kind": "alternating", "closure": b["id"]})
                    entry["connectors"].append(c["id"])
            for l, s in hit:
                if m == "full":
                    l["stops"].append({"s": r2(max(0.0, s - 3.0)), "kind": "closure", "closure": b["id"]})
                    l["closed_at"] = s
                elif m == "alternating":
                    l["stops"].append({"s": r2(max(0.0, s - 6.0)), "kind": "alternating", "closure": b["id"]})
                entry["lanes"].append(l["id"])
            self.closures.append(entry)
        for l in self.lanes:
            l["stops"].sort(key=lambda st: st["s"])

    def build_portals(self):
        self.portals = []
        core = np.array(next(b for b in self.L["boundaries"] if b["id"] == "bnd_core")["polyline"], float)
        for n in self.nodes:
            if len(n["edges"]) != 1:
                continue
            inside = geom.point_in_poly(n["pos"], core)
            for l in self.lanes:
                if l["from"] == n["id"] and not self.blocked_from_start(l):
                    self.portals.append({"node": n["id"], "lane": l["id"], "kind": "source", "cls": l["cls"],
                                         "inside_core": bool(inside)})
                if l["to"] == n["id"] and not l.get("closed_at"):
                    self.portals.append({"node": n["id"], "lane": l["id"], "kind": "sink", "cls": l["cls"],
                                         "inside_core": bool(inside)})

    def build_lot_portals(self):
        """Parking lots (coin parking, car parks, parking pads) are where local cars begin and end their trips: on the
        Obon evening people drive home, to the station, to the shops. Each lot is reached from the car lanes of the road
        it fronts (nearest lane point within its road's half width + 4 m of the lot outline), both directions. The M3 sim
        parks arriving cars in the lot and lets cars leave it; new cars appear in a lot only out of the player's view."""
        uses = self.C.get("lot_uses", ["coin_parking", "car_park", "parking_pad"])
        cars = [l for l in self.lanes if l["cls"] == "car"]
        for lot in self.L["lots"]:
            if lot["use"] not in uses:
                continue
            poly = np.asarray(lot["outline"], float)
            ring = resample(np.vstack([poly, poly[:1]]), 0.5)
            best = None
            for l in cars:
                c, d = closest_on_polyline(ring, np.asarray(l["pts"], float))
                k = int(np.argmin(d))
                lim = self.roads[l["road"]]["width"] / 2.0 + 4.0
                if d[k] < lim and (best is None or d[k] < best[0]):
                    best = (d[k], l, c[k])
            if best is None:
                self.notes.append("lot %s (%s): no car lane within reach" % (lot["id"], lot["use"]))
                continue
            _, l0, q = best
            for l in cars:
                if l["edge"] != l0["edge"]:
                    continue
                sq, dq = project(np.asarray(l["pts"], float), q)
                P = geom.Poly(l["pts"])
                t = P.at(sq)[1]
                cen = poly.mean(0)
                side = "left" if (t[0] * (cen[1] - q[1]) - t[1] * (cen[0] - q[0])) > 0 else "right"
                self.portals.append({"node": None, "lane": l["id"], "kind": "lot", "cls": "car", "lot": lot["id"],
                                     "use": lot["use"], "s": r2(sq), "side": side, "centre": pts_out([cen])[0],
                                     "inside_core": True})

    def prune(self):
        """Drop every lane a vehicle could enter but not leave (dead ends behind full closures) or never reach (beyond a
        closure). A lane with a `closure` stop has no way on. What is left is a graph in which every lane lies on a path from a
        source portal to a sink portal."""
        closed = {l["id"] for l in self.lanes if any(st["kind"] == "closure" for st in l["stops"])}
        nxt, prv = {}, {}
        for c in self.connectors:
            if c["from"] in closed:
                continue
            nxt.setdefault(c["from"], []).append(c["to"])
            prv.setdefault(c["to"], []).append(c["from"])

        def walk(starts, links):
            seen, stack = set(), list(starts)
            while stack:
                x = stack.pop()
                if x in seen:
                    continue
                seen.add(x)
                stack.extend(links.get(x, []))
            return seen
        lot_lanes = {p["lane"] for p in self.portals if p["kind"] == "lot"}
        fwd = walk([p["lane"] for p in self.portals if p["kind"] == "source" and p["lane"] not in closed] +
                   sorted(lot_lanes), nxt)
        bwd = walk([p["lane"] for p in self.portals if p["kind"] == "sink"] + sorted(lot_lanes), prv)
        closed = closed - lot_lanes             # a dead-end lane with a lot on it lives: cars drive to the lot
        keep = (fwd & bwd) - closed
        dropped = sorted(l["id"] for l in self.lanes if l["id"] not in keep)
        if dropped:
            self.notes.append("pruned %d lanes behind full closures or in dead ends" % len(dropped))
        if self.dropped_sharp:
            self.notes.append("dropped %d hairpin connectors (turn > max_turn_deg)" % self.dropped_sharp)
        self.dropped = dropped
        self.lanes = [l for l in self.lanes if l["id"] in keep]
        self.connectors = [c for c in self.connectors if c["from"] in keep and c["to"] in keep]
        live = {c["id"] for c in self.connectors}
        self.conflicts = [k for k in self.conflicts if k["a"] in live and k["b"] in live]
        self.portals = [p for p in self.portals if p["lane"] in keep]
        for cl in self.closures:
            cl["lanes"] = [x for x in cl["lanes"] if x in keep]
            cl["connectors"] = [x for x in cl["connectors"] if x in live]

    def blocked_from_start(self, l):
        return any(st["kind"] == "closure" for st in l["stops"])

    # ------------------------------------------------------------------ output
    def bend_speed(self, c):
        """A turn is driven no faster than its tightest radius lets a calm driver: v = sqrt(turn_lat_accel * r)."""
        if c["turn"] not in ("left", "right"):
            return c["speed"]
        return min(c["speed"], round(math.sqrt(self.C["turn_lat_accel"] * min_radius(c["pts"])), 1))

    def to_json(self):
        lanes = []
        for l in self.lanes:
            P = geom.Poly(l["pts"])
            lanes.append({"id": l["id"], "road": l["road"], "edge": l["edge"], "cls": l["cls"], "from": l["from"],
                          "to": l["to"], "speed": l["speed"], "priority": l["priority"], "shared": l["shared"],
                          "length": r2(P.length), "minRadius": r2(min(min_radius(l["pts"]), 999)),
                          "box": l["box"], "pinch": l.get("pinch", []), "stops": l["stops"], "pts": pts_out(l["pts"])})
        conns = []
        for c in self.connectors:
            P = geom.Poly(c["pts"])
            conns.append({"id": c["id"], "node": c["node"], "cls": c["cls"], "from": c["from"], "to": c["to"],
                          "turn": c["turn"], "priority": c["priority"], "speed": self.bend_speed(c), "length": r2(P.length),
                          "box": c["box"],
                          "minRadius": r2(min(min_radius(c["pts"]), 999)), "pts": pts_out(c["pts"])})
        nodes = [{"id": n["id"], "pos": pts_out([n["pos"]])[0], "junction": n["junction"], "signal": n["signal"],
                  "degree": len(n["edges"])} for n in self.nodes]
        return {
            "version": 1,
            "generator": "Tools/world/traffic/build_lanes.py",
            "note": "Living Iwatsuki lane graph (plan Pillar 3). Left-hand traffic. Coordinates x east, z north (m), layout grid. "
                    "Generated: do not edit; change traffic_config.json or the layout and re-run.",
            "layoutVersion": self.L["meta"].get("version"),
            "closureMode": self.C["closure_mode"],
            "nodes": nodes, "lanes": lanes, "connectors": conns, "conflicts": self.conflicts,
            "signals": self.signals, "closures": self.closures, "portals": self.portals,
            "notes": self.notes,
        }


def build(L, C):
    # Widening loop: a car connector tighter than turn_radius_min pushes the stop lines of both its lanes back at that
    # junction (by the shortfall plus 0.5 m) and the lanes and connectors are built again; the analytic setback covers
    # most turns, this catches the oblique and right-turn cases.
    extra = {}
    R = C.get("turn_radius_min", 0.0)
    CL = Clearance(L)
    for _ in range(10):
        B = Builder(L, C, extra)
        B.clear = CL
        B.build_graph()
        B.build_lanes()
        B.build_connectors()
        lane_edge = {l["id"]: l["edge"] for l in B.lanes}
        edges = {e["id"]: e for e in B.edges}
        nodes = {n["id"]: n for n in B.nodes}

        def widen(node, eid, by):
            """Push the stop line back unless the edge would keep less than min_lane_len of lane."""
            e = edges[eid]
            room = geom.Poly(e["pts"]).length - B.setback(e["a"], e) - B.setback(e["b"], e)
            if room - by < C.get("min_lane_len", 8.0):
                return False
            extra[(node, eid)] = extra.get((node, eid), 0.0) + by
            return True
        tight = 0
        widened = 0
        for node, ea, eb, cls in B.blocked_conn:
            if cls != "car":
                continue
            tight += 1
            for eid in (ea, eb):
                widened += widen(node, eid, 1.0)
        for c in B.connectors:
            if c["cls"] != "car":
                continue
            r = min_radius(c["pts"])
            if r < B.radius_min(c["box"]) * 0.97:
                tight += 1
                for lid in (c["from"], c["to"]):
                    widened += widen(c["node"], lane_edge[lid], 0.6 * (B.radius_min(c["box"]) - r) + 0.2)
        if not tight or not widened:
            break
    # what the widening could not fix is left out: blocked turns were never added, too-tight ones are removed now
    tight_left = [c for c in B.connectors if c["cls"] == "car" and min_radius(c["pts"]) < B.radius_min(c["box"]) * 0.97]
    drop = {c["id"] for c in tight_left}
    B.connectors = [c for c in B.connectors if c["id"] not in drop]
    nc = [x for x in B.blocked_conn if x[3] == "car"]
    if nc or tight_left:
        B.notes.append("%d car turns dropped (no clear path, or tighter than the turn radius, after widening): %s" % (
            len(nc) + len(tight_left), ", ".join(["%s %s->%s" % x[:3] for x in nc] +
                                                 ["%s %s->%s" % (c["node"], c["from"], c["to"]) for c in tight_left])))
    nb = [x for x in B.blocked_conn if x[3] == "bike"]
    if nb:
        B.notes.append("%d bike turns dropped (no clear path): %s" % (len(nb), ", ".join("%s %s->%s" % x[:3] for x in nb)))
    B.build_conflicts()
    B.build_stops()
    B.build_signals()
    B.apply_closures()
    B.build_portals()
    B.build_lot_portals()
    B.prune()
    B.build_turn_rounds()
    return B


def preview(B, path):
    from PIL import Image, ImageDraw
    xs = [p[0] for l in B.lanes for p in l["pts"]]
    zs = [p[1] for l in B.lanes for p in l["pts"]]
    x0, x1, z0, z1 = min(xs) - 10, max(xs) + 10, min(zs) - 10, max(zs) + 10
    S = 3.0
    W, H = int((x1 - x0) * S), int((z1 - z0) * S)
    im = Image.new("RGB", (W, H), (18, 18, 20))
    dr = ImageDraw.Draw(im)

    def tp(p):
        return ((p[0] - x0) * S, (z1 - p[1]) * S)
    for r in B.L["roads"]:
        dr.line([tp(p) for p in r["polyline"]], fill=(55, 55, 60), width=max(1, int(r["width"] * S)))
    rail = B.L["railway"]["polyline"]
    dr.line([tp(p) for p in rail], fill=(90, 70, 50), width=int(5 * S))
    for b in B.L["boundaries"]:
        if b["kind"] in ("road_closed", "hoarding", "crossing_closed"):
            dr.line([tp(p) for p in b["polyline"]], fill=(240, 200, 0), width=3)
    for l in B.lanes:
        col = (90, 170, 255) if l["cls"] == "car" else (120, 220, 120)
        if l.get("closed_at"):
            col = (200, 80, 80)
        dr.line([tp(p) for p in l["pts"]], fill=col, width=2)
        a, b = l["pts"][-2], l["pts"][-1]
        dr.ellipse([tp(b)[0] - 2, tp(b)[1] - 2, tp(b)[0] + 2, tp(b)[1] + 2], fill=col)
        for st in l["stops"]:
            p, _ = geom.Poly(l["pts"]).at(st["s"])
            c = {"signal": (255, 60, 60), "stop": (255, 140, 0), "yield": (255, 255, 0), "rail": (255, 0, 255),
                 "closure": (255, 255, 255), "alternating": (0, 255, 255)}[st["kind"]]
            q = tp(p)
            dr.rectangle([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], outline=c)
    for c in B.connectors:
        col = {"left": (150, 220, 255), "straight": (200, 200, 200), "right": (255, 170, 120), "round": (255, 255, 120)}[c["turn"]]
        if c["cls"] == "bike":
            col = (100, 180, 100)
        dr.line([tp(p) for p in c["pts"]], fill=col, width=1)
    for p in B.portals:
        if p["kind"] == "lot":
            q = tp(p["centre"])
            dr.rectangle([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], outline=(255, 120, 255))
            continue
        n = next(x for x in B.nodes if x["id"] == p["node"])
        q = tp(n["pos"])
        dr.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], outline=(0, 255, 0) if p["kind"] == "source" else (255, 0, 0))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    L = json.load(open(LAYOUT, encoding="utf-8"))
    C = json.load(open(CONFIG, encoding="utf-8"))
    B = build(L, C)
    data = B.to_json()
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    cars = [l for l in data["lanes"] if l["cls"] == "car"]
    print("LANES nodes=%d edges=%d lanes=%d (car %d, bike %d) connectors=%d conflicts=%d signals=%d portals=%d" % (
        len(data["nodes"]), len(B.edges), len(data["lanes"]), len(cars), len(data["lanes"]) - len(cars),
        len(data["connectors"]), len(data["conflicts"]), len(data["signals"]), len(data["portals"])))
    for n in B.notes:
        print("NOTE", n)
    print("wrote", os.path.relpath(a.out, REPO))
    if a.preview:
        preview(B, a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()
