"""bike_build.py - the player's mamachari (Design/Bike/BUILD_PROMPT.md 8.1, DECISIONS BK-12).

Run:  /home/user/bpyvenv/bin/python Tools/world/bike/bike_build.py          (a few seconds)

Writes Assets/Game/Art/Bike/:
  PlayerBike.fbx   one FBX, every moving part its own object with its origin on its pivot:
                     Frame_LOD0      frame, saddle, carrier, chain guard, rear mudguard, ring lock, rear reflector
                     Steer_LOD0      fork, front mudguard, stem, swept-back bar, grips, bell body, basket, lamp housing
                                     (origin on the steering axis at the bottom of the head tube; turns about "steerAxis")
                     LampLens_LOD0   the lamp lens alone (its own material, the run-time swaps Off / On; no Light, BK-13)
                     LeverL_LOD0 / LeverR_LOD0   brake levers (origin on the lever pivot; the run-time pulls them about "leverAxis")
                     BellLever_LOD0  the bell's thumb lever (left grip)
                     WheelF_LOD0 / WheelR_LOD0   27 in wheels (origin on the axle)
                     Crank_LOD0      crank, pedals, chain ring (origin on the bottom bracket)
                     Stand_LOD0      the centre stand (両立スタンド), modelled DOWN; origin on its pivot at the rear axle,
                                     "standUpDeg" folds it up
                     ForearmL_LOD0 / ForearmR_LOD0   the player's forearms and hands on the grips (first person only;
                                     the elbows stay >= 0.35 m from the eye, near plane 0.3)
                     Rider_ThighL/R_LOD0, Rider_ShinL/R_LOD0   the player's legs (origins at hip and knee, hanging down; the
                                     IwVehicleRig leg IK puts the feet on the pedals), same convention as Veh_Bicycle
  PlayerBike.json  dimensions, pivots, axes and the material table, all in VEHICLE space (Unity axes of the bike root:
                   x right, y up, z forward, origin = footprint centre on the ground). Generated: do not edit.

Own geometry only (nothing to credit). Blender axes as in the world (WORLD.md): front = -Y, the bike's right = -X, z up.
The helpers (spoke wheel, limbs, origin, vehicle space) come from Tools/world/traffic/vehicles_build.py, the same mamachari
numbers as the AI bicycle where the prompt does not ask for others (27 in wheels instead of 26, wheelbase 1.08 m).
The script ends with a near-plane check: every first-person vertex at least 0.35 m from the eye, the bar turned +-35 deg.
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
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Game", "Art", "Bike")

# ------------------------------------------------------------------------------------------------ materials (own names, IW_BK_; wlib wants the IW_ prefix)
# colour (linear-ish albedo as the world uses), smoothness, metallic, emission (HDR, lens On only)
MATS = {
    "IW_BK_Frame": ((0.70, 0.69, 0.62), 0.55, 0.25, None),       # cream-silver step-through frame
    "IW_BK_Metal": ((0.58, 0.59, 0.60), 0.70, 0.80, None),       # chrome: bar, rims, spokes, basket, carrier
    "IW_BK_Dark": ((0.035, 0.035, 0.04), 0.30, 0.0, None),       # tyres, grips, pedals
    "IW_BK_Seat": ((0.06, 0.055, 0.05), 0.40, 0.0, None),
    "IW_BK_LampBody": ((0.05, 0.05, 0.055), 0.50, 0.1, None),
    "IW_BK_LampLens": ((0.55, 0.55, 0.50), 0.85, 0.0, None),     # Off; the assembler makes IW_BK_LampLens_On with the emission below
    "IW_BK_Reflector": ((0.45, 0.03, 0.02), 0.80, 0.0, None),
    "IW_BK_Lock": ((0.08, 0.08, 0.09), 0.60, 0.5, None),
    "IW_BK_Bell": ((0.62, 0.60, 0.52), 0.80, 0.9, None),
    "IW_BK_Skin": ((0.72, 0.56, 0.45), 0.30, 0.0, None),
    "IW_BK_Pants": ((0.12, 0.13, 0.16), 0.15, 0.0, None),
    "IW_BK_Shoe": ((0.09, 0.09, 0.09), 0.30, 0.0, None),
}
LENS_ON_EMISSION = (1.8, 1.7, 1.45)
for n, (col, sm, me, em) in MATS.items():
    S.reg(n, col, smooth=sm, metal=me)
FRAME, METAL, DARK, SEAT, LAMPB, LENS, REFL, LOCK, BELL, SKIN, PANTS, SHOE = (
    "IW_BK_Frame", "IW_BK_Metal", "IW_BK_Dark", "IW_BK_Seat", "IW_BK_LampBody", "IW_BK_LampLens", "IW_BK_Reflector", "IW_BK_Lock", "IW_BK_Bell", "IW_BK_Skin",
    "IW_BK_Pants", "IW_BK_Shoe")

# ------------------------------------------------------------------------------------------------ numbers (Blender space)
R_T, W_T = 0.343, 0.036                 # 27 x 1 3/8 tyre: outer diameter about 0.686 m
Y_F, Y_R = -0.54, 0.54                  # wheelbase 1.08 m (ride profile "wheelbase")
Z_A = R_T
BB = Vector((0, 0.06, 0.29))            # bottom bracket
HEAD_BOT, HEAD_TOP = Vector((0, -0.47, 0.75)), Vector((0, -0.42, 0.95))
SEAT_TOP = Vector((0, 0.22, 0.87))
CRANK = 0.17
EYE = Vector((0, 0.15, 1.52))           # ride profile: eyeHeight 1.52, seatBack 0.15 (behind the bike origin)
NEAR_MIN = 0.35
STAND_UP_DEG = 100.0                    # about the vehicle x axis (Unity, + swings the feet back): folds up under the carrier
LEVER_PULL_DEG = 14.0


def steer_axis():
    a = (HEAD_TOP - HEAD_BOT).normalized()
    return a


def frame():
    m = C.CarMB()
    tr = 0.019
    m.tube([HEAD_BOT, Vector((0, -0.38, 0.56)), Vector((0, -0.20, 0.36)), BB], tr, 8, FRAME)                          # low step-through tube
    m.tube([HEAD_TOP + Vector((0, 0.02, -0.05)), Vector((0, -0.30, 0.68)), Vector((0, -0.12, 0.42)), BB + Vector((0, -0.04, 0.02))], tr * 0.8, 8, FRAME)
    m.cyl(HEAD_BOT, HEAD_TOP, 0.022, 8, FRAME, cap0=True)                                                         # head tube
    m.cyl(BB, SEAT_TOP - Vector((0, 0, 0.11)), tr, 8, FRAME)                                                      # seat tube
    m.cyl(SEAT_TOP - Vector((0, 0, 0.13)), SEAT_TOP - Vector((0, 0, 0.02)), 0.013, 6, METAL)                      # seat post
    for sg in (1, -1):
        m.cyl(BB + Vector((sg * 0.04, 0, 0)), Vector((sg * 0.055, Y_R, Z_A)), 0.011, 6, FRAME)                      # chain stays
        m.cyl(SEAT_TOP + Vector((sg * 0.03, -0.01, -0.17)), Vector((sg * 0.055, Y_R, Z_A)), 0.010, 6, FRAME)        # seat stays
    m.cyl(Vector((0.06, Y_R, Z_A)), Vector((-0.06, Y_R, Z_A)), 0.012, 6, METAL, cap0=True)                         # rear axle stub
    # sprung saddle
    m.rbox(SEAT_TOP + Vector((0, 0.03, 0.03)), (0.21, 0.27, 0.07), 0.03, SEAT, segs=2)
    for sg in (1, -1):
        for k in range(3):
            m.cyl(SEAT_TOP + Vector((sg * 0.06, 0.10, -0.005 - 0.012 * k)), SEAT_TOP + Vector((sg * 0.06, 0.10, -0.013 - 0.012 * k)), 0.016, 8, METAL, cap0=True)
    # rear carrier
    m.rbox((0, Y_R - 0.05, 0.76), (0.15, 0.38, 0.015), 0.005, METAL)
    for k in range(3):
        m.cyl(Vector((-0.06 + 0.06 * k, Y_R - 0.23, 0.77)), Vector((-0.06 + 0.06 * k, Y_R + 0.13, 0.77)), 0.005, 4, METAL)
    for sg in (1, -1):
        m.cyl(Vector((sg * 0.07, Y_R + 0.12, 0.76)), Vector((sg * 0.055, Y_R, Z_A + 0.02)), 0.007, 4, METAL)
        m.cyl(Vector((sg * 0.07, Y_R - 0.22, 0.76)), SEAT_TOP + Vector((sg * 0.03, -0.01, -0.12)), 0.006, 4, METAL)
    # chain guard (full case, right side = x < 0)
    m.rbox((-0.07, 0.30, 0.33), (0.014, 0.56, 0.17), 0.05, FRAME, segs=2)
    # rear mudguard
    pts = []
    for k in range(13):
        a = math.radians(15 + 150 * k / 12)
        pts.append(Vector((0, Y_R + math.cos(a) * (R_T + 0.035), Z_A + math.sin(a) * (R_T + 0.035))))
    m.tube(pts, 0.027, 6, METAL)
    m.disc((0, Y_R + 0.29, 0.66), (0, 1, 0), 0.028, 10, REFL)                                                   # rear reflector
    # ring lock (サークル錠) on the seat stays, its shackle around the rim at the back
    lc = Vector((0, Y_R - 0.17, Z_A + 0.14))
    m.rbox(lc + Vector((0, 0, 0.0)), (0.13, 0.035, 0.07), 0.012, LOCK, segs=2)
    m.cyl(lc + Vector((0.055, 0.0, -0.035)), lc + Vector((0.055, 0.0, 0.03)), 0.008, 6, METAL, cap0=True)      # key barrel
    return m.to_object("Frame_LOD0")


def steer():
    """Everything that turns with the bar. Origin: the steering axis at the bottom of the head tube."""
    m = C.CarMB()
    for sg in (1, -1):
        m.cyl(HEAD_BOT + Vector((sg * 0.04, 0, -0.01)), Vector((sg * 0.045, Y_F, Z_A)), 0.011, 6, FRAME)          # fork blades
    m.rbox(HEAD_BOT + Vector((0, 0, -0.02)), (0.11, 0.04, 0.03), 0.01, FRAME)                                    # fork crown
    m.cyl(Vector((0.06, Y_F, Z_A)), Vector((-0.06, Y_F, Z_A)), 0.03, 10, METAL, cap0=True)                       # hub dynamo
    pts = []
    for k in range(13):
        a = math.radians(30 + 140 * k / 12)
        pts.append(Vector((0, Y_F + math.cos(a) * (R_T + 0.035), Z_A + math.sin(a) * (R_T + 0.035))))
    m.tube(pts, 0.027, 6, METAL)                                                                             # front mudguard
    stem = HEAD_TOP + Vector((0, 0.01, 0.09))
    m.cyl(HEAD_TOP - Vector((0, 0, 0.02)), stem, 0.015, 6, METAL)
    m.cyl(stem + Vector((0, 0.03, 0)), stem + Vector((0, -0.03, 0)), 0.02, 8, METAL, cap0=True)                  # stem clamp
    bar = [Vector((-0.29, -0.13, 1.03)), Vector((-0.23, -0.33, 1.035)), Vector((-0.08, -0.41, stem.z)), Vector((0, -0.415, stem.z)),
           Vector((0.08, -0.41, stem.z)), Vector((0.23, -0.33, 1.035)), Vector((0.29, -0.13, 1.03))]
    m.tube(bar, 0.011, 6, METAL)
    for sg in (1, -1):
        m.cyl(Vector((sg * 0.29, -0.15, 1.03)), Vector((sg * 0.295, -0.04, 1.025)), 0.017, 10, DARK, cap0=True)     # grips
        m.rbox((sg * 0.275, -0.19, 1.03), (0.04, 0.03, 0.035), 0.008, METAL)                                    # lever brackets
    # bell (left, x > 0): dome next to the left grip
    bc = Vector((0.20, -0.33, 1.07))
    S.MB.lathe(m, tuple(bc), [(0.0, 0.0), (0.03, 0.0), (0.028, 0.012), (0.018, 0.024), (0.0, 0.028)], 14, BELL)
    m.cyl(bc, bc - Vector((0, 0, 0.03)), 0.006, 6, METAL)
    # basket on two stays from the fork crown + a bracket on the stem
    bk = Vector((0, -0.67, 0.93))
    bw, bd, bh = 0.37, 0.28, 0.25
    for z in (bk.z - bh / 2, bk.z + bh / 2):
        m.tube([bk + Vector((-bw / 2, -bd / 2, z - bk.z)), bk + Vector((bw / 2, -bd / 2, z - bk.z)), bk + Vector((bw / 2, bd / 2, z - bk.z)),
                bk + Vector((-bw / 2, bd / 2, z - bk.z)), bk + Vector((-bw / 2, -bd / 2, z - bk.z))], 0.006, 4, METAL)
    for k in range(10):
        t = k / 9
        for yy in (-bd / 2, bd / 2):
            m.cyl(bk + Vector((-bw / 2 + bw * t, yy, -bh / 2)), bk + Vector((-bw / 2 + bw * t, yy, bh / 2)), 0.003, 3, METAL, cap1=False)
    for k in range(7):
        t = k / 6
        for xx in (-bw / 2, bw / 2):
            m.cyl(bk + Vector((xx, -bd / 2 + bd * t, -bh / 2)), bk + Vector((xx, -bd / 2 + bd * t, bh / 2)), 0.003, 3, METAL, cap1=False)
    for k in range(3):
        zz = -bh / 2 + bh * (k + 1) / 4
        m.tube([bk + Vector((-bw / 2, -bd / 2, zz)), bk + Vector((bw / 2, -bd / 2, zz)), bk + Vector((bw / 2, bd / 2, zz)),
                bk + Vector((-bw / 2, bd / 2, zz)), bk + Vector((-bw / 2, -bd / 2, zz))], 0.0025, 3, METAL)
    m.box((bk.x, bk.y, bk.z - bh / 2 + 0.004), (bw, bd, 0.006), METAL, bottom=True)
    for sg in (1, -1):
        m.cyl(Vector((sg * 0.045, Y_F + 0.02, Z_A + 0.05)), bk + Vector((sg * 0.12, 0.08, -bh / 2)), 0.006, 4, METAL)
    m.cyl(stem + Vector((0, -0.02, -0.03)), bk + Vector((0, bd / 2, bh / 2 - 0.05)), 0.007, 4, METAL)
    # hub-dynamo lamp on the fork crown, under the basket
    lamp = Vector((0, -0.60, 0.62))
    m.rbox(lamp, (0.075, 0.085, 0.075), 0.022, LAMPB)
    m.cyl(HEAD_BOT + Vector((0, -0.03, -0.05)), lamp + Vector((0, 0.03, 0.03)), 0.007, 4, METAL)
    m.disc((0, -0.60 - 0.0435, 0.62), (0, -1, 0), 0.032, 12, METAL)                                             # chrome bezel behind the lens
    ob = m.to_object("Steer_LOD0")
    return V.set_origin(ob, HEAD_BOT), lamp


def lamp_lens(lamp):
    m = C.CarMB()
    c = lamp + Vector((0, -0.044, 0))
    m.disc(tuple(c + Vector((0, -0.002, 0))), (0, -1, 0), 0.027, 14, LENS)
    return V.set_origin(m.to_object("LampLens_LOD0"), c), c


def levers():
    obs, piv = [], {}
    for sg, side in ((1, "L"), (-1, "R")):
        p = Vector((sg * 0.285, -0.205, 1.03))                                   # pivot on the bracket at the inner end of the grip
        m = C.CarMB()
        # swept-back bar: the grip runs fore-aft, so the lever runs back along its outer side (pulled inward about the vertical)
        m.tube([p, p + Vector((sg * 0.035, 0.03, -0.006)), p + Vector((sg * 0.045, 0.09, -0.012)), p + Vector((sg * 0.042, 0.125, -0.014))], 0.006, 5, METAL)
        obs.append(V.set_origin(m.to_object("Lever%s_LOD0" % side), p))
        piv[side] = p
    p = Vector((0.225, -0.30, 1.06))
    m = C.CarMB()
    m.tube([p, p + Vector((0.01, 0.03, 0.0)), p + Vector((0.03, 0.06, 0.004))], 0.005, 4, BELL)
    m.rbox(p + Vector((0.03, 0.065, 0.004)), (0.016, 0.012, 0.01), 0.004, BELL)
    obs.append(V.set_origin(m.to_object("BellLever_LOD0"), p))
    piv["Bell"] = p
    return obs, piv


def wheels():
    obs = []
    for nm, y in (("WheelF_LOD0", Y_F), ("WheelR_LOD0", Y_R)):
        m = C.CarMB()
        V.spoke_wheel(m, (0, y, Z_A), R_T, W_T, R_T - 0.042, 32)
        obs.append(V.set_origin(m.to_object(nm), (0, y, Z_A)))
    return obs


def crank():
    m = C.CarMB()
    for sg, ang in ((1, 0.0), (-1, math.pi)):
        p = BB + Vector((sg * 0.09, math.sin(ang) * -CRANK, math.cos(ang) * CRANK))
        m.cyl(BB + Vector((sg * 0.07, 0, 0)), p, 0.010, 5, METAL)
        m.rbox(p + Vector((sg * 0.05, 0, 0)), (0.09, 0.06, 0.02), 0.006, DARK)
    S.MB.lathe(m, tuple(BB + Vector((-0.075, 0, 0))), [(0.10, 0.0), (0.10, 0.006)], 18, METAL, axis=(1, 0, 0))
    return V.set_origin(m.to_object("Crank_LOD0"), BB)


def stand():
    """Centre stand, DOWN: a U from the pivot at the rear axle to two feet on the ground behind it."""
    pv = Vector((0, Y_R - 0.03, Z_A - 0.04))
    m = C.CarMB()
    feet = []
    for sg in (1, -1):
        f = Vector((sg * 0.13, Y_R + 0.06, 0.012))
        m.cyl(pv + Vector((sg * 0.06, 0, 0)), f, 0.010, 6, METAL, cap0=True)
        m.rbox(f + Vector((0, 0, -0.004)), (0.05, 0.03, 0.012), 0.004, DARK)
        feet.append(f)
    m.cyl(Vector((0.11, Y_R + 0.04, 0.07)), Vector((-0.11, Y_R + 0.04, 0.07)), 0.007, 5, METAL)      # cross bar
    return V.set_origin(m.to_object("Stand_LOD0"), pv), pv


def forearms():
    """Forearm and hand on each grip. Short sleeves (mid-August): skin from the elbow."""
    obs, elbows = [], {}
    for sg, side in ((1, "L"), (-1, "R")):
        e = Vector((sg * 0.25, 0.02, 1.14))
        g = Vector((sg * 0.292, -0.095, 1.035))
        m = C.CarMB()
        V.limb(m, e, g + Vector((0, 0.03, 0.02)), 0.038, 0.029, SKIN)
        m.rbox(g + Vector((0, -0.005, 0.012)), (0.05, 0.095, 0.05), 0.02, SKIN, segs=2)              # fist round the grip
        for k in range(4):
            m.cyl(g + Vector((sg * 0.0, -0.035 + 0.023 * k, -0.02)), g + Vector((sg * -0.02, -0.035 + 0.023 * k, -0.035)), 0.009, 5, SKIN, cap0=True)
        m.cyl(g + Vector((sg * -0.02, -0.04, 0.025)), g + Vector((sg * -0.03, -0.07, 0.02)), 0.009, 5, SKIN, cap0=True)   # thumb
        obs.append(V.set_origin(m.to_object("Forearm%s_LOD0" % side), e))
        elbows[side] = e
    return obs, elbows


def legs():
    hip0 = SEAT_TOP + Vector((0, 0.06, 0.10))
    thigh, shin = 0.44, 0.47
    obs, joints = [], {}
    for sg, side in ((1, "L"), (-1, "R")):
        h = hip0 + Vector((sg * 0.10, 0, 0))
        m = C.CarMB()
        V.limb(m, h, h - Vector((0, 0, thigh)), 0.07, 0.055, PANTS)
        obs.append(V.set_origin(m.to_object("Rider_Thigh%s_LOD0" % side), h))
        k = h - Vector((0, 0, thigh))
        m = C.CarMB()
        V.limb(m, k, k - Vector((0, 0, shin - 0.04)), 0.05, 0.04, PANTS)
        m.rbox(k - Vector((0, 0.04, shin - 0.02)), (0.09, 0.24, 0.07), 0.02, SHOE)
        obs.append(V.set_origin(m.to_object("Rider_Shin%s_LOD0" % side), k))
        joints[side] = {"hip": V.vs(h), "pedalX": round(-(sg * 0.14), 4)}
    return obs, joints, thigh, shin - 0.04 + 0.03


def near_check(objs, axis):
    """Smallest distance from the eye to any first-person vertex, bar straight and turned +-35 deg."""
    worst, who = 99.0, ""
    V.bpy.context.view_layer.update()          # matrix_world is stale right after set_origin
    for ang in (0.0, 35.0, -35.0):
        R = Matrix.Rotation(math.radians(ang), 4, axis)
        for ob in objs:
            turns = ob.name.startswith(("Steer", "Lever", "Bell", "Forearm", "LampLens"))
            for v in ob.data.vertices:
                w = ob.matrix_world @ v.co
                if turns:
                    w = HEAD_BOT + (R @ (w - HEAD_BOT).to_4d()).to_3d()
                d = (w - EYE).length
                if d < worst:
                    worst, who = d, "%s at %+.0f deg" % (ob.name, ang)
    return worst, who


def main():
    os.makedirs(OUT, exist_ok=True)
    wlib.reset_scene()
    S.clear_objects()
    obs = [frame()]
    st, lamp = steer()
    obs.append(st)
    lens, lens_c = lamp_lens(lamp)
    obs.append(lens)
    lv, piv = levers()
    obs += lv
    obs += wheels()
    obs.append(crank())
    sd, stand_piv = stand()
    obs.append(sd)
    fa, elbows = forearms()
    obs += fa
    lg, joints, thigh, shin = legs()
    obs += lg
    axis = steer_axis()
    fp = [o for o in obs if o.name.startswith(("Steer", "Lever", "Bell", "Forearm", "LampLens", "Rider_"))]
    worst, who = near_check(fp, axis)
    tris = S.export(obs, os.path.join(OUT, "PlayerBike.fbx"))
    wlib.log("bike", "PlayerBike", tris, "tris;", "nearest first-person vertex", round(worst, 3), "m (", who, ")")
    if worst < NEAR_MIN:
        raise SystemExit("near-plane check FAILED: %.3f m < %.2f m (%s)" % (worst, NEAR_MIN, who))
    ax = Vector(V.vs(axis))
    info = {
        "note": "Tools/world/bike/bike_build.py: the player's mamachari. Vehicle space (x right, y up, z forward, origin = footprint "
                "centre on the ground). Generated: do not edit.",
        "length": 1.86, "width": 0.60, "height": 1.12, "wheelRadius": R_T, "wheelbase": Y_R - Y_F,
        "wheels": [{"name": "WheelF_LOD0", "pos": V.vs((0, Y_F, Z_A)), "front": True}, {"name": "WheelR_LOD0", "pos": V.vs((0, Y_R, Z_A)), "front": False}],
        "steer": {"name": "Steer_LOD0", "pos": V.vs(HEAD_BOT), "axis": [round(ax.x, 4), round(ax.y, 4), round(ax.z, 4)]},
        "lens": {"name": "LampLens_LOD0", "pos": V.vs(lens_c), "onEmission": list(LENS_ON_EMISSION)},
        "levers": {"L": V.vs(piv["L"]), "R": V.vs(piv["R"]), "pullDeg": LEVER_PULL_DEG, "axis": [0, 1, 0],
                   "note": "pull = rotate about vehicle up: left lever by -pullDeg, right by +pullDeg (toward the grip)"},
        "bellLever": V.vs(piv["Bell"]),
        "crank": {"pos": V.vs(BB), "length": CRANK},
        "stand": {"name": "Stand_LOD0", "pos": V.vs(stand_piv), "upDeg": STAND_UP_DEG},
        "forearms": {"L": V.vs(elbows["L"]), "R": V.vs(elbows["R"])},
        "thigh": thigh, "shin": shin, "legs": joints,
        "eye": V.vs(EYE), "nearestFirstPerson": round(worst, 3),
        "materials": {n: {"color": list(c), "smoothness": sm, "metallic": me} for n, (c, sm, me, em) in MATS.items()},
        "tris": tris,
    }
    with open(os.path.join(OUT, "PlayerBike.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, sort_keys=True)
        f.write("\n")
    wlib.log("bike", "wrote", os.path.join(OUT, "PlayerBike.json"))


if __name__ == "__main__":
    main()
