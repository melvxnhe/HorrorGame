"""share_build.py - the のりば rental e-scooter (seated, stand-up step), Design/Scooter/BUILD_PROMPT.md 8.1 (answers 3, 4, 11 of section 2).

Run:  /home/user/bpyvenv/bin/python Tools/world/share/share_build.py              (a few seconds: build, export, re-import check)
      /home/user/bpyvenv/bin/python Tools/world/share/share_build.py --preview /tmp/share_preview   (+ three preview PNGs)

Writes Assets/Game/Art/Share/:
  ShareScooter.fbx   one FBX, every moving or switched part its own object with its origin on its pivot (the bike's pattern,
                     Tools/world/bike/bike_build.py):
                       WheelF_LOD0 / WheelR_LOD0   14 in wheels, solid tyres, hub motor drum on the rear (origin on the axle)
                       Steer_LOD0      fork, front mudguard, stem, lamp housing, basket, bar, grips, levers, throttle, mirror,
                                       display housing (origin on the steering axis at the bottom of the head tube; turns
                                       about "steer.axis")
                       LampLens_LOD0   headlight lens alone (answer 4: emissive lens, no Light; the assembler swaps Off / On)
                       SpeedLamp_LOD0  the green 最高速度表示灯 dome on top of the stem
                       Bar0_LOD0 .. Bar3_LOD0   the 4 battery segments on the display, left to right as the rider sees them
                       LockLed_LOD0    lock LED on the top of the tail, at the rear
                       Plate_LOD0      white 10 x 10 cm number plate (answer 11; blank, the number is a TextMesh in Unity);
                                       origin on the centre of its outer (rear) face
                       ForearmL_LOD0 / ForearmR_LOD0   first-person forearms + hands on the grips (origin at the elbow)
                       Frame_LOD0, Deck_LOD0, Body_LOD0, Seat_LOD0, Stand_LOD0   static parts (the side stand modelled DOWN,
                                       origin on its pivot; "stand.upDeg" about vehicle x folds it back)
  ShareScooter.json  dimensions, pivots, axes and the material table in VEHICLE space (Unity axes of the scooter root: x right,
                     y up, z forward, origin = between the wheel contact points on the ground). Generated: do not edit.

Own geometry only (nothing to credit, no brand, no text, no logo: the operator area on the rear body is plain violet paint,
answer 3). Blender axes as in the world (WORLD.md): front = -Y, the scooter's right = -X, z up; vehicle space = (-x, z, -y).
The script ends with a near-plane check (every first-person vertex at least 0.35 m from the eye, bar straight and turned
+-35 deg, PLAN.md "Handling") and a re-import of the written FBX that checks every required object and its pivot.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "traffic")))
import vehicles_build as V  # noqa: E402  (registers the traffic materials too; harmless, we use our own names)
from mathutils import Matrix, Vector  # noqa: E402

S, C, wlib = V.S, V.C, V.wlib
bpy = V.bpy
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Game", "Art", "Share")
FBX = os.path.join(OUT, "ShareScooter.fbx")

# ------------------------------------------------------------------------------------------------ materials (own names, IW_SH_)
# colour (sRGB-ish albedo, Gamma project), smoothness, metallic. No emission here: the assembler makes the lit variants.
MATS = {
    "IW_SH_Body": ((0.80, 0.80, 0.78), 0.55, 0.05),       # white-grey shell
    "IW_SH_Violet": ((0.49, 0.36, 0.86), 0.55, 0.05),     # operator accent = share.json "accent" (answer 3)
    "IW_SH_Dark": ((0.06, 0.06, 0.065), 0.35, 0.0),       # plastic: fork, arms, basket, housings, grips
    "IW_SH_Tyre": ((0.035, 0.035, 0.038), 0.20, 0.0),     # solid tyres, deck mat
    "IW_SH_Metal": ((0.55, 0.56, 0.58), 0.60, 0.70),      # rims, motor drum, seat post, stand, bar
    "IW_SH_Seat": ((0.07, 0.065, 0.06), 0.35, 0.0),
    "IW_SH_Plate": ((0.92, 0.92, 0.90), 0.40, 0.0),       # white number plate (answer 11)
    "IW_SH_LampLens": ((0.75, 0.75, 0.72), 0.85, 0.0),    # Off; the assembler makes SH_LampLens_On
    "IW_SH_SpeedLamp": ((0.10, 0.20, 0.12), 0.80, 0.0),   # Off; the run-time swaps SH_Speed_On
    "IW_SH_Bar": ((0.12, 0.12, 0.12), 0.60, 0.0),         # battery segment Off
    "IW_SH_Screen": ((0.02, 0.025, 0.03), 0.90, 0.0),     # display glass
    "IW_SH_Led": ((0.08, 0.08, 0.08), 0.70, 0.0),         # lock LED Off
    "IW_SH_Tail": ((0.45, 0.03, 0.03), 0.80, 0.0),        # tail lamp / reflector
    "IW_SH_Amber": ((0.70, 0.38, 0.05), 0.80, 0.0),       # indicators
    "IW_SH_Mirror": ((0.60, 0.62, 0.65), 0.95, 1.0),
    "IW_SH_Skin": ((0.72, 0.56, 0.45), 0.30, 0.0),
    "IW_SH_Sleeve": ((0.13, 0.14, 0.16), 0.15, 0.0),      # neutral dark sleeve
}
for _n, (_c, _sm, _me) in MATS.items():
    S.reg(_n, _c, smooth=_sm, metal=_me)
(BODY, VIOLET, DARK, TYRE, METAL, SEAT, PLATE, LENS, SPEED, BAR, SCREEN, LED, TAIL, AMBER, MIRROR, SKIN, SLEEVE) = MATS.keys()

# ------------------------------------------------------------------------------------------------ numbers (Blender space)
R_T, W_T, R_RIM = 0.178, 0.062, 0.118   # 14 in solid tyre: outer diameter 0.356 m
Y_F, Y_R = -0.475, 0.475                # wheelbase 0.95 m (PLAN.md "Handling")
Z_A = R_T
RAKE = math.radians(16.0)               # head tube rake from vertical
AXIS_Y0 = Y_F + 0.02                    # the steering axis at axle height: axle 2 cm ahead of it (trail about 3 cm)
DECK_TOP = 0.25
SEAT_TOP = 0.725
BAR_Z = 1.00
EYE = Vector((0, 0.18, 1.45))           # seated eye height 1.45 m (PLAN.md "Handling"), above the front of the seat
NEAR_MIN = 0.35
STEER_MAX = 35.0
STAND_UP_DEG = 80.0                     # about vehicle x (Unity, + swings the foot back), like the bike's stand
SLEEVE_FRAC = 0.55                      # sleeve from the elbow over this share of the forearm, then skin


def axis_pt(z):
    """Point on the steering axis at height z."""
    return Vector((0.0, AXIS_Y0 + (z - Z_A) * math.tan(RAKE), z))


HEAD_BOT, HEAD_TOP = axis_pt(0.42), axis_pt(0.60)
STEM_TOP = axis_pt(BAR_Z - 0.01)


def steer_axis():
    return (HEAD_TOP - HEAD_BOT).normalized()


def rot_x(deg):
    return Matrix.Rotation(math.radians(deg), 3, "X")


def lathe(m, base, prof, sides, mat, axis=(1, 0, 0), cap_top=False, cap_bottom=False):
    """streets_lib.MB.lathe (the bike's call). Normal rule: moving +h faces outward, moving outward faces -axis, inward +axis."""
    S.MB.lathe(m, tuple(base), prof, sides, mat, axis=axis, cap_top=cap_top, cap_bottom=cap_bottom)


# ------------------------------------------------------------------------------------------------ wheels
def wheel(m, cen, rear):
    c = Vector(cen)
    hw = W_T / 2
    r_in = 0.05 if rear else 0.028        # dish inner radius: under the motor drum (rear) / the hub barrel (front)
    base = c - Vector((hw, 0, 0))
    # solid tyre, rounded: inner (-x) sidewall out, tread, outer sidewall in
    lathe(m, base, [(R_RIM, 0.006), (R_T - 0.03, 0.0), (R_T - 0.007, 0.007), (R_T, 0.02), (R_T, W_T - 0.02),
                    (R_T - 0.007, W_T - 0.007), (R_T - 0.03, W_T), (R_RIM, W_T - 0.006)], 18, TYRE)
    # rim lip + solid cast dish, both sides (concave toward the hub); same side count as the tyre so the rings meet
    lathe(m, base, [(R_RIM, W_T - 0.006), (R_RIM - 0.014, W_T - 0.008), (r_in, hw + 0.012)], 18, METAL)
    lathe(m, base, [(r_in, hw - 0.012), (R_RIM - 0.014, 0.008), (R_RIM, 0.006)], 18, METAL)
    if rear:
        # hub motor: a wide silver drum with dark bevelled end caps, standing out past the tyre (the "bulge")
        lathe(m, c - Vector((0.066, 0, 0)), [(0.0, 0.0), (0.06, 0.0), (0.088, 0.016), (0.088, 0.116), (0.06, 0.132), (0.0, 0.132)],
              16, METAL)
        m.cyl(c - Vector((0.075, 0, 0)), c - Vector((0.066, 0, 0)), 0.03, 10, DARK, cap0=True)
        m.cyl(c + Vector((0.066, 0, 0)), c + Vector((0.075, 0, 0)), 0.03, 10, DARK, cap1=True)
    else:
        m.cyl(c - Vector((0.05, 0, 0)), c + Vector((0.05, 0, 0)), 0.032, 12, METAL, cap0=True)


def wheels():
    obs = []
    for nm, y, rear in (("WheelF_LOD0", Y_F, False), ("WheelR_LOD0", Y_R, True)):
        m = C.CarMB()
        wheel(m, (0, y, Z_A), rear)
        obs.append(V.set_origin(m.to_object(nm), (0, y, Z_A)))
    return obs


# ------------------------------------------------------------------------------------------------ static parts
def frame():
    """Head tube, neck down to the deck, swing arms to the rear axle, seat post, rear axle stub."""
    m = C.CarMB()
    m.cyl(HEAD_BOT - steer_axis() * 0.01, HEAD_TOP, 0.036, 12, BODY, cap0=True)                    # head tube shell
    m.cyl(HEAD_TOP, HEAD_TOP + steer_axis() * 0.012, 0.036, 12, VIOLET, r1=0.03)                    # violet ring on top
    m.tube([HEAD_BOT + Vector((0, 0.02, 0.03)), Vector((0, -0.355, 0.33)), Vector((0, -0.33, 0.25)), Vector((0, -0.28, 0.215))],
           0.034, 10, BODY, closed_ends=True)                                                        # neck into the deck
    for sg in (1, -1):
        m.rbox((sg * 0.078, 0.29, 0.20), (0.022, 0.40, 0.045), 0.008, DARK,
               R=rot_x(math.degrees(math.atan2(0.20 - Z_A, Y_R - 0.10))))                          # swing arm (flat)
        m.cyl(Vector((sg * 0.068, Y_R, Z_A)), Vector((sg * 0.092, Y_R, Z_A)), 0.016, 8, METAL, cap1=True)   # axle nut
    m.cyl(Vector((0, 0.235, 0.50)), Vector((0, 0.245, SEAT_TOP - 0.06)), 0.019, 10, METAL)         # seat post
    m.cyl(Vector((0, 0.235, 0.515)), Vector((0, 0.236, 0.535)), 0.03, 10, DARK, cap1=True)         # post collar
    return m.to_object("Frame_LOD0")


def deck():
    m = C.CarMB()
    y0, y1 = -0.35, 0.12
    m.rbox((0, (y0 + y1) / 2, DECK_TOP - 0.032), (0.21, y1 - y0, 0.064), 0.018, BODY, segs=2)
    m.rbox((0, (y0 + y1) / 2 + 0.005, DECK_TOP + 0.001), (0.17, y1 - y0 - 0.06, 0.006), 0.002, TYRE)  # rubber mat
    for sg in (1, -1):
        m.rbox((sg * 0.1055, (y0 + y1) / 2, DECK_TOP - 0.04), (0.004, y1 - y0 - 0.08, 0.016), 0.0015, VIOLET)   # side stripe
    m.rbox((0, -0.36, 0.20), (0.15, 0.06, 0.04), 0.01, DARK)                                         # front bumper
    return m.to_object("Deck_LOD0")


def body():
    """Battery box under the seat, tail over the rear wheel, mudguard, lamps, plate bracket; violet operator panels."""
    m = C.CarMB()
    m.rbox((0, 0.18, 0.375), (0.23, 0.22, 0.30), 0.04, BODY, segs=2)                                 # battery box
    m.rbox((0, 0.46, 0.46), (0.20, 0.40, 0.11), 0.035, BODY, segs=2)                                 # tail over the wheel
    m.rbox((0, 0.275, 0.465), (0.205, 0.10, 0.13), 0.03, BODY, segs=1)                                # join
    for sg in (1, -1):
        # the operator lettermark area: plain violet paint, no text or logo (answer 3)
        m.rbox((sg * 0.1165, 0.18, 0.385), (0.004, 0.17, 0.20), 0.0015, VIOLET)
        m.rbox((sg * 0.1015, 0.48, 0.455), (0.004, 0.31, 0.035), 0.0015, VIOLET)                       # tail stripe
    # rear mudguard under the tail, behind the wheel
    pts = []
    for k in range(9):
        a = math.radians(95 - 50 * k / 8)
        pts.append(Vector((0, Y_R + math.cos(a) * (R_T + 0.028), Z_A + math.sin(a) * (R_T + 0.028))))
    m.tube(pts, 0.03, 8, DARK, closed_ends=True)
    # rear face: tail lamp, indicators, plate light housing and bracket
    ry = 0.66
    m.rbox((0, ry + 0.002, 0.486), (0.11, 0.008, 0.03), 0.004, TAIL)
    for sg in (1, -1):
        m.rbox((sg * 0.083, ry - 0.004, 0.44), (0.022, 0.012, 0.02), 0.005, AMBER)
    m.rbox((0, ry - 0.012, 0.396), (0.07, 0.03, 0.02), 0.006, DARK)                                  # plate lamp housing
    m.rbox((0, ry + 0.001, 0.34), (0.11, 0.006, 0.112), 0.003, DARK)                                 # plate backing
    m.rbox((0, ry - 0.02, 0.375), (0.03, 0.04, 0.03), 0.006, DARK)                                   # bracket
    return m.to_object("Body_LOD0")


def seat():
    m = C.CarMB()
    m.rbox((0, 0.255, SEAT_TOP - 0.035), (0.245, 0.30, 0.07), 0.03, SEAT, segs=2)
    m.rbox((0, 0.255, SEAT_TOP - 0.076), (0.20, 0.25, 0.018), 0.006, DARK)                           # pan
    return m.to_object("Seat_LOD0")


def plate():
    """White 10 x 10 cm plate, 4 mm thick, on the backing; origin on the centre of the outer (rear) face."""
    m = C.CarMB()
    c = Vector((0, 0.664 + 0.002, 0.34))
    m.rbox(c, (0.10, 0.004, 0.10), 0.004, PLATE)
    face = c + Vector((0, 0.002, 0))
    return V.set_origin(m.to_object("Plate_LOD0"), face), face


def lock_led():
    m = C.CarMB()
    c = Vector((0, 0.635, 0.519))
    m.rbox(c, (0.03, 0.018, 0.008), 0.003, LED)
    return V.set_origin(m.to_object("LockLed_LOD0"), c), c


def stand():
    """Side stand on the left (+X), DOWN: pivot under the deck edge, foot on the ground behind and outside it."""
    pv = Vector((0.085, -0.04, 0.185))
    foot = Vector((0.13, 0.06, 0.012))
    m = C.CarMB()
    m.rbox(pv, (0.03, 0.04, 0.03), 0.006, DARK)
    m.cyl(pv, foot + Vector((0, 0, 0.01)), 0.009, 8, METAL)
    m.rbox(foot, (0.03, 0.05, 0.012), 0.004, DARK)
    m.cyl(pv + (foot - pv) * 0.25, pv + (foot - pv) * 0.25 + Vector((0.025, 0, 0.008)), 0.004, 4, METAL)   # kick tab
    return V.set_origin(m.to_object("Stand_LOD0"), pv), pv


# ------------------------------------------------------------------------------------------------ steering assembly
def steer():
    """Everything that turns with the bar. Origin: the steering axis at the bottom of the head tube."""
    m = C.CarMB()
    ax = steer_axis()
    # fork: crown under the head tube, two legs to the axle
    crown = HEAD_BOT - ax * 0.03
    m.rbox(crown, (0.13, 0.05, 0.035), 0.01, DARK, R=rot_x(-math.degrees(RAKE)))
    for sg in (1, -1):
        m.cyl(crown + Vector((sg * 0.052, 0, -0.01)), Vector((sg * 0.052, Y_F, Z_A)), 0.016, 8, DARK, cap1=True)
    # front mudguard (body colour)
    pts = []
    for k in range(11):
        a = math.radians(40 + 115 * k / 10)
        pts.append(Vector((0, Y_F - math.cos(a) * (R_T + 0.026), Z_A + math.sin(a) * (R_T + 0.026))))
    m.tube(pts, 0.032, 8, BODY, closed_ends=True)
    for sg in (1, -1):
        m.cyl(Vector((sg * 0.052, Y_F - 0.02, Z_A + 0.20)), Vector((sg * 0.03, Y_F - 0.02, Z_A + 0.20)), 0.006, 6, DARK, cap0=True)
    # stem: body-coloured column along the axis, a violet band, a dark collar at the top
    m.cyl(HEAD_TOP, STEM_TOP - ax * 0.02, 0.03, 12, BODY, cap0=True)
    m.cyl(axis_pt(0.86), axis_pt(0.90), 0.031, 12, VIOLET)
    m.cyl(STEM_TOP - ax * 0.02, STEM_TOP + ax * 0.015, 0.033, 12, DARK, cap1=True)
    # headlight housing on the front of the stem, above the head tube
    lamp = axis_pt(0.665) + Vector((0, -0.055, 0))
    m.rbox(lamp, (0.12, 0.07, 0.055), 0.018, DARK)
    m.rbox(lamp + Vector((0, 0.04, 0)), (0.05, 0.04, 0.03), 0.008, DARK)                            # clamp to the stem
    # basket on a bracket from the stem: dark wire, solid floor
    bk = axis_pt(0.83) + Vector((0, -0.165, 0))
    bw, bd, bh = 0.31, 0.23, 0.19
    for zz in (-bh / 2, bh / 2, -bh / 2 + bh / 3, -bh / 2 + 2 * bh / 3):
        r = 0.006 if abs(zz) > bh / 2 - 1e-6 else 0.003
        cs = [bk + Vector((-bw / 2, -bd / 2, zz)), bk + Vector((bw / 2, -bd / 2, zz)), bk + Vector((bw / 2, bd / 2, zz)),
              bk + Vector((-bw / 2, bd / 2, zz))]
        for k in range(4):
            p0, p1 = cs[k], cs[(k + 1) % 4]
            d = (p1 - p0).normalized() * r
            m.cyl(p0 - d, p1 + d, r, 4, DARK, cap0=True, cap1=True, rot=math.pi / 4)
    for k in range(8):
        t = k / 7
        for yy in (-bd / 2, bd / 2):
            m.cyl(bk + Vector((-bw / 2 + bw * t, yy, -bh / 2)), bk + Vector((-bw / 2 + bw * t, yy, bh / 2)), 0.003, 3, DARK, cap1=False)
    for k in range(1, 6):
        t = k / 6
        for xx in (-bw / 2, bw / 2):
            m.cyl(bk + Vector((xx, -bd / 2 + bd * t, -bh / 2)), bk + Vector((xx, -bd / 2 + bd * t, bh / 2)), 0.003, 3, DARK, cap1=False)
    m.rbox(bk + Vector((0, 0, -bh / 2 + 0.003)), (bw - 0.004, bd - 0.004, 0.006), 0.002, DARK)
    m.rbox(axis_pt(0.79) + Vector((0, -0.045, 0)), (0.07, 0.04, 0.03), 0.008, DARK)                 # basket bracket
    # bar: straight with a slight back-sweep, grips, levers, throttle, bar-end indicators, right mirror
    bar = [Vector((0.268, -0.205, BAR_Z + 0.004)), Vector((0.15, -0.22, BAR_Z)), Vector((0, STEM_TOP.y, BAR_Z)),
           Vector((-0.15, -0.22, BAR_Z)), Vector((-0.268, -0.205, BAR_Z + 0.004))]
    m.tube(bar, 0.011, 8, METAL, closed_ends=True)
    m.rbox((0, STEM_TOP.y, BAR_Z), (0.06, 0.045, 0.04), 0.01, DARK)                                  # bar clamp
    for sg in (1, -1):
        g0, g1 = Vector((sg * 0.165, -0.2155, BAR_Z + 0.001)), Vector((sg * 0.268, -0.205, BAR_Z + 0.004))
        m.cyl(g0, g1, 0.017, 10, DARK, cap0=True, cap1=False)                                        # grip
        m.cyl(g1, g1 + Vector((sg * 0.012, 0, 0)), 0.018, 10, AMBER, cap1=True)                      # bar-end indicator
        m.rbox((sg * 0.15, -0.222, BAR_Z + 0.005), (0.03, 0.035, 0.035), 0.008, DARK)                # lever perch
        m.tube([Vector((sg * 0.155, -0.24, BAR_Z + 0.008)), Vector((sg * 0.20, -0.262, BAR_Z + 0.004)),
                Vector((sg * 0.255, -0.258, BAR_Z - 0.002))], 0.006, 5, METAL, closed_ends=True)                       # brake lever, ahead of the grip
    m.rbox((-0.148, -0.198, BAR_Z + 0.012), (0.022, 0.03, 0.028), 0.006, DARK)                       # thumb throttle (right)
    m.rbox((0.148, -0.205, BAR_Z + 0.02), (0.024, 0.028, 0.02), 0.006, DARK)                         # horn / mode buttons (left)
    m.cyl(Vector((-0.13, -0.225, BAR_Z + 0.01)), Vector((-0.20, -0.235, BAR_Z + 0.15)), 0.005, 5, METAL, cap0=True)   # mirror stalk (right)
    mh = Vector((-0.215, -0.24, BAR_Z + 0.16))
    m.rbox(mh, (0.09, 0.022, 0.06), 0.012, DARK)
    m.rbox(mh + Vector((0, 0.012, 0)), (0.075, 0.003, 0.046), 0.008, MIRROR)                         # glass faces the rider
    # display housing on the bar clamp, tilted toward the rider; the speed-lamp foot ahead of it
    disp = Vector((0, STEM_TOP.y + 0.02, BAR_Z + 0.032))
    m.rbox(disp, (0.13, 0.07, 0.03), 0.01, DARK, R=rot_x(-25))
    sn = rot_x(-25) @ Vector((0, 0, 1))
    m.rbox(disp + sn * 0.0155, (0.10, 0.045, 0.002), 0.001, SCREEN, R=rot_x(-25))
    sl = Vector((0, STEM_TOP.y - 0.03, BAR_Z + 0.045))
    m.cyl(sl - Vector((0, 0, 0.03)), sl, 0.018, 12, DARK, cap1=True)
    ob = m.to_object("Steer_LOD0")
    return V.set_origin(ob, HEAD_BOT), lamp, disp, sn, sl


def lamp_lens(lamp):
    m = C.CarMB()
    c = lamp + Vector((0, -0.036, 0))
    m.rbox(c, (0.096, 0.006, 0.036), 0.004, LENS)
    return V.set_origin(m.to_object("LampLens_LOD0"), c), c


def speed_lamp(sl):
    m = C.CarMB()
    lathe(m, sl, [(0.016, 0.0), (0.016, 0.008), (0.012, 0.017), (0.006, 0.021), (0.0, 0.022)], 12, SPEED, axis=(0, 0, 1))
    c = sl + Vector((0, 0, 0.01))
    return V.set_origin(m.to_object("SpeedLamp_LOD0"), c), c


def battery_bars(disp, sn):
    """Four segments on the display glass, Bar0 = rider's left (+X in Blender, -x in vehicle space)."""
    obs, cs = [], []
    R = rot_x(-25)
    for i in range(4):
        c = disp + sn * 0.0175 + R @ Vector((0.036 - 0.024 * i, 0.008, 0))
        m = C.CarMB()
        m.rbox(c, (0.018, 0.012, 0.002), 0.0, BAR, R=R)
        obs.append(V.set_origin(m.to_object("Bar%d_LOD0" % i), c))
        cs.append(c)
    return obs, cs


def forearms():
    """Forearm and hand on each grip; sleeve (neutral dark) from the elbow, then skin, hand round the grip."""
    obs, elbows = [], {}
    for sg, side in ((1, "L"), (-1, "R")):
        e = Vector((sg * 0.27, 0.03, 1.09))
        g = Vector((sg * 0.222, -0.211, BAR_Z + 0.002))                         # grip centre under the palm
        wr = g + Vector((sg * 0.008, 0.045, 0.03))                             # wrist, behind and above the grip
        s = e + (wr - e) * SLEEVE_FRAC
        m = C.CarMB()
        V.limb(m, e, s, 0.045, 0.040, SLEEVE, sides=10)
        m.cyl(s - (wr - e).normalized() * 0.004, s + (wr - e).normalized() * 0.006, 0.042, 10, SLEEVE, cap0=True)   # cuff lip
        V.limb(m, s, wr, 0.034, 0.028, SKIN, sides=10)
        m.rbox(g + Vector((0, 0.012, 0.018)), (0.088, 0.055, 0.04), 0.016, SKIN, segs=2)          # back of the hand on top
        for k in range(4):                                                     # fingers wrap round the front of the grip
            x = g.x + sg * (-0.03 + 0.02 * k)
            m.tube([Vector((x, -0.205, BAR_Z + 0.022)), Vector((x, -0.232, BAR_Z + 0.012)), Vector((x, -0.236, BAR_Z - 0.01)),
                    Vector((x, -0.218, BAR_Z - 0.022))], 0.0085, 5, SKIN, closed_ends=True)
        tb = g + Vector((-sg * 0.05, 0.008, 0.016))                            # thumb on the inner side (throttle on the right)
        m.cyl(g + Vector((-sg * 0.03, 0.02, 0.012)), tb, 0.009, 5, SKIN, cap1=True)
        obs.append(V.set_origin(m.to_object("Forearm%s_LOD0" % side), e))
        elbows[side] = e
    return obs, elbows


FIRST_PERSON = ("Steer", "Forearm", "LampLens", "SpeedLamp", "Bar")


def near_check(objs, axis):
    """Smallest distance from the eye to any first-person vertex, bar straight and turned +-35 deg."""
    worst, who = 99.0, ""
    bpy.context.view_layer.update()
    for ang in (0.0, STEER_MAX, -STEER_MAX):
        R = Matrix.Rotation(math.radians(ang), 4, axis)
        for ob in objs:
            for v in ob.data.vertices:
                w = ob.matrix_world @ v.co
                w = HEAD_BOT + (R @ (w - HEAD_BOT).to_4d()).to_3d()
                d = (w - EYE).length
                if d < worst:
                    worst, who = d, "%s at %+.0f deg" % (ob.name, ang)
    return worst, who


# ------------------------------------------------------------------------------------------------ verification
REQUIRED = ["WheelF_LOD0", "WheelR_LOD0", "Steer_LOD0", "LampLens_LOD0", "SpeedLamp_LOD0", "Bar0_LOD0", "Bar1_LOD0", "Bar2_LOD0",
            "Bar3_LOD0", "LockLed_LOD0", "Plate_LOD0", "ForearmL_LOD0", "ForearmR_LOD0"]


def reimport(path):
    wlib.reset_scene()
    bpy.ops.import_scene.fbx(filepath=path, axis_forward="-Z", axis_up="Y")
    bpy.context.view_layer.update()
    return {o.name: o for o in bpy.data.objects if o.type == "MESH"}


def verify(expected):
    """Re-import the written FBX; every required object present, pivots where the JSON says (vehicle space), front at +z like
    the bike's FBX (Assets/Game/Art/Bike/PlayerBike.fbx re-imported the same way)."""
    obs = reimport(FBX)
    ok = True
    wlib.log("share", "verify: re-imported", FBX, "-", len(obs), "mesh objects")
    total = 0
    for n in sorted(obs):
        o = obs[n]
        o.data.calc_loop_triangles()
        t = len(o.data.loop_triangles)
        total += t
        p = V.vs(o.matrix_world.translation)
        flag = ""
        if n in expected:
            d = max(abs(a - b) for a, b in zip(p, expected[n]))
            if d > 0.001:
                ok, flag = False, "  <-- expected %s" % expected[n]
        wlib.log("share", "  %-15s pivot (vehicle) [%+.4f %+.4f %+.4f]  %5d tris%s" % (n, p[0], p[1], p[2], t, flag))
    missing = [n for n in REQUIRED if n not in obs]
    if missing:
        ok = False
        wlib.log("share", "verify: MISSING", missing)
    wf, wr = V.vs(obs["WheelF_LOD0"].matrix_world.translation), V.vs(obs["WheelR_LOD0"].matrix_world.translation)
    wheels_ok = abs(wf[1] - R_T) < 1e-3 and abs(wr[1] - R_T) < 1e-3 and abs(wf[2] - 0.475) < 1e-3 and abs(wr[2] + 0.475) < 1e-3
    ok = ok and wheels_ok
    wlib.log("share", "verify: wheels y = %.4f / %.4f (radius %.3f), z = %+.4f front / %+.4f rear -> %s" % (
        wf[1], wr[1], R_T, wf[2], wr[2], "OK" if wheels_ok else "FAIL"))
    bike = os.path.join(ROOT, "Assets", "Game", "Art", "Bike", "PlayerBike.fbx")
    if os.path.exists(bike):
        bo = reimport(bike)
        bf = V.vs(bo["WheelF_LOD0"].matrix_world.translation)
        same = (bf[2] > 0) == (wf[2] > 0)
        ok = ok and same
        wlib.log("share", "verify: bike FBX re-imported the same way: WheelF_LOD0 at z %+.4f -> same front sign as the scooter: %s" % (
            bf[2], "OK" if same else "FAIL"))
    wlib.log("share", "verify: total", total, "tris ->", "OK" if ok else "FAIL")
    return ok, total


# ------------------------------------------------------------------------------------------------ previews (not shipped)
def previews(folder):
    """Three Cycles CPU PNGs of the re-imported FBX (Workbench needs a GPU / EGL, the container has none; same engine as
    Tools/world/blender/preview.py): side, three-quarter, first person from the eye. Every face seen from its back is tinted pure
    red, so a face pointing the wrong way shows up."""
    os.makedirs(folder, exist_ok=True)
    obs = reimport(FBX)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 900
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("PreviewWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.32, 0.34, 0.38, 1.0)
    bg.inputs["Strength"].default_value = 0.9
    sc.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), math.radians(-20), math.radians(-35))
    sc.collection.objects.link(sun)
    # backface tint on every material
    for mt in bpy.data.materials:
        mt.use_nodes = True
        nt = mt.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        base = bsdf.inputs["Base Color"].default_value[:]
        if mt.name.startswith("IW_SH_"):
            c = MATS[mt.name.split(".")[0]][0] if mt.name.split(".")[0] in MATS else (0.5, 0.5, 0.5)
            base = (*wlib.srgb_to_linear(c), 1.0)
            n0 = mt.name.split(".")[0]
            if n0 in MATS:
                bsdf.inputs["Roughness"].default_value = 1.0 - 0.7 * MATS[n0][1]
                bsdf.inputs["Metallic"].default_value = MATS[n0][2] * 0.6
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = base
        mix.inputs[7].default_value = (1.0, 0.0, 0.0, 1.0)
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    # ground plane and a 1.70 m figure-height pole for scale
    me = bpy.data.meshes.new("Ground")
    me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("Ground", me)
    gm = bpy.data.materials.new("PreviewGround")
    gm.use_nodes = True
    gm.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.03, 0.03, 0.03, 1)
    me.materials.append(gm)
    sc.collection.objects.link(g)
    for o in obs.values():
        if o.name.startswith("Forearm"):
            o.hide_render = True
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam

    def shot(name, loc, target, lens=50.0, show_arms=False):
        for o in obs.values():
            if o.name.startswith("Forearm"):
                o.hide_render = not show_arms
        cam.location = Vector(loc)
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.clip_start = 0.05
        sc.render.filepath = os.path.join(folder, name)
        bpy.ops.render.render(write_still=True)
        return sc.render.filepath

    out = [shot("share_side.png", (-3.2, 0.0, 0.62), (0, 0, 0.52), 50.0),
           shot("share_threequarter.png", (-1.9, -2.0, 1.25), (0, 0, 0.45), 45.0)]
    # first person: vertical FOV 60 like the walking camera, looking down at the bar (about 35 deg)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24.0
    lens = 12.0 / math.tan(math.radians(30))
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    out.append(shot("share_firstperson.png", tuple(EYE), tuple(EYE + Vector((0, -1.0, -0.70))), lens, show_arms=True))
    return out


# ------------------------------------------------------------------------------------------------ main
def main():
    os.makedirs(OUT, exist_ok=True)
    wlib.reset_scene()
    S.clear_objects()
    obs = [frame(), deck(), body(), seat()]
    pl, plate_face = plate()
    led, led_c = lock_led()
    sd, stand_piv = stand()
    obs += [pl, led, sd]
    st, lamp, disp, sn, sl = steer()
    obs.append(st)
    lens, lens_c = lamp_lens(lamp)
    sp, sp_c = speed_lamp(sl)
    bars, bar_cs = battery_bars(disp, sn)
    obs += [lens, sp] + bars
    obs += wheels()
    fa, elbows = forearms()
    obs += fa
    axis = steer_axis()
    worst, who = near_check([o for o in obs if o.name.startswith(FIRST_PERSON)], axis)
    tris = S.export(obs, FBX)
    wlib.log("share", "ShareScooter", tris, "tris;", "nearest first-person vertex", round(worst, 3), "m (", who, ")")
    if worst < NEAR_MIN:
        raise SystemExit("near-plane check FAILED: %.3f m < %.2f m (%s)" % (worst, NEAR_MIN, who))
    ax = Vector(V.vs(axis))
    bpy.context.view_layer.update()
    xs = [(ob.matrix_world @ v.co) for ob in obs if not ob.name.startswith("Forearm") for v in ob.data.vertices]
    length = max(p.y for p in xs) - min(p.y for p in xs)
    width = max(p.x for p in xs) - min(p.x for p in xs)
    height = max(p.z for p in xs)
    pivots = {
        "WheelF_LOD0": V.vs((0, Y_F, Z_A)), "WheelR_LOD0": V.vs((0, Y_R, Z_A)), "Steer_LOD0": V.vs(HEAD_BOT),
        "LampLens_LOD0": V.vs(lens_c), "SpeedLamp_LOD0": V.vs(sp_c), "LockLed_LOD0": V.vs(led_c), "Plate_LOD0": V.vs(plate_face),
        "ForearmL_LOD0": V.vs(elbows["L"]), "ForearmR_LOD0": V.vs(elbows["R"]), "Stand_LOD0": V.vs(stand_piv),
    }
    for i, c in enumerate(bar_cs):
        pivots["Bar%d_LOD0" % i] = V.vs(c)
    for n in ("Frame_LOD0", "Deck_LOD0", "Body_LOD0", "Seat_LOD0"):
        pivots[n] = [0.0, 0.0, 0.0]
    info = {
        "note": "Tools/world/share/share_build.py: the のりば rental e-scooter (seated, stand-up step). Vehicle space (x right, y up, "
                "z forward, origin = between the wheel contact points on the ground). Generated: do not edit.",
        "length": round(length, 3), "width": round(width, 3), "height": round(height, 3),
        "wheelRadius": R_T, "wheelbase": round(Y_R - Y_F, 4), "deckTop": DECK_TOP, "seatTop": SEAT_TOP,
        "wheels": [{"name": "WheelF_LOD0", "pos": pivots["WheelF_LOD0"], "front": True},
                   {"name": "WheelR_LOD0", "pos": pivots["WheelR_LOD0"], "front": False}],
        "steer": {"name": "Steer_LOD0", "pos": pivots["Steer_LOD0"], "axis": [round(ax.x, 4), round(ax.y, 4), round(ax.z, 4)],
                  "rakeDeg": round(math.degrees(RAKE), 2), "maxDeg": STEER_MAX},
        "lens": {"name": "LampLens_LOD0", "pos": pivots["LampLens_LOD0"]},
        "speedLamp": {"name": "SpeedLamp_LOD0", "pos": pivots["SpeedLamp_LOD0"]},
        "bars": [{"name": "Bar%d_LOD0" % i, "pos": pivots["Bar%d_LOD0" % i]} for i in range(4)],
        "lockLed": {"name": "LockLed_LOD0", "pos": pivots["LockLed_LOD0"]},
        "plate": {"name": "Plate_LOD0", "pos": pivots["Plate_LOD0"], "size": [0.10, 0.10], "facing": [0, 0, -1],
                  "note": "origin on the centre of the outer face; the number is a TextMesh added in Unity"},
        "stand": {"name": "Stand_LOD0", "pos": pivots["Stand_LOD0"], "upDeg": STAND_UP_DEG, "axis": [1, 0, 0],
                  "note": "modelled down; rotate about vehicle x by upDeg to fold it back"},
        "forearms": {"L": pivots["ForearmL_LOD0"], "R": pivots["ForearmR_LOD0"]},
        "eye": V.vs(EYE), "nearestFirstPerson": round(worst, 3),
        "parts": ["WheelF_LOD0", "WheelR_LOD0", "Steer_LOD0", "LampLens_LOD0", "SpeedLamp_LOD0", "Bar0_LOD0", "Bar1_LOD0", "Bar2_LOD0",
                  "Bar3_LOD0", "LockLed_LOD0", "Plate_LOD0", "ForearmL_LOD0", "ForearmR_LOD0", "Frame_LOD0", "Deck_LOD0", "Body_LOD0",
                  "Seat_LOD0", "Stand_LOD0"],
        "materials": {n: {"color": list(c), "smoothness": sm, "metallic": me} for n, (c, sm, me) in MATS.items()},
        "tris": tris,
    }
    with open(os.path.join(OUT, "ShareScooter.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    wlib.log("share", "wrote", os.path.join(OUT, "ShareScooter.json"), "- length %.3f, width %.3f, height %.3f" % (length, width, height))
    ok, _ = verify(pivots)
    if not ok:
        raise SystemExit("re-import check FAILED")
    if "--preview" in sys.argv:
        i = sys.argv.index("--preview")
        folder = sys.argv[i + 1] if i + 1 < len(sys.argv) else "/tmp/share_preview"
        for p in previews(folder):
            wlib.log("share", "preview", p)


if __name__ == "__main__":
    main()
