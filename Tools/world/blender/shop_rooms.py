"""shop_rooms.py - real rooms behind the shop windows (graphics loop r1, ST-9; imported by buildings.py).

A shop front with a room is an opening in the wall, a glass pane (own object "<id>_pane", collider in the old glass plane) and one mesh
"<id>_shop_detail" (no collider) with the room and its goods: one material (IW_Bldg_ShopRoom, atlas Bldg_ShopGoods) and vertex colours.
The vertex colour is the light of the shop's own lamps, computed here (lamps, shadows, corner darkening) and drawn as emission by the shader
"Iwatsuki/Shop Room"; rgb = evening, alpha = the one small lamp that some shops leave on at night.

Room coordinates: x along the front from its left end, y into the room (0 = wall plane), z up. Nothing stands in front of y = 0.
"""
import math
import random

LIGHT = 2.0         # the shader multiplies the vertex colour by this (_Light): 0.5 in the mesh = full light


def _norm(v):
    l = math.sqrt(sum(c * c for c in v))
    return tuple(c / l for c in v) if l > 1e-9 else (0.0, 0.0, 1.0)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


class Room:
    def __init__(self, cells, W, D, H, floor, seed):
        self.c, self.W, self.D, self.H, self.floor = cells, W, D, H, floor
        self.V, self.Nm, self.F, self.UV, self.glow = [], [], [], [], []   # vertices are per face corner
        self.lamps = []      # (pos, rgb, power)
        self.night = None    # (pos, power) of the lamp left on at night
        self.amb = (0.16, 0.15, 0.14)
        self.r = random.Random(seed)

    # ------------------------------------------------------------------------------------------- primitives
    def face(self, pts, cell, uv=None, normals=None, glow=None):
        """Polygon, visible from the side where its points run counter-clockwise. uv 0..1 inside the atlas cell. glow: fixed light (rgb)."""
        u0, v0, u1, v1 = self.c[cell]
        n = _norm(_cross(_sub(pts[1], pts[0]), _sub(pts[-1], pts[0])))
        if uv is None:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)][:len(pts)] if len(pts) <= 4 else [(0.5, 0.5)] * len(pts)
        b = len(self.V)
        self.V += [tuple(p) for p in pts]
        self.Nm += normals if normals else [n] * len(pts)
        self.UV += [(u0 + (u1 - u0) * min(1, max(0, u)), v0 + (v1 - v0) * min(1, max(0, v))) for u, v in uv]
        self.F.append(tuple(range(b, b + len(pts)))); self.glow.append(glow)

    def grid(self, o, eu, ev, cell, nu=1, nv=1, rep=(1, 1), glow=None, uv=(0, 0, 1, 1)):
        """Rectangle o + s eu + t ev in nu x nv quads (light needs corners), the cell repeated rep times (whole cells per quad row)."""
        for i in range(nu):
            for j in range(nv):
                s0, s1, t0, t1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
                p = [tuple(o[k] + s * eu[k] + t * ev[k] for k in range(3)) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]
                a0, a1, b0, b1 = s0 * rep[0], s1 * rep[0], t0 * rep[1], t1 * rep[1]
                fa, fb = math.floor(a0 + 1e-6), math.floor(b0 + 1e-6)
                q = [(a0 - fa, b0 - fb), (a1 - fa, b0 - fb), (a1 - fa, b1 - fb), (a0 - fa, b1 - fb)]
                q = [(uv[0] + u * (uv[2] - uv[0]), uv[1] + v * (uv[3] - uv[1])) for u, v in q]
                self.face(p, cell, q, glow=glow)

    def quad(self, x0, x1, z0, z1, y, cell, glow=None, uv=(0, 0, 1, 1), nu=1, nv=1):
        """Upright picture facing the street."""
        self.grid((x0, y, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), cell, nu, nv, glow=glow, uv=uv)

    def box(self, x0, x1, y0, y1, z0, z1, cell, front=None, top=None, sides=True, seg=1, glow=None, bottom=False, back=False, segv=1):
        """Box seen from the street: front, two sides, top."""
        self.quad(x0, x1, z0, z1, y0, front or cell, glow, nu=seg, nv=segv)
        if sides:
            self.grid((x0, y1, z0), (0, y0 - y1, 0), (0, 0, z1 - z0), cell, glow=glow, nv=segv)
            self.grid((x1, y0, z0), (0, y1 - y0, 0), (0, 0, z1 - z0), cell, glow=glow, nv=segv)
        self.grid((x0, y0, z1), (x1 - x0, 0, 0), (0, y1 - y0, 0), top or cell, seg, 1, glow=glow)
        if bottom:
            self.grid((x0, y1, z0), (x1 - x0, 0, 0), (0, y0 - y1, 0), cell, seg, 1, glow=glow)
        if back:
            self.grid((x1, y1, z0), (x0 - x1, 0, 0), (0, 0, z1 - z0), cell, seg, 1, glow=glow)

    def lathe(self, cx, cy, z, rings, cell, n=8, glow=None, turn=0.0, cap=True, arc=1.0, uvr=(0, 0, 1, 1)):
        """Round body: rings [(dz, rx, ry)], picture wrapped around with its middle towards the street. Smooth light."""
        def pt(k, i):
            dz, rx, ry = rings[k]
            a = -math.pi / 2 + turn + arc * 2 * math.pi * (i / n - 0.5)
            return (cx + math.cos(a) * rx, cy + math.sin(a) * ry, z + dz), a
        z0, z1 = rings[0][0], rings[-1][0]

        def nrm(k, a):
            k0, k1 = max(0, k - 1), min(len(rings) - 1, k + 1)
            dr = rings[k1][1] - rings[k0][1]; dz = rings[k1][0] - rings[k0][0]
            return _norm((math.cos(a) * dz, math.sin(a) * dz, -dr))
        for k in range(len(rings) - 1):
            for i in range(n):
                if arc >= 1.0 and i in (0, n - 1) and n >= 8:      # the back is never seen
                    continue
                q, nn, uv = [], [], []
                for kk, ii in ((k, i), (k, i + 1), (k + 1, i + 1), (k + 1, i)):
                    p, a = pt(kk, ii)
                    if q and max(abs(p[c] - q[-1][c]) for c in range(3)) < 1e-6:
                        continue
                    q.append(p); nn.append(nrm(kk, a))
                    uv.append((uvr[0] + (uvr[2] - uvr[0]) * ii / n, uvr[1] + (uvr[3] - uvr[1]) * (rings[kk][0] - z0) / max(1e-6, z1 - z0)))
                if len(q) > 2 and max(abs(q[0][c] - q[-1][c]) for c in range(3)) < 1e-6:
                    q.pop(); nn.pop(); uv.pop()
                if len(q) >= 3:
                    self.face(q, cell, uv, nn, glow)
        if cap and rings[-1][1] > 1e-4:
            pts = [pt(len(rings) - 1, i)[0] for i in range(n)]
            self.face(pts, cell, [(0.5, 0.97)] * n, [(0, 0, 1)] * n, glow)

    def bar(self, p0, p1, w, cell, glow=None):
        """Thin square bar along one axis between two points (four long faces)."""
        d = max(range(3), key=lambda k: abs(p1[k] - p0[k]))
        lo = [min(p0[k], p1[k]) - (0 if k == d else w / 2) for k in range(3)]; hi = [max(p0[k], p1[k]) + (0 if k == d else w / 2) for k in range(3)]
        self.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], cell, glow=glow, bottom=d != 2 and lo[2] > 1.2)

    # ------------------------------------------------------------------------------------------- light
    def lamp(self, pos, rgb, power):
        self.lamps.append((pos, rgb, power))

    def light(self):
        """Light per corner (0..1 = half of LIGHT): lamps with cos and distance, shadows by rays, darker corners."""
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        solid = [f for f, g in zip(self.F, self.glow) if g is None]
        bvh = BVHTree.FromPolygons([Vector(v) for v in self.V], solid)
        r = random.Random(5)
        dirs = []
        for i in range(14):
            z = (i + 0.5) / 14; a = i * 2.39996; s = math.sqrt(1 - z * z)
            dirs.append((s * math.cos(a), s * math.sin(a), z))
        cache, out = {}, []
        for f, g in zip(self.F, self.glow):
            for i in f:
                if g is not None:
                    out.append((g[0] / LIGHT, g[1] / LIGHT, g[2] / LIGHT, (g[3] if len(g) > 3 else 0.0)))
                    continue
                p, n = self.V[i], self.Nm[i]
                key = (round(p[0], 3), round(p[1], 3), round(p[2], 3), round(n[0], 2), round(n[1], 2), round(n[2], 2))
                if key in cache:
                    out.append(cache[key]); continue
                nv = Vector(n); q = Vector(p) + nv * 0.012
                t1 = Vector(_norm(_cross(n, (0.3, 0.9, 0.1)))); t2 = nv.cross(t1)
                hit = 0.0
                for d in dirs:
                    dv = t1 * d[0] + t2 * d[1] + nv * d[2]
                    h = bvh.ray_cast(q, dv, 0.45)
                    if h[0] is not None:
                        hit += (1 - h[3] / 0.45)
                ao = 1.0 - 0.85 * hit / len(dirs)
                up = 0.75 + 0.25 * n[2]
                L = [c * up * ao * (1.0 - 0.9 * min(0.0, n[1])) for c in self.amb]      # faces towards the street get what the front throws back
                for pos, rgb, power in self.lamps:
                    dv = Vector(pos) - q; dist = dv.length
                    dv /= dist
                    c = nv.dot(dv)
                    c = max(0.0, c * 0.85 + 0.15)
                    if c <= 0:
                        continue
                    e = power * c / (dist * dist + 0.35)
                    if e < 0.004:
                        continue
                    if bvh.ray_cast(q, dv, dist - 0.06)[0] is not None:
                        e *= 0.12
                    for k in range(3):
                        L[k] += rgb[k] * e * (0.35 + 0.65 * ao)
                a = 0.0
                if self.night:
                    pos, power = self.night
                    dv = Vector(pos) - q; dist = dv.length; dv /= dist
                    c = max(0.0, nv.dot(dv) * 0.85 + 0.15)
                    a = power * c / (dist * dist + 0.25)
                    if bvh.ray_cast(q, dv, dist - 0.06)[0] is not None:
                        a *= 0.15
                    a = min(1.0, (a + 0.02) * ao)
                k_ = 0.72 if n[2] < -0.5 else 1.0                          # ceilings and undersides back off: the eye belongs on the goods
                L = [0.94 * k_ * (1 - math.exp(-v * 1.38)) for v in L]      # soft shoulder: white walls stay under white after the evening gain of 1.3
                res = (min(1.0, L[0] / LIGHT), min(1.0, L[1] / LIGHT), min(1.0, L[2] / LIGHT), a)
                cache[key] = res; out.append(res)
        self.col = out

    def tris(self):
        return sum(len(f) - 2 for f in self.F)


# =============================================================================================== furniture
WARM, SOFT, COOL, AMBER = (1.0, 0.86, 0.66), (1.0, 0.93, 0.80), (0.93, 1.0, 0.98), (1.0, 0.70, 0.40)


def tube_lamp(R, xc, y, z, L=1.2, col=SOFT, power=0.62, glow=1.25):
    """Fluorescent ceiling lamp: white tray with two tubes; three light points."""
    R.box(xc - L / 2, xc + L / 2, y - 0.09, y + 0.09, z - 0.05, z, "white", bottom=False)
    R.grid((xc - L / 2, y + 0.09, z - 0.05), (L, 0, 0), (0, -0.18, 0), "white", glow=(0.62 * col[0], 0.62 * col[1], 0.62 * col[2]))
    for dy in (-0.045, 0.045):
        R.box(xc - L / 2 + 0.03, xc + L / 2 - 0.03, y + dy - 0.016, y + dy + 0.016, z - 0.085, z - 0.055, "lamp",
              glow=tuple(glow * c for c in col), bottom=True)
    for k in (-1, 0, 1):
        R.lamp((xc + k * L * 0.36, y, z - 0.13), col, power / 3 * 2.6)


def spot(R, x, z, y=0.16, col=WARM, power=0.55):
    """Small spot lamp under the ceiling right behind the glass, turned to the goods."""
    R.lathe(x, y, z - 0.14, [(0.0, 0.045, 0.045), (0.10, 0.032, 0.032), (0.14, 0.012, 0.012)], "metal", n=6)
    R.grid((x - 0.035, y + 0.035, z - 0.142), (0.07, 0, 0), (0, -0.07, 0), "lamp", glow=tuple(1.5 * c for c in col))
    R.lamp((x, y + 0.02, z - 0.20), col, power)


def paper_lamp(R, x, y, z_top, z, s=0.17, col=AMBER, power=0.7, cell="lampwarm", g=0.95):
    R.bar((x, y, z + s * 1.7), (x, y, z_top), 0.012, "black")
    R.lathe(x, y, z, [(0.0, s * 0.45, s * 0.45), (s * 0.35, s * 0.92, s * 0.92), (s * 0.85, s, s), (s * 1.35, s * 0.9, s * 0.9), (s * 1.7, s * 0.4, s * 0.4)], cell, n=10,
            glow=(g * 1.0, g * (0.55 + 0.45 * col[1]), g * (0.35 + 0.65 * col[2])))
    R.lamp((x, y, z - 0.10), col, power * 0.6); R.lamp((x, y - s - 0.06, z + s), col, power * 0.4)


def shelf_unit(R, x0, x1, y1, z0, z1, cell, rows, wood="wood", depth=0.28, side=True, seg=3):
    """Open shelf: picture of goods on its back, real boards in front of it (they move against each other)."""
    R.quad(x0, x1, z0, z1, y1 - 0.02, cell, nu=seg, nv=rows)
    h = (z1 - z0) / rows
    for k in range(rows + 1):
        z = z0 + k * h
        R.box(x0, x1, y1 - (depth if k < rows else depth), y1 - 0.03, z - 0.012 if k else z, z + 0.012, wood, sides=False, seg=seg, bottom=z > 1.4)
    if side:
        for x in (x0 - 0.025, x1):
            R.box(x, x + 0.025, y1 - depth, y1, z0, z1 + 0.012, wood)


def tag(R, x, y, z, k, s=0.075):
    """Price card, leaning back a little."""
    R.grid((x - s, y, z), (2 * s, 0, 0), (0, 0.02, s), k)


def framed(R, x0, x1, z0, z1, y, cell):
    R.quad(x0, x1, z0, z1, y, cell)


def poster_glass(R, x0, z0, w, h, cell, k=0.5):
    """Sheet stuck on the inside of the glass: lit from the street and through the paper."""
    R.quad(x0, x0 + w, z0, z0 + h, 0.012, cell, glow=(k, k, k * 0.96, 0.02))


def plant(R, x, y, z, h=0.55, seed=1, pot="white"):
    r = random.Random(seed)
    R.lathe(x, y, z, [(0, 0.085, 0.085), (0.16, 0.11, 0.11)], pot, n=8)
    for k in range(11):
        a = k * 2.4; rr = r.uniform(0.10, 0.26); hh = h * r.uniform(0.55, 1.0)
        tip = (x + math.cos(a) * rr, y + math.sin(a) * rr * 0.7, z + 0.16 + hh)
        s = (-math.sin(a) * 0.04, math.cos(a) * 0.04)
        mid = (x + math.cos(a) * rr * 0.55, y + math.sin(a) * rr * 0.4, z + 0.16 + hh * 0.62)
        p0 = (x, y, z + 0.14)
        for q in ([p0, (mid[0] + s[0], mid[1] + s[1], mid[2]), tip, (mid[0] - s[0], mid[1] - s[1], mid[2])],):
            R.face(q, "leaf"); R.face(q[::-1], "leaf")


def chair(R, x, y, z, turn=1, cell="red", wood="wood_dark"):
    """Café chair seen from the side: seat and back. turn +1: faces +x."""
    R.box(x - 0.20, x + 0.20, y - 0.19, y + 0.19, z + 0.40, z + 0.46, cell)
    for dx in (-0.17, 0.17):
        for dy in (-0.16, 0.16):
            R.bar((x + dx, y + dy, z), (x + dx, y + dy, z + 0.40), 0.03, wood)
    bx = x - turn * 0.19
    R.box(bx - 0.02, bx + 0.02, y - 0.18, y + 0.18, z + 0.46, z + 0.88, wood)


def table(R, x, y, z, w=0.62, d=0.55, h=0.70, cell="planks_dark"):
    R.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h - 0.035, z + h, "wood_dark", top=cell, seg=2)
    R.bar((x, y, z), (x, y, z + h - 0.03), 0.06, "black")


# ----------------------------------------------------------------------------------------------- dolls and their stands
def head_(R, x, y, z, r, cell, n=8):
    R.lathe(x, y, z, [(-r * 1.1, r * 0.30, r * 0.30), (-r * 0.72, r * 0.80, r * 0.76), (0.0, r, r * 0.94), (r * 0.62, r * 0.84, r * 0.82), (r * 1.08, 0.0, 0.0)], cell, n=n, cap=False)


def seated(R, x, y, z, h, robe, male=None, n=8, hat=True, sleeves=True):
    """Seated court doll (hina): spreading robe, wide sleeves, painted head. h = height without hat."""
    R.lathe(x, y, z, [(0.0, h * 0.50, h * 0.36), (h * 0.10, h * 0.49, h * 0.35), (h * 0.34, h * 0.31, h * 0.23), (h * 0.54, h * 0.20, h * 0.15), (h * 0.63, h * 0.07, h * 0.07)], robe, n=n, cap=False)
    if sleeves:
        for s in (-1, 1):
            a, b, c = (x + s * h * 0.17, y - h * 0.10, z + h * 0.55), (x + s * h * 0.66, y - h * 0.10, z + h * 0.05), (x + s * h * 0.20, y - h * 0.31, z + h * 0.02)
            d = (x + s * h * 0.52, y - h * 0.02, z + h * 0.40)
            q = [a, c, b, d]
            R.face(q if s < 0 else q[::-1], robe, [(0.2, 0.9), (0.1, 0.1), (0.9, 0.1), (0.9, 0.8)] if s < 0 else [(0.9, 0.8), (0.9, 0.1), (0.1, 0.1), (0.2, 0.9)])
    head_(R, x, y - h * 0.01, z + h * 0.80, h * 0.155, "head_m" if male else "head_f", n=n)
    if hat and male:
        R.lathe(x, y + h * 0.02, z + h * 0.93, [(0, h * 0.10, h * 0.09), (h * 0.09, h * 0.075, h * 0.07)], "black", n=6)
        R.box(x - h * 0.018, x + h * 0.018, y + h * 0.05, y + h * 0.07, z + h * 1.0, z + h * 1.36, "black")
    elif hat:
        R.lathe(x, y - h * 0.02, z + h * 0.945, [(0, h * 0.085, h * 0.075), (h * 0.05, h * 0.11, h * 0.095), (h * 0.13, h * 0.02, h * 0.02)], "gold", n=6, cap=False)


def standing(R, x, y, z, h, robe, n=8):
    """Standing doll in a kimono (Ichimatsu)."""
    R.lathe(x, y, z, [(0.0, h * 0.165, h * 0.12), (h * 0.33, h * 0.155, h * 0.115)], robe, n=n, cap=False, uvr=(0, 0, 1, 0.5))
    R.lathe(x, y, z + h * 0.33, [(0.0, h * 0.165, h * 0.125), (h * 0.15, h * 0.165, h * 0.125)], "gold", n=n, cap=False)
    R.lathe(x, y, z + h * 0.48, [(0.0, h * 0.155, h * 0.115), (h * 0.12, h * 0.165, h * 0.11), (h * 0.185, h * 0.06, h * 0.06)], robe, n=n, cap=False, uvr=(0, 0.5, 1, 1))
    for s in (-1, 1):
        x0, x1 = sorted((x + s * h * 0.13, x + s * h * 0.225))
        R.box(x0, x1, y - h * 0.09, y + h * 0.03, z + h * 0.18, z + h * 0.60, robe)
    head_(R, x, y, z + h * 0.80, h * 0.135, "head_bob", n=n)


def bonbori(R, x, y, z, h=0.34):
    R.lathe(x, y, z, [(0, h * 0.17, h * 0.17), (h * 0.08, h * 0.10, h * 0.10)], "lacquer", n=6)
    R.bar((x, y, z), (x, y, z + h * 0.62), 0.012, "lacquer")
    R.lathe(x, y, z + h * 0.60, [(0, h * 0.09, h * 0.09), (h * 0.20, h * 0.15, h * 0.15), (h * 0.36, h * 0.12, h * 0.12)], "lampwarm", n=6, glow=(0.95, 0.80, 0.52, 0.0))


def screen(R, x0, x1, y, z, h, cell="goldscreen", leaves=6, zig=0.045):
    w = (x1 - x0) / leaves
    for k in range(leaves):
        ya, yb = (y, y + zig) if k % 2 == 0 else (y + zig, y)
        R.face([(x0 + k * w, ya, z), (x0 + (k + 1) * w, yb, z), (x0 + (k + 1) * w, yb, z + h), (x0 + k * w, ya, z + h)], cell,
               [(k / leaves, 0), ((k + 1) / leaves, 0), ((k + 1) / leaves, 1), (k / leaves, 1)])


def little_tree(R, x, y, z, h, col="orange"):
    R.box(x - h * 0.16, x + h * 0.16, y - h * 0.16, y + h * 0.16, z, z + h * 0.24, "white")
    R.lathe(x, y, z + h * 0.32, [(0, h * 0.10, h * 0.10), (h * 0.22, h * 0.32, h * 0.28), (h * 0.45, h * 0.30, h * 0.26), (h * 0.66, 0.0, 0.0)], "leaf", n=6, cap=False)
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.55
        px, py, pz = x + math.cos(a) * h * 0.31, y + math.sin(a) * h * 0.28, z + h * (0.52 + 0.13 * ((k * 2) % 3))
        R.box(px - h * 0.045, px + h * 0.045, py - h * 0.045, py + h * 0.03, pz, pz + h * 0.09, col)


def stepped_stand(R, xc, y0, z0, w=1.36, steps=7, rise=0.185, run=0.165):
    """Seven steps with red cloth, the court from the pair at the top down to the small furniture."""
    for k in range(steps):
        z, y = z0 + rise * (k + 1), y0 + run * k
        R.quad(xc - w / 2, xc + w / 2, z - rise, z, y, "felt", nu=6)
        R.grid((xc - w / 2, y, z), (w, 0, 0), (0, run + (0.10 if k == steps - 1 else 0), 0), "felt", 6, 1)
    for s in (-1, 1):                                                                  # sides of the cloth, step by step
        x = xc + s * w / 2
        for k in range(steps):
            y, z = y0 + run * k, z0 + rise * (k + 1)
            q = [(x, y0 + run * steps + 0.10, z - rise), (x, y, z - rise), (x, y, z), (x, y0 + run * steps + 0.10, z)]
            R.face(q if s < 0 else q[::-1], "felt")
    top = z0 + rise * steps; yt = y0 + run * (steps - 1) + 0.13
    screen(R, xc - 0.46, xc + 0.46, yt + 0.09, top, 0.34)
    for s, robe, m in ((-1, "kimono_emperor", True), (1, "kimono_empress", False)):
        R.box(xc + s * 0.21 - 0.13, xc + s * 0.21 + 0.13, yt - 0.10, yt + 0.09, top, top + 0.03, "tatami")
        seated(R, xc + s * 0.21, yt, top + 0.03, 0.215, robe, m)
    for s in (-1, 1):
        bonbori(R, xc + s * 0.56, yt - 0.02, top, 0.32)

    def row(level, xs, robe, h, male, hat):
        z, y = z0 + rise * (level + 1), y0 + run * level + run * 0.55
        for i, x in enumerate(xs):
            seated(R, xc + x, y, z, h, robe[i % len(robe)], male, n=6, hat=hat, sleeves=h > 0.13)
    if steps >= 7:
        row(5, (-0.30, 0.0, 0.30), ["kimono_kanjo"], 0.150, False, False)
        row(4, (-0.48, -0.24, 0.0, 0.24, 0.48), ["kimono_bayashi", "kimono_bayashi2"], 0.140, True, False)
        row(3, (-0.46, 0.46), ["kimono_zuijin"], 0.150, True, True)
        z, y = z0 + rise * 4, y0 + run * 3 + run * 0.5
        for x in (-0.14, 0.14):
            R.box(xc + x - 0.09, xc + x + 0.09, y - 0.05, y + 0.05, z, z + 0.05, "lacquer", top="red")
            for q in (-0.045, 0.045):
                R.lathe(xc + x + q, y, z + 0.05, [(0, 0.022, 0.022), (0.025, 0.03, 0.03)], "red", n=6)
        row(2, (-0.22, 0.0, 0.22), ["kimono_kanjo", "kimono_bayashi2"], 0.130, True, False)
        z, y = z0 + rise * 3, y0 + run * 2 + run * 0.5
        little_tree(R, xc - 0.50, y, z, 0.19, "orange"); little_tree(R, xc + 0.50, y, z, 0.19, "pink")
        for lv, xs in ((1, (-0.50, -0.28, -0.05, 0.18, 0.44)), (0, (-0.42, 0.0, 0.42))):                    # small lacquer furniture
            z, y = z0 + rise * (lv + 1), y0 + run * lv + run * 0.5
            for i, x in enumerate(xs):
                w2, h2 = (0.075, 0.11 + 0.03 * ((i + lv) % 2)) if lv else (0.12, 0.09)
                R.box(xc + x - w2, xc + x + w2, y - 0.05, y + 0.05, z, z + h2, "lacquer")
                R.box(xc + x - w2, xc + x + w2, y - 0.052, y - 0.050, z + h2 * 0.42, z + h2 * 0.56, "gold", sides=False)


def pair_display(R, xc, y, z, s=1.0, cell="goldscreen", robes=("kimono_emperor", "kimono_empress"), price="tag4"):
    """The pair alone on a lacquer board in front of a gold screen, lanterns at both sides."""
    R.box(xc - 0.62 * s, xc + 0.62 * s, y - 0.06, y + 0.50 * s, z, z + 0.07, "lacquer", seg=3)
    R.box(xc - 0.62 * s, xc + 0.62 * s, y - 0.063, y - 0.06, z + 0.045, z + 0.055, "gold", sides=False)
    screen(R, xc - 0.60 * s, xc + 0.60 * s, y + 0.42 * s, z + 0.07, 0.58 * s, cell)
    for k, robe, m in ((-1, robes[0], True), (1, robes[1], False)):
        R.box(xc + k * 0.28 * s - 0.2 * s, xc + k * 0.28 * s + 0.2 * s, y + 0.02, y + 0.32 * s, z + 0.07, z + 0.11, "tatami")
        seated(R, xc + k * 0.28 * s, y + 0.18 * s, z + 0.11, 0.335 * s, robe, m, n=10)
    for k in (-1, 1):
        bonbori(R, xc + k * 0.55 * s, y + 0.06, z + 0.07, 0.42 * s)
    tag(R, xc, y - 0.045, z + 0.07, price)


def glass_case(R, xc, y0, z, w=0.42, d=0.33, h=0.54, robe="kimono_red", back="paper", pair=False):
    """Display case: lacquered base and lid, thin posts, a doll inside."""
    R.box(xc - w / 2, xc + w / 2, y0, y0 + d, z, z + 0.045, "lacquer", bottom=False)
    R.quad(xc - w / 2 + 0.01, xc + w / 2 - 0.01, z + 0.045, z + h - 0.03, y0 + d - 0.012, back, uv=(0.1, 0, 0.45, 1) if back == "goldscreen" else (0, 0, 1, 1), nu=2, nv=2)
    R.box(xc - w / 2, xc + w / 2, y0, y0 + d, z + h - 0.03, z + h, "lacquer", bottom=True)
    for sx in (-1, 1):
        for yy in (y0 + 0.008, y0 + d - 0.012):
            R.bar((xc + sx * (w / 2 - 0.008), yy, z + 0.045), (xc + sx * (w / 2 - 0.008), yy, z + h - 0.03), 0.014, "lacquer")
    if pair:
        seated(R, xc - w * 0.23, y0 + d * 0.5, z + 0.05, 0.20, "kimono_emperor", True)
        seated(R, xc + w * 0.23, y0 + d * 0.5, z + 0.05, 0.20, "kimono_empress", False)
    else:
        standing(R, xc, y0 + d * 0.52, z + 0.05, h * 0.78, robe)


def case_wall(R, x0, x1, y0, z0, cols, rows, robes, deep=0.36):
    """Cases side by side in two rows on a low cabinet."""
    w = (x1 - x0) / cols
    R.box(x0, x1, y0 - 0.02, y0 + deep + 0.02, z0, z0 + 0.42, "planks_dark", seg=cols)
    for r in range(rows):
        for c in range(cols):
            k = (r * cols + c)
            back = "goldscreen" if k % 3 == 1 else "paper"
            glass_case(R, x0 + (c + 0.5) * w, y0 + 0.02 + 0.03 * r, z0 + 0.42 + r * 0.565, min(0.46, w - 0.05), deep - 0.05, 0.55, robes[k % len(robes)], back, pair=k % 5 == 3)
        tag(R, x0 + (r % cols + 0.5) * w, y0 - 0.012, z0 + 0.42 + r * 0.565 - 0.07, "tag3", 0.07)


def kabuto(R, x, y, z, s=0.20, dark="navy"):
    """Warrior helmet for boys' day: bowl, neck guard, gold horns; on its box."""
    R.box(x - s * 1.1, x + s * 1.1, y - s * 0.8, y + s * 0.8, z, z + s * 1.3, "planks_dark", front="box_kabuto")
    zb = z + s * 1.3
    R.lathe(x, y, zb, [(0.0, s * 1.25, s * 1.0), (s * 0.34, s * 1.02, s * 0.86), (s * 0.70, s * 0.86, s * 0.78)], "red", n=10, cap=False)
    R.lathe(x, y, zb + s * 0.62, [(0.0, s * 0.88, s * 0.80), (s * 0.45, s * 0.80, s * 0.74), (s * 0.80, s * 0.48, s * 0.46), (s * 0.95, 0.0, 0.0)], dark, n=10, cap=False)
    R.box(x - s * 0.5, x + s * 0.5, y - s * 0.98, y - s * 0.8, zb + s * 0.62, zb + s * 0.74, "gold")
    for k in (-1, 1):                                                                 # horns: three bent gold plates each
        pts = [(0.10, 0.80, 0.12), (0.42, 1.10, 0.13), (0.66, 1.62, 0.11), (0.70, 2.25, 0.03)]
        for (xa, za, wa), (xb, zb2, wb) in zip(pts[:-1], pts[1:]):
            q = [(x + k * (xa - wa) * s, y - s * 0.94, zb + za * s), (x + k * (xa + wa) * s, y - s * 0.94, zb + (za - 0.05) * s),
                 (x + k * (xb + wb) * s, y - s * 0.90, zb + zb2 * s), (x + k * (xb - wb) * s, y - s * 0.90, zb + zb2 * s)]
            R.face(q if k > 0 else q[::-1], "gold")
    R.lathe(x, y - s * 0.93, zb + s * 0.86, [(-s * 0.14, 0.001, 0.001), (0.0, s * 0.15, s * 0.05), (s * 0.14, 0.001, 0.001)], "gold", n=6, cap=False)


def kabuto_display(R, xc, y, z):
    R.box(xc - 0.55, xc + 0.55, y - 0.05, y + 0.48, z, z + 0.10, "felt", seg=3)
    screen(R, xc - 0.55, xc + 0.55, y + 0.42, z + 0.10, 0.60, "goldscreen", 4)
    kabuto(R, xc, y + 0.20, z + 0.10, 0.165)
    for s in (-1, 1):
        R.bar((xc + s * 0.40, y + 0.22, z + 0.10), (xc + s * 0.40, y + 0.22, z + 0.62), 0.016, "lacquer")
        R.box(xc + s * 0.40 - 0.05, xc + s * 0.40 + 0.05, y + 0.20, y + 0.24, z + 0.10, z + 0.13, "lacquer")
    tag(R, xc + 0.27, y - 0.03, z + 0.10, "tag8")


# =============================================================================================== rooms
def shell(R, wall="wallpaper", floor="planks_floor", ceil="ceiling", doors=None):
    """Floor, ceiling, back and side walls in quads of about half a metre."""
    W, D, H, f = R.W, R.D, R.H, R.floor
    nx, ny = max(2, int(round(W / 0.55))), max(2, int(round(D / 0.6)))
    R.grid((0, 0, f), (W, 0, 0), (0, D, 0), floor, nx, ny, rep=(nx / 2, ny / 2))
    R.grid((0, D, H), (W, 0, 0), (0, -D, 0), ceil, nx, ny, rep=(nx / 2, ny / 2))
    R.grid((0, D, f), (W, 0, 0), (0, 0, H - f), wall, nx, 5, rep=(nx / 2, 2.5))
    R.grid((0, 0, f), (0, D, 0), (0, 0, H - f), wall, ny, 5, rep=(ny / 2, 2.5))
    R.grid((W, D, f), (0, -D, 0), (0, 0, H - f), wall, ny, 5, rep=(ny / 2, 2.5))
    R.box(0.0, W, D - 0.015, D, f, f + 0.08, "wood_dark", sides=False)


def doorway(R, xc, w=0.85, h=2.0):
    R.quad(xc - w / 2, xc + w / 2, R.floor, R.floor + h, R.D - 0.012, "doorway", nv=3)


def platform(R, bays, y1, z, cell="planks_light", front="wood_dark"):
    """Raised display floor behind the window bays."""
    for x0, x1 in bays:
        n = max(1, int(round((x1 - x0) / 0.5)))
        R.box(x0, x1, 0.02, y1, R.floor, z, "wood_dark", front=front, top=cell, seg=n)


def runs(bays, door):
    """Joins neighbouring window bays (all but the door bay) to runs (x0, x1)."""
    out = []
    for i, (x0, x1) in enumerate(bays):
        if i == door:
            continue
        if out and abs(out[-1][1] - x0) < 1e-6:
            out[-1] = (out[-1][0], x1)
        else:
            out.append((x0, x1))
    return out


def door_x(R, bays, door):
    return (bays[door][0] + bays[door][1]) / 2 if door is not None and 0 <= door < len(bays) else R.W * 0.5


def counter(R, x0, x1, y0, y1, z, h, front="counter_slats", top="planks_light"):
    n = max(1, int(round((x1 - x0) / 0.5)))
    R.box(x0, x1, y0, y1, z, z + h, "wood_dark", front=front, top=top, seg=n)


def boxes(R, x0, x1, y, z, seed, kinds=("box_hina", "box_kabuto", "box_ichi"), s=1.0):
    """A row of cartons, some on top of each other."""
    r = random.Random(seed); x = x0
    while x < x1 - 0.2 * s:
        w, h, d = r.uniform(0.20, 0.30) * s, r.uniform(0.26, 0.38) * s, 0.24 * s
        k = kinds[int(r.random() * len(kinds))]
        if x + w > x1:
            break
        R.box(x, x + w, y, y + d, z, z + h, "box_paper", front=k)
        if r.random() < 0.45:
            R.box(x + 0.015, x + w - 0.01, y + 0.02, y + d, z + h, z + h * 1.8, "box_paper", front=k)
        x += w + r.uniform(0.01, 0.05)


def till(R, x, y, z):
    R.box(x - 0.17, x + 0.17, y - 0.15, y + 0.15, z, z + 0.12, "grey")
    R.box(x - 0.13, x + 0.13, y - 0.02, y + 0.08, z + 0.12, z + 0.30, "steel")


def doll_shop(R, bays, door, kind):
    shell(R, "juraku" if kind == "b" else "wallpaper", "planks_floor")
    zp = R.floor + 0.24
    rs = runs(bays, door)
    platform(R, rs, 1.55 if kind != "w" else 0.9, zp, "tatami" if kind == "b" else "planks_light")
    dx = door_x(R, bays, door)
    doorway(R, dx + 0.1)
    order = {"a": ["steps", "pair", "cases", "kabuto"], "b": ["pair2", "steps", "cases", "standing"], "c": ["cases", "steps", "kabuto", "pair"],
             "w": ["pair", "bench", "cases", "standing"]}[kind]
    k = 0
    for i, (x0, x1) in enumerate(bays):
        if i == door:
            continue
        what = order[k % len(order)]; k += 1
        xc = (x0 + x1) / 2
        if what == "steps":
            stepped_stand(R, xc, 0.34, zp)
            tag(R, xc + 0.52, 0.24, zp, "tag2")
        elif what == "pair":
            R.box(xc - 0.72, xc + 0.72, 0.42, 1.05, zp, zp + 0.42, "felt", seg=3)
            pair_display(R, xc, 0.50, zp + 0.42)
        elif what == "pair2":
            R.box(xc - 0.72, xc + 0.72, 0.42, 1.05, zp, zp + 0.30, "felt", seg=3)
            pair_display(R, xc, 0.50, zp + 0.30, 1.05, "goldscreen", ("kimono_zuijin", "kimono_purple"), "tag4")
        elif what == "cases":
            case_wall(R, x0 + 0.18, x1 - 0.18, 0.55, zp, 3, 2, ["kimono_red", "kimono_blue", "kimono_pink", "kimono_green", "kimono_purple"])
        elif what == "kabuto":
            R.box(xc - 0.66, xc + 0.66, 0.38, 1.0, zp, zp + 0.36, "planks_dark", seg=3)
            kabuto_display(R, xc, 0.46, zp + 0.36)
        elif what == "standing":
            for q, (dxx, h, robe) in enumerate(((-0.55, 0.42, "kimono_pink"), (-0.18, 0.52, "kimono_red"), (0.20, 0.48, "kimono_green"), (0.56, 0.40, "kimono_blue"))):
                R.box(xc + dxx - 0.13, xc + dxx + 0.13, 0.42 + 0.06 * (q % 2), 0.68 + 0.06 * (q % 2), zp, zp + 0.40 + 0.10 * (q % 2), "lacquer")
                standing(R, xc + dxx, 0.55 + 0.06 * (q % 2), zp + 0.40 + 0.10 * (q % 2), h, robe)
        elif what == "bench":                                                                   # work bench: heads on sticks, cloth, tools
            counter(R, xc - 0.75, xc + 0.75, 0.55, 1.05, zp, 0.55, "planks_light")
            for q in range(6):
                R.bar((xc - 0.6 + q * 0.13, 0.75, zp + 0.55), (xc - 0.6 + q * 0.13, 0.75, zp + 0.70), 0.010, "wood")
            R.lathe(xc + 0.42, 0.75, zp + 0.55, [(0, 0.05, 0.05), (0.18, 0.05, 0.05)], "kimono_blue", n=6)
            R.box(xc + 0.12, xc + 0.30, 0.65, 0.85, zp + 0.55, zp + 0.60, "kimono_red"); R.box(xc + 0.14, xc + 0.28, 0.66, 0.84, zp + 0.60, zp + 0.64, "kimono_green")
        spot(R, xc - 0.45, R.H, power=1.15); spot(R, xc + 0.45, R.H, power=1.15)
    # behind: shelves with cartons, a small counter by the door, papers on the wall
    x = 0.15
    for (x0, x1) in rs:
        a, b = x0 + 0.12, x1 - 0.12
        n = max(1, int(round((b - a) / 1.7)))
        for q in range(n):
            s0, s1 = a + (b - a) * q / n + 0.03, a + (b - a) * (q + 1) / n - 0.03
            shelf_unit(R, s0, s1, R.D, R.floor + 0.9, R.floor + 2.45, "shelf_boxes", 2, "wood_dark", 0.30)
            boxes(R, s0 + 0.05, s1 - 0.05, R.D - 0.32, R.floor, 31 * q + int(s0 * 10))
    R.quad(0.0 + 0.55, 0.0 + 1.05, R.floor + 1.2, R.floor + 1.9, R.D - 0.34, "poster_hina")
    side = 1 if dx < R.W / 2 else -1
    cx = dx + side * 0.75
    counter(R, cx - 0.38, cx + 0.38, 1.62, 2.0, R.floor, 0.80); till(R, cx, 1.8, R.floor + 0.80)
    R.quad(dx - 0.78, dx - 0.50, R.floor + 1.55, R.floor + 1.97, R.D - 0.012, "calendar"); R.quad(dx + 0.62, dx + 0.88, R.floor + 2.12, R.floor + 2.38, R.D - 0.012, "clock")
    for q in range(max(2, int(R.W / 2.6))):
        tube_lamp(R, R.W * (q + 0.5) / max(2, int(R.W / 2.6)), 1.75, R.H, col=SOFT, power=0.58)
    first = rs[0]
    if kind in ("a", "c"):
        poster_glass(R, first[0] + 0.10, R.floor + 1.42, 0.40, 0.60, "poster_repair")


def sweets(R, bays, door, kind):
    shell(R, "juraku", "lino")
    rs = runs(bays, door); zp = R.floor + 0.22
    platform(R, rs, 0.62, zp, "planks_light")
    dx = door_x(R, bays, door); doorway(R, dx - 0.2)
    # window: gift boxes on red cloth, a vase with branches, a sweet on a stand
    for i, (x0, x1) in enumerate(b for k, b in enumerate(bays) if k != door):
        xc = (x0 + x1) / 2
        if i % 3 == 0:
            R.box(xc - 0.62, xc + 0.62, 0.16, 0.55, zp, zp + 0.16, "felt", seg=3)
            for q, (dxx, c, s) in enumerate(((-0.45, "box_gift", 1), (-0.18, "box_red", 1.1), (0.12, "box_green", 1), (0.42, "box_gift", 1.15))):
                for lv in range(1 + (q % 2) * 2):
                    R.box(xc + dxx - 0.115 * s, xc + dxx + 0.115 * s, 0.24, 0.46, zp + 0.16 + lv * 0.075, zp + 0.16 + (lv + 1) * 0.075, c, front=c, top=c)
                tag(R, xc + dxx, 0.18, zp + 0.16, ("tag5", "tag6", "tag7", "tag5")[q], 0.06)
        elif i % 3 == 1:
            R.box(xc - 0.55, xc + 0.55, 0.18, 0.52, zp, zp + 0.10, "lacquer", seg=2)
            R.lathe(xc - 0.32, 0.36, zp + 0.10, [(0, 0.05, 0.05), (0.10, 0.10, 0.10), (0.22, 0.07, 0.07), (0.28, 0.045, 0.045)], "teal", n=10)
            for q in range(5):
                a = -0.7 + q * 0.33
                p0, p1 = (xc - 0.32, 0.36, zp + 0.38), (xc - 0.32 + math.sin(a) * 0.38, 0.36 + 0.05 * (q % 2), zp + 0.38 + math.cos(a) * 0.52)
                R.face([(p0[0] - 0.008, p0[1], p0[2]), (p0[0] + 0.008, p0[1], p0[2]), (p1[0] + 0.004, p1[1], p1[2]), (p1[0] - 0.004, p1[1], p1[2])], "brown")
                for t in (0.55, 0.78, 1.0):
                    c = tuple(p0[m] + (p1[m] - p0[m]) * t for m in range(3)); e = 0.035
                    R.face([(c[0] - e, c[1] - 0.01, c[2]), (c[0], c[1] - 0.01, c[2] - e), (c[0] + e, c[1] - 0.01, c[2]), (c[0], c[1] - 0.01, c[2] + e)], "leaf" if (q + int(t * 9)) % 3 else "pink")
            for q in range(3):
                R.lathe(xc + 0.08 + q * 0.19, 0.34, zp + 0.10, [(0, 0.025, 0.025), (0.09, 0.02, 0.02), (0.10, 0.075, 0.075), (0.115, 0.08, 0.08)], "lacquer", n=8)
                R.lathe(xc + 0.08 + q * 0.19, 0.34, zp + 0.215, [(0, 0.045, 0.045), (0.035, 0.045, 0.045), (0.055, 0.0, 0.0)], ("pink", "leaf", "offwhite")[q], n=8, cap=False)
        else:
            boxes(R, xc - 0.6, xc + 0.6, 0.22, zp, 77 + i, ("box_gift", "box_red", "box_green"), 0.8)
        spot(R, xc, R.H, power=1.2)
    # glass case counter
    c0, c1 = (dx + 0.7, R.W - 0.25) if dx < R.W / 2 else (0.25, dx - 0.7)
    n = max(2, int(round((c1 - c0) / 0.9)))
    R.box(c0, c1, 1.05, 1.55, R.floor, R.floor + 0.42, "counter_slats", front="counter_slats", seg=n)
    for q in range(n):
        x0, x1 = c0 + (c1 - c0) * q / n, c0 + (c1 - c0) * (q + 1) / n
        R.quad(x0 + 0.01, x1 - 0.01, R.floor + 0.42, R.floor + 1.0, 1.14, "sweets_tray", glow=(0.86, 0.80, 0.68))
        R.bar((x0, 1.06, R.floor + 0.42), (x0, 1.06, R.floor + 1.0), 0.02, "metal")
        for lv in (0.70,):
            R.box(x0, x1, 1.07, 1.13, R.floor + lv, R.floor + lv + 0.012, "metal", sides=False)
    R.bar((c1, 1.06, R.floor + 0.42), (c1, 1.06, R.floor + 1.0), 0.02, "metal")
    R.box(c0, c1, 1.03, 1.57, R.floor + 1.0, R.floor + 1.05, "wood", top="planks_light", seg=n)
    till(R, c0 + 0.4, 1.32, R.floor + 1.05); boxes(R, c0 + 0.9, c1 - 0.2, 1.25, R.floor + 1.05, 5, ("box_gift", "box_red", "box_green"), 0.62)
    shelf_unit(R, c0 + 0.1, c1 - 0.1, R.D, R.floor + 1.15, R.floor + 2.5, "shelf_gift", 3, "wood", 0.26)
    o0, o1 = (0.2, dx - 0.75) if dx < R.W / 2 else (dx + 0.75, R.W - 0.2)
    if o1 - o0 > 1.0:                                                                       # the other side of the door: wrapping table, papers
        counter(R, o0 + 0.1, o1 - 0.1, R.D - 0.6, R.D - 0.1, R.floor, 0.78, "counter_slats"); boxes(R, o0 + 0.2, o1 - 0.2, R.D - 0.5, R.floor + 0.78, 6, ("box_gift", "box_red"), 0.7)
        R.quad(o0 + 0.25, o0 + 0.75, R.floor + 1.55, R.floor + 1.92, R.D - 0.012, "certificate"); R.quad(o0 + 0.95, o0 + 1.25, R.floor + 1.45, R.floor + 1.9, R.D - 0.012, "poster_shop")
    R.quad(dx + 0.34, dx + 0.66, R.floor + 1.35, R.floor + 1.83, R.D - 0.012, "calendar")
    for q in range(3):
        tube_lamp(R, R.W * (q + 0.5) / 3, 1.2, R.H, col=SOFT, power=0.6)
    b = runs(bays, door)[-1]
    poster_glass(R, b[1] - 0.52, R.floor + 1.35, 0.38, 0.57, "poster_sweet")


def pharmacy(R, bays, door, kind):
    R.amb = (0.20, 0.22, 0.22)
    shell(R, "whitewall", "lino")
    rs = runs(bays, door); zp = R.floor + 0.18
    platform(R, rs, 0.55, zp, "white", "white")
    dx = door_x(R, bays, door)
    r = random.Random(9)
    for i, (x0, x1) in enumerate(b for k, b in enumerate(bays) if k != door):
        xc = (x0 + x1) / 2
        if i % 3 == 0:                                                                      # pillar of cartons with a poster behind
            for q in range(4):
                w = 0.17
                for lv in range(3 - (q % 2)):
                    R.box(xc - 0.62 + q * 0.33, xc - 0.62 + q * 0.33 + 0.29, 0.18, 0.40, zp + lv * 0.21, zp + (lv + 1) * 0.21 - 0.004, ("teal", "white", "orange", "blue")[q], front=("box_paper", "white", "box_paper", "blue")[(q + lv) % 4])
            R.quad(xc - 0.30, xc + 0.30, zp + 0.80, zp + 1.60, 0.50, "poster_heat")
            R.bar((xc - 0.31, 0.51, zp), (xc - 0.31, 0.51, zp + 1.6), 0.02, "metal"); R.bar((xc + 0.31, 0.51, zp), (xc + 0.31, 0.51, zp + 1.6), 0.02, "metal")
        elif i % 3 == 1:                                                                    # low shelf turned to the street
            shelf_unit(R, xc - 0.72, xc + 0.72, 0.52, zp, zp + 0.98, "shelf_drug2", 3, "white", 0.24, seg=3)
            boxes(R, xc - 0.6, xc + 0.6, 0.30, zp + 1.0, 12 + i, ("white", "blue", "teal"), 0.55)
        else:
            plant(R, xc - 0.35, 0.32, zp, 0.75, i, "white"); plant(R, xc + 0.45, 0.34, zp, 0.55, i + 5, "teal")
            R.quad(xc - 0.16, xc + 0.22, zp + 0.1, zp + 0.67, 0.42, "poster_mask")
    # white shelves in the room and on the back wall, prescription counter
    n = int(R.W / 1.75)
    for q in range(n):
        x0 = 0.2 + (R.W - 0.4) * q / n; x1 = 0.2 + (R.W - 0.4) * (q + 1) / n
        if abs((x0 + x1) / 2 - dx) < 0.9:
            R.quad((x0 + x1) / 2 - 0.42, (x0 + x1) / 2 + 0.42, R.floor + 1.35, R.floor + 2.55, R.D - 0.02, "poster_mask")
            counter(R, x0, x1, R.D - 0.75, R.D - 0.35, R.floor, 0.95, "white", "white"); till(R, (x0 + x1) / 2 + 0.4, R.D - 0.55, R.floor + 0.95)
            continue
        shelf_unit(R, x0 + 0.045, x1 - 0.045, R.D, R.floor + 0.1, R.floor + 2.35, "shelf_medicine", 5, "white", 0.26)
    for q, x in enumerate((R.W * 0.24, R.W * 0.72)):
        if abs(x - dx) > 1.3:
            shelf_unit(R, x - 0.75, x + 0.75, 1.55, R.floor + 0.05, R.floor + 1.25, "shelf_medicine", 4, "white", 0.30, seg=3)
    for q in range(4):
        tube_lamp(R, R.W * (q + 0.5) / 4, 0.95, R.H, 1.4, COOL, 0.78, 1.3); tube_lamp(R, R.W * (q + 0.5) / 4, 2.0, R.H, 1.4, COOL, 0.62, 1.3)
    b = rs[0]
    poster_glass(R, b[0] + 0.12, R.floor + 1.45, 0.42, 0.63, "poster_mask", 0.55)


def cafe(R, bays, door, kind):
    R.amb = (0.125, 0.10, 0.075)
    shell(R, "juraku", "planks_floor", "planks_dark")
    rs = runs(bays, door); dx = door_x(R, bays, door)
    # wood panel at the foot of the back wall, bar with bottles, menu, clock
    b0, b1 = (dx + 0.9, R.W - 0.4) if dx < R.W / 2 else (0.4, dx - 0.9)
    b1 = min(b1, b0 + 5.2)
    counter(R, b0, b1, R.D - 0.95, R.D - 0.55, R.floor, 1.0, "counter_slats", "planks_dark")
    shelf_unit(R, b0 + 0.2, b1 - 0.2, R.D, R.floor + 1.1, R.floor + 2.3, "shelf_bottles", 3, "wood_dark", 0.22)
    for q in range(int((b1 - b0) / 0.75)):
        x = b0 + 0.4 + q * 0.75
        R.lathe(x, R.D - 1.22, R.floor, [(0, 0.15, 0.15), (0.02, 0.03, 0.03), (0.60, 0.03, 0.03), (0.61, 0.17, 0.17), (0.68, 0.17, 0.17)], "red", n=8)
    till(R, b0 + 0.3, R.D - 0.75, R.floor + 1.0)
    R.lathe(b0 + 1.2, R.D - 0.75, R.floor + 1.0, [(0, 0.07, 0.07), (0.12, 0.05, 0.05), (0.14, 0.09, 0.09), (0.26, 0.09, 0.09), (0.30, 0.05, 0.05)], "metal", n=8)   # coffee siphon
    R.quad(b1 + 0.35, b1 + 1.0, R.floor + 1.25, R.floor + 2.1, R.D - 0.012, "menu_board"); R.quad(b1 + 1.2, b1 + 1.5, R.floor + 1.8, R.floor + 2.1, R.D - 0.012, "clock")
    if b1 + 2.9 < R.W:                                                                       # TV set on the wall; its picture is the beat "tv_brass" (place_beats.SCREENS)
        R.box(b1 + 2.02, b1 + 2.88, R.D - 0.08, R.D, R.floor + 1.63, R.floor + 2.13, "black", bottom=True); R.quad(b1 + 2.05, b1 + 2.85, R.floor + 1.67, R.floor + 2.11, R.D - 0.081, "dark")
    k = 0
    for i, (x0, x1) in enumerate(bays):
        if i == door:
            continue
        xc = (x0 + x1) / 2
        if k % 2 == 0:
            table(R, xc, 0.62, R.floor); chair(R, xc - 0.58, 0.62, R.floor, 1); chair(R, xc + 0.58, 0.62, R.floor, -1)
            paper_lamp(R, xc, 0.62, R.H, R.floor + 1.62, 0.15, AMBER, 0.95, g=0.9)
            z = R.floor + 0.70
            R.lathe(xc - 0.15, 0.55, z, [(0, 0.05, 0.05), (0.006, 0.055, 0.055)], "white", n=8); R.lathe(xc - 0.15, 0.55, z + 0.006, [(0, 0.028, 0.028), (0.05, 0.036, 0.036)], "white", n=8)
            R.box(xc + 0.06, xc + 0.14, 0.60, 0.66, z, z + 0.11, "offwhite")
        else:
            plant(R, xc - 0.3, 0.30, R.floor + 0.35, 0.85, 20 + i, "brown")
            R.box(xc - 0.6, xc + 0.25, 0.14, 0.48, R.floor, R.floor + 0.35, "planks_dark", seg=2)
            table(R, xc + 0.25, 1.25, R.floor); chair(R, xc - 0.3, 1.25, R.floor, 1)
        # half curtain on a brass rod
        z0, z1 = R.floor + 0.55, R.floor + 1.12
        if k % 2 == 1:
            R.bar((x0 + 0.05, 0.05, z1), (x1 - 0.05, 0.05, z1), 0.016, "gold")
            R.quad(x0 + 0.08, x1 - 0.08, z0, z1, 0.055, "curtain", glow=(0.40, 0.33, 0.24, 0.03), uv=(0, 0, 1, 0.5))
        k += 1
    for x in (b0 + 0.8, b0 + 2.4, b0 + 4.0):
        if x < b1:
            paper_lamp(R, x, R.D - 0.9, R.H, R.floor + 1.85, 0.11, AMBER, 0.75, g=0.95)
    for q in range(3):
        R.lamp((R.W * (q + 0.5) / 3, 1.3, R.H - 0.15), AMBER, 0.28)


def estate(R, bays, door, kind):
    R.amb = (0.20, 0.21, 0.21)
    shell(R, "whitewall", "lino")
    rs = runs(bays, door); dx = door_x(R, bays, door)
    k = 0
    for i, (x0, x1) in enumerate(bays):
        if i == door:
            continue
        w = x1 - x0
        if k != 2:                                                                            # sheets on the inside of the glass
            R.quad(x0 + 0.10, x1 - 0.10, R.floor + 0.55, R.floor + 1.45, 0.02, "listings", glow=(0.70, 0.71, 0.70, 0.02), uv=(0, 0, 0.5, 1) if k % 2 == 0 else (0.5, 0, 1, 1))
        else:
            plant(R, (x0 + x1) / 2, 0.35, R.floor, 0.9, 3, "white")
        xc = (x0 + x1) / 2
        counter(R, xc - 0.6, xc + 0.6, 1.2, 1.7, R.floor, 0.72, "white", "planks_light")
        R.box(xc - 0.2, xc + 0.2, 1.40, 1.44, R.floor + 0.80, R.floor + 1.08, "black"); R.box(xc - 0.05, xc + 0.05, 1.38, 1.5, R.floor + 0.72, R.floor + 0.80, "black")
        chair(R, xc - 0.1, 0.85, R.floor, 1, "blue", "metal")
        shelf_unit(R, x0 + 0.1, x1 - 0.1, R.D, R.floor + 0.8, R.floor + 2.1, "shelf_books", 3, "metal", 0.26, seg=2)
        k += 1
    R.quad(dx - 0.4, dx + 0.4, R.floor + 1.1, R.floor + 2.0, R.D - 0.01, "listings", uv=(0, 0, 0.45, 1))
    R.quad(dx + 0.55, dx + 0.83, R.floor + 1.5, R.floor + 1.92, R.D - 0.01, "calendar")
    for q in range(3):
        tube_lamp(R, R.W * (q + 0.5) / 3, 1.0, R.H, 1.3, COOL, 0.8)


def tatami(R, bays, door, kind):
    R.amb = (0.13, 0.13, 0.12)
    shell(R, "planks_light", "concrete", "planks_dark")
    dx = door_x(R, bays, door)
    w0, w1 = (dx + 0.8, R.W - 0.2) if dx < R.W / 2 else (0.2, dx - 0.8)
    for q in range(7):                                                                         # stack of mats, one on the bench
        R.box(w0 + 0.05 + 0.01 * (q % 3), min(w1, w0 + 1.85) - 0.012 * (q % 2), 0.9, 1.75, R.floor + 0.1 + q * 0.062, R.floor + 0.1 + (q + 1) * 0.062 - 0.006, "tatami_edge", top="tatami", seg=2)
    R.box(w0, min(w1, w0 + 1.9), 0.85, 1.8, R.floor, R.floor + 0.1, "wood", seg=2)
    if w1 - w0 > 2.5:
        x0 = w0 + 2.1
        R.box(x0, w1, 0.95, 1.7, R.floor + 0.55, R.floor + 0.62, "wood", top="tatami", seg=2)
        for x in (x0 + 0.08, w1 - 0.08):
            for y in (1.0, 1.65):
                R.bar((x, y, R.floor), (x, y, R.floor + 0.55), 0.07, "wood")
        R.box(x0 + 0.2, x0 + 0.42, 1.1, 1.25, R.floor + 0.62, R.floor + 0.70, "green")
    for q in range(5):                                                                         # rolls of rush matting, borders on the wall
        R.lathe(w0 + 0.18 + q * 0.21, R.D - 0.22, R.floor, [(0, 0.09, 0.09), (1.05 + 0.08 * (q % 3), 0.09, 0.09)], "tatami", n=8)
    shelf_unit(R, w0 + 1.4, w1 - 0.1, R.D, R.floor + 1.2, R.floor + 2.4, "shelf_boxes", 2, "wood", 0.25)
    for q in range(6):
        R.quad(w0 + 0.1 + q * 0.19, w0 + 0.1 + q * 0.19 + 0.10, R.floor + 1.35, R.floor + 2.35, R.D - 0.012, ("green", "navy", "brown", "purple", "teal", "gold")[q])
    o0, o1 = (0.15, dx - 0.8) if dx < R.W / 2 else (dx + 0.8, R.W - 0.15)
    if o1 - o0 > 0.8:                                                                       # the other side: new mats leaning on the wall, a table saw under a cloth
        for q in range(5):
            y = 0.9 + q * 0.09
            R.box(o0 + 0.05 * (q % 2), o1 - 0.04 * (q % 3), y, y + 0.055, R.floor, R.floor + 1.72 + 0.03 * (q % 2), "tatami_edge", front="tatami", segv=3)
        shelf_unit(R, o0 + 0.1, o1 - 0.1, R.D, R.floor + 1.85, R.floor + 2.5, "shelf_boxes", 1, "wood", 0.25)
    R.quad(dx - 0.2, dx + 0.12, R.floor + 1.4, R.floor + 1.88, R.D - 0.012, "calendar"); R.quad(dx + 0.3, dx + 0.75, R.floor + 1.6, R.floor + 1.94, R.D - 0.012, "certificate")
    tube_lamp(R, (w0 + w1) / 2, 1.2, R.H, 1.2, COOL, 0.95); tube_lamp(R, dx, 1.6, R.H, 1.2, COOL, 0.5)
    b = runs(bays, door)[0]
    poster_glass(R, b[0] + 0.12, R.floor + 1.3, 0.42, 0.63, "poster_tatami", 0.5)


def noodle(R, bays, door, kind):
    R.amb = (0.13, 0.12, 0.10)
    shell(R, "planks_light", "concrete")
    dx = door_x(R, bays, door)
    counter(R, 0.15, R.W - 0.15, 1.55, 1.95, R.floor, 1.02, "planks_dark", "planks_light")
    R.quad(0.3, R.W - 0.3, R.floor + 1.98, R.floor + 2.42, R.D - 0.012, "menu_strips", nu=4)
    shelf_unit(R, 0.4, R.W - 0.4, R.D, R.floor + 1.12, R.floor + 1.88, "shelf_bottles", 2, "wood", 0.2)
    for q in range(int((R.W - 0.8) / 0.62)):
        x = 0.55 + q * 0.62
        R.lathe(x, 1.25, R.floor, [(0, 0.03, 0.03), (0.60, 0.03, 0.03), (0.61, 0.16, 0.16), (0.67, 0.16, 0.16)], "red", n=8)
        if q % 2 == 0:
            R.lathe(x, 1.68, R.floor + 1.02, [(0, 0.04, 0.04), (0.06, 0.085, 0.085), (0.07, 0.085, 0.085)], "blue", n=8)
    for x0, x1 in runs(bays, door):
        xc = (x0 + x1) / 2
        table(R, xc, 0.50, R.floor, 0.7, 0.55); chair(R, xc - 0.55, 0.50, R.floor, 1, "brown"); chair(R, xc + 0.55, 0.50, R.floor, -1, "brown")
        R.box(xc - 0.05, xc + 0.0, 0.45, 0.5, R.floor + 0.70, R.floor + 0.84, "brown"); R.box(xc + 0.04, xc + 0.10, 0.45, 0.51, R.floor + 0.70, R.floor + 0.80, "red")
    for q in range(3):
        paper_lamp(R, R.W * (q + 0.5) / 3, 1.70, R.H, R.floor + 1.98, 0.13, (1.0, 0.80, 0.55), 0.7, "lampwarm", 0.85)
    tube_lamp(R, R.W * 0.5, 0.8, R.H, 1.2, SOFT, 0.95)


def clinic(R, bays, door, kind):
    R.amb = (0.20, 0.20, 0.19)
    shell(R, "wallpaper", "lino")
    dx = door_x(R, bays, door)
    b0, b1 = (dx + 0.7, R.W - 0.2) if dx < R.W / 2 else (0.2, dx - 0.7)
    for y in (0.75, 1.65):                                                                    # benches of the waiting room
        R.box(b0 + 0.2, b1 - 0.1, y, y + 0.45, R.floor + 0.34, R.floor + 0.42, "teal", seg=4)
        R.box(b0 + 0.2, b1 - 0.1, y + 0.40, y + 0.47, R.floor + 0.42, R.floor + 0.80, "teal", seg=4)
        for x in (b0 + 0.35, (b0 + b1) / 2, b1 - 0.25):
            R.bar((x, y + 0.2, R.floor), (x, y + 0.2, R.floor + 0.34), 0.04, "metal")
    counter(R, max(0.1, dx - 0.9), dx + 0.9, R.D - 0.45, R.D - 0.02, R.floor, 1.0, "white", "planks_light")
    R.quad(max(0.1, dx - 0.7), dx + 0.7, R.floor + 1.05, R.floor + 1.95, R.D - 0.012, "shelf_books", glow=(0.62, 0.62, 0.58))
    R.quad(b0 + 0.4, b0 + 0.9, R.floor + 1.3, R.floor + 1.97, R.D - 0.012, "poster_heat"); R.quad(b0 + 1.3, b0 + 1.62, R.floor + 1.35, R.floor + 1.83, R.D - 0.012, "calendar")
    R.quad(b0 + 1.9, b0 + 2.2, R.floor + 1.9, R.floor + 2.2, R.D - 0.012, "clock")
    plant(R, b0 + 0.05, 0.35, R.floor, 0.95, 4, "white")
    for q in range(3):
        tube_lamp(R, R.W * (q + 0.5) / 3, 1.2, R.H, 1.2, SOFT, 0.75)
    for i, (x0, x1) in enumerate(bays):                                                       # roller blinds half down
        if i != door:
            d = 0.55 if i % 2 else 0.95
            R.quad(x0 + 0.05, x1 - 0.05, R.H - 0.1 - d, R.H - 0.1, 0.04, "blind", glow=(0.50, 0.49, 0.44, 0.02), uv=(0, 0, 1, d / 1.4))


def office(R, bays, door, kind):
    r = random.Random(int(kind or 1))
    col = COOL if r.random() < 0.7 else SOFT
    R.amb = (0.17, 0.18, 0.18)
    shell(R, "whitewall", "lino")
    dx = door_x(R, bays, door)
    rs = runs(bays, door)
    k = 0
    for i, (x0, x1) in enumerate(bays):
        if i == door:
            continue
        xc = (x0 + x1) / 2
        y = 1.0 + 0.25 * (k % 2)
        counter(R, xc - 0.55, xc + 0.5, y, y + 0.6, R.floor, 0.70, "grey", "planks_light")
        R.box(xc - 0.25, xc + 0.18, y + 0.22, y + 0.26, R.floor + 0.80, R.floor + 1.10, "black"); R.box(xc - 0.08, xc + 0.02, y + 0.2, y + 0.3, R.floor + 0.70, R.floor + 0.80, "black")
        R.box(xc + 0.26, xc + 0.46, y + 0.1, y + 0.4, R.floor + 0.70, R.floor + 0.70 + 0.05 + 0.06 * r.random(), "paper")
        shelf_unit(R, x0 + 0.08, x1 - 0.08, R.D, R.floor + 0.05, R.floor + 1.9, "shelf_books", 4, "grey", 0.28, seg=2)
        if k == 0:
            plant(R, x0 + 0.4, 0.35, R.floor, 0.95, 8, "white")
        elif r.random() < 0.6:
            R.quad(x0 + 0.05, x1 - 0.05, R.H - 1.0, R.H - 0.1, 0.05, "blind", glow=(0.46, 0.46, 0.43, 0.02), uv=(0, 0, 1, 0.7))
        k += 1
    R.quad(dx - 0.5, dx + 0.5, R.floor + 1.0, R.floor + 1.75, R.D - 0.012, "whitewall"); R.quad(dx + 0.58, dx + 0.84, R.floor + 1.4, R.floor + 1.8, R.D - 0.012, "calendar")
    R.quad(dx - 0.35, dx + 0.0, R.floor + 1.9, R.floor + 2.16, R.D - 0.012, "certificate")
    n = max(2, int(R.W / 1.9))
    for q in range(n):
        tube_lamp(R, R.W * (q + 0.5) / n, 1.2, R.H, 1.2, col, 0.7)


THEMES = {"doll": (doll_shop, 2.6), "sweets": (sweets, 2.4), "pharmacy": (pharmacy, 2.8), "cafe": (cafe, 2.8), "estate": (estate, 2.4),
          "tatami": (tatami, 2.6), "noodle": (noodle, 2.4), "clinic": (clinic, 2.5), "office": (office, 2.5)}


def sliding_door(R, x0, x1, h, wood):
    """Two glazed leaves behind the pane (they vanish behind the shutter at night), one a hand's width open, with rail, kick board and pulls."""
    m = (x0 + x1) / 2
    f = 0.05
    for a, b, y in ((x0, m + 0.03, 0.035), (m - 0.03, x1, 0.075)):
        z0, z1 = R.floor, h
        R.box(a, a + f, y, y + 0.03, z0, z1, wood); R.box(b - f, b, y, y + 0.03, z0, z1, wood)
        R.box(a + f, b - f, y, y + 0.03, z1 - 0.06, z1, wood, bottom=True, sides=False)
        R.box(a + f, b - f, y, y + 0.03, z0, z0 + 0.30, wood, sides=False); R.box(a + f, b - f, y, y + 0.03, z0 + 0.88, z0 + 0.92, wood, sides=False)
    R.box(m - 0.075, m - 0.045, 0.028, 0.034, R.floor + 0.98, R.floor + 1.20, "metal", sides=False)
    R.box(m + 0.07, m + 0.10, 0.068, 0.074, R.floor + 0.98, R.floor + 1.20, "metal", sides=False)
    R.box(x0, x1, 0.02, 0.11, h, h + 0.07, wood, bottom=True)


def build(cells, theme, kind, bays, door, z_floor, z_head, h_ceiling, seed, noren=None, wood="wood_dark", night_lamp=False, sash=True):
    """The room behind a front whose bays are [(x0, x1)] in front coordinates starting at bays[0][0] = 0."""
    fn, D = THEMES[theme]
    R = Room(cells, bays[-1][1], D, h_ceiling, z_floor, seed)
    fn(R, bays, door, kind)
    if door is not None:
        x0, x1 = bays[door]
        sliding_door(R, x0 + 0.05, x1 - 0.05, z_floor + 2.0, wood)
        zo = 1.16 if noren else 1.40
        R.quad((x0 + x1) / 2 - 0.62, (x0 + x1) / 2 - 0.40, z_floor + zo, z_floor + zo + 0.11, 0.03, "plate_open", glow=(0.62, 0.62, 0.60, 0.03))
        if noren:
            R.quad(x0 + 0.10, x1 - 0.10, z_floor + 1.42, z_floor + 1.96, 0.018, noren, glow=(0.52, 0.50, 0.46, 0.03), nu=2)
    if sash:                                                                       # transom bar and thin sash bars behind the pane
        for i, (x0, x1) in enumerate(bays):
            if i != door:
                R.box(x0 + 0.03, x1 - 0.03, 0.0, 0.035, z_floor + 2.03, z_floor + 2.07, wood, sides=False, bottom=True)
    if night_lamp:
        R.night = ((door_x(R, bays, door) + 0.6, R.D - 0.7, z_floor + 1.55), 0.75)
        x, y, z = R.night[0]
        R.lathe(x, y, z + 0.02, [(0, 0.11, 0.11), (0.14, 0.06, 0.06)], "lampwarm", n=8, glow=(0.75, 0.62, 0.42, 1.0))
        R.bar((x, y, z_floor + 0.80), (x, y, z + 0.02), 0.02, "gold")
    R.light()
    return R
