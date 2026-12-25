"""boxkit.py - what the builder houses (boxes.py) and the sheds (sheds.py) are put together from. Contracts: Design/AssetQuality/buildings/MODULES.md.

Solid      a body made of boxes that are added and cut away on an uneven grid: recessed porches, loggias, overhangs, fields that stand out by 70 mm, parapets. Its faces are
           found, not written down, so no two lie in one plane and no return is missing. The openings are told first: every wall is split so that each opening lies in one piece.
finish()   what the edges of such a body carry: corner pieces, the drip strip over the foundation, the bead under an overhang.
boards()   wood-look boards, board by board. coping(), sloped_deck() = the low roof behind a parapet. duct(), gutter_box(), pipe_down() = rainwater and coolers, painted like the wall.
"""
import math

from .core import CTX, M, MB, V, Z, Fa, add, compass, dmb, dot, fbox, frect, fprofile, mul, norm, own_rng, rect_facades, slots, sub, tube
from .walls import holes_on, wallq

# paints of the metal parts that are bought in the colour of the wall
M("IW_Bldg_TrimWhite", (0.82, 0.81, 0.78), None, None, 0.35, note="corner pieces, copings, gutters and pipes of a white house", finish="steel_paint")
M("IW_Bldg_TrimGreige", (0.63, 0.59, 0.53), None, None, 0.35, note="the same, greige", finish="steel_paint")
M("IW_Bldg_TrimTaupe", (0.42, 0.37, 0.32), None, None, 0.35, note="the same, brown grey", finish="steel_paint")
M("IW_Bldg_TrimSlate", (0.25, 0.26, 0.275), None, None, 0.35, 0.1, note="the same, dark grey", finish="steel_paint")
M("IW_Bldg_TrimBlack", (0.115, 0.118, 0.125), None, None, 0.35, 0.1, note="the same, black", finish="steel_paint")
M("IW_Bldg_BoardLight", (0.63, 0.46, 0.31), None, None, 0.25, note="wood-look boards of porches, loggias and soffits: three tones of one print", finish="wood")
M("IW_Bldg_BoardMid", (0.55, 0.385, 0.25), None, None, 0.25, finish="wood")
M("IW_Bldg_BoardDeep", (0.47, 0.315, 0.20), None, None, 0.25, finish="wood")

BASE_TOP = 0.38          # top of the strip foundation = lower edge of the siding
TRIM = {}                # wall material -> paint of its metal parts; boxes.py and sheds.py fill it
SIDES = ("front", "right", "back", "left")
E = 1e-4


def trim_of(mat):
    return TRIM.get(mat, "IW_Bldg_TrimWhite")


class Opening:
    """A window or a door that is told before the walls stand: side 0..3 = front, right, back, left; inn = how far its wall lies behind the outline; make(F) builds it."""

    def __init__(self, side, inn, a0, a1, z0, z1, make):
        self.side, self.inn, self.a0, self.a1, self.z0, self.z1, self.make = side, inn, a0, a1, z0, z1, make


class Solid:
    def __init__(self, x0, x1, y0, y1):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.Fs = rect_facades(x0, x1, y0, y1)
        self.ops, self.open, self.top = [], [], []

    # ---- telling
    def add(self, x0, x1, y0, y1, z0, z1, mat, top=None, under="IW_Bldg_Soffit"):
        """A box of wall material mat; top, under = material of its upper and lower face where they are seen (None: covered, nothing is made)."""
        if x1 - x0 > E and y1 - y0 > E and z1 - z0 > E:
            self.ops.append(("add", (x0, x1, y0, y1, z0, z1), (mat, top, under)))

    def cut(self, x0, x1, y0, y1, z0, z1, mat=None, floor=None, under=None):
        """Takes a box away. mat, floor, under = lining of the hollow; None: what the body has there."""
        self.ops.append(("cut", (x0, x1, y0, y1, z0, z1), (mat, floor, under)))

    def paint(self, x0, x1, y0, y1, z0, z1, mat):
        self.ops.append(("paint", (x0, x1, y0, y1, z0, z1), (mat,)))

    def at(self, side, a0, a1, d0, d1):
        """(x0, x1, y0, y1) of the strip a0..a1 along a side, d0..d1 out of its outline (inside: negative)."""
        F = self.Fs[side]
        p, q = F.P(a0, 0.0, d0), F.P(a1, 0.0, d1)
        return min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1])

    def F(self, side, inn=0.0):
        f = self.Fs[side]
        return f if abs(inn) < E else Fa(f.P(0.0, 0.0, -inn), f.r, f.n, f.L)

    def opening(self, side, a, z, w, h, make, inn=0.0, rim=0.05):
        self.open.append(Opening(side, inn, a - w / 2 - rim, a + w / 2 + rim, z - rim, z + h + rim, make))

    # ---- building
    def _grid(self):
        cs = [[], [], []]
        for _, b, _ in self.ops:
            for k in range(3):
                cs[k] += [b[2 * k], b[2 * k + 1]]
        self.c = []
        for v in cs:
            out = []
            for q in sorted(v):
                if not out or q - out[-1] > 5 * E:
                    out.append(q)
            self.c.append(out)
        nx, ny, nz = (len(v) - 1 for v in self.c)
        s = self.s = {}
        self.h = {}

        def span(k, lo, hi):
            v = self.c[k]
            return [i for i in range(len(v) - 1) if v[i] > lo - 5 * E and v[i + 1] < hi + 5 * E]
        for op, b, m in self.ops:
            for i in span(0, b[0], b[1]):
                for j in span(1, b[2], b[3]):
                    for k in span(2, b[4], b[5]):
                        q = (i, j, k)
                        if op == "add":
                            s[q] = m; self.h.pop(q, None)
                        elif op == "cut":
                            if q in s:
                                del s[q]
                            self.h[q] = m
                        elif q in s:
                            s[q] = (m[0],) + s[q][1:]
        self.n = (nx, ny, nz)

    def _faces(self):
        """{(side, index of the plane): {(iu, iz): material}} and the level faces [(z, +1 / -1, x0, x1, y0, y1, material)]."""
        s, h = self.s, self.h
        up = {}
        level = {}
        for (i, j, k), m in s.items():
            for side, (di, dj) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                q = (i + di, j + dj, k)
                if q in s:
                    continue
                lin = h.get(q)
                pl = (j if side == 0 else i + 1 if side == 1 else j + 1 if side == 2 else i)
                up.setdefault((side, pl), {})[(i if side in (0, 2) else j, k)] = (lin[0] if lin and lin[0] else m[0])
            for dk, t in ((1, 1), (-1, 2)):
                q = (i, j, k + dk)
                if q in s or k + dk < 0:
                    continue
                lin = h.get(q)
                mt = lin[t] if lin and lin[t] else m[t]
                if mt:
                    level.setdefault((k + 1 if dk > 0 else k, dk, mt), set()).add((i, j))
        return up, level

    def raise_(self, mb):
        """Makes the faces: outer walls as pending pieces (openings can be cut), level faces at once."""
        self._grid()
        self.mb = mb
        up, level = self._faces()
        self.pieces = {}
        cx, cy, cz = self.c
        for (side, pl), cells in sorted(up.items()):
            cu = cx if side in (0, 2) else cy
            plane = (cy if side in (0, 2) else cx)[pl]
            F = self.Fs[side]
            inn = {0: plane - self.y0, 1: self.x1 - plane, 2: self.y1 - plane, 3: plane - self.x0}[side]
            u_of = (lambda a, F=F, side=side: F.P(a, 0.0, 0.0)[0 if side in (0, 2) else 1])
            holes = []
            for o in self.open:
                if o.side == side and abs(o.inn - inn) < 2 * E:
                    u = sorted((u_of(o.a0), u_of(o.a1)))
                    holes.append((u[0] - 0.021, u[1] + 0.021, o.z0, o.z1))
            rects = _tile(cells, cu, cz, holes, (self_name(side), round(inn, 3)))
            out = []
            for u0, u1, z0, z1, mat in rects:
                p, q = ((u0, plane), (u1, plane)) if side in (0, 2) else ((plane, u0), (plane, u1))
                if side in (2, 3):
                    p, q = q, p
                wallq(mb, p, q, z0, z1, mat)
                a0, a1 = sorted((dot(sub((p[0], p[1], 0.0), F.o), F.r), dot(sub((q[0], q[1], 0.0), F.o), F.r)))
                out.append((a0, a1, z0, z1, mat))
            self.pieces.setdefault((side, round(inn, 3)), []).extend(out)
        for (k, dk, mat), cells in sorted(level.items()):
            for i0, i1, j0, j1 in _rects({c: 1 for c in cells}):
                p = [(cx[i0], cy[j0], cz[k]), (cx[i1], cy[j0], cz[k]), (cx[i1], cy[j1], cz[k]), (cx[i0], cy[j1], cz[k])]
                mb.poly_n(p, (0, 0, dk), mat)

    def fill_openings(self):
        for o in self.open:
            o.make(self.F(o.side, o.inn))

    # ---- edges
    def corners(self):
        """Outer upright edges: [(x, y, sx, sy, z0, z1, material and width of the face that looks along x, the same along y)]; the body lies at (sx, sy) of the edge."""
        s, (cx, cy, cz) = self.s, self.c
        nx, ny, nz = self.n
        out = {}
        for i in range(nx + 1):
            for j in range(ny + 1):
                for k in range(nz):
                    q = [(i - 1, j - 1, k), (i, j - 1, k), (i, j, k), (i - 1, j, k)]
                    f = [c for c in q if c in s]
                    if len(f) != 1:
                        continue
                    c = f[0]; sx, sy = (1 if c[0] == i else -1), (1 if c[1] == j else -1)
                    ex, ey = (c[0] - sx, c[1], k), (c[0], c[1] - sy, k)        # the free cell before the face that looks along x / y
                    mx, my = (self.h.get(ex) or (None,))[0] or s[c][0], (self.h.get(ey) or (None,))[0] or s[c][0]
                    lx = ly = 0.0                                              # width of the x face runs along y
                    t = c[1]
                    while (c[0], t, k) in s and (c[0] - sx, t, k) not in s and lx < 0.3:
                        lx += cy[t + 1] - cy[t]; t += sy
                    t = c[0]
                    while (t, c[1], k) in s and (t, c[1] - sy, k) not in s and ly < 0.3:
                        ly += cx[t + 1] - cx[t]; t += sx
                    out.setdefault((i, j, sx, sy), []).append((k, mx, round(min(lx, 0.3), 3), my, round(min(ly, 0.3), 3)))
        res = []
        for (i, j, sx, sy), row in out.items():
            row.sort(); cur = None
            for k, *what in row:
                if cur and cur[1] == k and cur[2] == what:
                    cur[1] = k + 1
                else:
                    if cur: res.append((cx[i], cy[j], sx, sy, cz[cur[0]], cz[cur[1]], *cur[2]))
                    cur = [k, k + 1, what]
            res.append((cx[i], cy[j], sx, sy, cz[cur[0]], cz[cur[1]], *cur[2]))
        return res


def self_name(side):
    return "%s %s" % (CTX.bid, SIDES[side])


def _rects(cells):
    """Largest runs first along the first index, then grown along the second: [(i0, i1, j0, j1)] over cells with one value."""
    left, out = dict(cells), []
    while left:
        c = min(left, key=lambda q: (q[1], q[0])); v = left[c]
        i1 = c[0]
        while left.get((i1 + 1, c[1])) == v:
            i1 += 1
        j1 = c[1]
        while all(left.get((i, j1 + 1)) == v for i in range(c[0], i1 + 1)):
            j1 += 1
        for i in range(c[0], i1 + 1):
            for j in range(c[1], j1 + 1):
                del left[(i, j)]
        out.append((c[0], i1 + 1, c[1], j1 + 1))
    return out


def _tile(cells, cu, cz, holes, name):
    """Splits a wall of the grid into few rectangles so that every hole (u0, u1, z0, z1) lies in one of them."""
    left, out = dict(cells), []

    def grow(i0, i1, k0, k1, order):
        v = left[(i0, k0)]
        ok = lambda a, b, c, d: all(left.get((i, k)) == v for i in range(a, b + 1) for k in range(c, d + 1))
        for o in order:
            while o == "u" and ok(i0 - 1, i0 - 1, k0, k1): i0 -= 1
            while o == "u" and ok(i1 + 1, i1 + 1, k0, k1): i1 += 1
            while o == "z" and ok(i0, i1, k0 - 1, k0 - 1): k0 -= 1
            while o == "z" and ok(i0, i1, k1 + 1, k1 + 1): k1 += 1
        return i0, i1, k0, k1

    def inside(h, r):
        return cu[r[0]] <= h[0] + E and cu[r[1] + 1] >= h[1] - E and cz[r[2]] <= h[2] + E and cz[r[3] + 1] >= h[3] - E
    todo = sorted(holes)
    while todo:
        h = todo.pop(0)
        ii = [i for i in range(len(cu) - 1) if cu[i + 1] > h[0] + E and cu[i] < h[1] - E]
        kk = [k for k in range(len(cz) - 1) if cz[k + 1] > h[2] + E and cz[k] < h[3] - E]
        got = {left.get((i, k)) for i in ii for k in kk}
        if len(got) != 1 or None in got or cu[ii[0]] > h[0] + E or cu[ii[-1] + 1] < h[1] - E or cz[kk[-1] + 1] < h[3] - E or cz[kk[0]] > h[2] + E:
            print("[boxkit] opening not in one wall: %s u %.2f..%.2f z %.2f..%.2f %s" % (name, *h, got)); continue
        best = max((grow(ii[0], ii[-1], kk[0], kk[-1], o) for o in (("u", "z"), ("z", "u"))), key=lambda r: (sum(inside(t, r) for t in todo), (r[1] - r[0] + 1) * (r[3] - r[2] + 1)))
        v = left[(best[0], best[2])]
        for i in range(best[0], best[1] + 1):
            for k in range(best[2], best[3] + 1):
                del left[(i, k)]
        out.append((cu[best[0]], cu[best[1] + 1], cz[best[2]], cz[best[3] + 1], v))
        todo = [t for t in todo if not inside(t, best)]
    for i0, i1, k0, k1 in _rects(left):
        out.append((cu[i0], cu[i1], cz[k0], cz[k1], cells[(i0, k0)]))
    return out


# ================================================================================================ what the edges of the body carry
def corner_piece(dm, x, y, sx, sy, z0, z1, wx, wy, mat, t=0.010, top=True):
    """An outer corner of folded metal: legs wx along the face that looks along x (it runs along y), wy along the other, t proud."""
    X, Y = x - sx * t, y - sy * t
    nx, ny = (-sx, 0.0, 0.0), (0.0, -sy, 0.0)
    yb, xb = y + sy * wx, x + sx * wy
    dm.poly_n([(X, Y, z0), (X, yb, z0), (X, yb, z1), (X, Y, z1)], nx, mat)
    dm.poly_n([(X, Y, z0), (xb, Y, z0), (xb, Y, z1), (X, Y, z1)], ny, mat)
    dm.poly_n([(X, yb, z0), (x, yb, z0), (x, yb, z1), (X, yb, z1)], (0.0, sy, 0.0), mat)
    dm.poly_n([(xb, Y, z0), (xb, y, z0), (xb, y, z1), (xb, Y, z1)], (sx, 0.0, 0.0), mat)
    if top:
        dm.poly_n([(X, Y, z1), (xb, Y, z1), (xb, y, z1), (x, y, z1), (x, yb, z1), (X, yb, z1)], Z, mat)


def finish(sol, plain=(), leg=0.055, tops=None, drip=True):
    """Corner pieces on all outer edges, the drip strip over the foundation, a bead along the lower edge of whatever hangs over. plain = materials without them (wood
    lining, concrete ...); tops(x, y) = height to which a corner that ends at the wall top goes on (gables, mono-pitch)."""
    dm = dmb(sol.mb)
    zt = max(p[3] for r in sol.pieces.values() for p in r)
    for x, y, sx, sy, z0, z1, mx, wx, my, wy in sol.corners():
        if mx in plain and my in plain:
            continue
        m = mx if mx not in plain else my
        if m in plain or z1 - z0 < 0.1:
            continue
        if tops and abs(z1 - zt) < 0.02:
            z1 = max(z1, tops(x, y))
        corner_piece(dm, x, y, sx, sy, z0, z1 - 0.004, min(leg, wx - 0.004 if wx < 0.1 else leg), min(leg, wy - 0.004 if wy < 0.1 else leg), trim_of(m))
    if not drip:
        return
    for (side, inn), row in sol.pieces.items():
        F = sol.F(side, inn)
        for a0, a1, z0, z1, mat in _joined(row):
            if mat in plain or a1 - a0 < 0.12:
                continue
            if abs(z0 - BASE_TOP) < 0.02:
                strip(dm, F, a0 - 0.012, a1 + 0.012, z0 - 0.012, 0.018, 0.026, trim_of(mat))
                frect(dm, F, a0, a1, z0 - 0.030, z0 - 0.012, -0.012, "IW_Bldg_SteelDark")          # the gap that airs the wall
            elif z0 > 2.2 and not _wall_below(sol, side, inn, a0, a1, z0):
                strip(dm, F, a0 - 0.010, a1 + 0.010, z0 - 0.006, 0.030, 0.014, trim_of(mat))


def _joined(row):
    """Pieces of one plane that stand side by side with one lower edge and one material, as one."""
    out = []
    for a0, a1, z0, z1, m in sorted(row, key=lambda p: (p[2], p[4], p[0])):
        if out and abs(out[-1][2] - z0) < E and out[-1][4] == m and abs(out[-1][1] - a0) < E:
            out[-1] = (out[-1][0], a1, z0, max(out[-1][3], z1), m)
        else:
            out.append((a0, a1, z0, z1, m))
    return out


def _wall_below(sol, side, inn, a0, a1, z):
    return any(abs(p[3] - z) < 0.01 and p[0] < a1 - 0.05 and p[1] > a0 + 0.05 for p in sol.pieces.get((side, inn), ()))


def strip(dm, F, a0, a1, z, h, d, mat, ends=True):
    """A folded strip on the wall: sloping top, front, underside."""
    dm.poly_n([F.P(a0, z + h, 0.0), F.P(a1, z + h, 0.0), F.P(a1, z + h * 0.45, d), F.P(a0, z + h * 0.45, d)], norm(add(mul(F.n, 0.5), Z)), mat)
    dm.poly_n([F.P(a0, z, d), F.P(a1, z, d), F.P(a1, z + h * 0.45, d), F.P(a0, z + h * 0.45, d)], F.n, mat)
    dm.poly_n([F.P(a0, z, 0.0), F.P(a1, z, 0.0), F.P(a1, z, d), F.P(a0, z, d)], (0, 0, -1), mat)
    if ends:
        for a, s in ((a0, -1), (a1, 1)):
            dm.poly_n([F.P(a, z, 0.0), F.P(a, z, d), F.P(a, z + h * 0.45, d), F.P(a, z + h, 0.0)], mul(F.r, s), mat)


BOARDS = ("IW_Bldg_BoardLight", "IW_Bldg_BoardMid", "IW_Bldg_BoardDeep")


def _tone(r, last):
    k = r.random()
    m = BOARDS[1] if k < 0.46 else BOARDS[0] if k < 0.76 else BOARDS[2]
    return m if m != last or r.random() < 0.5 else BOARDS[(BOARDS.index(m) + 1) % 3]


def boards(mb, F, a0, a1, z0, z1, d=0.010, pitch=0.12, upright=True, holes=(), r=None, gap=0.006):
    """Wood-look boards on a wall, each its own tone, split round the openings."""
    dm = dmb(mb); r = r or own_rng("boards", round(a0, 2), round(z0, 2), round(F.n[0], 1))
    hs = list(holes_on(mb, F)) + list(holes)
    n = max(1, int(round(((a1 - a0) if upright else (z1 - z0)) / pitch)))
    last = None
    for i in range(n):
        last = _tone(r, last)
        if upright:
            p0, p1 = a0 + (a1 - a0) * i / n + gap / 2, a0 + (a1 - a0) * (i + 1) / n - gap / 2
            cov = sorted((h[2], h[3]) for h in hs if h[0] < p1 - 0.004 and h[1] > p0 + 0.004)
            lo, hi = z0, z1
        else:
            p0, p1 = z0 + (z1 - z0) * i / n + gap / 2, z0 + (z1 - z0) * (i + 1) / n - gap / 2
            cov = sorted((h[0], h[1]) for h in hs if h[2] < p1 - 0.004 and h[3] > p0 + 0.004)
            lo, hi = a0, a1
        q = lo
        for c0, c1 in cov + [(hi, hi)]:
            if c0 - q > 0.02:
                if upright: frect(dm, F, p0, p1, q, min(c0, hi), d, last)
                else: frect(dm, F, q, min(c0, hi), p0, p1, d, last)
            q = max(q, c1)


def soffit_boards(mb, x0, x1, y0, y1, z, along="x", pitch=0.12, r=None, gap=0.006, slope=None):
    """The same under a ceiling at height z (boards run along x or y); slope = f(x, y) -> z for a soffit that rises."""
    dm = dmb(mb); r = r or own_rng("soffit", round(x0, 2), round(y0, 2), round(z, 2))
    f = slope or (lambda x, y: z)
    n = max(1, int(round(((y1 - y0) if along == "x" else (x1 - x0)) / pitch)))
    last = None
    for i in range(n):
        last = _tone(r, last)
        if along == "x":
            p0, p1 = y0 + (y1 - y0) * i / n + gap / 2, y0 + (y1 - y0) * (i + 1) / n - gap / 2
            q = [(x0, p0), (x1, p0), (x1, p1), (x0, p1)]
        else:
            p0, p1 = x0 + (x1 - x0) * i / n + gap / 2, x0 + (x1 - x0) * (i + 1) / n - gap / 2
            q = [(p0, y0), (p1, y0), (p1, y1), (p0, y1)]
        dm.poly_n([(x, y, f(x, y)) for x, y in q], (0, 0, -1), last)


def coping(dm, x0, x1, y0, y1, z, mat, h=0.035, out=0.022, along=None, ends=(True, True)):
    """Folded cap on a parapet x0..x1, y0..y1 with its top at z: front, back, top, both undersides, cover strips over the joints every 3.6 m."""
    along = along or ("x" if x1 - x0 > y1 - y0 else "y")
    if along == "x":
        F = Fa((x0, y0, 0.0), (1, 0, 0), (0, -1, 0), x1 - x0); t = y1 - y0
    else:
        F = Fa((x1, y0, 0.0), (0, 1, 0), (1, 0, 0), y1 - y0); t = x1 - x0
    a0, a1 = 0.0, F.L
    fbox(dm, F, a0, a1, z - h, z, -t - out, out, mat, skip_back=False, extra_skip=[mul(F.r, -1 if not ends[0] else 0), mul(F.r, 1 if not ends[1] else 0)])
    n = int(F.L // 3.64)
    for i in range(n):
        a = F.L * (i + 1) / (n + 1)
        fbox(dm, F, a - 0.03, a + 0.03, z - h - 0.003, z + 0.003, -t - out - 0.003, out + 0.003, mat, skip_back=False)


def duct(dm, F, a, z0, z1, mat, w=0.075, d=0.06):
    """Cover of a cooler's pipes up the wall, with its cap at the hole and clips."""
    fbox(dm, F, a - w / 2, a + w / 2, z0, z1, 0.0, d, mat)
    fbox(dm, F, a - w / 2 - 0.012, a + w / 2 + 0.012, z1 - 0.02, z1 + 0.085, 0.0, d + 0.014, mat)
    n = int((z1 - z0) // 1.9)
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 1) / (n + 1)
        fbox(dm, F, a - w / 2 - 0.004, a + w / 2 + 0.004, z - 0.035, z + 0.035, 0.0, d + 0.004, mat)


def pipe_down(dm, F, a, z_top, z_foot, mat, d=0.055, r=0.028, swan=0.0):
    """Rain pipe with holders and a shoe; swan = how far out of the wall it begins (under a gutter)."""
    top = [F.P(a, z_top, d + swan), F.P(a, z_top - 0.10, d + swan), F.P(a, z_top - 0.10 - max(0.12, swan * 0.8), d)] if swan > 0.03 else [F.P(a, z_top, d)]
    foot = max(z_foot, 0.0)
    tube(dm, top + [F.P(a, foot + 0.12, d)] + ([F.P(a, foot + 0.06, d + 0.09)] if foot > 2 else [F.P(a, 0.0, d)]), r, mat, sides=6)
    z = z_top - 0.6 - swan
    while z > foot + 0.3:
        fbox(dm, F, a - r - 0.006, a + r + 0.006, z - 0.016, z + 0.016, 0.0, d + r + 0.005, mat)
        z -= 1.25


def box_gutter(dm, F, a0, a1, z, d0, mat, w=0.105, h=0.085, fall=0.02):
    """Square gutter hung before d0: front, back, underside, inside, ends; z = its upper edge."""
    za, zb = z, z - fall
    def q(d, dz0, dz1, n):
        dm.poly_n([F.P(a0, za + dz0, d), F.P(a1, zb + dz0, d), F.P(a1, zb + dz1, d), F.P(a0, za + dz1, d)], n, mat)
    q(d0 + w, -h, 0.0, F.n); q(d0 + w - 0.006, -h + 0.01, 0.0, mul(F.n, -1))
    q(d0, -h, 0.02, mul(F.n, -1)); q(d0 + 0.006, -h + 0.01, 0.02, F.n)
    dm.poly_n([F.P(a0, za - h, d0), F.P(a1, zb - h, d0), F.P(a1, zb - h, d0 + w), F.P(a0, za - h, d0 + w)], (0, 0, -1), mat)
    dm.poly_n([F.P(a0, za - h + 0.01, d0), F.P(a1, zb - h + 0.01, d0), F.P(a1, zb - h + 0.01, d0 + w), F.P(a0, za - h + 0.01, d0 + w)], Z, "IW_Bldg_SteelDark")
    dm.poly_n([F.P(a0, za, d0 + w - 0.006), F.P(a1, zb, d0 + w - 0.006), F.P(a1, zb, d0 + w), F.P(a0, za, d0 + w)], Z, mat)
    for a, zz, s in ((a0, za, -1), (a1, zb, 1)):
        dm.poly_n([F.P(a, zz - h, d0), F.P(a, zz - h, d0 + w), F.P(a, zz, d0 + w), F.P(a, zz + 0.02, d0)], mul(F.r, s), mat)


# ================================================================================================ pitched roofs: stand-ins until P3 (roofs.py brings gable_roof_on and pent_roof)
try:
    from .roofs import gable_roof_on, pent_roof
except ImportError:                  # stand-in until P3: same names, same arguments, plain forms; goes away with the merge
    def _slab(mb, top, t, mat, fascia, soffit, edges, under=None):
        """A roof plane given by its upper polygon (seen from above, counter-clockwise), t thick (upright); edges = indices of the open edges."""
        n = norm(_newell(top))
        e = norm((n[1], -n[0], 0.0)) if abs(n[2]) < 0.9999 else (1.0, 0.0, 0.0)
        s = norm((n[1] * e[2] - n[2] * e[1], n[2] * e[0] - n[0] * e[2], n[0] * e[1] - n[1] * e[0]))
        kit = CTX.kit if CTX.kit is not None else dmb(mb)
        mb.poly_n(top, n, mat, basis=(e, s))
        lo = [(p[0], p[1], p[2] - t) for p in top]
        if soffit:
            kit.poly_n(lo, mul(n, -1), soffit)
        for i in edges:
            j = (i + 1) % len(top)
            a, b = top[i], top[j]
            d = (b[0] - a[0], b[1] - a[1], 0.0)
            kit.poly_n([lo[i], lo[j], b, a], norm((d[1], -d[0], 0.0)), fascia)

    def _newell(p):
        from .core import newell
        return newell(p)

    def gable_roof_on(mb, x0, x1, y0, y1, z_eave, pitch, axis, mat, wall_mat, kind="gable", ends=None, eave=None, verge=None, high=1, setback=0.91, high_eave=None, meets=(), walls=(),
                      valleys=True, gutter=True, pipes=None, z_foot=0.0, steps=None, tri=True, era=None, **look):
        tan = [float(q) / 10 if q > 1.2 else float(q) for q in (pitch if isinstance(pitch, (tuple, list)) else (pitch, pitch))]
        e = 0.4 if eave is None else eave; v = 0.3 if verge is None else verge; he = e if high_eave is None else high_eave
        fas, sof, pip = look.get("fascia") or "IW_Bldg_Fascia", look.get("soffit") or "IW_Bldg_Soffit", look.get("pipe") or "IW_Bldg_PipeIvory"
        t = look.get("fascia_h") or 0.15; lift = 0.05
        dm = dmb(mb)
        # own frame: u along the ridge, w across it
        P = (lambda u, w, z: (u, w, z)) if axis == "x" else (lambda u, w, z: (-w, u, z))
        u0, u1, w0, w1 = (x0, x1, y0, y1) if axis == "x" else (y0, y1, -x1, -x0)
        if axis != "x" and kind == "shed": high = -high
        if axis != "x": tan = tan[::-1]
        span = w1 - w0
        if kind == "shed":
            k = tan[0]
            zr = z_eave + k * span
            lw, hw, s = (w0, w1, 1) if high > 0 else (w1, w0, -1)
            z = lambda w: z_eave + k * abs(w - lw) * (1 if (w - lw) * s >= 0 else -1) + lift
            a, b = lw - s * e, hw + s * he
            top = [P(u0 - v, a, z(a)), P(u1 + v, a, z(a)), P(u1 + v, b, z(b)), P(u0 - v, b, z(b))]
            _slab(mb, top if s > 0 else [top[1], top[0], top[3], top[2]], t, mat, fas, sof, (0, 1, 2, 3))
            if tri and wall_mat:
                for u, n in ((u0, -1), (u1, 1)):
                    q = [P(u, lw, z_eave), P(u, hw, z_eave), P(u, hw, zr)]
                    mb.poly_n(q, sub(P(n, 0, 0), P(0, 0, 0)), wall_mat)
                q = [P(u0, hw, z_eave), P(u1, hw, z_eave), P(u1, hw, zr), P(u0, hw, zr)]
                mb.poly_n(q, sub(P(0, s, 0), P(0, 0, 0)), wall_mat)
            eaves = [(a, z(a), -s)]
            ridge = zr
        elif kind == "hip":
            r = span / 2; zr = z_eave + tan[0] * r; z = lambda q: z_eave - tan[0] * q + lift
            ext = min(r, (u1 - u0) / 2)
            c0, c1 = (u0 + r, u1 - r) if u1 - u0 > span else ((u0 + u1) / 2,) * 2
            mw = (w0 + w1) / 2; zt = zr + lift
            A, B, C, D_ = P(u0 - e, w0 - e, z(e)), P(u1 + e, w0 - e, z(e)), P(u1 + e, w1 + e, z(e)), P(u0 - e, w1 + e, z(e))
            R0, R1 = P(c0, mw, zt), P(c1, mw, zt)
            for q in ([A, B, R1, R0], [B, C, R1], [C, D_, R0, R1], [D_, A, R0]):
                _slab(mb, q if q[-1] != q[-2] else q[:-1], t, mat, fas, sof, (0,))
            eaves = [(w0 - e, z(e), -1), (w1 + e, z(e), 1)]
            ridge = zr
        else:
            wr = (tan[1] * w1 + tan[0] * w0) / (tan[0] + tan[1]); zr = z_eave + tan[0] * (wr - w0)
            for (wa, k, s) in ((w0, tan[0], 1), (w1, tan[1], -1)):
                zz = lambda w: z_eave + k * (w - wa) * s + lift
                a = wa - s * e
                q = [P(u0 - v, a, zz(a)), P(u1 + v, a, zz(a)), P(u1 + v, wr, zz(wr)), P(u0 - v, wr, zz(wr))]
                _slab(mb, q if s > 0 else [q[1], q[0], q[3], q[2]], t, mat, fas, sof, (0, 1, 3))
            if tri and wall_mat:
                for u, n in ((u0, -1), (u1, 1)):
                    mb.poly_n([P(u, w0, z_eave), P(u, w1, z_eave), P(u, wr, zr)], sub(P(n, 0, 0), P(0, 0, 0)), wall_mat)
            cap0, cap1 = P(u0 - v, wr, zr + lift), P(u1 + v, wr, zr + lift)
            for s in (-1, 1):
                k = tan[0] if s < 0 else tan[1]
                q = [add(cap0, (0, 0, 0.035)), add(cap1, (0, 0, 0.035)), add(cap1, sub(P(0, s * 0.11, 0.008 - k * 0.11), P(0, 0, 0))), add(cap0, sub(P(0, s * 0.11, 0.008 - k * 0.11), P(0, 0, 0)))]
                dm.poly_n(q, norm(add(sub(P(0, s * k, 0), P(0, 0, 0)), Z)), look.get("cap") or "IW_Bldg_SteelDark")
            eaves = [(w0 - e, z_eave - tan[0] * e + lift, -1), (w1 + e, z_eave - tan[1] * e + lift, 1)]
            ridge = zr
        if gutter:
            for k, (w, z_, s) in enumerate(eaves):
                nn = sub(P(0, s, 0), P(0, 0, 0)); rr = (-nn[1], nn[0], 0.0)
                L = u1 - u0 + 2 * v
                o = P(u0 - v, w, 0.0) if dot(sub(P(1, 0, 0), P(0, 0, 0)), rr) > 0 else P(u1 + v, w, 0.0)
                G = Fa(o, rr, nn, L)
                box_gutter(dm, G, 0.03, L - 0.03, z_ - 0.03, 0.0, pip)
                ov = e
                Gw = Fa(add(o, mul(nn, -ov)), rr, nn, L)
                if pipes is None:
                    spots = [(own_rng("pipe", k, round(w, 2)).choice((v + 0.16, L - v - 0.16)), z_foot)]
                elif pipes is False:
                    spots = []
                else:
                    spots = []
                    for q in pipes:
                        g = sub((q[0], q[1], 0.0), Gw.o)
                        if abs(dot(g, nn)) < 0.35 and -0.1 < dot(g, rr) < L + 0.1:
                            spots.append((min(L - v - 0.10, max(v + 0.10, dot(g, rr))), q[2] if len(q) > 2 else z_foot))
                for a, zf in spots:
                    pipe_down(dm, Gw, a, z_ - 0.03 - 0.085, zf, pip, swan=max(0.0, ov))
        return ridge, z_eave - tan[0] * e

    def pent_roof(mb, F, a0, a1, z_wall, depth, pitch, mat, ends=(True, True), corner=None, gutter=True, wall_d=0.0, wall_mat=None, verge=None, pipes=None, z_foot=0.0, steps=None,
                  arms=None, era=None, **look):
        k = float(pitch) / 10 if pitch > 1.2 else float(pitch)
        fas, sof, pip = look.get("fascia") or "IW_Bldg_Fascia", look.get("soffit") or "IW_Bldg_Soffit", look.get("pipe") or "IW_Bldg_PipeIvory"
        vg = (0.20 if wall_d > 0.05 else 0.0) if verge is None else verge
        b0, b1 = a0 - (vg if ends[0] is True else 0.0), a1 + (vg if ends[1] is True else 0.0)
        c0, c1 = corner or (None, None)
        lift = 0.05; ze = z_wall - k * depth
        x0, x1 = b0 - (depth if c0 == "hip" else 0.0), b1 + (depth if c1 == "hip" else 0.0)
        top = [F.P(x0, ze + lift, depth), F.P(x1, ze + lift, depth), F.P(b1, z_wall + lift, 0.0), F.P(b0, z_wall + lift, 0.0)]
        _slab(mb, top, look.get("fascia_h") or 0.12, mat, fas, sof, (0,) + ((1,) if ends[1] is True and not c1 else ()) + ((3,) if ends[0] is True and not c0 else ()))
        dm = dmb(mb)
        fbox(dm, F, b0, b1, z_wall + lift - 0.02, z_wall + lift + 0.09, 0.0, 0.012, look.get("flash") or fas)
        if wall_d > 0.05 and wall_mat:
            zl = z_wall - k * wall_d
            for a, s, on in ((a0, -1, ends[0] is True and not c0), (a1, 1, ends[1] is True and not c1)):
                if on:
                    mb.poly_n([F.P(a, zl, 0.0), F.P(a, zl, wall_d), F.P(a, z_wall, 0.0)], mul(F.r, s), wall_mat)
        if gutter:
            G = Fa(F.P(0.0, 0.0, depth), F.r, F.n, F.L)
            box_gutter(dm, G, x0 + 0.02, x1 - 0.02, ze + lift - 0.02, 0.0, pip, w=0.09, h=0.075)
            for q in (pipes if pipes is not None else ([(a1 - 0.12,)] if wall_d > 0.05 and x1 - x0 > 2 else [])) or []:
                Gw = Fa(F.P(0.0, 0.0, wall_d), F.r, F.n, F.L)
                pipe_down(dm, Gw, q[0], ze - 0.06, q[1] if len(q) > 1 else z_foot, pip, swan=depth - wall_d)
        return z_wall - k * wall_d, ze
