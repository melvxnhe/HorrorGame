"""vehicles_build.py - the moving vehicles of Living Iwatsuki M3 (Design/TownLife/BUILD_PROMPT.md 7.1).

Run:  /home/user/bpyvenv/bin/python Tools/world/traffic/vehicles_build.py          (about 1 min)

Writes Assets/Iwatsuki/Art/Traffic/:
  Veh_<Body>.fbx      six car bodies from the U1 parked-car generator (Tools/world/blender/streets_cars.py, same numbers), as
                      moving variants: objects Body_LOD0 / Body_LOD1 (no wheels, mirrors open, front wheels straight),
                      Body_LOD2 (two boxes: paint below the belt, dark glass above), WheelL_LOD0 / WheelR_LOD0 / WheelL_LOD1 /
                      WheelR_LOD1 (one wheel per side, origin on the axle; the Unity prefab builder places each at both axles),
                      Driver_LOD0 (dark head-and-shoulders silhouette on the RIGHT front seat, seen through the glass).
  Veh_Bicycle.fbx     a mamachari (step-through frame, basket, chain guard, fenders, carrier, kickstand), wheels and crank as
                      separate objects, and an own low-poly rider: Rider_Body (static, hands on the grips), Rider_ThighL/R and
                      Rider_ShinL/R (origins at hip and knee, hanging straight down: the run-time IK turns them to the pedals).
  Veh_Scooter.fbx     a 50 cc scooter (leg shield, floorboard, rear body, seat, headlamp in the bar cover), wheels as separate
                      objects, and a seated rider with a half helmet (Rider_Body, static).
  Vehicles.json       per model: dimensions, wheel centres and radius, lamp centres (head / tail, left and right), the indicator
                      corners, the rider joints and pedal crank (bicycle), all in VEHICLE space = Unity axes of the vehicle root:
                      x to the vehicle's right, y up, z forward, origin = footprint centre on the ground.

The riders are our own geometry (no external asset, so nothing to credit): the CC0 character packs looked at have no seated or
pedalling pose (DECISIONS TL-13). Blender axes as everywhere in the world (WORLD.md): front = -Y, the car's right = -X, z up.
Vehicle space from Blender: (x, y, z) -> (-x, z, -y).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.normpath(os.path.join(HERE, "..", "blender"))
sys.path.insert(0, BL)
sys.path.insert(0, os.path.join(BL, "..", "textures"))
import bpy  # noqa: E402,F401
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import wlib  # noqa: E402
import streets_lib as S  # noqa: E402
import streets_cars as C  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Traffic")

# ------------------------------------------------------------------------------------------------ materials (new names)
DRIVER = "IW_Veh_Driver"
FRAME, METAL, DARK, SEAT = "IW_Veh_BikeFrame", "IW_Veh_BikeMetal", "IW_Veh_BikeDark", "IW_Veh_Seat"
SCOOT = "IW_Veh_ScooterBody"
SKIN, HAIR, TOP, PANTS, HELMET, SHOE = ("IW_Veh_RiderSkin", "IW_Veh_RiderHair", "IW_Veh_RiderTop", "IW_Veh_RiderPants",
                                        "IW_Veh_RiderHelmet", "IW_Veh_RiderShoe")
S.reg(DRIVER, (0.035, 0.035, 0.04), smooth=0.2)
S.reg(FRAME, (0.62, 0.63, 0.64), smooth=0.6, metal=0.3)
S.reg(METAL, (0.55, 0.56, 0.57), smooth=0.7, metal=0.8)
S.reg(DARK, (0.04, 0.04, 0.045), smooth=0.3)
S.reg(SEAT, (0.06, 0.055, 0.05), smooth=0.4)
S.reg(SCOOT, (0.86, 0.86, 0.83), smooth=0.75, metal=0.1)
S.reg(SKIN, (0.72, 0.56, 0.45), smooth=0.3)
S.reg(HAIR, (0.05, 0.04, 0.035), smooth=0.3)
S.reg(TOP, (0.35, 0.38, 0.42), smooth=0.15)
S.reg(PANTS, (0.12, 0.13, 0.16), smooth=0.15)
S.reg(HELMET, (0.85, 0.85, 0.82), smooth=0.8)
S.reg(SHOE, (0.08, 0.08, 0.08), smooth=0.3)
HEAD, TAIL = C.HEAD, C.TAIL

# FBX name -> (U1 body type, options). Mirrors open, wheels straight (a moving car); wheel styles as the parked variants.
BODIES = {
    "Veh_KeiTall": ("kei_tall", {}),
    "Veh_KeiHeight": ("kei_height", {"wheel": "alloy"}),
    "Veh_KeiVan": ("kei_van", {}),
    "Veh_KeiTruck": ("kei_truck", {}),
    "Veh_Minivan": ("minivan", {}),
    "Veh_Hatch": ("hatch", {}),
}


def vs(p):
    """Blender point -> vehicle space (Unity axes of the vehicle root): (-x, z, -y)."""
    return [round(-p[0], 4), round(p[2], 4), round(-p[1], 4)]


def set_origin(ob, pivot):
    """Moves the object origin to `pivot` (world), keeping the geometry in place."""
    pv = Vector(pivot)
    ob.data.transform(Matrix.Translation(-pv))
    ob.location = pv
    return ob


class MovingCar(C.Car):
    """The U1 car without wheels (they are separate objects that spin)."""

    def wheels(self):
        return


def car_wheel(kind, opts, lod, dw, sg):
    """One wheel of a car as its own mesh, origin on the axle centre (Blender)."""
    c = MovingCar(kind, opts, lod=lod)
    c.m = C.CarMB()
    c.m.lod = lod
    style = c.o.get("wheel", c.sp["wheel"])
    C.Car.wheel(c, dw, sg, 0.0, style)
    cen = Vector((sg * (c.track / 2), c.Y(dw), c.zc))
    return c, c.m, cen


def lamp_centres(ob, mat_name):
    """Centroids of the faces with material `mat_name`, split by side (Blender x > 0 = the car's LEFT)."""
    me = ob.data
    idx = [i for i, m in enumerate(me.materials) if m and m.name == mat_name]
    out = {"L": [], "R": []}
    for p in me.polygons:
        if p.material_index not in idx:
            continue
        c = p.center
        out["L" if c.x > 0 else "R"].append((c.copy(), p.area))
    res = {}
    for side, lst in out.items():
        if not lst:
            continue
        a = sum(w for _, w in lst)
        cen = sum((c * w for c, w in lst), Vector()) / a
        xs = [c.x for c, _ in lst]
        res[side] = {"centre": cen, "outer": max(xs, key=abs)}
    return res


def body_lod2(c, name):
    """LOD2: two boxes (paint up to the belt line, dark glass band above), about 24 triangles."""
    m = C.CarMB()
    m.lod = 1
    sp = c.sp
    L, W = sp["L"], sp["W"]
    belt = max(z for _, z in sp["belt"])
    top = max(z for _, z in sp["top"])
    low = min(z for _, z in sp["bot"])
    y0, y1 = c.Y(0.0), c.Y(L)
    m.box((0, (y0 + y1) / 2, (low + belt) / 2), (W, abs(y1 - y0), belt - low), C.BODY, bottom=False)
    ws0, ws1 = sp["ws"]
    if c.k == "kei_truck":
        cy0, cy1 = c.Y(ws1), c.Y(sp.get("Lc", L) - 0.05)
    else:
        cy0, cy1 = c.Y(ws1), c.Y(sp["rg"][0])
    m.box((0, (cy0 + cy1) / 2, (belt + top) / 2), (W - 0.12, abs(cy1 - cy0), top - belt), C.GLASS_LOD, bottom=False)
    return m.to_object(name)


def driver(c):
    """Head-and-shoulders silhouette on the right front seat (RHD), facing forward."""
    m = C.CarMB()
    sp = c.sp
    x = -0.33                                    # right seat (Blender -X = the car's right)
    y = c.Y(sp["seat_f"]) + 0.12
    z = sp["seat_z"]
    m.rbox((x, y, z + 0.30), (0.42, 0.24, 0.46), 0.08, DRIVER)                # torso
    m.rbox((x, y - 0.02, z + 0.60), (0.46, 0.20, 0.12), 0.05, DRIVER)        # shoulders
    m.cyl((x, y - 0.01, z + 0.62), (x, y - 0.01, z + 0.70), 0.055, 8, DRIVER)  # neck
    m.rbox((x, y - 0.02, z + 0.80), (0.17, 0.21, 0.23), 0.075, DRIVER, segs=2)  # head
    for sg in (1, -1):                                                       # forearms to the wheel
        m.cyl((x + sg * 0.21, y - 0.02, z + 0.42), (x + sg * 0.17, y - 0.42, z + 0.50), 0.045, 6, DRIVER)
    return m.to_object("Driver_LOD0")


def build_car(name, kind, opts):
    S.clear_objects()
    obs = []
    c0 = MovingCar(kind, opts)
    b0 = c0.build().to_object("Body_LOD0")
    c1 = MovingCar(kind, opts, lod=1)
    b1 = c1.build().to_object("Body_LOD1")
    obs += [b0, b1, body_lod2(MovingCar(kind, opts), "Body_LOD2")]
    wheels = []
    for lod in (0, 1):
        for sg, side in ((1, "L"), (-1, "R")):
            c, mb, cen = car_wheel(kind, opts, lod, c0.dws[0], sg)
            ob = set_origin(mb.to_object("Wheel%s_LOD%d" % (side, lod)), cen)
            obs.append(ob)
    for dw in c0.dws:
        for sg, side in ((1, "L"), (-1, "R")):
            wheels.append({"side": side, "pos": vs((sg * (c0.track / 2), c0.Y(dw), c0.zc)), "front": dw == c0.dws[0]})
    obs.append(driver(c0))
    heads, tails = lamp_centres(b0, HEAD), lamp_centres(b0, TAIL)
    sp = c0.sp
    top = max(z for _, z in sp["top"])
    info = {
        "kind": kind, "length": sp["L"], "width": sp["W"], "height": round(top, 3), "wheelRadius": round(c0.tr, 4),
        "wheelbase": sp["wb"], "kei": bool(sp.get("kei")), "wheels": wheels,
        "lamps": {}, "indicators": [],
    }
    for key, d in (("head", heads), ("tail", tails)):
        for side, v in d.items():
            info["lamps"][key + side] = vs(v["centre"])
    # indicators: the outer edge of each lamp cluster, a little forward / back of it (amber quads made by the Unity builder)
    for key, d, front in (("head", heads, True), ("tail", tails, False)):
        for side, v in d.items():
            p = Vector((v["outer"], v["centre"].y, v["centre"].z))
            info["indicators"].append({"side": side, "front": front, "pos": vs(p)})
    path = os.path.join(OUT, name + ".fbx")
    tris = S.export(obs, path)
    wlib.log("traffic", name, "tris (all objects)", tris, "LOD0 body", wlib.tri_count([b0]), "LOD1 body", wlib.tri_count([b1]))
    return info


# ------------------------------------------------------------------------------------------------ two-wheelers
def spoke_wheel(m, cen, r_tyre, w, r_rim, spokes, hub_r=0.03):
    """Bicycle / scooter wheel around the x axis at `cen`: tyre (lathe), rim, spokes (thin boxes) or a solid disc (spokes=0)."""
    ax = (1, 0, 0)
    base = Vector(cen) - Vector((w / 2, 0, 0))
    # tyre: lathe profile (radius, height along the axis) inner sidewall -> tread -> outer sidewall
    prof = [(r_rim, 0.0), (r_tyre - 0.01, 0.002), (r_tyre, w * 0.5), (r_tyre - 0.01, w - 0.002), (r_rim, w)]
    S.MB.lathe(m, tuple(base), prof, 20, DARK, axis=ax, cap_top=False)
    rim = [(r_rim - 0.012, 0.004), (r_rim, 0.004), (r_rim, w - 0.004), (r_rim - 0.012, w - 0.004)]
    S.MB.lathe(m, tuple(base), rim, 20, METAL, axis=ax, cap_top=False)
    c = Vector(cen)
    if spokes > 0:
        m.cyl(c - Vector((w * 0.6, 0, 0)), c + Vector((w * 0.6, 0, 0)), hub_r, 8, METAL, cap0=True)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            d = Vector((0, math.cos(a), math.sin(a)))
            off = Vector(((1 if k % 2 else -1) * w * 0.3, 0, 0))
            m.cyl(c + off + d * hub_r, c + d * (r_rim - 0.01), 0.0025, 3, METAL, cap1=False)
    else:
        S.MB.lathe(m, tuple(c - Vector((w * 0.35, 0, 0))), [(r_rim - 0.01, 0.0), (r_rim * 0.5, 0.02), (0.0, 0.03)], 16, METAL, axis=ax)
        S.MB.lathe(m, tuple(c + Vector((w * 0.35, 0, 0))), [(r_rim - 0.01, 0.0), (r_rim * 0.5, -0.02), (0.0, -0.03)], 16, METAL, axis=ax)


def limb(m, p0, p1, r0, r1, mat, sides=8):
    m.cyl(p0, p1, r0, sides, mat, r1=r1, cap0=True, cap1=True)


def head(m, c, r, hair=True, helmet=False):
    m.rbox(c, (r * 1.7, r * 1.95, r * 2.1), r * 0.8, SKIN, segs=3)
    cx, cy, cz = c
    if helmet:
        m.rbox((cx, cy + 0.01, cz + r * 0.45), (r * 2.05, r * 2.3, r * 1.4), r * 0.7, HELMET, segs=3)
    elif hair:
        m.rbox((cx, cy + 0.015, cz + r * 0.42), (r * 1.85, r * 2.05, r * 1.35), r * 0.65, HAIR, segs=3)


def bicycle():
    """Mamachari: 26 in wheels, wheelbase 1.08 m, step-through frame. Blender front = -Y; x > 0 = the bike's left."""
    S.clear_objects()
    obs = []
    r_t, w_t = 0.33, 0.038
    yF, yR, zA = -0.54, 0.54, r_t
    for nm, y in (("WheelF_LOD0", yF), ("WheelR_LOD0", yR)):
        m = C.CarMB()
        spoke_wheel(m, (0, y, zA), r_t, w_t, r_t - 0.04, 24)
        obs.append(set_origin(m.to_object(nm), (0, y, zA)))
    bb = Vector((0, 0.06, 0.29))                       # bottom bracket
    head_top, head_bot = Vector((0, -0.42, 0.93)), Vector((0, -0.47, 0.74))
    seat_top = Vector((0, 0.22, 0.86))
    m = C.CarMB()
    tr = 0.019
    # step-through down tube: head tube bottom -> low sweep -> bottom bracket
    m.tube([head_bot, Vector((0, -0.38, 0.56)), Vector((0, -0.20, 0.36)), bb], tr, 8, FRAME)
    m.tube([head_top + Vector((0, 0.02, -0.04)), Vector((0, -0.30, 0.68)), Vector((0, -0.12, 0.42)), bb + Vector((0, -0.04, 0.02))], tr * 0.8, 8, FRAME)
    m.cyl(head_bot, head_top, 0.022, 8, FRAME, cap0=True)
    m.cyl(bb, seat_top - Vector((0, 0, 0.10)), tr, 8, FRAME)                        # seat tube
    m.cyl(seat_top - Vector((0, 0, 0.12)), seat_top - Vector((0, 0, 0.02)), 0.013, 6, METAL)  # seat post
    for sg in (1, -1):
        m.cyl(bb + Vector((sg * 0.04, 0, 0)), Vector((sg * 0.055, yR, zA)), 0.011, 6, FRAME)          # chain stays
        m.cyl(seat_top + Vector((sg * 0.03, -0.01, -0.16)), Vector((sg * 0.055, yR, zA)), 0.010, 6, FRAME)  # seat stays
        m.cyl(head_bot + Vector((sg * 0.04, 0, 0)), Vector((sg * 0.045, yF, zA)), 0.011, 6, FRAME)       # fork blades
    # handlebar: stem up, swept-back bar, grips
    stem = head_top + Vector((0, 0.02, 0.10))
    m.cyl(head_top, stem, 0.014, 6, METAL)
    bar = [Vector((-0.29, -0.28 + 0.12, 1.02)), Vector((-0.22, -0.36, 1.02)), Vector((0, -0.42, stem.z)),
           Vector((0.22, -0.36, 1.02)), Vector((0.29, -0.28 + 0.12, 1.02))]
    m.tube(bar, 0.011, 6, METAL)
    for sg in (1, -1):
        m.cyl(Vector((sg * 0.29, -0.16, 1.02)), Vector((sg * 0.30, -0.06, 1.01)), 0.016, 8, DARK, cap0=True)
    # saddle (wide, sprung), rear carrier, basket, chain guard, fenders, kickstand, lamp
    m.rbox(seat_top + Vector((0, 0.03, 0.03)), (0.20, 0.27, 0.07), 0.03, SEAT, segs=2)
    m.rbox((0, yR - 0.05, 0.75), (0.15, 0.36, 0.015), 0.005, METAL)
    for sg in (1, -1):
        m.cyl(Vector((sg * 0.07, yR + 0.10, 0.75)), Vector((sg * 0.055, yR, zA + 0.02)), 0.007, 4, METAL)
    bk = Vector((0, -0.66, 0.92))
    bw, bd, bh = 0.36, 0.27, 0.24
    for z in (bk.z - bh / 2, bk.z + bh / 2):
        m.tube([bk + Vector((-bw / 2, -bd / 2, z - bk.z)), bk + Vector((bw / 2, -bd / 2, z - bk.z)), bk + Vector((bw / 2, bd / 2, z - bk.z)),
                bk + Vector((-bw / 2, bd / 2, z - bk.z)), bk + Vector((-bw / 2, -bd / 2, z - bk.z))], 0.006, 4, METAL)
    for k in range(9):
        t = k / 8
        for (a, b) in (((-bw / 2 + bw * t, -bd / 2), (-bw / 2 + bw * t, -bd / 2)), ((-bw / 2 + bw * t, bd / 2), (-bw / 2 + bw * t, bd / 2))):
            m.cyl(bk + Vector((a[0], a[1], -bh / 2)), bk + Vector((b[0], b[1], bh / 2)), 0.003, 3, METAL, cap1=False)
    m.box((bk.x, bk.y, bk.z - bh / 2 + 0.004), (bw, bd, 0.006), METAL, bottom=True)
    m.cyl(head_bot + Vector((0, -0.03, 0.06)), bk + Vector((0, 0.12, -bh / 2)), 0.008, 4, METAL)
    m.rbox((-0.07, 0.30, 0.33), (0.012, 0.52, 0.16), 0.004, FRAME)                    # chain guard on the right (x < 0)
    for y, a0, a1 in ((yF, 25, 165), (yR, 15, 160)):
        pts = []
        for k in range(13):
            a = math.radians(a0 + (a1 - a0) * k / 12)
            pts.append(Vector((0, y + math.cos(a) * (r_t + 0.035), zA + math.sin(a) * (r_t + 0.035))))
        m.tube(pts, 0.026, 6, METAL)
    m.cyl(Vector((0.06, yR - 0.05, 0.22)), Vector((0.10, yR + 0.08, 0.02)), 0.009, 5, METAL)   # kickstand (folded up-ish)
    m.rbox((0, yF - 0.13, 0.62), (0.07, 0.08, 0.07), 0.02, METAL)                         # hub-dynamo lamp
    m.disc((0, yF - 0.172, 0.62), (0, -1, 0), 0.026, 10, HEAD)
    m.disc((0, yR + 0.27, 0.70), (0, 1, 0), 0.025, 8, TAIL)                                # rear reflector / lamp
    obs.append(m.to_object("Frame_LOD0"))
    # crank + pedals (spins about the bottom bracket; the run-time sets its angle)
    m = C.CarMB()
    crank = 0.17
    for sg, ang in ((1, 0.0), (-1, math.pi)):
        p = bb + Vector((sg * 0.09, math.sin(ang) * -crank, math.cos(ang) * crank))
        m.cyl(bb + Vector((sg * 0.07, 0, 0)), p, 0.010, 5, METAL)
        m.rbox(p + Vector((sg * 0.05, 0, 0)), (0.09, 0.06, 0.02), 0.006, DARK)
    S.MB.lathe(m, tuple(bb + Vector((-0.075, 0, 0))), [(0.10, 0.0), (0.10, 0.006)], 16, METAL, axis=(1, 0, 0))   # chainring
    obs.append(set_origin(m.to_object("Crank_LOD0"), bb))
    # rider: hips above the saddle, hands on the grips
    hip = seat_top + Vector((0, 0.06, 0.10))
    m = C.CarMB()
    sh = Vector((0, -0.02, 1.36))
    m.rbox((0, hip.y - 0.02, hip.z + 0.03), (0.34, 0.22, 0.16), 0.06, PANTS, segs=2)          # pelvis
    m.rbox((0, (hip.y + sh.y) / 2 - 0.02, (hip.z + sh.z) / 2 + 0.02), (0.36, 0.22, sh.z - hip.z), 0.07, TOP, segs=2,
           R=Matrix.Rotation(math.radians(-10), 3, "X"))                                    # torso, leaning forward a little
    m.cyl(sh + Vector((0, 0, 0.02)), sh + Vector((0, 0, 0.10)), 0.05, 8, SKIN)              # neck
    head(m, (0, sh.y - 0.02, sh.z + 0.21), 0.105)
    for sg in (1, -1):
        s = sh + Vector((sg * 0.19, 0.02, -0.04))
        e = Vector((sg * 0.26, -0.16, 1.13))
        g = Vector((sg * 0.29, -0.10, 1.03))
        limb(m, s, e, 0.05, 0.042, TOP)
        limb(m, e, g, 0.04, 0.032, SKIN)
        m.rbox(g + Vector((0, -0.02, 0)), (0.06, 0.09, 0.05), 0.02, SKIN)
    obs.append(m.to_object("Rider_Body_LOD0"))
    thigh, shin = 0.44, 0.47
    joints = {}
    for sg, side in ((1, "L"), (-1, "R")):
        h = hip + Vector((sg * 0.10, 0, 0))
        m = C.CarMB()
        limb(m, h, h - Vector((0, 0, thigh)), 0.07, 0.055, PANTS)
        obs.append(set_origin(m.to_object("Rider_Thigh%s_LOD0" % side), h))
        k = h - Vector((0, 0, thigh))
        m = C.CarMB()
        limb(m, k, k - Vector((0, 0, shin - 0.04)), 0.05, 0.04, PANTS)
        m.rbox(k - Vector((0, 0.04, shin - 0.02)), (0.09, 0.24, 0.07), 0.02, SHOE)        # shoe, toe forward (-Y)
        obs.append(set_origin(m.to_object("Rider_Shin%s_LOD0" % side), k))
        joints[side] = {"hip": vs(h), "pedalX": round(-(sg * 0.14), 4)}
    path = os.path.join(OUT, "Veh_Bicycle.fbx")
    tris = S.export(obs, path)
    wlib.log("traffic", "Veh_Bicycle", tris, "tris")
    return {"kind": "bicycle", "length": 1.82, "width": 0.60, "height": 1.65, "wheelRadius": r_t, "wheelbase": yR - yF,
            "wheels": [{"name": "WheelF_LOD0", "pos": vs((0, yF, zA)), "front": True}, {"name": "WheelR_LOD0", "pos": vs((0, yR, zA)), "front": False}],
            "crank": {"pos": vs(bb), "length": crank}, "thigh": thigh, "shin": shin - 0.04 + 0.03, "legs": joints,
            "lamps": {"head": vs((0, yF - 0.17, 0.62)), "tail": vs((0, yR + 0.27, 0.70))}}


def scooter():
    """50 cc scooter: 10 in wheels, wheelbase 1.18 m. Rider seated, feet on the floorboard, half helmet."""
    S.clear_objects()
    obs = []
    r_t, w_t = 0.235, 0.09
    yF, yR = -0.60, 0.58
    for nm, y in (("WheelF_LOD0", yF), ("WheelR_LOD0", yR)):
        m = C.CarMB()
        spoke_wheel(m, (0, y, r_t), r_t, w_t, 0.13, 0)
        obs.append(set_origin(m.to_object(nm), (0, y, r_t)))
    m = C.CarMB()
    # floorboard, leg shield, front apron, front fender, rear body, seat, tail, handlebar cover with headlamp
    m.rbox((0, -0.12, 0.30), (0.34, 0.62, 0.09), 0.03, SCOOT, segs=2)
    m.rbox((0, -0.50, 0.62), (0.40, 0.12, 0.62), 0.05, SCOOT, segs=2, R=Matrix.Rotation(math.radians(-14), 3, "X"))
    m.rbox((0, -0.58, 0.56), (0.30, 0.10, 0.52), 0.05, SCOOT, segs=2, R=Matrix.Rotation(math.radians(-18), 3, "X"))
    m.rbox((0, yF - 0.02, r_t + 0.08), (0.15, 0.40, 0.07), 0.03, SCOOT, segs=2)
    m.rbox((0, 0.40, 0.52), (0.36, 0.78, 0.40), 0.12, SCOOT, segs=2)
    m.rbox((0, 0.33, 0.76), (0.30, 0.62, 0.10), 0.05, SEAT, segs=2)
    m.rbox((0, 0.80, 0.56), (0.24, 0.06, 0.10), 0.02, TAIL)
    m.rbox((0, 0.70, 0.40), (0.18, 0.40, 0.08), 0.02, DARK)                      # under-tray / muffler side
    m.cyl(Vector((-0.12, 0.40, 0.25)), Vector((-0.12, 0.85, 0.30)), 0.035, 8, METAL, cap1=True)   # muffler (right)
    m.cyl(Vector((0, -0.56, 0.36)), Vector((0, yF, r_t)), 0.03, 6, DARK)          # front fork
    m.cyl(Vector((0, -0.52, 0.80)), Vector((0, -0.46, 1.00)), 0.03, 6, DARK)      # steering column
    m.rbox((0, -0.46, 1.02), (0.36, 0.16, 0.12), 0.04, SCOOT, segs=2)            # bar cover
    m.disc((0, -0.545, 1.02), (0, -1, 0), 0.05, 12, HEAD)
    for sg in (1, -1):
        m.cyl(Vector((sg * 0.16, -0.46, 1.03)), Vector((sg * 0.33, -0.42, 1.03)), 0.017, 8, DARK, cap1=True)
        m.cyl(Vector((sg * 0.15, -0.46, 1.06)), Vector((sg * 0.22, -0.48, 1.30)), 0.006, 4, METAL)      # mirror stalk
        m.rbox((sg * 0.23, -0.48, 1.32), (0.10, 0.02, 0.07), 0.015, DARK)
        m.rbox((sg * 0.17, -0.56, 0.96), (0.05, 0.02, 0.03), 0.008, HEAD)                                   # front indicators
    obs.append(m.to_object("Frame_LOD0"))
    # rider seated, hands on the grips, feet on the floorboard
    m = C.CarMB()
    hip = Vector((0, 0.20, 0.90))
    sh = Vector((0, 0.10, 1.42))
    m.rbox((0, hip.y, hip.z), (0.34, 0.26, 0.16), 0.06, PANTS, segs=2)
    m.rbox((0, (hip.y + sh.y) / 2, (hip.z + sh.z) / 2 + 0.02), (0.38, 0.23, sh.z - hip.z), 0.07, TOP, segs=2,
           R=Matrix.Rotation(math.radians(-6), 3, "X"))
    m.cyl(sh + Vector((0, 0, 0.02)), sh + Vector((0, 0, 0.10)), 0.05, 8, SKIN)
    head(m, (0, sh.y - 0.02, sh.z + 0.21), 0.105, helmet=True)
    for sg in (1, -1):
        s = sh + Vector((sg * 0.20, 0.02, -0.04))
        e = Vector((sg * 0.28, -0.12, 1.18))
        g = Vector((sg * 0.30, -0.42, 1.04))
        limb(m, s, e, 0.05, 0.042, TOP)
        limb(m, e, g, 0.04, 0.032, SKIN)
        h = hip + Vector((sg * 0.10, 0, 0))
        k = Vector((sg * 0.13, -0.24, 0.80))
        a = Vector((sg * 0.12, -0.24, 0.40))
        limb(m, h, k, 0.07, 0.055, PANTS)
        limb(m, k, a, 0.05, 0.04, PANTS)
        m.rbox(a + Vector((0, -0.06, -0.03)), (0.09, 0.24, 0.07), 0.02, SHOE)
    obs.append(m.to_object("Rider_Body_LOD0"))
    path = os.path.join(OUT, "Veh_Scooter.fbx")
    tris = S.export(obs, path)
    wlib.log("traffic", "Veh_Scooter", tris, "tris")
    return {"kind": "scooter", "length": 1.70, "width": 0.66, "height": 1.70, "wheelRadius": r_t, "wheelbase": yR - yF,
            "wheels": [{"name": "WheelF_LOD0", "pos": vs((0, yF, r_t)), "front": True}, {"name": "WheelR_LOD0", "pos": vs((0, yR, r_t)), "front": False}],
            "lamps": {"head": vs((0, -0.55, 1.02)), "tail": vs((0, 0.81, 0.56))},
            "indicators": [{"side": "L", "front": True, "pos": vs((0.17, -0.57, 0.96))}, {"side": "R", "front": True, "pos": vs((-0.17, -0.57, 0.96))},
                           {"side": "L", "front": False, "pos": vs((0.13, 0.80, 0.62))}, {"side": "R", "front": False, "pos": vs((-0.13, 0.80, 0.62))}]}


def main():
    os.makedirs(OUT, exist_ok=True)
    wlib.reset_scene()
    info = {}
    for name, (kind, opts) in BODIES.items():
        info[name] = build_car(name, kind, opts)
    info["Veh_Bicycle"] = bicycle()
    info["Veh_Scooter"] = scooter()
    # the taxi belongs to the transit owner (Design/Transit/BUILD_PROMPT.md X1): a rerun of this script keeps it
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "transit")))
    import taxi_build  # noqa: E402
    info["Veh_Taxi"] = taxi_build.build()
    S.clear_objects()
    with open(os.path.join(OUT, "Vehicles.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "Tools/world/traffic/vehicles_build.py: moving vehicles of Living Iwatsuki M3. Positions in vehicle space "
                           "(x right, y up, z forward, origin = footprint centre on the ground). Generated: do not edit.",
                   "vehicles": info}, f, indent=1, sort_keys=True)
        f.write("\n")
    wlib.log("traffic", "wrote", len(info), "vehicles to", OUT)


if __name__ == "__main__":
    main()
