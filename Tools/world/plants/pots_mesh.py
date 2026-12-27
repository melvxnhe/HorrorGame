"""pots_mesh.py - geometry of the family pots: leaves, blades, stems, fruit as records that are written out once per level (Plant), and vessels of the wear atlas (loft, boxes, poles, wires).

Plants live in their own axes: metres, z up, soil at 0, 0, 0. A Plant is made once per seed and placed as often as wanted; the level only decides how a record is written:
  level 0   leaves are bent sheets with the middle vein as an edge, stems and leaf stalks are there
  level 1   every leaf is one flat piece between the same corners, the inner and hidden ones are gone and the others a little larger
  level 2   two crossed cards with a picture of the whole plant (cell far_<name>, photographed from level 0 by tex_pots.py far)
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import atlas as A  # noqa: E402
import leaves as L  # noqa: E402
import pl_common as PC  # noqa: E402

unit = L.unit
rng_of = L.rng_of
GOLDEN = L.GOLDEN
LEAF = PC.leaf_material("IW_PlantPots_Leaf", "Pots", trans=0.75, gloss=0.42, bump=1.0, sway=0.030, flutter=0.012, under=0.35, dust=0.25, variation=0.30, inside=0.50, facet=0.55, give=0.0, trans_tint=(1.0, 0.88, 0.56))
MATT = PC.plain_material("IW_PlantPots_Matt", albedo=PC.tex_path("PotWare"), smooth=0.06)
SHINE = PC.plain_material("IW_PlantPots_Shine", albedo=PC.tex_path("PotWare"), smooth=0.42)
_cells, _ware = {}, {}
SQUEEZE = [0.0, 0.0]          # share of the leaves that a full piece leaves out in level 0 and in level 1 on top of `thin` (pl_pots.piece raises it until the piece keeps its limit)


# length in metres (from the lowest to the highest point of the picture) of a leaf at k = 1; cells that are not here keep the size they were photographed at
NOMINAL = {"goya": 0.094, "asagao": 0.104, "nasu": 0.180, "okra": 0.185, "kyuri": 0.165, "tomato": 0.300, "taro": 0.430, "imo": 0.100, "mame": 0.078, "pela": 0.080, "crassula": 0.042, "vinca": 0.052, "mari": 0.085, "kiku": 0.066,
           "shiso": 0.092, "ajisai": 0.160, "hibi": 0.092, "olea": 0.130, "citrus": 0.074, "fuyo": 0.085}


def _nominal(cell):
    stem = cell.rstrip("0123456789YD")
    if stem not in NOMINAL or cell in ("tomatoD", "kikuD", "mariD", "pelaD"):
        return 1.0
    c = cells()[cell]
    n = sum(1 for r in c.rows if r[1] > r[0])
    return NOMINAL[stem] / (c.size[1] * n / len(c.rows))


def cells():
    if not _cells:
        _cells.update(A.load_cells("Pots"))
    return _cells


def ware(name):
    if not _ware:
        import json
        with open(os.path.join(HERE, "cells", "PotWare.json"), encoding="utf-8") as f:
            d = json.load(f)
        _ware.update(d.get("cells", d))
    return _ware[name]


def lerp(a, b, t):
    return a + (b - a) * t


def rot(axis, a):
    return A.rotation(axis, a)


class Frame:
    """v' = R (s v) + t"""

    def __init__(self, t=(0, 0, 0), yaw=0.0, lean=0.0, lean_to=0.0, s=1.0, R=None):
        self.t = np.asarray(t, float)
        self.s = s
        if R is None:
            R = rot((0, 0, 1), yaw)
            if lean:
                R = rot((math.cos(lean_to), math.sin(lean_to), 0), lean) @ R
        self.R = R

    def p(self, v):
        return np.asarray(v, float) @ self.R.T * self.s + self.t

    def d(self, n):
        return np.asarray(n, float) @ self.R.T

    def then(self, inner):
        """self after inner (inner is a frame inside this one)."""
        return Frame(self.p(inner.t), R=self.R @ inner.R, s=self.s * inner.s)


# ---------------------------------------------------------------- records of a plant

_grids = {}


def _grid(cell, nu, nv, tight=True):
    """Rows (x, y) with uv for a leaf of a cell: columns left edge, middle vein (x = 0), right edge; each row as wide as the leaf near it."""
    k = (cell, nu, nv, tight)
    if k not in _grids:
        c = cells()[cell]
        rows = [i for i, r in enumerate(c.rows) if r[1] > r[0]]
        s = c.size[1] / len(c.rows)
        y0, y1 = c.window[1] + rows[0] * s, c.window[1] + (rows[-1] + 1) * s
        out = []
        for j in range(nv + 1):
            y = lerp(y0, y1, j / nv)
            w = (y1 - y0) / nv
            e = [c.extent(y + w * q * 0.125) for q in range(-8, 9) if y0 - 1e-6 <= y + w * q * 0.125 <= y1 + 1e-6]
            e = [q for q in e if q[1] > q[0]] or [c.extent(y)]
            a, b = min(q[0] for q in e), max(q[1] for q in e)
            xs = [a, b] if nu == 1 else [a, min(max(0.0, a + 1e-4), b - 1e-4), b] if nu == 2 else [lerp(a, b, i / nu) for i in range(nu + 1)]
            out.append(([(x, y) for x in xs], [c.uv(x, y) for x in xs]))
        _grids[k] = (out, y1, max(abs(q[0]) for r, _ in out for q in r))
    return _grids[k]


CUTS = (0.0, 0.415, 0.665, 0.905, 1.0)                                                # tomato0/1: rib + first pair, second, third, leaflet at the end


class Plant:
    def __init__(self, seed, flex=0.35, name=None):
        self.r = rng_of("plant", seed)
        self.items, self.flex, self.name, self.branch, self.n = [], flex, name, 0, 0
        self.top = 0.0
        self.anchored = False                                              # True: tied to a net or a stake over its whole height

    def _ph(self, branch=None):
        self.n += 1
        return PC.phase(self.branch if branch is None else branch, self.n * 7 + int(self.r.integers(3)))

    def leaf(self, cell, p, d, n, k=1.0, fold=0.25, droop=0.4, curl=0.0, wave=0.0, twist=0.0, sabre=0.0, nv=2, nu=2, dry=0.0, sway=0.30, keep=None, grow=1.18, nv1=1, dome=0.0):
        """One leaf of a cell: foot at p, along d, upper side to n, k = size against the picture. keep: 0..1, under Plant.thin it is gone in level 1."""
        self.items.append(("leaf", cell, np.asarray(p, float), L.frame_of(unit(d), n), k * _nominal(cell), (fold, droop, curl, wave, twist, sabre), nu, nv, dry, sway, self.r.random() if keep is None else keep, grow, nv1, self._ph(), dome, None))
        self.top = max(self.top, float(p[2]))

    def feather(self, cell, p, d, n, k=1.0, droop=0.9, hang=0.55, fine=False, twist=0.0, sabre=0.0, dry=0.0, sway=0.30, keep=None, grow=1.12):
        """A compound leaf (tomato) whose pairs of leaflets hang from the rib one by one, each at its own angle: from the side one sees single leaflets and no board. 16 faces, fine 32; level 1 = leaf()."""
        r = self.r
        h = [hang * r.uniform(0.45, 1.6) for _ in range(8)]
        self.items.append(("leaf", cell, np.asarray(p, float), L.frame_of(unit(d), n), k * _nominal(cell), (0.10, droop, 0.0, 0.0, twist, sabre), 2, 2, dry, sway, r.random() if keep is None else keep, grow, 2, self._ph(), 0.0, (h, fine)))
        self.top = max(self.top, float(p[2]))

    def ribbon(self, cell, pts, width, side=None, fold=0.0, taper=(1.0, 0.6, 0.0), nv1=2, dry=0.0, sway=0.35, keep=None, up=(0, 0, 1), pic=False, box=None):
        """A blade along pts. taper: width share at foot, middle (t = 0.5) and tip. pic: the cell has its outline in the picture (fern, aloe), the ribbon is as wide everywhere."""
        self.items.append(("ribbon", cell, np.asarray(pts, float), width, None if side is None else np.asarray(side, float), fold, taper, nv1, dry, sway, self.r.random() if keep is None else keep, up, pic, box, self._ph()))
        self.top = max(self.top, float(np.max(np.asarray(pts)[:, 2])))

    def stem(self, box, pts, r0, r1, sides=5, seg1=3, keep=1.0, cell="stems", ends=False):
        self.items.append(("stem", cell, box, np.asarray(pts, float), r0, r1, sides, seg1, keep, PC.phase(self.branch, 0), ends))
        self.top = max(self.top, float(np.max(np.asarray(pts)[:, 2])))

    def tube(self, cell, pts, radii, sides=4, sway=0.3, keep=None):
        """A living tube along pts (green onion)."""
        self.items.append(("tube", cell, np.asarray(pts, float), np.asarray(radii, float), sides, sway, self.r.random() if keep is None else keep, self._ph()))
        self.top = max(self.top, float(np.max(np.asarray(pts)[:, 2])))

    def stalk(self, a, b, w=0.0028, box="green", sag=0.0, keep=None):
        """Leaf stalk: a narrow strip, one bend."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        m = (a + b) / 2 + [0, 0, sag]
        self.items.append(("stalk", box, np.stack([a, m, b]), w, self.r.random() if keep is None else keep, self._ph()))

    def fruit(self, cell, p, axis, prof, sides=6, sides1=4, sway=0.1, keep=1.0, box=None, bend=0.0, rough=0.0):
        """Body round an axis: prof = [(t along the axis in metres, radius), ...] (closed() and globe() give round ends); bend = metres its middle leaves the axis; rough = how far its skin stands in and out."""
        self.items.append(("fruit", cell, box, np.asarray(p, float), unit(axis), prof, sides, sides1, sway, keep, bend, self._ph(), rough))
        self.top = max(self.top, float(p[2]))

    def group(self):
        self.branch += 1
        return self.branch

    # ------------------------------------------------ writing

    def _g(self, z, add=0.0):
        if self.anchored:
            return 1.0 - min(1.0, add)
        return 1.0 - min(1.0, self.flex * max(0.0, z / max(self.top, 0.05)) ** 1.5 + add)

    def write(self, mb, F, lod, thin=0.4, far=None, ripe=1.0):
        """Level 0 and 1 of the plant into mb with the frame F. thin = share of the leaves that is gone in level 1."""
        c = cells()
        thin = thin + (1 - thin) * SQUEEZE[1] if lod else SQUEEZE[0]
        dense = (getattr(self, "name", None) or "").startswith(("tomato", "kyuri", "goya", "asagao", "taro"))      # walls of sprays keep their cover by themselves
        big = 1.0 + (0.43 * thin + (0.0 if dense else 0.35 * SQUEEZE[1]) if lod else 0.5 * thin)       # what the limit takes away in number comes back in size: same cover at the change of level
        for it in self.items:
            kind = it[0]
            if kind == "leaf":
                _, cell, p, R, k, sh, nu, nv, dry, sway, keep, grow, nv1, ph, dome, hinge = it
                if keep < thin:
                    continue
                if grow > 1.05:
                    k = k * big
                elif lod and dome:
                    k = k * 1.10                                                                # a round head of few corners is smaller than the round one
                if hinge and not lod:
                    self._feather(mb, F, c[cell], p, R, k, sh, hinge, dry, sway, ph)
                    continue
                g, y1, hw = _grid(cell, 1 if lod else nu, nv1 if lod else nv)
                rows, uvs, cols = [], [], []
                for pts, uv in g:
                    X, Y = np.array([q[0] for q in pts]), np.array([q[1] for q in pts])
                    if dome:
                        q = np.stack([X, Y, np.full_like(X, dome * 0.4) if lod and nv1 == 1 else dome - np.hypot(X, Y) ** 2 / hw ** 2 * dome * 1.3], -1)
                    else:
                        q = L.bend(X, Y, y1, hw, *(sh[:3] if not lod else (0.0, sh[1], 0.0)), sh[3], 2.0, sh[4], sh[5])
                    w = p + (q * k) @ R.T
                    rows.append(F.p(w))
                    uvs.append(uv)
                    t = max(0.0, pts[0][1] / max(y1, 1e-6))
                    cols.append([(1.0, self._g(p[2], sway * t), 1.0 - dry, ph)] * len(pts))
                PC.sheet(mb, rows, uvs, LEAF, None, cols)
            elif kind == "ribbon":
                _, cell, pts, width, side, fold, taper, nv1, dry, sway, keep, up, pic, box, ph = it
                if keep < thin:
                    continue
                if lod:
                    pts = _resample(pts, nv1)
                    width = width * (1.0 + 0.6 * thin if keep < 1 else 1.0)
                self._ribbon(mb, F, c[cell].rect if box is None else c[cell].boxes[box], pts, width, side, fold if not lod else 0.0, taper, dry, sway, up, pic, ph)
            elif kind == "stem":
                _, cell, box, pts, r0, r1, sides, seg1, keep, ph, ends = it
                if keep < thin * 0.8:
                    continue
                if lod:
                    if max(r0, r1) < 0.0014:
                        continue
                    pts, sides = _resample(pts, min(seg1, 2, len(pts) - 1)), 3
                rect = c[cell].boxes[box] if box else c[cell].rect
                self._tube(mb, F, rect, pts, np.linspace(r0, r1, len(pts)), sides, ph)
            elif kind == "tube":
                _, cell, pts, rad, sides, sway, keep, ph = it
                if keep < thin:
                    continue
                if lod:
                    pts, rad, sides = pts[[0, 2, 4]], rad[[0, 2, 4]] * 1.2, 3
                self._tube(mb, F, c[cell].rect, pts, rad, sides, ph, sway)
            elif kind == "stalk":
                _, box, pts, w, keep, ph = it
                if keep < thin:
                    continue
                if lod:                                                                     # 3 mm wide: nobody sees it where level 1 stands, its triangles go to leaves
                    continue
                self._ribbon(mb, F, c["stems"].boxes[box], pts, w, None, 0.0, (1, 1, 1), 0.0, 0.05, (0, 0, 1), True, ph)
            elif kind == "fruit":
                _, cell, box, p, ax, prof, sides, sides1, sway, keep, bend, ph, rough = it
                if keep < thin:
                    continue
                if lod and len(prof) > 4:
                    prof = [prof[0], prof[len(prof) // 3], prof[(2 * len(prof)) // 3], prof[-1]]
                elif lod and len(prof) == 4:
                    prof = [prof[0], max(prof, key=lambda q: q[1]), prof[-1]]
                h = prof[-1][0]
                ref = unit(np.cross(ax, [0.31, 0.95, 0.1]))
                pts = np.array([p + ax * t + ref * bend * math.sin(math.pi * t / max(h, 1e-6)) for t, _ in prof])
                self._tube(mb, F, c[cell].rect if box is None else c[cell].boxes[box], pts, np.array([q[1] for q in prof]), sides1 if lod else sides, ph, sway, slope=True, rough=0.0 if lod else rough)

    def _feather(self, mb, F, c, p, R, k, sh, hinge, dry, sway, ph):
        """The picture cut along the rib and between the pairs (CUTS = shares of its height); every piece turns about the rib."""
        hang, fine = hinge
        rows = [i for i, r in enumerate(c.rows) if r[1] > r[0]]
        s = c.size[1] / len(c.rows)
        y0, y1 = c.window[1] + rows[0] * s, c.window[1] + (rows[-1] + 1) * s
        Y = [lerp(y0, y1, q) for q in CUTS]
        rib = L.bend(np.zeros(len(Y)), np.array(Y), y1, 0.1, 0.0, sh[1], 0.0, 0.0, 2.0, sh[4], sh[5]) * k
        tw = [sh[4] * max(0.0, y / y1) for y in Y]

        def ext(a, b):
            e = [c.extent(lerp(a, b, q / 10)) for q in range(11)]
            e = [q for q in e if q[1] > q[0]] or [(-0.01, 0.01)]
            return min(q[0] for q in e), max(q[1] for q in e)

        def put(grid, uv, t):
            col = (1.0, self._g(p[2], sway * t), 1.0 - dry, ph)
            PC.sheet(mb, [[F.p(p + q @ R.T) for q in row] for row in grid], uv, LEAF, None, [[col] * len(row) for row in grid])
        for j in range(len(Y) - 1):
            ya, yb = Y[j], Y[j + 1]
            T = unit(rib[j + 1] - rib[j])
            X = unit(np.array([math.cos(tw[j]), 0, -math.sin(tw[j])]))
            Z = unit(np.cross(X, T))
            x0, x1 = ext(ya, yb)
            t = max(0.0, yb / y1)
            if j == len(Y) - 2:                                                             # the leaflet at the end nods
                P, U = [], []
                for q, a in ((0.0, 0.0), (0.5, hang[7] * 0.4), (1.0, hang[7] * 1.1)) if fine else ((0.0, 0.0), (1.0, hang[7] * 0.7)):
                    m = rib[j] + (T * math.cos(a) - Z * math.sin(a)) * (yb - ya) * k * q
                    P.append([m + X * x0 * k - Z * 0.25 * abs(x0) * k, m, m + X * x1 * k - Z * 0.25 * abs(x1) * k])
                    U.append([c.uv(x, lerp(ya, yb, q)) for x in (x0, 0.0, x1)])
                put(P, U, 1.0)
                continue
            for w, a in ((x0, hang[2 * j]), (x1, hang[2 * j + 1])):
                sg = 1.0 if w > 0 else -1.0
                rows3, uv3 = [], []
                for m, y, da in ((rib[j], ya, -0.22), (rib[j + 1], yb, 0.18)):               # the leaflet turns a little about its own rib
                    v = lambda b: X * sg * math.cos(b) - Z * math.sin(b)
                    if fine:
                        q1 = m + v((a + da) * 0.45) * abs(w) * 0.5 * k
                        rows3.append([m, q1, q1 + v((a + da) * 1.55) * abs(w) * 0.5 * k])
                        uv3.append([c.uv(0.0, y), c.uv(0.5 * w, y), c.uv(w, y)])
                    else:
                        rows3.append([m, m + v(a + da) * abs(w) * k])
                        uv3.append([c.uv(0.0, y), c.uv(w, y)])
                if sg < 0:
                    rows3, uv3 = [q[::-1] for q in rows3], [q[::-1] for q in uv3]
                put(rows3, uv3, t)

    def _ribbon(self, mb, F, rect, pts, width, side, fold, taper, dry, sway, up, pic, ph):
        n = len(pts)
        t = np.linspace(0, 1, n)
        tan = np.gradient(pts, axis=0)
        u0, v0, u1, v1 = rect
        e = 0.02 * (u1 - u0)
        rows, uvs, cols = [], [], []
        w = np.interp(t, [0, 0.5, 1], taper) if len(taper) == 3 else np.interp(t, np.linspace(0, 1, len(taper)), taper)
        for i in range(n):
            y = unit(tan[i])
            s = np.asarray(side, float) if side is not None else np.cross(y, up)
            s = s - y * np.dot(s, y)
            if np.linalg.norm(s) < 1e-3:
                s = np.cross(y, [0.7, 0.7, 0.1])
            s = unit(s)
            z = np.cross(s, y)
            h = 0.5 * width * w[i]
            v = lerp(v0, v1, 0.004 + 0.992 * t[i])
            g = self._g(pts[i][2], sway * t[i] ** 1.5)
            col = (1.0, g, 1.0 - dry, ph)
            if i == n - 1 and w[i] < 0.05:
                rows.append([F.p(pts[i])]); uvs.append([((u0 + u1) / 2, v)]); cols.append([col])
            elif fold:
                q = [pts[i] - s * h * math.cos(fold) + z * h * math.sin(fold), pts[i], pts[i] + s * h * math.cos(fold) + z * h * math.sin(fold)]
                rows.append([F.p(x) for x in q]); uvs.append([(u0 + e, v), ((u0 + u1) / 2, v), (u1 - e, v)]); cols.append([col] * 3)
            else:
                rows.append([F.p(pts[i] - s * h), F.p(pts[i] + s * h)]); uvs.append([(u0 + e, v), (u1 - e, v)]); cols.append([col] * 2)
        PC.sheet(mb, rows, uvs, LEAF, None, cols)

    def _tube(self, mb, F, rect, pts, rad, sides, ph, sway=0.0, slope=False, rough=0.0):
        """slope: the normals follow the outline (fruit), not only the ring (stems)."""
        u0, v0, u1, v1 = rect
        e = 0.06 * (u1 - u0)
        rows, uvs, nors, cols = [], [], [], []
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.column_stack([pts, rad]) if slope else np.asarray(pts, float), axis=0), axis=1))])
        for i, (ring, nn) in enumerate(_rings(pts, rad, sides)):
            t = arc[i] / max(arc[-1], 1e-9)
            g = self._g(pts[i][2], sway)
            if slope and rad[i] < 1e-5 and i in (0, len(pts) - 1):                          # the end of a fruit is closed and round
                rows.append([F.p(pts[i])])
                nors.append([tuple(F.d(unit(np.asarray(pts[i], float) - pts[1 if i == 0 else i - 1])))])
                uvs.append([(lerp(u0, u1, 0.5), lerp(v0 + 0.002, v1 - 0.002, t))])
                cols.append([(1.0, g, 1.0, ph)])
                continue
            if rough:                                                                       # warts: the outline of a bitter melon is not smooth
                b = 1.0 + rough * np.array([math.sin(2.4 * i + 5.1 * j + 11.0 * ph) for j in range(sides)] + [math.sin(2.4 * i + 11.0 * ph)])
                ring = np.asarray(pts[i], float) + (ring - np.asarray(pts[i], float)) * b[:, None]
            rows.append([F.p(q) for q in ring])
            if slope:
                a, b = max(0, i - 1), min(len(pts) - 1, i + 1)
                ax = np.asarray(pts[b], float) - pts[a]
                nn = [unit(q * np.linalg.norm(ax) - unit(ax) * (rad[b] - rad[a])) for q in nn]
            nors.append([tuple(F.d(q)) for q in nn])
            uvs.append([(lerp(u0 + e, u1 - e, 1 - abs(1 - 2 * j / sides)), lerp(v0 + 0.002, v1 - 0.002, t)) for j in range(sides + 1)])
            cols.append([(1.0, g, 1.0, ph)] * (sides + 1))
        PC.sheet(mb, rows, uvs, LEAF, nors, cols, solid=not slope)                            # solid faces are lit one by one (_Facet): right for leaves, but fruit became cut stones

    def far(self, mb, F, name, turn=0.0, both=True):
        """Level 2: the picture of the whole plant on two crossed cards."""
        c = cells()[name]
        x0, y0, x1, y1 = c.window
        rw = [r for r in c.rows if r[1] > r[0]]
        if rw:
            x0, x1 = max(x0, min(r[0] for r in rw)), min(x1, max(r[1] for r in rw))
        z0 = max(y0, 0.0) if y0 > -0.05 else y0
        used = [i for i, r in enumerate(c.rows) if r[1] > r[0]]
        if used:                                                                              # without the empty rows over the plant
            y1 = c.window[1] + (used[-1] + 1) * c.size[1] / len(c.rows)
        for k in range(2 if both else 1):
            a = turn + k * math.pi / 2
            s, nrm = np.array([math.cos(a), math.sin(a), 0]), np.array([math.sin(a), -math.cos(a), 0])
            rows, uvs, nors, cols = [], [], [], []
            for z in (z0, y1):
                xs = (x0, x1)
                rows.append([F.p(s * x + [0, 0, z]) for x in xs])
                uvs.append([c.uv(x, z) for x in xs])
                nors.append([tuple(unit(F.d(nrm * 0.5 + [0, 0, 0.6] + s * 0.5 * (1 if x > 0 else -1)))) for x in xs])
                cols.append([(1.0 if z > 0.1 else 0.6, 0.9 if z > 0.1 else 1.0, 1.0, PC.phase(k * 5, k * 3))] * 2)
            PC.sheet(mb, rows, uvs, LEAF, nors, cols, solid=False)


def closed(prof, first=True, last=True):
    """Outline of a fruit with its ends drawn round to a point."""
    p = [tuple(q) for q in prof]
    if last and p[-1][1] > 1e-5:
        (t0, r0), (t1, r1) = p[-2], p[-1]
        p.append((t1 + max(0.18 * r1, 0.0006), 0.0))
    if first and p[0][1] > 1e-5:
        p.insert(0, (p[0][0] - max(0.18 * p[0][1], 0.0004), 0.0))
    return p


def globe(R, squash=0.92, n=4):
    """Profile of a round fruit, n steps from pole to pole, middle at 0."""
    return [(-math.cos(math.pi * i / n) * R * squash, max(0.0, math.sin(math.pi * i / n)) * R if 0 < i < n else 0.0) for i in range(n + 1)]


def _resample(pts, n):
    if len(pts) - 1 <= n:
        return pts
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    s = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(s, d, pts[:, k]) for k in range(3)], 1)


def _rings(pts, rad, sides, start=0.0):
    pts = np.asarray(pts, float)
    tan = np.array([unit(q) if np.linalg.norm(q) > 1e-9 else np.array([0, 0, 1.0]) for q in np.gradient(pts, axis=0)])
    ref = np.array([0, 0, 1.0]) if abs(tan[0][2]) < 0.9 else np.array([1.0, 0, 0])
    n = unit(ref - tan[0] * np.dot(ref, tan[0]))
    a = start + 2 * math.pi * np.arange(sides + 1) / sides
    out = []
    for i in range(len(pts)):
        m = n - tan[i] * np.dot(n, tan[i])
        n = unit(m) if np.linalg.norm(m) > 1e-6 else n
        b = np.cross(tan[i], n)
        d = np.cos(a)[:, None] * n + np.sin(a)[:, None] * b
        out.append((pts[i] + d * rad[i], d))
    return out


def curve(p0, d0, length, n=5, to=(0, 0, 1), pull=1.0, wobble=0.0, r=None):
    """Points of a stem or blade: starts along d0 and is drawn towards `to` (pull = share per length)."""
    p, d = np.asarray(p0, float), unit(d0)
    to = np.asarray(to, float)
    out = [p]
    for i in range(n):
        d = unit(d + to * pull / n + (0 if r is None or not wobble else r.normal(0, wobble, 3) / math.sqrt(n)))
        p = p + d * length / n
        out.append(p)
    return np.array(out)


def at(pts, t):
    """(point, direction) at the share t of a polyline."""
    x = min(max(t, 0.0), 1.0) * (len(pts) - 1)
    i = min(int(x), len(pts) - 2)
    return lerp(pts[i], pts[i + 1], x - i), unit(pts[i + 1] - pts[i])


def polar(a, e=0.0):
    """Unit vector: azimuth a, elevation e."""
    return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])


# ---------------------------------------------------------------- vessels: Standard materials, one sheet, only faces that look outwards

def _uv(rect, u, v, pad=0.01):
    u0, v0, u1, v1 = rect
    u, v = pad + (1 - 2 * pad) * u, pad + (1 - 2 * pad) * v
    return (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)


def loft(mb, F, outline, prof, cell, mat, flat=False):
    """Skin over rings. outline(off) = (points (m, 2), normals (m, 2), u (m)): one ring, counter-clockwise from above; prof = [(off, z, v), ...] in the order bottom to top for an outer wall,
    top to bottom for an inner one. The lines of the profile are smooth inside one call; make an edge by calling twice."""
    rect = ware(cell)
    rings = []
    for off, z, v in prof:
        p, n, u = outline(off)
        zz = np.full(len(p), z) if np.isscalar(z) else np.asarray(z)
        rings.append((np.concatenate([p, zz[:, None]], 1), n, u, v))
    for i in range(len(prof) - 1):
        ids = [[mb.v(q) for q in F.p(rings[k][0])] for k in (i, i + 1)] if i == 0 else [ids[1], [mb.v(q) for q in F.p(rings[i + 1][0])]]
        ns = []
        for k in (i, i + 1):
            lo, hi = (max(0, k - 1), min(len(prof) - 1, k + 1)) if not flat else (i, i + 1)
            dr, dz = prof[hi][0] - prof[lo][0], float(np.mean(prof[hi][1])) - float(np.mean(prof[lo][1]))
            ln = math.hypot(dr, dz) or 1.0
            n = np.concatenate([rings[k][1] * dz / ln, np.full((len(rings[k][1]), 1), -dr / ln)], 1)
            ns.append(F.d(n))
        u = rings[i][2]
        for j in range(len(u) - 1):
            if np.linalg.norm(rings[i][0][j] - rings[i][0][j + 1]) < 1e-7 and np.linalg.norm(rings[i + 1][0][j] - rings[i + 1][0][j + 1]) < 1e-7:
                continue
            q = [(0, j), (0, j + 1), (1, j + 1), (1, j)]
            pts = [ids[a][b] for a, b in q]
            if np.linalg.norm(rings[i + 1][0][j] - rings[i + 1][0][j + 1]) < 1e-7:
                q, pts = q[:3], pts[:3]
            mb.face(pts, [_uv(rect, u[b] if np.isscalar(u[b]) else u[b][0], prof[i + a][2]) for a, b in q], mat, [tuple(ns[a][b]) for a, b in q])


def circle(sides, rep=2, start=0.0, u0=0.0):
    """Outline for loft(): off = radius. The picture goes round rep times half the pot, there and back, so it has no seam."""
    a = start + 2 * math.pi * np.arange(sides + 1) / sides
    d = np.stack([np.cos(a), np.sin(a)], 1)
    t = np.arange(sides + 1) / sides * rep + u0
    u = np.abs((t % 2) - 1)

    def f(off):
        return d * off, d, u
    return f


def rounded(a, b, rc, nc=2):
    """Outline of a box with round corners: off is added to the half sides a (x) and b (y); nc = even. Long sides show the whole picture, short ones a part."""
    def f(off):
        A2, B2, R = a + off, b + off, max(rc + off, 0.002)
        p, n, u = [], [], []
        k = b / a
        for q, (cx, cy, a0) in enumerate([(A2 - R, -B2 + R, -math.pi / 2), (A2 - R, B2 - R, 0), (-A2 + R, B2 - R, math.pi / 2), (-A2 + R, -B2 + R, math.pi)]):
            for i in range(nc + 1):
                an = a0 + math.pi / 2 * i / nc
                x, y = cx + R * math.cos(an), cy + R * math.sin(an)
                side_a = (q + (1 if i > nc / 2 else 0)) % 4                    # 0 front (-y), 1 right, 2 back, 3 left
                for s in ([side_a, (side_a + 1) % 4] if i == nc // 2 else [side_a]):           # the middle of a corner twice: end of one side, start of the next
                    uu = {0: (x + A2) / (2 * A2), 1: (y + B2) / (2 * B2) * k, 2: (A2 - x) / (2 * A2), 3: 1 - k + (B2 - y) / (2 * B2) * k}[s]
                    p.append((x, y)); n.append((math.cos(an), math.sin(an))); u.append(uu)
        p, n, u = p + p[:1], n + n[:1], u + u[:1]
        return np.array(p), np.array(n), np.array(u)
    return f


def soil_round(mb, F, r, z, cell, sides, rng, mound=0.02, stems=((0, 0),), rough=0.006, rings=2, mat=None):
    """Earth in a round pot: lower at the wall, higher at the stems, uneven."""
    rect = ware(cell)
    turn = rng.uniform(0, 6.28)
    vs, uv = [], []
    for i in range(rings + 1):
        q = 1 - i / (rings + 0.6) if i else 1.0
        row, ur = [], []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            x, y = r * q * math.cos(a), r * q * math.sin(a)
            h = z + mound * max(math.exp(-((x - sx) ** 2 + (y - sy) ** 2) / (0.45 * r) ** 2) for sx, sy in stems) + (rng.normal(0, rough) if i else rng.uniform(-rough, rough))
            row.append((x, y, h))
            ur.append(_uv(rect, 0.5 + 0.48 * q * math.cos(a + turn), 0.5 + 0.48 * q * math.sin(a + turn)))
        vs.append(row); uv.append(ur)
    c = (0, 0, z + mound * max(math.exp(-(sx * sx + sy * sy) / (0.45 * r) ** 2) for sx, sy in stems))
    ids = [[mb.v(q) for q in F.p(row)] for row in vs]
    ic = mb.v(F.p(c))
    P = [F.p(row) for row in vs]
    pc = F.p(c)

    def nrm(a, b, cc):
        n = np.cross(b - a, cc - a)
        return tuple(unit(n + np.array([0, 0, 1e-9])))
    m = mat or MATT
    for i in range(rings):
        for j in range(sides):
            k = (j + 1) % sides
            n = nrm(P[i][j], P[i][k], P[i + 1][k])
            mb.face([ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j]], [uv[i][j], uv[i][k], uv[i + 1][k], uv[i + 1][j]], m, [n] * 4)
    for j in range(sides):
        k = (j + 1) % sides
        mb.face([ids[-1][j], ids[-1][k], ic], [uv[-1][j], uv[-1][k], _uv(rect, 0.5, 0.5)], m, [nrm(P[-1][j], P[-1][k], pc)] * 3)


def soil_box(mb, F, a, b, z, cell, nx, ny, rng, mound=0.015, rough=0.007, u=(0.0, 1.0), mat=None, edge=0.0):
    """Earth in a box (half sides a, b) or a ridge (edge = how much deeper the border lies)."""
    rect = ware(cell)
    X, Y = np.linspace(-a, a, nx + 1), np.linspace(-b, b, ny + 1)
    H = np.array([[z + rng.normal(0, rough) + mound * (1 - (2 * j / ny - 1) ** 2) - (edge if j in (0, ny) else 0) for j in range(ny + 1)] for _ in range(nx + 1)])
    ids = [[mb.v(F.p((x, y, H[i][j]))) for j, y in enumerate(Y)] for i, x in enumerate(X)]
    gx, gy = np.gradient(H, X, Y)

    def uu(i):
        t = lerp(u[0], u[1], i / nx)
        return abs((t + 1) % 2 - 1)
    for i in range(nx):
        for j in range(ny):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            mb.face([ids[s][t] for s, t in q], [_uv(rect, uu(s), t / ny) for s, t in q], mat or MATT, [tuple(F.d(unit((-gx[s][t], -gy[s][t], 1)))) for s, t in q])


def box(mb, F, size, faces, mat, u=None):
    """Block: size (x, y, z), foot at z = 0, middle of x and y at 0. faces = {"front": cell, "side":, "top":, "back":, "bottom":}; a face without a cell is not made. Picture: u along the longer side."""
    a, b, h = size[0] / 2, size[1] / 2, size[2]
    C = {"front": [(-a, -b, 0), (a, -b, 0), (a, -b, h), (-a, -b, h)], "right": [(a, -b, 0), (a, b, 0), (a, b, h), (a, -b, h)], "back": [(a, b, 0), (-a, b, 0), (-a, b, h), (a, b, h)],
         "left": [(-a, b, 0), (-a, -b, 0), (-a, -b, h), (-a, b, h)], "top": [(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)], "bottom": [(-a, b, 0), (a, b, 0), (a, -b, 0), (-a, -b, 0)]}
    for k, pts in C.items():
        cell = faces.get(k, faces.get("side") if k in ("left", "right") else None)
        if not cell:
            continue
        r = ware(cell) if isinstance(cell, str) else cell
        n = unit(np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[1])))
        mb.face([mb.v(F.p(p)) for p in pts], [_uv(r, *q) for q in ((0, 0), (1, 0), (1, 1), (0, 1))], mat, [tuple(F.d(n))] * 4)


def part(cell, u0, u1, v0=0.0, v1=1.0):
    r = ware(cell)
    return (lerp(r[0], r[2], u0), lerp(r[1], r[3], v0), lerp(r[0], r[2], u1), lerp(r[1], r[3], v1))


def pole(mb, F, pts, r, cell, mat, sides=5, cap=True, v=(0, 1), r1=None, closed=False):
    """Stick, pole, wire, hose, cord."""
    rect = ware(cell) if isinstance(cell, str) else cell
    pts = np.asarray(pts, float)
    rad = np.linspace(r, r if r1 is None else r1, len(pts))
    rg = _rings(pts, rad, sides)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    ids = [[mb.v(q) for q in F.p(ring[:-1])] for ring, _ in rg]
    ns = [F.d(n) for _, n in rg]
    for i in range(len(pts) - 1):
        for j in range(sides):
            k = (j + 1) % sides
            t0, t1 = (lerp(v[0], v[1], d[q] / d[-1]) for q in (i, i + 1))
            ua, ub = (1 - abs(1 - 2 * q / sides) for q in (j, j + 1))
            mb.face([ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j]], [_uv(rect, ua, t0, 0.04), _uv(rect, ub, t0, 0.04), _uv(rect, ub, t1, 0.04), _uv(rect, ua, t1, 0.04)], mat,
                    [tuple(ns[i][j]), tuple(ns[i][j + 1]), tuple(ns[i + 1][j + 1]), tuple(ns[i + 1][j])])
    if cap:
        n = tuple(F.d(unit(pts[-1] - pts[-2])))
        mb.face(ids[-1], [_uv(rect, 0.5 + 0.4 * math.cos(6.283 * j / sides), 0.95 + 0.03 * math.sin(6.283 * j / sides)) for j in range(sides)], mat, [n] * sides)


def ring(mb, F, r, z, wire, cell, mat, seg=14, sides=3, ry=None):
    a = 2 * math.pi * np.arange(seg + 1) / seg
    pole(mb, F, np.stack([r * np.cos(a), (ry or r) * np.sin(a), np.full(seg + 1, z)], 1), wire, cell, mat, sides, cap=False)
