"""trains_build.py - the trains and the moving crossing parts of Living Iwatsuki M4 (Design/TownLife/BUILD_PROMPT.md 8.1, 8.3).

Run:  /home/user/bpyvenv/bin/python Tools/world/trains/trains_build.py          (about 1 min)

Writes Assets/Iwatsuki/Art/Trains/:
  Train_<T>_Cab.fbx    T = A (6-car type) or B (5-car type): a driving car, cab at the FRONT (-Y in Blender = +z in vehicle space)
  Train_<T>_Mid.fbx    a middle car without pantograph
  Train_<T>_MidP.fbx   a middle car with a single-arm pantograph, raised to the contact wire (4.85 m above the rail head)
     objects: Body_LOD0 (shell, doors, bands, roof, under-floor), Glass_LOD0 (all glazing, own object: transparent in Unity),
              Interior_LOD0 (floor, inner walls, ceiling, longitudinal seats, straps, LED strips), Bogie_LOD0 (one bogie frame,
              origin at its centre; Unity places it at both bogie centres), Wheelset_LOD0 (one axle with two wheels, origin on the
              axle; placed at the four axles), Body_LOD1 (shell with opaque window bands), Body_LOD2 (two boxes)
  Crossing_Barrier.fbx the crossing barrier of streets_kit.crossing_barrier split: Post_LOD0 (post, cap, counterweight) and Arm_LOD0
                       (origin on the hinge) + empty Arm_Tip at the arm's tip, in the kit's own frame, so the pair sits exactly where
                       the baked Prop_CrossingBarrier is (DECISIONS TL-19: the old mesh is hidden, its baked shadow may linger)
  Crossing_Arrows.fbx  the train-direction indicator for Prop_CrossingLights (missing on the kit): a black box under the lamps with
                       two arrow lenses per face (ArrowP_F<k> points +X, ArrowN_F<k> points -X in the kit frame); empties
                       <name>_Tip mark each arrow's tip so Unity reads the pointing direction
  Trains.json          the colour / smoothness / metallic of the train materials (Unity makes TR_*.mat from them), and per car: length, width, height, bogie centres, axle offsets, wheel radius, cab lamp positions
                       (vehicle space: x right, y up, z forward, origin = car centre on the rail head)

Design: a stainless 20 m commuter car, 2.80 m wide, 4 doors a side, longitudinal seats, LED ceiling strips, the line's blue band
above and bright-green band below the windows (W§5a: no operator name, logo, number or copy of a real front end). Type A: flat
raked front with a black glass mask; type B: a rounded nose, a deeper mask and a green skirt. Our own geometry, nothing to credit.
Blender axes as everywhere (WORLD.md): front = -Y, the car's right = -X, z up; vehicle space = (-x, z, -y).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.normpath(os.path.join(HERE, "..", "blender"))
sys.path.insert(0, BL)
sys.path.insert(0, os.path.join(BL, "..", "textures"))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import wlib  # noqa: E402
import streets_lib as S  # noqa: E402
import streets_cars as C  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Trains")

BODY, BLUE, GREEN, MASK, ROOF = "IW_Train_Body", "IW_Train_Blue", "IW_Train_Green", "IW_Train_Mask", "IW_Train_Roof"
UNDER, BOGIE, WHEEL, GLASS, DOOR = "IW_Train_Under", "IW_Train_Bogie", "IW_Train_Wheel", "IW_Train_Glass", "IW_Train_Door"
WALL, CEIL, FLOOR, SEAT, LED = "IW_Train_Wall", "IW_Train_Ceiling", "IW_Train_Floor", "IW_Train_Seat", "IW_Train_LED"
STRAP, POLE = "IW_Train_Strap", "IW_Train_Pole"
HEAD, TAIL, DEST, WINLIT, GANG, PANTO = ("IW_Train_HeadLamp", "IW_Train_TailLamp", "IW_Train_Dest", "IW_Train_WindowBand",
                                         "IW_Train_Gangway", "IW_Train_Panto")

L, W = 20.0, 2.80          # car over couplers, body width
HB = 19.5 / 2              # half body length
Z_SKIRT, Z_FLOOR, Z_WIN0, Z_WIN1, Z_EAVE, Z_ROOF = 1.00, 1.15, 1.95, 2.85, 3.45, 3.72
BOGIE_Y, AXLE_DY, WHEEL_R = 6.9, 1.05, 0.43
DOORS = (-7.23, -2.41, 2.41, 7.23)
DOOR_W, Z_DOOR1 = 1.30, 3.02
PANTO_H = 4.85

for _n, _c, _s, _m in ((BODY, (0.62, 0.63, 0.64), 0.55, 0.6), (BLUE, (0.0, 0.36, 0.70), 0.5, 0.0), (GREEN, (0.42, 0.74, 0.22), 0.5, 0.0),
                       (MASK, (0.015, 0.015, 0.02), 0.85, 0.0), (ROOF, (0.40, 0.40, 0.41), 0.25, 0.2), (UNDER, (0.07, 0.07, 0.075), 0.2, 0.0),
                       (BOGIE, (0.05, 0.05, 0.05), 0.25, 0.0), (WHEEL, (0.33, 0.31, 0.29), 0.5, 0.7), (GLASS, (0.10, 0.12, 0.12), 0.95, 0.0),
                       (DOOR, (0.58, 0.59, 0.60), 0.55, 0.6), (WALL, (0.80, 0.80, 0.78), 0.3, 0.0), (CEIL, (0.88, 0.88, 0.86), 0.2, 0.0),
                       (FLOOR, (0.42, 0.40, 0.37), 0.3, 0.0), (SEAT, (0.16, 0.38, 0.58), 0.1, 0.0), (LED, (0.95, 0.95, 0.92), 0.5, 0.0),
                       (STRAP, (0.85, 0.85, 0.80), 0.4, 0.0), (POLE, (0.72, 0.72, 0.72), 0.7, 0.8), (HEAD, (0.85, 0.85, 0.80), 0.9, 0.0),
                       (TAIL, (0.35, 0.03, 0.03), 0.9, 0.0), (DEST, (0.10, 0.08, 0.03), 0.8, 0.0), (WINLIT, (0.05, 0.06, 0.06), 0.9, 0.0),
                       (GANG, (0.08, 0.08, 0.08), 0.2, 0.0), (PANTO, (0.30, 0.30, 0.32), 0.4, 0.5), ("IW_Crossing_Arrow_Off", (0.12, 0.06, 0.03), 0.6, 0.0)):
    S.reg(_n, _c, smooth=_s, metal=_m)


def obj(m, name):
    return m.to_object(name)


def empty(name, p):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = Vector(p)
    return e


def vs(p):
    return [round(-p[0], 4), round(p[2], 4), round(-p[1], 4)]


def side_layout(cab):
    """Along-car pieces of one side wall: (y0, y1, kind) with kind door | window | pier | cab."""
    y0 = -HB + (2.0 if cab else 0.35)
    out = []
    if cab:
        out.append((-HB, y0, "cab"))
    else:
        out.append((-HB, y0, "pier"))
    y = y0
    for dc in DOORS:
        a, b = dc - DOOR_W / 2, dc + DOOR_W / 2
        if a > y + 0.25:
            # pier, window(s), pier between the doors
            span = a - y
            if span > 2.4:
                n = 2 if span > 3.0 else 1
                pw = 0.22
                ww = (span - pw * (n + 1)) / n
                yy = y
                for k in range(n):
                    out.append((yy, yy + pw, "pier")); yy += pw
                    out.append((yy, yy + ww, "window")); yy += ww
                out.append((yy, a, "pier"))
            else:
                out.append((y, a, "pier"))
        out.append((a, b, "door"))
        y = b
    end = HB - 0.35
    span = end - y
    if span > 1.2:
        out.append((y, y + 0.22, "pier"))
        out.append((y + 0.22, end - 0.22, "window"))
        out.append((end - 0.22, end, "pier"))
    else:
        out.append((y, end, "pier"))
    out.append((end, HB, "pier"))
    return out


def side_wall(body, glass, inner, sg, cab, lod):
    """One side (sg = +1: Blender +X = the car's left, -1: right). Outer skin at x = sg * W/2, inner face 0.06 m in."""
    xo = sg * W / 2
    xi = sg * (W / 2 - 0.06)
    out_n = Vector((sg, 0, 0))

    def quad(m, y0, y1, z0, z1, x, mat, outward):
        pts = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
        m.poly([Vector(p) for p in pts], mat, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], out=outward)
    for y0, y1, kind in side_layout(cab):
        if kind in ("pier", "cab"):
            quad(body, y0, y1, Z_SKIRT, Z_EAVE, xo, BODY, out_n)
            if lod == 0:
                quad(inner, y0, y1, Z_FLOOR, Z_EAVE - 0.1, xi, WALL, -out_n)
        elif kind == "window":
            quad(body, y0, y1, Z_SKIRT, Z_WIN0, xo, BODY, out_n)
            quad(body, y0, y1, Z_WIN1, Z_EAVE, xo, BODY, out_n)
            if lod == 0:
                quad(glass, y0, y1, Z_WIN0, Z_WIN1, xo - sg * 0.02, GLASS, out_n)
                quad(inner, y0, y1, Z_FLOOR, Z_WIN0, xi, WALL, -out_n)
                quad(inner, y0, y1, Z_WIN1, Z_EAVE - 0.1, xi, WALL, -out_n)
                # window reveal (sill, head, jambs)
                for z in (Z_WIN0, Z_WIN1):
                    body.poly([Vector((xo, y0, z)), Vector((xo, y1, z)), Vector((xi, y1, z)), Vector((xi, y0, z))], BODY,
                              out=Vector((0, 0, 1 if z == Z_WIN0 else -1)))
            else:
                quad(body, y0, y1, Z_WIN0, Z_WIN1, xo, WINLIT, out_n)
        else:  # door: two leaves with tall windows, slightly recessed
            xd = xo - sg * 0.03
            quad(body, y0, y1, Z_DOOR1, Z_EAVE, xo, BODY, out_n)
            quad(body, y0, y1, Z_SKIRT, Z_FLOOR, xo, BODY, out_n)
            if lod == 0:
                for a, b in ((y0, (y0 + y1) / 2 - 0.01), ((y0 + y1) / 2 + 0.01, y1)):
                    quad(body, a, b, Z_FLOOR, 2.05, xd, DOOR, out_n)
                    quad(body, a, b, 2.80, Z_DOOR1, xd, DOOR, out_n)
                    quad(body, a, a + 0.09, 2.05, 2.80, xd, DOOR, out_n)
                    quad(body, b - 0.09, b, 2.05, 2.80, xd, DOOR, out_n)
                    quad(glass, a + 0.09, b - 0.09, 2.05, 2.80, xd, GLASS, out_n)
                quad(inner, y0, y1, Z_DOOR1, Z_EAVE - 0.1, xi, WALL, -out_n)
                body.poly([Vector((xo, y0, Z_DOOR1)), Vector((xo, y1, Z_DOOR1)), Vector((xd, y1, Z_DOOR1)), Vector((xd, y0, Z_DOOR1))],
                          BODY, out=Vector((0, 0, -1)))
            else:
                quad(body, y0, y1, Z_FLOOR, Z_DOOR1, xo, DOOR, out_n)
        # bands: blue above the windows, bright green below (continuous over doors, as the line's stickers)
    for z0, z1, mat in ((Z_WIN1 + 0.05, Z_WIN1 + 0.17, BLUE), (Z_WIN0 - 0.16, Z_WIN0 - 0.06, GREEN)):
        quad(body, -HB + (0.2 if not cab else 0.0), HB - 0.05, z0, z1, xo + sg * 0.006, mat, out_n)


def roof_profile():
    """Half cross-section of the roof from the eave (x = W/2, Z_EAVE) to the crown (x = 0, Z_ROOF)."""
    pts = []
    for k in range(6):
        t = k / 5
        a = t * math.pi / 2
        x = W / 2 * math.cos(a) * (1 - 0.02 * t)
        z = Z_EAVE + (Z_ROOF - Z_EAVE) * math.sin(a)
        pts.append((x, z))
    return pts


def roof(m, y0, y1):
    prof = roof_profile()
    for sg in (1, -1):
        for k in range(len(prof) - 1):
            (xa, za), (xb, zb) = prof[k], prof[k + 1]
            m.poly([Vector((sg * xa, y0, za)), Vector((sg * xa, y1, za)), Vector((sg * xb, y1, zb)), Vector((sg * xb, y0, zb))],
                   ROOF, out=Vector((sg * (xa + xb) / 2, 0, (za + zb) / 2 - Z_EAVE + 0.4)))
    # gutters
    for sg in (1, -1):
        m.box((sg * (W / 2 - 0.01), (y0 + y1) / 2, Z_EAVE + 0.02), (0.05, y1 - y0, 0.05), ROOF)


def end_section(y, sg_y):
    """Closed cross-section polygon (x, z) of the body end (for end walls), bottom at the skirt."""
    prof = roof_profile()
    pts = [(W / 2, Z_SKIRT)] + [(x, z) for x, z in prof] + [(-x, z) for x, z in reversed(prof)][1:] + [(-W / 2, Z_SKIRT)]
    return [Vector((x, y, z)) for x, z in pts]


def end_wall(m, inner, y, outward, lod, gangway=True):
    pts = end_section(y, outward)
    m.poly(pts, BODY, out=Vector((0, outward, 0)))
    if gangway:
        m.box((0, y + outward * 0.13, 2.1), (1.2, 0.26, 2.1), GANG)          # bellows
    if lod == 0:
        yi = y - outward * 0.06
        ip = [Vector((p.x * 0.96, yi, min(p.z, Z_EAVE - 0.1))) for p in end_section(yi, -outward) if p.z >= Z_SKIRT]
        ip = [Vector((W / 2 - 0.06, yi, Z_FLOOR))] + [q for q in ip if q.z > Z_FLOOR] + [Vector((-(W / 2 - 0.06), yi, Z_FLOOR))]
        inner.poly(ip, WALL, out=Vector((0, -outward, 0)))


def cab_front(m, glass, typ, lod):
    """The cab end at -Y. Type A: flat front raked 6 degrees, black mask; type B: rounded nose, deeper mask, green skirt."""
    y = -HB
    lamps = {}
    if typ == "A":
        rake = math.radians(6)
        def P(x, z):
            return Vector((x, y - (z - Z_SKIRT) * 0.0 + (z - 2.0) * math.tan(rake) * (1 if z > 2.0 else 0), z))
        outline = [P(W / 2, Z_SKIRT)] + [P(x, z) for x, z in roof_profile()] + [P(-x, z) for x, z in reversed(roof_profile())][1:] + [P(-W / 2, Z_SKIRT)]
        m.poly(outline, BODY, out=Vector((0, -1, 0)))
        # mask: a black glass panel over the upper half, a lower black band with the lamps
        f = -0.012
        m.poly([P(1.32, 1.80) + Vector((0, f, 0)), P(-1.32, 1.80) + Vector((0, f, 0)), P(-1.28, 3.35) + Vector((0, f, 0)), P(1.28, 3.35) + Vector((0, f, 0))], MASK, out=Vector((0, -1, 0)))
        if lod == 0:
            g = -0.02
            glass.poly([P(1.15, 2.08) + Vector((0, g, 0)), P(-1.15, 2.08) + Vector((0, g, 0)), P(-1.12, 3.00) + Vector((0, g, 0)), P(1.12, 3.00) + Vector((0, g, 0))], GLASS, out=Vector((0, -1, 0)))
        m.poly([P(1.38, 1.22), P(-1.38, 1.22), P(-1.38, 1.62), P(1.38, 1.62)], MASK, out=Vector((0, -1, 0)))
        m.poly([p + Vector((0, -0.006, 0)) for p in (P(1.39, 1.66), P(-1.39, 1.66), P(-1.39, 1.76), P(1.39, 1.76))], GREEN, out=Vector((0, -1, 0)))
        m.poly([p + Vector((0, -0.006, 0)) for p in (P(1.30, 3.38), P(-1.30, 3.38), P(-1.30, 3.44), P(1.30, 3.44))], BLUE, out=Vector((0, -1, 0)))
        zl = 1.42
        for sg in (1, -1):
            hp = P(sg * 1.05, zl) + Vector((0, -0.02, 0)); tp = P(sg * 0.72, zl) + Vector((0, -0.02, 0))
            m.disc(hp, (0, -1, 0), 0.09, 12, HEAD)
            m.disc(tp, (0, -1, 0), 0.06, 10, TAIL)
            lamps["head" + ("L" if sg > 0 else "R")] = vs(hp)
            lamps["tail" + ("L" if sg > 0 else "R")] = vs(tp)
        d = P(0, 3.18) + Vector((0, -0.025, 0))
        m.poly([d + Vector((0.55, 0, -0.1)), d + Vector((-0.55, 0, -0.1)), d + Vector((-0.55, 0, 0.1)), d + Vector((0.55, 0, 0.1))], DEST, out=Vector((0, -1, 0)))
    else:
        # rounded nose: the front bulges 0.45 m at mid height, sides curve in plan
        nose = 0.45
        def P(x, z):
            bz = math.sin(min(1.0, max(0.0, (z - Z_SKIRT) / (Z_ROOF - Z_SKIRT))) * math.pi) ** 0.8
            bx = 1 - (abs(x) / (W / 2)) ** 2.2
            return Vector((x * (1 - 0.06 * bz), y - nose * bz * max(0.0, bx), z))
        cols = [W / 2 * (1 - 2 * i / 10) for i in range(11)]
        zs = [Z_SKIRT, 1.4, 1.8, 2.2, 2.6, 3.0, 3.3, Z_EAVE]
        for j in range(len(zs) - 1):
            for i in range(len(cols) - 1):
                za, zb = zs[j], zs[j + 1]
                mid = (za + zb) / 2
                mat = MASK if 1.75 <= mid <= 3.25 and abs((cols[i] + cols[i + 1]) / 2) < 1.25 else GREEN if mid < 1.4 else BODY
                m.poly([P(cols[i], za), P(cols[i + 1], za), P(cols[i + 1], zb), P(cols[i], zb)], mat, out=Vector((0, -1, 0)))
        # roof cap from the eave to the crown over the nose
        prof = roof_profile()
        for k in range(len(prof) - 1):
            (xa, za), (xb, zb) = prof[k], prof[k + 1]
            for sg in (1, -1):
                a0, b0 = P(sg * xa, Z_EAVE), P(sg * xb, Z_EAVE)
                m.poly([Vector((a0.x, a0.y, za)), Vector((b0.x, b0.y, zb)), Vector((sg * xb, y + 0.3, zb)), Vector((sg * xa, y + 0.3, za))], ROOF,
                       out=Vector((0, -0.5, 1)))
        # the roof's own first 0.3 m, side fillers between the nose outline and the body sides
        for sg in (1, -1):
            pts = [P(sg * W / 2, z) for z in zs]
            for j in range(len(pts) - 1):
                m.poly([pts[j], pts[j + 1], Vector((sg * W / 2, y + 0.3, zs[j + 1])), Vector((sg * W / 2, y + 0.3, zs[j]))], BODY,
                       out=Vector((sg, -0.2, 0)))
        if lod == 0:
            g = Vector((0, -0.02, 0))
            glass.poly([P(1.05, 2.0) + g, P(-1.05, 2.0) + g, P(-1.0, 3.05) + g, P(1.0, 3.05) + g], GLASS, out=Vector((0, -1, 0)))
        zl = 1.58
        for sg in (1, -1):
            hp = P(sg * 1.0, zl) + Vector((0, -0.03, 0)); tp = P(sg * 1.22, zl) + Vector((0, -0.03, 0))
            m.disc(hp, (0, -1, 0), 0.1, 12, HEAD)
            m.disc(tp, (0, -1, 0), 0.055, 10, TAIL)
            lamps["head" + ("L" if sg > 0 else "R")] = vs(hp)
            lamps["tail" + ("L" if sg > 0 else "R")] = vs(tp)
        d = P(0, 3.2) + Vector((0, -0.03, 0))
        m.poly([d + Vector((0.6, 0, -0.09)), d + Vector((-0.6, 0, -0.09)), d + Vector((-0.6, 0, 0.09)), d + Vector((0.6, 0, 0.09))], DEST, out=Vector((0, -1, 0)))
    # skirt / snow plough under the cab
    m.box((0, y + 0.25, 0.75), (2.4, 0.12, 0.5), UNDER)
    m.box((0, y - 0.15, 0.85), (0.35, 0.5, 0.25), UNDER)                       # coupler
    return lamps


def underfloor(m, cab):
    m.poly([Vector((W / 2 - 0.05, -HB, Z_SKIRT)), Vector((-(W / 2 - 0.05), -HB, Z_SKIRT)), Vector((-(W / 2 - 0.05), HB, Z_SKIRT)),
            Vector((W / 2 - 0.05, HB, Z_SKIRT))], UNDER, out=Vector((0, 0, -1)))
    for y0, y1, w in ((-5.2, -2.0, 2.3), (-1.5, 1.6, 2.2), (2.1, 5.2, 2.3)):
        m.box((0, (y0 + y1) / 2, 0.68), (w, y1 - y0, 0.62), UNDER)
    if not cab:
        for sg in (-1, 1):
            m.box((0, sg * (HB + 0.05), 0.85), (0.3, 0.4, 0.22), UNDER)        # couplers


def interior(m, cab):
    x = W / 2 - 0.07
    y0 = -HB + (2.05 if cab else 0.4)
    y1 = HB - 0.4
    m.poly([Vector((x, y0, Z_FLOOR)), Vector((-x, y0, Z_FLOOR)), Vector((-x, y1, Z_FLOOR)), Vector((x, y1, Z_FLOOR))], FLOOR, out=Vector((0, 0, 1)))
    zc = Z_EAVE - 0.12
    m.poly([Vector((x, y0, zc)), Vector((-x, y0, zc)), Vector((-x, y1, zc)), Vector((x, y1, zc))], CEIL, out=Vector((0, 0, -1)))
    for sg in (1, -1):                                                         # LED strips, two lines
        xs = sg * 0.62
        m.poly([Vector((xs + 0.08, y0 + 0.3, zc - 0.01)), Vector((xs - 0.08, y0 + 0.3, zc - 0.01)), Vector((xs - 0.08, y1 - 0.3, zc - 0.01)),
                Vector((xs + 0.08, y1 - 0.3, zc - 0.01))], LED, out=Vector((0, 0, -1)))
    # longitudinal seats between the doors, both sides; grab poles at the seat ends; straps along two rails
    gaps = [(y0 + 0.1, DOORS[0] - DOOR_W / 2 - 0.1)] + [(DOORS[i] + DOOR_W / 2 + 0.1, DOORS[i + 1] - DOOR_W / 2 - 0.1) for i in range(3)] + \
           [(DOORS[3] + DOOR_W / 2 + 0.1, y1 - 0.1)]
    for a, b in gaps:
        if b - a < 0.8:
            continue
        for sg in (1, -1):
            xs = sg * (W / 2 - 0.36)
            m.box((xs, (a + b) / 2, Z_FLOOR + 0.40), (0.52, b - a, 0.1), SEAT)
            m.box((sg * (W / 2 - 0.12), (a + b) / 2, Z_FLOOR + 0.70), (0.1, b - a, 0.5), SEAT)
            m.box((xs, (a + b) / 2, Z_FLOOR + 0.18), (0.42, b - a, 0.34), WALL)
            for yy in (a, b):
                m.cyl((sg * (W / 2 - 0.62), yy, Z_FLOOR + 0.35), (sg * (W / 2 - 0.62), yy, zc), 0.016, 6, POLE)
    for sg in (1, -1):
        xr = sg * 0.75
        m.cyl((xr, y0 + 0.2, 1.98 + Z_FLOOR - 0.10), (xr, y1 - 0.2, 1.98 + Z_FLOOR - 0.10), 0.014, 6, POLE, cap0=True)
        yy = y0 + 0.5
        while yy < y1 - 0.4:
            if all(abs(yy - d) > DOOR_W / 2 + 0.1 for d in DOORS):
                m.cyl((xr, yy, 1.98 + Z_FLOOR - 0.10), (xr, yy, 1.98 + Z_FLOOR - 0.36), 0.012, 4, STRAP)
                S.MB.lathe(m, (xr, yy, 1.98 + Z_FLOOR - 0.43), [(0.07, -0.05), (0.075, 0.0), (0.07, 0.05)], 8, STRAP, axis=(0, 1, 0), cap_top=False)
            yy += 0.42


def bogie():
    m = C.CarMB()
    for sg in (1, -1):
        m.box((sg * 0.98, 0, 0.56), (0.18, 2.9, 0.3), BOGIE)                    # side frame
        m.box((sg * 0.98, 0, 0.38), (0.16, 0.5, 0.16), BOGIE)                   # axle-box spring
        for dy in (-AXLE_DY, AXLE_DY):
            m.cyl((sg * 0.98, dy, WHEEL_R), (sg * 1.12, dy, WHEEL_R), 0.13, 10, BOGIE)
    m.box((0, 0, 0.62), (2.0, 0.5, 0.26), BOGIE)                                 # bolster
    m.box((0, 0.0, 0.88), (1.5, 0.35, 0.2), UNDER)
    return m


def wheelset():
    m = C.CarMB()
    g = 1.067 / 2 + 0.035
    for sg in (1, -1):
        x0 = sg * g
        m.cyl((x0 - sg * 0.07, 0, WHEEL_R), (x0 + sg * 0.06, 0, WHEEL_R), WHEEL_R, 18, WHEEL, cap0=True, cap1=True)
        m.cyl((x0 - sg * 0.08, 0, WHEEL_R), (x0 - sg * 0.07, 0, WHEEL_R), WHEEL_R + 0.03, 18, WHEEL, cap0=True, cap1=False)   # flange
    m.cyl((-g - 0.12, 0, WHEEL_R), (g + 0.12, 0, WHEEL_R), 0.08, 8, WHEEL, cap0=True)
    return m


def pantograph(m, y):
    base = Z_ROOF + 0.06
    m.box((0, y, base), (1.3, 1.1, 0.12), PANTO)
    for sg in (1, -1):
        m.box((sg * 0.55, y, base - 0.05), (0.12, 0.12, 0.1), "IW_Train_Under")   # insulators
    hinge = Vector((0, y + 0.45, base + 0.1))
    knee = Vector((0, y - 0.55, base + 0.1 + (PANTO_H - base - 0.1) * 0.55))
    head = Vector((0, y + 0.05, PANTO_H - 0.05))
    for dx in (-0.12, 0.12):
        m.cyl(hinge + Vector((dx, 0, 0)), knee + Vector((dx * 0.3, 0, 0)), 0.035, 6, PANTO)
    m.cyl(knee, head, 0.03, 6, PANTO)
    m.cyl(hinge + Vector((0, -0.2, 0)), knee + Vector((0, 0.15, -0.3)), 0.012, 4, PANTO)                  # balance rod
    m.box((0, head.y, PANTO_H - 0.02), (1.7, 0.08, 0.05), PANTO)                                           # collector head
    for sg in (1, -1):
        m.cyl((sg * 0.85, head.y, PANTO_H - 0.02), (sg * 0.98, head.y, PANTO_H - 0.12), 0.02, 4, PANTO)


def build_car(typ, kind):
    S.clear_objects()
    cab = kind == "Cab"
    obs = []
    lamps = {}
    for lod in (0, 1):
        body, glass, inner = C.CarMB(), C.CarMB(), C.CarMB()
        for sg in (1, -1):
            side_wall(body, glass, inner, sg, cab, lod)
        roof(body, -HB + (0.3 if cab and typ == "B" else 0.0), HB)
        if cab:
            lamps = cab_front(body, glass, typ, lod)
        else:
            end_wall(body, inner, -HB, -1, lod)
        end_wall(body, inner, HB, 1, lod)
        underfloor(body, cab)
        if kind == "MidP":
            pantograph(body, -BOGIE_Y)
        if lod == 0:
            interior(inner, cab)
            obs.append(obj(body, "Body_LOD0"))
            obs.append(obj(glass, "Glass_LOD0"))
            obs.append(obj(inner, "Interior_LOD0"))
        else:
            obs.append(obj(body, "Body_LOD1"))
    m = C.CarMB()
    m.box((0, 0, (Z_SKIRT + Z_EAVE) / 2), (W, 2 * HB, Z_EAVE - Z_SKIRT), BODY, top=False)
    m.box((0, 0, (Z_WIN0 + Z_WIN1) / 2), (W + 0.01, 2 * HB - 0.6, Z_WIN1 - Z_WIN0), WINLIT, top=False)
    m.box((0, 0, Z_EAVE + 0.12), (W - 0.1, 2 * HB, 0.24), ROOF)
    m.box((0, 0, 0.6), (2.3, 2 * HB - 2, 0.8), UNDER, top=False)
    obs.append(obj(m, "Body_LOD2"))
    b = bogie(); obs.append(obj(b, "Bogie_LOD0"))
    w = obj(wheelset(), "Wheelset_LOD0")
    w.data.transform(Matrix.Translation((0, 0, -WHEEL_R)))      # origin on the axle (Unity spins it about its own x)
    w.location = (0, 0, WHEEL_R)
    obs.append(w)
    obs.append(empty("FrontMarker", (0, -HB, 1.0)))              # orientation check in Unity: must land at vehicle z = +HB
    name = "Train_%s_%s" % (typ, kind)
    tris = S.export(obs, os.path.join(OUT, name + ".fbx"))
    wlib.log("trains", name, tris, "tris")
    return {"length": L, "bodyLength": 2 * HB, "width": W, "height": Z_ROOF, "cab": cab, "pantograph": kind == "MidP",
            "bogies": [vs((0, -BOGIE_Y, 0))[2], vs((0, BOGIE_Y, 0))[2]], "axleOffset": AXLE_DY, "wheelRadius": WHEEL_R, "lamps": lamps,
            "doors": [vs((0, d, 0))[2] for d in DOORS]}


def crossing_parts():
    """Barrier post + arm (hinge pivot) and the arrow indicator, in the kit frames of streets_kit.crossing_barrier / crossing_lights."""
    S.clear_objects()
    length, side = 5.0, 1
    m = S.MB()
    m.box((0, 0, 0.6), (0.38, 0.38, 1.2), "IW_Stripe_YB", top=True)
    m.box((0, 0, 1.25), (0.42, 0.42, 0.1), "IW_Prop_PlasticBlack")
    m.box((-side * 0.35, 0, 0.95), (0.3, 0.12, 0.2), "IW_Prop_PlasticBlack")
    post = m.to_object("Post_LOD0")
    a = S.MB()
    a.box((side * (length / 2 + 0.1), 0, 0.95), (length - 0.2, 0.09, 0.09), "IW_Stripe_YB")
    a.box((side * (length - 0.02), -0.05, 0.95), (0.06, 0.01, 0.06), "IW_Signal_Red_Off")
    a.box((side * (length - 0.02), 0.05, 0.95), (0.06, 0.01, 0.06), "IW_Signal_Red_Off")
    arm = a.to_object("Arm_LOD0")
    hinge = Vector((side * 0.2, 0, 0.95))
    me = arm.data
    me.transform(Matrix.Translation(-hinge))
    arm.location = hinge
    tip = empty("Arm_Tip", (side * (length - 0.02), 0, 0.95))
    S.export([post, arm, tip], os.path.join(OUT, "Crossing_Barrier.fbx"))
    # arrows
    S.clear_objects()
    obs = []
    z = 2.36
    m = S.MB()
    m.box((0, 0, z), (0.62, 0.16, 0.2), "IW_Prop_PlasticBlack", bottom=True)
    m.cyl((0, 0, z + 0.1), (0, 0, z + 0.18), 0.03, 6, "IW_Prop_PlasticBlack")
    obs.append(m.to_object("ArrowBox_LOD0"))
    for k, face in enumerate((-1, 1)):
        y = face * 0.081
        for nm, dx in (("P", 1), ("N", -1)):
            cx = dx * 0.15
            t = Vector((cx + dx * 0.1, y, z)); base = cx - dx * 0.1
            pts = [Vector((base, y, z - 0.03)), Vector((cx, y, z - 0.03)), Vector((cx, y, z - 0.07)), t, Vector((cx, y, z + 0.07)),
                   Vector((cx, y, z + 0.03)), Vector((base, y, z + 0.03))]
            mm = C.CarMB()
            mm.poly(pts, "IW_Crossing_Arrow_Off", out=Vector((0, face, 0)))
            o = mm.to_object("Arrow%s_F%d" % (nm, k))
            obs.append(o)
            obs.append(empty("Arrow%s_F%d_Tip" % (nm, k), t))
            obs.append(empty("Arrow%s_F%d_Tail" % (nm, k), Vector((base, y, z))))
    S.export(obs, os.path.join(OUT, "Crossing_Arrows.fbx"))
    wlib.log("trains", "crossing parts written")


def main():
    os.makedirs(OUT, exist_ok=True)
    wlib.reset_scene()
    info = {}
    for typ in ("A", "B"):
        for kind in ("Cab", "Mid", "MidP"):
            info["Train_%s_%s" % (typ, kind)] = build_car(typ, kind)
    crossing_parts()
    S.clear_objects()
    with open(os.path.join(OUT, "Trains.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "Tools/world/trains/trains_build.py: train cars of Living Iwatsuki M4. Vehicle space (x right, y up, z forward, "
                           "origin = car centre on the rail head); the cab of a Cab car is at +z. Generated: do not edit.",
                   "consists": {"A": ["Cab", "MidP", "Mid", "MidP", "Mid", "Cab"], "B": ["Cab", "MidP", "Mid", "MidP", "Cab"]},
                   "cars": info,
                   "materials": {k: {"color": v["color"], "smoothness": v["smoothness"], "metallic": v["metallic"]}
                                 for k, v in S.REG.items() if k.startswith("IW_Train_") or k.startswith("IW_Crossing_Arrow")}},
                  f, indent=1, sort_keys=True)
        f.write("\n")
    wlib.log("trains", "wrote", len(info), "cars to", OUT)


if __name__ == "__main__":
    main()
