"""streets_fill.py - fill-pass U2 street props of the streets owner (Tools/world/fill/PLAN.md "streets"; brief W§3, W§5, W§5a, W§8).

Kit rules (WORLD.md): origin = footprint centre at ground level, front (street side) faces Blender -Y, metres, real size.
Hooked into streets_kit.build() like streets_cars.py: kit_defs() -> {fbx name: builder}; a builder returns a FillKit with
.to_objects(name) -> [<name>] or [<name>_LOD0, <name>_LOD1] (LOD1 when LOD0 > 1 k tris, <= 30 % of LOD0) and .mats.
plan_instance(p) gives the per-layout-prop FBX / material swaps (colour, text) written to Prop_Instances.json by streets_kit.

Materials: IW_Fill_* (+ IW_Lot_PadConcrete and the two fence kinds used by streets_world.py) are registered here in the
streets registry (streets_lib.REG). Textures: Tools/world/textures/streets_fill_textures.py (Streets_Fill_*).

Run on its own (builds only these kit pieces, merges their materials into Tools/world/materials/streets.json):
  /home/user/bpyvenv/bin/python Tools/world/blender/streets_fill.py [--tex] [--sheet] [--only Prop_A,Prop_B]
  --tex    rewrite the Streets_Fill_* textures first (about 60 s)
  --sheet  Cycles contact sheets of the new pieces -> Captures/world/fill/streets_kit_r1_<n>.png (+ _lod1 sheet)
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import streets_lib as S  # noqa: E402
from streets_lib import MB  # noqa: E402
import wlib  # noqa: E402
from mathutils import Vector  # noqa: E402

sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures"))
import phone_box as PB  # noqa: E402

TX = lambda n, k="Color": S.tex("Fill_" + n, k)  # noqa: E731
W1 = (1.0, 1.0, 1.0)
FILL_MATS = []


def reg(name, *a, transparent=None, **k):
    S.reg(name, *a, **k)
    if transparent is not None:
        S.REG[name]["transparent"] = transparent
    FILL_MATS.append(name)


# ------------------------------------------------------------------------------------------------ materials (sRGB, light-to-mid albedo)
reg("IW_Fill_ShedBeige", (0.68, 0.64, 0.54), smooth=0.4, metal=0.15)
reg("IW_Fill_ShedGreen", (0.55, 0.61, 0.53), smooth=0.4, metal=0.15)
reg("IW_Fill_ShedGrey", (0.59, 0.6, 0.59), smooth=0.4, metal=0.15)
reg("IW_Fill_ShedDark", (0.3, 0.31, 0.3), smooth=0.3, metal=0.2)
reg("IW_Fill_Alu", (0.62, 0.62, 0.6), smooth=0.5, metal=0.3)
reg("IW_Fill_AluBronze", (0.48, 0.41, 0.33), smooth=0.45, metal=0.3)
reg("IW_Fill_Stainless", (0.6, 0.61, 0.62), smooth=0.6, metal=0.4)
reg("IW_Fill_Polycarb", (0.84, 0.9, 0.92), smooth=0.85, transparent=0.35)
reg("IW_Fill_TowelWhite", (0.82, 0.82, 0.79), smooth=0.05)
reg("IW_Fill_TowelBlue", (0.56, 0.7, 0.86), smooth=0.05)
reg("IW_Fill_TowelPink", (0.92, 0.7, 0.72), smooth=0.05)
reg("IW_Fill_TowelYellow", (0.93, 0.86, 0.56), smooth=0.05)
reg("IW_Fill_ShirtGrey", (0.66, 0.68, 0.7), smooth=0.05)
reg("IW_Fill_PlasticPeg", (0.92, 0.6, 0.66), smooth=0.4)
reg("IW_Fill_BinBlue", (0.32, 0.47, 0.7), smooth=0.4)
reg("IW_Fill_BinGreen", (0.36, 0.57, 0.4), smooth=0.4)
reg("IW_Fill_BinGrey", (0.56, 0.57, 0.57), smooth=0.4)
reg("IW_Fill_FrameGreen", (0.32, 0.54, 0.37), smooth=0.4, metal=0.1)
reg("IW_Fill_MeshGreen", W1, TX("WeldMesh"), smooth=0.4, tile=0.8, cutout=True, pv=(0.33, 0.58, 0.38))
reg("IW_Fill_GarbageBag", (0.86, 0.87, 0.84), smooth=0.5)
reg("IW_Fill_ScooterWhite", (0.8, 0.8, 0.78), smooth=0.65)
reg("IW_Fill_ScooterRed", (0.74, 0.16, 0.14), smooth=0.65)
reg("IW_Fill_ScooterGrey", (0.44, 0.45, 0.47), smooth=0.65)
reg("IW_Fill_ScooterBlue", (0.6, 0.72, 0.8), smooth=0.65)
reg("IW_Fill_ScooterSeat", (0.14, 0.14, 0.15), smooth=0.35)
reg("IW_Fill_TailLamp", (0.75, 0.15, 0.12), smooth=0.8)
reg("IW_Fill_Mailbox", (0.62, 0.61, 0.57), smooth=0.45, metal=0.2)          # silver (RESEARCH_U2: silver, ivory, dark grey, brown; never red)
reg("IW_Fill_MailboxIvory", (0.8, 0.77, 0.68), smooth=0.45)
reg("IW_Fill_MailboxGrey", (0.36, 0.37, 0.38), smooth=0.45, metal=0.2)
reg("IW_Fill_MailboxBrown", (0.48, 0.37, 0.28), smooth=0.45, metal=0.2)
reg("IW_Fill_HoseGreen", (0.32, 0.6, 0.36), smooth=0.4)
reg("IW_Fill_HoseYellow", (0.78, 0.82, 0.32), smooth=0.5)
reg("IW_Fill_CrateYellow", (0.92, 0.75, 0.16), TX("CrateSide"), smooth=0.35, cutout=True, pv=(0.88, 0.72, 0.15))
reg("IW_Fill_CrateRed", (0.82, 0.22, 0.16), TX("CrateSide"), smooth=0.35, cutout=True, pv=(0.78, 0.2, 0.15))
reg("IW_Fill_Bottle", (0.42, 0.26, 0.12), smooth=0.8)
reg("IW_Fill_TyreOld", (0.14, 0.14, 0.14), smooth=0.15)
reg("IW_Fill_WoodPallet", (0.86, 0.78, 0.62), TX("Wood"), smooth=0.1, tile=1.0, pv=(0.68, 0.6, 0.45))
reg("IW_Fill_WoodGrey", (0.72, 0.7, 0.66), TX("Wood"), smooth=0.1, tile=1.0, pv=(0.56, 0.54, 0.5))
reg("IW_Fill_Tarp", (0.2, 0.43, 0.8), smooth=0.45)
reg("IW_Fill_Rope", (0.86, 0.82, 0.68), smooth=0.2)
reg("IW_Fill_UtilityBox", (0.57, 0.62, 0.57), smooth=0.35, metal=0.15)
reg("IW_Fill_UtilityBeige", (0.7, 0.67, 0.58), smooth=0.35, metal=0.15)
reg("IW_Fill_Warn", W1, TX("Warn"), smooth=0.4, pv=(0.9, 0.78, 0.15))
reg("IW_Fill_Hydrant", W1, TX("Hydrant"), smooth=0.35, pv=(0.8, 0.3, 0.28))
reg("IW_Fill_FireRed", (0.79, 0.13, 0.11), smooth=0.5, metal=0.1)
reg("IW_Fill_FireExt", W1, TX("FireExt"), smooth=0.45, pv=(0.78, 0.2, 0.18))
reg("IW_Fill_BenchWood", (0.78, 0.66, 0.53), TX("Wood"), smooth=0.2, tile=1.0, pv=(0.66, 0.5, 0.34))
reg("IW_Fill_BenchFrame", (0.45, 0.46, 0.46), smooth=0.35, metal=0.3)
reg("IW_Fill_BusSign", W1, TX("BusSign"), smooth=0.4, pv=(0.85, 0.85, 0.8))
reg("IW_Fill_BusTimetable", W1, TX("BusTimetable"), smooth=0.5, pv=(0.85, 0.88, 0.85))
reg("IW_Fill_BusBase", (0.48, 0.49, 0.49), smooth=0.3, metal=0.2)
reg("IW_Fill_BoothFrame", (0.46, 0.48, 0.48), smooth=0.45, metal=0.3)
reg("IW_Fill_BoothGlass", (0.05, 0.06, 0.06), smooth=0.92, transparent=0.12)          # FR-440: dark tint; the lamp made milk of 0.7 and still a veil of 0.22
# phone box: header band and everything inside it, one atlas (textures/phone_box.py, FR-440); lit parts at night only (W§8; no Light component, PLAN U2 "Brightness")
reg("IW_Fill_BoothHeader", W1, TX("PhoneHeader"), smooth=0.5, emission=[1.0, 1.0, 1.0], emissionTex=TX("PhoneHeader", "Emission"),
    night=True, pv=(0.8, 0.84, 0.82))
reg("IW_Fill_BoothLight", (0.95, 0.96, 0.95), smooth=0.5, emission=[0.85, 0.9, 0.88], night=True)
reg("IW_Fill_Smoking", W1, TX("Smoking"), smooth=0.4, pv=(0.8, 0.85, 0.9))
reg("IW_Fill_Ash", (0.25, 0.24, 0.23), smooth=0.1)
reg("IW_Fill_Clock", W1, TX("Clock"), smooth=0.7, pv=(0.92, 0.92, 0.9))
for _i in range(8):
    reg("IW_Fill_Nobori_%d" % _i, W1, TX("Nobori_%d" % _i), smooth=0.15, pv=[(0.8, 0.2, 0.2), (0.9, 0.9, 0.9), (0.95, 0.85, 0.3), (0.8, 0.2, 0.2),
                                                                             (0.44, 0.11, 0.29), (0.88, 0.94, 0.92), (0.1, 0.46, 0.32), (0.95, 0.97, 0.96)][_i])
reg("IW_Fill_NoboriBase", (0.66, 0.66, 0.64), smooth=0.4)
reg("IW_Fill_ABoard", W1, TX("ABoard"), smooth=0.35, pv=(0.85, 0.8, 0.75))
reg("IW_Fill_BoardWhite", (0.88, 0.88, 0.85), smooth=0.35)
reg("IW_Fill_RackGrey", (0.6, 0.61, 0.6), smooth=0.4, metal=0.25)
reg("IW_Fill_Cardboard", (0.72, 0.58, 0.4), smooth=0.1)
reg("IW_Fill_Produce", W1, TX("Produce"), smooth=0.45, pv=(0.6, 0.4, 0.3))
reg("IW_Fill_SaleSign_0", W1, TX("SaleSign_0"), smooth=0.3, pv=(0.85, 0.8, 0.8))
reg("IW_Fill_SaleSign_1", W1, TX("SaleSign_1"), smooth=0.3, pv=(0.8, 0.82, 0.88))
# 門灯 gate light: warm frosted glass, lit at night only (PLAN U2: entrance lamps with night_only_emission)
reg("IW_Fill_LampGlass", (0.95, 0.91, 0.8), smooth=0.7, emission=[1.0, 0.76, 0.46], night=True)
reg("IW_Fill_BarrelBlue", (0.24, 0.47, 0.74), smooth=0.45)
reg("IW_Fill_BarrelGreen", (0.33, 0.55, 0.35), smooth=0.45)
reg("IW_Fill_Pot", (0.72, 0.45, 0.3), smooth=0.2)
# streets_world: wall kinds aluminium_fence / bamboo_fence, lot use parking_pad (U2)
reg("IW_Fence_AluBars", (0.88, 0.88, 0.88), TX("AluBars"), smooth=0.5, metal=0.3, cutout=True, pv=(0.72, 0.72, 0.7))
reg("IW_Fence_AluBarsBronze", (0.62, 0.53, 0.43), TX("AluBars"), smooth=0.5, metal=0.3, cutout=True, pv=(0.42, 0.36, 0.3))
reg("IW_Fence_Bamboo", W1, TX("Bamboo"), TX("Bamboo", "Normal"), 0.2, tile=1.0, pv=(0.62, 0.55, 0.36))
reg("IW_Fence_BambooPole", (0.8, 0.72, 0.5), TX("Wood"), smooth=0.2, tile=1.0, pv=(0.6, 0.52, 0.36))
reg("IW_Lot_PadConcrete", W1, TX("PadConcrete"), TX("PadConcrete", "Normal"), 0.08, tile=3.6, pv=(0.6, 0.6, 0.58))
# U2 round 2 (review streets S2): IW_Ground_Base (leftover ground between lots and the backdrop) re-registered here over the
# streets_lib entry: own lighter, varied earth / gravel / dry-grass texture, mean albedo 0.303 (Streets_Dirt 0.370 x 0.82) ->
# 0.354 (Streets_Fill_GroundBase 0.402 x 0.88), +17 % (lead decision: brighter leftover ground for the evening walk).
reg("IW_Ground_Base", (0.88, 0.88, 0.88), TX("GroundBase"), TX("GroundBase", "Normal"), 0.05, tile=5.0, pv=(0.38, 0.36, 0.31),
    surface="Grass")

# ------------------------------------------------------------------------------------------------ LOD switch and geometry helpers
LODL = [0]


def lod():
    return LODL[0]


def sd(n):
    """Sides of a round part at the current LOD."""
    return n if LODL[0] == 0 else max(4, int(round(n * 0.5)))


def newell(pts):
    n = Vector((0.0, 0.0, 0.0))
    P = [Vector(p) for p in pts]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def ft(m, pts, mat, want, uvs=None, smooth=False):
    """Face whose normal points along `want` (reversed if needed)."""
    if newell(pts).dot(Vector(want)) < 0:
        pts = pts[::-1]
        uvs = uvs[::-1] if uvs else None
    return m.face([tuple(p) for p in pts], mat, uvs, smooth=smooth)


def obox(m, c, X, Y, size, mat, bev=0.0, mats=None, top=True, bottom=True):
    """Oriented box: centre c, local x axis X, local y axis Y (z = X x Y), size (sx, sy, sz); bev > 0 chamfers the 4 edges along
    local z and the top (+z) edges (like streets_lib.bev_box)."""
    c, X, Y = Vector(c), Vector(X).normalized(), Vector(Y)
    Y = (Y - X * Y.dot(X)).normalized()
    Z = X.cross(Y)
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    b = min(bev, hx * 0.45, hy * 0.45, hz * 0.45)

    def ring(ins, z):
        x0, x1, y0, y1 = -hx + ins, hx - ins, -hy + ins, hy - ins
        if b <= 0:
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        else:
            pts = [(x0 + b, y0), (x1 - b, y0), (x1, y0 + b), (x1, y1 - b), (x1 - b, y1), (x0 + b, y1), (x0, y1 - b), (x0, y0 + b)]
        return [c + X * x + Y * y + Z * z for x, y in pts]
    rings = [ring(0, -hz)]
    if b > 0:
        rings += [ring(0, hz - b), ring(b, hz)]
    else:
        rings += [ring(0, hz)]
    S.loft_rings(m, rings, mat, cap0=bottom, cap1=top, mats=mats)


def beam(m, p0, p1, w, h, mat, up=(0, 0, 1), bev=0.0, caps=True):
    """Box from p0 to p1 with cross-section w (sideways) x h (towards `up`); bev chamfers the 4 long edges."""
    a, b = Vector(p0), Vector(p1)
    ax = b - a
    L = ax.length
    if L < 1e-6:
        return
    ax.normalize()
    u = Vector(up)
    side = ax.cross(u)
    if side.length < 1e-6:
        side = ax.cross(Vector((1, 0, 0)))
    side.normalize()
    upv = ax.cross(side).normalized()        # side x upv = ax: rings counter-clockwise seen from p1
    # local frame: X = side, Y = up, Z = axis (the chamfered edges run along the axis)
    c = (a + b) / 2
    hx, hy, hz = w / 2, h / 2, L / 2
    bb = min(bev, hx * 0.45, hy * 0.45)
    if bb > 0:
        pts = [(-hx + bb, -hy), (hx - bb, -hy), (hx, -hy + bb), (hx, hy - bb), (hx - bb, hy), (-hx + bb, hy), (-hx, hy - bb), (-hx, -hy + bb)]
    else:
        pts = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    rings = [[c + side * x + upv * y + ax * z for x, y in pts] for z in (-hz, hz)]
    S.loft_rings(m, rings, mat, cap0=caps, cap1=caps)


def rr_ring(hx, hy, r, seg, z=0.0, cx=0.0, cy=0.0):
    """Counter-clockwise rounded rectangle (seen from +z): points and per-edge 'curved' flags."""
    r = min(r, hx * 0.99, hy * 0.99)
    pts, fl = [], []
    for k, (sx, sy, a0) in enumerate(((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180))):
        ccx, ccy = cx + sx * (hx - r), cy + sy * (hy - r)
        for i in range(seg + 1):
            a = math.radians(a0 + 90.0 * i / seg)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a), z))
            fl.append(i < seg)
    return pts, fl


def loft_auto(m, rings, mat, cap0=True, cap1=True, smooth=True, flags=None, mats=None, cap_mat=None):
    """Skin rings (lists of 3D points); orientation fixed so the sides face away from the ring centres. flags[i] = edge i is curved
    (smooth) - flat edges stay flat (no shading gradient on flat panels)."""
    rings = [[Vector(p) for p in r] for r in rings]
    c0 = sum(rings[0], Vector()) / len(rings[0])
    c1 = sum(rings[1], Vector()) / len(rings[1])
    q = [rings[0][0], rings[0][1], rings[1][1], rings[1][0]]
    qc = sum(q, Vector()) / 4
    if newell(q).dot(qc - (c0 + c1) / 2) < 0:
        rings = [r[::-1] for r in rings]
        if flags:
            flags = list(reversed(flags[:-1])) + [flags[-1]]
    n = len(rings[0])
    vs = [[m.v(p) for p in r] for r in rings]
    for k in range(len(vs) - 1):
        mt = mats[k] if mats else mat
        if mt is None:
            continue
        for i in range(n):
            j = (i + 1) % n
            sm = smooth if flags is None else (smooth and flags[i])
            m.face(None, mt, None, smooth=sm, verts=[vs[k][i], vs[k][j], vs[k + 1][j], vs[k + 1][i]])
    # caps: orientation from the loft direction
    d = (sum(rings[-1], Vector()) / n) - (sum(rings[0], Vector()) / n)
    if cap0:
        ft(m, [v.co.copy() for v in vs[0]], cap_mat or mat, -d)
    if cap1:
        ft(m, [v.co.copy() for v in vs[-1]], cap_mat or mat, d)


def extrude_x(m, prof, x0, x1, mat, smooth=False):
    """Closed (y, z) profile extruded from x0 to x1 (any winding), outward faces, end caps."""
    n = len(prof)
    area = sum(prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n))
    sg = 1 if area > 0 else -1
    A = [Vector((x0, y, z)) for y, z in prof]
    B = [Vector((x1, y, z)) for y, z in prof]
    for i in range(n):
        j = (i + 1) % n
        dy, dz = prof[j][0] - prof[i][0], prof[j][1] - prof[i][1]
        ft(m, [A[i], A[j], B[j], B[i]], mat, (0, sg * dz, -sg * dy), smooth=smooth)
    ft(m, A, mat, (-1, 0, 0))
    ft(m, B, mat, (1, 0, 0))


def extrude_y(m, prof, y0, y1, mat, smooth=False):
    """Closed (x, z) profile extruded from y0 to y1 (any winding), outward faces, end caps."""
    n = len(prof)
    area = sum(prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n))
    sg = 1 if area > 0 else -1
    A = [Vector((x, y0, z)) for x, z in prof]
    B = [Vector((x, y1, z)) for x, z in prof]
    for i in range(n):
        j = (i + 1) % n
        dx, dz = prof[j][0] - prof[i][0], prof[j][1] - prof[i][1]
        ft(m, [A[i], A[j], B[j], B[i]], mat, (sg * dz, 0, -sg * dx), smooth=smooth)
    ft(m, A, mat, (0, -1, 0))
    ft(m, B, mat, (0, 1, 0))


def sheet(m, P, nu, nv, mat, two_sided=True, uv=None, smooth=True, want=None):
    """Grid surface P(u, v) -> point for u, v in [0, 1]; UV = (u, v) unless uv(u, v) given. two_sided adds the reverse (own verts).
    want(u, v) -> preferred front normal (optional)."""
    def build(rev):
        g = [[m.v(Vector(P(i / nu, j / nv))) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu):
                vs = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
                uvs = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
                if uv:
                    uvs = [uv(*t) for t in uvs]
                if rev:
                    vs, uvs = vs[::-1], uvs[::-1]
                m.face(None, mat, uvs, smooth=smooth, verts=vs)
    flip = False
    if want is not None:
        a, b, c = Vector(P(0.5, 0.5)), Vector(P(0.6, 0.5)), Vector(P(0.5, 0.6))
        flip = (b - a).cross(c - a).dot(Vector(want)) < 0
    build(flip)
    if two_sided:
        build(not flip)


def contact_shadow(m, x0, x1, y0, y1, reach=0.18, z=0.004):
    """Transparent contact-shadow strips round a footprint (streets_kit.contact_shadow, U1)."""
    o = reach
    inner = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    outer = [(x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o)]
    for i in range(4):
        j = (i + 1) % 4
        L = math.hypot(inner[j][0] - inner[i][0], inner[j][1] - inner[i][1])
        m.face([(outer[i][0], outer[i][1], z), (outer[j][0], outer[j][1], z), (inner[j][0], inner[j][1], z), (inner[i][0], inner[i][1], z)],
               "IW_Contact_Shadow", [(0, 1), (L / 2, 1), (L / 2, 0), (0, 0)])


def ring_shadow(m, r0, r1, n=16, z=0.004, cx=0.0, cy=0.0):
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        L = r0 * (b - a)
        m.face([(cx + r1 * math.cos(a), cy + r1 * math.sin(a), z), (cx + r1 * math.cos(b), cy + r1 * math.sin(b), z),
                (cx + r0 * math.cos(b), cy + r0 * math.sin(b), z), (cx + r0 * math.cos(a), cy + r0 * math.sin(a), z)],
               "IW_Contact_Shadow", [(0, 1), (L, 1), (L, 0), (0, 0)])


def panel_uv(m, c, right, up, w, h, mat, uv=(0, 0, 1, 1), back=None, depth=0.0, edge=None):
    m.panel(c, right, up, w, h, mat, depth=depth, back_mat=back, edge_mat=edge, uv=uv)


def transform(m, fn):
    for v in m.bm.verts:
        v.co = Vector(fn(v.co.copy()))


# ------------------------------------------------------------------------------------------------ sheds, carport (back land)
def shed(W, D, H, body):
    """Steel garden storage shed (物置, RESEARCH_U2): channel base, ribbed body, two sliding doors on rails with pressed ribs and
    recessed handles, roof sloping to the back with a front drip lip and overhangs, contact shadow."""
    m = MB()
    dk = "IW_Fill_ShedDark"
    S.bev_box(m, (0, 0, 0.03), (W, D, 0.06), dk, bev=0.006)
    zb, zt = 0.06, H - 0.1
    yf = -D / 2 + 0.05                       # body front face
    S.bev_box(m, (0, (yf + D / 2 - 0.01) / 2, (zb + zt) / 2), (W - 0.02, D / 2 - 0.01 - yf, zt - zb), body, bev=0.012)
    # door rails top / bottom and the two sliding doors (rear one 18 mm behind the front one)
    obox(m, (0, yf - 0.03, zt - 0.03), (1, 0, 0), (0, 1, 0), (W - 0.02, 0.06, 0.06), body, bev=0.006)
    obox(m, (0, yf - 0.025, zb + 0.015), (1, 0, 0), (0, 1, 0), (W - 0.02, 0.05, 0.03), dk, bev=0.004)
    dw = W / 2 + 0.03
    for k, (xc, yy) in enumerate(((-W / 4 + 0.015, yf - 0.012), (W / 4 - 0.015, yf - 0.032))):
        z0, z1 = zb + 0.03, zt - 0.06
        S.bev_box(m, (xc, yy, (z0 + z1) / 2), (dw - 0.01, 0.016, z1 - z0), body, bev=0.004)
        if lod() == 0:
            for zz in (z0 + 0.25, (z0 + z1) / 2, z1 - 0.25):
                obox(m, (xc, yy - 0.011, zz), (1, 0, 0), (0, 1, 0), (dw - 0.16, 0.006, 0.035), body, bev=0.002, bottom=False)
            # recessed handle on the meeting edge + key cylinder
            # handle plate on the meeting edge: a raised escutcheon with a dark finger recess and a key cylinder
            hx = xc + (dw / 2 - 0.07) * (1 if k == 0 else -1)
            S.bev_box(m, (hx, yy - 0.012, 0.98), (0.05, 0.008, 0.24), "IW_Fill_ShedDark", bev=0.003, bottom=True)
            ft(m, [(hx - 0.016, yy - 0.0165, 0.9), (hx + 0.016, yy - 0.0165, 0.9), (hx + 0.016, yy - 0.0165, 1.02),
                   (hx - 0.016, yy - 0.0165, 1.02)], "IW_Pit_Dark", (0, -1, 0))
            m.cyl((hx, yy - 0.016, 1.06), (hx, yy - 0.02, 1.06), 0.008, 8, "IW_Prop_Chrome")
    # vertical ribs on sides and back
    if lod() == 0:
        hz = (zt - zb - 0.06)
        zc = (zb + zt) / 2
        nb = int((W - 0.2) / 0.16)
        for i in range(nb + 1):
            x = -(W - 0.2) / 2 + i * (W - 0.2) / nb
            obox(m, (x, D / 2 - 0.005, zc), (1, 0, 0), (0, 1, 0), (0.03, 0.012, hz), body, top=False, bottom=False)
        ns = max(2, int((D - 0.25) / 0.16))
        for sg in (-1, 1):
            for i in range(ns + 1):
                y = yf + 0.08 + i * (D / 2 - 0.1 - yf - 0.08) / ns
                obox(m, (sg * (W / 2 - 0.005), y, zc), (1, 0, 0), (0, 1, 0), (0.012, 0.03, hz), body, top=False, bottom=False)
    # roof: slopes to the back; front lip, back lip, overhang 30 mm sides
    yF, yB = -D / 2 - 0.06, D / 2 + 0.04
    prof = [(yF, H - 0.055), (yF, H), (yB, H - 0.05), (yB, H - 0.1), (yB - 0.015, H - 0.1), (yB - 0.015, H - 0.065),
            (yF + 0.015, H - 0.018), (yF + 0.015, H - 0.055)]
    extrude_x(m, prof, -W / 2 - 0.03, W / 2 + 0.03, body)
    contact_shadow(m, -W / 2, W / 2, -D / 2, D / 2, reach=0.2)
    return m


def carport():
    """One-side-supported aluminium carport (カーポート片側支持), 2.7 x 5.0 m: two posts with base covers on the +X side, beam
    over them, knee braces, cantilever rafters to the front frame on -X, end frames, a polycarbonate roof (transparent light tint),
    gutter with a downpipe in the rear post. Everything of the roof stays above 2.2 m (collider = posts + downpipe only)."""
    m = MB()
    A, Wd, Ln = "IW_Fill_Alu", 2.7, 5.0
    xp, ys = Wd / 2 - 0.12, (-1.75, 1.75)
    zl, zh = 2.3, 2.38                       # roof top over the beam (back, +X) and at the front frame (-X)
    for y in ys:
        S.bev_box(m, (xp, y, 0.06), (0.16, 0.16, 0.12), A, bev=0.01)
        S.bev_box(m, (xp, y, 1.18), (0.1, 0.1, 2.26), A, bev=0.008)
        if lod() == 0:
            for sg in (-1, 1):
                beam(m, (xp, y + sg * 0.05, 1.85), (xp, y + sg * 0.55, 2.2), 0.05, 0.04, A, up=(1, 0, 0))
    # beam along Y on the posts
    obox(m, (xp, 0, 2.24), (0, 1, 0), (1, 0, 0), (Ln, 0.12, 0.16), A, bev=0.01)
    zr = lambda x: zl + (zh - zl) * (xp - x) / (xp + Wd / 2)  # noqa: E731
    # front frame (鼻隠し) and end frames
    xf = -Wd / 2 + 0.03
    obox(m, (xf, 0, zr(xf) - 0.05), (0, 1, 0), (1, 0, 0), (Ln, 0.06, 0.14), A, bev=0.008)
    for y in (-Ln / 2 + 0.03, Ln / 2 - 0.03):
        beam(m, (xf, y, zr(xf) - 0.045), (xp + 0.06, y, zr(xp + 0.06) - 0.045), 0.06, 0.11, A, bev=0.006)
    # rafters
    nr = 7 if lod() == 0 else 4
    for k in range(1, nr):
        y = -Ln / 2 + Ln * k / nr
        beam(m, (xf, y, zr(xf) - 0.03), (xp, y, zr(xp) - 0.03), 0.04, 0.06, A, bev=0.005 if lod() == 0 else 0.0)
    # polycarbonate roof (both sides)
    e = 0.002
    pts = [(xf, -Ln / 2 + 0.03, zr(xf) + e), (xp + 0.06, -Ln / 2 + 0.03, zr(xp + 0.06) + e), (xp + 0.06, Ln / 2 - 0.03, zr(xp + 0.06) + e),
           (xf, Ln / 2 - 0.03, zr(xf) + e)]
    m.quad2(*pts, "IW_Fill_Polycarb", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], two_sided=True)
    # gutter (U section along Y) on the +X side and the downpipe
    xg = xp + 0.12
    gp = [(-0.05, 0.0), (0.05, 0.0), (0.05, 0.09), (0.042, 0.09), (0.042, 0.01), (-0.042, 0.01), (-0.042, 0.06), (-0.05, 0.06)]
    extrude_y(m, [(xg + x, 2.2 + z) for x, z in gp], -Ln / 2, Ln / 2, A)
    m.cyl((xg, ys[1] + 0.09, 2.2), (xg, ys[1] + 0.09, 0.08), 0.03, sd(10), A, cap1=False)
    m.cyl((xg, ys[1] + 0.09, 0.08), (xg + 0.08, ys[1] + 0.09, 0.03), 0.03, sd(10), A)
    for y in ys:
        contact_shadow(m, xp - 0.08, xp + 0.08, y - 0.08, y + 0.08, reach=0.12)
    return m


# ------------------------------------------------------------------------------------------------ house-front items
def laundry_pole(laundry=False):
    """Monohoshi stand (物干し台): two concrete-weight bases with sockets, telescopic stainless uprights with clamp collars, T heads
    with hooks, two 2.4 m poles with plastic end caps; _B: towels folded over the front pole and two shirts on hangers."""
    m = MB()
    St = "IW_Fill_Stainless"
    zp = 1.64
    for x in (-1.05, 1.05):
        S.bev_box(m, (x, 0, 0.05), (0.36, 0.3, 0.1), "IW_Kerb_Concrete", bev=0.015)
        m.cyl((x, 0, 0.1), (x, 0, 0.2), 0.035, sd(12), "IW_Fill_BenchFrame")
        m.cyl((x, 0, 0.2), (x, 0, 1.3), 0.022, sd(12), St)
        m.cyl((x, 0, 1.25), (x, 0, 1.31), 0.028, sd(12), "IW_Prop_PlasticWhite")
        m.cyl((x, 0, 1.31), (x, 0, zp - 0.03), 0.018, sd(12), St)
        beam(m, (x, -0.2, zp - 0.03), (x, 0.2, zp - 0.03), 0.03, 0.025, St)
        for y in (-0.17, 0.17):
            m.cyl((x, y, zp - 0.04), (x, y, zp + 0.035), 0.008, sd(6), St)
    for y in (-0.17, 0.17):
        m.cyl((-1.2, y, zp), (1.2, y, zp), 0.016, sd(12), St, cap1=False)
        for x0, x1 in ((-1.2, -1.24), (1.2, 1.24)):
            m.cyl((x0, y, zp), (x1, y, zp), 0.019, sd(10), "IW_Prop_PlasticWhite")
    if laundry:
        yp, r = -0.17, 0.018
        for k, (xa, w, mt, d1, d2) in enumerate(((-0.85, 0.42, "IW_Fill_TowelWhite", 0.36, 0.3), (-0.36, 0.34, "IW_Fill_TowelBlue", 0.42, 0.34),
                                                  (0.08, 0.36, "IW_Fill_TowelPink", 0.32, 0.28), (0.5, 0.5, "IW_Fill_TowelYellow", 0.5, 0.45))):
            def P(u, v, xa=xa, w=w, d1=d1, d2=d2, k=k):
                x = xa + u * w
                Lf, La = d1, math.pi * (r + 0.004)
                s = v * (d1 + La + d2)
                wob = 0.01 * math.sin(6.0 * u + k) * min(1.0, abs(s - Lf - La / 2) / 0.2)
                if s < Lf:
                    return (x, yp - r - 0.004 - 0.015 * (Lf - s) / Lf + wob, zp - (Lf - s))
                if s < Lf + La:
                    a = math.pi * (1 - (s - Lf) / La)
                    return (x, yp + (r + 0.004) * math.cos(a), zp + (r + 0.004) * math.sin(a))
                return (x, yp + r + 0.004 + 0.012 * (s - Lf - La) / d2 + wob, zp - (s - Lf - La))
            sheet(m, P, 3 if lod() else 4, 5 if lod() else 9, mt, two_sided=True)
        # shirts on hangers from the back pole
        for k, (xc, mt) in enumerate(((-0.6, "IW_Fill_ShirtGrey"), (0.6, "IW_Fill_TowelWhite"))):
            y = 0.17
            m.tube([(xc, y, zp + 0.03), (xc, y, zp - 0.06)], 0.003, 4, "IW_Prop_SteelGrey")
            m.tube([(xc - 0.2, y, zp - 0.12), (xc, y, zp - 0.06), (xc + 0.2, y, zp - 0.12), (xc - 0.2, y, zp - 0.12)], 0.004, 4,
                   "IW_Fill_PlasticPeg")
            zt = zp - 0.11
            outline = [(-0.07, 0), (-0.2, -0.03), (-0.29, -0.22), (-0.21, -0.27), (-0.17, -0.17), (-0.18, -0.66), (0.18, -0.66), (0.17, -0.17),
                       (0.21, -0.27), (0.29, -0.22), (0.2, -0.03), (0.07, 0)]
            pts = [(xc + a, y + 0.01 * math.sin(3 * a + k), zt + b) for a, b in outline]
            ft(m, pts, mt, (0, -1, 0))
            ft(m, [(p[0], p[1] + 0.004, p[2]) for p in pts], mt, (0, 1, 0))
    return m


def trash_bin(big=False):
    """Household lidded bin 45 L / 70 L: tapered rounded body with a rim, hinged domed lid with an overhang and a grip, side handles;
    the 70 L one has two wheels and an axle at the back. Colour by material swap (blue / green / grey)."""
    m = MB()
    C = "IW_Fill_BinBlue" if not big else "IW_Fill_BinGreen"
    if big:
        hx0, hy0, hx1, hy1, H = 0.22, 0.19, 0.265, 0.235, 0.78
    else:
        hx0, hy0, hx1, hy1, H = 0.18, 0.15, 0.21, 0.185, 0.58
    seg = 3 if lod() == 0 else 1
    rings, fl = [], None
    for (hx, hy, z) in ((hx0, hy0, 0.0), (hx0 + 0.006, hy0 + 0.006, 0.02), (hx1, hy1, H - 0.03), (hx1 + 0.012, hy1 + 0.012, H - 0.025),
                        (hx1 + 0.012, hy1 + 0.012, H)):
        p, fl = rr_ring(hx, hy, 0.05, seg, z)
        rings.append(p)
    loft_auto(m, rings, C, cap0=True, cap1=False, flags=fl)
    # lid: overhang, dome, grip
    lz = H
    lr = []
    for (dx, dz) in ((0.02, 0.0), (0.02, 0.025), (0.0, 0.045), (-0.04, 0.06)):
        p, fl = rr_ring(hx1 + dx, hy1 + dx, 0.06, seg, lz + dz)
        lr.append(p)
    loft_auto(m, lr, C, cap0=True, cap1=True, flags=fl)
    if lod() == 0:
        m.tube([(-0.07, -hy1 - 0.005, lz + 0.03), (-0.07, -hy1 - 0.035, lz + 0.03), (0.07, -hy1 - 0.035, lz + 0.03), (0.07, -hy1 - 0.005, lz + 0.03)],
               0.009, 6, C)
        for sg in (-1, 1):
            beam(m, (sg * (hx1 - 0.003), -0.06, H - 0.12), (sg * (hx1 - 0.003), 0.06, H - 0.12), 0.03, 0.025, C, bev=0.006)
        m.cyl((-hx1 + 0.04, hy1 + 0.02, lz + 0.01), (hx1 - 0.04, hy1 + 0.02, lz + 0.01), 0.012, 8, C)
    if big:
        for sg in (-1, 1):
            x = sg * (hx0 + 0.02)
            m.lathe((x - sg * 0.02, hy0 + 0.02, 0.07), [(0.07, 0.0), (0.072, 0.01), (0.072, 0.03), (0.07, 0.04)], sd(14), "IW_Prop_PlasticBlack",
                    axis=(sg, 0, 0), cap_top=True)
        m.cyl((-hx0 - 0.03, hy0 + 0.02, 0.07), (hx0 + 0.03, hy0 + 0.02, 0.07), 0.01, 6, "IW_Prop_SteelGrey")
    contact_shadow(m, -hx0, hx0, -hy0, hy0, reach=0.12)
    return m


def recycle_cage():
    """Folding steel-mesh garbage station (ゴミ集積ボックス), 1.5 x 0.8 x 1.0, green: square-tube frame, welded-mesh panels (cut-out),
    mesh lid on a frame with a pull handle and hinges, feet. Empty (dusk, RESEARCH_U2)."""
    m = MB()
    F, Ms = "IW_Fill_FrameGreen", "IW_Fill_MeshGreen"
    hx, hy, H = 0.73, 0.38, 0.96
    t = 0.03
    for x in (-hx, hx):
        for y in (-hy, hy):
            S.bev_box(m, (x, y, H / 2), (t, t, H), F, bev=0.004)
            m.box((x, y, 0.01), (0.07, 0.07, 0.02), "IW_Prop_PlasticBlack")
    for z in (0.06, H - 0.015):
        for y in (-hy, hy):
            beam(m, (-hx, y, z), (hx, y, z), t, t, F)
        for x in (-hx, hx):
            beam(m, (x, -hy, z), (x, hy, z), t, t, F)
    for y in (-hy, hy):
        m.quad2((-hx, y, 0.06), (hx, y, 0.06), (hx, y, H - 0.02), (-hx, y, H - 0.02), Ms, two_sided=True)
    for x in (-hx, hx):
        m.quad2((x, hy, 0.06), (x, -hy, 0.06), (x, -hy, H - 0.02), (x, hy, H - 0.02), Ms, two_sided=True)
    # lid frame + mesh, 25 mm over the box, hinged at the back
    zl = H + 0.02
    for y in (-hy - 0.02, hy + 0.01):
        beam(m, (-hx - 0.02, y, zl), (hx + 0.02, y, zl), 0.025, 0.025, F)
    for x in (-hx - 0.02, hx + 0.02):
        beam(m, (x, -hy - 0.02, zl), (x, hy + 0.01, zl), 0.025, 0.025, F)
    m.quad2((-hx - 0.02, -hy - 0.02, zl), (hx + 0.02, -hy - 0.02, zl), (hx + 0.02, hy + 0.01, zl), (-hx - 0.02, hy + 0.01, zl), Ms, two_sided=True)
    if lod() == 0:
        for x in (-0.45, 0.45):
            m.cyl((x - 0.05, hy + 0.01, zl - 0.02), (x + 0.05, hy + 0.01, zl - 0.02), 0.012, 6, "IW_Prop_SteelDark")
        m.tube([(-0.12, -hy - 0.02, zl), (-0.12, -hy - 0.06, zl - 0.02), (0.12, -hy - 0.06, zl - 0.02), (0.12, -hy - 0.02, zl)], 0.008, 6, F)
        # no bags: at dusk the cage is empty (RESEARCH_U2 section 7, bags go out on the collection morning only)
    contact_shadow(m, -hx - 0.03, hx + 0.03, -hy - 0.03, hy + 0.03, reach=0.15)
    return m


def scooter():
    """50 cc scooter (原付) on its side stand, leaning about 6 deg to the left: 10-inch wheels, leg shield, floorboard, rear cowl,
    seat, handlebar cover with headlamp and mirrors, front fender and fork, engine unit / swing arm, muffler, carrier, tail lamp.
    Body colour by swap (white / red / grey)."""
    m = MB()
    B = "IW_Fill_ScooterWhite"
    yF, yR, rw = -0.6, 0.6, 0.225
    for y in (yF, yR):
        prof = [(0.15, 0.0), (0.19, 0.004), (0.215, 0.016), (rw, 0.04), (rw, 0.07), (0.215, 0.094), (0.19, 0.106), (0.15, 0.11)]
        m.lathe((-0.055, y, rw), prof, sd(18), "IW_Prop_Rubber", axis=(1, 0, 0), cap_top=False)
        m.lathe((-0.05, y, rw), [(0.15, 0.0), (0.12, 0.02), (0.05, 0.035), (0.05, 0.075), (0.12, 0.09), (0.15, 0.1)], sd(14), "IW_Fill_Alu",
                axis=(1, 0, 0), cap_top=False)
    # front fork + fender
    for sg in (-1, 1):
        m.cyl((sg * 0.07, yF, rw), (sg * 0.06, yF + 0.07, 0.62), 0.02, sd(8), "IW_Prop_SteelGrey")
    t0, t1, Rf = math.radians(-10), math.radians(130), rw + 0.035
    nf = 7 if lod() == 0 else 3
    sheet(m, lambda u, v: ((u - 0.5) * 0.13, yF - Rf * math.cos(t0 + (t1 - t0) * v), rw + Rf * math.sin(t0 + (t1 - t0) * v)), 1, nf, B,
          two_sided=True)
    seg = 2 if lod() == 0 else 1
    # leg shield column (horizontal rings, raked)
    rings = []
    for z, hx, hy, yc in ((0.3, 0.17, 0.09, -0.42), (0.55, 0.19, 0.085, -0.47), (0.82, 0.16, 0.075, -0.52), (1.0, 0.12, 0.07, -0.55)):
        p, fl = rr_ring(hx, hy, 0.05, seg, z, 0, yc)
        rings.append(p)
    loft_auto(m, rings, B, flags=fl, cap0=False, cap1=True)
    # handlebar cover, headlamp, grips, mirrors
    S.bev_box(m, (0, -0.55, 1.05), (0.42, 0.16, 0.1), B, bev=0.03)
    m.disc((0, -0.632, 1.05), (0, -1, 0), 0.05, sd(12), "IW_Prop_PlasticWhite", depth=0.01, rim_mat="IW_Prop_Chrome")
    for sg in (-1, 1):
        m.cyl((sg * 0.21, -0.53, 1.06), (sg * 0.33, -0.53, 1.06), 0.017, sd(8), "IW_Prop_PlasticBlack")
        if lod() == 0:
            m.cyl((sg * 0.18, -0.52, 1.1), (sg * 0.24, -0.5, 1.28), 0.007, 4, "IW_Prop_Chrome")
            m.disc((sg * 0.245, -0.505, 1.3), (0, -1, 0), 0.05, 10, "IW_Prop_PlasticBlack", depth=0.015)
    # floorboard with mat
    S.bev_box(m, (0, -0.2, 0.25), (0.3, 0.44, 0.06), B, bev=0.012)
    m.box((0, -0.2, 0.2805), (0.24, 0.38, 0.001), "IW_Fill_ScooterSeat", top=True)
    # rear cowl (lofted along +Y) + seat
    rings = []
    for y, hx, z0, z1 in ((0.0, 0.15, 0.3, 0.66), (0.25, 0.17, 0.3, 0.71), (0.55, 0.16, 0.38, 0.71), (0.78, 0.1, 0.48, 0.68)):
        p, fl = rr_ring(hx, (z1 - z0) / 2, 0.06, seg, 0)
        rings.append([(q[0], y, (z0 + z1) / 2 + q[1]) for q in p])
    loft_auto(m, rings, B, flags=fl, cap0=True, cap1=True)
    rings = []
    for y, hx, z1 in ((-0.02, 0.13, 0.76), (0.3, 0.155, 0.79), (0.62, 0.13, 0.775)):
        p, fl = rr_ring(hx, 0.05, 0.045, seg, 0)
        rings.append([(q[0], y, z1 - 0.05 + q[1]) for q in p])
    loft_auto(m, rings, "IW_Fill_ScooterSeat", flags=fl)
    # engine unit / swing arm (left), muffler (right), rear fender, carrier, tail lamp
    S.bev_box(m, (-0.1, 0.42, 0.24), (0.1, 0.42, 0.18), "IW_Prop_SteelDark", bev=0.02)
    m.cyl((0.12, 0.3, 0.22), (0.12, 0.72, 0.26), 0.045, sd(10), "IW_Prop_SteelDark")
    m.cyl((0.12, 0.72, 0.26), (0.12, 0.8, 0.27), 0.02, sd(8), "IW_Prop_Chrome")
    S.bev_box(m, (0, 0.8, 0.57), (0.12, 0.04, 0.05), "IW_Fill_TailLamp", bev=0.01)
    if lod() == 0:
        m.tube([(-0.11, 0.58, 0.79), (-0.11, 0.86, 0.8), (0.11, 0.86, 0.8), (0.11, 0.58, 0.79)], 0.01, 6, "IW_Prop_SteelDark")
        for y in (0.68, 0.77):
            m.cyl((-0.11, y, 0.795), (0.11, y, 0.795), 0.007, 4, "IW_Prop_SteelDark")
    # side stand on the left
    m.cyl((-0.08, 0.05, 0.24), (-0.3, 0.1, 0.012), 0.013, sd(6), "IW_Prop_SteelDark")
    m.box((-0.3, 0.1, 0.006), (0.05, 0.04, 0.012), "IW_Prop_SteelDark")
    a = math.radians(6.0)
    ca, sa = math.cos(a), math.sin(a)
    transform(m, lambda p: (p.x * ca - p.z * sa, p.y, p.x * sa + p.z * ca))
    contact_shadow(m, -0.2, 0.12, -0.7, 0.72, reach=0.14)
    return m


def mailbox():
    """Stand mailbox (スタンドポスト) on a square post: base plate, post, box with a sloped rounded lid, a front slot with a flap,
    a lower door with seams and a key cylinder. No name plate (W§5a)."""
    m = MB()
    Mb = "IW_Fill_Mailbox"
    S.bev_box(m, (0, 0.0, 0.008), (0.2, 0.16, 0.016), "IW_Prop_SteelDark", bev=0.004)
    S.bev_box(m, (0, 0.0, 0.43), (0.055, 0.055, 0.84), Mb, bev=0.006)
    z0, z1 = 0.84, 1.14
    S.bev_box(m, (0, 0, (z0 + z1) / 2), (0.33, 0.18, z1 - z0), Mb, bev=0.012, bev_bottom=True, bottom=True, top=False)
    # lid: rounded top, a little higher at the back
    n = 6 if lod() == 0 else 3
    prof = [(-0.1 + 0.2 * i / n, z1 + 0.012 + 0.045 * math.sin(math.pi * i / n) + 0.02 * i / n) for i in range(n + 1)]
    prof += [(0.1, z1), (-0.1, z1)]
    extrude_x(m, prof, -0.172, 0.172, Mb)
    # slot + flap, door seam, key
    y = -0.091
    m.box((0, y - 0.001, 1.09), (0.24, 0.002, 0.03), "IW_Pit_Dark")
    S.bev_box(m, (0, y - 0.01, 1.112), (0.27, 0.02, 0.014), Mb, bev=0.004, bottom=True)
    if lod() == 0:
        for zz in (0.87, 1.04):
            m.box((0, y - 0.0005, zz), (0.28, 0.001, 0.003), "IW_Pit_Dark")
        for xx in (-0.14, 0.14):
            m.box((xx, y - 0.0005, 0.955), (0.003, 0.001, 0.17), "IW_Pit_Dark")
        m.cyl((0.1, y, 0.95), (0.1, y - 0.008, 0.95), 0.009, 8, "IW_Prop_Chrome")
    contact_shadow(m, -0.1, 0.1, -0.08, 0.08, reach=0.1)
    return m


def hose_reel():
    """Garden hose reel: two green A side frames on feet, a top carry bar, the drum wound with yellow-green hose (bumpy lathe), a crank on
    +X, the loose hose end with a nozzle lying on the ground."""
    m = MB()
    G, Hs = "IW_Fill_HoseGreen", "IW_Fill_HoseYellow"
    prof = [(-0.15, 0.0), (0.15, 0.0), (0.15, 0.03), (0.045, 0.44), (-0.045, 0.44), (-0.15, 0.03)]
    for x in (-0.19, 0.19):
        extrude_x(m, prof, x - 0.012, x + 0.012, G)
    m.cyl((-0.2, 0, 0.47), (0.2, 0, 0.47), 0.018, sd(10), G)
    m.cyl((-0.2, 0, 0.47), (-0.2, 0, 0.43), 0.02, 6, G)
    m.cyl((0.2, 0, 0.47), (0.2, 0, 0.43), 0.02, 6, G)
    zc = 0.26
    m.cyl((-0.18, 0, zc), (0.18, 0, zc), 0.07, sd(14), G)
    n = 13 if lod() == 0 else 6
    prof = [(0.075, 0.0)] + [(0.13 + 0.012 * abs(math.sin(math.pi * (i + 0.5) * 7 / n)), 0.01 + 0.31 * i / (n - 1)) for i in range(n)] + [(0.075, 0.33)]
    m.lathe((-0.165, 0, zc), prof, sd(16), Hs, axis=(1, 0, 0), cap_top=False)
    m.tube([(0.19, 0, zc), (0.24, 0, zc), (0.24, -0.08, zc + 0.06)], 0.01, 6, G)
    m.cyl((0.24, -0.08, zc + 0.06), (0.29, -0.08, zc + 0.06), 0.016, sd(8), G)
    pts = [(0.0, -0.13, zc - 0.03), (0.02, -0.2, 0.08), (0.06, -0.28, 0.015), (0.18, -0.33, 0.012), (0.28, -0.3, 0.012)]
    m.tube(pts, 0.011, 6, Hs)
    m.cyl((0.28, -0.3, 0.014), (0.36, -0.28, 0.016), 0.016, sd(8), "IW_Prop_Orange")
    contact_shadow(m, -0.2, 0.2, -0.15, 0.15, reach=0.1)
    return m


def crate(m, x, y, z0, mat, rot=0.0, bottles=0):
    """Plastic bottle crate 0.45 x 0.35 x 0.3: cut-out lattice sides (texture), solid rim and bottom, a 4 x 5 divider grid;
    opaque parts sample the solid rim of the texture (UV v 0.04)."""
    hx, hy, h = 0.225, 0.175, 0.3
    c, s = math.cos(rot), math.sin(rot)
    P = lambda a, b, z: (x + a * c - b * s, y + a * s + b * c, z0 + z)  # noqa: E731
    sol = [(0.5, 0.04)] * 4
    sides = (((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy)))
    for (a0, b0), (a1, b1) in sides:
        q = [P(a0, b0, 0.0), P(a1, b1, 0.0), P(a1, b1, h), P(a0, b0, h)]
        m.quad2(*q, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], two_sided=True)
    m.face([P(-hx, -hy, 0.012), P(hx, -hy, 0.012), P(hx, hy, 0.012), P(-hx, hy, 0.012)], mat, sol)
    m.face([P(-hx, hy, 0.0), P(hx, hy, 0.0), P(hx, -hy, 0.0), P(-hx, -hy, 0.0)], mat, sol)
    # rim (top band, solid)
    for (a0, b0), (a1, b1) in sides:
        ax = Vector(P(a1, b1, 0)) - Vector(P(a0, b0, 0))
        out = Vector((ax.y, -ax.x, 0)).normalized()
        q0, q1 = Vector(P(a0, b0, h)), Vector(P(a1, b1, h))
        o = out * 0.008
        ft(m, [q0 + o, q1 + o, q1 + o + Vector((0, 0, -0.02)), q0 + o + Vector((0, 0, -0.02))], mat, out, uvs=sol)
        ft(m, [q0 + o, q1 + o, q1, q0], mat, (0, 0, 1), uvs=sol)
    if lod() == 0:
        for i in range(1, 5):
            a = -hx + 2 * hx * i / 5
            m.quad2(P(a, -hy, 0.012), P(a, hy, 0.012), P(a, hy, 0.2), P(a, -hy, 0.2), mat, uvs=sol, two_sided=True)
        for j in range(1, 4):
            b = -hy + 2 * hy * j / 4
            m.quad2(P(-hx, b, 0.012), P(hx, b, 0.012), P(hx, b, 0.2), P(-hx, b, 0.2), mat, uvs=sol, two_sided=True)
    for k in range(bottles):
        i, j = k % 5, k // 5
        a, b = -hx + 2 * hx * (i + 0.5) / 5, -hy + 2 * hy * (j + 0.5) / 4
        bp = P(a, b, 0.012)
        m.lathe(bp, [(0.033, 0.0), (0.034, 0.17), (0.026, 0.2), (0.013, 0.25), (0.013, 0.28), (0.015, 0.29)], sd(8), "IW_Fill_Bottle")


def crates():
    """Stack of plastic bottle crates (yellow / red), three high plus empty bottles in the top one, slightly misaligned."""
    m = MB()
    z = 0.0
    for k, (mat, dx, dy, r) in enumerate((("IW_Fill_CrateYellow", 0.0, 0.0, 0.0), ("IW_Fill_CrateRed", 0.012, -0.008, 0.03),
                                          ("IW_Fill_CrateYellow", -0.01, 0.01, -0.04))):
        crate(m, dx, dy, z, mat, r, bottles=(7 if lod() == 0 else 4) if k == 2 else 0)
        z += 0.3
    contact_shadow(m, -0.225, 0.225, -0.175, 0.175, reach=0.12)
    return m


def tyre(m, x, y, z0, sides, rot=0.0):
    prof = [(0.21, 0.015), (0.25, 0.0), (0.29, 0.006), (0.31, 0.035), (0.312, 0.08), (0.31, 0.125), (0.29, 0.154), (0.25, 0.16),
            (0.21, 0.145), (0.2, 0.08), (0.21, 0.015)]
    if lod():
        prof = [prof[i] for i in (0, 1, 3, 5, 7, 8, 9, 10)]
    m.lathe((x, y, z0), prof, sides, "IW_Fill_TyreOld", cap_top=False, rot=rot)


def tire_stack():
    """Five old car tyres stacked (0.62 m, 0.16 m wide), a little off-centre each."""
    m = MB()
    for k in range(5):
        tyre(m, 0.012 * math.sin(2.1 * k), 0.012 * math.cos(1.7 * k), 0.16 * k, sd(14), rot=0.3 * k)
    ring_shadow(m, 0.31, 0.45, 14)
    return m


def pallet(m, x, y, z0, rot, mat):
    c, s = math.cos(rot), math.sin(rot)

    def B(cx, cy, cz, sx, sy, sz):
        obox(m, (x + cx * c - cy * s, y + cx * s + cy * c, z0 + cz), (c, s, 0), (-s, c, 0), (sx, sy, sz), mat)
    n = 7 if lod() == 0 else 3
    for i in range(n):                            # top deck boards along x
        yy = -0.5 + 1.0 * i / (n - 1)
        B(0, yy, 0.133, 1.1, 0.1 if lod() == 0 else 0.33, 0.022)
    for yy in (-0.5, 0.0, 0.5):                   # stringer boards across
        B(0, yy, 0.111, 1.1, 0.1, 0.022)
        if lod() == 0:
            for xx in (-0.5, 0.0, 0.5):
                B(xx, yy, 0.061, 0.1, 0.1, 0.078)
        else:
            B(0, yy, 0.061, 1.0, 0.1, 0.078)
    for xx in (-0.5, 0.0, 0.5):                   # bottom boards
        B(xx, 0, 0.011, 0.1, 1.1, 0.022)


def pallets():
    """Stack of four wooden pallets (1.1 x 1.1 m, 144 mm each), slightly turned against each other; the lower two weathered grey."""
    m = MB()
    for k in range(4):
        pallet(m, 0.01 * math.sin(3 * k), 0.012 * math.cos(2 * k), 0.144 * k, 0.025 * math.sin(5 * k),
               "IW_Fill_WoodGrey" if k < 2 else "IW_Fill_WoodPallet")
    contact_shadow(m, -0.55, 0.55, -0.55, 0.55, reach=0.15)
    return m


def blue_sheet():
    """Heap of stuff under a blue tarp (ブルーシート): lumpy smooth dome with a flared hem, three tie ropes over it, an old tyre and a
    concrete block as weights."""
    m = MB()
    a, b, H = 0.88, 0.58, 0.74

    def h(x, y):
        q = (abs(x) / a) ** 2.4 + (abs(y) / b) ** 2.4
        base = max(0.0, 1.0 - q) ** 0.55
        lump = 0.08 * math.sin(4.1 * x + 1.3) * math.cos(5.3 * y) + 0.05 * math.sin(7.7 * x * y + 0.4)
        return max(0.01, H * base * (1 + lump) + 0.01)
    nu, nv = (16, 12) if lod() == 0 else (8, 6)

    def P(u, v):
        x, y = (u - 0.5) * 2 * (a + 0.04), (v - 0.5) * 2 * (b + 0.04)
        return (x, y, h(x, y))
    sheet(m, P, nu, nv, "IW_Fill_Tarp", two_sided=False, want=(0, 0, 1), uv=lambda u, v: (u * 1.8, v * 1.2))
    # hem skirt down to the ground on the four sides
    for side in range(4):
        def Q(u, v, side=side):
            t = u
            if side == 0:
                x, y = (t - 0.5) * 2 * (a + 0.04), -(b + 0.04)
                d = (0, -1)
            elif side == 1:
                x, y = (a + 0.04), (t - 0.5) * 2 * (b + 0.04)
                d = (1, 0)
            elif side == 2:
                x, y = (0.5 - t) * 2 * (a + 0.04), (b + 0.04)
                d = (0, 1)
            else:
                x, y = -(a + 0.04), (0.5 - t) * 2 * (b + 0.04)
                d = (-1, 0)
            z0 = h(x, y)
            return (x + d[0] * 0.03 * v, y + d[1] * 0.03 * v, z0 * (1 - v) + 0.003 * v)
        sheet(m, Q, nu if side % 2 == 0 else nv, 1, "IW_Fill_Tarp", two_sided=False,
              want=((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))[side])
    if lod() == 0:
        for xr in (-0.5, 0.05, 0.55):
            pts = [(xr + 0.03 * math.sin(3 * t), (t - 0.5) * 2 * (b + 0.05), 0.0) for t in [i / 12 for i in range(13)]]
            pts = [(p[0], p[1], h(p[0], max(-b - 0.03, min(b + 0.03, p[1]))) + 0.008) for p in pts]
            m.tube(pts, 0.007, 5, "IW_Fill_Rope")
        tyre(m, -0.3, 0.1, h(-0.3, 0.1) - 0.05, 12, 0.0)
    S.bev_box(m, (0.85, -0.5, 0.1), (0.39, 0.19, 0.19), "IW_Kerb_Concrete", bev=0.01, rot_z=0.4)
    contact_shadow(m, -a - 0.05, a + 0.05, -b - 0.05, b + 0.05, reach=0.18)
    return m


# ------------------------------------------------------------------------------------------------ pavement / roadside furniture
def utility_box():
    """Pad-mounted transformer / telecom box (地上機器), grey-green: concrete plinth, cabinet with two front doors 3 mm proud over dark
    seams, handles, side louvres, an overhanging hipped lid, a yellow warning plate."""
    m = MB()
    U = "IW_Fill_UtilityBox"
    S.bev_box(m, (0, 0, 0.04), (1.04, 0.54, 0.08), "IW_Kerb_Concrete", bev=0.01)
    S.bev_box(m, (0, 0, 0.08 + 0.55), (0.98, 0.48, 1.1), U, bev=0.015)
    S.bev_box(m, (0, 0, 1.2), (1.02, 0.52, 0.04), U, bev=0.01, bev_bottom=True, bottom=True)
    hx, hy, z0, z1 = 0.51, 0.26, 1.22, 1.29
    r = [(-0.25, 0, z1), (0.25, 0, z1)]
    m.face([(-hx, -hy, z0), (hx, -hy, z0), r[1], r[0]], U)
    m.face([(hx, hy, z0), (-hx, hy, z0), r[0], r[1]], U)
    m.face([(hx, -hy, z0), (hx, hy, z0), r[1]], U)
    m.face([(-hx, hy, z0), (-hx, -hy, z0), r[0]], U)
    y = -0.24
    ft(m, [(-0.46, y - 0.001, 0.14), (0.46, y - 0.001, 0.14), (0.46, y - 0.001, 1.12), (-0.46, y - 0.001, 1.12)], "IW_Pit_Dark", (0, -1, 0))
    for xc in (-0.228, 0.228):
        S.bev_box(m, (xc, y - 0.004, 0.63), (0.448, 0.008, 0.97), U, bev=0.003)
        if lod() == 0:
            hxx = xc + (0.17 if xc < 0 else -0.17)
            S.bev_box(m, (hxx, y - 0.015, 0.7), (0.03, 0.02, 0.14), "IW_Prop_SteelGrey", bev=0.005, bottom=True)
    panel_uv(m, (-0.228, y - 0.0085, 0.98), (1, 0, 0), (0, 0, 1), 0.18, 0.12, "IW_Fill_Warn")
    if lod() == 0:
        for sg in (-1, 1):
            x = sg * 0.4905
            q = [(x, -0.15, 0.85), (x, 0.15, 0.85), (x, 0.15, 1.05), (x, -0.15, 1.05)]
            ft(m, q, "IW_Pit_Dark", (sg, 0, 0))
            for k in range(6):
                obox(m, (sg * 0.497, 0, 0.87 + k * 0.034), (0, 1, 0), (sg, 0, 0), (0.32, 0.012, 0.01), U)
    contact_shadow(m, -0.52, 0.52, -0.27, 0.27, reach=0.18)
    return m


def hydrant_sign():
    """消火栓 sign on a pole: concrete collar, 60 mm grey pole with a cap, a 0.4 x 0.8 board (red 消火栓 over a white 駐車禁止 panel)
    on two clamp bands, steel back."""
    m = MB()
    m.cyl((0, 0, 0), (0, 0, 0.04), 0.07, sd(10), "IW_Kerb_Concrete")
    m.cyl((0, 0, 0.0), (0, 0, 2.6), 0.03, sd(12), "IW_Prop_SteelGrey", cap1=False)
    m.lathe((0, 0, 2.6), [(0.032, 0.0), (0.032, 0.01), (0.02, 0.025), (0.001, 0.03)], sd(12), "IW_Prop_SteelGrey", cap_top=False)
    zc = 2.18
    panel_uv(m, (0, -0.046, zc), (1, 0, 0), (0, 0, 1), 0.4, 0.8, "IW_Fill_Hydrant", depth=0.012, back="IW_Sign_Back")
    for zz in (zc + 0.3, zc - 0.3):
        m.cyl((0, 0, zz - 0.02), (0, 0, zz + 0.02), 0.034, sd(12), "IW_Prop_SteelGrey")
        m.box((0, -0.035, zz), (0.06, 0.03, 0.03), "IW_Prop_SteelGrey")
    return m


def fire_ext_box():
    """Fire-extinguisher box (消火器格納箱) on a stand: base plate, square post, red box with a sloped hood, the 消火器 door face and a
    handle; a contact shadow."""
    m = MB()
    S.bev_box(m, (0, 0, 0.01), (0.26, 0.22, 0.02), "IW_Prop_SteelDark", bev=0.004)
    S.bev_box(m, (0, 0.02, 0.24), (0.05, 0.05, 0.44), "IW_Fill_FireRed", bev=0.005)
    S.bev_box(m, (0, 0, 0.45 + 0.24), (0.26, 0.2, 0.48), "IW_Fill_FireRed", bev=0.01, bev_bottom=True, bottom=True, top=False)
    # hood
    extrude_x(m, [(-0.13, 0.93), (0.11, 0.93), (0.11, 0.955), (-0.13, 1.0)], -0.14, 0.14, "IW_Fill_FireRed")
    panel_uv(m, (0, -0.1045, 0.69), (1, 0, 0), (0, 0, 1), 0.22, 0.42, "IW_Fill_FireExt", depth=0.004, back=None, edge="IW_Fill_FireRed")
    if lod() == 0:
        S.bev_box(m, (0.085, -0.115, 0.69), (0.02, 0.02, 0.08), "IW_Prop_Chrome", bev=0.004, bottom=True)
    contact_shadow(m, -0.13, 0.13, -0.11, 0.11, reach=0.1)
    return m


def bench():
    """Plaza bench: two cast end frames and a middle armrest (steel, grey), five timber seat slats and three back slats, chamfered;
    feet with base plates."""
    m = MB()
    Fr, Wd = "IW_Fill_BenchFrame", "IW_Fill_BenchWood"
    for x in (-0.8, 0.0, 0.8):
        w = 0.05
        beam(m, (x, -0.22, 0.0), (x, -0.2, 0.42), w, 0.045, Fr, up=(0, -1, 0), bev=0.006)
        beam(m, (x, 0.24, 0.0), (x, 0.17, 0.42), w, 0.045, Fr, up=(0, 1, 0), bev=0.006)
        beam(m, (x, -0.25, 0.41), (x, 0.19, 0.39), w, 0.035, Fr, bev=0.006)
        beam(m, (x, 0.17, 0.39), (x, 0.27, 0.8), w, 0.04, Fr, up=(0, 1, 0), bev=0.006)
        for y in (-0.21, 0.235):
            m.box((x, y, 0.005), (0.08, 0.09, 0.01), Fr)
        if x == 0.0:
            beam(m, (x, -0.2, 0.455), (x, -0.16, 0.62), 0.04, 0.03, Fr, bev=0.005)
            beam(m, (x, -0.17, 0.62), (x, 0.2, 0.6), 0.045, 0.03, Fr, bev=0.005)
    for i in range(5):
        y = -0.24 + i * 0.1
        S.bev_box(m, (0, y, 0.435 - 0.004 * i), (1.8, 0.075, 0.035), Wd, bev=0.008, bev_bottom=True, bottom=True)
    for k, t in enumerate((0.3, 0.55, 0.8)):
        p = Vector((0, 0.17, 0.39)).lerp(Vector((0, 0.27, 0.8)), t) + Vector((0, -0.03, 0))
        obox(m, p, (1, 0, 0), (0, 0.97, -0.24), (1.8, 0.03, 0.08), Wd, bev=0.008)
    contact_shadow(m, -0.85, 0.85, -0.25, 0.27, reach=0.14)
    return m


def bench_block():
    """Precast concrete block bench 1.8 x 0.5 x 0.45: chamfered granite-finish block on a recessed plinth (shadow gap)."""
    m = MB()
    S.bev_box(m, (0, 0, 0.03), (1.7, 0.4, 0.06), "IW_Stone_DarkGrey", bev=0.005)
    S.bev_box(m, (0, 0, 0.06 + 0.195), (1.8, 0.5, 0.39), "IW_Prop_Granite", bev=0.025, bev_bottom=True, bottom=True)
    contact_shadow(m, -0.85, 0.85, -0.2, 0.2, reach=0.18)
    return m


def steel_bollard():
    """Stainless plaza bollard 114 mm: base flange, shaft, dome cap, reflective band 2 mm proud."""
    m = MB()
    St = "IW_Fill_Stainless"
    m.lathe((0, 0, 0), [(0.1, 0.0), (0.1, 0.008), (0.085, 0.016), (0.06, 0.03), (0.057, 0.04)], sd(16), St, cap_top=False)
    m.lathe((0, 0, 0.04), [(0.057, 0.0), (0.057, 0.73), (0.05, 0.775), (0.03, 0.8), (0.001, 0.81)], sd(16), St, cap_top=False)
    m.lathe((0, 0, 0.64), [(0.059, 0.0), (0.059, 0.05)], sd(16), "IW_Prop_PlasticWhite", cap_top=False)
    ring_shadow(m, 0.1, 0.2, 12)
    return m


def bus_stop():
    """Bus stop: heavy round base, white pole with a cap, a round double-sided stop plate (本町二丁目 / バス停) facing along the road,
    a timetable box facing the pavement; a roof-less bench beside it (+X). No operator name (W§5a)."""
    m = MB()
    xp = -0.75
    m.lathe((xp, 0, 0), [(0.27, 0.0), (0.27, 0.07), (0.24, 0.11), (0.06, 0.13), (0.04, 0.14)], sd(18), "IW_Fill_BusBase", cap_top=True)
    m.cyl((xp, 0, 0.12), (xp, 0, 2.4), 0.03, sd(12), "IW_Prop_PlasticWhite", cap1=False)
    m.lathe((xp, 0, 2.4), [(0.032, 0.0), (0.02, 0.02), (0.001, 0.025)], sd(12), "IW_Prop_PlasticWhite", cap_top=False)
    zc = 2.1
    for sg in (-1, 1):
        m.disc((xp + sg * 0.02, 0, zc), (sg, 0, 0), 0.23, sd(24), "IW_Fill_BusSign", up=(0, 0, 1))
    m.cyl((xp - 0.019, 0, zc), (xp + 0.019, 0, zc), 0.232, sd(24), "IW_Prop_PlasticWhite", cap0=False, cap1=False)
    for zz in (zc - 0.27, ):
        m.cyl((xp, 0, zz - 0.02), (xp, 0, zz + 0.02), 0.034, sd(10), "IW_Prop_SteelGrey")
    # timetable box
    S.bev_box(m, (xp, -0.06, 1.5), (0.34, 0.06, 0.52), "IW_Prop_PlasticWhite", bev=0.01, bev_bottom=True, bottom=True)
    panel_uv(m, (xp, -0.0905, 1.5), (1, 0, 0), (0, 0, 1), 0.3, 0.48, "IW_Fill_BusTimetable")
    m.quad2((xp - 0.15, -0.093, 1.26), (xp + 0.15, -0.093, 1.26), (xp + 0.15, -0.093, 1.74), (xp - 0.15, -0.093, 1.74), "IW_Fill_BoothGlass")
    # bench beside it (1.2 m, four legs, three slats)
    xb = 0.35
    for x in (xb - 0.52, xb + 0.52):
        for y in (-0.12, 0.12):
            S.bev_box(m, (x, y, 0.2), (0.04, 0.04, 0.4), "IW_Fill_BenchFrame", bev=0.004)
        beam(m, (x, -0.17, 0.4), (x, 0.17, 0.4), 0.04, 0.03, "IW_Fill_BenchFrame")
    for i in range(3):
        S.bev_box(m, (xb, -0.12 + i * 0.12, 0.432), (1.2, 0.1, 0.03), "IW_Fill_BenchWood", bev=0.006, bev_bottom=True, bottom=True)
    ring_shadow(m, 0.27, 0.4, 14, cx=xp)
    contact_shadow(m, xb - 0.56, xb + 0.56, -0.16, 0.16, reach=0.12)
    return m


def card_phone(m, o, tilt=0.21):
    """Green card telephone (FR-440) on the wall behind it: o = middle of its foot at the wall; it looks to -Y. A body with a sloping face, twelve keys, card slot
    with a lip, tray for the coins, grey handset on its two hooks at the left, a steel cord that hangs over the edge of the shelf. Materials "P:<paint>" and
    "C:<cell>" are places in the atlas of textures/phone_box.py (atlas_uvs)."""
    ox, oy, oz = o
    W, H, D = 0.30, 0.36, 0.17                                                        # width, height, depth at the foot
    ct, st = math.cos(tilt), math.sin(tilt)
    F0 = Vector((ox - W / 2, oy - D, oz + 0.025))                                     # lower left corner of the sloping face
    X, U, Nn = Vector((1, 0, 0)), Vector((0, st, ct)), Vector((0, -ct, st))
    P = lambda x, u, n=0.0: F0 + X * x + U * u + Nn * n  # noqa: E731                 face frame, metres: right, up the slope, out of it
    L = 0.335                                                                         # length of the slope
    top = P(0, L)
    extrude_x(m, [(oy, oz), (oy - D + 0.012, oz), (oy - D, oz + 0.025), (top.y, top.z), (top.y + 0.02, top.z + 0.018), (oy, top.z + 0.022)], ox - W / 2, ox + W / 2, "P:green")
    fx, fw, fh = 0.093, 0.195, 0.32                                                   # the printed face right of the handset
    def cell(x0, y0, x1, y1, n, mat="C:face"):                                        # part of the face picture (mm, y down), n metres above it
        u0, v0, u1, v1 = PB.uv("face", (x0 / 195, y0 / 320, x1 / 195, y1 / 320))
        pts = [P(fx + x / 1000, 0.007 + fh - y / 1000, n) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
        m.face(pts, mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        return pts
    def key(x0, y0, x1, y1, h, side, ins=0.0012):                                     # box on the face with its own piece of the picture on top
        t = cell(x0 + ins * 1000, y0 + ins * 1000, x1 - ins * 1000, y1 - ins * 1000, h)
        b = [P(fx + x / 1000, 0.007 + fh - y / 1000, 0.0) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
        for i in range(4):
            j = (i + 1) % 4
            m.face([b[i], b[j], t[j], t[i]], side)
    cell(0, 0, 195, 320, 0.0015)
    for x, y, w, h in PB.KEYS:
        key(x, y, x + w, y + h, 0.007, "P:back")
    key(122, 186, 187, 212, 0.006, "P:red")
    key(122, 156, 187, 180, 0.005, "P:back")
    for y0, y1 in ((66, 71), (77, 82)):                                            # lips of the card slot
        b = [P(fx + x / 1000, 0.007 + fh - y / 1000, n) for x, y, n in ((125, y1, .0015), (184, y1, .0015), (184, y0, .0015), (125, y0, .0015))]
        k = 0 if y0 == 66 else 3
        r = [b[0].lerp(b[3], 0.75 if k == 0 else 0.25) + Nn * 0.008, b[1].lerp(b[2], 0.75 if k == 0 else 0.25) + Nn * 0.008]
        ft(m, [b[0], b[1], r[1], r[0]], "P:steel", Nn - U)
        ft(m, [r[0], r[1], b[2], b[3]], "P:steel", Nn + U)
    a, b_ = P(fx + .124, 0.007 + fh - .300), P(fx + .185, 0.007 + fh - .300)       # tray for the coins
    for p0, p1 in ((a, b_),):
        ft(m, [p0, p1, p1 + Nn * .016, p0 + Nn * .016], "P:green", -U)
        ft(m, [p0 + U * .004, p1 + U * .004, p1 + Nn * .016 + U * .004, p0 + Nn * .016 + U * .004], "P:deep", U)
        ft(m, [p0 + Nn * .016, p1 + Nn * .016, p1 + Nn * .016 + U * .004, p0 + Nn * .016 + U * .004], "P:steel", Nn)
    # trough and hooks at the left, handset on them
    ft(m, [P(.008, .012, .0015), P(.084, .012, .0015), P(.084, .325, .0015), P(.008, .325, .0015)], "P:deep", Nn)
    hx = 0.046
    for u in (.118, .238):
        beam(m, P(hx - .024, u, .012), P(hx + .024, u, .012), .012, .02, "P:black", up=Nn)
    prof = [(.052, .040, .017, .012), (.078, .052, .016, .012), (.125, .058, .015, .011), (.215, .058, .015, .011), (.262, .052, .016, .012), (.288, .040, .017, .012)]
    rings = []
    for u, n, a, b in prof:
        rings.append([P(hx + a * math.cos(t), u, n + b * math.sin(t)) for t in [2 * math.pi * i / 10 for i in range(10)]])
    loft_auto(m, rings, "P:hand")
    for u in (.056, .284):
        m.cyl(P(hx, u, .012), P(hx, u, .050), .029, 12, "P:hand", r1=.024, cap0=False, cap1=True)
    # armoured cord: out of the mouthpiece, over the edge of the shelf, back into the foot of the body
    a = P(hx, .030, .032)
    K = [a, a + Vector((-.004, -.018, -.045)), Vector((ox - .115, oy - D - .075, oz - .06)), Vector((ox - .085, oy - D - .082, oz - .19)), Vector((ox - .030, oy - D - .080, oz - .235)),
         Vector((ox + .020, oy - D - .082, oz - .175)), Vector((ox + .034, oy - D - .070, oz - .03)), Vector((ox + .036, oy - D - .030, oz + .018)), Vector((ox + .036, oy - D + .010, oz + .022))]
    pts = []
    for i in range(len(K) - 1):                                                   # Catmull-Rom through them
        p0, p1, p2, p3 = K[max(i - 1, 0)], K[i], K[i + 1], K[min(i + 2, len(K) - 1)]
        for t in (0, 0.5):
            pts.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    m.tube(pts + [K[-1]], 0.0052, 5, "P:steel")


def atlas_uvs(m, mat):
    """Faces painted "P:<paint>" get the middle of that paint in the atlas, "C:<cell>" keep the UVs they have; both wear `mat` afterwards."""
    names = list(m.mats)
    i = m.mi(mat)
    for f in m.bm.faces:
        n = names[f.material_index]
        if n[:2] == "P:":
            for l in f.loops:
                l[m.uv].uv = PB.paint_uv(n[2:])
        if n[:2] in ("P:", "C:"):
            f.material_index = i
    keep = [n for n in m.mats if n[:2] not in ("P:", "C:")]
    order = {m.mats.index(n): k for k, n in enumerate(keep)}
    for f in m.bm.faces:
        f.material_index = order[f.material_index]
    m.mats[:] = keep


def phone_booth():
    """Public phone box (公衆電話): plinth, four aluminium corner posts, glass on all sides, kick panels, a folding door in front with a handle bar, the header
    band 公衆電話 on four faces, a roof cap, a ceiling light. Inside (FR-440): a steel board with the green card telephone, a shelf, telephone books on a second one,
    how-to card, plates and stickers, a dirty floor, dead insects in the lamp cover: everything out of one atlas. The telephone hangs right of the middle, so
    that the door's stile does not stand in front of it."""
    m = MB()
    Fr, Gl, At = "IW_Fill_BoothFrame", "IW_Fill_BoothGlass", "IW_Fill_BoothHeader"
    h = 0.45
    S.bev_box(m, (0, 0, 0.03), (0.92, 0.92, 0.06), "IW_Kerb_Concrete", bev=0.01)
    for x in (-h + 0.025, h - 0.025):
        for y in (-h + 0.025, h - 0.025):
            S.bev_box(m, (x, y, 0.06 + 0.945), (0.05, 0.05, 1.89), Fr, bev=0.006)
    zg0, zg1 = 0.36, 1.92

    def pic(c, right, up, w, hh, cell, box=None):
        m.panel(c, right, up, w, hh, "C:" + cell, uv=PB.uv(cell, box))
    for k in range(4):
        a = math.pi / 2 * k
        c, s = math.cos(a), math.sin(a)
        R = lambda x, y, z: (x * c - y * s, x * s + y * c, z)  # noqa: E731
        yy = -h + 0.025
        # kick panel (with its dirty inside) + glass + rails
        obox(m, R(0, yy, 0.21), (c, s, 0), (-s, c, 0), (0.84, 0.02, 0.3), Fr)
        pic(R(0, yy + 0.0115, 0.21), (-c, -s, 0), (0, 0, 1), 0.8, 0.29, "kick")
        m.quad2(R(-0.4, yy, zg0), R(0.4, yy, zg0), R(0.4, yy, zg1), R(-0.4, yy, zg1), Gl, two_sided=True)
        obox(m, R(0, yy, zg0), (c, s, 0), (-s, c, 0), (0.84, 0.03, 0.03), Fr)
        if k == 0:
            obox(m, R(0, yy, 1.14), (c, s, 0), (-s, c, 0), (0.025, 0.03, 1.56), Fr)          # door meeting stiles
            obox(m, R(-0.06, yy - 0.03, 1.1), (c, s, 0), (-s, c, 0), (0.02, 0.02, 0.5), "IW_Prop_Chrome")
    S.bev_box(m, (0, 0, 2.035), (0.9, 0.9, 0.17), Fr, bev=0.01, top=False)
    for k in range(4):
        a = math.pi / 2 * k
        c, s = math.cos(a), math.sin(a)
        pic((0.4535 * s, -0.4535 * c, 2.035), (c, s, 0), (0, 0, 1), 0.8, 0.13, "header")
    S.bev_box(m, (0, 0, 2.14), (0.95, 0.95, 0.04), Fr, bev=0.01, bev_bottom=True, bottom=True)
    ft(m, [(-0.3, -0.3, 1.945), (-0.3, 0.3, 1.945), (0.3, 0.3, 1.945), (0.3, -0.3, 1.945)], "IW_Fill_BoothLight", (0, 0, -1))      # the baked lamp stands under this
    ft(m, [(-0.42, -0.42, 1.952), (-0.42, 0.42, 1.952), (0.42, 0.42, 1.952), (0.42, -0.42, 1.952)], Fr, (0, 0, -1))
    # inside: lamp cover, floor, board with telephone, shelf, books, papers
    pic((0, 0, 1.941), (1, 0, 0), (0, -1, 0), 0.6, 0.6, "lamp")
    pic((0, 0, 0.0615), (1, 0, 0), (0, 1, 0), 0.8, 0.8, "floor")
    yb, zs, px = 0.385, 0.88, 0.19
    S.bev_box(m, (0.04, yb + 0.012, 1.16), (0.68, 0.02, 0.86), "P:board", bev=0.004, bottom=True)
    # its front in pieces, so the lamp fades over it (booth_light)
    for i in range(4):
        for j in range(4):
            x0, x1, z0, z1 = -0.296 + 0.168 * i, -0.128 + 0.168 * i, 0.892 + 0.174 * j, 1.066 + 0.174 * j
            m.face([(x0, yb + 0.0008, z0), (x1, yb + 0.0008, z0), (x1, yb + 0.0008, z1), (x0, yb + 0.0008, z1)], "P:board")
    S.bev_box(m, (0.04, yb - 0.115, zs - 0.0125), (0.68, 0.23, 0.025), "P:shelf", bev=0.004, bottom=True)
    card_phone(m, (px, yb, zs))
    pic((px, yb - 0.001, 1.39), (1, 0, 0), (0, 0, 1), 0.2, 0.06, "place")
    pic((-0.165, yb - 0.001, 1.34), (1, 0, 0), (0, 0, 1), 0.15, 0.21, "card")
    pic((-0.165, yb - 0.001, 1.165), (1, 0, 0), (0, 0, 1), 0.09, 0.064, "sticker")
    # shelf for the books: two thick ones lie on each other, a little askew, a thin one on top
    S.bev_box(m, (-0.03, yb - 0.10, 0.56), (0.54, 0.2, 0.02), "P:shelf", bev=0.004, bottom=True)
    z = 0.571
    for i, (th, dx, rot) in enumerate(((0.046, -0.13, 0.05), (0.042, -0.12, -0.09), (0.012, -0.10, 0.16))):
        co, si = math.cos(rot), math.sin(rot)
        Q = lambda x, y, zz: Vector((dx + x * co - y * si, yb - 0.115 + x * si + y * co, zz))  # noqa: E731,B023
        w, d = (0.105, 0.085) if i < 2 else (0.09, 0.07)
        u0, v0, u1, v1 = PB.uv("spine%d" % i)
        m.face([Q(-w, -d, z), Q(w, -d, z), Q(w, -d, z + th), Q(-w, -d, z + th)], "C:spine", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        u0, v0, u1, v1 = PB.uv("pages")
        for pts in ([Q(w, -d, z), Q(w, d, z), Q(w, d, z + th), Q(w, -d, z + th)], [Q(-w, d, z), Q(-w, -d, z), Q(-w, -d, z + th), Q(-w, d, z + th)]):
            m.face(pts, "C:pages", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        lift = 0.012 if i == 1 else 0.0                                                  # a dog-eared corner
        u0, v0, u1, v1 = PB.uv("cover")
        if i == 1:
            m.face([Q(-w, -d, z + th), Q(w, -d, z + th + lift), Q(w, d, z + th), Q(-w, d, z + th)], "C:cover", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        else:
            m.face([Q(-w, -d, z + th), Q(w, -d, z + th), Q(w, d, z + th), Q(-w, d, z + th)], "P:paper" if i else "C:cover", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        z += th + 0.001
    pic((-0.27, -h + 0.0225, 1.62), (1, 0, 0), (0, 0, 1), 0.09, 0.06, "nobill")           # on the door
    atlas_uvs(m, At)
    contact_shadow(m, -0.46, 0.46, -0.46, 0.46, reach=0.15)
    return m


def booth_light(ob):
    """The lamp of the box in its vertex colours (R of streets_ao, read by Iwatsuki/Prop). Kit pieces stand in the light of one probe, which shines on the inside
    and the outside alike; here what the ceiling panel reaches is bright, what lies under a shelf is dim and what looks away from the box is dark, so the posts
    stand as bars in front of a lit room."""
    import streets_ao
    from mathutils.bvhtree import BVHTree
    streets_ao.bake(ob)
    me = ob.data
    if me.color_attributes.get("Col") is None:
        return
    at = me.color_attributes["Col"].data
    clear = {i for i, mt in enumerate(me.materials) if mt and mt.name.split(".")[0] in ("IW_Fill_BoothGlass", "IW_Contact_Shadow", "IW_Fill_BoothLight")}
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons if p.material_index not in clear])
    lamps = [Vector((x, y, 1.93)) for x in (-0.2, 0.2) for y in (-0.2, 0.2)]
    for p in me.polygons:
        if p.material_index in clear:
            continue
        n, c = p.normal, p.center
        inside = max(abs(c.x), abs(c.y)) < 0.447 and 0.05 < c.z < 1.96 and (n.x * c.x + n.y * c.y < 0.02 or max(abs(c.x), abs(c.y)) < 0.4)
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            o = v + (c - v) * 0.06 + n * 0.003
            e = 0.0
            for q in lamps if inside else ():
                d = q - o
                r = d.length
                if n.dot(d) > 0 and tree.ray_cast(o, d / r, r - 0.02)[0] is None:
                    e += n.dot(d) / r / (0.35 + r * r) / 4
            r, g, b, a = at[li].color_srgb
            k = min(1.0, 0.52 + 1.35 * e) if inside else 0.5
            at[li].color_srgb = (r * k, g, b, a)


def smoking_stand():
    """Ash-tray stand (灰皿スタンド): weighted base, stainless column, dished top with a dark sand pan, and a small 喫煙所 plate on a
    stalk."""
    m = MB()
    St = "IW_Fill_Stainless"
    m.lathe((0, 0, 0), [(0.18, 0.0), (0.18, 0.02), (0.16, 0.035), (0.13, 0.04)], sd(18), "IW_Prop_SteelDark", cap_top=False)
    m.lathe((0, 0, 0.04), [(0.13, 0.0), (0.13, 0.66), (0.15, 0.69), (0.155, 0.71), (0.14, 0.715), (0.1, 0.7), (0.095, 0.69)], sd(18), St,
            cap_top=False)
    m.disc((0, 0, 0.73), (0, 0, 1), 0.095, sd(16), "IW_Fill_Ash")
    m.cyl((0.0, 0.14, 0.5), (0.0, 0.14, 0.93), 0.012, 6, St)
    beam(m, (0, 0.128, 0.55), (0, 0.142, 0.55), 0.05, 0.03, St)
    S.bev_box(m, (0, 0.14, 0.93), (0.29, 0.01, 0.15), "IW_Prop_PlasticWhite", bev=0.003, bottom=True)
    panel_uv(m, (0, 0.14 - 0.0055, 0.93), (1, 0, 0), (0, 0, 1), 0.28, 0.14, "IW_Fill_Smoking")
    panel_uv(m, (0, 0.14 + 0.0055, 0.93), (-1, 0, 0), (0, 0, 1), 0.28, 0.14, "IW_Fill_Smoking")
    ring_shadow(m, 0.18, 0.3, 14)
    return m


def pole_clock():
    """Plaza clock on a pole: square plinth, tapering pole with collars, a double-faced round clock head (hands at 6:40) with bezels,
    finial."""
    m = MB()
    St = "IW_Fill_Stainless"
    S.bev_box(m, (0, 0, 0.06), (0.3, 0.3, 0.12), "IW_Prop_Granite", bev=0.012)
    m.cyl((0, 0, 0.12), (0, 0, 2.95), 0.055, sd(14), "IW_Fill_BenchFrame", r1=0.045, cap1=False)
    for z in (0.14, 2.9):
        m.cyl((0, 0, z - 0.025), (0, 0, z + 0.025), 0.062, sd(14), "IW_Fill_BenchFrame")
    zc, R = 3.2, 0.27
    m.cyl((0, -0.06, zc), (0, 0.06, zc), R, sd(28), "IW_Fill_BenchFrame", cap0=False, cap1=False)
    for sg in (-1, 1):
        m.lathe((0, sg * 0.06, zc), [(R, 0.0), (R + 0.005, 0.008), (R - 0.02, 0.018), (R - 0.025, 0.012)], sd(28), St, axis=(0, sg, 0),
                cap_top=False)
        m.disc((0, sg * 0.068, zc), (0, sg, 0), R - 0.024, sd(28), "IW_Fill_Clock", up=(0, 0, 1))
    m.cyl((0, 0, 2.95), (0, 0, zc - R + 0.005), 0.04, sd(10), "IW_Fill_BenchFrame")
    m.lathe((0, 0, zc + R - 0.01), [(0.03, 0.0), (0.03, 0.02), (0.012, 0.035), (0.02, 0.045), (0.001, 0.06)], sd(10), St, cap_top=False)
    contact_shadow(m, -0.15, 0.15, -0.15, 0.15, reach=0.12)
    return m


def nobori(flag=0, cross=False):
    """Shop flag (のぼり): water-weight base (or a steel cross foot), 25 mm pole, top arm, the 0.45 x 1.8 m flag hanging from the arm
    with a gentle wave (front and back faces; text from flags 0-3 by material swap)."""
    m = MB()
    if cross:
        for a in (0.0, math.pi / 2):
            beam(m, (-0.2 * math.cos(a), -0.2 * math.sin(a), 0.02), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.02), 0.035, 0.04,
                 "IW_Prop_SteelGrey", bev=0.004)
        for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi):
            m.box((0.2 * math.cos(a), 0.2 * math.sin(a), 0.006), (0.05, 0.05, 0.012), "IW_Prop_PlasticBlack")
        m.cyl((0, 0, 0.04), (0, 0, 0.16), 0.022, sd(10), "IW_Prop_SteelGrey")
    else:
        p, fl = rr_ring(0.19, 0.17, 0.05, 2 if lod() == 0 else 1, 0.0)
        p2, _ = rr_ring(0.18, 0.16, 0.05, 2 if lod() == 0 else 1, 0.15)
        p3, _ = rr_ring(0.1, 0.08, 0.04, 2 if lod() == 0 else 1, 0.17)
        loft_auto(m, [p, p2, p3], "IW_Fill_NoboriBase", flags=fl, cap0=False)
        m.cyl((0, 0, 0.17), (0, 0, 0.22), 0.025, sd(10), "IW_Fill_NoboriBase")
    m.cyl((0, 0, 0.12), (0, 0, 2.6), 0.0125, sd(8), "IW_Prop_PlasticWhite")
    m.cyl((0, 0, 2.55), (0.46, 0, 2.55), 0.007, sd(6), "IW_Prop_PlasticWhite")
    mat = "IW_Fill_Nobori_%d" % flag
    x0, x1, zt, zb = 0.02, 0.46, 2.54, 0.74

    def P(u, v):
        x = x0 + (x1 - x0) * u
        z = zb + (zt - zb) * v
        y = 0.025 * math.sin(2 * math.pi * (0.8 * u + 0.35 * v) + 0.6) * u + 0.01 * math.sin(5 * v) * u
        return (x, y, z)
    sheet(m, P, 3 if lod() == 0 else 2, 8 if lod() == 0 else 4, mat, two_sided=True, want=(0, -1, 0))
    if lod() == 0:
        for v in (0.2, 0.5, 0.8):
            z = zb + (zt - zb) * v
            m.cyl((0, 0, z - 0.012), (0, 0, z + 0.012), 0.016, 6, "IW_Prop_PlasticWhite")
    return m


def a_board():
    """Shop A-frame stand sign: two framed boards hinged at the top (front face texture both boards), a hinge rod and a stay chain."""
    m = MB()
    Fr = "IW_Fill_BenchWood"
    H, w, yb = 0.88, 0.46, 0.17
    for sg in (-1, 1):
        top, bot = Vector((0, sg * 0.015, H)), Vector((0, sg * yb, 0.0))
        up = (top - bot).normalized()
        nrm = Vector((0, sg, 0)) - up * up.dot(Vector((0, sg, 0)))
        nrm.normalize()
        for x in (-w / 2, w / 2):
            beam(m, bot + Vector((x, 0, 0)), top + Vector((x, 0, 0)), 0.03, 0.025, Fr, up=tuple(nrm), bev=0.004)
        for t in (0.12, 0.98):
            p = bot.lerp(top, t)
            beam(m, p + Vector((-w / 2 - 0.015, 0, 0)), p + Vector((w / 2 + 0.015, 0, 0)), 0.03, 0.025, Fr, up=tuple(nrm), bev=0.004)
        c = bot.lerp(top, 0.55)
        L = (top - bot).length
        right = Vector((-sg, 0, 0))
        m.panel(tuple(c + nrm * 0.006), tuple(right), tuple(up), w - 0.02, L * 0.82, "IW_Fill_ABoard")
        m.panel(tuple(c + nrm * 0.001), tuple(-right), tuple(up), w - 0.02, L * 0.82, "IW_Fill_BoardWhite")     # inner face, 5 mm behind
    m.cyl((-w / 2 - 0.02, 0, H), (w / 2 + 0.02, 0, H), 0.008, 6, "IW_Prop_SteelGrey")
    if lod() == 0:
        m.tube([(0.0, -0.11, 0.3), (0.0, 0.0, 0.26), (0.0, 0.11, 0.3)], 0.004, 4, "IW_Prop_SteelGrey")
    contact_shadow(m, -0.25, 0.25, -0.19, 0.19, reach=0.1)
    return m


def shop_rack():
    """Outside goods rack (店頭ラック): light steel frame with three stepped, forward-sloping shelves, cardboard boxes of produce
    (tomatoes, cucumbers, eggplants, peaches) with price cards, a potted plant on top."""
    m = MB()
    R = "IW_Fill_RackGrey"
    for x in (-0.58, 0.58):
        for y, h in ((-0.2, 0.5), (0.2, 1.05)):
            S.bev_box(m, (x, y, h / 2), (0.03, 0.03, h), R, bev=0.004)
        beam(m, (x, -0.2, 0.5), (x, 0.2, 1.05), 0.03, 0.02, R)
        if lod() == 0:
            beam(m, (x, -0.2, 0.08), (x, 0.2, 0.08), 0.025, 0.02, R)
    tiers = ((-0.12, 0.45), (0.05, 0.7), (0.17, 0.95))
    quad = [(0.0, 0.5), (0.5, 0.5), (0.0, 0.0), (0.5, 0.0)]
    k = 0
    for ty, tz in tiers:
        a = math.radians(-12)
        X, Y = Vector((1, 0, 0)), Vector((0, math.cos(a), math.sin(a)))
        Z = X.cross(Y)
        obox(m, (0, ty, tz), X, Y, (1.18, 0.2, 0.02), R)
        for i in range(3):
            if tz > 0.9 and i == 2:
                continue
            c = Vector((-0.39 + 0.39 * i, ty, tz)) + Z * 0.06
            obox(m, c, X, Y, (0.36, 0.19, 0.1), "IW_Fill_Cardboard", top=False)
            u0, v0 = quad[k % 4]
            top_c = c + Z * 0.046
            m.panel(tuple(top_c), (1, 0, 0), tuple(Y), 0.34, 0.17, "IW_Fill_Produce", uv=(u0, v0, u0 + 0.5, v0 + 0.5))
            if lod() == 0:
                m.panel(tuple(c - Y * 0.096 + Z * 0.01), (1, 0, 0), tuple(Z), 0.08, 0.05, "IW_Fill_BoardWhite")
            k += 1
    # potted plants on the top tier (right)
    if lod() == 0:
        import streets_small                                    # P4: was a green ball on a pot
        streets_small.pots(m, (0.36, 0.18, 0.985), "rack")
    contact_shadow(m, -0.6, 0.6, -0.22, 0.22, reach=0.12)
    return m


def wheel_stop():
    """Concrete wheel stop (車止め) 1.6 m: chamfered trapezoid section, two anchor pins in recesses, two yellow reflective strips."""
    m = MB()
    prof = [(-0.075, 0.0), (0.075, 0.0), (0.075, 0.03), (0.05, 0.115), (0.04, 0.12), (-0.04, 0.12), (-0.05, 0.115), (-0.075, 0.03)]
    x0, x1 = -0.8, 0.8
    body = [[(x0 + 0.02, y, z) for y, z in prof], [(x1 - 0.02, y, z) for y, z in prof]]
    loft_auto(m, body, "IW_Kerb_Concrete", cap0=False, cap1=False, smooth=False)
    for xe, sg in ((x0, -1), (x1, 1)):
        a = [Vector((xe - sg * 0.02, y, z)) for y, z in prof]
        b = [Vector((xe, y * 0.8, z * 0.82)) for y, z in prof]
        for i in range(len(prof)):
            j = (i + 1) % len(prof)
            mid = (a[i] + a[j] + b[i] + b[j]) / 4
            ft(m, [a[i], a[j], b[j], b[i]], "IW_Kerb_Concrete", (sg * 0.5, mid.y, mid.z - 0.06))
        ft(m, b, "IW_Kerb_Concrete", (sg, 0, 0))
    for x in (-0.5, 0.5):
        m.disc((x, 0, 0.1205), (0, 0, 1), 0.025, sd(10), "IW_Pit_Dark")
        m.cyl((x, 0, 0.1), (x, 0, 0.123), 0.012, sd(8), "IW_Prop_SteelGrey")
    if lod() == 0:
        for x in (-0.25, 0.25):
            n = Vector((0, -0.085, 0.025)).normalized()
            p0, p1 = Vector((0, -0.075, 0.03)), Vector((0, -0.05, 0.115))
            q = [Vector((x - 0.12, 0, 0)) + p0 + n * 0.001, Vector((x + 0.12, 0, 0)) + p0 + n * 0.001,
                 Vector((x + 0.12, 0, 0)) + p1 + n * 0.001, Vector((x - 0.12, 0, 0)) + p1 + n * 0.001]
            ft(m, q, "IW_Prop_Yellow", n)
    contact_shadow(m, -0.8, 0.8, -0.075, 0.075, reach=0.08)
    return m


def sale_sign(text=0):
    """売地 / 管理地 board (no phone number, W§5a): two galvanised square posts with caps, a 1.2 x 0.9 board with an edge frame and a
    steel back, U-bolt brackets."""
    m = MB()
    for x in (-0.5, 0.5):
        S.bev_box(m, (x, 0.03, 0.8), (0.05, 0.05, 1.6), "IW_Steel_Galv", bev=0.005)
        m.box((x, 0.03, 1.605), (0.056, 0.056, 0.01), "IW_Prop_PlasticBlack")
        for z in (0.82, 1.42):
            m.box((x, 0.0, z), (0.07, 0.012, 0.04), "IW_Prop_SteelGrey")
    panel_uv(m, (0, -0.014, 1.12), (1, 0, 0), (0, 0, 1), 1.2, 0.9, "IW_Fill_SaleSign_%d" % text, depth=0.012, back="IW_Sign_Back",
             edge="IW_Prop_SteelGrey")
    return m


def rope_fence():
    """Rope fence section 3 m: three striped posts (yellow-black) on rubber bases with ring tops, yellow-black rope sagging between them."""
    m = MB()
    for x in (-1.5, 0.0, 1.5):
        m.lathe((x, 0, 0), [(0.13, 0.0), (0.13, 0.02), (0.1, 0.05), (0.04, 0.07)], sd(10), "IW_Prop_PlasticBlack", cap_top=True)
        m.cyl((x, 0, 0.05), (x, 0, 0.66), 0.03, sd(10), "IW_Stripe_YB")
        m.lathe((x, 0, 0.66), [(0.032, 0.0), (0.032, 0.02), (0.02, 0.035), (0.001, 0.04)], sd(10), "IW_Prop_PlasticBlack", cap_top=False)
        m.lathe((x, 0, 0.62), [(0.036, 0.0), (0.036, 0.02)], sd(10), "IW_Prop_PlasticBlack", cap_top=False)
    for xa, xb in ((-1.5, 0.0), (0.0, 1.5)):
        n = 8 if lod() == 0 else 4
        pts = [(xa + (xb - xa) * t / n, 0.0, 0.63 - 0.1 * 4 * (t / n) * (1 - t / n)) for t in range(n + 1)]
        m.tube(pts, 0.011, 6 if lod() == 0 else 4, "IW_Stripe_YB")
    return m


def entrance_light():
    """門灯 gate light on a short post: base plate, bronze aluminium post, lantern head with four frosted warm glass panes (emissive at
    night only), corner bars, a hipped cap with overhang and a finial."""
    m = MB()
    Bz = "IW_Fill_AluBronze"
    S.bev_box(m, (0, 0, 0.01), (0.16, 0.16, 0.02), Bz, bev=0.005)
    S.bev_box(m, (0, 0, 0.02 + 0.52), (0.07, 0.07, 1.04), Bz, bev=0.006)
    S.bev_box(m, (0, 0, 1.075), (0.15, 0.15, 0.03), Bz, bev=0.006, bev_bottom=True, bottom=True)
    z0, z1, h = 1.09, 1.25, 0.065
    S.bev_box(m, (0, 0, (z0 + z1) / 2), (2 * h - 0.004, 2 * h - 0.004, z1 - z0), "IW_Fill_LampGlass", bev=0.0, top=False)
    for x in (-h, h):
        for y in (-h, h):
            m.box((x, y, (z0 + z1) / 2), (0.014, 0.014, z1 - z0), Bz)
    S.bev_box(m, (0, 0, z1 + 0.01), (0.17, 0.17, 0.02), Bz, bev=0.005, bev_bottom=True, bottom=True)
    hx, zt = 0.085, z1 + 0.05
    m.face([(-hx, -hx, z1 + 0.02), (hx, -hx, z1 + 0.02), (0, 0, zt)], Bz)
    m.face([(hx, -hx, z1 + 0.02), (hx, hx, z1 + 0.02), (0, 0, zt)], Bz)
    m.face([(hx, hx, z1 + 0.02), (-hx, hx, z1 + 0.02), (0, 0, zt)], Bz)
    m.face([(-hx, hx, z1 + 0.02), (-hx, -hx, z1 + 0.02), (0, 0, zt)], Bz)
    m.lathe((0, 0, zt - 0.005), [(0.012, 0.0), (0.012, 0.01), (0.001, 0.02)], 8, Bz, cap_top=False)
    contact_shadow(m, -0.08, 0.08, -0.08, 0.08, reach=0.08)
    return m


def water_barrel(colour="Blue"):
    """Rain-water barrel (雨水タンク) on three concrete blocks: lathe body with two ribs, lid with a handle, a tap at the front, an
    inlet hose from the top (to a downpipe)."""
    m = MB()
    C = "IW_Fill_Barrel" + colour
    for a in (0.0, 2.1, 4.2):
        S.bev_box(m, (0.17 * math.cos(a + 0.5), 0.17 * math.sin(a + 0.5), 0.05), (0.19, 0.19, 0.1), "IW_Kerb_Concrete", bev=0.008,
                  rot_z=a)
    z0 = 0.1
    prof = [(0.001, 0.0), (0.24, 0.0), (0.27, 0.02), (0.28, 0.06), (0.28, 0.24), (0.29, 0.25), (0.29, 0.27), (0.285, 0.28), (0.29, 0.5),
            (0.295, 0.51), (0.295, 0.53), (0.29, 0.54), (0.285, 0.7), (0.27, 0.74), (0.26, 0.75)]
    if lod():
        prof = [prof[i] for i in (0, 1, 3, 4, 7, 9, 12, 14)]
    m.lathe((0, 0, z0), prof, sd(20), C, cap_top=False)
    m.lathe((0, 0, z0 + 0.745), [(0.27, 0.0), (0.27, 0.025), (0.25, 0.035), (0.001, 0.045)], sd(20), C, cap_top=False)
    if lod() == 0:
        m.tube([(-0.06, 0, z0 + 0.78), (-0.05, 0, z0 + 0.82), (0.05, 0, z0 + 0.82), (0.06, 0, z0 + 0.78)], 0.01, 6, C)
        m.cyl((0.16, 0.12, z0 + 0.77), (0.16, 0.12, z0 + 0.8), 0.03, 10, "IW_Prop_PlasticWhite")      # inlet socket (hose to the downpipe is not modelled)
    m.cyl((0, -0.275, z0 + 0.1), (0, -0.33, z0 + 0.1), 0.018, sd(8), "IW_Prop_Chrome")
    m.cyl((0, -0.33, z0 + 0.1), (0, -0.33, z0 + 0.05), 0.012, sd(8), "IW_Prop_Chrome")
    m.box((0, -0.31, z0 + 0.14), (0.06, 0.015, 0.012), "IW_Prop_Orange")
    ring_shadow(m, 0.28, 0.42, 14)
    return m


# ------------------------------------------------------------------------------------------------ kit hook (streets_kit.build)
class FillKit:
    """Kit builder: to_objects(name) -> [<name>] or, when LOD0 > limit tris, [<name>_LOD0, <name>_LOD1] (LOD1 <= 30 % of LOD0: the
    builder at LOD 1, decimated further if needed). .mats = IW_ material names used."""

    def __init__(self, fn, limit=1000, after=None):
        self.fn = fn
        self.limit = limit
        self.after = after                                   # called with every finished object
        self.mats = []
        self.lod_tris = None

    def to_objects(self, name):
        LODL[0] = 0
        m0 = self.fn()
        o0 = m0.to_object(name)
        t0 = wlib.tri_count([o0])
        self.mats = list(m0.mats)
        if t0 <= self.limit:
            self.lod_tris = (t0, None)
            if self.after:
                self.after(o0)
            return [o0]
        o0.name = name + "_LOD0"
        o0.data.name = name + "_LOD0"
        LODL[0] = 1
        m1 = self.fn()
        LODL[0] = 0
        o1 = m1.to_object(name + "_LOD1")
        self.mats = list(dict.fromkeys(self.mats + m1.mats))
        t1 = wlib.tri_count([o1])
        if t1 > 0.3 * t0:
            mod = o1.modifiers.new("dec", "DECIMATE")
            mod.ratio = max(0.05, 0.28 * t0 / t1)
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(o1.evaluated_get(dg))
            o1.modifiers.remove(mod)
            old = o1.data
            o1.data = me
            bpy.data.meshes.remove(old)
            me.name = name + "_LOD1"
            t1 = wlib.tri_count([o1])
        self.lod_tris = (t0, t1)
        for o in (o0, o1) if self.after else ():
            self.after(o)
        return [o0, o1]

    def to_object(self, name):
        return self.to_objects(name)[0]


def bicycle_rack_plaza(bays=8, pitch=0.48):
    """U2 round 2 (review streets NICE 2): many-bay plaza front-wheel rack (前輪式ラック), 8 bays at 0.48 m = 3.84 m (+ end feet
    4.0 m), staggered high / low guides so neighbouring handlebars clear. Galvanised: two ground rails on end feet, per bay a pair of
    bent wheel-guide tubes (60 mm slot) rising from the front (-Y, where the wheel goes in) to a top rail, a yellow bay tag on the top
    rail of every bay. Empty (the layout puts Prop_Bicycle in front of it)."""
    m = MB()
    St = "IW_Fill_Stainless"
    L = bays * pitch
    hx = L / 2 + 0.08
    # end feet (flat plates) and two ground rails
    for sg in (-1, 1):
        obox(m, (sg * hx, 0.02, 0.01), (1, 0, 0), (0, 1, 0), (0.12, 0.66, 0.02), St, bev=0.004)
    for y in (-0.12, 0.26):
        beam(m, (-hx, y, 0.035), (hx, y, 0.035), 0.04, 0.03, St, bev=0.004)
    # top rail (rear) on two posts at the ends
    zt = 0.5
    for sg in (-1, 1):
        m.cyl((sg * hx, 0.3, 0.02), (sg * hx, 0.3, zt), 0.021, sd(8), St, cap1=False)
    m.cyl((-hx, 0.3, zt), (hx, 0.3, zt), 0.021, sd(8), St, cap0=True, cap1=True)
    for k in range(bays):
        x = -L / 2 + pitch * (k + 0.5)
        hi = k % 2 == 0
        h = 0.42 if hi else 0.3
        y0 = -0.3 if hi else -0.18
        for dx in (-0.03, 0.03):
            pts = [(x + dx, y0, 0.05), (x + dx, y0 + 0.05, h * 0.75), (x + dx, y0 + 0.17, h), (x + dx, 0.12, h * 0.95),
                   (x + dx, 0.3, zt if hi else h * 0.9)]
            if not hi:
                pts.append((x + dx, 0.3, 0.06))
            m.tube(pts, 0.011, sd(6), St)
        if lod() == 0:
            obox(m, (x, 0.3, zt + 0.034), (1, 0, 0), (0, 1, 0), (0.08, 0.012, 0.045), "IW_Prop_Yellow")
    contact_shadow(m, -hx, hx, -0.15, 0.32, reach=0.08)
    return m


DEFS = {
    "Prop_Shed": lambda: shed(1.6, 0.9, 1.9, "IW_Fill_ShedBeige"),
    "Prop_Shed_B": lambda: shed(2.2, 1.3, 2.1, "IW_Fill_ShedGreen"),
    "Prop_Carport": carport,
    "Prop_LaundryPole": lambda: laundry_pole(False),
    "Prop_LaundryPole_B": lambda: laundry_pole(True),
    "Prop_TrashBin": lambda: trash_bin(False),
    "Prop_TrashBin_B": lambda: trash_bin(True),
    "Prop_RecycleCage": recycle_cage,
    "Prop_Scooter": scooter,
    "Prop_Mailbox": mailbox,
    "Prop_HoseReel": hose_reel,
    "Prop_Crates": crates,
    "Prop_TireStack": tire_stack,
    "Prop_Pallets": pallets,
    "Prop_BlueSheet": blue_sheet,
    "Prop_UtilityBox": utility_box,
    "Prop_HydrantSign": hydrant_sign,
    "Prop_FireExtBox": fire_ext_box,
    "Prop_Bench": bench,
    "Prop_Bench_B": bench_block,
    "Prop_SteelBollard": steel_bollard,
    "Prop_BusStop": bus_stop,
    "Prop_PhoneBooth": phone_booth,
    "Prop_SmokingStand": smoking_stand,
    "Prop_PoleClock": pole_clock,
    "Prop_Nobori": lambda: nobori(0, cross=False),
    "Prop_Nobori_B": lambda: nobori(1, cross=True),
    "Prop_ABoard": a_board,
    "Prop_ShopRack": shop_rack,
    "Prop_WheelStop": wheel_stop,
    "Prop_SaleSign": lambda: sale_sign(0),
    "Prop_RopeFence": rope_fence,
    "Prop_EntranceLight": entrance_light,
    "Prop_WaterBarrel": lambda: water_barrel("Blue"),
    "Prop_BicycleRack_Plaza": bicycle_rack_plaza,
}
KITS = set(DEFS)
AFTER = {"Prop_PhoneBooth": booth_light}                    # vertex colours of its own on top of streets_ao


# P4 (FR-322): the many small ones get a second level too (seen beyond 8 to 17 m); below 1000 triangles the others stay as they are
LIMIT = dict.fromkeys(("Prop_WaterBarrel", "Prop_Shed", "Prop_Shed_B", "Prop_HoseReel", "Prop_Crates", "Prop_TrashBin_B", "Prop_ShopRack"), 400)
LIMIT["Prop_PhoneBooth"] = 3000                              # one in the town, 1.2 k triangles: no second level, thinning tears the atlas apart


def kit_defs():
    return {n: (lambda f=f, n=n: FillKit(f, LIMIT.get(n, 1000), AFTER.get(n))) for n, f in DEFS.items()}


# per-layout-prop variants (streets_kit.plan_instances): colour by p["color"] (or p["variant"]), text by p["text"] (or variant)
COLOUR_SWAPS = {
    "Prop_Shed": ("IW_Fill_ShedBeige", {"beige": "IW_Fill_ShedBeige", "green": "IW_Fill_ShedGreen", "grey": "IW_Fill_ShedGrey"}),
    "Prop_Shed_B": ("IW_Fill_ShedGreen", {"beige": "IW_Fill_ShedBeige", "green": "IW_Fill_ShedGreen", "grey": "IW_Fill_ShedGrey"}),
    "Prop_TrashBin": ("IW_Fill_BinBlue", {"blue": "IW_Fill_BinBlue", "green": "IW_Fill_BinGreen", "grey": "IW_Fill_BinGrey"}),
    "Prop_TrashBin_B": ("IW_Fill_BinGreen", {"blue": "IW_Fill_BinBlue", "green": "IW_Fill_BinGreen", "grey": "IW_Fill_BinGrey"}),
    "Prop_Scooter": ("IW_Fill_ScooterWhite", {"white": "IW_Fill_ScooterWhite", "red": "IW_Fill_ScooterRed", "grey": "IW_Fill_ScooterGrey",
                                              "black": "IW_Fill_ScooterGrey", "blue": "IW_Fill_ScooterBlue", "silver": "IW_Fill_ScooterGrey"}),
    "Prop_Mailbox": ("IW_Fill_Mailbox", {"silver": "IW_Fill_Mailbox", "ivory": "IW_Fill_MailboxIvory", "grey": "IW_Fill_MailboxGrey",
                                         "brown": "IW_Fill_MailboxBrown"}),
    "Prop_Carport": ("IW_Fill_Alu", {"silver": "IW_Fill_Alu", "bronze": "IW_Fill_AluBronze"}),
    "Prop_UtilityBox": ("IW_Fill_UtilityBox", {"green": "IW_Fill_UtilityBox", "beige": "IW_Fill_UtilityBeige"}),
    "Prop_WaterBarrel": ("IW_Fill_BarrelBlue", {"blue": "IW_Fill_BarrelBlue", "green": "IW_Fill_BarrelGreen"}),
}
NOBORI = {"営業中": 0, "氷": 1, "冷やし中華": 2, "大売出し": 3, "雛人形": 4, "水ようかん": 5, "入居者募集": 6, "健康診断": 7}       # the four first ones also by variant
TEXT_SWAPS = {
    "Prop_Nobori": ("IW_Fill_Nobori_0", NOBORI, "IW_Fill_Nobori_%d"),
    "Prop_Nobori_B": ("IW_Fill_Nobori_1", NOBORI, "IW_Fill_Nobori_%d"),
    "Prop_SaleSign": ("IW_Fill_SaleSign_0", {"売地": 0, "管理地": 1}, "IW_Fill_SaleSign_%d"),
}


def plan_instance(p):
    """-> (fbx name, {slot material: replacement}) for one layout prop of a fill kit."""
    k = p["kit"]
    mats = {}
    if k in COLOUR_SWAPS:
        slot, opts = COLOUR_SWAPS[k]
        c = p.get("color")
        if c in opts:
            rep = opts[c]
        elif c is None and "variant" in p:
            keys = sorted(set(opts.values()))
            rep = keys[int(p["variant"]) % len(keys)]
        else:
            rep = slot
        if rep != slot:
            mats[slot] = rep
    if k in TEXT_SWAPS:
        slot, opts, fmt = TEXT_SWAPS[k]
        t = p.get("text")
        if t in opts:
            rep = fmt % opts[t]
        elif t is None and "variant" in p:
            rep = fmt % (int(p["variant"]) % (4 if opts is NOBORI else len(set(opts.values()))))
        else:
            rep = slot
        if rep != slot:
            mats[slot] = rep
    return k, mats


# ------------------------------------------------------------------------------------------------ registry merge, albedo report, sheets
def merge_registry():
    """Merge the IW_Fill_* (and the U2 wall / lot) materials into Tools/world/materials/streets.json without touching other entries."""
    p = os.path.join(wlib.MAT_DIR, "streets.json")
    cur = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    for n in FILL_MATS:
        cur[n] = {k: v for k, v in S.REG[n].items() if not k.startswith("_")}
    with open(p, "w", encoding="utf-8") as f:
        json.dump(cur, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    return p, len(cur)


def albedo_mean(name):
    """Mean sRGB albedo of a registry material: texture mean (alpha-weighted for cut-outs) x colour tint, else the colour."""
    r = S.REG[name]
    col = r["color"]
    if r.get("albedo"):
        from PIL import Image
        import numpy as np
        a = np.asarray(Image.open(os.path.join(wlib.REPO, r["albedo"])).convert("RGBA")).astype(float) / 255.0
        w = a[..., 3] if r.get("cutout") or r.get("transparent") is not None else np.ones(a.shape[:2])
        rgb = [(a[..., i] * w).sum() / max(1e-6, w.sum()) * col[i] for i in range(3)]
        return sum(rgb) / 3
    return sum(col) / 3


def contact_sheets(names, out_dir, tag="r1", lod1=False, cull=False):
    """Small Cycles renders of each piece (front-left, from above), 240 x 180 tiles, 4 x 3 per 960 x 540 sheet."""
    import streets_preview as P
    from PIL import Image, ImageDraw
    wlib.reset_scene()
    coll = bpy.data.collections.new("fill")
    bpy.context.scene.collection.children.link(coll)
    lib = {}
    for n in names:
        objs = [o for o in P.import_fbx(os.path.join(wlib.KIT_DIR, n + ".fbx"), coll) if o.type == "MESH"]
        pick = [o for o in objs if o.name.startswith(n + ("_LOD1" if lod1 else "_LOD0"))] or ([] if lod1 else objs)
        for o in objs:
            o.hide_render = True
        if pick:
            lib[n] = pick[0]
            for o in objs:
                if o is not pick[0]:
                    o.hide_render = True
    reg = P.load_registry()
    P.dress_materials(reg)
    P.cycles_materials(reg)
    tw, th = 240, 180
    if cull:      # Workbench with back-face culling: inverted or missing faces show as holes
        P.setup_render(tw, th)
        bpy.context.scene.display.shading.show_backface_culling = True
        bpy.context.scene.world.color = (0.55, 0.58, 0.62)
    else:
        P.setup_cycles(tw, th, samples=24)
    import bmesh
    me = bpy.data.meshes.new("g")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
    bm.to_mesh(me)
    g = bpy.data.objects.new("ground", me)
    g.location = (0, 0, -0.002)
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.25, 0.24, 1)
    me.materials.append(gm)
    bpy.context.scene.collection.objects.link(g)
    cam = bpy.data.cameras.new("cam")
    cam.angle_y = math.radians(30)
    cam.sensor_fit = "VERTICAL"
    co = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co
    tiles = []
    tmp = os.path.join(out_dir, "_tile_fill.png")
    for n in names:
        if n not in lib:
            continue
        for o in lib.values():
            o.hide_render = (o is not lib[n])
        ob = lib[n]
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        c = (lo + hi) / 2
        r = max((hi - lo).length / 2, 0.3)
        d = r / math.tan(math.radians(15)) * 1.02
        dirv = Vector((-0.5, -1.0, 0.45)).normalized()
        co.location = c + dirv * d
        co.rotation_euler = (-dirv).to_track_quat("-Z", "Y").to_euler()
        P.render(tmp)
        im = Image.open(tmp).convert("RGB")
        ImageDraw.Draw(im).text((4, 2), n.replace("Prop_", "") + (" LOD1" if lod1 else ""), fill=(255, 255, 255))
        tiles.append(im)
    per = 12
    outs = []
    for k in range(0, len(tiles), per):
        sh = Image.new("RGB", (4 * tw, 3 * th), (40, 40, 40))
        for i, im in enumerate(tiles[k:k + per]):
            sh.paste(im, ((i % 4) * tw, (i // 4) * th))
        pth = os.path.join(out_dir, "streets_kit_%s_%d%s%s.png" % (tag, k // per, "_lod1" if lod1 else "", "_cull" if cull else ""))
        sh.save(pth)
        outs.append(pth)
    if os.path.exists(tmp):
        os.remove(tmp)
    return outs


LOD_NAMES = set()


def main():
    args = sys.argv[1:]
    if "--tex" in args:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures"))
        import streets_fill_textures
        streets_fill_textures.main()
    only = set(DEFS)
    if "--only" in args:
        only = set(args[args.index("--only") + 1].split(","))
    if "--nobuild" not in args:
        import streets_kit
        wlib.reset_scene()
        tris, mats = streets_kit.build(only=only)
        p, n = merge_registry()
        print("[streets_fill] registry merged: %d materials -> %s" % (n, os.path.relpath(p, wlib.REPO)))
        for k in sorted(tris):
            print("  %-26s %6d" % (k, tris[k]))
    for n in sorted(only):
        fp = os.path.join(wlib.KIT_DIR, n + ".fbx")
        if os.path.exists(fp) and b"_LOD1" in open(fp, "rb").read():
            LOD_NAMES.add(n)
    for n in FILL_MATS:
        print("  albedo %-24s %.3f" % (n, albedo_mean(n)))
    if "--sheet" in args:
        out = os.path.join(wlib.REPO, "Captures", "world", "fill")
        os.makedirs(out, exist_ok=True)
        names = sorted(only)
        tag = args[args.index("--tag") + 1] if "--tag" in args else "r1"
        print(contact_sheets(names, out, tag))
        lodn = [n for n in names if n in LOD_NAMES]
        if lodn:
            print(contact_sheets(lodn, out, tag, lod1=True))
    if "--cull" in args:
        print(contact_sheets(sorted(only), "/tmp", "r1", cull=True))


if __name__ == "__main__":
    main()
