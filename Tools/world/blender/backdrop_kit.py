"""Outline of the town (graphics loop r1, ST-10 / ST-11): low-poly parts for the backdrop houses and the flat roofs of the core. Used by
buildings.py; every function writes polygons into a buildings.MB (metres, building frame, front = -y).

Two meshes: `mb` = opaque bulk that stays in the merged chunk mesh (occluder, shadow caster), `kit` = thin or cut-out parts in the chunk
object "<chunk>_roofkit_detail" (no collider: NoColliderTokens "detail"; no shadow, ambient light: IwWorldBuilder.Fronts.cs).
Rods are 3-sided. Rule against flicker in the 240-row picture: 25 mm near a route, 40 mm from 40 m on."""
import json
import math
import os
import random

STEEL, DARK, ALU, WHITE, RAIL = "IW_Bldg_SteelGrey", "IW_Bldg_SteelDark", "IW_Bldg_AluFrame", "IW_Bldg_WhitePanel", "IW_Bldg_Rail"
CLOTH = ("IW_Bldg_FabricWhite", "IW_Bldg_FabricBlue", "IW_Bldg_FabricWhite", "IW_Bldg_FabricYellow")
TV_BEARING = 163.0          # compass bearing of the big transmitter south of the town: every aerial points there, as in real towns
STATS = {}


def count(k, n=1):
    STATS[k] = STATS.get(k, 0) + n


def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(sum(q * q for q in a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def rod(mb, p0, p1, w, mat):
    """Three-sided rod, circumscribed width w, open ends (6 tris)."""
    d = _norm(_sub(p1, p0))
    u = _norm(_cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
    v = _cross(d, u)
    c = [(math.cos(t) * w * 0.577, math.sin(t) * w * 0.577) for t in (math.pi / 2, math.pi / 2 + 2 * math.pi / 3, math.pi / 2 + 4 * math.pi / 3)]
    a = [tuple(p0[i] + u[i] * x + v[i] * y for i in range(3)) for x, y in c]
    b = [tuple(p1[i] + u[i] * x + v[i] * y for i in range(3)) for x, y in c]
    for i in range(3):
        j = (i + 1) % 3
        mb.poly([a[i], a[j], b[j], b[i]], mat)


def strip(mb, p0, p1, w, mat):
    """Far rod: one upright double-sided strip (4 tris); for rods that lie flat."""
    a, b = (p0[0], p0[1], p0[2] - w / 2), (p1[0], p1[1], p1[2] - w / 2)
    c, d = (p1[0], p1[1], p1[2] + w / 2), (p0[0], p0[1], p0[2] + w / 2)
    mb.poly([a, b, c, d], mat); mb.poly([d, c, b, a], mat)


def slab(mb, x0, x1, y0, y1, z0, z1, mat, faces="xXyYT"):
    """Axis box with the faces named: x X y Y (sides), B (bottom), T (top)."""
    P = {"x": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], "X": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
         "y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], "Y": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
         "B": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], "T": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
    for f in faces:
        mb.poly(P[f], mat)


class Side:
    """One wall of the building box: right vector r, normal n, left end o, length L (same convention as buildings.Fa)."""

    def __init__(self, i, W, D):
        self.o, self.r, self.n, self.L = [((-W / 2, -D / 2), (1, 0), (0, -1), W), ((W / 2, -D / 2), (0, 1), (1, 0), D),
                                          ((W / 2, D / 2), (-1, 0), (0, 1), W), ((-W / 2, D / 2), (0, -1), (-1, 0), D)][i]

    def P(self, a, z, d=0.0):
        return (self.o[0] + self.r[0] * a + self.n[0] * d, self.o[1] + self.r[1] * a + self.n[1] * d, z)

    def rect(self, mb, a0, a1, z0, z1, d, mat, uv=None, back=False):
        q = [self.P(a0, z0, d), self.P(a1, z0, d), self.P(a1, z1, d), self.P(a0, z1, d)]
        mb.poly(q[::-1] if back else q, mat, uv[::-1] if uv and back else uv)

    def box(self, mb, a0, a1, z0, z1, d0, d1, mat, faces="flrtb"):
        P = self.P
        if "f" in faces: self.rect(mb, a0, a1, z0, z1, d1, mat)
        if "k" in faces: self.rect(mb, a0, a1, z0, z1, d0, mat, back=True)
        if "l" in faces: mb.poly([P(a0, z0, d0), P(a0, z0, d1), P(a0, z1, d1), P(a0, z1, d0)], mat)
        if "r" in faces: mb.poly([P(a1, z0, d1), P(a1, z0, d0), P(a1, z1, d0), P(a1, z1, d1)], mat)
        if "t" in faces: mb.poly([P(a0, z1, d1), P(a1, z1, d1), P(a1, z1, d0), P(a0, z1, d0)], mat)
        if "b" in faces: mb.poly([P(a0, z0, d0), P(a1, z0, d0), P(a1, z0, d1), P(a0, z0, d1)], mat)


def local_dir(rot, bearing):
    """Compass bearing -> unit vector in the building frame (rot = rotation building -> world)."""
    x, y = math.sin(math.radians(bearing)), math.cos(math.radians(bearing))
    c, s = math.cos(rot), math.sin(rot)
    return (x * c + y * s, -x * s + y * c)


def aerial(kit, x, y, z0, rot, r, thick=0.025, guys=True, tall=1.0):
    """UHF Yagi on a mast of 1.5-2.5 m, on every fourth house the old wide VHF one below it, guy wires near the routes."""
    h = (1.5 + r.random()) * tall
    bar = rod if thick < 0.03 else strip
    dx, dy = local_dir(rot, TV_BEARING + r.uniform(-7, 7))
    px, py = -dy, dx
    top = z0 + h
    rod(kit, (x, y, z0 - 0.35), (x, y, top), thick * 1.6, ALU)
    L = r.uniform(1.25, 1.75); zz = top - 0.08
    n = (8 if L > 1.5 else 7) if bar is rod else 4
    tilt = math.tan(math.radians(r.choice((0, 0, 0, 3, -4, 11))))        # some have sagged
    at = lambda u, q: (x + dx * u + px * q, y + dy * u + py * q, zz + u * tilt)
    bar(kit, at(-0.35 * L, 0), at(0.65 * L, 0), thick, ALU)
    for i in range(n):
        u = L * (-0.33 + 0.96 * i / (n - 1)); half = 0.27 - 0.09 * i / (n - 1)
        bar(kit, at(u, -half), at(u, half), thick * 0.8, ALU)
    for q in (-0.12, 0.12) if bar is rod else (0.12,):                    # reflector grid behind the dipole
        a, b = at(-0.35 * L, -0.27), at(-0.35 * L, 0.27)
        bar(kit, (a[0], a[1], a[2] + q), (b[0], b[1], b[2] + q), thick * 0.8, ALU)
    if r.random() < 0.28 and h > 1.9:
        zz = top - 0.75; tilt = 0.0
        bar(kit, at(-0.6, 0), at(0.6, 0), thick, ALU)
        for u, half in ((-0.55, 0.85), (-0.1, 0.78), (0.3, 0.72), (0.57, 0.68)):
            bar(kit, at(u, -half), at(u, half), thick * 0.8, ALU)
    if guys:
        t0 = r.random() * 6.28
        for k in range(3):
            t = t0 + k * 2.094
            rod(kit, (x, y, z0 + h * 0.62), (x + math.cos(t) * 1.1, y + math.sin(t) * 1.1, z0 - 0.45), 0.012, DARK)
    count("aerials")


def water_tank(mb, kit, x, y, z0, r, far=False):
    """FRP roof tank, 1.6 m cube on a steel frame, lid, riser pipe, ladder."""
    s = r.uniform(0.72, 0.9); leg = r.uniform(0.9, 1.7); h = r.uniform(1.4, 1.75)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rod(kit, (x + sx * (s - 0.08), y + sy * (s - 0.08), z0), (x + sx * (s - 0.08), y + sy * (s - 0.08), z0 + leg), 0.09, STEEL)
    if not far:                                                          # from 40 m on: legs and body only
        rod(kit, (x - s + 0.08, y - s + 0.08, z0 + 0.1), (x + s - 0.08, y - s + 0.08, z0 + leg - 0.05), 0.05, STEEL)
        rod(kit, (x + s - 0.08, y + s - 0.08, z0 + 0.1), (x + s - 0.08, y - s + 0.08, z0 + leg - 0.05), 0.05, STEEL)
    if far:
        slab(mb, x - s, x + s, y - s, y + s, z0 + leg, z0 + leg + h, WHITE, "xXyYB")
        count("tanks")
        return
    slab(mb, x - s - 0.05, x + s + 0.05, y - s - 0.05, y + s + 0.05, z0 + leg, z0 + leg + 0.12, STEEL, "xXyYB")
    slab(mb, x - s, x + s, y - s, y + s, z0 + leg + 0.12, z0 + leg + h, WHITE)
    slab(mb, x - s - 0.03, x + s + 0.03, y - s - 0.03, y + s + 0.03, z0 + leg + h * 0.52, z0 + leg + h * 0.52 + 0.07, STEEL, "xXyY")
    slab(mb, x - 0.28, x + 0.28, y - 0.28, y + 0.28, z0 + leg + h, z0 + leg + h + 0.14, WHITE)
    rod(kit, (x + s + 0.12, y, z0), (x + s + 0.12, y, z0 + leg + h * 0.9), 0.08, STEEL)
    for q in (-0.18, 0.18):
        rod(kit, (x + q, y - s - 0.12, z0), (x + q, y - s - 0.12, z0 + leg + h + 0.2), 0.035, STEEL)
    count("tanks")


def lift_hut(mb, x, y, z0, wall, r, w=2.6, d=3.0, h=2.6):
    slab(mb, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z0 + h, wall, "xXyY")
    slab(mb, x - w / 2 - 0.14, x + w / 2 + 0.14, y - d / 2 - 0.14, y + d / 2 + 0.14, z0 + h, z0 + h + 0.2, "IW_Bldg_Concrete", "xXyYTB")
    mb.poly([(x - 0.4, y - d / 2 - 0.02, z0 + 0.12), (x + 0.4, y - d / 2 - 0.02, z0 + 0.12), (x + 0.4, y - d / 2 - 0.02, z0 + 2.0), (x - 0.4, y - d / 2 - 0.02, z0 + 2.0)], STEEL)
    mb.poly([(x + w / 2 + 0.02, y - 0.5, z0 + 1.5), (x + w / 2 + 0.02, y + 0.5, z0 + 1.5), (x + w / 2 + 0.02, y + 0.5, z0 + 2.1), (x + w / 2 + 0.02, y - 0.5, z0 + 2.1)], DARK)
    count("lift huts")


def parapet(mb, W, D, z, wall_h, coping=STEEL, t=0.16, far=False):
    """Raised roof edge of a flat box: coping band outside and on top, dark inner face, roof surface set down by the caller."""
    x, y = W / 2, D / 2
    for i in range(4):
        s = Side(i, W, D)
        s.rect(mb, -0.03, s.L + 0.03, z - 0.10, z + 0.05, 0.03, coping)
        if far:                                                          # from the ground only the outer band is seen
            continue
        mb.poly([s.P(-0.03, z + 0.05, 0.03), s.P(s.L + 0.03, z + 0.05, 0.03), s.P(s.L - t, z + 0.05, -t), s.P(t, z + 0.05, -t)], coping)
        s.rect(mb, t, s.L - t, z - wall_h, z + 0.05, -t, "IW_Bldg_Concrete", back=True)


def railing(kit, W, D, z, inset=0.35, h=1.1, thick=0.04, pitch=2.2):
    """Roof railing: posts and two rails all round."""
    bar = strip if thick > 0.045 else rod
    for i in range(4):
        s = Side(i, W, D)
        for zz in (z + h, z + h * 0.55):
            bar(kit, s.P(inset, zz, -inset), s.P(s.L - inset, zz, -inset), thick, STEEL)
        n = max(1, int((s.L - 2 * inset) / pitch))
        for k in range(n):
            a = inset + (s.L - 2 * inset) * k / n
            rod(kit, s.P(a, z - 0.35, -inset), s.P(a, z + h, -inset), thick, STEEL)
    count("roof railings")


def ac_box(mb, x, y, z, along_x=True):
    w, d = (0.8, 0.3) if along_x else (0.3, 0.8)
    slab(mb, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + 0.12, z + 0.74, WHITE)
    count("roof AC")


def wall_ac(mb, kit, s, a, z, pipe_to=None, far=False):
    """Air conditioner on wall brackets with its pipe duct."""
    s.box(mb, a - 0.39, a + 0.39, z, z + 0.58, 0.06, 0.34, WHITE, "flrb" if far else "flrtb")
    s.rect(mb, a - 0.32, a + 0.08, z + 0.08, z + 0.5, 0.345, DARK)
    if pipe_to and not far:
        rod(kit, s.P(a + 0.5, z + 0.1, 0.05), s.P(a + 0.5, pipe_to, 0.05), 0.08, WHITE)
    count("wall AC")


def ridge(mb, p0, p1, mat, w=0.30, h=0.20, ends=0.16):
    """Ridge of a tile roof: box along the ridge, both ends raised by an end tile (0.12 m; the critic's 0.25 m looked like chimneys from the gable side)."""
    d = _norm(_sub(p1, p0)); q = (-d[1], d[0])
    L = math.dist(p0, p1)

    def run(a0, a1, ww, z0, z1, caps):
        P = lambda a, k, z: (p0[0] + d[0] * a + q[0] * k, p0[1] + d[1] * a + q[1] * k, p0[2] + z)
        for k in (-ww / 2, ww / 2):
            f = [P(a0, k, z0), P(a1, k, z0), P(a1, k, z1), P(a0, k, z1)]
            mb.poly(f if k < 0 else f[::-1], mat)
        mb.poly([P(a0, -ww / 2, z1), P(a1, -ww / 2, z1), P(a1, ww / 2, z1), P(a0, ww / 2, z1)], mat)
        if caps:
            mb.poly([P(a0, ww / 2, z0), P(a0, -ww / 2, z0), P(a0, -ww / 2, z1), P(a0, ww / 2, z1)], mat)
            mb.poly([P(a1, -ww / 2, z0), P(a1, ww / 2, z0), P(a1, ww / 2, z1), P(a1, -ww / 2, z1)], mat)
    if L > 1.2:
        run(0.2, L - 0.2, w, -0.10, h - 0.04, False)
    for a in (-0.06, L - 0.24):
        run(a, a + 0.30, w + 0.06, -0.14, h + ends * 0.75, True)
    count("ridges")


def balcony(mb, kit, s, a0, a1, z, r, wall, laundry=0.45, far=False):
    """Balcony of a backdrop house: 0.12 m slab, bars or a closed front, pole with washing."""
    d = 0.9
    s.box(mb, a0, a1, z - 0.12, z, 0.0, d, "IW_Bldg_Concrete")
    if r.random() < 0.38:
        s.box(mb, a0, a1, z, z + 1.02, d - 0.1, d, wall, "fklrt")
        s.rect(mb, a0 - 0.02, a1 + 0.02, z + 1.02, z + 1.08, d + 0.012, STEEL)
    else:
        L = a1 - a0
        for back in (False, True):
            s.rect(kit, a0, a1, z, z + 1.05, d - 0.03, RAIL, [(0, 0), (L, 0), (L, 1), (0, 1)], back=back)
        (strip if far else rod)(kit, s.P(a0, z + 1.07, d - 0.03), s.P(a1, z + 1.07, d - 0.03), 0.06, ALU)
        for a in () if far else (a0 + 0.02, a1 - 0.02):
            rod(kit, s.P(a, z + 1.07, 0.0), s.P(a, z + 1.07, d - 0.03), 0.06, ALU)
            rod(kit, s.P(a, z, d - 0.03), s.P(a, z + 1.07, d - 0.03), 0.06, ALU)
    if r.random() < laundry:
        zl, dl = z + 1.75, 0.62
        (strip if far else rod)(kit, s.P(a0 + 0.15, zl, dl), s.P(a1 - 0.15, zl, dl), 0.035, ALU)
        for a in () if far else (a0 + 0.25, a1 - 0.25):
            rod(kit, s.P(a, zl + 0.02, 0.0), s.P(a, zl + 0.02, dl), 0.03, ALU)
        a = a0 + r.uniform(0.3, 0.8)
        while a < a1 - 0.7 and r.random() < 0.80:
            w = r.uniform(0.32, 0.75); h = r.uniform(0.45, 0.95) if w < 0.6 else r.uniform(0.7, 1.05)
            m = r.choice(CLOTH)
            for back in (False, True):
                s.rect(kit, a, a + w, zl - h, zl, dl, m, back=back)
            a += w + r.uniform(0.06, 0.5)
        count("laundry poles")
    count("backdrop balconies")


def phone_mast(kit, mb, x, y, z0, h=12.0, side=0.62):
    """Mobile-phone mast on a roof: three legs, lattice, two rings of panel aerials, lightning rod."""
    leg = [(math.cos(t) * side * 0.577, math.sin(t) * side * 0.577) for t in (0.5, 0.5 + 2.0944, 0.5 + 4.1888)]
    n = 9
    at = lambda i, k: (x + leg[i][0] * (1.6 - 0.6 * k / n), y + leg[i][1] * (1.6 - 0.6 * k / n), z0 + h * k / n)
    for i in range(3):
        j = (i + 1) % 3
        rod(kit, at(i, 0), at(i, n), 0.09, WHITE)
        for k in range(n):
            rod(kit, at(i, k), at(j, k + 1) if (k + i) % 2 else at(j, k), 0.045, WHITE)
            rod(kit, at(i, k + 1), at(j, k + 1), 0.045, WHITE)
    for zz, rr in ((h - 1.2, 0.95), (h - 3.9, 0.8)):
        for i in range(3):
            t = 0.5 + i * 2.0944 + (0.5 if rr < 0.9 else 0)
            c = (x + math.cos(t) * rr, y + math.sin(t) * rr)
            slab(kit, c[0] - 0.13, c[0] + 0.13, c[1] - 0.09, c[1] + 0.09, z0 + zz - 0.95, z0 + zz + 0.95, WHITE, "xXyYTB")
            for q in (-0.6, 0.6):
                rod(kit, (x, y, z0 + zz + q), (c[0], c[1], z0 + zz + q), 0.05, STEEL)
    rod(kit, (x, y, z0 + h - 0.3), (x, y, z0 + h + 1.9), 0.05, STEEL)
    slab(mb, x + 1.0, x + 2.1, y - 0.4, y + 0.4, z0, z0 + 1.5, WHITE)
    count("phone masts")


# ------------------------------------------------------------------------------------------------ plan of the whole backdrop
def _pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)) if L2 else 0.0
    return (a[0] + t * dx, a[1] + t * dy)


def _near(p, lines):
    best = (1e9, None)
    for pl in lines:
        for a, b in zip(pl[:-1], pl[1:]):
            q = _pt_seg(p, a, b); d = math.dist(p, q)
            if d < best[0]:
                best = (d, q)
    return best


SIGHT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "layout", "backdrop_sight.json")
LEVELS = (25, 52, 110, 900, 9999)      # metres from which a side of a house is seen: see plan()
NOT_FAR = ("H", "I_station", "bell_tower", "G", "canopy", "cafe")

# What the far town is made of (research/F6_F9_F11_blocks_stations_far.md, F9): storeys by the type of the layout; first row = the town, second = across the railway
_STOREYS = {"A": ((0.20, 0.72, 0.08, 0.0), (0.10, 0.87, 0.03, 0.0)), "B": ((0.0, 0.66, 0.34, 0.0), (0.0, 0.88, 0.12, 0.0)), "C": ((0.12, 0.66, 0.22, 0.0), (0.10, 0.75, 0.15, 0.0)),
            "E": ((0.0, 0.40, 0.42, 0.18), (0.0, 0.62, 0.32, 0.06)), "F": ((0.22, 0.43, 0.28, 0.07), (0.25, 0.55, 0.20, 0.0))}
WALL_TONES = {"pale": ((0.90, 0.87, 0.79), (0.88, 0.86, 0.82), (0.85, 0.83, 0.79), (0.93, 0.91, 0.87), (0.82, 0.79, 0.73), (0.87, 0.82, 0.71), (0.89, 0.84, 0.76), (0.83, 0.83, 0.83)),
              "tan": ((0.80, 0.71, 0.57), (0.76, 0.68, 0.57), (0.83, 0.76, 0.64), (0.72, 0.62, 0.50), (0.78, 0.66, 0.54)),
              "mid": ((0.60, 0.58, 0.55), (0.56, 0.48, 0.41), (0.66, 0.65, 0.62), (0.57, 0.45, 0.37), (0.68, 0.70, 0.62), (0.64, 0.69, 0.73), (0.68, 0.60, 0.55)),
              "wood": ((0.60, 0.50, 0.41), (0.54, 0.49, 0.44), (0.44, 0.36, 0.30), (0.62, 0.57, 0.51)),
              "dark": ((0.29, 0.30, 0.32), (0.27, 0.22, 0.19), (0.24, 0.27, 0.33))}
ROOF_TONES = {"mid": (0.46, 0.48, 0.49), "light": (0.57, 0.58, 0.58), "bluegrey": (0.38, 0.42, 0.45), "pale": (0.75, 0.78, 0.79), "blue": (0.35, 0.50, 0.61), "brown": (0.45, 0.31, 0.25), "dark": (0.35, 0.36, 0.37)}
_ROOFS = {"pitched": (("mid", 0.35), ("light", 0.26), ("bluegrey", 0.17), ("pale", 0.07), ("blue", 0.04), ("brown", 0.04), ("dark", 0.07)), "flat": (("pale", 0.56), ("light", 0.30), ("mid", 0.14))}
_WALLS = {"house": (("render", 0.42), ("lap", 0.20), ("block", 0.20), ("rib", 0.08), ("board", 0.07), ("panel", 0.03)), "shophouse": (("render", 0.42), ("lap", 0.16), ("rib", 0.20), ("tile", 0.12), ("board", 0.10)),
          "flats": (("render", 0.30), ("tile", 0.28), ("block", 0.14), ("panel", 0.18), ("concrete", 0.10)), "office": (("panel", 0.30), ("tile", 0.24), ("render", 0.18), ("concrete", 0.10), ("rib", 0.18))}


def pick(r, table):
    """One of ((what, share), ...)."""
    x = r.random() * sum(w for _, w in table)
    for k, w in table:
        x -= w
        if x < 0:
            return k
    return table[-1][0]


def _form(r, kind, st, rail):
    """(form, roof) of a house: how its volumes stand together and what covers them."""
    if kind == "flats":
        return "slab", "flat" if st > 2 and r.random() < 0.9 else pick(r, (("gable", 0.55), ("flat", 0.27), ("hip", 0.18)))
    if kind == "office":
        return "box", "flat" if st > 1 or r.random() < 0.55 else pick(r, (("shed", 0.4), ("gable", 0.6)))
    if st == 1:
        return "one", pick(r, (("gable", 0.36), ("hip", 0.28), ("irimoya", 0.20), ("shed", 0.08), ("flat", 0.08)))
    if st == 3:
        return "full", pick(r, (("flat", 0.60), ("gable", 0.20), ("shed", 0.10), ("hip", 0.10)))
    f = pick(r, (("steps", 0.44), ("full", 0.33), ("cross", 0.23)))
    if f == "cross":
        return f, pick(r, (("gable", 0.7), ("hip", 0.3)))
    if f == "steps":
        return f, pick(r, (("gable", 0.36), ("hip", 0.28), ("irimoya", 0.24), ("shed", 0.04), ("flat", 0.11)))
    return f, pick(r, (("gable", 0.30), ("hip", 0.24), ("shed", 0.12), ("flat", 0.46)))


def _gaps(b, near):
    """Metres of free ground beside each of the four sides of a house (front, right, back, left), at most 6."""
    rot = math.radians(180 - b["facing"]); c, s = math.cos(rot), math.sin(rot); W, D = b["size"]; out = [6.0] * 4
    for o in near:
        ro = math.radians(180 - o["facing"]); co, so = math.cos(ro), math.sin(ro); dx, dy = o["center"][0] - b["center"][0], o["center"][1] - b["center"][1]; P = []
        for k in range(-4, 5):                                       # points round the neighbour, in the frame of the house
            for px, py in ((k / 8 * o["size"][0], -o["size"][1] / 2), (k / 8 * o["size"][0], o["size"][1] / 2), (-o["size"][0] / 2, k / 8 * o["size"][1]), (o["size"][0] / 2, k / 8 * o["size"][1])):
                x, y = dx + px * co - py * so, dy + px * so + py * co; P.append((x * c + y * s, -x * s + y * c))
        for x, y in P:
            if abs(x) < W / 2 + 0.6:
                if y < 0: out[0] = min(out[0], -y - D / 2)
                else: out[2] = min(out[2], y - D / 2)
            if abs(y) < D / 2 + 0.6:
                if x > 0: out[1] = min(out[1], x - W / 2)
                else: out[3] = min(out[3], -x - W / 2)
    return [round(max(0.0, g), 2) for g in out]


def plan(L):
    """What every house of the far town is: storeys, form, roof, wall, tones, ring and the sides that are seen. The layout keeps footprints, facing and type; heights and roofs
    are chosen here, to the mix measured on aerial pictures and photographs. No two houses within 60 m share wall, tone, roof and window set.

    lev: how much is built on each side (front, right, back, left), by the distance from which it is seen (LEVELS): 0 openings with depth, gutters, small things; 1 eaves, balconies,
    hoods, windows flat on the wall; 2 right masses with their windows; 3 outline; 4 never seen: closing wall only. Seen from another street a side counts as if it were nearly twice as far, from a yard or the strip behind a house as if it were three times as far.
    The distances come from layout/backdrop_sight.json (written by backdrop_sight.py with rays through the built town); without it the straight distance counts."""
    def line(v):
        v = v.get("polyline", v) if isinstance(v, dict) else v
        return [(p[0], p[-1]) for p in v]
    routes = [line(L["walk_route"]), line(L["walk_route_2"])]
    rail = [line(L["railway"])] if isinstance(L.get("railway"), dict) else [line(r) for r in L["railway"]]
    try:
        with open(SIGHT, encoding="utf-8") as f:
            sight = json.load(f)["houses"]
    except FileNotFoundError:
        sight = {}
    (ax, ay), (bx, by) = rail[0][0], rail[0][-1]
    out, done = {}, []
    for b in L["buildings"]:
        if b["zone"] == "core" or b["type"] in NOT_FAR:
            continue
        p = tuple(b["center"]); r = random.Random(b["id"] + ":v6 plan"); dr, qr = _near(p, routes); dt, qt = _near(p, rail); far_side = (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) > 0
        rot = math.radians(180 - b["facing"]); c, s = math.cos(rot), math.sin(rot); W, D = b["size"]
        q = qt if dt < min(dr, 70.0) else qr; v = (q[0] - p[0], q[1] - p[1]); lx, ly = v[0] * c + v[1] * s, -v[0] * s + v[1] * c
        side = (1 if lx > 0 else 3) if abs(lx) / W > abs(ly) / D else (2 if ly > 0 else 0)
        st = pick(r, list(zip((1, 2, 3, 4), _STOREYS[b["type"]][far_side])))
        if min(W, D) > 11 and st == 1:
            st = 2
        kind = {"A": "house", "B": "house", "C": "shophouse", "E": "flats", "F": "office"}[b["type"]]
        form, roof = _form(r, kind, st, far_side)
        near = [o for o in L["buildings"] if o is not b and abs(o["center"][0] - p[0]) + abs(o["center"][1] - p[1]) < 34 + max(o["size"]) and o["type"] != "canopy"]
        e = {"route": dr, "rail": dt, "side": side, "storeys": st, "rot": rot, "tall": False, "mast": False, "kind": kind, "form": form, "roof": roof, "far_side": far_side, "gaps": _gaps(b, near), "facing": b["facing"]}
        g = sight.get(b["id"]) or [[999] * 3] * 4 if sight else [[min(dr, dt)] * 3] * 4
        e["far"] = [min(q0, 1.8 * q1 + 6, 3 * q2 + 16) if q2 < 900 else 999.0 for q0, q1, q2 in g]; e["lev"] = [next(k for k, m in enumerate(LEVELS) if d < m) for d in e["far"]]
        e["near"], e["ring"], e["seen"] = min(e["far"]), min(e["lev"]), sum(1 << k for k in range(4) if e["lev"][k] < 4)
        for turn in range(40):                                       # wall, tone, roof and windows: another draw as long as a neighbour looks alike
            wall = pick(r, _WALLS[kind]); fam = pick(r, (("pale", 0.70), ("tan", 0.17), ("mid", 0.10), ("dark", 0.03 if kind != "flats" else 0.01)))
            if wall == "board":
                fam = pick(r, (("dark", 0.25), ("wood", 0.75)))      # weatherboards are bare or oiled wood, never paint
            tone = r.randrange(len(WALL_TONES[fam])); rt = pick(r, _ROOFS["flat" if roof == "flat" else "pitched"]); sett = r.randrange(24)
            tile = "flat" if roof == "flat" else "seam" if roof == "shed" else pick(r, (("kawara", 0.80 if roof == "irimoya" else 0.42), ("slate", 0.44), ("seam", 0.14)))
            if rt in ("pale",) and tile == "kawara":
                tile = "seam"
            sig = (wall, (fam, tone), (rt, tile, roof), sett); bad = 0
            for (qx, qy, o) in done:
                d = math.hypot(qx - p[0], qy - p[1])
                if d < 60 and (sum(i == j for i, j in zip(sig, o)) >= (3 if turn < 25 else 4) or (sig[0] == o[0] and sig[3] == o[3]) or (d < 26 and sig[1] == o[1])):
                    bad = 1; break
            if not bad:
                break
        done.append((p[0], p[1], sig)); j = r.uniform(0.95, 1.04); w = r.uniform(-0.012, 0.012); t = WALL_TONES[fam][tone]
        e.update(wall=wall, tone=tuple(min(0.97, x * j + k) for x, k in zip(t, (w, 0, -w))), fam=fam, tile=tile, roof_tone=tuple(min(0.95, x * r.uniform(0.94, 1.06)) for x in ROOF_TONES[rt]), set=sett, sig=sig)
        out[b["id"]] = e
    return out
