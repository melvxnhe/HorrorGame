"""bus_build.py - the Iwatsuki community bus model (bus artist; Design/Transit/BUILD_PROMPT.md 11 B2, 12 B3).

Run:  /home/user/bpyvenv/bin/python Tools/world/transit/bus_build.py [--notex] [--sheet]      (about 20 s; --sheet adds the Cycles
      contact sheet Captures/world/transit/bus_sheet.png, a few minutes)

A small low-floor community bus of the kind Japanese cities run, generic (no real model's styling, no operator livery): 6.99 x 2.08 x
3.05 m, wheelbase 4.10 m, single wheels, right-hand drive, big raked windscreen, front door ahead of the front axle and a wide middle
door (both on the LEFT = kerb side = Blender +X), low floor (0.33 m) between the doors, one step up over the rear axle (0.70 m), the
rear bench on the engine platform (0.92 m). Invented colours: warm cream, teal skirt band (0, 116, 108) and an orange accent stripe
(232, 150, 30) like the stop plates; painted 岩槻区コミュニティバス and さいたま市 (public names). No operator name, no logo.

Writes
  Assets/Iwatsuki/Art/Traffic/Veh_Bus.fbx    objects (Blender axes as in the world: front = -Y, the bus's right = -X, z up; origin =
                                              footprint centre on the ground):
      Body_LOD0          shell with real door openings, glass (transparent, two-sided), livery, lamps, mirrors, the whole interior
      Body_LOD1          outer shell only, opaque dark glass, doors closed, no interior          Body_LOD2   three boxes
      WheelL/R_LOD0/1    one wheel per side, origin on the axle centre (the Unity builder copies it to both axles)
      DoorFront_LOD0     outward-swing leaf, origin on its hinge (front edge)
      DoorMid_LOD0       outward plug-sliding leaf, origin on its centre
      SignFront/Side/Rear_LOD0, NextStop_LOD0   LED quads on one row of the Transit_BusDest atlas (bus_textures.py)
      StopButton_0..9    push buttons, origin on the button face centre
      FareBox_LOD0, ICReader_LOD0, Driver_LOD0, Passenger_0..2
  Assets/Iwatsuki/Art/Traffic/Bus.json       the build_car fields + doors, seats, board / exit points, fare box, IC reader, stop
                                              buttons, signs, figures, kneelDrop; all in VEHICLE space (Unity axes of the vehicle root:
                                              x right, y up, z forward; Blender (x, y, z) -> (-x, z, -y))
  Tools/world/materials/transit_bus.json     every IW_Bus_* material (head / tail lamps reuse IW_Car_Headlamp / IW_Car_TailLamp so the
                                              traffic lamp code lights them; wheels and plates reuse IW_Car_Detail, LOD glass IW_Car_GlassLOD)
Own geometry and textures only (nothing to credit). Every face points outward (Unity's Standard shader culls back faces): the script
ray-tests the shells after the build and fails if a shell is wound inwards.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "traffic")))
import vehicles_build as V  # noqa: E402  (helpers vs / set_origin / lamp_centres; registers the traffic materials, harmless)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S, C, wlib = V.S, V.C, V.wlib
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Traffic")
REG_PATH = os.path.join(ROOT, "Tools", "world", "materials", "transit_bus.json")
CAPS = os.path.join(ROOT, "Captures", "world", "transit")
vs = V.vs

# ------------------------------------------------------------------------------------------------ numbers (Blender space, metres)
L, W, H = 6.99, 2.08, 3.05
HL, HW = L / 2, W / 2
RC = 0.20                               # plan corner radius
Y_FA, Y_RA = -1.945, 2.155              # axles: front overhang 1.55, wheelbase 4.10, rear overhang 1.34
TR, TW, RR = 0.385, 0.205, 0.222        # 205/80 R17.5: tyre radius, width, rim radius
TRACK = 1.74
ARCH_R = 0.47
T_WALL = 0.05
Z_BOT, FLOOR, STEP_Z, REAR_Z, PLAT_Z = 0.24, 0.33, 0.52, 0.70, 0.92
Y_STEP0, Y_STEP1, Y_PLAT = 1.60, 1.75, 2.88
BELT, WIN_TOP, WS_BOT, WS_TOP, CEIL, WALL_TOP, ROOF, AC_TOP = 1.12, 2.28, 0.80, 2.40, 2.42, 2.84, 2.90, 3.05
REAR_WIN = (1.55, 2.30)
RAKE = 0.06                             # windscreen top sits 6 cm behind its bottom
DOOR_F, DOOR_M = (-3.27, -2.50), (0.35, 1.45)
DOOR_Z = (FLOOR, WIN_TOP)
ZLEV0 = [0.24, 0.33, 0.60, 0.68, 0.80, 1.12, 1.55, 2.28, 2.30, 2.32, 2.38, 2.40, 2.42, 2.84]
ZLEV1 = [0.24, 0.60, 0.68, 0.80, 1.12, 1.55, 2.28, 2.32, 2.38, 2.40, 2.84]
PILLARS = {"left": [(-3.295, -3.27), (-2.50, -2.44), (-1.30, -1.24), (0.29, 0.35), (1.45, 1.51), (2.65, 2.71), (3.24, 3.295)],
           "right": [(-3.295, -3.25), (-2.30, -2.24), (-1.10, -1.04), (0.30, 0.36), (1.66, 1.72), (3.24, 3.295)]}
ROOF_RINGS = [(0.035, 2.868), (0.08, 2.889), (0.14, ROOF)]
ROOF_RINGS1 = [(0.05, 2.877), (0.14, ROOF)]

# ------------------------------------------------------------------------------------------------ materials
MATS = []


def breg(name, colour, albedo=None, smooth=0.4, metal=0.0, emission=None, emissionTex=None, tile=None, cutout=False,
         transparent=None, pv=None):
    S.reg(name, colour, albedo, smooth=smooth, metal=metal, emission=emission, emissionTex=emissionTex, tile=tile, cutout=cutout, pv=pv)
    if transparent is not None:
        S.REG[name]["transparent"] = transparent
    if name not in MATS:
        MATS.append(name)
    return name


def ttex(name):
    return "Assets/Iwatsuki/Art/Textures/Transit_%s/Transit_%s_Color.png" % (name, name)


W1 = (1.0, 1.0, 1.0)
GRIME = S.tex("CarGrime")               # the shared car grime albedo (streets owner's texture, read only), tinted per paint
CREAM = breg("IW_Bus_PaintCream", (0.88, 0.84, 0.72), GRIME, 0.72, 0.1, pv=(0.88, 0.84, 0.72))
TEALM = breg("IW_Bus_PaintTeal", (0.0, 0.455, 0.424), GRIME, 0.72, 0.1, pv=(0.0, 0.455, 0.424))
ORANGEM = breg("IW_Bus_PaintOrange", (0.91, 0.588, 0.118), GRIME, 0.72, 0.1, pv=(0.91, 0.588, 0.118))
ROOFM = breg("IW_Bus_Roof", (0.74, 0.75, 0.73), GRIME, 0.4, 0.0, pv=(0.74, 0.75, 0.73))
TRIM = breg("IW_Bus_Trim", (0.035, 0.035, 0.04), smooth=0.35)
GLASS = breg("IW_Bus_Glass", (0.15, 0.18, 0.19), smooth=0.95, transparent=0.40)
LIV = breg("IW_Bus_Livery", W1, ttex("BusLivery"), 0.6, cutout=True, pv=(0.0, 0.45, 0.42))
DEST = breg("IW_Bus_DestSign", W1, ttex("BusDest"), 0.5, emission=[1.0, 1.0, 1.0], emissionTex=ttex("BusDest"), pv=(0.9, 0.5, 0.1))
NEXT = breg("IW_Bus_NextStop", W1, ttex("BusDest"), 0.5, emission=[1.0, 1.0, 1.0], emissionTex=ttex("BusDest"), pv=(0.9, 0.5, 0.1))
INTW = breg("IW_Bus_IntWall", (0.80, 0.79, 0.75), smooth=0.3)
HEADL = breg("IW_Bus_Headliner", (0.88, 0.87, 0.84), smooth=0.2)
FLOORM = breg("IW_Bus_Floor", (0.33, 0.35, 0.37), smooth=0.15)
STEPE = breg("IW_Bus_StepEdge", (0.92, 0.74, 0.10), smooth=0.3)
POLE = breg("IW_Bus_Pole", (0.95, 0.72, 0.08), smooth=0.65, metal=0.1)
STRAP = breg("IW_Bus_Strap", (0.86, 0.86, 0.84), smooth=0.4)
SEAT_STD = breg("IW_Bus_SeatStd", (0.30, 0.46, 0.66), ttex("BusMoquette"), 0.1, tile=0.4, pv=(0.2, 0.3, 0.45))
SEAT_PRI = breg("IW_Bus_SeatPriority", (0.95, 0.46, 0.36), ttex("BusMoquette"), 0.1, tile=0.4, pv=(0.65, 0.3, 0.24))
SHELL = breg("IW_Bus_SeatShell", (0.50, 0.51, 0.52), smooth=0.45)
FRAMEM = breg("IW_Bus_Frame", (0.55, 0.56, 0.58), smooth=0.6, metal=0.6)
DASH = breg("IW_Bus_Dash", (0.12, 0.12, 0.13), smooth=0.3)
FARE = breg("IW_Bus_FareBox", (0.30, 0.33, 0.36), smooth=0.5, metal=0.4)
INTDEC = breg("IW_Bus_InteriorDecal", W1, ttex("BusInterior"), 0.4, pv=(0.6, 0.6, 0.6))
BTN = breg("IW_Bus_StopButton", (0.42, 0.22, 0.55), smooth=0.7)
BTN_LIT = breg("IW_Bus_StopButton_Lit", (1.0, 0.40, 0.25), smooth=0.7, emission=[1.0, 0.32, 0.14])
BTNH = breg("IW_Bus_ButtonHousing", (0.95, 0.82, 0.22), smooth=0.5)
LAMPC = breg("IW_Bus_CeilingLamp", (0.96, 0.96, 0.93), smooth=0.6, emission=[0.80, 0.82, 0.80])
MIRROR = breg("IW_Bus_Mirror", (0.80, 0.82, 0.85), smooth=0.95, metal=1.0)
# figures (own low-poly people; summer clothes; the driver in a short-sleeved uniform, cap and white gloves)
SKIN_A = breg("IW_Bus_SkinA", (0.74, 0.58, 0.47), smooth=0.3)
SKIN_B = breg("IW_Bus_SkinB", (0.66, 0.50, 0.40), smooth=0.3)
HAIR = breg("IW_Bus_Hair", (0.05, 0.04, 0.035), smooth=0.3)
HAIR_G = breg("IW_Bus_HairGrey", (0.58, 0.57, 0.55), smooth=0.3)
U_SHIRT = breg("IW_Bus_UniformShirt", (0.66, 0.76, 0.88), smooth=0.2)
U_NAVY = breg("IW_Bus_UniformNavy", (0.10, 0.12, 0.20), smooth=0.2)
GLOVE = breg("IW_Bus_Glove", (0.93, 0.93, 0.91), smooth=0.2)
CL_WHITE = breg("IW_Bus_ClothWhite", (0.88, 0.88, 0.86), smooth=0.15)
CL_DENIM = breg("IW_Bus_ClothDenim", (0.25, 0.32, 0.45), smooth=0.15)
CL_BEIGE = breg("IW_Bus_ClothBeige", (0.78, 0.70, 0.57), smooth=0.15)
CL_GREY = breg("IW_Bus_ClothGrey", (0.34, 0.35, 0.37), smooth=0.15)
CL_SAGE = breg("IW_Bus_ClothSage", (0.52, 0.60, 0.48), smooth=0.15)
CL_NAVY = breg("IW_Bus_ClothNavy", (0.14, 0.17, 0.28), smooth=0.15)
SHOE = breg("IW_Bus_Shoe", (0.08, 0.08, 0.08), smooth=0.3)
BAG = breg("IW_Bus_Bag", (0.45, 0.30, 0.20), smooth=0.35)
PHONE = breg("IW_Bus_Phone", (0.05, 0.05, 0.06), smooth=0.8)
HEAD, TAIL, DET, GLASS_LOD = C.HEAD, C.TAIL, C.DET, C.GLASS_LOD     # shared car names (streets registry)
GRIME_MATS = {CREAM, TEALM, ORANGEM, ROOFM}


def uvr(key, atlas):
    u0, v0, u1, v1 = atlas[key]
    du, dv = (u1 - u0) * 0.01, (v1 - v0) * 0.01
    return (u0 + du, v0 + dv, u1 - du, v1 - dv)


# ------------------------------------------------------------------------------------------------ mesh builder
class BMB(C.CarMB):
    """CarMB (oriented polys, rounded boxes, weld + smooth with sharp edges) plus the shared-grime UVs on the paint faces."""

    def __init__(self, lod=0):
        C.CarMB.__init__(self)
        self.lod = lod

    def to_object(self, name, collection=None, triangulate=True):
        uvl = self.bm.loops.layers.uv.verify()
        idx = {i for i, n in enumerate(self.mats) if n in GRIME_MATS}
        for f in self.bm.faces:
            if f.material_index in idx:
                for lp in f.loops:
                    c = lp.vert.co
                    lp[uvl].uv = ((c.y + abs(c.x)) / 4.0, c.z / 2.0)
        return C.CarMB.to_object(self, name, collection, triangulate)

    def poly_clean(self, pts, mat, out, uvs=None):
        """Polygon with coincident points dropped (collapsed arch cells); nothing if fewer than 3 remain."""
        keep, kuv = [], []
        for i, p in enumerate(pts):
            if all((Vector(p) - Vector(q)).length > 1e-6 for q in keep):
                keep.append(p)
                if uvs:
                    kuv.append(uvs[i])
        if len(keep) < 3:
            return None
        return self.poly(keep, mat, kuv or None, out=out)

    def panel_n(self, c, right, up, w, h, mat, uv=(0, 0, 1, 1), back=None, depth=0.0):
        S.MB.panel(self, c, right, up, w, h, mat, depth=depth, back_mat=back, uv=uv)


def rz(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z")


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 3, "X")


# ------------------------------------------------------------------------------------------------ plan outline
def arch_ys(ya, n):
    """Arch sample y values (cosine spacing so the circle is even), plus the 3 mm slivers just outside the arch ends."""
    ys = [ya + ARCH_R * math.cos(math.pi - math.pi * k / n) for k in range(n + 1)]
    return [ya - ARCH_R - 0.003] + ys + [ya + ARCH_R + 0.003]


def side_breaks(side, lod):
    ys = {-(HL - RC), HL - RC}
    for a, b in PILLARS[side]:
        ys |= {a, b}
    if side == "left":
        ys |= set(DOOR_F) | set(DOOR_M)
    na = 12 if lod == 0 else 6
    for ya in (Y_FA, Y_RA):
        ys |= set(arch_ys(ya, na))
    # long flat spans get a break every ~0.6 m (keeps the grime UV and smooth shading even)
    out = sorted(ys)
    res = []
    for i, y in enumerate(out):
        res.append(y)
        if i + 1 < len(out) and out[i + 1] - y > 0.7:
            k = int((out[i + 1] - y) / 0.6)
            res += [y + (out[i + 1] - y) * j / (k + 1) for j in range(1, k + 1)]
    return sorted(set(round(y, 5) for y in res))


def perimeter(inset, lod):
    """Closed outline of the body plan inset by `inset`, counter-clockwise seen from above (outward = right of the travel direction).
    Samples: dict(p=(x, y), n=(nx, ny), t=(tx, ty), reg, s (coordinate along the edge), w (front rake weight))."""
    hw, hl, r = HW - inset, HL - inset, RC - inset
    segs = 5 if lod == 0 else 2
    cx, cy = HW - RC, HL - RC
    fx = [-cx, -cx / 3, cx / 3, cx] if lod == 0 else [-cx, cx]
    out = []

    def add(p, n, reg, s, w):
        out.append({"p": p, "n": n, "t": (-n[1], n[0]), "reg": reg, "s": s, "w": w})
    for x in fx[:-1]:
        add((x, -hl), (0.0, -1.0), "front", x, 1.0)
    for k in range(segs):
        a = -math.pi / 2 + (math.pi / 2) * k / segs
        add((cx + r * math.cos(a), -cy + r * math.sin(a)), (math.cos(a), math.sin(a)), "cFL", 0.0, 1.0 - k / segs)
    for y in side_breaks("left", lod)[:-1]:
        add((hw, y), (1.0, 0.0), "left", y, 0.0)
    for k in range(segs):
        a = (math.pi / 2) * k / segs
        add((cx + r * math.cos(a), cy + r * math.sin(a)), (math.cos(a), math.sin(a)), "cRL", 0.0, 0.0)
    for x in list(reversed(fx))[:-1]:
        add((x, hl), (0.0, 1.0), "rear", x, 0.0)
    for k in range(segs):
        a = math.pi / 2 + (math.pi / 2) * k / segs
        add((-cx + r * math.cos(a), cy + r * math.sin(a)), (math.cos(a), math.sin(a)), "cRR", 0.0, 0.0)
    for y in list(reversed(side_breaks("right", lod)))[:-1]:
        add((-hw, y), (-1.0, 0.0), "right", y, 0.0)
    for k in range(segs):
        a = math.pi + (math.pi / 2) * k / segs
        add((-cx + r * math.cos(a), -cy + r * math.sin(a)), (math.cos(a), math.sin(a)), "cFR", 0.0, k / segs)
    return out


def rake(z):
    return RAKE * max(0.0, min(1.0, (z - WS_BOT) / (WALL_TOP - WS_BOT)))


def arch_z(reg, y):
    if reg not in ("left", "right"):
        return None
    for ya in (Y_FA, Y_RA):
        d = abs(y - ya)
        if d <= ARCH_R + 1e-9:
            return TR + math.sqrt(max(0.0, ARCH_R * ARCH_R - d * d))
    return None


def vert(smp, z, d=0.0):
    """3D point of an outline sample at level z (arch-lifted), moved inward by d (roof rings)."""
    (x, y), (nx, ny) = smp["p"], smp["n"]
    za = arch_z(smp["reg"], y)
    zz = max(z, za) if za is not None and z < za else z
    return Vector((x - nx * d, y - ny * d + rake(z) * smp["w"], zz))


# ------------------------------------------------------------------------------------------------ cell classification
def band_paint(zm):
    if zm < 0.60:
        return TEALM
    if zm < 0.68:
        return ORANGEM
    if 2.32 < zm < 2.38:
        return TEALM
    return CREAM


def in_ranges(s, rngs):
    return any(a - 1e-6 <= s <= b + 1e-6 for a, b in rngs)


def cell(reg, s, z0, z1, lod):
    """(outer material | None, kind) for the outline segment starting at coordinate s, band z0-z1. kind: solid, glass, open, door."""
    zm = (z0 + z1) / 2
    g = GLASS if lod == 0 else GLASS_LOD
    if reg in ("front", "cFL", "cFR"):
        if zm < WS_BOT:
            return band_paint(zm), "solid"
        if zm < WS_TOP:
            return g, "glass"
        return TRIM, "solid"
    if reg == "rear":
        if REAR_WIN[0] < zm < REAR_WIN[1]:
            return (g, "glass") if abs(s) < HW - RC - 0.04 else (TRIM, "solid")
        return band_paint(zm), "solid"
    if reg in ("cRL", "cRR"):
        if BELT < zm < REAR_WIN[1]:
            return TRIM, "solid"
        return band_paint(zm), "solid"
    side = reg
    pil = PILLARS[side]
    if side == "left" and DOOR_Z[0] < zm < DOOR_Z[1] and (DOOR_F[0] - 1e-6 <= s < DOOR_F[1] - 1e-6 or DOOR_M[0] - 1e-6 <= s < DOOR_M[1] - 1e-6):
        if lod == 0:
            return None, "open"
        return (g, "door") if zm > BELT else (CREAM, "door")
    if s < pil[0][1] - 1e-6 and WS_BOT < zm < WS_TOP:
        return TRIM, "solid"
    if BELT < zm < WIN_TOP:
        if any(a - 1e-6 <= s < b - 1e-6 for a, b in pil):
            return TRIM, "solid"
        return g, "glass"
    return band_paint(zm), "solid"


# ------------------------------------------------------------------------------------------------ shell
def shell(m, lod):
    """Outer skin (+ for LOD0 the inner skin, window / door jambs, two-sided glass), roof rounding and roof cap."""
    zl = ZLEV0 if lod == 0 else ZLEV1
    P = perimeter(0.0, lod)
    n = len(P)
    info = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        row = []
        for j in range(len(zl) - 1):
            row.append(cell(a["reg"], a["s"] if a["reg"] in ("front", "rear", "left", "right") else 0.0, zl[j], zl[j + 1], lod))
        info.append(row)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        nrm = Vector((a["n"][0] + b["n"][0], a["n"][1] + b["n"][1], 0.0)).normalized()
        for j in range(len(zl) - 1):
            mat, kind = info[i][j]
            if mat is None:
                continue
            pts = [vert(a, zl[j]), vert(b, zl[j]), vert(b, zl[j + 1]), vert(a, zl[j + 1])]
            m.poly_clean(pts, mat, nrm)
            if lod == 0 and kind == "glass":
                m.poly_clean([p - nrm * 0.004 for p in pts], mat, -nrm)
    # roof rounding and cap
    rings = ROOF_RINGS if lod == 0 else ROOF_RINGS1
    prev = [vert(s, WALL_TOP) for s in P]
    for k, (d, z) in enumerate(rings):
        cur = [vert(s, z, d) for s in P]
        mat = CREAM if k < len(rings) - 1 else ROOFM
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]
            out = Vector((a["n"][0] + b["n"][0], a["n"][1] + b["n"][1], 0.0)).normalized() + Vector((0, 0, 0.6 + k))
            m.poly_clean([prev[i], prev[(i + 1) % n], cur[(i + 1) % n], cur[i]], mat, out)
        prev = cur
    m.poly(prev, ROOFM, out=(0, 0, 1))
    # underside plate
    m.poly([(HW - 0.03, -HL + 0.08, Z_BOT), (-HW + 0.03, -HL + 0.08, Z_BOT), (-HW + 0.03, HL - 0.08, Z_BOT), (HW - 0.03, HL - 0.08, Z_BOT)],
           TRIM, out=(0, 0, -1))
    arch_liners(m, lod)
    if lod > 0:
        return
    # inner skin, offset by the wall thickness, faces inward; only where the outer cell is solid; levels FLOOR..CEIL
    Q = perimeter(T_WALL, lod)
    j0, j1 = zl.index(FLOOR), zl.index(CEIL)

    def is_open(i, j):
        if j < j0 or j >= j1:
            return False
        return info[i][j][1] in ("glass", "open")
    for i in range(n):
        a, b = Q[i], Q[(i + 1) % n]
        inward = -Vector((a["n"][0] + b["n"][0], a["n"][1] + b["n"][1], 0.0)).normalized()
        for j in range(j0, j1):
            if is_open(i, j):
                continue
            pts = [vert(a, zl[j]), vert(b, zl[j]), vert(b, zl[j + 1]), vert(a, zl[j + 1])]
            m.poly_clean(pts, INTW, inward)
    # horizontal jambs (sills, headers, door thresholds) between outer and inner skins
    for i in range(n):
        po, qo = P[i], P[(i + 1) % n]
        pi_, qi = Q[i], Q[(i + 1) % n]
        for j in range(j0, j1 + 1):
            below, above = is_open(i, j - 1), is_open(i, j)
            if below == above:
                continue
            z = zl[j]
            pts = [vert(po, z), vert(qo, z), vert(qi, z), vert(pi_, z)]
            if above:      # sill / threshold, faces up
                door = info[i][j][1] == "open"
                front = po["reg"] in ("front", "cFL", "cFR")
                m.poly_clean(pts, STEPE if door else (DASH if front else INTW), (0, 0, 1))
            else:          # header, faces down
                m.poly_clean(pts, INTW, (0, 0, -1))
    # vertical jambs at outline samples where open / solid changes
    for i in range(n):
        ip = (i - 1) % n
        po, pi_ = P[i], Q[i]
        t = Vector((po["t"][0], po["t"][1], 0.0))
        for j in range(j0, j1):
            a_open, b_open = is_open(ip, j), is_open(i, j)
            if a_open == b_open:
                continue
            face_dir = t if b_open else -t
            pts = [vert(po, zl[j]), vert(pi_, zl[j]), vert(pi_, zl[j + 1]), vert(po, zl[j + 1])]
            m.poly_clean(pts, INTW, face_dir)


def arch_liners(m, lod):
    """Black liner inside each wheel arch (from the side skin 0.42 m inward), faces toward the wheel; vertical ends down to the skirt."""
    na = 12 if lod == 0 else 6
    for ya in (Y_FA, Y_RA):
        prof = [(ya - ARCH_R, Z_BOT)]
        for k in range(na + 1):
            th = math.pi - math.pi * k / na
            prof.append((ya + ARCH_R * math.cos(th), TR + ARCH_R * math.sin(th)))
        prof.append((ya + ARCH_R, Z_BOT))
        for sg in (1, -1):
            xo, xi = sg * HW, sg * (HW - 0.42)
            for k in range(len(prof) - 1):
                (y0, z0), (y1, z1) = prof[k], prof[k + 1]
                mid = Vector((0, (y0 + y1) / 2, (z0 + z1) / 2))
                want = Vector((0, ya, TR)) - mid
                if k == 0:
                    want = Vector((0, 1, 0))
                elif k == len(prof) - 2:
                    want = Vector((0, -1, 0))
                m.poly_clean([(xo, y0, z0), (xo, y1, z1), (xi, y1, z1), (xi, y0, z0)], TRIM, want)
            # inner end wall of the arch tunnel (closes it towards the middle of the bus)
            ring = [(xi, y, z) for y, z in prof]
            m.poly_clean(ring, TRIM, (sg, 0, 0))


# ------------------------------------------------------------------------------------------------ exterior details
def front_y(z):
    return -HL + rake(z)


def exterior(m, lod):
    # bumpers
    for y, out in ((-HL - 0.035, -1), (HL + 0.03, 1)):
        m.rbox((0, y, 0.385), (2.0, 0.11, 0.25), 0.04, TRIM, segs=1)
    # number plates (IW_Car_Detail atlas)
    for y, out, z in ((-HL - 0.092, -1, 0.40), (HL + 0.006, 1, 0.80)):
        right = (1, 0, 0) if out < 0 else (-1, 0, 0)
        m.panel_n((0, y, z), right, (0, 0, 1), 0.33, 0.165, DET, uv=C.uvr("plate_white"))
    # headlamps: wide cluster in a black surround at the lower front corners (indicator at the outer end)
    for sg in (1, -1):
        cx = sg * 0.66
        y = front_y(0.70) - 0.006
        m.panel_n((cx, y + 0.002, 0.70), (1, 0, 0), (0, 0, 1), 0.36, 0.18, TRIM)
        u0, v0, u1, v1 = C.uvr("head_wide", C.CT.LAMPS)
        uv = (u0, v0, u1, v1) if sg > 0 else (u1, v0, u0, v1)
        m.panel_n((cx, y, 0.70), (1, 0, 0), (0, 0, 1), 0.32, 0.14, HEAD, uv=uv)
    # front grille slot and badge-free nose panel
    m.panel_n((0, front_y(0.70) - 0.004, 0.70), (1, 0, 0), (0, 0, 1), 0.70, 0.07, TRIM)
    # tail lamps: vertical clusters on the rear corners
    for sg in (1, -1):
        cx = sg * 0.74
        m.panel_n((cx, HL + 0.004, 0.86), (-1, 0, 0), (0, 0, 1), 0.18, 0.52, TRIM)
        u0, v0, u1, v1 = C.uvr("tail_vert", C.CT.LAMPS)
        m.panel_n((cx, HL + 0.006, 0.86), (-1, 0, 0), (0, 0, 1), 0.14, 0.48, TAIL, uv=(u0, v0, u1, v1))
    # high-level brake lamp over the rear window
    m.panel_n((0, HL + 0.004, 2.40), (-1, 0, 0), (0, 0, 1), 0.36, 0.04, TAIL, uv=C.uvr("brake3", C.CT.LAMPS))
    # engine louvres: rear panel (under the window) and the rear-left side intake
    nsl = 6 if lod == 0 else 0
    for k in range(nsl):
        z = 1.16 + k * 0.055
        m.rbox((0, HL + 0.012, z), (1.0, 0.02, 0.022), 0.006, TRIM)
    if lod == 0:
        for k in range(4):          # radiator intake low on the right (engine side), clear of the lettering
            z = 0.31 + k * 0.065
            m.rbox((-HW - 0.01, 3.0, z), (0.02, 0.46, 0.026), 0.006, TRIM)
    else:
        m.panel_n((0, HL + 0.004, 1.30), (-1, 0, 0), (0, 0, 1), 1.0, 0.32, TRIM)
    # roof air-conditioner and a roof hatch
    m.rbox((0, 0.25, (ROOF + AC_TOP) / 2 - 0.005), (1.50, 2.70, AC_TOP - ROOF + 0.01), 0.05, ROOFM, segs=2 if lod == 0 else 1)
    if lod == 0:
        m.rbox((0, -1.75, ROOF + 0.025), (0.62, 0.62, 0.05), 0.02, ROOFM)
        for k in range(8):
            m.rbox((0.52 - k * 0.15, 0.25, AC_TOP + 0.002), (0.1, 2.3, 0.006), 0.002, TRIM)
    # front mirrors on long stalks (both sides) and the under-mirror on the left
    for sg in (1, -1):
        base = Vector((sg * (HW - 0.10), front_y(2.70) + 0.12, 2.70))
        p1 = Vector((sg * (HW + 0.06), -HL - 0.28, 2.62))
        p2 = Vector((sg * (HW + 0.14), -HL - 0.40, 2.30))
        if lod == 0:
            m.tube([base, base + Vector((0, -0.12, 0.02)), p1, p2], 0.018, 8, TRIM)
        else:
            m.cyl(base, p1, 0.02, 4, TRIM)
            m.cyl(p1, p2, 0.02, 4, TRIM)
        mc = Vector((sg * (HW + 0.15), -HL - 0.40, 2.06))
        m.rbox(mc, (0.07, 0.24, 0.40), 0.03, TRIM, R=rz(sg * 12))
        if lod == 0:
            nrm = rz(sg * 12) @ Vector((0, 1, 0))
            right = Vector((0, 0, 1)).cross(nrm) * -1
            m.panel_n(mc + nrm * 0.036, right, (0, 0, 1), 0.20, 0.36, MIRROR)
    if lod == 0:
        um = Vector((HW - 0.30, -HL - 0.22, 2.74))
        m.cyl(Vector((HW - 0.30, front_y(2.78) + 0.05, 2.78)), um, 0.012, 6, TRIM)
        m.rbox(um, (0.20, 0.10, 0.14), 0.03, TRIM)
        # wipers parked at the windscreen bottom
        for x0 in (-0.85, 0.05):
            a = Vector((x0, front_y(0.86) - 0.012, 0.86))
            b = Vector((x0 + 0.78, front_y(0.92) - 0.012, 0.92))
            m.cyl(a, b, 0.008, 4, TRIM)
        # door rubber seals around both openings (outside, flush frame)
        for (y0, y1) in (DOOR_F, DOOR_M):
            for y in (y0, y1):
                m.rbox((HW + 0.004, y, (DOOR_Z[0] + DOOR_Z[1]) / 2), (0.012, 0.02, DOOR_Z[1] - DOOR_Z[0]), 0.004, TRIM)
            m.rbox((HW + 0.004, (y0 + y1) / 2, DOOR_Z[1]), (0.012, y1 - y0, 0.02), 0.004, TRIM)
        # side indicator repeaters / marker lamps (amber, from the detail atlas) along the skirt
        for y in (-2.62, -0.40, 1.60, 3.10):
            for sg in (1, -1):
                if sg > 0 and in_ranges(y, [DOOR_F, DOOR_M]):
                    continue
                m.panel_n((sg * (HW + 0.004), y, 0.52), (0, sg, 0), (0, 0, 1), 0.07, 0.035, DET, uv=C.uvr("amber"))
    livery(m)


def livery(m):
    """Painted lettering (cut-out decal quads 2 mm proud of the skin)."""
    def side_decal(sg, yc, zc, w, h, key):
        right = (0, 1, 0) if sg > 0 else (0, -1, 0)
        m.panel_n((sg * (HW + 0.002), yc, zc), right, (0, 0, 1), w, h, LIV, uv=uvr(key, BTX.LIVERY))
    side_decal(1, -0.56, 0.90, 1.70, 0.2125, "side_main")
    side_decal(-1, 0.10, 0.90, 2.40, 0.30, "side_main")
    for sg in (1, -1):
        side_decal(sg, 2.98, 0.90, 0.56, 0.14, "city")
    m.panel_n((0, HL + 0.002, 0.98), (-1, 0, 0), (0, 0, 1), 1.12, 0.14, LIV, uv=uvr("side_main", BTX.LIVERY))


# ------------------------------------------------------------------------------------------------ doors
def slab(m, origin, U, Vv, N_, us, ws, kind, t, mat_out, mat_in, mat_edge):
    """Flat leaf made of a grid of cells: kind(i, j) -> 'solid' | 'glass'. Outer face at origin (normal N_), inner face t behind,
    glass panes set 12 mm in from the outer face (two-sided), jambs where solid meets glass, edges all round."""
    o, U, Vv, N_ = Vector(origin), Vector(U), Vector(Vv), Vector(N_)

    def P(u, w, d=0.0):
        return o + U * u + Vv * w - N_ * d
    for i in range(len(us) - 1):
        for j in range(len(ws) - 1):
            u0, u1, w0, w1 = us[i], us[i + 1], ws[j], ws[j + 1]
            k = kind(i, j)
            if k == "solid":
                m.poly([P(u0, w0), P(u1, w0), P(u1, w1), P(u0, w1)], mat_out, out=N_)
                m.poly([P(u0, w0, t), P(u1, w0, t), P(u1, w1, t), P(u0, w1, t)], mat_in, out=-N_)
            else:
                g = t * 0.4
                m.poly([P(u0, w0, g), P(u1, w0, g), P(u1, w1, g), P(u0, w1, g)], GLASS, out=N_)
                m.poly([P(u0, w0, g + 0.003), P(u1, w0, g + 0.003), P(u1, w1, g + 0.003), P(u0, w1, g + 0.003)], GLASS, out=-N_)
                # jambs towards solid neighbours (or the leaf edge)
                for (a, b, dirv) in (((u0, w0), (u1, w0), -Vv), ((u1, w0), (u1, w1), U), ((u1, w1), (u0, w1), Vv), ((u0, w1), (u0, w0), -U)):
                    m.poly([P(a[0], a[1]), P(b[0], b[1]), P(b[0], b[1], t), P(a[0], a[1], t)], mat_edge, out=-dirv)
    U0, U1, W0, W1 = us[0], us[-1], ws[0], ws[-1]
    for (a, b, dirv) in (((U0, W0), (U1, W0), -Vv), ((U1, W0), (U1, W1), U), ((U1, W1), (U0, W1), Vv), ((U0, W1), (U0, W0), -U)):
        m.poly([P(a[0], a[1]), P(b[0], b[1]), P(b[0], b[1], t), P(a[0], a[1], t)], mat_edge, out=dirv)


def door_leaf(name, y0, y1, hinge=None, sticker=None):
    """Door leaf filling the opening (5 mm gaps), cream frame, two glass panes, outer face flush with the skin."""
    m = BMB()
    g = 0.005
    ya, yb, za, zb = y0 + g, y1 - g, DOOR_Z[0] + g, DOOR_Z[1] - g
    fw = 0.065
    us = [0.0, fw, (yb - ya) - fw, yb - ya]
    ws = [0.0, 0.12, 0.98 - za, 1.08 - za, (zb - za) - 0.09, zb - za]
    kind = lambda i, j: "glass" if (i == 1 and j in (1, 3)) else "solid"  # noqa: E731
    slab(m, (HW, ya, za), (0, 1, 0), (0, 0, 1), (1, 0, 0), us, ws, kind, 0.035, CREAM, INTW, TRIM)
    # grab handle on the inside and a black rubber edge strip on the closing edge
    m.cyl((HW - 0.05, ya + 0.09, 0.95), (HW - 0.05, ya + 0.09, 1.65), 0.014, 8, POLE)
    for z in (0.95, 1.65):
        m.cyl((HW - 0.035, ya + 0.09, z), (HW - 0.05, ya + 0.09, z), 0.01, 6, POLE)
    m.rbox((HW - 0.0175, yb - 0.006, (za + zb) / 2), (0.04, 0.014, zb - za), 0.005, TRIM)
    if sticker:
        key, zc = sticker
        m.panel_n((HW + 0.002, (ya + yb) / 2, zc), (0, 1, 0), (0, 0, 1), 0.24, 0.12, LIV, uv=uvr(key, BTX.LIVERY))
    if name == "DoorMid_LOD0":
        m.panel_n((HW + 0.002, (ya + yb) / 2, 0.62), (0, 1, 0), (0, 0, 1), 0.52, 0.13, LIV, uv=uvr("nonstep", BTX.LIVERY))
    ob = m.to_object(name)
    if hinge is not None:
        V.set_origin(ob, hinge)
    else:
        V.set_origin(ob, (HW - 0.0175, (ya + yb) / 2, (za + zb) / 2))
    return ob


# ------------------------------------------------------------------------------------------------ interior
SEATS = [
    # id, x, y, cushion top z, yaw (Blender, deg; 0 = faces the front), floor under the feet, priority, kind
    ("bus_0", -0.74, -1.95, 0.98, 0, 0.56, True, "housing"),
    ("bus_1", 0.75, -1.12, 0.77, -90, FLOOR, True, "side"),
    ("bus_2", 0.75, -0.64, 0.77, -90, FLOOR, True, "side"),
    ("bus_3", 0.75, -0.16, 0.77, -90, FLOOR, True, "side"),
    ("bus_4", -0.74, -0.98, 0.77, 0, FLOOR, True, "fwd"),
    ("bus_5", -0.74, -0.20, 0.77, 0, FLOOR, False, "fwd"),
    ("bus_6", -0.74, 0.58, 0.77, 0, FLOOR, False, "fwd"),
    ("bus_7", -0.74, 1.34, 0.77, 0, FLOOR, False, "fwd"),
    ("bus_8", 0.74, 2.15, 1.14, 0, REAR_Z, False, "fwd"),
    ("bus_9", -0.74, 2.15, 1.14, 0, REAR_Z, False, "fwd"),
    ("bus_10", -0.69, 3.12, 1.34, 0, PLAT_Z, False, "bench"),
    ("bus_11", -0.23, 3.12, 1.34, 0, PLAT_Z, False, "bench"),
    ("bus_12", 0.23, 3.12, 1.34, 0, PLAT_Z, False, "bench"),
    ("bus_13", 0.69, 3.12, 1.34, 0, PLAT_Z, False, "bench"),
]
POLES = [(0.88, -2.46, FLOOR), (-0.40, -2.30, FLOOR), (0.46, -1.42, FLOOR), (-0.46, -0.59, FLOOR), (-0.46, 0.97, FLOOR),
         (0.88, 0.30, FLOOR), (0.88, 1.50, FLOOR), (0.40, 1.68, STEP_Z), (-0.40, 1.68, STEP_Z)]
# stop buttons: (centre of the housing back, normal of the button face)
BUTTONS = [((0.46, -1.42, 1.30), (0, 1, 0), "pole"), ((-0.46, -0.59, 1.30), (0, 1, 0), "pole"), ((-0.46, 0.97, 1.30), (0, 1, 0), "pole"),
           ((0.88, 0.30, 1.30), (-1, 0, 0), "pole"), ((0.40, 1.68, 1.45), (0, 1, 0), "pole"), ((-0.40, 1.68, 1.45), (0, 1, 0), "pole"),
           ((HW - T_WALL, -1.27, 1.30), (-1, 0, 0), "wall"), ((-(HW - T_WALL), 0.33, 1.25), (1, 0, 0), "wall"),
           ((-(HW - T_WALL), -1.07, 1.25), (1, 0, 0), "wall"), ((HW - T_WALL, 2.68, 1.50), (-1, 0, 0), "wall")]
WHEEL_C = Vector((-0.55, -3.06, 1.26))
WHEEL_N = Vector((0.0, 0.5, 0.866))
WHEEL_RAD = 0.22
DRIVER_SEAT = (-0.55, -2.66, 0.93, 0.48)          # x, y, cushion top, platform
FAREBOX = (0.0, -2.59)                            # base centre (x, y), on the floor
IC_POS = Vector((0.07, -2.43, 1.21))


def seat(m, x, y, zc, yaw, floor_z, fabric, kind, w=0.44):
    """One seat in its local frame (faces local -Y), rotated by yaw about Z: cushion, back, plastic shell, pedestal, grab handle."""
    R = rz(yaw)
    c = Vector((x, y, 0.0))

    def P(px, py, pz):
        return R @ Vector((px, py, pz)) + c
    m.rbox(P(0, 0, zc - 0.05), (w, 0.43, 0.10), 0.035, fabric, R=R, segs=1)
    back_h = 0.50 if kind != "side" else 0.42
    m.rbox(P(0, 0.235, zc + 0.04 + back_h / 2), (w, 0.07, back_h), 0.03, fabric, R=R @ rx(-8), segs=1)
    if kind in ("fwd", "housing"):
        m.rbox(P(0, 0.285, zc + 0.02 + back_h / 2), (w + 0.012, 0.03, back_h + 0.06), 0.012, SHELL, R=R @ rx(-8))
        hz = zc + 0.06 + back_h
        m.tube([P(-w / 2 + 0.06, 0.30, hz - 0.06), P(-w / 2 + 0.08, 0.31, hz + 0.02), P(w / 2 - 0.08, 0.31, hz + 0.02),
                P(w / 2 - 0.06, 0.30, hz - 0.06)], 0.012, 6, POLE)
    if kind == "side":
        m.rbox(P(0, 0.30, zc - 0.16), (w * 0.6, 0.08, 0.16), 0.01, FRAMEM, R=R)          # wall bracket
    elif zc - 0.10 - floor_z > 0.05:
        h = zc - 0.10 - floor_z
        m.rbox(P(0, 0.02, floor_z + h / 2), (0.10, 0.30, h), 0.01, FRAMEM, R=R)
    if kind == "housing":
        m.rbox(P(0, -0.42, floor_z - 0.015), (w, 0.26, 0.03), 0.008, FRAMEM, R=R)       # footrest


def floor_and_steps(m):
    xw = HW - T_WALL
    # low floor from the dashboard to the rear step (front corners hidden under the dash)
    m.poly([(xw, -3.40, FLOOR), (xw, Y_STEP0, FLOOR), (-xw, Y_STEP0, FLOOR), (-xw, -3.40, FLOOR)], FLOORM, out=(0, 0, 1))
    m.poly([(xw, Y_STEP0, FLOOR), (xw, Y_STEP0, STEP_Z), (-xw, Y_STEP0, STEP_Z), (-xw, Y_STEP0, FLOOR)], FLOORM, out=(0, -1, 0))
    m.poly([(xw, Y_STEP0, STEP_Z), (xw, Y_STEP1, STEP_Z), (-xw, Y_STEP1, STEP_Z), (-xw, Y_STEP0, STEP_Z)], FLOORM, out=(0, 0, 1))
    m.poly([(xw, Y_STEP1, STEP_Z), (xw, Y_STEP1, REAR_Z), (-xw, Y_STEP1, REAR_Z), (-xw, Y_STEP1, STEP_Z)], FLOORM, out=(0, -1, 0))
    m.poly([(xw, Y_STEP1, REAR_Z), (xw, Y_PLAT, REAR_Z), (-xw, Y_PLAT, REAR_Z), (-xw, Y_STEP1, REAR_Z)], FLOORM, out=(0, 0, 1))
    m.poly([(xw, Y_PLAT, REAR_Z), (xw, Y_PLAT, PLAT_Z), (-xw, Y_PLAT, PLAT_Z), (-xw, Y_PLAT, REAR_Z)], FLOORM, out=(0, -1, 0))
    m.poly([(xw, Y_PLAT, PLAT_Z), (xw, HL - RC, PLAT_Z), (xw - 0.05, HL - T_WALL - 0.02, PLAT_Z), (-xw + 0.05, HL - T_WALL - 0.02, PLAT_Z),
            (-xw, HL - RC, PLAT_Z), (-xw, Y_PLAT, PLAT_Z)], FLOORM, out=(0, 0, 1))
    # yellow nosing strips on every step edge
    for y, z in ((Y_STEP0, STEP_Z), (Y_STEP1, REAR_Z), (Y_PLAT, PLAT_Z)):
        m.poly([(xw, y, z + 0.002), (xw, y + 0.05, z + 0.002), (-xw, y + 0.05, z + 0.002), (-xw, y, z + 0.002)], STEPE, out=(0, 0, 1))
        m.poly([(xw, y - 0.001, z - 0.03), (xw, y - 0.001, z), (-xw, y - 0.001, z), (-xw, y - 0.001, z - 0.03)], STEPE, out=(0, -1, 0))


def housing(m, ya, zb, zt, sg):
    """Wheel housing box inside the cabin (top, inner side, front and back faces)."""
    xo, xi = sg * (HW - T_WALL), sg * (HW - 0.45)
    y0, y1 = ya - 0.52, ya + 0.52
    m.poly([(xo, y0, zt), (xi, y0, zt), (xi, y1, zt), (xo, y1, zt)], FLOORM, out=(0, 0, 1))
    m.poly([(xi, y0, zb), (xi, y1, zb), (xi, y1, zt), (xi, y0, zt)], INTW, out=(-sg, 0, 0))
    m.poly([(xo, y0, zb), (xi, y0, zb), (xi, y0, zt), (xo, y0, zt)], INTW, out=(0, -1, 0))
    m.poly([(xo, y1, zb), (xi, y1, zb), (xi, y1, zt), (xo, y1, zt)], INTW, out=(0, 1, 0))
    m.poly([(xi, y0, zt + 0.002), (xi + sg * 0.04, y0, zt + 0.002), (xi + sg * 0.04, y1, zt + 0.002), (xi, y1, zt + 0.002)], STEPE, out=(0, 0, 1))


def interior(m):
    floor_and_steps(m)
    for sg in (1, -1):
        housing(m, Y_FA, FLOOR, 0.90, sg)
        housing(m, Y_RA, REAR_Z, PLAT_Z, sg)
    # ceiling (headliner) and its lamps / rails
    xw = HW - T_WALL
    Q = [s for s in perimeter(T_WALL, 0)]
    m.poly([Vector((s["p"][0], s["p"][1] + rake(CEIL) * s["w"], CEIL)) for s in Q], HEADL, out=(0, 0, -1))
    for sg in (1, -1):
        x = sg * 0.70
        m.box((x, 0.05, CEIL - 0.013), (0.12, 5.7, 0.026), INTW, top=False, bottom=False)
        m.poly([(x - 0.05, -2.80, CEIL - 0.027), (x + 0.05, -2.80, CEIL - 0.027), (x + 0.05, 2.90, CEIL - 0.027), (x - 0.05, 2.90, CEIL - 0.027)],
               LAMPC, out=(0, 0, -1))
        # side air ducts along the top of the windows
        m.box((sg * (xw - 0.07), 0.05, CEIL - 0.06), (0.14, 6.3, 0.12), INTW, top=False, bottom=True,
              mats={"left": INTW if sg > 0 else None, "right": None if sg > 0 else INTW, "front": INTW, "back": INTW, "bottom": INTW})
    # dashboard, driver's area
    m.box((0.0, -3.33, 0.585), (2 * xw, 0.22, 0.51), DASH, top=True)
    m.box((-0.42, -3.17, 0.60), (1.14, 0.12, 0.54), DASH, top=True)
    m.rbox((-0.55, -3.16, 0.96), (0.80, 0.30, 0.24), 0.04, DASH, R=rx(18))                     # instrument binnacle
    pn = rx(18) @ Vector((0, 1, 0))
    m.panel_n(Vector((-0.55, -3.16, 0.96)) + pn * 0.152, (1, 0, 0), rx(18) @ Vector((0, 0, 1)), 0.56, 0.28, INTDEC,
              uv=uvr("dash_panel", BTX.INTERIOR))
    m.box((-0.575, -2.76, (FLOOR + DRIVER_SEAT[3]) / 2), (0.83, 0.88, DRIVER_SEAT[3] - FLOOR), FLOORM, top=True)
    # steering column and wheel
    m.cyl(WHEEL_C - WHEEL_N * 0.02, WHEEL_C - WHEEL_N * 0.40, 0.04, 8, DASH)
    u = Vector((1, 0, 0))
    v = WHEEL_N.cross(u)
    ring = [WHEEL_C + (u * math.cos(2 * math.pi * k / 20) + v * math.sin(2 * math.pi * k / 20)) * WHEEL_RAD for k in range(21)]
    m.tube(ring, 0.017, 6, DASH)
    for a in (90, 210, 330):
        d = u * math.cos(math.radians(a)) + v * math.sin(math.radians(a))
        m.cyl(WHEEL_C, WHEEL_C + d * (WHEEL_RAD - 0.01), 0.012, 5, DASH)
    m.cyl(WHEEL_C - WHEEL_N * 0.02, WHEEL_C + WHEEL_N * 0.02, 0.06, 10, DASH)
    # driver's seat (high back, headrest) and the partition with its pole behind
    x, y, zc, pz = DRIVER_SEAT
    m.rbox((x, y, zc - 0.05), (0.50, 0.48, 0.10), 0.04, DASH)
    m.rbox((x, y + 0.27, zc + 0.36), (0.50, 0.09, 0.66), 0.04, DASH, R=rx(-12))
    m.rbox((x, y + 0.36, zc + 0.78), (0.28, 0.08, 0.18), 0.03, DASH, R=rx(-12))
    m.cyl((x, y, pz), (x, y, zc - 0.10), 0.05, 8, FRAMEM)
    m.box((-0.70, -2.30, 0.80), (0.58, 0.04, 0.94), INTW, top=True, bottom=False)
    # grab poles, ceiling rails with straps
    for px, py, pz in POLES:
        m.cyl((px, py, pz), (px, py, CEIL), 0.0175, 8, POLE, cap1=False)
        m.cyl((px, py, pz), (px, py, pz + 0.02), 0.03, 8, FRAMEM, cap1=True)
    for sg in (1, -1):
        x = sg * 0.45
        m.cyl((x, -2.25, 2.14), (x, 2.75, 2.14), 0.015, 8, POLE, cap0=True, cap1=True)
        for yy in (-2.05, -0.65, 0.75, 2.15):
            m.cyl((x, yy, 2.14), (x, yy, CEIL), 0.012, 6, POLE, cap1=False)
        for k in range(9):
            yy = -1.90 + 0.40 * k
            strap(m, x, yy, sg)
    # grab rail along the front-left wheel housing and across the front door
    m.cyl((HW - 0.12, -2.40, 1.08), (HW - 0.12, -1.48, 1.08), 0.014, 8, POLE, cap0=True, cap1=True)
    for yy in (-2.40, -1.48):
        m.cyl((HW - 0.12, yy, 1.08), (HW - T_WALL, yy, 1.08), 0.012, 6, POLE)
    # seats
    for sid, sx, sy, zc, yaw, fz, pri, kind in SEATS:
        if kind == "bench":
            continue
        seat(m, sx, sy, zc, yaw, fz, SEAT_PRI if pri else SEAT_STD, kind)
    bench(m)
    # fixed interior signs: NextStop housing (display is its own object), sign housings behind the LED quads
    m.rbox((0.25, -3.29, 2.32), (0.82, 0.07, 0.15), 0.015, TRIM)
    m.rbox((HW - 0.042, -1.87, 2.12), (0.04, 1.02, 0.17), 0.01, TRIM)
    m.rbox((0.0, HL - 0.042, 2.20), (0.86, 0.04, 0.15), 0.01, TRIM)
    # window stickers inside: priority seats (on the glass, facing in)
    for (pos, nx) in (((HW - 0.007, -0.64, 1.62), -1), ((-(HW - 0.007), -1.62, 1.66), 1), ((-(HW - 0.007), -0.62, 1.62), 1)):
        right = (0, -1, 0) if nx < 0 else (0, 1, 0)
        m.panel_n(pos, right, (0, 0, 1), 0.20, 0.20, INTDEC, uv=uvr("priority", BTX.INTERIOR))
    # "つぎ とまります" labels next to two pole buttons
    for pos in ((0.46, -1.402, 1.44), (-0.46, -0.572, 1.44)):
        m.panel_n(pos, (-1, 0, 0), (0, 0, 1), 0.08, 0.08, INTDEC, uv=uvr("button_label", BTX.INTERIOR))


def strap(m, x, y, sg):
    """Hanging strap: band from the rail, triangular handle (priority-area handles yellow)."""
    top, low = 2.13, 1.90
    m.box((x, y, (top + low) / 2), (0.006, 0.03, top - low), STRAP, top=False, bottom=False)
    mat = POLE if (sg > 0 and y < 0.30) else STRAP
    a, b, c = Vector((x, y, low)), Vector((x, y - 0.065, low - 0.12)), Vector((x, y + 0.065, low - 0.12))
    m.tube([a, b, c, a], 0.010, 5, mat)


def bench(m):
    """Rear bench (four places) on the engine platform: one long cushion and back, priority-free."""
    y, zc = 3.12, 1.34
    xw = 0.92
    m.rbox((0, y, zc - 0.05), (2 * xw, 0.43, 0.10), 0.035, SEAT_STD, segs=1)
    m.rbox((0, y + 0.245, zc + 0.30), (2 * xw, 0.07, 0.52), 0.03, SEAT_STD, R=rx(-8), segs=1)
    m.box((0, y + 0.02, (PLAT_Z + zc - 0.10) / 2), (2 * xw, 0.36, zc - 0.10 - PLAT_Z), INTW, top=False)
    for x in (-0.46, 0.0, 0.46):
        m.rbox((x, y - 0.02, zc + 0.01), (0.03, 0.40, 0.02), 0.008, FRAMEM)


def sign_quads(objs):
    """LED quads: SignFront (above the windscreen), SignSide (left, behind the front door, inside the glass), SignRear (rear window top),
    NextStop (inside above the windscreen, facing the passengers). UVs on their authored atlas row."""
    rows = BTX.DEST_ROWS
    pitch = 1.0 / BTX.ROWS

    def row_uv(r):
        return (0.002, 1.0 - (r + 1) * pitch + 0.004, 0.998, 1.0 - r * pitch - 0.004)
    a = RAKE / (WALL_TOP - WS_BOT)
    up = Vector((0, a, 1)).normalized()
    specs = [
        ("SignFront_LOD0", Vector((0, front_y(2.62) - 0.006, 2.62)), Vector((1, 0, 0)), up, 1.60, 0.20, DEST, 0),
        ("SignSide_LOD0", Vector((HW - 0.012, -1.87, 2.12)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.96, 0.12, DEST, 0),
        ("SignRear_LOD0", Vector((0, HL - 0.012, 2.20)), Vector((-1, 0, 0)), Vector((0, 0, 1)), 0.80, 0.10, DEST, 0),
        ("NextStop_LOD0", Vector((0.25, -3.252, 2.32)), Vector((-1, 0, 0)), Vector((0, 0, 1)), 0.72, 0.09, NEXT, 3),
    ]
    out = []
    for name, c, right, upv, w, h, mat, r in specs:
        m = BMB()
        m.panel_n(c, right, upv, w, h, mat, uv=row_uv(r))
        ob = V.set_origin(m.to_object(name), c)
        objs.append(ob)
        normal = right.cross(upv).normalized()
        out.append({"name": name, "pos": vs(c), "normal": vs(normal), "size": [w, h], "material": mat, "authoredRow": r,
                    "authoredCell": rows[r][0]})
    return out


def stop_buttons(objs):
    res = []
    for i, (p, n, kind) in enumerate(BUTTONS):
        m = BMB()
        p, n = Vector(p), Vector(n)
        base = p + n * (0.0175 if kind == "pole" else 0.0)
        hc = base + n * 0.0175
        R = rz(math.degrees(math.atan2(-n.x, n.y)))        # local +Y -> n
        m.rbox(hc, (0.07, 0.035, 0.095), 0.01, BTNH, R=R)
        face = hc + n * 0.0185
        m.disc(face, n, 0.022, 14, BTN, depth=0.006, rim_mat=BTNH)
        name = "StopButton_%d" % i
        ob = V.set_origin(m.to_object(name), face)
        objs.append(ob)
        res.append({"name": name, "pos": vs(face), "normal": vs(n), "mount": kind})
    return res


def farebox(objs):
    x, y = FAREBOX
    m = BMB()
    m.rbox((x, y, (FLOOR + 1.00) / 2), (0.28, 0.30, 1.00 - FLOOR), 0.02, FARE)
    m.rbox((x, y + 0.01, 1.05), (0.30, 0.30, 0.10), 0.03, FARE, R=rx(12))
    m.rbox((x, y + 0.05, 1.105), (0.16, 0.12, 0.012), 0.004, TRIM, R=rx(12))                      # coin tray / slot
    m.panel_n((x, y + 0.152, 0.84), (-1, 0, 0), (0, 0, 1), 0.24, 0.24, INTDEC, uv=uvr("farebox_front", BTX.INTERIOR))
    ob = V.set_origin(m.to_object("FareBox_LOD0"), (x, y, FLOOR))
    objs.append(ob)
    m = BMB()
    m.cyl((IC_POS.x, IC_POS.y - 0.05, 1.10), (IC_POS.x, IC_POS.y - 0.03, IC_POS.z - 0.03), 0.02, 8, FARE)
    R = rx(-35)
    m.rbox(IC_POS, (0.14, 0.035, 0.12), 0.012, FARE, R=R)
    n = R @ Vector((0, 1, 0))
    m.panel_n(IC_POS + n * 0.0185, (-1, 0, 0), R @ Vector((0, 0, 1)), 0.12, 0.10, INTDEC, uv=uvr("ic_face", BTX.INTERIOR))
    ob = V.set_origin(m.to_object("ICReader_LOD0"), IC_POS + n * 0.0185)
    objs.append(ob)
    return {"object": "FareBox_LOD0", "pos": vs((x, y, FLOOR)), "slot": vs((x, y + 0.05, 1.11)), "faces": vs((0, 1, 0))}, \
           {"object": "ICReader_LOD0", "pos": vs(IC_POS + n * 0.0185), "normal": vs(n)}


# ------------------------------------------------------------------------------------------------ figures (own low-poly people)
def figure(name, hip, yaw, floor_z, mats, pose="lap", head_yaw=0.0, head_pitch=0.0, hair="short", hands_world=None, cap=False,
           skirt=False):
    """Seated person: hip = cushion point under the pelvis, local frame faces -Y, rotated by yaw. mats = dict skin, hair, top, legs,
    shoe, hand (gloves). Short sleeves. Origin = hip."""
    m = BMB()
    R = rz(yaw)
    hp = Vector(hip)

    def P(x, y, z):
        return R @ Vector((x, y, z)) + hp
    sk, top, legs, shoe = mats["skin"], mats["top"], mats["legs"], mats["shoe"]
    hand = mats.get("hand", sk)
    hf = floor_z - hp.z
    m.rbox(P(0, 0.0, 0.09), (0.34, 0.25, 0.16), 0.06, legs, R=R, segs=2)
    for sx in (1, -1):
        hj, kn = P(sx * 0.095, 0.0, 0.09), P(sx * 0.105, -0.42, 0.11)
        V.limb(m, hj, kn, 0.075, 0.058, legs)
        an = P(sx * 0.11, -0.48, hf + 0.09)
        V.limb(m, kn, an, 0.052, 0.04, sk if skirt else legs)
        m.rbox(P(sx * 0.11, -0.55, hf + 0.04), (0.09, 0.24, 0.075), 0.025, shoe, R=R)
    if skirt:
        m.rbox(P(0, -0.20, 0.10), (0.36, 0.40, 0.08), 0.03, legs, R=R)
    tr = R @ rx(-6)
    m.rbox(P(0, 0.05, 0.36), (0.36, 0.22, 0.46), 0.07, top, R=tr, segs=2)
    m.rbox(P(0, 0.07, 0.56), (0.42, 0.20, 0.09), 0.04, top, R=tr)
    m.cyl(P(0, 0.08, 0.59), P(0, 0.08, 0.67), 0.05, 8, sk)
    hr = 0.105
    hc = P(0, 0.075, 0.765)
    HR = R @ rz(head_yaw) @ rx(-head_pitch)
    m.rbox(hc, (hr * 1.7, hr * 1.95, hr * 2.1), hr * 0.8, sk, R=HR, segs=2)
    hm = mats["hair"]
    if cap:
        m.rbox(hc + HR @ Vector((0, 0.01, hr * 0.62)), (hr * 1.95, hr * 2.15, hr * 0.9), hr * 0.4, hm, R=HR, segs=2)
        m.rbox(hc + HR @ Vector((0, -hr * 1.05, hr * 0.50)), (hr * 1.6, hr * 0.9, 0.012), 0.005, hm, R=HR @ rx(-12))
    else:
        m.rbox(hc + HR @ Vector((0, 0.015, hr * 0.42)), (hr * 1.85, hr * 2.05, hr * 1.35), hr * 0.65, hm, R=HR, segs=2)
        if hair == "bob":
            m.rbox(hc + HR @ Vector((0, 0.04, -hr * 0.15)), (hr * 1.9, hr * 1.7, hr * 1.4), hr * 0.5, hm, R=HR, segs=2)
        elif hair == "perm":
            m.rbox(hc + HR @ Vector((0, 0.02, hr * 0.3)), (hr * 2.05, hr * 2.15, hr * 1.6), hr * 0.75, hm, R=HR, segs=2)
    for sx in (1, -1):
        sh = P(sx * 0.19, 0.07, 0.55)
        if hands_world is not None:
            hw_ = Vector(hands_world[0 if sx > 0 else 1])
            el = (sh + hw_) / 2 + Vector((0, 0, -0.10)) + R @ Vector((sx * 0.06, 0.0, 0.0))
        elif pose == "phone":
            el, hw_ = P(sx * 0.21, -0.05, 0.31), P(sx * 0.045, -0.27, 0.42)
        elif pose == "bag":
            el, hw_ = P(sx * 0.22, -0.04, 0.30), P(sx * 0.10, -0.27, 0.30)
        else:
            el, hw_ = P(sx * 0.22, -0.02, 0.32), P(sx * 0.13, -0.25, 0.19)
        mid = sh.lerp(el, 0.45)
        V.limb(m, sh, mid, 0.052, 0.048, top)
        V.limb(m, mid, el, 0.042, 0.038, sk)
        V.limb(m, el, hw_, 0.037, 0.03, sk)
        m.rbox(hw_ + (hw_ - el).normalized() * 0.04, (0.055, 0.085, 0.045), 0.018, hand, R=R)
    if pose == "phone":
        m.rbox(P(0, -0.30, 0.45), (0.075, 0.01, 0.15), 0.006, PHONE, R=R @ rx(-55))
    elif pose == "bag":
        m.rbox(P(0, -0.24, 0.27), (0.34, 0.13, 0.22), 0.03, BAG, R=R)
        m.tube([P(-0.08, -0.24, 0.38), P(-0.05, -0.24, 0.46), P(0.05, -0.24, 0.46), P(0.08, -0.24, 0.38)], 0.008, 5, BAG)
    ob = V.set_origin(m.to_object(name), hp)
    return ob


def figures(objs, seats_info):
    # driver: hands at ten-to-two on the wheel rim
    u = Vector((1, 0, 0))
    v = WHEEL_N.cross(u)
    hands = []
    for sx in (1, -1):        # +X = the driver's left hand; -v = twelve o'clock on the rim seen from the seat
        hands.append(WHEEL_C + (-v * math.cos(math.radians(55)) + u * sx * math.sin(math.radians(55))) * WHEEL_RAD)
    x, y, zc, pz = DRIVER_SEAT
    drv = figure("Driver_LOD0", (x, y + 0.06, zc), 0.0, pz, {"skin": SKIN_A, "hair": U_NAVY, "top": U_SHIRT, "legs": U_NAVY, "shoe": SHOE,
                                                             "hand": GLOVE}, hands_world=hands, cap=True, head_pitch=4.0)
    objs.append(drv)
    sd = {s[0]: s for s in SEATS}
    pas = [("Passenger_0", "bus_2", {"skin": SKIN_B, "hair": HAIR_G, "top": CL_BEIGE, "legs": CL_GREY, "shoe": SHOE}, "bag", 0.0, 6.0, "perm", False),
           ("Passenger_1", "bus_5", {"skin": SKIN_A, "hair": HAIR, "top": CL_WHITE, "legs": CL_DENIM, "shoe": SHOE}, "phone", 0.0, 30.0, "short", False),
           ("Passenger_2", "bus_8", {"skin": SKIN_A, "hair": HAIR, "top": CL_SAGE, "legs": CL_NAVY, "shoe": SHOE}, "lap", 38.0, -4.0, "bob", True)]
    out = []
    for name, sid, mats, pose, hy, hpch, hair, skirt in pas:
        _, sx, sy, zc, yaw, fz, pri, kind = sd[sid]
        hip = rz(yaw) @ Vector((0, 0.06, 0)) + Vector((sx, sy, zc))
        objs.append(figure(name, hip, yaw, fz, mats, pose=pose, head_yaw=hy, head_pitch=hpch, hair=hair, skirt=skirt))
        out.append({"name": name, "seat": sid})
    return {"object": "Driver_LOD0", "hip": vs((x, y + 0.06, zc))}, out


# ------------------------------------------------------------------------------------------------ LODs, wheels
def body_lod2():
    m = BMB(lod=1)
    m.box((0, 0, (Z_BOT + BELT) / 2), (W, L, BELT - Z_BOT), CREAM, top=False)
    m.box((0, 0.03, (BELT + WIN_TOP) / 2), (W - 0.02, L - 0.06, WIN_TOP - BELT), GLASS_LOD, top=False)
    m.box((0, 0, (WIN_TOP + ROOF) / 2), (W, L, ROOF - WIN_TOP), CREAM, top=True)
    return m.to_object("Body_LOD2")


class WheelStub:
    """Just enough of streets_cars.Car for Car.wheel(): the tyre / steel wheel of the U1 cars at bus size."""

    def __init__(self, lod):
        self.m = C.CarMB()
        self.m.lod = lod
        self.lod = lod
        self.tr, self.tw, self.rr, self.track, self.zc = TR, TW, RR, TRACK, TR

    def Y(self, d):
        return d


def wheel(side, lod):
    st = WheelStub(lod)
    sg = 1 if side == "L" else -1
    C.Car.wheel(st, Y_FA, sg, 0.0, "steel_silver")
    if lod == 0:      # hub cap dome and 8 wheel nuts on the outer face
        cen = Vector((sg * (TRACK / 2 + TW / 2 - 0.03), Y_FA, TR))
        st.m.cyl(cen - Vector((sg * 0.01, 0, 0)), cen + Vector((sg * 0.02, 0, 0)), 0.085, 12, DET, cap1=True)
        for k in range(8):
            a = 2 * math.pi * k / 8
            p = cen + Vector((0, math.cos(a) * 0.115, math.sin(a) * 0.115))
            st.m.cyl(p - Vector((sg * 0.005, 0, 0)), p + Vector((sg * 0.018, 0, 0)), 0.013, 6, DET, cap1=True)
    ob = st.m.to_object("Wheel%s_LOD%d" % (side, lod))
    return V.set_origin(ob, (sg * TRACK / 2, Y_FA, TR))


# ------------------------------------------------------------------------------------------------ checks
BACK_HITS = []
def wheel_check(ob, sg):
    """streets_cars.wheel_winding for one wheel object (rays from outside onto the outer face, the inner sidewall band, the tread)."""
    from mathutils.bvhtree import BVHTree
    me, mw = ob.data, ob.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    t = BVHTree.FromPolygons(verts, [list(p.vertices) for p in me.polygons])
    ax, up = Vector((sg, 0, 0)), Vector((0, 0, 1))
    cen = Vector((sg * TRACK / 2, Y_FA, TR))
    side = Vector((0, 1, 0))
    tests = []
    for k in range(10):
        r = TR * k / 10
        for ang in range(0, 360, 30):
            off = side * (r * math.cos(math.radians(ang))) + up * (r * math.sin(math.radians(ang)))
            tests.append((cen + off + ax * 0.5, -ax))
            if RR + 0.03 < r < TR - 0.02:
                tests.append((cen + off - ax * 0.5, ax))
    for ang in range(0, 360, 20):
        dv = side * math.cos(math.radians(ang)) + up * math.sin(math.radians(ang))
        for a in (-0.4, 0.0, 0.4):
            tests.append((cen + dv * (TR + 0.3) + ax * (a * TW / 2), -dv))
    fr = bk = 0
    for o, d in tests:
        hit = t.ray_cast(o, d, 2.0)
        if hit[0] is None:
            continue
        if hit[1].dot(d) < 0:
            fr += 1
        else:
            bk += 1
    return round(fr / max(1, fr + bk), 3)


def ob_mat(ob, fi):
    p = ob.data.polygons[fi]
    return ob.data.materials[p.material_index].name


def winding_check(ob, inside_points=None):
    """Ray test: rays from outside the bus towards it must hit a front face first (fraction returned); with inside_points, rays from
    inside the cabin outward must hit a front face too (inner skin, two-sided glass)."""
    from mathutils.bvhtree import BVHTree
    me, mw = ob.data, ob.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    t = BVHTree.FromPolygons(verts, [list(p.vertices) for p in me.polygons])
    tests = []
    for zi in range(6):
        z = 0.45 + zi * 0.45
        for k in range(28):
            y = -HL + 0.2 + (L - 0.4) * k / 27
            tests.append((Vector((4.0, y, z)), Vector((-1, 0, 0))))
            tests.append((Vector((-4.0, y, z)), Vector((1, 0, 0))))
        for k in range(9):
            x = -HW + 0.2 + (W - 0.4) * k / 8
            tests.append((Vector((x, -6.0, z)), Vector((0, 1, 0))))
            tests.append((Vector((x, 6.0, z)), Vector((0, -1, 0))))
    for k in range(40):
        tests.append((Vector((-0.9 + 1.8 * (k % 8) / 7, -3.0 + 6.0 * (k // 8) / 4, 5.0)), Vector((0, 0, -1))))
    res = {}
    fr = bk = 0
    for o, d in tests:
        hit = t.ray_cast(o, d, 20.0)
        if hit[0] is None:
            continue
        if hit[1].dot(d) < 0:
            fr += 1
        else:
            bk += 1
            BACK_HITS.append((tuple(round(c, 2) for c in o), tuple(round(c, 2) for c in hit[0]), hit[2]))
    res["outside"] = round(fr / max(1, fr + bk), 3)
    if inside_points:
        fr = bk = 0
        for c in inside_points:
            for k in range(36):
                a = 2 * math.pi * k / 36
                for el in (-0.3, 0.0, 0.4):
                    d = Vector((math.cos(a), math.sin(a), el)).normalized()
                    hit = t.ray_cast(Vector(c), d, 20.0)
                    if hit[0] is None:
                        continue
                    if hit[1].dot(d) < 0:
                        fr += 1
                    else:
                        bk += 1
        res["inside"] = round(fr / max(1, fr + bk), 3)
    return res


# ------------------------------------------------------------------------------------------------ main
BTX = None


def main():
    global BTX
    args = sys.argv[1:]
    import bus_textures
    BTX = bus_textures
    if "--notex" not in args:
        bus_textures.main()
    os.makedirs(OUT, exist_ok=True)
    wlib.reset_scene()
    S.clear_objects()
    objs = []
    m0 = BMB(0)
    shell(m0, 0)
    exterior(m0, 0)
    interior(m0)
    b0 = m0.to_object("Body_LOD0")
    m1 = BMB(1)
    shell(m1, 1)
    exterior(m1, 1)
    b1 = m1.to_object("Body_LOD1")
    b2 = body_lod2()
    objs += [b0, b1, b2]
    for lod in (0, 1):
        for side in ("L", "R"):
            objs.append(wheel(side, lod))
    hinge = (HW, DOOR_F[0] + 0.005, DOOR_Z[0] + 0.005)
    objs.append(door_leaf("DoorFront_LOD0", DOOR_F[0], DOOR_F[1], hinge=hinge, sticker=("exit", 1.62)))
    dm = door_leaf("DoorMid_LOD0", DOOR_M[0], DOOR_M[1], sticker=("entry", 1.62))
    objs.append(dm)
    signs = sign_quads(objs)
    buttons = stop_buttons(objs)
    fb, ic = farebox(objs)
    drv, pas = figures(objs, None)

    # ---- checks
    cabin = [(0.3, -2.0, 1.5), (0.0, 0.0, 1.5), (0.2, 1.2, 1.6), (0.0, 2.4, 1.6), (-0.3, -0.8, 1.2)]
    wc0 = winding_check(b0, cabin)
    wc1 = winding_check(b1)
    for nm, wc in (("Body_LOD0", wc0), ("Body_LOD1", wc1)):
        wlib.log("bus", nm, "front-face fractions", wc)
        if min(wc.values()) < 0.97:
            for bh in BACK_HITS[:30]:
                print("  back hit from", bh[0], "at", bh[1], "mat", ob_mat(b0 if nm.endswith("0") else b1, bh[2]))
            raise SystemExit("%s: faces wound the wrong way (%s)" % (nm, wc))
    bpy.context.view_layer.update()
    for ob in objs[3:7]:
        w = wheel_check(ob, 1 if "WheelL" in ob.name else -1)
        wlib.log("bus", ob.name, "wheel front-face fraction", w)
        if w < 0.95:
            raise SystemExit("%s wound inwards" % ob.name)

    # ---- data
    heads, tails = V.lamp_centres(b0, HEAD), V.lamp_centres(b0, TAIL)
    wheels = []
    for dw in (Y_FA, Y_RA):
        for sg, side in ((1, "L"), (-1, "R")):
            wheels.append({"side": side, "pos": vs((sg * TRACK / 2, dw, TR)), "front": dw == Y_FA})
    info = {
        "note": "Generated by Tools/world/transit/bus_build.py (bus artist, Design/Transit/BUILD_PROMPT.md 11-12). Community bus Veh_Bus.fbx. "
                "All positions in VEHICLE space (x right, y up, z forward, origin = footprint centre on the ground; Blender (x, y, z) -> "
                "(-x, z, -y)). The kerb side is the LEFT (x < 0). Generated: do not edit.",
        "fbx": "Assets/Iwatsuki/Art/Traffic/Veh_Bus.fbx",
        "kind": "bus", "length": L, "width": W, "height": H, "wheelRadius": TR, "wheelbase": round(Y_RA - Y_FA, 3), "kei": False,
        "wheels": wheels, "lamps": {}, "indicators": [],
        "floor": {"low": FLOOR, "step": STEP_Z, "rear": REAR_Z, "platform": PLAT_Z, "ceiling": CEIL,
                  "lowFloorZ": [vs((0, Y_STEP0, 0))[2], vs((0, -3.40, 0))[2]], "stepZ": [vs((0, Y_STEP1, 0))[2], vs((0, Y_STEP0, 0))[2]],
                  "rearZ": [vs((0, Y_PLAT, 0))[2], vs((0, Y_STEP1, 0))[2]], "platformZ": [vs((0, HL - T_WALL, 0))[2], vs((0, Y_PLAT, 0))[2]]},
        "kneelDrop": 0.07,
    }
    for key, d in (("head", heads), ("tail", tails)):
        for side, v in d.items():
            info["lamps"][key + side] = vs(v["centre"])
    for key, d, front in (("head", heads, True), ("tail", tails, False)):
        for side, v in d.items():
            p = Vector((v["outer"], v["centre"].y, v["centre"].z))
            info["indicators"].append({"side": side, "front": front, "pos": vs(p)})
    mid_c = (HW - 0.0175, (DOOR_M[0] + DOOR_M[1]) / 2, (DOOR_Z[0] + DOOR_Z[1]) / 2)
    info["doors"] = {
        "front": {"object": "DoorFront_LOD0", "type": "swingOut", "side": "left", "pivot": vs(hinge),
                  "note": "origin = hinge on the leaf's front edge; closed = local rotation identity. Open: rotate about local +y by openAngle "
                          "degrees (Unity convention; the free rear edge swings out to the kerb side, -x).",
                  "hingeAxis": [0.0, 1.0, 0.0], "openAngle": 88.0, "openSeconds": 1.4,
                  "opening": {"centre": vs((HW, sum(DOOR_F) / 2, sum(DOOR_Z) / 2)), "width": round(DOOR_F[1] - DOOR_F[0], 3),
                              "height": round(DOOR_Z[1] - DOOR_Z[0], 3), "sill": FLOOR}, "use": "exit (pay at the fare box)"},
        "mid": {"object": "DoorMid_LOD0", "type": "plugSlide", "side": "left", "closedPos": vs(mid_c),
                "note": "origin = leaf centre. Open path (local offsets from closed, in order): step out to the kerb side, then slide forward "
                        "along the outside of the body. Close = the path reversed.",
                "openPath": [[0.0, 0.0, 0.0], [-0.065, 0.0, 0.0], [-0.065, 0.0, 1.12]], "openSeconds": [0.5, 1.5],
                "opening": {"centre": vs((HW, sum(DOOR_M) / 2, sum(DOOR_Z) / 2)), "width": round(DOOR_M[1] - DOOR_M[0], 3),
                            "height": round(DOOR_Z[1] - DOOR_Z[0], 3), "sill": FLOOR}, "use": "boarding (tap the IC card)"},
    }
    seats = []
    for sid, sx, sy, zc, yaw, fz, pri, kind in SEATS:
        R = rz(yaw)
        eye = R @ Vector((0, 0.04, 0)) + Vector((sx, sy, zc + 0.78))
        f = R @ Vector((0, -1, 0))
        ry = round(math.degrees(math.atan2(-f.x, -f.y)), 1) + 0.0
        seats.append({"id": sid, "eye": vs(eye), "restYaw": ry, "yawLimit": 120, "priority": pri,
                      "facing": "side" if kind == "side" else "forward", "cushion": vs((sx, sy, zc))})
    info["seats"] = seats
    info["boardPoint"] = vs((HW + 0.75, sum(DOOR_M) / 2, 0.0))
    info["exitPoint"] = vs((HW + 0.75, sum(DOOR_F) / 2, 0.0))
    info["boardStand"] = vs((0.55, sum(DOOR_M) / 2, FLOOR))
    info["exitStand"] = vs((0.45, -2.85, FLOOR))
    info["fareBox"] = fb
    info["icReader"] = ic
    info["stopButtons"] = {"material": BTN, "litMaterial": BTN_LIT, "buttons": buttons}
    info["signs"] = {"atlas": "Assets/Iwatsuki/Art/Textures/Transit_BusDest/Transit_BusDest_Color.png",
                     "atlasJson": "Assets/Iwatsuki/Art/Textures/Transit_BusDest/bus_atlas.json",
                     "rowPitchV": 1.0 / BTX.ROWS,
                     "howTo": "show atlas row r on a sign: renderer _MainTex_ST offset = (0, (authoredRow - r) * rowPitchV). The destination signs "
                              "share IW_Bus_DestSign, the next-stop display has its own IW_Bus_NextStop.",
                     "rows": {k: r for r, (k, _t, _k, _c) in enumerate(BTX.DEST_ROWS)},
                     "destination": {"dir0": 0, "dir1": 1, "outOfService": 2},
                     "nextStop": {"museum": 3, "honcho3": 4, "wards": 5, "station": 6, "stopping": 7},
                     "objects": signs}
    info["driver"] = drv
    info["passengers"] = pas
    info["lods"] = {"Body_LOD0": wlib.tri_count([b0]), "Body_LOD1": wlib.tri_count([b1]), "Body_LOD2": wlib.tri_count([b2])}
    info["checks"] = {"frontFaceLOD0": wc0, "frontFaceLOD1": wc1}

    path = os.path.join(OUT, "Veh_Bus.fbx")
    S.export(objs, path)
    with open(os.path.join(OUT, "Bus.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, ensure_ascii=False)
        f.write("\n")
    reg = {n: {k: v for k, v in S.REG[n].items() if not k.startswith("_")} for n in sorted(MATS)}
    with open(REG_PATH, "w", encoding="utf-8") as f:
        json.dump(reg, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    total = 0
    for ob in objs:
        n = wlib.tri_count([ob])
        total += n
        print("[bus] %-16s %6d tris  mats %s" % (ob.name, n, len(ob.data.materials)))
    print("[bus] total %d tris, %d objects; wrote %s, Bus.json, %s (%d materials)" % (total, len(objs), os.path.relpath(path, ROOT),
                                                                                      os.path.relpath(REG_PATH, ROOT), len(reg)))
    verify(path, [o.name for o in objs])
    if "--sheet" in args:
        sheet(path)


def verify(path, names):
    wlib.reset_scene()
    bpy.ops.import_scene.fbx(filepath=path)
    got = sorted(o.name for o in bpy.data.objects if o.type == "MESH")
    missing = sorted(set(names) - set(got))
    extra = sorted(set(got) - set(names))
    print("[bus] re-import: %d mesh objects, missing %s, extra %s" % (len(got), missing, extra))
    if missing or extra:
        raise SystemExit("FBX object names differ")


# ------------------------------------------------------------------------------------------------ contact sheet
def sheet(path):
    os.environ.setdefault("DISPLAY", ":0")          # streets_preview starts Xvfb only for Workbench; Cycles needs none
    sys.path.insert(0, os.path.join(ROOT, "Tools", "world", "blender"))
    import streets_preview as SP
    from PIL import Image, ImageDraw
    tw, th = 640, 400
    views = [
        ("3/4 front-left", (6.6, -8.6, 1.8), (0.0, -0.6, 1.35), 40, {}),
        ("3/4 rear-right", (-6.8, 8.4, 2.1), (0.0, 0.6, 1.35), 40, {}),
        ("left side, doors open", (11.5, 0.4, 1.6), (0.0, 0.0, 1.45), 38, {"open": True}),
        ("front sign close-up", (1.2, -7.4, 2.0), (0.0, -3.5, 2.2), 44, {}),
        ("interior: middle seat, forward", (-0.70, 1.40, 1.55), (0.1, -3.3, 1.45), 72, {"inside": True}),
        ("interior: looking back", (0.25, -2.25, 1.65), (0.0, 3.3, 1.30), 72, {"inside": True}),
        ("driver, fare box, IC reader", (0.65, -1.55, 1.62), (-0.25, -2.85, 1.05), 62, {"inside": True}),
        ("LOD1 / LOD2", (8.5, -11.0, 2.4), (0.0, 1.4, 1.2), 46, {"lods": True}),
    ]
    tiles = []
    for label, eye, look, fov, opt in views:
        wlib.reset_scene()
        bpy.ops.import_scene.fbx(filepath=path)
        obs = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
        for nm, o in obs.items():
            if opt.get("lods"):
                if nm.endswith("LOD1"):
                    pass
                elif nm == "Body_LOD2":
                    o.location.y += 8.0
                else:
                    o.hide_render = True
                if nm.startswith("Wheel") and nm.endswith("LOD1"):
                    for dy in (0.0, Y_RA - Y_FA):
                        if dy:
                            c = o.copy()
                            c.location.y += dy
                            bpy.context.scene.collection.objects.link(c)
            else:
                if nm in ("Body_LOD1", "Body_LOD2") or (nm.startswith("Wheel") and nm.endswith("LOD1")):
                    o.hide_render = True
                if nm.startswith("Wheel") and nm.endswith("LOD0"):
                    c = o.copy()
                    c.location.y += Y_RA - Y_FA
                    bpy.context.scene.collection.objects.link(c)
        if opt.get("open"):
            obs["DoorFront_LOD0"].rotation_euler.z = math.radians(-88)
            obs["DoorMid_LOD0"].location.x += 0.065
            obs["DoorMid_LOD0"].location.y -= 1.12
        # ground
        me = bpy.data.meshes.new("ground")
        me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
        g = bpy.data.objects.new("ground", me)
        gm = bpy.data.materials.new("ground_m")
        gm.use_nodes = True
        gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.09, 0.095, 1)
        me.materials.append(gm)
        bpy.context.scene.collection.objects.link(g)
        reg = SP.load_registry()
        SP.dress_materials(reg)
        SP.setup_cycles(tw, th, samples=20 if not opt.get("inside") else 28)
        sc = bpy.context.scene
        if opt.get("inside"):
            sc.view_settings.exposure = 1.3
        cam = bpy.data.cameras.new("cam")
        cam.sensor_fit = "VERTICAL"
        cam.angle_y = math.radians(fov * 0.62)
        cam.clip_start = 0.05
        co = bpy.data.objects.new("cam", cam)
        sc.collection.objects.link(co)
        co.location = eye
        d = Vector(look) - Vector(eye)
        co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.camera = co
        SP.cycles_materials(reg)
        out = "/tmp/bus_tile_%d.png" % len(tiles)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        tiles.append((label, out))
        print("[bus] rendered", label)
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    img = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
    dr = ImageDraw.Draw(img)
    for i, (label, p) in enumerate(tiles):
        t = Image.open(p).convert("RGB")
        x, y = (i % cols) * tw, (i // cols) * th
        img.paste(t, (x, y))
        dr.rectangle((x, y, x + 8 + 7 * len(label), y + 18), fill=(0, 0, 0))
        dr.text((x + 4, y + 3), label, fill=(255, 255, 255))
    os.makedirs(CAPS, exist_ok=True)
    sp = os.path.join(CAPS, "bus_sheet.png")
    img.save(sp)
    print("[bus] sheet", os.path.relpath(sp, ROOT))


if __name__ == "__main__":
    main()
