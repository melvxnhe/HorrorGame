"""Outline of the town (graphics loop r1, ST-10 / ST-11): low-poly parts for the backdrop houses and the flat roofs of the core. Used by
buildings.py; every function writes polygons into a buildings.MB (metres, building frame, front = -y).

Two meshes: `mb` = opaque bulk that stays in the merged chunk mesh (occluder, shadow caster), `kit` = thin or cut-out parts in the chunk
object "<chunk>_roofkit_detail" (no collider: NoColliderTokens "detail"; no shadow, ambient light: IwWorldBuilder.Fronts.cs).
Rods are 3-sided. Rule against flicker in the 240-row picture: 25 mm near a route, 40 mm from 40 m on."""
import math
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


def plan(L):
    """Per backdrop building: distance to the walk routes and the railway, the side that looks at them, and which houses grow into 4-6
    storey blocks (about every sixth of the second row, never two side by side). Footprints, colliders and front rows stay."""
    def line(v):
        v = v.get("polyline", v) if isinstance(v, dict) else v
        return [(p[0], p[-1]) for p in v]
    routes = [line(L["walk_route"]), line(L["walk_route_2"])]
    rail = [line(L["railway"])] if isinstance(L.get("railway"), dict) else [line(r) for r in L["railway"]]
    tower = [tuple(b["center"]) for b in L["buildings"] if b["type"] in ("H", "bell_tower", "I_station")]
    out, talls = {}, []
    for b in L["buildings"]:
        if b["zone"] == "core" or b["type"] in ("H", "I_station", "bell_tower", "G", "canopy", "cafe"):
            continue
        p = tuple(b["center"]); r = random.Random(b["id"] + ":v5 plan")
        dr, qr = _near(p, routes); dt, qt = _near(p, rail)
        rot = math.radians(180 - b["facing"]); c, s = math.cos(rot), math.sin(rot)
        q = qt if dt < min(dr, 70.0) else qr                   # the balconies look at the track or at the route, whichever is nearer
        v = (q[0] - p[0], q[1] - p[1]); lx, ly = v[0] * c + v[1] * s, -v[0] * s + v[1] * c
        W, D = b["size"]
        side = (1 if lx > 0 else 3) if abs(lx) / W > abs(ly) / D else (2 if ly > 0 else 0)
        e = {"route": dr, "rail": dt, "side": side, "storeys": int(b["storeys"]), "rot": rot, "tall": False, "mast": False}
        near = min(dr, dt)
        if (int(b["storeys"]) <= 3 and min(W, D) >= 6.6 and 24.0 < dr < 125.0 and dt > 17.0 and near < 95.0 and r.random() < 0.30
                and all(math.dist(p, t) > 55.0 for t in tower) and all(math.dist(p, t) > 24.0 for t in talls)):
            e["tall"] = True; e["storeys"] = r.choice((4, 4, 5, 5, 6)); talls.append(p)
        out[b["id"]] = e
    blocks = [(abs(math.dist(b["center"], (0.0, 0.0)) - 95.0), b["id"]) for b in L["buildings"]
              if b["id"] in out and out[b["id"]]["tall"] and out[b["id"]]["storeys"] >= 5 and 40.0 < out[b["id"]]["route"] < 100.0]
    if blocks:
        out[min(blocks)[1]]["mast"] = True
    return out
