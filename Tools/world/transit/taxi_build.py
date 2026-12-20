"""taxi_build.py - the Iwatsuki taxi (transit owner; Design/Transit/BUILD_PROMPT.md 9, stage X1).

A tall universal-design taxi of our own (generic shape, no real model copied): 4.40 x 1.695 x 1.75 m, wheelbase 2.75 m,
185/65R15 tyres, invented company ゆうづつ交通 in deep indigo. Built with the U1 car generator (Tools/world/blender/streets_cars.py)
through the moving-car path of Tools/world/traffic/vehicles_build.py (spec "taxi_ud", derived from TYPES["minivan"]: stations
scaled to 4.40 m, roof lowered to 1.75 m, the sliding rear door region kept), then post-processed here.

Writes
  Assets/Iwatsuki/Art/Traffic/Veh_Taxi.fbx       objects (names are looked up by the Unity traffic prefab builder):
      Body_LOD0 / Body_LOD1 / Body_LOD2          paint IW_Taxi_Body (NOT IW_Car_Body: the traffic repaint must not touch it),
                                                 lamps keep IW_Car_Headlamp / IW_Car_TailLamp; door decals on LOD0 and LOD1;
                                                 LOD0 has a real opening (painted jamb) behind the rear-left sliding door
      WheelL/R_LOD0, WheelL/R_LOD1               one wheel per side, origin on the axle (as build_car)
      DoorRL_LOD0                                the rear-left (kerb side, Blender +X) sliding door: outer skin, glass, handle,
                                                 edges, inner door card with armrest, the start-fare sticker inside the glass;
                                                 origin = its front-bottom corner
      Cabin_LOD0                                 the cabin seen from the rear-left seat (replaces the generator's interior)
      Driver_LOD0                                seated driver on the RIGHT front seat (RHD), white shirt and gloves, dark vest, cap
      RoofSign_LOD0                              the roof light (行灯), Transit_TaxiRoof front / back halves, emissive
      DashSign_LOD0                              dashboard sign quad (one row of the 4-row Transit_TaxiDashSign atlas, row 0 = 空車)
      Meter_Digit0 .. Meter_Digit5               meter digit quads on the '0' cell of Transit_TaxiDigits; Digit0 = ones (rightmost)
  Tools/world/materials/transit_taxi.json        the IW_Taxi_* materials (IwMaterialBuilder merges every registry file)
  Assets/Iwatsuki/Art/Traffic/Vehicles.json      the "Veh_Taxi" entry (only when run on its own; vehicles_build.py adds it itself)
  Captures/world/transit/taxi_sheet.png          with --sheet: Cycles contact sheet (views listed in sheet())

Axes as everywhere in the world (WORLD.md): Blender front = -Y, the car's right = -X, z up. Vehicle space (Vehicles.json) =
Unity axes of the vehicle root: (x, y, z) -> (-x, z, -y). Own geometry and textures only (nothing to credit).

Run:  /home/user/bpyvenv/bin/python Tools/world/transit/taxi_build.py [--notex] [--sheet]      (a few seconds; sheet about 30 s)
      --notex skips taxi_textures.py; vehicles_build.py calls build() without textures and adds the entry itself.
Checks printed by main(): triangles per object, FBX re-import with the expected names, front-left wheel json vs object, and
ray tests of face winding (outside onto the body and door; from the rear-left eye into the cabin).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.normpath(os.path.join(HERE, "..", "blender"))
TRAFFIC = os.path.normpath(os.path.join(HERE, "..", "traffic"))
for _p in (HERE, BL, os.path.join(BL, "..", "textures"), TRAFFIC):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import wlib  # noqa: E402
import streets_lib as S  # noqa: E402
import streets_cars as C  # noqa: E402
import vehicles_build as V  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Traffic")
FBX = os.path.join(OUT, "Veh_Taxi.fbx")
VEH_JSON = os.path.join(OUT, "Vehicles.json")
REGISTRY = os.path.join(ROOT, "Tools", "world", "materials", "transit_taxi.json")
ATLAS = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Textures", "Transit_TaxiDashSign", "taxi_atlas.json")
SHEET = os.path.join(ROOT, "Captures", "world", "transit", "taxi_sheet.png")
KIND = "taxi_ud"


def tex(name, kind="Color"):
    return "Assets/Iwatsuki/Art/Textures/Transit_%s/Transit_%s_%s.png" % (name, name, kind)


# ------------------------------------------------------------------------------------------------ materials (transit_taxi.json)
MATS = {}
W1 = (1.0, 1.0, 1.0)


def reg(name, colour, albedo=None, smooth=0.4, metal=0.0, emission=None, emissionTex=None, cutout=False, transparent=None, pv=None):
    S.reg(name, colour, albedo, smooth=smooth, metal=metal, emission=emission, emissionTex=emissionTex, cutout=cutout, pv=pv)
    if transparent is not None:
        S.REG[name]["transparent"] = transparent
    MATS[name] = {k: v for k, v in S.REG[name].items() if not k.startswith("_")}


PAINT = (0.10, 0.13, 0.27)                       # deep indigo (sRGB), the livery colour of the invented company
BODYT, ROOF, DECAL, STICKER = "IW_Taxi_Body", "IW_Taxi_RoofSign", "IW_Taxi_Decal", "IW_Taxi_Sticker"
DASHSIGN, DIGITS, CARD, LACE, PAY = "IW_Taxi_DashSign", "IW_Taxi_MeterDigits", "IW_Taxi_CabinCard", "IW_Taxi_Lace", "IW_Taxi_PayScreen"
ACRYL, METAL, SEAT, DASH, TRIMIN = "IW_Taxi_Partition", "IW_Taxi_Metal", "IW_Taxi_Seat", "IW_Taxi_Dash", "IW_Taxi_Trim"
HEADL, FLOOR = "IW_Taxi_Headliner", "IW_Taxi_Floor"
SKIN, HAIR, SHIRT, VEST, TROUS, CAP, SHOE = ("IW_Taxi_DriverSkin", "IW_Taxi_DriverHair", "IW_Taxi_DriverShirt", "IW_Taxi_DriverVest",
                                             "IW_Taxi_DriverTrousers", "IW_Taxi_DriverCap", "IW_Taxi_DriverShoe")
# paint carries the shared car grime albedo like every streets_cars PAINT material (colour = tint)
reg(BODYT, PAINT, C.GRIME, smooth=0.75, metal=0.35, pv=PAINT)
reg(ROOF, W1, tex("TaxiRoof"), smooth=0.6, emission=[1.0, 1.0, 1.0], emissionTex=tex("TaxiRoof", "Emission"), pv=(0.95, 0.93, 0.85))
reg(DECAL, W1, tex("TaxiDecal"), smooth=0.75, cutout=True, pv=(0.92, 0.92, 0.9))
reg(STICKER, W1, tex("TaxiSticker"), smooth=0.6, cutout=True, pv=(0.9, 0.5, 0.5))
reg(DASHSIGN, W1, tex("TaxiDashSign"), smooth=0.6, emission=[1.0, 1.0, 1.0], emissionTex=tex("TaxiDashSign", "Emission"), pv=(0.9, 0.2, 0.1))
reg(DIGITS, W1, tex("TaxiDigits"), smooth=0.6, emission=[1.0, 1.0, 1.0], emissionTex=tex("TaxiDigits", "Emission"), pv=(0.3, 0.8, 0.5))
reg(CARD, W1, tex("TaxiCabinCard"), smooth=0.35, pv=(0.9, 0.9, 0.85))
reg(LACE, W1, tex("TaxiLace"), smooth=0.1, cutout=True, pv=(0.95, 0.95, 0.93))
reg(PAY, (0.32, 0.46, 0.62), smooth=0.9, emission=[0.30, 0.48, 0.68])
reg(ACRYL, (0.82, 0.86, 0.88), smooth=0.95, transparent=0.10)
reg(METAL, (0.55, 0.56, 0.57), smooth=0.7, metal=0.7)
reg(SEAT, (0.075, 0.08, 0.095), smooth=0.15)
reg(DASH, (0.05, 0.05, 0.055), smooth=0.3)
reg(TRIMIN, (0.17, 0.17, 0.18), smooth=0.2)
reg(HEADL, (0.56, 0.56, 0.54), smooth=0.1)
reg(FLOOR, (0.06, 0.06, 0.065), smooth=0.05)
reg(SKIN, (0.72, 0.56, 0.45), smooth=0.3)
reg(HAIR, (0.05, 0.045, 0.04), smooth=0.3)
reg(SHIRT, (0.86, 0.87, 0.86), smooth=0.2)
reg(VEST, (0.07, 0.08, 0.13), smooth=0.2)
reg(TROUS, (0.09, 0.09, 0.11), smooth=0.2)
reg(CAP, (0.08, 0.09, 0.15), smooth=0.3)
reg(SHOE, (0.03, 0.03, 0.03), smooth=0.5)

# ------------------------------------------------------------------------------------------------ the body spec (from "minivan")
G_, P_ = C.GLASS, C.PRIV
C.TYPES[KIND] = dict(
    # universal-design taxi class: 4.40 x 1.695 x 1.75, wb 2.75, 185/65R15 (0.6215 m, 185 mm, 15 in rim); minivan stations scaled
    # by 4.40 / 4.695 and the roof lowered from 1.895 to 1.75; tall, near-vertical glass, short nose
    L=4.40, W=1.695, wb=2.75, foh=0.86, track=1.46, tyre=(0.6215, 0.185, 0.381), zfl=0.14, crown=0.02,
    r_front=0.22, r_rear=0.12, rake=0.10, rake_z0=0.55, rake_D=0.42, zmid=0.55, kei=False, wheel="hubcap",
    r_low=(0.13, 0.10), split=True, char=[(0.0, 0.74), (0.86, 0.79), (4.40, 0.85)],
    top=[(0, 0.96), (0.05, 0.98), (0.15, 0.99), (0.45, 1.005), (0.84, 1.02), (0.94, 1.07), (1.10, 1.22), (1.35, 1.47),
         (1.50, 1.60), (1.68, 1.715), (1.95, 1.75), (4.05, 1.75), (4.20, 1.735), (4.30, 1.52), (4.40, 1.10)],
    belt=[(0, 0.90), (0.15, 0.93), (0.84, 1.00), (1.5, 1.02), (4.40, 1.03)],
    bot=[(0, 0.28), (0.08, 0.23), (0.25, 0.205), (4.15, 0.205), (4.32, 0.23), (4.40, 0.29)],
    tum=[(0, 0.03), (0.84, 0.05), (1.7, 0.07), (4.40, 0.065)],
    ws=(0.84, 1.70), rg=(4.20, 4.385),
    # the sliding-door window is clear glass (the start-fare sticker inside it must read from the pavement); rear quarter privacy
    windows=[(1.00, 1.24, G_), (1.30, 2.04, G_), (2.28, 3.04, G_), (3.12, 3.98, P_)],
    black=[(1.24, 1.30), (2.04, 2.28), (3.04, 3.12)], doors=[(1.26, 2.10), (2.20, 3.10)], sliding=(3.10, 3.80),
    front=dict(bumper=(0.24, 0.56, "body"), lamp=dict(key="head_tall", s_in=0.34, wrap=0.14, zt=(0.925, 0.895), h=0.16, r=0.05),
               grille=("grille_honey", 0.64, 0.87, 0.30, 0.028, 3), intake=("grille_honey", 0.27, 0.38, 0.55), plate_z=0.40),
    rear=dict(bumper=(0.24, 0.55, "body"), lamp=("tail_vert", 0.64, 1.06, -0.14, 0.07), plate_z=0.72, spoiler=False),
    dash=(0.94, 1.40), seat_f=2.02, seat_r=3.22, seat_z=0.62, wheel_pos=(1.58, 1.03, 0.42),
)

# cabin numbers (stations d from the front, metres)
SEAT_F, SEAT_R = 2.02, 3.22          # front seats / rear bench cushion centre stations
ZF_FRONT, ZF_REAR = 0.64, 0.62       # cushion tops
XS = 0.38                            # seat centre |x| (driver at -XS = the car's right)
Z_FLOOR = 0.30                       # cabin floor (low flat floor of the UD taxi)
Z_HEAD = 1.69                        # headliner
D_PART = 2.50                        # partition station
D_ROOF = 2.10                        # roof sign station (over the B-pillar)
INSET = 0.06                         # interior trim inside the skin
JAMB = 0.058                         # door jamb depth (body; just short of the trim) / door edge depth 0.05
DOOR_EDGE = 0.05
OPEN_OUT, OPEN_BACK = 0.05, 0.75


class TaxiCar(V.MovingCar):
    """The U1 car without wheels and without the generator's simple interior (Cabin_LOD0 replaces it)."""

    def interior(self):
        return


def poly(m, pts, mat, uvs=None, out=None):
    pts = [Vector(p) for p in pts]
    if C.newell(pts).length < 1e-8:
        return None
    return m.poly(pts, mat, uvs, out=out)


def ringpts(c, d):
    pts, top = c.ring(d)
    out = {n: (x, z) for n, x, z in pts}
    out["T"] = top
    return out


def repaint(ob):
    """IW_Car_Body slots -> IW_Taxi_Body (same grime UVs, made by CarMB.to_object)."""
    me = ob.data
    for i, mt in enumerate(me.materials):
        if mt is not None and mt.name == C.BODY:
            me.materials[i] = S.bl_mat(BODYT)
    return ob


def vs(p):
    return [v + 0.0 for v in V.vs(p)]            # + 0.0: no "-0.0" in the json


# ------------------------------------------------------------------------------------------------ livery on the body
def door_decal(c, m, off, lod):
    """Company decal on both front doors (Transit_TaxiDecal: content in v 0.25-0.75, 2 : 1), following the skin."""
    d0, d1 = c.sp["doors"][0]
    dc = (d0 + d1) / 2 + 0.02
    w, h, zb = 0.58, 0.29, 0.47
    ns, nz = (6, 2) if not lod else (2, 1)
    for sg in (1, -1):
        grid = []
        for a in range(ns + 1):
            d = dc - w / 2 + w * a / ns
            col = []
            for b in range(nz + 1):
                z = zb + h * b / nz
                col.append(Vector((sg * (c.surf_x(d, z) + off), c.Y(d), z)))
            grid.append(col)
        for a in range(ns):
            for b in range(nz):
                # seen from outside the text runs to the rear on the left side (+X), to the front on the right side
                ua, ub = (a / ns, (a + 1) / ns) if sg > 0 else (1 - a / ns, 1 - (a + 1) / ns)
                va, vb = 0.25 + 0.5 * b / nz, 0.25 + 0.5 * (b + 1) / nz
                poly(m, [grid[a][b], grid[a + 1][b], grid[a + 1][b + 1], grid[a][b + 1]], DECAL,
                     [(ua, va), (ub, va), (ub, vb), (ua, vb)], out=(sg, 0, 0))


def roof_sign_mesh(m, c, lod=0):
    """行灯: dark base plate (texture band v < 0.25) and the lit rounded box, 0.42 x 0.14 x 0.17 m over all; front face = u 0-0.5,
    back face = u 0.5-1 (taxi_textures.ROOF_FACE_V), top and sides on a cream texel."""
    y = c.Y(D_ROOF)
    zr = c.top(D_ROOF)
    v0, v1 = 0.28, 0.985
    zb0, zb1 = zr - 0.004, zr + 0.026
    zl0, zl1 = zb1, zr + 0.17
    band = (0.5, 0.12)
    cream = (0.004, 0.984)
    m.box((0, y, (zb0 + zb1) / 2), (0.44, 0.16, zb1 - zb0), ROOF, top=True,
          mats={k: (ROOF, [band] * 4) for k in ("front", "back", "left", "right", "top")})
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector((0.42, 0.14, zl1 - zl0)), verts=tmp.verts)
    if not lod:
        bmesh.ops.bevel(tmp, geom=list(tmp.verts) + list(tmp.edges), offset=0.03, segments=3, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    zc = (zl0 + zl1) / 2
    hz = zl1 - zl0
    for f in tmp.faces:
        if f.normal.z < -0.5:
            continue                                     # bottom sits on the base
        pts = [Vector((v.co.x, v.co.y + y, v.co.z + zc)) for v in f.verts]
        uvs = []
        for v in f.verts:
            x, z = v.co.x, v.co.z
            vv = v0 + (v1 - v0) * min(1.0, max(0.0, 0.5 + z / hz))
            if f.normal.y < -0.5:
                uvs.append((0.5 * min(1.0, max(0.0, 0.5 + x / 0.42)), vv))
            elif f.normal.y > 0.5:
                uvs.append((0.5 + 0.5 * min(1.0, max(0.0, 0.5 - x / 0.42)), vv))
            else:
                uvs.append(cream)
        m.face(pts, ROOF, uvs)
    tmp.free()
    return Vector((0, y, zc))


# ------------------------------------------------------------------------------------------------ the sliding door
def islands(bm):
    owner = {}
    out = []
    for f in bm.faces:
        if f in owner:
            continue
        k = len(out)
        stack, isl = [f], []
        owner[f] = k
        while stack:
            g = stack.pop()
            isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in owner:
                        owner[h] = k
                        stack.append(h)
        out.append(isl)
    return out


def split_door(c, m):
    """Cuts the rear-left sliding door (outer skin, its window, the groove ring, the handle) out of the LOD0 body bmesh, gives the
    body a painted jamb JAMB deep round the opening and returns the door faces [(points, material, uvs)] and its outline."""
    bm = m.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    uvl = bm.loops.layers.uv.verify()
    d0, d1 = c.sp["doors"][1]
    y0, y1 = c.Y(d0), c.Y(d1)
    L = c.L

    def zrange(d):
        r = ringpts(c, d)
        return r["D"][1], r["J"][1]
    isl = sorted(islands(bm), key=len, reverse=True)
    sel = []
    for f in isl[0]:
        cen = f.calc_center_median()
        if cen.x < 0.3 or not (y0 < cen.y < y1):
            continue
        zD, zJ = zrange(cen.y + L / 2)
        if zD - 0.003 < cen.z < zJ:
            sel.append(f)
    for part in isl[1:]:
        cen = sum((f.calc_center_median() for f in part), Vector()) / len(part)
        if cen.x < 0.3 or not (y0 < cen.y < y1):
            continue
        zD, zJ = zrange(cen.y + L / 2)
        if zD < cen.z < zJ:
            sel.extend(part)                              # the door handle
    faces = [([v.co.copy() for v in f.verts], m.mats[f.material_index], [tuple(l[uvl].uv) for l in f.loops]) for f in sel]
    bmesh.ops.delete(bm, geom=sel, context="FACES")
    zD, zJ = zrange((d0 + d1) / 2)
    yc, zc = (y0 + y1) / 2, (zD + zJ) / 2
    bnd = [e for e in bm.edges if e.is_boundary and all(v.co.x > 0.3 and y0 - 0.02 < v.co.y < y1 + 0.02 and v.co.z > 0.2 for v in e.verts)]
    ext = bmesh.ops.extrude_edge_only(bm, edges=bnd)
    nv = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    nf = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMFace)]
    for v in nv:
        v.co.x -= JAMB
    bi = m.mi(C.BODY)
    for f in nf:
        f.material_index = bi
        f.normal_update()
        cen = f.calc_center_median()
        if f.normal.dot(Vector((0, yc - cen.y, zc - cen.z))) < 0:
            f.normal_flip()
    wlib.log("taxi", "door faces", len(faces), "jamb edges", len(bnd))
    return faces, (d0, d1, zD, zJ)


def shell(m, c, sg, d0, d1, holes, mat, inset=INSET, zlo=Z_FLOOR, dstep=0.12, zextra=(), uvm=1.0):
    """Interior trim following the body side `inset` inside the skin, facing the cabin. holes = [(da, db, za, zb, reveal)]: cells
    inside stay open; reveal (m inside the skin, or None) joins the trim to the glass with faces looking into the hole. The top of
    every column is the window top (ring point I) at that station."""
    ds = {d0, d1}
    zs = {zlo}
    zs.update(zextra)
    for da, db, za, zb, _ in holes:
        for v in (da, db):
            if d0 < v < d1:
                ds.add(v)
        for v in (za, zb):
            if zlo < v < 2.0:
                zs.add(v)
    zI_mid = ringpts(c, 2.6)["I"][1]
    zs.add(zI_mid)
    ds, zs = sorted(ds), sorted(z for z in zs if z <= zI_mid)

    def sub(vals, step):
        out = [vals[0]]
        for v in vals[1:]:
            n = max(1, int(math.ceil((v - out[-1]) / step)))
            a = out[-1]
            for i in range(1, n + 1):
                out.append(a + (v - a) * i / n)
        return out
    ds, zs = sub(ds, dstep), sub(zs, 0.16)
    ztop = {d: ringpts(c, d)["I"][1] for d in ds}
    cache = {}

    def P(i, j, depth=None):
        d = ds[i]
        z = min(zs[j], ztop[d])
        key = (i, j, depth)
        if key not in cache:
            cache[key] = Vector((sg * (c.surf_x(d, z) - (inset if depth is None else depth)), c.Y(d), z))
        return cache[key]

    def hole_at(i, j):
        if i < 0 or j < 0 or i >= len(ds) - 1 or j >= len(zs) - 1:
            return False, None
        dm, zm = (ds[i] + ds[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
        for da, db, za, zb, rv in holes:
            if da <= dm <= db and za <= zm <= zb:
                return True, rv
        return False, None
    for i in range(len(ds) - 1):
        for j in range(len(zs) - 1):
            if hole_at(i, j)[0]:
                continue
            q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
            poly(m, q, mat, [(p.y / uvm, p.z / uvm) for p in q], out=(-sg, 0, 0))
            for di, dj, e in ((1, 0, ((i + 1, j), (i + 1, j + 1))), (-1, 0, ((i, j), (i, j + 1))),
                              (0, 1, ((i, j + 1), (i + 1, j + 1))), (0, -1, ((i, j), (i + 1, j)))):
                h, rv = hole_at(i + di, j + dj)
                if not h or rv is None:
                    continue
                (ai, aj), (bi_, bj) = e
                a, b = P(ai, aj), P(bi_, bj)
                a2, b2 = P(ai, aj, rv), P(bi_, bj, rv)
                cen = (q[0] + q[2]) / 2
                hc = Vector((0, c.Y((ds[i + di] + ds[i + di + 1]) / 2) if 0 <= i + di < len(ds) - 1 else cen.y,
                             (zs[j + dj] + zs[j + dj + 1]) / 2 if 0 <= j + dj < len(zs) - 1 else cen.z))
                poly(m, [a, b, b2, a2], mat, None, out=Vector((0, hc.y - cen.y, hc.z - cen.z)))
    return ds, ztop


def window_hole(c, w, rv=0.015):
    dm = (w[0] + w[1]) / 2
    r = ringpts(c, dm)
    return (w[0] + 0.016, w[1] - 0.016, r["H"][1] + 0.016, r["I"][1] - 0.016, rv)


def build_door(c, faces, outline, glass_out):
    """DoorRL_LOD0 from the cut faces: edges DOOR_EDGE deep, inner door card with the window reveal, inner glass, armrest, pull,
    the start-fare sticker inside the glass. Returns the object (origin at the front-bottom corner) and the corner (Blender)."""
    d0, d1, zD, zJ = outline
    m = C.CarMB()
    for pts, mat, uvs in faces:
        m.face(pts, mat, uvs)
    bm = m.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    y0, y1 = c.Y(d0), c.Y(d1)
    yc, zc = (y0 + y1) / 2, (zD + zJ) / 2
    isl = sorted(islands(bm), key=len, reverse=True)
    main = set(isl[0])
    bnd = [e for e in bm.edges if e.is_boundary and any(f in main for f in e.link_faces)]
    ext = bmesh.ops.extrude_edge_only(bm, edges=bnd)
    for g in ext["geom"]:
        if isinstance(g, bmesh.types.BMVert):
            g.co.x -= DOOR_EDGE
    bi = m.mi(C.BODY)
    for g in ext["geom"]:
        if isinstance(g, bmesh.types.BMFace):
            g.material_index = bi
            g.normal_update()
            cen = g.calc_center_median()
            if g.normal.dot(Vector((0, cen.y - yc, cen.z - zc))) < 0:
                g.normal_flip()
    # inner glass (faces the cabin), 4 mm inside the outer glass
    for pts, mat, uvs in faces:
        if mat in (C.GLASS, C.PRIV):
            n = C.newell(pts).normalized()
            m.face([p - n * 0.004 for p in reversed(pts)], mat, list(reversed(uvs)))
            glass_out.append(mat)
    # inner door card: the skin offset DOOR_EDGE inwards, window open with a reveal to the glass
    w = [x for x in c.sp["windows"] if d0 < (x[0] + x[1]) / 2 < d1][0]
    sg = 1
    shell(m, c, sg, d0 + 0.004, d1 - 0.004, [window_hole(c, w, 0.016)], TRIMIN, inset=DOOR_EDGE, zlo=zD + 0.004, dstep=0.1,
          zextra=(0.5, 0.66, 0.78, ringpts(c, 2.6)["G"][1]))
    # the card above the window up to the door top (rail row)
    for a in range(8):
        da, db = d0 + 0.004 + (d1 - d0 - 0.008) * a / 8, d0 + 0.004 + (d1 - d0 - 0.008) * (a + 1) / 8
        ra, rb = ringpts(c, da), ringpts(c, db)
        za, zb = ra["I"][1], rb["I"][1]
        ja, jb = ra["J"][1] - 0.004, rb["J"][1] - 0.004
        q = [Vector((c.surf_x(da, za) - DOOR_EDGE, c.Y(da), za)), Vector((c.surf_x(db, zb) - DOOR_EDGE, c.Y(db), zb)),
             Vector((c.surf_x(db, jb) - DOOR_EDGE, c.Y(db), jb)), Vector((c.surf_x(da, ja) - DOOR_EDGE, c.Y(da), ja))]
        poly(m, q, TRIMIN, None, out=(-1, 0, 0))
    # armrest with a pull pocket, inner handle at the front edge, a storage pocket low down
    dm = (d0 + d1) / 2
    xa = c.surf_x(dm, 0.72) - DOOR_EDGE
    m.rbox((xa - 0.035, c.Y(dm + 0.06), 0.715), (0.07, d1 - d0 - 0.30, 0.05), 0.02, TRIMIN)
    m.rbox((xa - 0.012, c.Y(dm + 0.06), 0.40), (0.024, d1 - d0 - 0.22, 0.12), 0.01, TRIMIN)
    xh = c.surf_x(d0 + 0.08, 0.86) - DOOR_EDGE
    m.rbox((xh - 0.015, c.Y(d0 + 0.09), 0.86), (0.03, 0.03, 0.16), 0.01, METAL)
    # start-fare sticker inside the glass, lower front corner, readable from the pavement and (back face) from the seat
    rw = ringpts(c, (w[0] + w[1]) / 2)
    zH, zI = rw["H"][1], rw["I"][1]
    ds, zs = w[0] + 0.15, zH + 0.11
    tilt = (c.surf_x(ds, zI) - c.surf_x(ds, zH)) / (zI - zH)
    up = Vector((tilt, 0, 1)).normalized()
    cen = Vector((c.surf_x(ds, zs) - 0.0165, c.Y(ds), zs))
    m.panel(cen, (0, 1, 0), up, 0.15, 0.15, STICKER)
    m.panel(cen - Vector((0.0006, 0, 0)), (0, -1, 0), up, 0.15, 0.15, STICKER)
    ob = repaint(m.to_object("DoorRL_LOD0"))
    corner = Vector((c.surf_x(d0, zD), y0, zD))
    V.set_origin(ob, corner)
    return ob, corner


# ------------------------------------------------------------------------------------------------ cabin
def seat_frame(x, d, zt, c):
    R = Matrix.Rotation(math.radians(-14), 3, "X")
    cb = Vector((x, c.Y(d) + 0.27, zt + 0.30))
    return R, cb


def lace_strip(m, R, cb, w, y, z0, z1, front=True):
    """Lace cover on a seat back (local frame R, cb): front face from z0 up, a bevel and the top, scallops at the bottom."""
    s = -1 if front else 1
    hw = w / 2
    prof = [(s * y, z0), (s * y, z1), (s * (y - 0.034), z1 + 0.034), (0.0, z1 + 0.036)]
    lens = [0.0]
    for a, b in zip(prof, prof[1:]):
        lens.append(lens[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    tot = lens[-1]
    nu = max(1, int(round(w / 0.45)))
    for k in range(len(prof) - 1):
        (ya, za), (yb, zb) = prof[k], prof[k + 1]
        va, vb = 0.04 + 0.96 * lens[k] / tot, 0.04 + 0.96 * lens[k + 1] / tot
        for xa, xb, ua, ub in ((-hw, hw, 0.0, nu),):
            if not front:
                ua, ub = ub, ua
            q = [cb + R @ Vector((xa, ya, za)), cb + R @ Vector((xb, ya, za)), cb + R @ Vector((xb, yb, zb)), cb + R @ Vector((xa, yb, zb))]
            mid = (prof[k][0] + prof[k + 1][0]) / 2
            out = R @ Vector((0, s if abs(mid) > 0.02 else 0, 1 if k >= 1 else 0))
            poly(m, q, LACE, [(ua, va), (ub, va), (ub, vb), (ua, vb)], out=out)


def headrest(m, x, y, z, lace_front, lace_back):
    m.rbox((x, y, z), (0.26, 0.11, 0.19), 0.04, SEAT, segs=2)
    for sx in (-0.07, 0.07):
        m.cyl((x + sx, y + 0.005, z - 0.10), (x + sx, y + 0.012, z - 0.16), 0.006, 6, METAL)
    # lace sleeve over the headrest: front, top, back (each only where asked), scallops at the bottom
    hx, hy, zb, zt = 0.135, 0.06, z - 0.085, z + 0.1
    if lace_front:
        poly(m, [(x - hx, y - hy, zb), (x + hx, y - hy, zb), (x + hx, y - hy, zt), (x - hx, y - hy, zt)], LACE,
             [(0, 0), (1, 0), (1, 1), (0, 1)], out=(0, -1, 0))
    if lace_back:
        poly(m, [(x + hx, y + hy, zb), (x - hx, y + hy, zb), (x - hx, y + hy, zt), (x + hx, y + hy, zt)], LACE,
             [(0, 0), (1, 0), (1, 1), (0, 1)], out=(0, 1, 0))
    poly(m, [(x - hx, y - hy, zt), (x + hx, y - hy, zt), (x + hx, y + hy, zt + 0.004), (x - hx, y + hy, zt + 0.004)], LACE,
         [(0, 0.5), (1, 0.5), (1, 1), (0, 1)], out=(0, 0, 1))


def seat(m, c, x, d, zt, w, bench=False):
    y = c.Y(d)
    m.rbox((x, y, zt - 0.065), (w, 0.52, 0.13), 0.05, SEAT, segs=2)
    zc0 = zt - 0.13
    m.rbox((x, y + 0.02, (Z_FLOOR + zc0) / 2), (w - 0.08, 0.42, zc0 - Z_FLOOR + 0.02), 0.02, DASH)
    R, cb = seat_frame(x, d, zt, c)
    m.rbox(cb, (w, 0.13, 0.64), 0.05, SEAT, R=R, segs=2)
    return R, cb


def cabin(c, door_outline, glass_faces):
    """Cabin_LOD0: everything seen from the rear seats (budget 4-6 k tris)."""
    m = C.CarMB()
    sp = c.sp
    d0, d1, zD, zJ = door_outline
    # inner glass: every body glass face mirrored 4 mm inwards (outside you see the outer face, inside this one)
    for pts, mat in glass_faces:
        n = C.newell(pts).normalized()
        m.face([p - n * 0.004 for p in reversed(pts)], mat, None)
    # floor (low and flat), front toe board, step riser at the door
    xf = c.surf_x(2.6, 0.32) - JAMB
    m.box((0, (c.Y(1.22) + c.Y(3.62)) / 2, Z_FLOOR - 0.025), (2 * xf, c.Y(3.62) - c.Y(1.22), 0.05), FLOOR, top=True, bottom=False)
    m.box((0, (c.Y(0.98) + c.Y(1.22)) / 2, Z_FLOOR - 0.025), (1.22, c.Y(1.22) - c.Y(0.98), 0.05), FLOOR, top=True, bottom=False)
    poly(m, [(-0.62, c.Y(0.99), Z_FLOOR), (0.62, c.Y(0.99), Z_FLOOR), (0.62, c.Y(0.99), 0.66), (-0.62, c.Y(0.99), 0.66)], FLOOR,
         None, out=(0, 1, 0))
    # side trim (both sides), holes for the glass and, on the left, the sliding door opening
    ws = sp["windows"]
    holes_r = [window_hole(c, w) for w in ws[1:]]
    holes_l = holes_r + [(d0, d1, 0.0, 3.0, None)]
    zG = ringpts(c, 2.6)["G"][1]
    ext = (0.48, 0.66, 0.80, zG - 0.04)
    dsl, ztl = shell(m, c, 1, 1.22, 4.385, holes_l, TRIMIN, zextra=ext)
    dsr, ztr = shell(m, c, -1, 1.22, 4.385, holes_r, TRIMIN, zextra=ext)
    # cant rails and headliner; rear glass edge behind 4.18
    for sg, dd, zt in ((1, dsl, ztl), (-1, dsr, ztr)):
        cols = []
        for d in sorted(set([1.70] + [x for x in dd if x > 1.70] + ([d0, d1] if sg > 0 else []))):
            r = ringpts(c, d)
            if sg > 0 and d0 < d < d1:
                a = Vector((c.surf_x(d, zJ) - JAMB, c.Y(d), zJ))
            else:
                a = Vector((c.surf_x(d, r["I"][1]) - INSET, c.Y(d), r["I"][1]))
            xk, zk = r["K"]
            b = Vector((min(0.60, xk - 0.012), c.Y(d), min(Z_HEAD, zk - 0.03)))
            a.x *= sg
            b.x *= sg
            cols.append((a, b))
        for (a0, b0), (a1, b1) in zip(cols, cols[1:]):
            poly(m, [a0, a1, b1, b0], HEADL, None, out=(-sg, 0, -1))
    for k in range(6):
        ya, yb = c.Y(1.70 + (4.205 - 1.70) * k / 6), c.Y(1.70 + (4.205 - 1.70) * (k + 1) / 6)
        poly(m, [(-0.60, ya, Z_HEAD), (0.60, ya, Z_HEAD), (0.60, yb, Z_HEAD), (-0.60, yb, Z_HEAD)], HEADL, None, out=(0, 0, -1))
    poly(m, [(-0.60, c.Y(1.70), Z_HEAD), (0.60, c.Y(1.70), Z_HEAD), (0.60, c.Y(1.66), 1.715), (-0.60, c.Y(1.66), 1.715)], HEADL,
         None, out=(0, 0.3, -1))
    m.rbox((0, c.Y(2.9), Z_HEAD - 0.012), (0.20, 0.10, 0.025), 0.008, HEADL)          # dome lamp
    # A-pillar trims, grab handles over the rear doors
    for sg in (1, -1):
        apts = []
        for k in range(7):
            d = 0.95 + (1.70 - 0.95) * k / 6
            r = ringpts(c, d)
            (xi_, zi_), (xj_, zj_) = r["I"], r["J"]
            apts.append(Vector((sg * ((xi_ + xj_) / 2 - 0.045), c.Y(d), (zi_ + zj_) / 2 - 0.025)))
        m.tube(apts, 0.035, 6, TRIMIN, closed_ends=True)
        m.rbox((sg * 0.64, c.Y(2.65), 1.635), (0.03, 0.22, 0.03), 0.01, TRIMIN)
    # rear wheel wells, boot floor, tailgate inner panel
    for sg in (1, -1):
        m.rbox((sg * 0.70, c.Y(c.dws[1]), 0.48), (0.17, 0.80, 0.37), 0.06, TRIMIN)
    poly(m, [(-0.70, c.Y(3.62), 0.58), (0.70, c.Y(3.62), 0.58), (0.70, c.Y(4.34), 0.58), (-0.70, c.Y(4.34), 0.58)], FLOOR, None,
         out=(0, 0, 1))
    # tailgate trim up to the rear glass's lower edge (hides the glass ring and the cap from inside)
    xt = c.hw(4.34) - 0.05
    poly(m, [(-xt, c.Y(4.34), 0.58), (xt, c.Y(4.34), 0.58), (xt, c.Y(4.34), 1.30), (-xt, c.Y(4.34), 1.30)], TRIMIN, None,
         out=(0, -1, 0))
    # armrests on the door cards (front doors, rear right door)
    for sg, (da, db) in ((1, sp["doors"][0]), (-1, sp["doors"][0]), (-1, sp["doors"][1])):
        dm = (da + db) / 2
        x = c.surf_x(dm, 0.72) - INSET - 0.035
        m.rbox((sg * x, c.Y(dm + 0.06), 0.715), (0.07, db - da - 0.30, 0.05), 0.02, TRIMIN)
    # ---- seats: rear bench (lace on the back and both headrests), front pair (lace on the headrests)
    Rb, cbb = seat(m, c, 0.0, SEAT_R, ZF_REAR, 1.22, bench=True)
    lace_strip(m, Rb, cbb, 1.16, 0.069, 0.0, 0.29)
    for hx in (-XS, XS):
        headrest(m, hx, c.Y(SEAT_R) + 0.345, ZF_REAR + 0.73, True, False)
    m.rbox((0, c.Y(SEAT_R) + 0.10, ZF_REAR + 0.02), (0.30, 0.30, 0.03), 0.01, SEAT)  # centre cushion seam pad
    fr = {}
    for sg in (1, -1):
        R, cb = seat(m, c, sg * XS, SEAT_F, ZF_FRONT, 0.50)
        fr[sg] = (R, cb)
        headrest(m, sg * XS, c.Y(SEAT_F) + 0.345, ZF_FRONT + 0.73, True, True)
    # seat-back card and payment screen on the back of the front passenger (left) seat, facing the rear seat
    R, cb = fr[1]
    back = 0.065

    def L(x, y, z):
        return cb + R @ Vector((x, y, z))
    rt, upv = R @ Vector((-1, 0, 0)), R @ Vector((0, 0, 1))
    card_c = L(0, back + 0.003, -0.085)
    m.panel(card_c, rt, upv, 0.17, 0.265, CARD)
    m.rbox(L(0, back + 0.008, 0.17), (0.21, 0.016, 0.135), 0.006, DASH, R=R)
    pay_c = L(0, back + 0.0165, 0.17)
    m.panel(pay_c, rt, upv, 0.185, 0.11, PAY)
    # ---- partition: clear acrylic over the front seat backs, aluminium frame
    yP = c.Y(D_PART)
    zp0, zp1, xp = 1.22, 1.64, 0.66
    for out, order in (((0, 1, 0), 1), ((0, -1, 0), -1)):
        q = [(-xp, yP, zp0), (xp, yP, zp0), (xp, yP, zp1), (-xp, yP, zp1)]
        poly(m, q if order > 0 else q[::-1], ACRYL, [(0, 0), (1, 0), (1, 1), (0, 1)], out=out)
    for z in (zp0, zp1):
        m.rbox((0, yP, z), (2 * xp + 0.04, 0.025, 0.022), 0.006, METAL)
    for sg in (1, -1):
        m.rbox((sg * (xp + 0.02), yP, (zp0 + zp1) / 2 - 0.05), (0.025, 0.03, zp1 - zp0 + 0.12), 0.008, METAL)
    m.rbox((0, yP + 0.03, zp0 - 0.02), (0.30, 0.10, 0.02), 0.006, METAL)              # coin tray
    # ---- dashboard (RHD), instrument hood, steering wheel, centre console, meter, dash sign housing, mirror
    d_a, d_b = sp["dash"]
    bz = c.belt(d_b)
    prof = [(d_a, bz + 0.02), (d_a + 0.12, bz + 0.03), (d_b, bz - 0.04), (d_b, bz - 0.30), (d_a + 0.05, bz - 0.38)]
    hx = c.hw(d_b) - 0.07
    pts0 = [Vector((-hx, c.Y(d), z)) for d, z in prof]
    pts1 = [Vector((hx, c.Y(d), z)) for d, z in prof]
    cc = Vector((0, c.Y((d_a + d_b) / 2), bz - 0.15))
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        q = [pts0[i], pts0[j], pts1[j], pts1[i]]
        poly(m, q, DASH, None, out=sum(q, Vector()) / 4 - cc)
    poly(m, pts1, DASH, None, out=(1, 0, 0))
    poly(m, pts0, DASH, None, out=(-1, 0, 0))
    wd, wz, tilt = sp["wheel_pos"]
    xw = -XS
    m.rbox((xw, c.Y(d_b - 0.06), bz + 0.035), (0.38, 0.12, 0.08), 0.03, DASH)
    nrm = Vector((0, math.cos(tilt), math.sin(tilt))).normalized()
    u = Vector((1, 0, 0))
    v = nrm.cross(u).normalized()
    wc = Vector((xw, c.Y(wd), wz))
    ring = [wc + (u * math.cos(2 * math.pi * i / 18) + v * math.sin(2 * math.pi * i / 18)) * 0.185 for i in range(19)]
    m.tube(ring, 0.017, 6, DASH)
    m.cyl(wc, wc - nrm * 0.30 + Vector((0, 0, -0.06)), 0.032, 8, DASH)
    m.rbox(wc - nrm * 0.012, (0.13, 0.05, 0.09), 0.02, DASH, R=Matrix.Rotation(-(math.pi / 2 - tilt), 3, "X"))
    m.rbox((0, c.Y(1.85), 0.46), (0.22, 0.80, 0.32), 0.03, DASH)                       # centre console
    m.rbox((0, c.Y(d_b - 0.02), bz - 0.17), (0.26, 0.06, 0.26), 0.02, DASH)            # centre stack
    # meter housing on the centre dash, its face to the rear seat, tilted up 12 deg
    a = math.radians(12)
    face_n = Vector((0, math.cos(a), math.sin(a)))
    face_up = Vector((0, -math.sin(a), math.cos(a)))
    # (high on a stalk, so the rear-left passenger sees it over the gap between the front seat backs)
    dm_ = 1.28
    zdash = bz + 0.03 - 0.07 * (dm_ - (d_a + 0.12)) / (d_b - d_a - 0.12)
    mh = Vector((0.0, c.Y(dm_), 1.205))
    m.rbox(mh, (0.20, 0.09, 0.08), 0.012, DASH, R=Matrix.Rotation(a, 3, "X"))
    meter_face = mh + face_n * 0.046
    m.panel(meter_face + face_n * 0.0005, (-1, 0, 0), face_up, 0.18, 0.064, DASH)
    m.cyl(mh + Vector((0, 0, -0.03)), Vector((0, c.Y(dm_), zdash - 0.01)), 0.018, 8, DASH)   # stalk
    m.rbox((0, c.Y(dm_), zdash + 0.005), (0.09, 0.07, 0.02), 0.006, DASH)                  # foot
    # dash sign housing (its lit quad is DashSign_LOD0), left front corner of the dash
    ds_c = Vector((0.50, c.Y(1.06), bz + 0.03 + 0.04))
    m.rbox(ds_c + Vector((0, 0.018, 0)), (0.285, 0.03, 0.085), 0.008, DASH)
    m.rbox((0, c.Y(1.73), 1.615), (0.25, 0.03, 0.075), 0.015, DASH)                  # rear-view mirror
    m.cyl((0, c.Y(1.71), 1.66), (0, c.Y(1.705), Z_HEAD + 0.01), 0.01, 6, DASH)
    ob = m.to_object("Cabin_LOD0")
    info = {"wheel": (wc, u, v), "meter_face": meter_face, "face_n": face_n, "face_up": face_up, "dash_sign": ds_c,
            "pay": pay_c, "card": card_c, "partition": Vector((0, yP, (zp0 + zp1) / 2))}
    return ob, info


# ------------------------------------------------------------------------------------------------ driver
def limb(m, p0, p1, r0, r1, mat, sides=8):
    m.cyl(p0, p1, r0, sides, mat, r1=r1, cap0=True, cap1=True)


def driver_figure(c, wheel):
    """Seated driver, RIGHT front seat, hands at ten to two: white shirt and gloves, dark vest and tie, dark trousers, cap."""
    wc, u, v = wheel
    m = C.CarMB()
    x = -XS
    yS = c.Y(SEAT_F)
    zS = ZF_FRONT
    m.rbox((x, yS + 0.05, zS + 0.075), (0.36, 0.30, 0.15), 0.06, TROUS, segs=2)                 # pelvis
    sh = Vector((x, yS + 0.13, zS + 0.60))
    hipc = Vector((x, yS + 0.08, zS + 0.12))
    R = Matrix.Rotation(math.radians(-10), 3, "X")
    mid = (sh + hipc) / 2
    m.rbox(mid, (0.37, 0.22, sh.z - hipc.z + 0.06), 0.07, SHIRT, segs=2, R=R)               # shirt torso
    m.rbox(mid + Vector((0, 0.006, -0.035)), (0.385, 0.232, sh.z - hipc.z - 0.02), 0.07, VEST, segs=2, R=R)  # vest over it
    m.rbox(sh + Vector((0, -0.115, -0.13)), (0.035, 0.012, 0.20), 0.004, VEST, R=R)          # tie
    m.cyl(sh + Vector((0, 0.0, 0.0)), sh + Vector((0, -0.01, 0.10)), 0.052, 8, SKIN)       # neck
    hc = Vector((x, sh.y - 0.03, sh.z + 0.20))
    r = 0.105
    m.rbox(hc, (r * 1.7, r * 1.95, r * 2.1), r * 0.8, SKIN, segs=3)
    m.rbox(hc + Vector((0, 0.02, r * 0.30)), (r * 1.82, r * 1.9, r * 1.3), r * 0.6, HAIR, segs=2)
    m.rbox(hc + Vector((0, 0.01, r * 0.82)), (r * 1.95, r * 2.1, r * 0.7), r * 0.3, CAP, segs=2)   # cap crown
    m.rbox(hc + Vector((0, -r * 1.15, r * 0.55)), (r * 1.7, r * 0.9, 0.012), 0.004, CAP,
           R=Matrix.Rotation(math.radians(-12), 3, "X"))                                         # cap brim
    for sg in (1, -1):
        s = sh + Vector((sg * 0.19, 0.0, -0.04))
        hand = wc + u * (sg * 0.185 * math.sin(math.radians(58))) - v * (0.185 * math.cos(math.radians(58)))
        e = (s + hand) / 2 + Vector((sg * 0.07, 0.05, -0.12))
        limb(m, s, e, 0.052, 0.044, SHIRT)
        limb(m, e, hand + (e - hand).normalized() * 0.05, 0.042, 0.034, SHIRT)
        m.rbox(hand, (0.05, 0.08, 0.09), 0.02, SHIRT)                                          # white glove on the rim
        hp = hipc + Vector((sg * 0.10, -0.02, -0.03))
        k = Vector((x + sg * 0.11, yS - 0.38, zS + 0.10))
        a_ = Vector((x + sg * 0.12, yS - 0.50, Z_FLOOR + 0.10))
        limb(m, hp, k, 0.075, 0.058, TROUS)
        limb(m, k, a_, 0.055, 0.042, TROUS)
        m.rbox(a_ + Vector((0, -0.07, -0.04)), (0.09, 0.25, 0.08), 0.025, SHOE)
    return m.to_object("Driver_LOD0")


# ------------------------------------------------------------------------------------------------ LOD2
def body_lod2(c):
    m = C.CarMB()
    m.lod = 1
    sp = c.sp
    L, W = sp["L"], sp["W"]
    belt = max(z for _, z in sp["belt"])
    top = max(z for _, z in sp["top"])
    low = min(z for _, z in sp["bot"])
    y0, y1 = c.Y(0.0), c.Y(L)
    m.box((0, (y0 + y1) / 2, (low + belt) / 2), (W, abs(y1 - y0), belt - low), BODYT, bottom=False)
    cy0, cy1 = c.Y(sp["ws"][1]), c.Y(sp["rg"][0])
    m.box((0, (cy0 + cy1) / 2, (belt + top) / 2), (W - 0.12, abs(cy1 - cy0), top - belt), C.GLASS_LOD, bottom=False)
    zr = top
    m.box((0, c.Y(D_ROOF), zr + 0.08), (0.42, 0.14, 0.16), ROOF, bottom=False,
          mats={"front": (ROOF, [(0.0, 0.28), (0.5, 0.28), (0.5, 0.985), (0.0, 0.985)]),
                "back": (ROOF, [(0.5, 0.28), (1.0, 0.28), (1.0, 0.985), (0.5, 0.985)]),
                "left": (ROOF, [(0.004, 0.984)] * 4), "right": (ROOF, [(0.004, 0.984)] * 4), "top": (ROOF, [(0.004, 0.984)] * 4)})
    return m.to_object("Body_LOD2")


# ------------------------------------------------------------------------------------------------ build
def quad_obj(name, centre, right, up, w, h, mat, uv):
    m = C.CarMB()
    m.panel(centre, right, up, w, h, mat, uv=uv)
    return V.set_origin(m.to_object(name), centre)


def build(textures=False):
    """Builds Veh_Taxi.fbx and transit_taxi.json; returns the Vehicles.json entry (vehicle space)."""
    if textures:
        import taxi_textures
        taxi_textures.main()
    with open(ATLAS, encoding="utf-8") as f:
        atlas = json.load(f)["cells"]
    S.clear_objects()
    obs = []
    # LOD0 body: generator, livery, then the door is cut out
    c0 = TaxiCar(KIND, {})
    m0 = c0.build()
    door_decal(c0, m0, 0.001, 0)
    faces, outline = split_door(c0, m0)
    glass = []
    for f in m0.bm.faces:
        if m0.mats[f.material_index] in (C.GLASS, C.PRIV):
            glass.append(([v.co.copy() for v in f.verts], m0.mats[f.material_index]))
    b0 = repaint(m0.to_object("Body_LOD0"))
    door, corner = build_door(c0, faces, outline, [])
    c1 = TaxiCar(KIND, {}, lod=1)
    m1 = c1.build()
    door_decal(c1, m1, 0.003, 1)
    roof_sign_mesh(m1, c1, lod=1)
    b1 = repaint(m1.to_object("Body_LOD1"))
    b2 = body_lod2(TaxiCar(KIND, {}))
    obs += [b0, b1, b2]
    wheels = []
    for lod in (0, 1):
        for sg, side in ((1, "L"), (-1, "R")):
            c, mb, cen = V.car_wheel(KIND, {}, lod, c0.dws[0], sg)
            obs.append(V.set_origin(mb.to_object("Wheel%s_LOD%d" % (side, lod)), cen))
    for dw in c0.dws:
        for sg, side in ((1, "L"), (-1, "R")):
            wheels.append({"side": side, "pos": vs((sg * (c0.track / 2), c0.Y(dw), c0.zc)), "front": dw == c0.dws[0]})
    cab, ci = cabin(c0, outline, glass)
    obs += [door, cab, driver_figure(c0, ci["wheel"])]
    # roof sign
    mr = C.CarMB()
    rs_c = roof_sign_mesh(mr, c0)
    obs.append(V.set_origin(mr.to_object("RoofSign_LOD0"), rs_c))
    # dash sign: row 0 (空車) of the 4-row atlas, facing forward through the windscreen
    u0, v0, u1, v1 = atlas["dash_空車"]
    dsq = ci["dash_sign"]
    obs.append(quad_obj("DashSign_LOD0", dsq, (1, 0, 0), (0, 0, 1), 0.26, 0.07, DASHSIGN, (u0, v0, u1, v1)))
    # meter digits: the '0' cell of the digit atlas; Digit0 = ones = rightmost seen from the rear seat (viewer's right = -X)
    dg = atlas["digits"]
    cw = 1.0 / dg["count"]
    dh, dwid, pitch = 0.05, 0.05 * cw / (dg["v1"] - dg["v0"]), 0.0125
    mf = ci["meter_face"] + ci["face_n"] * 0.0015
    digit_pos = []
    for k in range(6):
        p = mf + Vector((-(2.5 - k) * pitch, 0, 0))
        obs.append(quad_obj("Meter_Digit%d" % k, p, (-1, 0, 0), ci["face_up"], dwid, dh, DIGITS, (0.0, dg["v0"], cw, dg["v1"])))
        digit_pos.append(p)
    # ---- export
    tris = S.export(obs, FBX)
    counts = {o.name: wlib.tri_count([o]) for o in obs}
    for n in sorted(counts):
        wlib.log("taxi", "%-16s %6d tris" % (n, counts[n]))
    wlib.log("taxi", "all objects", tris, "->", os.path.relpath(FBX, ROOT))
    with open(REGISTRY, "w", encoding="utf-8") as f:
        json.dump(MATS, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    # ---- data (vehicle space)
    heads, tails = V.lamp_centres(b0, C.HEAD), V.lamp_centres(b0, C.TAIL)
    sp = c0.sp
    top = max(z for _, z in sp["top"])
    info = {
        "kind": KIND, "length": sp["L"], "width": sp["W"], "height": round(top, 3), "wheelRadius": round(c0.tr, 4),
        "wheelbase": sp["wb"], "kei": False, "wheels": wheels, "lamps": {}, "indicators": [],
    }
    for key, d in (("head", heads), ("tail", tails)):
        for side, v in d.items():
            info["lamps"][key + side] = vs(v["centre"])
    for key, d, front in (("head", heads, True), ("tail", tails, False)):
        for side, v in d.items():
            info["indicators"].append({"side": side, "front": front, "pos": vs(Vector((v["outer"], v["centre"].y, v["centre"].z)))})
    eye_r = c0.Y(SEAT_R) + 0.10
    eye_f = c0.Y(SEAT_F) + 0.10
    info["seats"] = {
        "rear_left": {"eye": vs((XS - 0.01, eye_r, ZF_REAR + 0.72)), "restYaw": 0, "yawLimit": 120},
        "rear_right": {"eye": vs((-(XS - 0.01), eye_r, ZF_REAR + 0.72)), "restYaw": 0, "yawLimit": 120},
        "front_left": {"eye": vs((XS, eye_f, ZF_FRONT + 0.72)), "restYaw": 0, "yawLimit": 120},
    }
    info["doorRL"] = {"object": "DoorRL_LOD0", "closed": vs(corner), "openOut": OPEN_OUT, "openBack": OPEN_BACK,
                      "axisOut": [-1, 0, 0], "axisBack": [0, 0, -1],
                      "note": "origin = front-bottom corner; open = slide out along axisOut by openOut, then back along axisBack by "
                              "openBack (vehicle space); the body has a painted jamb behind it"}
    info["roofSign"] = vs(rs_c)
    info["dashSign"] = {"pos": vs(dsq), "size": [0.26, 0.07], "rows": 4,
                        "rowUV": {k[5:]: v for k, v in atlas.items() if k.startswith("dash_")},
                        "note": "the quad shows row 0 (空車, v 0.75-1.0); shift the UV by -0.25 per row"}
    info["meter"] = vs(sum(digit_pos, Vector()) / 6)
    info["meterDigits"] = {"count": 6, "pitch": pitch, "order": "Meter_Digit0 = ones (rightmost seen from the rear seat) .. "
                           "Meter_Digit5 = leftmost", "cellU": round(cw, 6), "cells": dg["chars"]}
    info["payScreen"] = vs(ci["pay"])
    info["seatCard"] = vs(ci["card"])
    info["partition"] = vs(ci["partition"])
    info["objects"] = sorted(counts)
    return info


def merge_vehicles_json(entry):
    with open(VEH_JSON, encoding="utf-8") as f:
        data = json.load(f)
    data["vehicles"]["Veh_Taxi"] = entry
    with open(VEH_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")


# ------------------------------------------------------------------------------------------------ checks and contact sheet
def reimport_check():
    """Re-imports the FBX; returns {name: tris} of the imported objects."""
    wlib.reset_scene()
    bpy.ops.import_scene.fbx(filepath=FBX)
    return {o.name: wlib.tri_count([o]) for o in bpy.context.scene.objects if o.type == "MESH"}


def winding_check():
    """Ray tests (Unity culls back faces): rays from a sphere round the car onto the closed body (LOD0 body + door) must hit front
    faces; rays from the rear-left eye into the cabin (cabin + door + body) likewise. Returns the two front-face fractions."""
    from mathutils.bvhtree import BVHTree
    import random
    dg = bpy.context.evaluated_depsgraph_get()

    def tree(names):
        vs_, ps = [], []
        for n in names:
            ob = bpy.data.objects[n]
            me = ob.evaluated_get(dg).to_mesh()
            mw = ob.matrix_world
            base = len(vs_)
            vs_ += [mw @ v.co for v in me.vertices]
            ps += [[base + k for k in p.vertices] for p in me.polygons]
        return BVHTree.FromPolygons(vs_, ps)
    rnd = random.Random(3)
    res = []
    t = tree(["Body_LOD0", "DoorRL_LOD0"])
    fr = bk = 0
    for _ in range(3000):
        a = rnd.uniform(0, 2 * math.pi)
        e = rnd.uniform(-0.2, 1.2)
        o = Vector((6 * math.cos(a) * math.cos(e), 6 * math.sin(a) * math.cos(e), 0.9 + 6 * math.sin(e)))
        tgt = Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-2.1, 2.1), rnd.uniform(0.1, 1.7)))
        d = (tgt - o).normalized()
        hit = t.ray_cast(o, d, 20.0)
        if hit[0] is None:
            continue
        fr, bk = (fr + 1, bk) if hit[1].dot(d) < 0 else (fr, bk + 1)
    res.append(fr / max(1, fr + bk))
    t = tree(["Cabin_LOD0", "DoorRL_LOD0", "Body_LOD0"])
    eye = Vector((XS - 0.01, -2.2 + SEAT_R + 0.10, ZF_REAR + 0.72))
    fr = bk = 0
    for _ in range(3000):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        hit = t.ray_cast(eye, d, 10.0)
        if hit[0] is None:
            continue
        fr, bk = (fr + 1, bk) if hit[1].dot(d) < 0 else (fr, bk + 1)
    res.append(fr / max(1, fr + bk))
    return res


def sheet_materials():
    """Cycles preview materials from the registry (albedo / emission textures, cut-out alpha, transparent glass)."""
    reg = dict(S.REG)
    for mt in bpy.data.materials:
        r = reg.get(mt.name)
        if r is None:
            continue
        mt.use_nodes = True
        nt = mt.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        col = wlib.srgb_to_linear(r["color"])
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0 - 0.8 * r["smoothness"]
        bsdf.inputs["Metallic"].default_value = r["metallic"]
        if r.get("albedo"):
            img = bpy.data.images.load(os.path.join(ROOT, r["albedo"]), check_existing=True)
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            nt.links.new(tn.outputs["Color"], mix.inputs[6])
            mix.inputs[7].default_value = (*col, 1.0)
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            if r.get("cutout"):
                nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
        if r.get("emission"):
            bsdf.inputs["Emission Strength"].default_value = 1.5
            if r.get("emissionTex"):
                img = bpy.data.images.load(os.path.join(ROOT, r["emissionTex"]), check_existing=True)
                tn = nt.nodes.new("ShaderNodeTexImage")
                tn.image = img
                nt.links.new(tn.outputs["Color"], bsdf.inputs["Emission Color"])
            else:
                bsdf.inputs["Emission Color"].default_value = (*wlib.srgb_to_linear(r["emission"]), 1.0)
        if r.get("transparent") is not None:
            bsdf.inputs["Alpha"].default_value = r["transparent"]
        # back faces are invisible, as with Unity's Standard shader (an inverted face shows as a hole in the sheet)
        outn = nt.nodes.get("Material Output")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], outn.inputs["Surface"])


def sheet():
    """Contact sheet -> Captures/world/transit/taxi_sheet.png: 3/4 front-left, 3/4 rear-left with the door open, left side, top,
    front, the rear-left eye view, a look in through the open door, LOD1, LOD2 (Cycles CPU, small)."""
    from PIL import Image, ImageDraw
    sheet_materials()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 12
    sc.render.resolution_x, sc.render.resolution_y = 520, 340
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    sc.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(140))
    sc.collection.objects.link(sun)
    ground = bpy.data.meshes.new("g")
    bmg = bmesh.new()
    bmesh.ops.create_grid(bmg, x_segments=1, y_segments=1, size=12)
    bmg.to_mesh(ground)
    gob = bpy.data.objects.new("ground", ground)
    gm = bpy.data.materials.new("ground_m")
    gm.diffuse_color = (0.25, 0.25, 0.25, 1)
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.2, 0.2, 1)
    ground.materials.append(gm)
    sc.collection.objects.link(gob)
    lamp = bpy.data.objects.new("cabin_lamp", bpy.data.lights.new("cabin_lamp", "POINT"))
    lamp.data.energy = 4.0
    lamp.location = (0.0, 0.6, 1.55)
    sc.collection.objects.link(lamp)
    ob = {o.name: o for o in sc.objects}
    lod0 = [n for n in ob if n.endswith("_LOD0") or n.startswith("Meter_Digit")]
    wheels0 = ["WheelL_LOD0", "WheelR_LOD0"]
    # the importer gives one wheel per side at the front axle: add rear copies for the sheet
    for n in ("WheelL_LOD0", "WheelR_LOD0", "WheelL_LOD1", "WheelR_LOD1"):
        cp = ob[n].copy()
        cp.location.y += 2.75
        cp.name = n + "_rear"
        sc.collection.objects.link(cp)
        ob[cp.name] = cp
    door = ob["DoorRL_LOD0"]
    closed = door.location.copy()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam

    def show(level):
        for n, o in ob.items():
            if n in ("sun", "cabin_lamp", "ground", "cam") or o.type != "MESH" or n == "ground":
                continue
            base = n.replace("_rear", "")
            o.hide_render = not base.endswith("_LOD%d" % level) and not (level == 0 and base.startswith("Meter_Digit"))
            if level == 2 and base in ("WheelL_LOD1", "WheelR_LOD1"):
                o.hide_render = False
        gob.hide_render = False

    def look(pos, tgt, lens=35.0, ortho=None):
        cam.location = Vector(pos)
        d = Vector(tgt) - Vector(pos)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler() if abs(d.normalized().z) < 0.99 else (0.0, 0.0, math.pi / 2)
        if ortho:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = ortho
        else:
            cam.data.type = "PERSP"
            cam.data.lens = lens
        cam.data.clip_start = 0.02

    eye = (XS - 0.01, -2.2 + SEAT_R + 0.10, ZF_REAR + 0.72)
    views = [
        ("3/4 front-left", 0, False, ((5.2, -6.0, 2.2), (0, -0.2, 0.8), 40)),
        ("3/4 rear-left, door open", 0, True, ((5.0, 5.6, 2.0), (0, 0.4, 0.8), 40)),
        ("left side", 0, False, ((9.0, 0, 0.95), (0, 0, 0.95), None, 5.2)),
        ("top", 0, False, ((0, 0, 9.0), (0, 0, 0), None, 5.0)),
        ("front", 0, False, ((0.0, -6.5, 1.3), (0, 0, 1.0), 45)),
        ("rear-left eye", 0, False, (eye, (eye[0] - 0.1, -1.5, eye[2] - 0.12), 16)),
        ("in through the open door", 0, True, ((2.4, 0.75, 1.35), (-0.2, 0.75, 1.0), 20)),
        ("LOD1", 1, False, ((5.2, -6.0, 2.2), (0, -0.2, 0.8), 40)),
        ("LOD2", 2, False, ((5.2, -6.0, 2.2), (0, -0.2, 0.8), 40)),
    ]
    tiles = []
    tmp = "/tmp/taxi_sheet_%d.png"
    for i, (label, level, open_, cv) in enumerate(views):
        show(level)
        door.location = closed + (Vector((OPEN_OUT, OPEN_BACK, 0)) if open_ else Vector())
        look(cv[0], cv[1], cv[2] if cv[2] else 35.0, cv[3] if len(cv) > 3 else None)
        lamp.hide_render = level != 0
        sc.render.filepath = tmp % i
        bpy.ops.render.render(write_still=True)
        im = Image.open(tmp % i).convert("RGB")
        ImageDraw.Draw(im).text((8, 6), label, fill=(255, 255, 255))
        tiles.append(im)
    door.location = closed
    W_, H_ = tiles[0].size
    out = Image.new("RGB", (W_ * 3, H_ * 3), (20, 20, 20))
    for i, im in enumerate(tiles):
        out.paste(im, ((i % 3) * W_, (i // 3) * H_))
    os.makedirs(os.path.dirname(SHEET), exist_ok=True)
    out.save(SHEET)
    wlib.log("taxi", "sheet ->", os.path.relpath(SHEET, ROOT))


def main():
    args = sys.argv[1:]
    wlib.reset_scene()
    entry = build(textures="--notex" not in args)
    merge_vehicles_json(entry)
    wlib.log("taxi", "Veh_Taxi entry merged into", os.path.relpath(VEH_JSON, ROOT))
    got = reimport_check()
    want = {"Body_LOD0", "Body_LOD1", "Body_LOD2", "WheelL_LOD0", "WheelR_LOD0", "WheelL_LOD1", "WheelR_LOD1", "Driver_LOD0",
            "DoorRL_LOD0", "Cabin_LOD0", "RoofSign_LOD0", "DashSign_LOD0"} | {"Meter_Digit%d" % k for k in range(6)}
    missing = want - set(got)
    wlib.log("taxi", "re-import:", len(got), "objects", "missing: %s" % sorted(missing) if missing else "all expected names present")
    fl = [o for o in bpy.context.scene.objects if o.name == "WheelL_LOD0"][0]
    wf = [w for w in entry["wheels"] if w["side"] == "L" and w["front"]][0]["pos"]
    wlib.log("taxi", "front-left wheel json", wf, "object", vs(fl.location))
    ext, cab = winding_check()
    wlib.log("taxi", "front-face fraction: exterior %.3f, cabin from the rear-left eye %.3f" % (ext, cab))
    if "--sheet" in args:
        sheet()


if __name__ == "__main__":
    main()
