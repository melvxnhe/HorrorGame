"""ride_body_build.py - the ride body of the car lifts: Veh_KeiTall_Ride (Design/CarRides/BUILD_PROMPT.md 6.6,
contract Design/CarRides/RIDE_BODY_CONTRACT.md).

Run:  /home/user/bpyvenv/bin/python Tools/world/car/ride_body_build.py          (a few seconds)

Writes Assets/Iwatsuki/Art/Traffic/:
  Veh_KeiTall_Ride.fbx   the kei_tall body of the U1 car generator (Tools/world/blender/streets_cars.py, same numbers) as a
                         moving variant like Veh_KeiTall (Tools/world/traffic/vehicles_build.py, whose helpers are imported), but
                         without the simple interior and the driver silhouette, plus a first-person cabin in the same space:
                           Body_LOD0 / Body_LOD1 / Body_LOD2, WheelL_LOD0 / WheelR_LOD0 / WheelL_LOD1 / WheelR_LOD1  as Veh_KeiTall
                                       (Body_LOD0 without the front-left door glass)
                           Cabin_LOD0  inner lining (floor, door cards to the belt, A/B/C/D pillar trims, headliner, inner glass
                                       layer of the fixed windows), dashboard (RHD: meter hood right, centre stack with radio face,
                                       glove box opening left), steering wheel, centre mirror, driver visor, seats with headrests,
                                       rear bench, door card details (handles, armrests, window switches), belt and buckle at the
                                       front left
                           Driver_Seated   seated driver (Tools/world/people) on the RIGHT front seat, hands on the wheel, belt worn
                           Glass_FL    front-left door glass (outer + inner face), origin at its centre, slides down local -y
                           Visor_FL    passenger sun visor, origin on its hinge line (along x)
                           GloveLid    glove box lid, origin on its lower hinge line (along x)
                           DashLights  meter dials and radio display (IW_Car_DashLight, emissive in Unity, no Light)
                           RoofLamp    roof lamp lens (IW_Car_RoofLamp)
  Veh_KeiTall_Ride.json  the Veh_KeiTall fields of Vehicles.json (same values) plus "cabin": seat eye points, hotspot boxes, pivots,
                         windowDrop, sound zone, triangle counts and the colours of the new cabin materials, all in VEHICLE space
                         (Unity axes of the vehicle root: x right, y up, z forward, origin = footprint centre on the ground).

Own geometry only (nothing to credit, nothing from Fears to Fathom), no Light objects. Blender axes as in the world scripts:
front = -Y, the car's right = -X, z up; vehicle space from Blender: (x, y, z) -> (-x, z, -y). Japan is right-hand drive: the
driver sits on the RIGHT (Blender -X), the player's seat front_left on the LEFT (Blender +X). Stations `d` are metres from the
front bumper as in streets_cars (R1.3 profile numbers), converted with Car.Y(d).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "traffic")))
import vehicles_build as VB  # noqa: E402  (sets the blender/ and textures/ paths, registers the IW_Veh_* materials)
import bpy  # noqa: E402,F401
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import wlib  # noqa: E402
import streets_lib as S  # noqa: E402
import streets_cars as C  # noqa: E402
import people as PE  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Traffic")
NAME, KIND, OPTS = "Veh_KeiTall_Ride", "kei_tall", {}

# ------------------------------------------------------------------------------------------------ cabin materials (new names)
# name -> (colour sRGB, smoothness, metallic, emission when lit or None). Written into the json for the Unity builder.
CAB_MATS = {
    "IW_Car_CabinDash": ((0.055, 0.055, 0.06), 0.25, 0.0, None),       # dashboard, steering wheel, centre stack
    "IW_Car_CabinDark": ((0.085, 0.085, 0.09), 0.15, 0.0, None),       # lower door cards, kick panels, consoles, seat bases
    "IW_Car_CabinTrim": ((0.30, 0.29, 0.27), 0.15, 0.0, None),         # door card uppers, pillar trims, tailgate trim
    "IW_Car_Headliner": ((0.44, 0.42, 0.39), 0.05, 0.0, None),         # headliner, sun visors
    "IW_Car_SeatFabric": ((0.14, 0.14, 0.15), 0.05, 0.0, None),        # seats, headrests, rear bench
    "IW_Car_Carpet": ((0.05, 0.05, 0.052), 0.02, 0.0, None),           # floor, toe board
    "IW_Car_MirrorDark": ((0.02, 0.022, 0.025), 0.95, 0.6, None),      # centre mirror glass (dark, no camera)
    "IW_Car_DashLight": ((0.06, 0.065, 0.06), 0.6, 0.0, (1.0, 0.62, 0.32)),   # meter dials, radio display; Off / On (amber)
    "IW_Car_RoofLamp": ((0.62, 0.60, 0.55), 0.6, 0.0, (1.0, 0.86, 0.62)),     # roof lamp lens; Off / On (warm white)
}
for _n, (_c, _s, _m, _e) in CAB_MATS.items():
    S.reg(_n, _c, smooth=_s, metal=_m)
DASH, DARK, TRIMC, HEADL, SEAT, CARPET, MIRROR, LIGHT, ROOFL = list(CAB_MATS)
METAL = VB.METAL                                    # IW_Veh_BikeMetal (buckle tongue, knob caps, handle levers)
GLASS, PRIV = C.GLASS, C.PRIV

with open(os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Textures", "Transit_TaxiDashSign", "taxi_atlas.json"), encoding="utf-8") as _f:
    DASH_CELLS = json.load(_f)["cells"]             # the instruments share the taxi's digit atlas (taxi_textures.py writes it)
ZF = 0.35                                           # cabin floor (streets_cars interior: zfl + 0.2)
FL_WINDOW = 1                                       # index of the front door glass in TYPES["kei_tall"]["windows"]
WINDOW_DROP = 0.62                                  # m: the glass top ends about 2 cm above the sill (fully down)


class RideCar(VB.MovingCar):
    """The moving U1 car without its simple interior (the cabin replaces it)."""

    def interior(self):
        return


def rot_x(deg):
    return Matrix.Rotation(math.radians(deg), 3, "X")


# ------------------------------------------------------------------------------------------------ cabin
class Cabin:
    def __init__(self, car):
        self.c = car
        self.sp = car.sp
        self.m = C.CarMB()

    def Y(self, d):
        return self.c.Y(d)

    def P(self, x, d, z):
        return Vector((x, self.c.Y(d), z))

    # ---------------------------------------------------------------- inner lining (one closed ring per station)
    def profile(self, d):
        """Half section of the lining (+x = the car's left), [(label of the segment to the next point, x, z)] from the floor centre
        up, plus the roof centre height. Offsets inside the body ring of streets_cars (same stations)."""
        c = self.c
        pts, (_, T) = c.ring(d)
        P = {n: (x, z) for n, x, z in pts}
        xs = lambda z: c.surf_x(d, z)  # noqa: E731
        arch = any(abs(d - dw) < c.R + 0.06 for dw in c.dws)   # wheel houses: kick panels / rear wheel tubs come inward

        def cl(x, z):
            return min(x, 0.54) if arch and z < 0.66 else x
        xG, zG = P["G"]
        xH, zH = P["H"]
        xI, zI = P["I"]
        xJ, zJ = P["J"]
        xK, zK = P["K"]
        xK2, zK2 = P["K2"]
        # front doors: a 11.5 cm thick door card, so the lowered Glass_FL (straight down, WINDOW_DROP) stays between card and skin
        fd = self.sp["doors"][0]
        t = 0.115 if fd[0] <= d <= fd[1] else 0.0
        prof = [("floor", 0.0, ZF),
                ("door_low", cl(xs(0.42) - max(t, 0.06), ZF), ZF),
                ("door_low", cl(xs(0.50) - max(t, 0.055), 0.50), 0.50),
                ("door_mid", xs(0.70) - max(t, 0.06), 0.70),
                ("door_up", xs(0.82) - max(t, 0.065), 0.82),
                ("sill", xG - max(t - 0.005, 0.075), zG - 0.005),
                ("glass", xH - 0.022, zH + 0.004),
                ("rail", xI - 0.014, zI - 0.004),
                ("edge", xJ - 0.022, zJ - 0.02),
                ("roof", xK - 0.03, zK - 0.03),
                ("roof", xK2, zK2 - 0.034)]
        return prof, T - 0.035

    def lin_x(self, d, z):
        """x of the lining surface (positive side) at station d, height z."""
        prof, _ = self.profile(d)
        side = [(x, zz) for _, x, zz in prof[1:]]
        for (x0, z0), (x1, z1) in zip(side, side[1:]):
            if z0 <= z <= z1 and z1 > z0:
                return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
        return side[-1][0]

    def roof_z(self, d):
        return self.profile(d)[1]

    def stations(self, d0, d1):
        sp, c = self.sp, self.c
        keys = {d0, d1, sp["ws"][1]}
        for a, b in [(w[0], w[1]) for w in sp["windows"]] + sp["black"] + sp["doors"]:
            keys.update((a, b))
        for dw in c.dws:
            keys.update((dw - c.R - 0.06, dw + c.R + 0.06))
        ks = sorted(k for k in keys if d0 <= k <= d1)
        res = [ks[0]]
        for k in ks[1:]:
            if k - res[-1] < 0.004:
                continue
            n = int(math.ceil((k - res[-1]) / 0.16))
            prev = res[-1]
            for i in range(1, n):
                res.append(prev + (k - prev) * i / n)
            res.append(k)
        return res

    def lining_mat(self, lab, dm, sg):
        sp = self.sp
        if lab == "floor":
            return CARPET
        if lab == "door_low":
            return DARK
        if lab in ("door_mid", "door_up", "sill"):
            return TRIMC
        if lab == "glass":
            for i, w in enumerate(sp["windows"]):
                if w[0] <= dm < w[1]:
                    if i == FL_WINDOW and sg > 0:
                        return None                 # Glass_FL (own object, double-sided)
                    return PRIV if w[2] == C.PRIV else GLASS
            return TRIMC                            # pillars
        if lab == "rail":
            return TRIMC if dm < sp["ws"][1] else HEADL
        ws0, ws1 = sp["ws"]
        return GLASS if ws0 <= dm < ws1 else HEADL  # edge / roof: windscreen inner face or headliner

    def lining(self, d0=0.64, d1=3.30):
        m = self.m
        st = self.stations(d0, d1)
        rings = []
        for d in st:
            prof, top = self.profile(d)
            rings.append((d, prof, top))
        for (da, pa, ta), (db, pb, tb) in zip(rings, rings[1:]):
            dm = (da + db) / 2
            for sg in (1, -1):
                for i in range(len(pa)):
                    lab = pa[i][0]
                    mat = self.lining_mat(lab, dm, sg)
                    if mat is None:
                        continue
                    a0 = (pa[i][1], pa[i][2])
                    b0 = (pb[i][1], pb[i][2])
                    a1 = (pa[i + 1][1], pa[i + 1][2]) if i + 1 < len(pa) else (0.0, ta)
                    b1 = (pb[i + 1][1], pb[i + 1][2]) if i + 1 < len(pb) else (0.0, tb)
                    q = [self.P(sg * a0[0], da, a0[1]), self.P(sg * b0[0], db, b0[1]),
                         self.P(sg * b1[0], db, b1[1]), self.P(sg * a1[0], da, a1[1])]
                    fc = sum(q, Vector()) / 4
                    m.poly(q, mat, out=Vector((0, fc.y, 1.05)) - fc)
        # rear wall (tailgate trim below the rear window, privacy glass inner face, headliner edge), facing forward
        d, prof, top = rings[-1]
        half = [(lab, x, z) for lab, x, z in prof] + [("end", 0.0, top)]
        for i in range(1, len(half) - 1):
            lab, x0, z0 = half[i]
            _, x1, z1 = half[i + 1]
            mat = PRIV if lab == "glass" else (HEADL if lab in ("rail", "edge", "roof") else TRIMC)
            pts = [self.P(x0, d, z0), self.P(x1, d, z1), self.P(-x1, d, z1), self.P(-x0, d, z0)]
            if x1 < 1e-6:
                pts = pts[:3]
            m.poly(pts, mat, out=(0, -1, 0))
        # toe board (carpet) from the floor up to the dash underside
        xt = 0.54
        m.poly([self.P(-xt, 0.97, ZF), self.P(xt, 0.97, ZF), self.P(xt, 0.79, 0.567), self.P(-xt, 0.79, 0.567)], CARPET,
               out=(0, 1, 1))
        # floor mats
        for sg in (1, -1):
            m.rbox(self.P(sg * 0.34, 1.24, ZF + 0.006), (0.40, 0.40, 0.012), 0.004, DARK)
            m.rbox(self.P(sg * 0.34, 2.20, ZF + 0.006), (0.40, 0.30, 0.012), 0.004, DARK)

    # ---------------------------------------------------------------- dashboard
    DP = [(0.64, 1.066), (0.86, 1.062), (1.00, 1.043), (1.075, 1.005), (1.11, 0.95), (1.12, 0.88), (1.117, 0.845),
          (1.10, 0.655), (1.03, 0.59), (0.80, 0.565)]
    GL_ROW, GL_X = 6, (0.20, 0.56)

    def dash(self, parts):
        m, P = self.m, self.P
        xd = 0.655
        cols = [-xd, -0.55, -0.13, 0.13, self.GL_X[0], self.GL_X[1], xd]
        DP = self.DP
        dc = sum(d for d, _ in DP) / len(DP)
        zc = sum(z for _, z in DP) / len(DP)
        n = len(DP)
        for k in range(n):
            (da, za), (db, zb) = DP[k], DP[(k + 1) % n]
            mat = DASH if k < 4 else (TRIMC if k < 7 else DARK)     # dark top, two-tone face (trim grey), dark underside
            outv = Vector((0, self.Y((da + db) / 2) - self.Y(dc), (za + zb) / 2 - zc))
            for j in range(len(cols) - 1):
                if k == self.GL_ROW and cols[j] == self.GL_X[0]:
                    continue                        # glove box opening
                m.poly([P(cols[j], da, za), P(cols[j + 1], da, za), P(cols[j + 1], db, zb), P(cols[j], db, zb)], mat, out=outv)
        for sg in (1, -1):
            m.poly([P(sg * xd, d, z) for d, z in DP], DARK, out=(sg, 0, 0))
        # glove box cavity (dark), open toward the passenger
        (dt, zt), (dbt, zbt) = DP[self.GL_ROW], DP[self.GL_ROW + 1]
        x0, x1 = self.GL_X
        dback = 0.90
        m.poly([P(x0, dt, zt), P(x1, dt, zt), P(x1, dback, zt), P(x0, dback, zt)], DARK, out=(0, 0, -1))
        m.poly([P(x0, dbt, zbt), P(x1, dbt, zbt), P(x1, dback, zbt), P(x0, dback, zbt)], DARK, out=(0, 0, 1))
        m.poly([P(x0, dback, zbt), P(x1, dback, zbt), P(x1, dback, zt), P(x0, dback, zt)], DARK, out=(0, 1, 0))
        for x, sg in ((x0, 1), (x1, -1)):
            m.poly([P(x, dt, zt), P(x, dbt, zbt), P(x, dback, zbt), P(x, dback, zt)], DARK, out=(sg, 0, 0))
        # glove lid (own object): fills the opening, 2 cm proud, hinge on its lower edge
        lid = C.CarMB()
        ang = math.degrees(math.atan2(self.Y(dt) - self.Y(dbt), zt - zbt))
        R = rot_x(-ang)
        nrm = R @ Vector((0, 1, 0))
        cen = (P((x0 + x1) / 2, dt, zt) + P((x0 + x1) / 2, dbt, zbt)) / 2 + nrm * 0.011
        lid.rbox(cen, (x1 - x0 - 0.006, 0.02, zt - zbt - 0.006), 0.006, DASH, R=R)
        lid.rbox(cen + nrm * 0.012 + R @ Vector((0, 0, 0.06)), (0.09, 0.012, 0.022), 0.005, DARK, R=R)   # catch
        hinge = P((x0 + x1) / 2, dbt, zbt + 0.003) + nrm * 0.011
        parts["GloveLid"] = (lid, hinge)
        self.glove = (cen + nrm * 0.012, (x1 - x0, zt - zbt))

    @staticmethod
    def cell(lights, pts, name):
        """A small display that faces the back of the car: pts lower Blender -x corner, +x, up; Blender -x is on the reader's right."""
        u0, v0, u1, v1 = DASH_CELLS[name]
        lights.poly(pts, LIGHT, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)], out=(0, 1, 0))

    def meter_and_stack(self, lights, eye_driver):
        m, P = self.m, self.P
        xm = -0.33
        # meter hood on the right (driver side, Blender -x)
        m.rbox(P(xm, 1.015, 1.145), (0.40, 0.18, 0.026), 0.012, DASH, R=rot_x(-4))
        for s in (1, -1):
            m.rbox(P(xm + s * 0.19, 1.02, 1.09), (0.026, 0.15, 0.11), 0.01, DASH)
        m.poly([P(xm - 0.18, 0.955, 1.035), P(xm + 0.18, 0.955, 1.035), P(xm + 0.18, 0.965, 1.14), P(xm - 0.18, 0.965, 1.14)],
               DARK, out=(0, 1, 0))
        for s in (1, -1):                                                                        # speed left, revolutions right (seen by the driver)
            c = P(xm + s * 0.08, 0.966, 1.088) + Vector((0, 0.002, 0))
            nrm = (Vector(eye_driver) - c).normalized()
            up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
            rt = up.cross(nrm)
            u0, v0, u1, v1 = DASH_CELLS["ride_dial0" if s > 0 else "ride_dial1"]
            ring = [(math.cos(2 * math.pi * i / 16), math.sin(2 * math.pi * i / 16)) for i in range(16)]
            lights.poly([c + nrm * 0.003 + (rt * x + up * z) * 0.045 for x, z in ring], LIGHT,
                        [(u0 + (u1 - u0) * (x + 1) / 2, v0 + (v1 - v0) * (z + 1) / 2) for x, z in ring], out=nrm)
            m.disc(c + nrm * 0.006, nrm, 0.009, 8, DARK)                  # needle hub
            d = Matrix.Rotation(math.radians(56 if s > 0 else 81), 3, nrm) @ up               # 40 km/h, 1500 rpm: fits a slow drive, does not shout in a stop
            w = d.cross(nrm) * 0.0013
            lu, lv = (DASH_CELLS["ride_lamp"][0] + DASH_CELLS["ride_lamp"][2]) / 2, (DASH_CELLS["ride_lamp"][1] + DASH_CELLS["ride_lamp"][3]) / 2
            lights.poly([c + nrm * 0.005 - w, c + nrm * 0.005 + w, c + nrm * 0.005 + d * 0.037 + w * 0.5, c + nrm * 0.005 + d * 0.037 - w * 0.5],
                        LIGHT, [(lu, lv)] * 4, out=nrm)                    # needle
        self.cell(lights, [P(xm - 0.025, 0.971, 1.051), P(xm + 0.025, 0.971, 1.051), P(xm + 0.025, 0.971, 1.069), P(xm - 0.025, 0.971, 1.069)], "ride_odo")
        # centre stack (protrudes 4.5 cm from the dash face), radio, climate knobs, vents, dash shifter
        m.rbox(P(0, 1.10, 0.775), (0.26, 0.13, 0.44), 0.015, DASH)
        m.rbox(P(0, 1.06, (ZF + 0.56) / 2), (0.22, 0.12, 0.56 - ZF), 0.01, DARK)
        dface = 1.165
        m.rbox(P(0, dface + 0.006, 0.89), (0.20, 0.012, 0.10), 0.005, DARK)                     # radio bezel
        self.cell(lights, [P(-0.055, dface + 0.0125, 0.89), P(0.055, dface + 0.0125, 0.89), P(0.055, dface + 0.0125, 0.92),
                           P(-0.055, dface + 0.0125, 0.92)], "ride_radio")                      # radio display
        for x in (-0.075, 0.075):
            m.cyl(P(x, dface + 0.012, 0.87), P(x, dface + 0.032, 0.87), 0.016, 10, DASH, cap_mat=METAL)   # radio knobs
        for x in (-0.03, 0.0, 0.03):
            m.rbox(P(x, dface + 0.013, 0.856), (0.022, 0.006, 0.01), 0.002, DASH)                # preset buttons
        m.rbox(P(0, dface + 0.005, 0.74), (0.22, 0.01, 0.075), 0.004, DARK)                       # climate panel
        for x in (-0.07, 0.0, 0.07):
            m.cyl(P(x, dface + 0.01, 0.74), P(x, dface + 0.028, 0.74), 0.021, 10, DASH, cap_mat=METAL)
        for x in (-0.062, 0.062):
            m.rbox(P(x, dface + 0.004, 0.966), (0.09, 0.012, 0.042), 0.006, DARK)               # centre vents
            for k in range(3):
                m.box(P(x, dface + 0.011, 0.953 + k * 0.013), (0.08, 0.004, 0.003), DASH)
        m.rbox(P(0, dface + 0.008, 0.966), (0.022, 0.012, 0.02), 0.003, DASH)                    # hazard button
        m.cyl(P(-0.085, dface, 0.64), P(-0.085, 1.235, 0.70), 0.008, 6, METAL)                   # dash shifter
        m.rbox(P(-0.085, 1.245, 0.71), (0.036, 0.05, 0.055), 0.015, DASH, R=rot_x(-20))
        m.rbox(P(-0.085, dface + 0.004, 0.63), (0.06, 0.012, 0.11), 0.005, DARK)                 # shift gate
        for sg in (1, -1):
            m.rbox(P(sg * 0.575, 1.112, 0.955), (0.10, 0.014, 0.05), 0.01, DARK)                 # side vents
        m.rbox(P(0, 1.30, ZF + 0.05), (0.16, 0.26, 0.10), 0.02, DARK)                            # floor tray
        m.poly([P(-0.5, 0.70, 1.0665), P(0.5, 0.70, 1.0665), P(0.5, 0.78, 1.0655), P(-0.5, 0.78, 1.0655)], DARK, out=(0, 0, 1))

    def steering(self):
        m, P = self.m, self.P
        wd, wz, t = 1.32, 1.03, 0.45
        c = P(-0.33, wd, wz)
        nrm = Vector((0, math.cos(t), math.sin(t)))           # faces the driver (rear, up)
        u = Vector((1, 0, 0))
        up = Vector((0, -math.sin(t), math.cos(t)))            # wheel "12 o'clock" direction in its plane
        r = 0.185
        ring = [c + (u * math.sin(2 * math.pi * i / 20) + up * math.cos(2 * math.pi * i / 20)) * r for i in range(21)]
        m.tube(ring, 0.016, 6, DASH)
        R = rot_x(math.degrees(t))
        m.rbox(c + nrm * 0.02, (0.14, 0.055, 0.12), 0.025, DASH, R=R, segs=2)          # hub / pad
        for a in (90, 270, 180):
            p = c + (u * math.sin(math.radians(a)) + up * math.cos(math.radians(a))) * (r - 0.01)
            m.cyl(c + nrm * 0.01, p, 0.013, 6, DASH, cap1=False)
        base = P(-0.33, 1.095, 0.905)
        m.cyl(base, c - nrm * 0.03, 0.035, 8, DASH)
        ang = math.degrees(math.atan2(c.z - base.z, c.y - base.y))
        m.rbox((base + (c - nrm * 0.03)) / 2 - (c - base).normalized() * 0.03, (0.11, 0.17, 0.09), 0.025, DASH, R=rot_x(ang))
        mid = (base + c) / 2
        for s in (1, -1):
            m.cyl(mid + Vector((s * 0.05, 0, 0.01)), mid + Vector((s * 0.17, 0.02, 0.03)), 0.007, 6, DASH)   # stalks
        self.wheel = (c, u, up, nrm, r)

    # ---------------------------------------------------------------- seats
    def seat(self, x, d, zt, w, recline, bench=False):
        m, P = self.m, self.P
        m.rbox(P(x, d, zt - 0.065), (w, 0.50, 0.13), 0.045, SEAT, R=rot_x(-4), segs=2)            # cushion, front edge up
        a = math.radians(recline)
        upv = Vector((0, math.sin(a), math.cos(a)))
        back = Vector((0, math.cos(a), -math.sin(a)))
        bf = P(x, d + 0.22, zt - 0.01)                                                             # backrest bottom front
        m.rbox(bf + upv * 0.31 + back * 0.06, (w, 0.12, 0.62), 0.045, SEAT, R=rot_x(-recline), segs=2)
        if not bench:   # side bolsters
            for s in (1, -1):
                m.rbox(bf + upv * 0.28 + back * 0.03 + Vector((s * (w / 2 - 0.035), 0, 0)), (0.07, 0.10, 0.48), 0.03, SEAT,
                       R=rot_x(-recline))
        for hx in ((x - 0.34, x + 0.34) if bench else (x,)):
            hc = Vector((hx, 0, 0)) + Vector((0, bf.y, bf.z)) + upv * 0.75 + back * 0.05
            m.rbox(hc, (0.26 if not bench else 0.24, 0.10, 0.18), 0.04, SEAT, R=rot_x(-recline), segs=2)
            for s in (1, -1):
                p0 = hc - upv * 0.09 + Vector((s * 0.07, 0, 0))
                m.cyl(p0, p0 - upv * 0.07, 0.006, 5, METAL, cap1=False)
        # base / pedestal down to the floor
        m.box(P(x, d + 0.02, (ZF + zt - 0.13) / 2), (w - 0.10, 0.42, zt - 0.13 - ZF), DARK)
        return bf, upv, back

    # ---------------------------------------------------------------- door cards, grips, belt
    def door_details(self):
        m, P = self.m, self.P
        for sg in (1, -1):
            # front doors (1.08 - 1.95): armrest, window switch panel, inner handle, speaker, door pocket
            xa = self.lin_x(1.54, 0.77)
            m.rbox(P(sg * (xa - 0.035), 1.54, 0.77), (0.075, 0.46, 0.06), 0.018, DARK)
            xs = self.lin_x(1.40, 0.80)
            m.rbox(P(sg * (xs - 0.045), 1.40, 0.805), (0.055, 0.10 if sg > 0 else 0.15, 0.02), 0.006, DARK)
            for k in range(1 if sg > 0 else 2):
                m.rbox(P(sg * (xs - 0.045), 1.385 + k * 0.05, 0.818), (0.024, 0.036, 0.014), 0.004, DASH)
            xh = self.lin_x(1.24, 0.92)
            m.rbox(P(sg * (xh - 0.004), 1.24, 0.92), (0.014, 0.14, 0.055), 0.006, DARK)
            m.rbox(P(sg * (xh - 0.014), 1.235, 0.92), (0.016, 0.09, 0.022), 0.006, METAL)
            xsp = self.lin_x(1.62, 0.50)
            m.disc(P(sg * (xsp - 0.003), 1.62, 0.52), (-sg, 0, 0), 0.075, 12, DARK)
            xp = self.lin_x(1.40, 0.45)
            m.rbox(P(sg * (xp - 0.025), 1.38, 0.45), (0.05, 0.36, 0.12), 0.012, DARK)
            # sliding rear doors (1.96 - 2.70): vertical pull handle
            xr = self.lin_x(2.08, 0.95)
            m.rbox(P(sg * (xr - 0.012), 2.08, 0.95), (0.025, 0.035, 0.13), 0.008, DARK)
            # assist grips under the roof rail (passenger front, rear both)
            for dg in ((1.62, 2.40) if sg > 0 else (2.40,)):
                zg = 1.60
                xg = self.lin_x(dg, zg)
                m.rbox(P(sg * (xg - 0.045), dg, zg), (0.025, 0.22, 0.03), 0.01, DARK)
                for e in (-0.1, 0.1):
                    m.rbox(P(sg * (xg - 0.025), dg + e, zg + 0.02), (0.04, 0.03, 0.04), 0.01, DARK)

    def belt(self):
        """Front-left belt: D-ring on the B pillar, webbing down to the tongue and the lower anchor, buckle on the seat's inner side.
        Returns the tongue centre (Blender)."""
        m, P = self.m, self.P
        bx = self.lin_x(1.935, 1.42) - 0.015
        m.rbox(P(bx, 1.935, 1.42), (0.03, 0.07, 0.07), 0.012, DARK)
        pts = [P(bx - 0.012, 1.925, 1.39), P(0.612, 1.895, 1.12), P(0.60, 1.93, 0.80), P(0.60, 2.03, 0.48)]
        for a, b in zip(pts, pts[1:]):
            self.strip(m, a, b, 0.046, Vector((1, 0, 0)), DARK)
        tongue = P(0.606, 1.896, 1.10)
        m.rbox(tongue, (0.012, 0.048, 0.07), 0.004, METAL)
        m.rbox(tongue + Vector((0, 0, 0.04)), (0.022, 0.052, 0.03), 0.008, DASH)
        m.rbox(pts[-1] + Vector((0, 0, -0.02)), (0.03, 0.05, 0.06), 0.01, DARK)
        # buckle stalk and head on the inner side of the passenger seat
        m.cyl(P(0.075, 1.97, 0.50), P(0.075, 1.93, 0.69), 0.012, 6, DARK)
        m.rbox(P(0.075, 1.925, 0.73), (0.03, 0.05, 0.085), 0.01, DASH, R=rot_x(-12))
        return tongue

    @staticmethod
    def strip(m, a, b, w, side, mat):
        """Flat strip (belt webbing) from a to b, width w across `side`, both faces."""
        t = (b - a).normalized()
        s = (side - t * side.dot(t)).normalized() if abs(side.dot(t)) < 0.99 else Vector((0, 1, 0))
        n = t.cross(s)
        q = [a - s * w / 2, a + s * w / 2, b + s * w / 2, b - s * w / 2]
        m.poly([p + n * 0.0015 for p in q], mat, out=n)       # 3 mm apart: the two faces must not weld on export
        m.poly([p - n * 0.0015 for p in q], mat, out=-n)

    def visor(self, mb, xc):
        """Sun visor stowed under the headliner, hinge rod along x at its front edge. Returns the hinge centre."""
        P = self.P
        zh = self.roof_z(1.50) - 0.02
        mb.rbox(P(xc, 1.52, zh - 0.002), (0.40, 0.17, 0.022), 0.008, HEADL)
        mb.cyl(P(xc - 0.20, 1.432, zh), P(xc + 0.21, 1.432, zh), 0.007, 6, DARK)
        return P(xc, 1.432, zh)

    def mirror(self):
        m, P = self.m, self.P
        zr = self.roof_z(1.45)
        m.rbox(P(0, 1.45, zr - 0.008), (0.06, 0.05, 0.016), 0.006, DARK)
        m.cyl(P(0, 1.455, zr - 0.012), P(0, 1.48, 1.64), 0.008, 6, DARK)
        m.rbox(P(0, 1.49, 1.618), (0.24, 0.035, 0.068), 0.014, DASH, segs=2)
        m.rbox(P(0, 1.508, 1.618), (0.222, 0.004, 0.054), 0.002, MIRROR)

    def roof_lamp(self, parts):
        P = self.P
        zr = self.roof_z(2.05)
        self.m.rbox(P(0, 2.05, zr - 0.004), (0.20, 0.11, 0.012), 0.004, TRIMC)
        lamp = C.CarMB()
        lamp.rbox(P(0, 2.05, zr - 0.012), (0.15, 0.07, 0.014), 0.005, ROOFL)
        parts["RoofLamp"] = (lamp, None)

    # ---------------------------------------------------------------- driver
    def driver(self):
        """The driver on the right front seat (Tools/world/people, pose "ride"), hands at ten to two, belt worn."""
        hip = self.P(-0.33, 1.80, 0.64)
        ob = PE.add("Driver_Seated", "ride", hip, origin=(0, 0, 0))
        m = C.CarMB()
        PE.belt(m, ob, hip, DARK)
        PE.instrument_light(ob, (hip[0], hip[1] - 0.68, hip[2] + 0.44))
        return PE.merge(ob, m.to_object("Belt_worn"))

    # ---------------------------------------------------------------- all of it
    def build(self, eyes):
        parts = {}
        lights = C.CarMB()
        self.lining()
        self.dash(parts)
        self.meter_and_stack(lights, eyes["driver"])
        self.steering()
        self.seat(0.33, 1.72, 0.64, 0.48, 16)              # front_left (passenger)
        self.seat(-0.33, 1.68, 0.64, 0.48, 16)             # driver, 4 cm further forward
        self.seat(0.0, 2.58, 0.62, 1.16, 18, bench=True)   # rear bench
        self.door_details()
        self.tongue = self.belt()
        self.mirror()
        self.visor_hinge_r = self.visor(self.m, -0.32)
        vis = C.CarMB()
        parts["Visor_FL"] = (vis, self.visor(vis, 0.32))
        self.roof_lamp(parts)
        parts["DashLights"] = (lights, None)
        return parts


# ------------------------------------------------------------------------------------------------ body glass split
def split_fl_glass(body, car):
    """Moves the front-left door glass faces of Body_LOD0 into their own object (outer faces + an inner copy 4 mm in, so it is seen
    from the cabin too). Origin at its own centre."""
    me = body.data
    bm = bmesh.new()
    bm.from_mesh(me)
    gi = {i for i, mt in enumerate(me.materials) if mt and mt.name == C.GLASS}
    w = car.sp["windows"][FL_WINDOW]
    y0, y1 = sorted((car.Y(w[0]), car.Y(w[1])))
    sel = []
    for f in bm.faces:
        cen = f.calc_center_median()
        if f.material_index in gi and f.normal.x > 0.5 and y0 - 0.01 < cen.y < y1 + 0.01 and cen.z > 0.9:
            sel.append(f)
    gb = C.CarMB()
    uvl = bm.loops.layers.uv.active
    for f in sel:
        pts = [l.vert.co.copy() for l in f.loops]
        uvs = [tuple(l[uvl].uv) for l in f.loops] if uvl else None
        n = f.normal.copy()
        gb.poly(pts, GLASS, uvs, out=n)
        gb.poly([p - n * 0.004 for p in pts], GLASS, uvs, out=-n)
    bmesh.ops.delete(bm, geom=sel, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob = gb.to_object("Glass_FL")
    lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
    VB.set_origin(ob, (lo + hi) / 2)
    return ob, len(sel)


# ------------------------------------------------------------------------------------------------ main
def tri(ob):
    return wlib.tri_count([ob])


def box(pos, size):
    return {"pos": [round(v, 3) for v in pos], "size": [round(abs(v), 3) for v in size]}


def main():
    os.makedirs(OUT, exist_ok=True)
    wlib.reset_scene()
    S.clear_objects()
    obs = []
    c0 = RideCar(KIND, OPTS)
    b0 = c0.build().to_object("Body_LOD0")
    glass, nglass = split_fl_glass(b0, c0)
    b1 = VB.MovingCar(KIND, OPTS, lod=1).build().to_object("Body_LOD1")
    obs += [b0, b1, VB.body_lod2(VB.MovingCar(KIND, OPTS), "Body_LOD2")]
    wheels = []
    for lod in (0, 1):
        for sg, side in ((1, "L"), (-1, "R")):
            _, mb, cen = VB.car_wheel(KIND, OPTS, lod, c0.dws[0], sg)
            obs.append(VB.set_origin(mb.to_object("Wheel%s_LOD%d" % (side, lod)), cen))
    for dw in c0.dws:
        for sg, side in ((1, "L"), (-1, "R")):
            wheels.append({"side": side, "pos": VB.vs((sg * (c0.track / 2), c0.Y(dw), c0.zc)), "front": dw == c0.dws[0]})

    Y = c0.Y
    # seat eye points (Blender): seated adult, eye 0.68 m above the cushion top, about 0.20 m behind the cushion centre
    eyes = {"front_left": (0.34, Y(1.92), 1.32), "driver": (-0.34, Y(1.88), 1.32),
            "rear_left": (0.34, Y(2.80), 1.30), "rear_right": (-0.34, Y(2.80), 1.30)}
    cab = Cabin(c0)
    parts = cab.build(eyes)
    cabin_ob = cab.m.to_object("Cabin_LOD0")
    driver_ob = cab.driver()
    pobs = [glass]
    pivots = {"Glass_FL": VB.vs(glass.location)}
    for name in ("Visor_FL", "GloveLid", "DashLights", "RoofLamp"):
        mb, pv = parts[name]
        ob = mb.to_object(name)
        if pv is not None:
            VB.set_origin(ob, pv)
            pivots[name] = VB.vs(pv)
        pobs.append(ob)
    obs += [cabin_ob, driver_ob] + pobs

    heads, tails = VB.lamp_centres(b0, VB.HEAD), VB.lamp_centres(b0, VB.TAIL)
    sp = c0.sp
    top = max(z for _, z in sp["top"])
    info = {"kind": KIND, "length": sp["L"], "width": sp["W"], "height": round(top, 3), "wheelRadius": round(c0.tr, 4),
            "wheelbase": sp["wb"], "kei": bool(sp.get("kei")), "wheels": wheels, "lamps": {}, "indicators": []}
    for key, d in (("head", heads), ("tail", tails)):
        for side, v in d.items():
            info["lamps"][key + side] = VB.vs(v["centre"])
    for key, d, front in (("head", heads, True), ("tail", tails, False)):
        for side, v in d.items():
            info["indicators"].append({"side": side, "front": front, "pos": VB.vs(Vector((v["outer"], v["centre"].y, v["centre"].z)))})

    # ---- seats (vehicle space)
    def seat(eye, exit_bl, door, yaw_lim, phone):
        return {"eye": VB.vs(eye), "yaw": 0, "exit": VB.vs(exit_bl), "yawLimit": yaw_lim, "pitchUp": 40, "pitchDown": 50,
                "door": door, "phone": phone}
    seats = {"front_left": seat(eyes["front_left"], (1.30, Y(1.95), 0.0), "L", 110, True),
             "driver": seat(eyes["driver"], (-1.30, Y(1.95), 0.0), "R", 110, False),
             "rear_left": seat(eyes["rear_left"], (1.30, Y(2.45), 0.0), "L", 120, True),
             "rear_right": seat(eyes["rear_right"], (-1.30, Y(2.45), 0.0), "R", 120, True)}

    # ---- hotspots (Blender centre, size in Blender x / y / z -> vehicle x / z / y)
    hw = sp["W"] / 2
    dh = sp["doors"][0][1] - 0.16                          # outside handle station (streets_cars sides())
    zh = c0.belt(dh) - 0.09
    lid_c, (lid_w, lid_h) = cab.glove
    hs_bl = {
        "Hotspot_DoorOutside": ((hw + 0.065, Y(dh), zh), (0.10, 0.25, 0.14)),
        "Hotspot_DoorInside": ((cab.lin_x(1.24, 0.92) - 0.02, Y(1.24), 0.92), (0.06, 0.16, 0.10)),
        "Hotspot_Belt": ((cab.tongue.x, cab.tongue.y, cab.tongue.z + 0.01), (0.08, 0.10, 0.22)),
        "Hotspot_Window": ((cab.lin_x(1.40, 0.80) - 0.045, Y(1.39), 0.82), (0.09, 0.12, 0.06)),
        "Hotspot_Radio": ((0.075, Y(1.185), 0.87), (0.08, 0.06, 0.08)),
        "Hotspot_GloveBox": ((lid_c.x, lid_c.y + 0.02, lid_c.z), (0.25, 0.06, 0.15)),
        "Hotspot_Visor": ((0.32, Y(1.50), 1.625), (0.25, 0.20, 0.14)),
    }
    hotspots = {k: box(VB.vs(p), (s[0], s[2], s[1])) for k, (p, s) in hs_bl.items()}

    d_front, d_rear = 0.66, 3.30
    zone = box([0.0, 0.05, round((-Y(d_front) - Y(d_rear)) / 2, 3)], [1.30, 1.72, round(Y(d_rear) - Y(d_front), 3)])
    tris = {"Body_LOD0": tri(b0), "Cabin_LOD0": tri(cabin_ob), "Driver_Seated": tri(driver_ob),
            "parts": sum(tri(o) for o in pobs)}
    mats = {n: {"color": list(cv), "smoothness": s_, "metallic": mt, "emissionOn": list(e) if e else None}
            for n, (cv, s_, mt, e) in CAB_MATS.items()}
    info["cabin"] = {"seats": seats, "hotspots": hotspots, "pivots": pivots, "windowDrop": WINDOW_DROP, "zone": zone,
                     "tris": tris, "materials": mats}
    info["note"] = ("Tools/world/car/ride_body_build.py: ride body Veh_KeiTall_Ride (Design/CarRides/RIDE_BODY_CONTRACT.md). "
                    "Vehicle space (x right, y up, z forward, origin = footprint centre on the ground). Generated: do not edit.")

    path = os.path.join(OUT, NAME + ".fbx")
    total = S.export(obs, path)
    with open(os.path.join(OUT, NAME + ".json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, sort_keys=True)
        f.write("\n")
    wlib.log("ride", NAME, "tris (all objects)", total, tris, "FL glass faces", nglass)
    for o in obs:
        wlib.log("ride", "  %-14s tris %6d  origin %s" % (o.name, tri(o), VB.vs(o.location)))
    return obs, info


if __name__ == "__main__":
    main()
