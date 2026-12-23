"""streets_cars.py - parked cars (kit pieces Prop_KeiCar*, Prop_Minivan*, Prop_Car_*), owner: vehicles (asset upgrade U1, 2026-12-09).

Hooks used by streets_kit.py (keep their signatures):
  kit_defs()         -> {fbx_name: builder}; a builder returns a CarKit with .to_objects(name) -> [<name>_LOD0, <name>_LOD1]
                        (round 2, LOD hook of streets_kit.build), .to_object(name) (LOD0 only), .mats (IW_ material names used)
                        and .collider (body box for Prop_Colliders.json, mirrors ignored).
  plan_instance(p)   -> (fbx_name, {slot_material: replacement}) for one layout prop p with kit Prop_KeiCar / Prop_Minivan.

Every car is built from numbers in Tools/world/upgrade/RESEARCH.md section 1 (R1.1 dimensions, R1.2 tyres, R1.3 side
profiles, R1.5 plates, R1.6 details, R1.7 method). Method (R1.7): one parametric generator; the body is a loft of ring
sections along the length (side profile = top / belt / bottom curves, plan view = corner radii and tumblehome), the wheel
arches are part of the rings (the side bottom follows the arch circle and a black liner closes it), then panel gaps, glass
and the windscreen frit band are made by insetting face regions (bmesh inset_region): the glass sits 10-14 mm inside the
body with a black rubber ring, door and bonnet gaps are 10 mm dark grooves (2x real, R0). Lamps, grilles, plates and bumpers
are wrapped onto the body outline at their height, so they follow the corner radius and the raked nose. Wheels are lathed
tyres (sidewall bulge, tread) with recessed wheel faces (hubcap, steel or spoked alloy with a dark brake disc behind).
A simple interior (seats + headrests, dashboard, steering wheel on the RIGHT) reads through the transparent glass.
Kit origin = footprint centre at ground, front = Blender -Y (WORLD.md). One mesh, 7-8 materials, smooth shading with
sharp edges by angle (38 deg) and at material borders (normals are exported and imported, IwImportRules).
"""
import bisect
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "textures"))
import bpy  # noqa: E402,F401
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import streets_lib as S  # noqa: E402
from streets_lib import MB  # noqa: E402
import streets_cars_textures as CT  # noqa: E402  (atlas rects only; Pillow is imported lazily there)
import car_dress  # noqa: E402

# ------------------------------------------------------------------------------------------------ materials (registry)
BODY, GLASS, PRIV, TRIM = "IW_Car_Body", "IW_Car_Glass", "IW_Car_GlassPrivacy", "IW_Car_Trim"
DET, HEAD, TAIL, INT = "IW_Car_Detail", "IW_Car_Headlamp", "IW_Car_TailLamp", "IW_Car_Interior"

# paint per layout colour name (R1.4 values where given; sRGB), smoothness, metallic. Names stay those of streets_lib.CAR_COLOURS.
PAINT = {"white": ((0.86, 0.86, 0.83), 0.75, 0.1), "silver": ((0.62, 0.63, 0.64), 0.7, 0.6),
         "black": ((0.04, 0.04, 0.045), 0.8, 0.2), "pale_green": ((0.66, 0.78, 0.68), 0.7, 0.1),
         "cream": ((0.84, 0.78, 0.63), 0.7, 0.1), "pale_blue": ((0.62, 0.73, 0.83), 0.7, 0.15),
         "dark_blue": ((0.09, 0.13, 0.27), 0.75, 0.35), "pink_beige": ((0.84, 0.71, 0.66), 0.7, 0.1),
         "red": ((0.55, 0.08, 0.08), 0.75, 0.2), "grey": ((0.38, 0.39, 0.4), 0.7, 0.4)}
# round 3: every paint material carries the shared grime albedo (white above the sills, dust film low down; colour = tint), so
# the colour swap stays one IW_Car_Body slot (review U1_2 NIT V-N2, R1.4 dirt)
GRIME = S.tex("CarGrime")
S.reg("IW_Car_Body", PAINT["white"][0], GRIME, smooth=PAINT["white"][1], metal=PAINT["white"][2], pv=PAINT["white"][0])
for _k, (_c, _s, _m) in PAINT.items():
    S.reg(S.car_body_mat(_k), _c, GRIME, smooth=_s, metal=_m, pv=_c)
S.reg(GLASS, (0.16, 0.19, 0.2), smooth=0.95, metal=0.0)
S.REG[GLASS]["transparent"] = 0.42                      # Standard Transparent: interior reads through (brief U1)
S.reg(PRIV, (0.04, 0.045, 0.05), smooth=0.95, metal=0.0)
S.REG[PRIV]["transparent"] = 0.78                       # rear privacy glass, ~15-25 % transmission look (R1.3)
S.reg(TRIM, (0.045, 0.045, 0.048), smooth=0.3)          # black rubber / plastic / arch liners / gaps / under-body
S.reg(DET, (1.0, 1.0, 1.0), S.tex("CarDetail"), S.tex("CarDetail", "Normal"), smooth=0.45, metal=0.0, pv=(0.4, 0.4, 0.4))
# lamps: separate materials, emission off (a night pass may set emission on these two names)
S.reg(HEAD, (1.0, 1.0, 1.0), S.tex("CarLamps"), S.tex("CarLamps", "Normal"), smooth=0.92, metal=0.0, pv=(0.75, 0.75, 0.78))
S.reg(TAIL, (1.0, 1.0, 1.0), S.tex("CarLamps"), S.tex("CarLamps", "Normal"), smooth=0.9, metal=0.0, pv=(0.6, 0.1, 0.1))
S.reg(INT, (0.12, 0.12, 0.125), smooth=0.12)
# round 2 (review SHOULD 7): LOD1 glass is opaque dark (no transparent sorting at distance, R1.7)
GLASS_LOD = "IW_Car_GlassLOD"
S.reg(GLASS_LOD, (0.05, 0.058, 0.064), smooth=0.9, metal=0.0, pv=(0.05, 0.058, 0.064))
# round 2: IW_Car_Trim and IW_Car_Interior are folded into the IW_Car_Detail atlas on the cars (flat swatches; fewer draw calls,
# 6 materials per car instead of 8). IW_Car_Trim stays in the registry (other street kit pieces use it).
MERGE = {TRIM: "black", INT: "interior"}

SHARP = math.radians(38.0)
GRIME_H, GRIME_U = 2.0, 4.0          # body UV: v = z / 2 m, u = (y + |x|) / 4 m (Streets_CarGrime, streets_cars_textures.grime)


def uvr(key, atlas=None, f=0.02):
    return CT.inset_rect((atlas or CT.DETAIL)[key], f)


# ------------------------------------------------------------------------------------------------ small maths
def pchip(pts):
    """Monotone cubic (Fritsch-Carlson) through [(x, y)]: smooth curves without overshoot."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    n = len(xs)
    if n == 1:
        return lambda x: ys[0]
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = dl[0], dl[-1]
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = min(bisect.bisect_right(xs, x) - 1, n - 2)
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1]
                + (t3 - t2) * h[i] * m[i + 1])
    return f


def newell(pts):
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ mesh builder
class CarMB(MB):
    """streets_lib.MB plus oriented faces, rounded boxes, lathes; smooth shading with sharp edges by angle on export."""

    def poly(self, pts, mat, uvs=None, out=None):
        if out is not None and newell(pts).dot(Vector(out)) < 0:
            pts = list(reversed(pts))
            uvs = list(reversed(uvs)) if uvs else None
        return self.face(pts, mat, uvs)

    def rbox(self, c, size, r, mat, R=None, segs=1, uv=None):
        """Box of `size` centred at c, edges rounded by r (bevel), rotated by 3x3 matrix R."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=Vector(size), verts=tmp.verts)
        r = min(r, min(size) * 0.45) if not getattr(self, "lod", 0) else 0.0
        if r > 1e-4:
            bmesh.ops.bevel(tmp, geom=list(tmp.verts) + list(tmp.edges), offset=r, segments=segs, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
        R = R or Matrix.Identity(3)
        c = Vector(c)
        for f in tmp.faces:
            pts = [R @ v.co + c for v in f.verts]
            uvs = None
            if uv is not None:
                u0, v0, u1, v1 = uv
                uvs = [(u0 + (u1 - u0) * (0.5 + v.co.x / max(size[0], 1e-6)),
                        v0 + (v1 - v0) * (0.5 + v.co.z / max(size[2], 1e-6))) for v in f.verts]
            self.face(pts, mat, uvs)
        tmp.free()

    def lathe(self, frame, prof, segs, mat, uvfn=None, closed=False, phase=0.0):
        """Surface of revolution. frame(t, phi, rad) -> world point; prof = [(t, rad)] along the axis; faces between
        consecutive profile points. uvfn(k, i, segs) -> (u, v) for profile index k and angle index i. Orientation: the
        caller's frame decides (we orient outward from the axis via a reference point)."""
        rings = []
        for k, (t, rad) in enumerate(prof):
            rings.append([frame(t, phase + 2 * math.pi * i / segs, rad) for i in range(segs)])
        for k in range(len(prof) - 1):
            for i in range(segs):
                j = (i + 1) % segs
                pts = [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
                uvs = [uvfn(k, i, segs), uvfn(k, i + 1, segs), uvfn(k + 1, i + 1, segs), uvfn(k + 1, i, segs)] if uvfn else None
                # outward = away from the axis, or along the axis for flat (disc) parts
                c = sum((Vector(p) for p in pts), Vector()) / 4
                t_mid = (prof[k][0] + prof[k + 1][0]) / 2
                axis_pt = frame(t_mid, 0.0, 0.0)
                radial = c - axis_pt
                n = newell(pts)
                ax = frame(1.0, 0.0, 0.0) - frame(0.0, 0.0, 0.0)
                dr = prof[k + 1][1] - prof[k][1]
                dt = prof[k + 1][0] - prof[k][0]
                # outward normal of the profile segment in (t, rad) = (-dr, dt): +rad for a tread run towards +t, +t (out of
                # the car) for a face run from the rim to the axis (round 2 fix: the sign was flipped, every wheel was inside-out)
                want = radial.normalized() * dt - ax.normalized() * dr
                if want.length < 1e-9:
                    want = radial
                if n.dot(want) < 0:
                    pts.reverse()
                    uvs = uvs[::-1] if uvs else None
                self.face(pts, mat, uvs)
        return rings

    def to_object(self, name, collection=None, triangulate=True):
        bm = self.bm
        # MB.face makes new vertices per face: weld coincident ones so lathed tyres, rounded boxes and wrapped pads shade smooth
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            lf = e.link_faces
            if len(lf) != 2:
                e.smooth = False
                continue
            a, b = lf
            e.smooth = not (a.material_index != b.material_index or e.calc_face_angle(math.pi) > SHARP)
        # round 2: fold the untextured trim / interior faces into the detail atlas (flat swatch UVs), drop unused slots
        uvl = bm.loops.layers.uv.verify()
        names = list(self.mats)
        used = []
        for f in bm.faces:
            n = names[f.material_index]
            if n == BODY:
                # round 3 (review U1_2 NIT V-N2, R1.4 dirt): body UVs for the shared grime texture of every IW_Car_Body* material
                # (albedo = Streets_CarGrime, multiplied by the paint colour, so the colour swap stays one material slot):
                # v = height / GRIME_H, u = (y + |x|) / GRIME_U along the car
                for lp in f.loops:
                    c = lp.vert.co
                    lp[uvl].uv = ((c.y + abs(c.x)) / GRIME_U, c.z / GRIME_H)
            if n in MERGE:
                u0, v0, u1, v1 = uvr(MERGE[n], f=0.3)
                for lp in f.loops:
                    lp[uvl].uv = ((u0 + u1) / 2, (v0 + v1) / 2)
                n = DET
            if n not in used:
                used.append(n)
            f.material_index = used.index(n)
        self.mats = used
        return MB.to_object(self, name, collection, triangulate)


# ------------------------------------------------------------------------------------------------ body types (R1.1, R1.3)
G_, P_ = GLASS, PRIV
TYPES = {
    # Kei tall wagon, "super-height" (R1.1 N-BOX class: 3.395 x 1.475 x 1.79, wb 2.52, 155/65R14; R1.3 tall-wagon row)
    "kei_tall": dict(
        L=3.395, W=1.475, wb=2.52, foh=0.53, track=1.305, tyre=(0.557, 0.155, 0.356), zfl=0.15, crown=0.018,
        r_front=0.22, r_rear=0.12, rake=0.10, rake_z0=0.56, rake_D=0.36, zmid=0.55, kei=True, wheel="hubcap",
        top=[(0, 1.02), (0.03, 1.035), (0.10, 1.045), (0.35, 1.055), (0.62, 1.07), (1.0, 1.405), (1.30, 1.665),
             (1.40, 1.735), (1.55, 1.775), (2.5, 1.79), (3.30, 1.785), (3.335, 1.775), (3.395, 1.08)],
        belt=[(0, 0.955), (0.1, 0.975), (0.62, 0.995), (1.2, 1.0), (3.395, 1.02)],
        bot=[(0, 0.27), (0.06, 0.23), (0.2, 0.215), (3.2, 0.215), (3.33, 0.235), (3.395, 0.28)],
        tum=[(0, 0.03), (0.62, 0.05), (1.4, 0.075), (3.395, 0.07)],
        ws=(0.62, 1.42), rg=(3.335, 3.395),
        windows=[(0.72, 1.04, G_), (1.12, 1.88, G_), (2.00, 2.66, P_), (2.76, 3.10, P_)],
        black=[(1.04, 1.12), (1.86, 2.02), (2.64, 2.78)], doors=[(1.08, 1.95), (1.96, 2.70)], sliding=(2.70, 3.08),
        front=dict(bumper=(0.22, 0.56, "body"), lamp=dict(key="head_swept", s_in=0.27, wrap=0.12, zt=(0.985, 0.955), h=(0.13, 0.20),
                                                          r=0.05, proj=(0.30, 0.022)),
                   grille=("grille_slat", 0.80, 0.95, 0.235, 0.026, 0), intake=("grille_honey", 0.27, 0.36, 0.42), plate_z=0.37),
        rear=dict(bumper=(0.22, 0.52, "body"), lamp=("tail_vert", 0.56, 1.05, -0.13, 0.05), plate_z=0.66, spoiler=True),
        dash=(0.70, 1.12), seat_f=1.72, seat_r=2.58, seat_z=0.64, wheel_pos=(1.20, 1.02, 0.42),
    ),
    # Kei height wagon (R1.1 Wagon R class: 3.395 x 1.475 x 1.65, wb 2.46; R1.3 height-wagon row), 4 hinged doors, raked tailgate
    "kei_height": dict(
        L=3.395, W=1.475, wb=2.46, foh=0.55, track=1.295, tyre=(0.557, 0.155, 0.356), zfl=0.15, crown=0.02,
        r_front=0.25, r_rear=0.15, rake=0.08, rake_z0=0.55, rake_D=0.36, zmid=0.53, kei=True, wheel="hubcap",
        top=[(0, 0.93), (0.04, 0.945), (0.15, 0.955), (0.68, 0.975), (1.0, 1.21), (1.35, 1.485), (1.50, 1.58),
             (1.70, 1.635), (2.6, 1.65), (3.05, 1.64), (3.17, 1.615), (3.30, 1.33), (3.36, 1.10), (3.395, 1.04)],
        belt=[(0, 0.865), (0.1, 0.89), (0.68, 0.935), (1.3, 0.95), (3.395, 0.98)],
        bot=[(0, 0.28), (0.07, 0.23), (0.2, 0.215), (3.2, 0.215), (3.33, 0.235), (3.395, 0.28)],
        tum=[(0, 0.03), (0.68, 0.05), (1.5, 0.085), (3.395, 0.085)],
        ws=(0.68, 1.62), rg=(3.17, 3.355),
        windows=[(0.95, 1.93, G_), (2.06, 2.80, G_), (2.86, 3.08, P_)],
        black=[(1.93, 2.06), (2.80, 2.86)], doors=[(0.90, 2.00), (2.02, 2.86)], sliding=None,
        front=dict(bumper=(0.22, 0.55, "body"), lamp=dict(key="head_wide", s_in=0.24, wrap=0.13, zt=(0.895, 0.86), h=0.12, r=0.035),
                   grille=("grille_slat", 0.785, 0.875, 0.205, 0.024, 0), intake=("grille_honey", 0.27, 0.37, 0.46), plate_z=0.375),
        rear=dict(bumper=(0.22, 0.52, "body"), lamp=("tail_vert", 0.62, 1.0, -0.12, 0.06), plate_z=0.70, spoiler=True),
        dash=(0.74, 1.15), seat_f=1.66, seat_r=2.52, seat_z=0.58, wheel_pos=(1.18, 0.97, 0.45),
    ),
    # Kei van, semi-cab-over, high roof (R1.1 Every / Hijet Cargo: 3.395 x 1.475 x 1.875-1.895, wb 2.43-2.45, 145/80R12 steel)
    "kei_van": dict(
        L=3.395, W=1.475, wb=2.43, foh=0.55, track=1.305, tyre=(0.537, 0.145, 0.305), zfl=0.15, crown=0.012,
        r_front=0.16, r_rear=0.08, rake=0.05, rake_z0=0.50, rake_D=0.3, zmid=0.56, kei=True, wheel="steel_silver",
        top=[(0, 0.90), (0.04, 0.935), (0.15, 0.955), (0.32, 0.975), (0.40, 1.03), (0.70, 1.47), (0.86, 1.70),
             (0.98, 1.82), (1.15, 1.87), (2.4, 1.88), (3.375, 1.875), (3.395, 1.12)],
        belt=[(0, 0.84), (0.38, 0.95), (1.0, 1.04), (3.395, 1.05)],
        bot=[(0, 0.30), (0.06, 0.25), (0.2, 0.235), (3.2, 0.235), (3.35, 0.25), (3.395, 0.30)],
        tum=[(0, 0.03), (0.4, 0.04), (1.0, 0.055), (3.395, 0.05)],
        ws=(0.38, 1.0), rg=(3.375, 3.395),
        windows=[(0.62, 1.48, G_), (1.60, 2.45, P_), (2.52, 3.12, P_)],
        black=[(1.48, 1.60), (2.45, 2.52)], doors=[(0.58, 1.53), (1.55, 2.50)], sliding=(2.50, 3.05),
        front=dict(bumper=(0.24, 0.48, "trim"), lamp=dict(key="head_tall", s_in=0.36, wrap=0.09, zt=(0.855, 0.84), h=0.16, r=0.04),
                   grille=("vent", 0.60, 0.70, 0.33, 0.022, 0), intake=("grille_honey", 0.29, 0.36, 0.35), plate_z=0.42),
        rear=dict(bumper=(0.24, 0.44, "trim"), lamp=("tail_vert", 0.50, 0.95, -0.12, 0.04), plate_z=0.78, spoiler=False),
        dash=(0.42, 0.85), seat_f=1.28, seat_r=2.16, seat_z=0.68, wheel_pos=(0.86, 1.05, 0.6),
    ),
    # Kei truck, cab-over, flat bed with drop sides (R1.1 Carry KC: 3.395 x 1.475 x 1.765, wb 1.905; R1.3 bed numbers)
    "kei_truck": dict(
        L=3.395, Lc=1.40, W=1.475, wb=1.905, foh=0.50, track=1.30, tyre=(0.537, 0.145, 0.305), zfl=0.28, crown=0.01,
        r_front=0.10, r_rear=0.05, rake=0.0, rake_z0=0.5, rake_D=0.3, zmid=0.6, kei=True, wheel="steel_silver",
        top=[(0, 0.97), (0.02, 1.02), (0.22, 1.62), (0.30, 1.72), (0.42, 1.755), (1.30, 1.765), (1.375, 1.755), (1.40, 1.12)],
        belt=[(0, 0.91), (0.3, 0.985), (1.40, 1.0)],
        bot=[(0, 0.33), (0.05, 0.30), (0.15, 0.29), (1.40, 0.29)],
        tum=[(0, 0.02), (0.3, 0.05), (1.4, 0.05)],
        ws=(0.0, 0.33), rg=(1.375, 1.40),
        windows=[(0.30, 1.24, G_)], black=[], doors=[(0.27, 1.30)], sliding=None,
        front=dict(bumper=(0.25, 0.42, "trim"), lamp=dict(key="head_round", s_in=0.43, wrap=-0.03, zt=(0.84, 0.84), h=0.18, r=0.03),
                   grille=("vent", 0.70, 0.80, 0.30, 0.02, 0), intake=None, plate_z=0.27),
        rear=None,
        dash=(0.22, 0.52), seat_f=0.98, seat_r=None, seat_z=0.80, wheel_pos=(0.56, 1.10, 0.95),
    ),
    # Mid minivan, 2 sliding doors (R1.1 Voxy / Serena class: 4.695 x 1.73 x 1.895, wb 2.85, 205/60R16)
    "minivan": dict(
        L=4.695, W=1.73, wb=2.85, foh=0.95, track=1.50, tyre=(0.652, 0.205, 0.406), zfl=0.14, crown=0.022,
        r_front=0.22, r_rear=0.12, rake=0.10, rake_z0=0.55, rake_D=0.45, zmid=0.56, kei=False, wheel="alloy",
        # round 3 (review U1_2 Vehicles SHOULD 1): bumper rows with half the corner radius, split bumper, ledge character line
        r_low=(0.13, 0.10), split=True, char=[(0.0, 0.765), (0.95, 0.808), (4.695, 0.878)],
        top=[(0, 0.99), (0.05, 1.01), (0.15, 1.02), (0.45, 1.035), (0.90, 1.05), (1.0, 1.10), (1.20, 1.265), (1.50, 1.535),
             (1.65, 1.665), (1.85, 1.835), (2.2, 1.895), (4.3, 1.895), (4.50, 1.875), (4.60, 1.62), (4.695, 1.12)],
        belt=[(0, 0.92), (0.15, 0.95), (0.9, 1.03), (1.6, 1.05), (4.695, 1.06)],
        bot=[(0, 0.28), (0.08, 0.23), (0.25, 0.215), (4.45, 0.215), (4.62, 0.24), (4.695, 0.30)],
        tum=[(0, 0.03), (0.9, 0.05), (1.8, 0.08), (4.695, 0.075)],
        ws=(0.90, 1.86), rg=(4.50, 4.675),
        windows=[(1.10, 1.40, G_), (1.48, 2.32, G_), (2.44, 3.32, P_), (3.42, 4.32, P_)],
        black=[(1.40, 1.48), (2.32, 2.44), (3.32, 3.42)], doors=[(1.44, 2.38), (2.40, 3.38)], sliding=(3.38, 4.10),
        front=dict(bumper=(0.24, 0.56, "body"), lamp=dict(key="head_tall", s_in=0.36, wrap=0.14, zt=(0.955, 0.92), h=0.16, r=0.05),
                   grille=("grille_honey", 0.68, 0.925, 0.32, 0.028, 3), intake=("grille_honey", 0.27, 0.38, 0.55), plate_z=0.40),
        rear=dict(bumper=(0.24, 0.55, "body"), lamp=("tail_vert", 0.66, 1.10, -0.14, 0.07), plate_z=0.72, spoiler=True),
        dash=(1.00, 1.48), seat_f=2.12, seat_r=3.0, seat_r2=3.85, seat_z=0.66, wheel_pos=(1.52, 1.04, 0.45),
    ),
    # 5-door compact hatch (R1.1 Yaris class: 3.95 x 1.695 x 1.495, wb 2.55; 185/60R15)
    "hatch": dict(
        L=3.95, W=1.695, wb=2.55, foh=0.80, track=1.49, tyre=(0.603, 0.185, 0.381), zfl=0.14, crown=0.025,
        r_front=0.28, r_rear=0.16, rake=0.06, rake_z0=0.52, rake_D=0.36, zmid=0.52, kei=False, wheel="hubcap",
        r_low=(0.15, 0.11), split=True, char=[(0.0, 0.60), (0.8, 0.758), (3.95, 0.776)],
        top=[(0, 0.81), (0.04, 0.835), (0.12, 0.85), (0.5, 0.875), (0.95, 0.90), (1.25, 1.135), (1.55, 1.37), (1.75, 1.46),
             (2.0, 1.495), (2.9, 1.49), (3.30, 1.45), (3.42, 1.42), (3.62, 1.24), (3.84, 1.04), (3.95, 1.00)],
        belt=[(0, 0.735), (0.12, 0.77), (0.95, 0.85), (2.5, 0.92), (3.6, 0.965), (3.95, 0.96)],
        bot=[(0, 0.30), (0.08, 0.24), (0.25, 0.22), (3.65, 0.22), (3.85, 0.26), (3.95, 0.32)],
        tum=[(0, 0.03), (0.95, 0.05), (1.8, 0.10), (3.95, 0.10)],
        ws=(0.95, 1.80), rg=(3.40, 3.84),
        windows=[(1.22, 2.26, G_), (2.36, 3.02, P_), (3.12, 3.34, P_)],
        black=[(2.26, 2.36), (3.02, 3.12)], doors=[(1.18, 2.31), (2.33, 3.10)], sliding=None,
        front=dict(bumper=(0.22, 0.52, "body"), lamp=dict(key="head_wide", s_in=0.30, wrap=0.20, zt=(0.775, 0.725), h=0.125, r=0.04),
                   grille=("grille_slat", 0.70, 0.765, 0.27, 0.022, 0), intake=("grille_honey", 0.27, 0.45, 0.45), plate_z=0.34),
        rear=dict(bumper=(0.22, 0.54, "body"), lamp=("tail_horiz", 0.82, 0.95, -0.36, 0.16), plate_z=0.66, spoiler=True),
        dash=(1.02, 1.48), seat_f=2.05, seat_r=2.86, seat_z=0.52, wheel_pos=(1.50, 0.93, 0.42),
    ),
}


# ------------------------------------------------------------------------------------------------ the car generator
class Car:
    def __init__(self, kind, opts=None, lod=0):
        self.k = kind
        self.sp = sp = dict(TYPES[kind])
        self.o = dict(opts or {})
        self.lod = lod                              # 0 = full detail; 1 = LOD1 (2-3 k tris, R1.7: no interior, opaque glass)
        self.m = CarMB()
        self.m.lod = lod
        self.L = sp["L"]
        self.Lb = sp.get("Lc", sp["L"])           # loft length (cab only for the truck)
        self.hw0 = sp["W"] / 2 - 0.006
        self.top = pchip(sp["top"])
        self.belt = pchip(sp["belt"])
        self.bot = pchip(sp["bot"])
        self.tum = pchip(sp["tum"])
        self.char = pchip(sp["char"]) if sp.get("char") else None
        dia, w, rim = sp["tyre"]
        self.tr, self.tw, self.rr = dia / 2, w, rim / 2
        self.zc = self.tr - 0.006                  # contact patch flattened 6 mm (R1.2)
        self.R = self.tr + 0.045                   # arch radius = tyre radius + 45 mm (R1.2)
        self.dws = [sp["foh"], sp["foh"] + sp["wb"]]
        # round 2 (review SHOULD 5, R1.2 "the face sits inside the arch lip"): the tyre's outer face 22 mm inside the body side.
        # The visual track is a little narrower than the catalogue track (kei 1.268 vs 1.305); DECISIONS-worthy, noted in vehicles_U1.md.
        self.track = min(sp["track"], sp["W"] - 2 * 0.022 - self.tw - 0.008)
        self.arch_ds = [d for d in self.dws if d < self.Lb]
        self._ol = {}

    # ---------------------------------------------------------------- frame helpers
    def Y(self, d):
        """Station d (from the front, profile numbers of R1.3) -> Blender y. The overhangs are compressed by the bumper
        thickness so that the overall length over the bumpers is the real L (R1.1); the wheelbase stays exact."""
        f, r0, L, b = self.sp["foh"], self.sp["foh"] + self.sp["wb"], self.L, 0.03
        if d < f:
            d = b + d * (f - b) / f
        elif d > r0:
            d = r0 + (d - r0) * (L - b - r0) / (L - r0)
        return -L / 2 + d

    def hw(self, d, low=0.0):
        """Half width in plan with rounded corners (radius r_front / r_rear). low = 0..1 blends to the bumper-zone radii r_low
        (round 3, review U1_2 Vehicles SHOULD 1: the bumper rows get about half the corner radius, so the bumper corners are
        squarer than the upper body and the lower body no longer reads as one large-radius roll)."""
        e_f, e_r = d, self.Lb - d
        h = self.hw0
        rl = self.sp.get("r_low")
        for i, (e, r) in enumerate(((e_f, self.sp["r_front"]), (e_r, self.sp["r_rear"]))):
            if rl and low > 0:
                r = r + (rl[i] - r) * low
            if e < r:
                h = min(h, self.hw0 - r + math.sqrt(max(0.0, r * r - (r - e) ** 2)))
        return h

    def low_t(self, z, end):
        """Blend 1 (bumper-zone radius) at and below the bumper top, 0 (upper radius) 0.25 m above it."""
        if not self.sp.get("r_low"):
            return 0.0
        rr = self.sp.get("rear") if end == "r" else self.sp["front"]
        b1 = (rr or self.sp["front"])["bumper"][1] + 0.02
        return 1.0 - smooth01((z - b1) / 0.25)

    def zsb(self, d):
        z = self.bot(d)
        for dw in self.arch_ds:
            off = d - dw
            if abs(off) <= self.R + 1e-9:
                z = max(z, self.zc + math.sqrt(max(0.0, self.R ** 2 - off ** 2)))
        return z

    def dshift(self, d, z):
        """Rake of the nose (upper front face leans back), fading out over rake_D."""
        sp = self.sp
        if sp["rake"] <= 0 or d >= sp["rake_D"]:
            return d
        t0 = self.top(0.0)
        f = smooth01((z - sp["rake_z0"]) / max(0.05, t0 - sp["rake_z0"]))
        return d + sp["rake"] * f * (1 - d / sp["rake_D"])

    def ring(self, d):
        """Half section (+x side) bottom to top as [(name, x, z)] plus the centre top (R1.3 belt, tumblehome; R1.2 arches)."""
        sp = self.sp
        hw = self.hw(d)
        zsb = self.zsb(d)
        belt = self.belt(d)
        tum = self.tum(d)
        zA = sp["zfl"]
        zsb = max(zsb, zA + 0.03)
        zD = zsb + 0.06
        zE = max(zD + 0.03, sp["zmid"])
        zF = max(zE + 0.03, belt - 0.05)
        zG = max(zF + 0.012, belt)
        zH = zG + 0.014
        cr = sp["crown"]
        T = max(self.top(d), zH + 0.03 + cr)          # roof centre = top profile (overall height H, R1.1); edges crown lower
        Te = T - cr
        rail = min(0.07, (Te - zH) * 0.15)
        xi = hw - tum
        xk = xi - 0.16
        xl = min(hw - 0.24, self.track / 2 - self.tw / 2 - 0.085)   # arch liner wall clear of the (steered) tyre's inner side
        if not sp.get("char"):
            pts = [("A", xl, zA), ("B", xl, zsb), ("C", hw - 0.035, zsb), ("C2", hw - 0.008, zsb + 0.022),
                   ("D", hw, zD), ("E", hw + 0.006, zE), ("F", hw + 0.002, zF), ("G", hw - 0.012, zG), ("H", hw - 0.026, zH),
                   ("I", xi, Te - rail), ("J", xi - 0.035, Te - rail * 0.25), ("K", xk, Te), ("K2", xk * 0.5, T - cr * 0.25)]
            return pts, (0.0, T)
        # round 3 (review U1_2 Vehicles SHOULD 1, minivan / hatch): squarer bumper-zone corners in plan (r_low), a flat lower
        # panel (no 6 mm barrel at E) and a ledge character line: a 45 deg, 8 mm downward-facing step (X1 -> X2) whose two
        # edges are sharp (> 38 deg), so it reads as a crisp line with a shadow under it; it fades out at the lamps and where
        # the arches leave no room (over the arch lips).
        end = "f" if d < self.Lb / 2 else "r"
        hz = lambda z: self.hw(d, self.low_t(z, end))  # noqa: E731
        hL = hz(zsb)
        lo, hi = zE + 0.012, zF - 0.012
        want = self.char(d)
        zc = min(max(want, lo + 0.009), hi)
        e = min(d, self.Lb - d)
        fade = (1.0 - min(1.0, abs(zc - want) / 0.04)) * smooth01((e - 0.12) / 0.35) * smooth01((hi - lo - 0.009) / 0.03)
        if hi - lo < 0.009:
            z1_, z2_ = lo + (hi - lo) * 0.4, lo + (hi - lo) * 0.6
        else:
            z1_, z2_ = zc - 0.009 * max(fade, 0.3), zc
        k = 0.010 * fade
        pts = [("A", xl, zA), ("B", xl, zsb), ("C", hL - 0.035, zsb), ("C2", hL - 0.008, zsb + 0.022),
               ("D", hz(zD), zD), ("E", hz(zE) + 0.001, zE), ("X1", hz(z1_) + 0.002, z1_), ("X2", hz(z2_) + 0.002 + k, z2_),
               ("F", hz(zF) + 0.001, zF), ("G", hw - 0.012, zG), ("H", hw - 0.026, zH),
               ("I", xi, Te - rail), ("J", xi - 0.035, Te - rail * 0.25), ("K", xk, Te), ("K2", xk * 0.5, T - cr * 0.25)]
        return pts, (0.0, T)

    def surf_x(self, d, z):
        pts, _ = self.ring(d)
        prof = [(x, zz) for n, x, zz in pts if n not in ("A", "B")]
        if z <= prof[0][1]:
            return prof[0][0]
        for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
            if z0 <= z <= z1 and z1 > z0:
                return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
        return prof[-1][0]

    def P(self, d, x, z):
        return Vector((x, self.Y(self.dshift(d, z)), z))

    # ---------------------------------------------------------------- stations
    def stations(self):
        sp = self.sp
        Lb = self.Lb
        if self.lod:
            return self.stations_lod1()
        keys = {0.0, Lb}
        for e in (0.004, 0.015, 0.035, 0.065, 0.10, 0.15, 0.21, 0.28, 0.36):
            if e < sp["r_front"] * 1.3 or e < sp["rake_D"]:
                keys.add(e)
            if e < sp["r_rear"] * 1.3:
                keys.add(Lb - e)
        for dw in self.arch_ds:
            # round 3: 11 arch stations (18 deg, 5 mm chord sag on a 0.37 m arch) instead of 15: pays for the character line
            for i in range(11):
                keys.add(dw - self.R * math.cos(math.pi * i / 10))
            keys.add(dw - self.R - 0.004)
            keys.add(dw + self.R + 0.004)
        for a, b in [sp["ws"], sp["rg"]] + [(w[0], w[1]) for w in sp["windows"]] + sp["black"] + sp["doors"]:
            keys.add(a)
            keys.add(b)
        for p in sp["top"] + sp["belt"]:
            keys.add(p[0])
        ks = sorted(k for k in keys if 0 <= k <= Lb)
        out = []
        for k in ks:
            if out and k - out[-1] < 0.003:
                continue
            out.append(k)
        if Lb - out[-1] > 1e-9:
            out.append(Lb)
        res = [out[0]]
        for k in out[1:]:
            prev = res[-1]
            gap = k - prev
            n = int(math.ceil(gap / 0.21))
            for i in range(1, n):
                res.append(prev + gap * i / n)
            res.append(k)
        return res

    def stations_lod1(self):
        """LOD1: only the stations that carry the silhouette and the glass borders (about 45 instead of 70+)."""
        sp, Lb = self.sp, self.Lb
        keys = {0.0, Lb}
        for e in (0.03, 0.10, 0.22):
            if e < sp["r_front"] * 1.3 or e < sp["rake_D"]:
                keys.add(e)
            if e < sp["r_rear"] * 1.3:
                keys.add(Lb - e)
        for dw in self.arch_ds:
            for i in range(7):
                keys.add(dw - self.R * math.cos(math.pi * i / 6))
            keys.add(dw - self.R - 0.004)
            keys.add(dw + self.R + 0.004)
        for a, b in [sp["ws"], sp["rg"]] + [(w[0], w[1]) for w in sp["windows"]] + sp["black"]:
            keys.add(a)
            keys.add(b)
        for p in sp["top"]:
            keys.add(p[0])
        out = []
        for k in sorted(k for k in keys if 0 <= k <= Lb):
            if out and k - out[-1] < 0.02 and k != Lb:
                continue
            out.append(k)
        if out[-1] != Lb:
            out[-1] = Lb
        res = [out[0]]
        for k in out[1:]:
            prev = res[-1]
            n = int(math.ceil((k - prev) / 0.5))
            for i in range(1, n):
                res.append(prev + (k - prev) * i / n)
            res.append(k)
        return res

    def gl(self, mat):
        """Glass material for this LOD (LOD1: one opaque dark glass)."""
        return GLASS_LOD if self.lod and mat in (GLASS, PRIV) else mat

    # ---------------------------------------------------------------- body loft + regions
    def body(self):
        sp, m = self.sp, self.m
        bm = m.bm
        st = self.stations()
        self.st = st
        names = None
        rings = []
        for d in st:
            half, top = self.ring(d)
            if self.lod:
                half = [h for h in half if h[0] in ("A", "B", "C", "D", "F", "G", "I", "K", "K2")]
            if names is None:
                names = ["C0"] + [n for n, _, _ in reversed(half)] + [n for n, _, _ in half]
                sides = [0] + [1] * len(half) + [-1] * len(half)
            pts = [self.P(d, top[0], top[1])]
            pts += [self.P(d, x, z) for n, x, z in reversed(half)]
            pts += [self.P(d, -x, z) for n, x, z in half]
            rings.append([bm.verts.new(p) for p in pts])
        N = len(names)
        upper = {("C0", "K2"): "roof", ("K2", "K"): "roof", ("K", "J"): "edge", ("J", "I"): "rail", ("I", "H"): "glass",
                 ("H", "G"): "shoulder", ("G", "F"): "side", ("F", "E"): "side", ("E", "D"): "side", ("D", "C2"): "sill",
                 ("F", "X2"): "side", ("X2", "X1"): "side", ("X1", "E"): "side",
                 ("C2", "C"): "sill", ("C", "B"): "liner", ("B", "A"): "liner", ("A", "A"): "floor",
                 # LOD1 ring (fewer points)
                 ("K", "I"): "edge", ("I", "G"): "glass", ("F", "D"): "side", ("D", "C"): "sill"}
        seg = []
        for j in range(N):
            a, b = names[j], names[(j + 1) % N]
            lab = upper.get((a, b)) or upper.get((b, a))
            side = sides[j] if sides[j] != 0 else sides[(j + 1) % N]
            if a == "A" and b == "A":
                side = 0
            seg.append((lab, side))
        faces = []
        for i in range(len(st) - 1):
            dm = (st[i] + st[i + 1]) / 2
            for j in range(N):
                jn = (j + 1) % N
                vs = [rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]]
                try:
                    f = bm.faces.new(vs)
                except ValueError:
                    continue
                faces.append((f, seg[j][0], seg[j][1], dm))
        def cap(rg):
            """End cap as horizontal strips between mirrored ring points: each strip lies exactly on the (raked) end face,
            an ngon would be non-planar under the rake and cut through the wrapped lamps and grilles."""
            h = (N - 1) // 2                      # points per side; i (+x) pairs with N - i (-x)
            out = [bm.faces.new([rg[0], rg[1], rg[N - 1]])]
            ic = names.index("C")
            for i in range(1, ic):
                out.append(bm.faces.new([rg[i], rg[i + 1], rg[N - i - 1], rg[N - i]]))
            out.append(bm.faces.new([rg[ic + k] for k in range(h - ic + 1)] + [rg[N - h + k] for k in range(h - ic + 1)]))
            return out
        caps0 = cap(rings[0])
        caps1 = cap(rings[-1])
        cap0, cap1 = caps0[0], caps1[0]
        allf = [f for f, *_ in faces] + caps0 + caps1
        bmesh.ops.recalc_face_normals(bm, faces=allf)
        mi = m.mi
        for f in allf:
            f.material_index = mi(BODY)
        # round 2: the end caps' lowest piece (side bottom down to the floor, under the bumpers) is under-body, not paint: it
        # showed as a white apron under every bumper
        caps0[-1].material_index = caps1[-1].material_index = mi(TRIM)
        # ---- classify faces (materials, regions)
        reg = {}

        def add(key, f):
            reg.setdefault(key, []).append(f)

        def inr(d, rngs):
            for r in rngs:
                if r[0] <= d < r[1]:
                    return r
            return None
        ws0, ws1 = sp["ws"]
        rg0, rg1 = sp["rg"]
        door_rows = ("rail", "glass", "shoulder", "side")
        for f, lab, side, dm in faces:
            mat = BODY
            if lab in ("floor", "liner"):
                mat = TRIM
            elif lab == "glass":
                if dm < ws0:
                    add("bonnet", f)
                elif rg0 <= dm < rg1 or dm >= rg1:
                    pass
                else:
                    w = inr(dm, sp["windows"])
                    if w:
                        mat = self.gl(w[2])
                        add(("win", sp["windows"].index(w), side), f)
                    elif inr(dm, sp["black"]):
                        mat = TRIM
            elif lab == "rail":
                if dm < ws0:
                    add("bonnet", f)
            elif lab in ("edge", "roof"):
                if dm < ws0:
                    add("bonnet", f)
                elif ws0 <= dm < ws1:
                    mat = self.gl(GLASS)
                    add("ws", f)
                elif rg0 <= dm < rg1 and lab == "roof":
                    mat = self.gl(PRIV if sp["windows"] and sp["windows"][-1][2] == PRIV else GLASS)
                    add("rg", f)
            if lab in door_rows:
                dr = inr(dm, sp["doors"])
                if dr:
                    add(("door", sp["doors"].index(dr), side), f)
            f.material_index = mi(mat)
        if ws0 <= 0.0:
            reg.pop("bonnet", None)
        self.cap_rear = cap1
        if self.lod:
            return                                 # LOD1: flush glass, no panel gaps
        # ---- panel gaps (10 mm dark grooves), glass set in (rubber ring), windscreen frit (R1.6 #4, #6)
        def inset(fs, th, dp, ring_mat):
            if not fs:
                return []
            r = bmesh.ops.inset_region(bm, faces=fs, thickness=th, depth=dp, use_even_offset=True, use_boundary=True)
            for f in r["faces"]:
                f.material_index = mi(ring_mat)
            return r["faces"]
        inset(reg.get("bonnet"), 0.005, -0.004, TRIM)
        for key in sorted((k for k in reg if isinstance(k, tuple) and k[0] == "door"), key=str):
            inset(reg[key], 0.005, -0.004, TRIM)
        for key in sorted((k for k in reg if isinstance(k, tuple) and k[0] == "win"), key=str):
            inset(reg[key], 0.016, -0.013, TRIM)
        inset(reg.get("ws"), 0.05, -0.012, TRIM)
        inset(reg.get("rg"), 0.035, -0.012, TRIM)
        self.cap_rear = cap1

    # ---------------------------------------------------------------- outline at a height (for wrapped parts)
    def outline(self, end, z):
        key = (end, round(z, 3))
        if key in self._ol:
            return self._ol[key]
        Lb = self.Lb
        dd = (lambda e: e) if end == "f" else (lambda e: Lb - e)
        pts = [(0.0, 0.0), (self.surf_x(dd(0.0), z), 0.0)]
        e = 0.004
        while e < min(1.4, Lb / 2):
            pts.append((self.surf_x(dd(e), z), e))
            e += 0.008 if e < 0.45 else 0.05
        s = [0.0]
        for i in range(1, len(pts)):
            s.append(s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        self._ol[key] = (pts, s)
        return pts, s

    def at(self, end, z, s, off=0.0):
        """Point on the body outline at height z, arc length s from the centre line (negative = -x side), pushed out by off.
        Returns (Vector point, Vector outward normal)."""
        pts, ss = self.outline(end, z)
        sg = -1.0 if s < 0 else 1.0
        s = abs(s)
        i = max(0, min(len(ss) - 2, bisect.bisect_right(ss, s) - 1))
        t = (s - ss[i]) / max(1e-9, ss[i + 1] - ss[i])
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
        e = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
        tx, te = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
        ln = math.hypot(tx, te) or 1.0
        nx, ne = te / ln, -tx / ln
        d = e if end == "f" else self.Lb - e
        nd = ne if end == "f" else -ne
        p = self.P(d, sg * x, z)
        n = Vector((sg * nx, nd, 0.0))
        return p + n * off, n

    def s_of_e(self, end, z, e_target):
        pts, ss = self.outline(end, z)
        for (x, e), s in zip(pts, ss):
            if e >= e_target:
                return s
        return ss[-1]

    def cap_half(self, end, z):
        return self.outline(end, z)[0][1][0]

    def pad(self, end, s0, s1, z0, z1, off, mat, uv, ns=None, nz=1, sides=TRIM, base=-0.004, flip_u=False):
        """Raised panel wrapped on the outline: lens/plate face at `off` from the body, dark sides down into the body."""
        m = self.m
        if ns is None:
            ns = max(1, int(math.ceil(abs(s1 - s0) / (0.12 if self.lod else 0.04))))
        nz = max(nz, int(math.ceil(abs(z1 - z0) / (0.15 if self.lod else 0.05))))   # follow the curved (raked) nose
        u0, v0, u1, v1 = uv
        if flip_u:
            u0, u1 = u1, u0
        grid, gb = [], []
        for a in range(ns + 1):
            s = s0 + (s1 - s0) * a / ns
            col, colb = [], []
            for b in range(nz + 1):
                z = z0 + (z1 - z0) * b / nz
                p, n = self.at(end, z, s, off)
                q, _ = self.at(end, z, s, base)
                col.append((p, n))
                colb.append(q)
            grid.append(col)
            gb.append(colb)
        for a in range(ns):
            for b in range(nz):
                q = [grid[a][b][0], grid[a + 1][b][0], grid[a + 1][b + 1][0], grid[a][b + 1][0]]
                uvs = [(u0 + (u1 - u0) * a / ns, v0 + (v1 - v0) * b / nz), (u0 + (u1 - u0) * (a + 1) / ns, v0 + (v1 - v0) * b / nz),
                       (u0 + (u1 - u0) * (a + 1) / ns, v0 + (v1 - v0) * (b + 1) / nz), (u0 + (u1 - u0) * a / ns, v0 + (v1 - v0) * (b + 1) / nz)]
                m.poly(q, mat, uvs, out=grid[a][b][1])
        if sides:
            border = [(a, 0) for a in range(ns + 1)] + [(ns, b) for b in range(1, nz + 1)] + \
                     [(a, nz) for a in range(ns - 1, -1, -1)] + [(0, b) for b in range(nz - 1, -1, -1)]
            ctr = sum((grid[a][b][0] for a in range(ns + 1) for b in range(nz + 1)), Vector()) / ((ns + 1) * (nz + 1))
            for (a, b), (a2, b2) in zip(border, border[1:]):
                p0, p1 = grid[a][b][0], grid[a2][b2][0]
                q0, q1 = gb[a][b], gb[a2][b2]
                mid = (p0 + p1) / 2
                n = grid[a][b][1]
                outv = (mid - ctr) - n * (mid - ctr).dot(n)
                m.poly([q0, q1, p1, p0], sides, None, out=outv)

    def sweep(self, end, s0, s1, prof, mat, zmid=None, step=0.04, uv=None, caps=(True, True)):
        """Profile [(n, z)] swept along the outline from s0 to s1 (bumpers, bars); s0 / s1 may be lists (one end per profile
        point, round 2: the bumper end follows the wheel-arch circle). Open ends capped unless caps says no."""
        m = self.m
        K = len(prof)
        s0 = list(s0) if isinstance(s0, (list, tuple)) else [s0] * K
        s1 = list(s1) if isinstance(s1, (list, tuple)) else [s1] * K
        if self.lod:
            step = max(step, 0.12)
        # round 3: columns where the outline turns (every 16 deg, 30 at LOD1) and at most `max(0.3, 4 * step)` apart on the straight
        # middle, instead of every `step`: same corners, about 40 % fewer triangles on long bumpers (pays for the split bumper)
        zq = prof[len(prof) // 2][1] if zmid is None else zmid
        sa, sb = sum(s0) / K, sum(s1) / K
        ts = self.turn_ts(end, zq, sa, sb, 30.0 if self.lod else 16.0, max(0.3, 4 * step))
        rows = []
        for t in ts:
            row = []
            for k, (o, z) in enumerate(prof):
                row.append(self.at(end, z, s0[k] + (s1[k] - s0[k]) * t, o))
            rows.append(row)
        uvs = [uv] * 4 if uv else None
        for a in range(len(rows) - 1):
            for k in range(K - 1):
                q = [rows[a][k][0], rows[a + 1][k][0], rows[a + 1][k + 1][0], rows[a][k + 1][0]]
                # outward = profile normal in (n, z): (dz, -dn) mapped onto (plan normal, up)
                dn = prof[k + 1][0] - prof[k][0]
                dz = prof[k + 1][1] - prof[k][1]
                want = rows[a][k][1] * dz - Vector((0, 0, 1)) * dn
                m.poly(q, mat, uvs, out=want)
        for a, sgn, on in ((0, -1, caps[0]), (len(rows) - 1, 1, caps[1])):
            if not on:
                continue
            pts = [r[0] for r in rows[a]]
            b0, b1 = rows[min(a + 1, len(rows) - 1)], rows[max(a - 1, 0)]
            tang = sum(((p[0] - q[0]) for p, q in zip(b0, b1)), Vector()).normalized()
            m.poly(pts, mat, [uv] * len(pts) if uv else None, out=tang * sgn)

    def turn_ts(self, end, z, sa, sb, deg, dmax):
        """Fractions 0..1 of the arc sa..sb on the outline at height z: a break every `deg` of turning or `dmax` metres."""
        L = abs(sb - sa)
        M = max(2, int(math.ceil(L / 0.01)))
        lim = math.radians(deg)
        ts, acc, last, nprev = [0.0], 0.0, 0.0, None
        for i in range(M + 1):
            t = i / M
            _, n = self.at(end, z, sa + (sb - sa) * t)
            if nprev is not None:
                acc += math.acos(max(-1.0, min(1.0, n.dot(nprev))))
            nprev = n
            if i == M:
                break
            if acc >= lim or (t - last) * L >= dmax:
                ts.append(t)
                acc, last = 0.0, t
        if len(ts) > 1 and (1.0 - ts[-1]) * L < 0.015:
            ts.pop()
        ts.append(1.0)
        return ts

    # ---------------------------------------------------------------- shaped parts on the outline (round 2: recessed lamps)
    def shape_cols(self, sh, step=0.02):
        """Shape on the body outline: dict(s0, s1 (arc length from the centre line, s1 = outer end), zb=(inner, outer) bottom,
        zt=(inner, outer) top, r = corner radius in the (s, z) plane) -> columns [(s, zb, zt)]."""
        s0, s1, r = sh["s0"], sh["s1"], sh.get("r", 0.0)
        if self.lod:
            step = max(step, 0.06)
        n = max(2, int(math.ceil((s1 - s0) / step)))
        ss = [s0 + (s1 - s0) * i / n for i in range(n + 1)]
        if r > 0 and not self.lod:
            for t in (0.12, 0.35, 0.7):
                ss += [s0 + r * t, s1 - r * t]
            ss = sorted(set(round(x, 6) for x in ss if s0 <= x <= s1))
        out = []
        for sv in ss:
            t = (sv - s0) / max(1e-9, s1 - s0)
            zb = sh["zb"][0] + (sh["zb"][1] - sh["zb"][0]) * t
            zt = sh["zt"][0] + (sh["zt"][1] - sh["zt"][0]) * t
            de = min(sv - s0, s1 - sv)
            if r > 0 and de < r:
                k = r - math.sqrt(max(0.0, r * r - (r - de) ** 2))
                k = min(k, (zt - zb) / 2 - 0.003)
                zb, zt = zb + k, zt - k
            out.append((sv, zb, zt))
        return out

    @staticmethod
    def shrink(sh, g):
        return dict(s0=sh["s0"] + g, s1=sh["s1"] - g, zb=(sh["zb"][0] + g, sh["zb"][1] + g), zt=(sh["zt"][0] - g, sh["zt"][1] - g),
                    r=max(0.0, sh.get("r", 0.0) - g))

    def shape_grid(self, end, cols, sg, off, zstep=0.05):
        hmax = max(zt - zb for _, zb, zt in cols)
        nz = max(1, int(math.ceil(hmax / (0.15 if self.lod else zstep))))
        grid = []
        for (sv, zb, zt) in cols:
            col = []
            for b in range(nz + 1):
                z = zb + (zt - zb) * b / nz
                col.append(self.at(end, z, sg * sv, off))
            grid.append(col)
        return grid, nz

    @staticmethod
    def grid_border(na, nz):
        """Border of a (na+1) x (nz+1) grid as [((a, b), (a2, b2), (ai, bi))]: edge and an interior neighbour of its first point."""
        out = []
        for a in range(na):
            out.append(((a, 0), (a + 1, 0), (a, 1)))
        for b in range(nz):
            out.append(((na, b), (na, b + 1), (na - 1, b)))
        for a in range(na, 0, -1):
            out.append(((a, nz), (a - 1, nz), (a, nz - 1)))
        for b in range(nz, 0, -1):
            out.append(((0, b), (0, b - 1), (1, b)))
        return out

    def shape_uv(self, cols, uv, a, b, nz, zlo, zhi):
        u0, v0, u1, v1 = uv
        sv, zb, zt = cols[a]
        z = zb + (zt - zb) * b / nz
        tu = (sv - cols[0][0]) / max(1e-9, cols[-1][0] - cols[0][0])
        tv = (z - zlo) / max(1e-9, zhi - zlo)
        return (u0 + (u1 - u0) * tu, v0 + (v1 - v0) * tv)

    def shaped_pad(self, end, sh, sg, off, mat, uv, sides=TRIM, base=None, mb=None, step=0.03, zstep=0.05):
        """Lens / floor surface of shape sh at `off` from the body (negative = inside), textured u along s (inner -> outer, so the
        two sides come out mirrored), v over the shape height; dark side walls down to `base`."""
        m = mb or self.m
        cols = self.shape_cols(sh, step)
        grid, nz = self.shape_grid(end, cols, sg, off, zstep)
        zlo = min(zb for _, zb, _ in cols)
        zhi = max(zt for _, _, zt in cols)
        na = len(cols) - 1
        for a in range(na):
            for b in range(nz):
                q = [grid[a][b][0], grid[a + 1][b][0], grid[a + 1][b + 1][0], grid[a][b + 1][0]]
                uvs = [self.shape_uv(cols, uv, aa, bb, nz, zlo, zhi) for aa, bb in ((a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1))]
                m.poly(q, mat, uvs, out=grid[a][b][1])
        if sides and base is not None:
            gb, _ = self.shape_grid(end, cols, sg, base, zstep)
            for (a, b), (a2, b2), (ai, bi) in self.grid_border(na, nz):
                p0, p1 = grid[a][b][0], grid[a2][b2][0]
                outv = p0 - grid[ai][bi][0]
                m.poly([gb[a][b][0], gb[a2][b2][0], p1, p0], sides, None, out=outv)
        return cols, grid

    def cutter(self, cm, end, sh, sg, depth, floor_mat, floor_uv):
        """Closed prism of shape sh from 60 mm outside the body down to `depth` inside it (bmesh cm); its back face becomes the
        floor of the recess after the boolean (floor_mat / floor_uv), its walls the dark recess sides."""
        cols = self.shape_cols(sh, 0.045)
        F, nz = self.shape_grid(end, cols, sg, 0.06, 0.08)
        B, _ = self.shape_grid(end, cols, sg, -depth, 0.08)
        zlo = min(zb for _, zb, _ in cols)
        zhi = max(zt for _, _, zt in cols)
        na = len(cols) - 1
        blk = uvr("black", f=0.3)
        bu = [((blk[0] + blk[2]) / 2, (blk[1] + blk[3]) / 2)] * 4
        for a in range(na):
            for b in range(nz):
                ids = ((a, b), (a + 1, b), (a + 1, b + 1), (a, b + 1))
                cm.poly([F[i][j][0] for i, j in ids], TRIM, bu, out=F[a][b][1])
                cm.poly([B[i][j][0] for i, j in ids], floor_mat,
                        [self.shape_uv(cols, floor_uv, i, j, nz, zlo, zhi) for i, j in ids], out=-B[a][b][1])
        for (a, b), (a2, b2), (ai, bi) in self.grid_border(na, nz):
            outv = F[a][b][0] - F[ai][bi][0]
            cm.poly([B[a][b][0], B[a2][b2][0], F[a2][b2][0], F[a][b][0]], TRIM, bu, out=outv)

    def cut(self, specs):
        """Boolean difference of the body (the only geometry in the builder at this point) with the cutters in specs
        [(end, shape, sg, depth, floor_mat, floor_uv)]: real recesses for lamps, grille openings and the rear plate."""
        if not specs:
            return
        m = self.m
        cm = CarMB()
        for name in m.mats:
            cm.mi(name)
        for sp_ in specs:
            self.cutter(cm, *sp_)
        for name in cm.mats:
            m.mi(name)
        bmesh.ops.remove_doubles(cm.bm, verts=cm.bm.verts[:], dist=1e-6)
        mats = [bpy.data.materials.get("CUT_" + n) or bpy.data.materials.new("CUT_" + n) for n in m.mats]
        # the cutter's material indices must follow the body's slot order (material_mode INDEX)
        remap = [m.mats.index(n) for n in cm.mats]
        for f in cm.bm.faces:
            f.material_index = remap[f.material_index]
        obs = []
        for tag, bm_ in (("A", m.bm), ("B", cm.bm)):
            me = bpy.data.meshes.new("cut_" + tag)
            bm_.to_mesh(me)
            for mt in mats:
                me.materials.append(mt)
            ob = bpy.data.objects.new("cut_" + tag, me)
            bpy.context.scene.collection.objects.link(ob)
            obs.append(ob)
        mod = obs[0].modifiers.new("cut", "BOOLEAN")
        mod.operation, mod.solver, mod.object, mod.material_mode = "DIFFERENCE", "EXACT", obs[1], "INDEX"
        obs[1].hide_render = obs[1].hide_viewport = True
        dg = bpy.context.evaluated_depsgraph_get()
        res = bpy.data.meshes.new_from_object(obs[0].evaluated_get(dg))
        nb = bmesh.new()
        nb.from_mesh(res)
        cm.bm.free()
        m.bm.free()
        m.bm = nb
        m.uv = nb.loops.layers.uv.verify()
        for ob in obs:
            me = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
        bpy.data.meshes.remove(res)
        for mt in mats:
            bpy.data.materials.remove(mt)

    def projector(self, p, n, r, h):
        """Projector lamp unit inside a recessed headlamp (R1.3, R1.6 #9): chrome barrel, bright lens disc (atlas cell `proj`)."""
        m = self.m
        n = n.normalized()
        ref = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
        u = n.cross(ref).normalized()
        w = n.cross(u).normalized()
        segs = 12
        ring0 = [p + (u * math.cos(2 * math.pi * i / segs) + w * math.sin(2 * math.pi * i / segs)) * (r * 1.15) for i in range(segs)]
        ring1 = [q + n * h - (q - p) * 0.13 for q in ring0]
        chrome = uvr("chrome", f=0.3)
        cu = [((chrome[0] + chrome[2]) / 2, (chrome[1] + chrome[3]) / 2)] * 4
        for i in range(segs):
            j = (i + 1) % segs
            q = [ring0[i], ring0[j], ring1[j], ring1[i]]
            m.poly(q, DET, cu, out=(q[0] + q[1]) / 2 - p)
        u0, v0, u1, v1 = uvr("proj", CT.LAMPS)
        uvs = [(u0 + (u1 - u0) * (0.5 + 0.5 * math.cos(2 * math.pi * i / segs)),
                v0 + (v1 - v0) * (0.5 + 0.5 * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
        m.poly(ring1, HEAD, uvs, out=n)

    # ---------------------------------------------------------------- front / rear dressing
    def arch_e(self, end, z):
        """Distance (station units) from the car end to the wheel-arch opening at height z (9 = no arch at that end)."""
        if end == "f":
            base = self.dws[0]
        else:
            if self.dws[1] >= self.Lb:
                return 9.0
            base = self.Lb - self.dws[1]
        dz = z - self.zc
        return base - (math.sqrt(self.R ** 2 - dz * dz) if abs(dz) < self.R else 0.0)

    def bumper(self, end, z0, z1, mat_key, intake=None):
        """Swept bumper, 32 mm proud; its side end follows the wheel-arch circle 30 mm clear of it (round 2, review SHOULD 5).
        intake = (key, i0, i1, half width): a 28 mm deep opening in the bumper face (R1.6 #12) with a grille floor."""
        mat = BODY if mat_key == "body" else TRIM
        zm = (z0 + z1) / 2
        split = self.sp.get("split")
        if split:
            # round 3 (review U1_2 Vehicles SHOULD 1): a defined bumper block, 36 mm proud, flat face, crisp 6 mm chamfers top
            # and bottom (edges > 38 deg -> split normals) and a flat top ledge into the body; LOD1 keeps the block shape
            prof = [(0.0, z0), (0.026, z0 + 0.005), (0.034, z0 + 0.028), (0.036, zm), (0.034, z1 - 0.026), (0.030, z1 - 0.006),
                    (0.016, z1), (-0.004, z1)]
            if self.lod:
                prof = [(0.0, z0), (0.034, z0 + 0.01), (0.034, z1 - 0.01), (0.012, z1), (-0.004, z1)]
        elif self.lod:
            prof = [(-0.006, z0), (0.024, z0 + 0.03), (0.032, zm), (0.022, z1 - 0.01), (-0.006, z1)]
        else:
            prof = [(-0.006, z0), (0.012, z0 + 0.004), (0.026, z0 + 0.03), (0.032, zm), (0.03, z1 - 0.04), (0.02, z1 - 0.008),
                    (-0.006, z1)]

        def ends(pr):
            return [self.s_of_e(end, z, max(0.005, min(1.2, self.arch_e(end, z) - 0.03))) for o, z in pr]
        S1 = ends(prof)
        if intake and not self.lod:
            ik, i0, i1, iw = intake
            i0, i1 = max(i0, z0 + 0.035), min(i1, z1 - 0.045)
            iw = min(iw, min(S1) - 0.06)

            def o_at(z):
                for (oa, za), (ob, zb) in zip(prof, prof[1:]):
                    if za <= z <= zb:
                        return oa + (ob - oa) * (z - za) / max(1e-9, zb - za)
                return prof[-1][0]
            rec = [q for q in prof if q[1] < i0] + [(o_at(i0), i0), (0.004, i0), (0.004, i1), (o_at(i1), i1)] + \
                  [q for q in prof if q[1] > i1]
            self.sweep(end, [-x for x in S1], [-iw] * len(prof), prof, mat, zm, step=0.07)
            self.sweep(end, [iw] * len(prof), S1, prof, mat, zm, step=0.07)
            self.sweep(end, -iw, iw, rec, mat, zm, step=0.07, caps=(False, False))
            sh = dict(s0=-iw + 0.004, s1=iw - 0.004, zb=(i0 + 0.004, i0 + 0.004), zt=(i1 - 0.004, i1 - 0.004), r=0.0)
            self.shaped_pad(end, sh, 1, 0.0055, DET, uvr(ik), sides=None)
        else:
            self.sweep(end, [-x for x in S1], S1, prof, mat, zm, step=0.07)
        if split:
            # round 3: 6 mm dark shut line on the body along the bumper top (the bumper / body parting line), and its own lower
            # lip: a flat unpainted valance 75 mm tall, set 18 mm behind the bumper face (rear: reflectors in it)
            if not self.lod:
                sl = [(0.0015, z1 - 0.002), (0.0015, z1 + 0.006)]
                S3 = [x - 0.004 for x in ends(sl)]
                sl = [(0.0015, z1 - 0.002), (0.0015, z1 + 0.008)]
                self.sweep(end, [-x for x in S3], S3, sl, TRIM, zm, step=0.07, caps=(False, False))
            val = [(-0.006, z0 - 0.075), (0.010, z0 - 0.072), (0.016, z0 - 0.06), (0.018, z0 - 0.004), (-0.002, z0 + 0.004)]
            if self.lod:
                val = [(-0.006, z0 - 0.075), (0.016, z0 - 0.06), (0.016, z0)]
            S2 = [x - 0.035 for x in ends(val)]
            pu = uvr("plastic", f=0.3)
            self.sweep(end, [-x for x in S2], S2, val, DET, zm, step=0.08, uv=((pu[0] + pu[2]) / 2, (pu[1] + pu[3]) / 2))
            return 0.036
        if not self.lod:
            # black lower lip under the bumper
            lip = [(-0.006, z0 - 0.012), (0.018, z0 - 0.008), (0.022, z0 + 0.012)]
            S2 = [x - 0.01 for x in ends(lip)]
            self.sweep(end, [-x for x in S2], S2, lip, TRIM, zm, step=0.08)
        return 0.032

    def lamp_shape(self, end, lp):
        # h = height, or (inner, outer) heights (round 3, review U1_2 NIT V-N1: the tall wagon's lamp is slim inboard and grows
        # as it wraps round the corner, so it follows the corner instead of reading as a round "eye")
        h0, h1 = lp["h"] if isinstance(lp["h"], (tuple, list)) else (lp["h"], lp["h"])
        chl = self.cap_half(end, lp["zt"][0] - h0 / 2)
        zt = lp["zt"]
        return dict(s0=lp["s_in"], s1=chl + lp["wrap"], zt=zt, zb=(zt[0] - h0, zt[1] - h1), r=lp["r"])

    def cut_specs(self):
        """Recesses of this car (LOD0): headlamps 16 mm deep, grille opening, tail lamps 12 mm, rear plate recess 22 mm."""
        sp = self.sp
        out = []
        fr = sp["front"]
        lp = fr["lamp"]
        for sg in (1, -1):
            out.append(("f", self.lamp_shape("f", lp), sg, 0.016, TRIM, uvr("black")))
        if fr.get("grille"):
            gk, g0, g1, gw, gd, bars = fr["grille"]
            out.append(("f", dict(s0=-gw, s1=gw, zb=(g0, g0), zt=(g1, g1), r=0.02), 1, gd, DET, uvr(gk)))
        rr = sp.get("rear")
        if rr:
            key, z0, z1, s_in, wrap = rr["lamp"]
            chl = self.cap_half("r", (z0 + z1) / 2)
            sh = dict(s0=chl + s_in, s1=chl + wrap, zb=(z0, z0), zt=(z1, z1), r=0.03)
            for sg in (1, -1):
                out.append(("r", sh, sg, 0.012, TRIM, uvr("black")))
            pz = rr["plate_z"]
            out.append(("r", dict(s0=-0.205, s1=0.205, zb=(pz - 0.03, pz - 0.03), zt=(pz + 0.215, pz + 0.215), r=0.025), 1, 0.022,
                        TRIM, uvr("black")))
        return out

    def front(self):
        sp, fr = self.sp, self.sp["front"]
        b0, b1, bm = fr["bumper"]
        boff = self.bumper("f", b0, b1, bm, fr.get("intake"))
        ch = self.cap_half("f", (b0 + b1) / 2)
        # headlamps (round 2, review MUST 3; R1.3 glass and light units, R1.6 #9): the lens sits 12 mm inside the body in a
        # 16 mm deep recess whose top follows the bonnet edge and wraps round the corner; a 7 mm dark gap all round instead of a
        # proud black frame; a projector unit inside. LOD1: a flush textured lens.
        lp = fr["lamp"]
        luv = uvr(lp["key"], CT.LAMPS)
        for sg in (1, -1):
            sh = self.lamp_shape("f", lp)
            if self.lod:
                self.shaped_pad("f", sh, sg, 0.003, HEAD, luv, sides=None)
                continue
            lens = self.shrink(sh, 0.007)
            cols, grid = self.shaped_pad("f", lens, sg, -0.012, HEAD, luv, sides=TRIM, base=-0.02)
            if lp["key"] != "head_round":
                # projector at the painted cup (36 % from the inner end of the lens texture; round 3: `proj` = (position, max
                # radius) per lamp, the tall wagon's is smaller and sits in a chrome reflector, not on a dark disc)
                pu, pr = lp.get("proj", (0.36, 0.03))
                a = min(range(len(cols)), key=lambda i: abs(cols[i][0] - (cols[0][0] + pu * (cols[-1][0] - cols[0][0]))))
                sv, zb, zt = cols[a]
                p, n = self.at("f", (zb + zt) / 2, sg * sv, -0.012)
                self.projector(p, n, min(pr, (zt - zb) * 0.3), 0.006)
        if fr.get("grille"):
            gk, g0, g1, gw, gd, bars = fr["grille"]
            if self.lod:
                self.shaped_pad("f", dict(s0=-gw, s1=gw, zb=(g0, g0), zt=(g1, g1), r=0.0), 1, 0.003, DET, uvr(gk), sides=None)
            elif bars:
                # minivan: chrome bars inside the recessed opening (review SHOULD 6), not a proud cage
                ch_uv = uvr("chrome", f=0.3)
                cu = ((ch_uv[0] + ch_uv[2]) / 2, (ch_uv[1] + ch_uv[3]) / 2)
                for i in range(bars):
                    zc = g0 + (g1 - g0) * (i + 0.6) / (bars + 0.2)
                    prof = [(-gd + 0.006, zc - 0.012), (-0.008, zc - 0.009), (-0.006, zc + 0.009), (-gd + 0.006, zc + 0.012),
                            (-gd + 0.006, zc - 0.012)]
                    self.sweep("f", -gw + 0.002, gw - 0.002, prof, DET, zc, step=0.05, uv=cu, caps=(False, False))
        if fr.get("intake") and self.lod:
            ik, i0, i1, iw = fr["intake"]
            self.shaped_pad("f", dict(s0=-iw, s1=iw, zb=(i0 + 0.02, i0 + 0.02), zt=(i1, i1), r=0.0), 1, boff + 0.002, DET, uvr(ik),
                            sides=None)
        # amber indicators / fog lamps at the bumper corners (outboard of the lower grille)
        zi = b0 + (b1 - b0) * 0.55
        iw = fr["intake"][3] if fr.get("intake") else 0.0
        ilo, ihi = (fr["intake"][1], fr["intake"][2]) if fr.get("intake") else (0, 0)
        a = ch - 0.18
        if ilo - 0.05 < zi < ihi + 0.01:
            a = max(a, iw + 0.03)
        for sg in (1, -1):
            lo, hi = (a, a + 0.12) if sg > 0 else (-a - 0.12, -a)
            self.pad("f", lo, hi, zi, zi + 0.045, boff + 0.004, DET, uvr("amber"), nz=1, sides=None if self.lod else TRIM)
        # front plate (R1.5: 330 x 165 mm, kei yellow / white), on the bumper; over a lower grille it gets a black plinth
        over = fr.get("intake") and fr["plate_z"] < fr["intake"][2]
        self.plate("f", fr["plate_z"], boff + 0.006, base=0.0 if over else None)

    def plate_cell(self):
        """Atlas cell of this car's number plate (textures/streets_cars_textures.py PLATES)."""
        return "plate_" + self.o.get("plate", "kei_0" if self.sp["kei"] else "white_0")

    @staticmethod
    def rear_plate_uv(uv):
        """The rear plate sits one texture width to the right (the texture repeats): the lit-lamp material lights only faces with u > 1
        (IwPaint.shader IW_LAMP), so the plate lamp needs no material of its own (FR-333)."""
        return (uv[0] + 1.0, uv[1], uv[2] + 1.0, uv[3])

    def plate(self, end, z0, off, base=None):
        key = self.plate_cell()
        puv = uvr(key, f=0.01)
        if end == "r":
            puv = self.rear_plate_uv(puv)
        # seen from behind +s runs to the viewer's left: flip u at the rear or the plate reads mirrored (round 2 fix)
        if self.lod:
            self.pad(end, -0.165, 0.165, z0, z0 + 0.165, off + 0.002, DET, puv, ns=2, nz=1, sides=None,
                     flip_u=(end == "r"))
            return
        self.pad(end, -0.165, 0.165, z0, z0 + 0.165, off + 0.004, DET, puv, ns=4, nz=1, base=off - 0.004,
                 flip_u=(end == "r"))
        self.pad(end, -0.175, 0.175, z0 - 0.01, z0 + 0.175, off, TRIM, uvr("black"), ns=4, nz=1,
                 base=(off - 0.01) if base is None else base)

    def rear(self):
        sp, rr = self.sp, self.sp["rear"]
        if rr is None:
            return
        b0, b1, bm = rr["bumper"]
        boff = self.bumper("r", b0, b1, bm)
        key, z0, z1, s_in, wrap = rr["lamp"]
        chl = self.cap_half("r", (z0 + z1) / 2)
        a0 = chl + s_in
        a1 = chl + wrap
        sh = dict(s0=a0, s1=a1, zb=(z0, z0), zt=(z1, z1), r=0.03)
        luv = uvr(key, CT.LAMPS)
        for sg in (1, -1):
            if self.lod:
                self.shaped_pad("r", sh, sg, 0.003, TAIL, luv, sides=None)
            else:
                # round 2: tail lamp lens 5 mm inside a 12 mm recess with a 6 mm dark gap (was a pad 10 mm proud)
                self.shaped_pad("r", self.shrink(sh, 0.006), sg, -0.005, TAIL, luv, sides=TRIM, base=-0.014, zstep=0.12)
        pz = rr["plate_z"]
        if self.lod:
            self.plate("r", pz, 0.0)
            if rr.get("spoiler"):
                self.spoiler()
            return
        # rear plate inside a 22 mm recess of the tailgate (cut in cut_specs), plate lamp in its top, garnish strip (R1.3, R1.5)
        self.plate("r", pz, -0.016)
        self.pad("r", -0.06, 0.06, pz + 0.19, pz + 0.205, -0.02, DET, uvr("clear"), ns=2, nz=1, sides=None)
        gw = min(0.32, a0 - 0.035)
        self.pad("r", -gw, gw, pz + 0.235, pz + 0.27, 0.006, DET, uvr("chrome"), ns=6, nz=1)
        # the plate seal cap (封印, R1.5) on the rear plate's left bolt (seen from behind)
        p, n = self.at("r", pz + 0.15, 0.105, -0.004)
        self.m.cyl(p - n * 0.006, p + n * 0.006, 0.014, 8, DET, cap1=True)
        # reflectors low in the bumper corners (round 3, split bumpers: in the valance under the bumper, review U1_2 SHOULD 1)
        split = sp.get("split")
        ch = self.cap_half("r", (b0 + b1) / 2)
        zr, roff = b0 + (b1 - b0) * 0.45, boff + 0.004
        if split:
            zr, roff = b0 - 0.056, 0.021
        for sg in (1, -1):
            a = ch - (0.20 if split else 0.16)
            self.pad("r", a if sg > 0 else -a - 0.1, a + 0.1 if sg > 0 else -a, zr, zr + 0.035, roff, DET, uvr("reflector"), nz=1)
        # tailgate shut lines (dark 8 mm strips) just inside the lamps, from the bumper to the glass (split bumpers: the tailgate
        # meets the bumper's own shut line, so no second horizontal line)
        zt = self.top(self.Lb) - 0.02
        for sg in (1, -1):
            s_ = sg * (a0 - 0.012)
            self.pad("r", s_ - 0.004, s_ + 0.004, b1 + (0.002 if split else 0.005), zt, 0.0015, TRIM, uvr("black"), ns=1, nz=2,
                     sides=None)
        if not split:
            self.pad("r", -(a0 - 0.012), a0 - 0.012, b1 + 0.008, b1 + 0.016, 0.0015, TRIM, uvr("black"), ns=6, nz=1, sides=None)
        # exhaust tip under the left (+x) of the rear bumper (R1.6 #16)
        y = self.Y(self.Lb) + 0.02
        ez = b0 - (0.105 if split else 0.03)          # split bumpers: under the valance
        self.m.cyl((0.42, y - 0.22, ez + 0.01), (0.42, y + 0.02, ez), 0.028, 8, DET, cap1=False, cap0=False)
        self.m.disc((0.42, y + 0.021, ez), (0, 1, 0), 0.022, 8, TRIM)
        if rr.get("spoiler"):
            self.spoiler()

    def spoiler(self):
        """Roof spoiler over the rear glass with the third brake light (R1.3)."""
        sp = self.sp
        rg0 = sp["rg"][0]
        zt = self.top(rg0)
        hw = self.hw(rg0) - self.tum(rg0) - 0.04
        y = self.Y(rg0)
        dpt = 0.12
        yend = min(self.Y(self.Lb) + 0.01, y + 0.10)
        dpt = yend - y + 0.03
        c = Vector((0, yend - dpt / 2, zt - 0.012))
        self.m.rbox(c, (2 * hw, dpt, 0.04), 0.015, BODY, R=Matrix.Rotation(math.radians(-6), 3, "X"))
        self.m.panel((0, yend + 0.002, zt - 0.022), (-1, 0, 0), (0, 0, 1), 0.36, 0.014, TAIL, uv=uvr("brake3", CT.LAMPS))

    # ---------------------------------------------------------------- side dressing
    def sides(self):
        sp, m = self.sp, self.m
        doors = sp["doors"]
        belt = self.belt
        for sg in (1, -1):
            # door handles: proud pull with a dark cup behind (R1.6 #8)
            for i, (d0, d1) in enumerate(doors if not self.lod else []):
                sliding = sp.get("sliding") and i == 1
                dh = (d0 + 0.10) if sliding else (d1 - 0.16)
                zh = belt(dh) - 0.09
                x = sg * self.surf_x(dh, zh)
                m.rbox((x + sg * 0.004, self.Y(dh), zh), (0.012, 0.19, 0.045), 0.006, TRIM)
                m.rbox((x + sg * 0.014, self.Y(dh), zh), (0.016, 0.17, 0.032), 0.007, BODY)
            # door mirror on the front door (R1.6 #7), folded on some cars
            d0 = doors[0][0]
            dm = d0 + 0.10
            zm = belt(dm) + 0.07
            x = sg * self.surf_x(dm, zm)
            folded = self.o.get("folded", False)
            m.rbox((x + sg * 0.03, self.Y(dm) + 0.02, zm - 0.01), (0.06, 0.06, 0.05), 0.012, TRIM)
            if folded:
                R = Matrix.Rotation(sg * math.radians(-70), 3, "Z")
                c = Vector((x + sg * 0.08, self.Y(dm) + 0.10, zm + 0.02))
            else:
                R = Matrix.Rotation(sg * math.radians(-8), 3, "Z")
                c = Vector((x + sg * 0.15, self.Y(dm) + 0.03, zm + 0.03))
            m.rbox(c, (0.19, 0.10, 0.12), 0.035, BODY, R=R, segs=2)
            if self.lod:
                continue
            m.rbox(c + R @ Vector((0, 0.051, 0)), (0.16, 0.004, 0.09), 0.002, TRIM, R=R)
            # sliding-door rail slot on the rear quarter (R1.3 doors)
            if sp.get("sliding"):
                a, b = sp["sliding"]
                zr = belt(b) - 0.03
                for d in (a + 0.02,):
                    x = sg * (self.surf_x((a + b) / 2, zr) + 0.002)
                    m.rbox((x, self.Y((a + b) / 2), zr), (0.012, b - a, 0.02), 0.004, TRIM)
            # dark side sill trim strip (rocker moulding) between the arches
            if len(self.arch_ds) == 2:
                a, b = self.dws[0] + self.R + 0.02, self.dws[1] - self.R - 0.02
                zs = self.bot((a + b) / 2) + 0.02
                x = sg * (self.surf_x((a + b) / 2, zs + 0.02))
                m.rbox((x + sg * 0.002, self.Y((a + b) / 2), zs + 0.02), (0.02, b - a, 0.05), 0.008, TRIM)
        if self.lod:
            return
        self.fuel_flap()
        # wipers parked on the cowl (R1.6 #10)
        ws0, ws1 = sp["ws"]
        dz = 0.06
        for xa, xb, t in ((-0.60, -0.08, 0.05), (0.02, 0.50, 0.085)):
            d = ws0 + (ws1 - ws0) * t
            z = self.top(d) + 0.006
            p0 = self.P(d, xa, z)
            p1 = self.P(d + 0.015, xb, self.top(d + 0.015) + 0.006)
            c = (p0 + p1) / 2
            dirv = (p1 - p0)
            Rz = Matrix.Rotation(math.atan2(dirv.y, dirv.x), 3, "Z")
            m.rbox(c, (dirv.length, 0.018, 0.016), 0.004, TRIM, R=Rz)
        # antenna fin at the roof rear (R1.6 #15)
        if self.k != "kei_truck":
            d = sp["rg"][0] - 0.12
            z = self.top(d)
            m.rbox((0, self.Y(d), z + 0.012), (0.045, 0.14, 0.04), 0.018, TRIM, R=Matrix.Rotation(math.radians(8), 3, "X"))

    def fuel_flap(self):
        """Round 3 (review U1_2 NIT V-N2): fuel flap outline on the car's left (+x) rear quarter above the rear arch: a 4 mm dark
        rounded-rectangle line on the body surface (170 x 115 mm, corner radius 22 mm), above the character line if there is one."""
        if self.k == "kei_truck":
            return
        sp = self.sp
        w, h, r, lw = 0.17, 0.115, 0.022, 0.002
        d0 = self.dws[1] + 0.05
        d0 = min(d0, self.Lb - sp["r_rear"] - 0.05 - w)
        d1 = d0 + w
        sl = sp.get("sliding")
        # under the sliding-door rail slot where the flap lies on the rail's run (minivan), as on the real cars
        z1 = self.belt((d0 + d1) / 2) - (0.075 if sl and d0 < sl[1] else 0.045)
        z0 = z1 - h
        cdz = []
        for (cd, cz, a0) in ((d1 - r, z0 + r, -90), (d1 - r, z1 - r, 0), (d0 + r, z1 - r, 90), (d0 + r, z0 + r, 180)):
            for k in range(5):
                a = math.radians(a0 + 90 * k / 4)
                cdz.append((cd, cz, math.cos(a), math.sin(a)))
        n = len(cdz)

        def pt(i, rad):
            cd, cz, ca, sa = cdz[i]
            d, z = cd + ca * rad, cz + sa * rad
            return self.P(d, self.surf_x(d, z) + 0.0012, z)
        for i in range(n):
            j = (i + 1) % n
            q = [pt(i, r + lw), pt(j, r + lw), pt(j, r - lw), pt(i, r - lw)]
            self.m.poly(q, TRIM, out=(1, 0, 0))

    def ladder_rack(self):
        """Round 3 (review U1_2 NIT V-N2): kei truck roof carrier / ladder rack (common on work trucks, R1.4): two 30 mm rails over
        the cab roof from the guard frame forward to the windscreen header, three cross bars, front stays on the roof, the guard
        frame posts carried up to the rails. Black (merged into the detail atlas)."""
        hw = self.hw0
        dA = self.Lb + 0.035
        yg = self.Y(dA) + 0.015
        zr = 1.845
        yf = self.Y(0.34)
        xr = hw - 0.05
        for sg in (1, -1):
            self.m.box((sg * xr, (yf + yg) / 2, zr), (0.03, yg - yf, 0.03), TRIM, bottom=True)
            self.m.box((sg * (hw - 0.03), yg, (1.70 + zr) / 2), (0.035, 0.035, zr - 1.70), TRIM, top=False)
            self.m.box((sg * (hw - 0.04), yg, zr), (0.05, 0.035, 0.03), TRIM, bottom=True)
            for d in (0.42, 0.95):
                self.m.box((sg * (xr - 0.01), self.Y(d), (1.72 + zr) / 2), (0.025, 0.03, zr - 1.72), TRIM, top=False)
        for y in (yf + 0.015, self.Y(0.95), yg - 0.03):
            self.m.box((0, y, zr + 0.002), (2 * xr - 0.02, 0.025, 0.025), TRIM, bottom=True)

    # ---------------------------------------------------------------- wheels (R1.2)
    def wheel(self, dw, sg, steer=0.0, style="hubcap"):
        m = self.m
        tr, tw, rr = self.tr, self.tw, self.rr
        cx = sg * (self.track / 2)
        cen = Vector((cx, self.Y(dw), self.zc))
        Rz = Matrix.Rotation(steer, 3, "Z")

        def frame(t, phi, rad):
            v = Vector((sg * t, rad * math.sin(phi), rad * math.cos(phi)))
            p = Rz @ v + cen
            if p.z < 0.0:
                p.z = 0.0                    # contact patch flattened on the ground
            return p
        segs = 24
        hw_ = tw / 2
        if self.lod:
            # LOD1 wheel: 12-sided tyre (sidewall, tread, sidewall) and one dished face disc with the wheel texture
            segs = 12
            tp = uvr("tyre_side", f=0.3)
            tuv = ((tp[0] + tp[2]) / 2, (tp[1] + tp[3]) / 2)
            prof = [(-hw_, rr + 0.03), (-hw_ + 0.012, tr - 0.004), (hw_ - 0.012, tr - 0.004), (hw_, rr + 0.03)]
            m.lathe(frame, prof, segs, DET, lambda k, i, n: tuv)
            cell = uvr(style if style in CT.DETAIL else "hubcap")
            face = [(hw_, rr + 0.03), (hw_ - 0.03, rr * 0.9), (hw_ - 0.02, 0.0)]

            def fuv(k, i, n):
                rn = min(1.0, face[k][1] / rr)
                a = 2 * math.pi * i / n
                u0, v0, u1, v1 = cell
                return (u0 + (u1 - u0) * (0.5 + 0.5 * rn * math.sin(a) * sg), v0 + (v1 - v0) * (0.5 + 0.5 * rn * math.cos(a)))
            m.lathe(frame, face, segs, DET, fuv)
            return
        prof = [(-hw_ + 0.016, rr + 0.012), (-hw_ - 0.002, rr + 0.045), (-hw_ + 0.004, tr - 0.028), (-hw_ + 0.022, tr - 0.002),
                (hw_ - 0.022, tr - 0.002), (hw_ - 0.004, tr - 0.028), (hw_ + 0.004, rr + 0.045), (hw_ - 0.006, rr + 0.010)]
        side_r, tread_r = uvr("tyre_side"), uvr("tyre_tread")

        def tyre_uv(k, i, n):
            if 2 <= k <= 5:
                u0, v0, u1, v1 = tread_r
                return (u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * (k - 2) / 3)
            u0, v0, u1, v1 = side_r
            kk = k if k < 2 else 7 - k
            return (u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * min(1, kk / 2))
        m.lathe(frame, prof, segs, DET, tyre_uv)
        # rim flange + dish, wheel face 20-30 mm inside the sidewall (R1.2)
        tf = hw_ - 0.006
        flange = [(tf, rr + 0.010), (tf - 0.004, rr - 0.004), (tf - 0.02, rr - 0.012)]
        m.lathe(frame, flange, segs, DET, lambda k, i, n: uvr("chrome")[:2])
        cell = uvr(style if style in CT.DETAIL else "hubcap")

        def face_uv_fn(prof_f):
            def f(k, i, n):
                rad = prof_f[k][1]
                a = 2 * math.pi * i / n
                u0, v0, u1, v1 = cell
                rn = rad / rr
                return (u0 + (u1 - u0) * (0.5 + 0.5 * rn * math.sin(a) * sg), v0 + (v1 - v0) * (0.5 + 0.5 * rn * math.cos(a)))
            return f
        if style == "alloy":
            # spoked alloy: dark barrel and brake disc behind, 6 spokes, hub (R1.2: spokes 10-30 mm deeper, dark disc behind)
            barrel = [(tf - 0.02, rr - 0.012), (-hw_ + 0.03, rr - 0.012)]
            m.lathe(frame, barrel, segs, DET, lambda k, i, n: uvr("metal_dark")[:2])
            disc = [(-0.01, 0.13), (-0.01, 0.035)]
            m.lathe(frame, disc, 16, DET, lambda k, i, n: uvr("brake_disc")[:2])
            m.lathe(frame, [(-hw_ + 0.03, rr - 0.012), (-hw_ + 0.03, 0.0)], segs, TRIM)
            hub = [(tf - 0.05, 0.075), (tf - 0.03, 0.07), (tf - 0.026, 0.04), (tf - 0.024, 0.0)]
            m.lathe(frame, hub, 12, DET, face_uv_fn(hub))
            nsp = 6
            for k in range(nsp):
                phi = 2 * math.pi * k / nsp + 0.3
                for (r0, r1, t0, t1, w0, w1) in ((0.065, rr - 0.012, tf - 0.028, tf - 0.04, 0.05, 0.034),):
                    pts = []
                    for rad, t, w in ((r0, t0, w0), (r1, t1, w1)):
                        for sgn in (-1, 1):
                            dphi = sgn * (w / 2) / rad
                            pts.append((t, phi + dphi, rad))
                    # spoke box: front face at t, back face 0.022 deeper
                    fr_ = [frame(t, ph, rad) for (t, ph, rad) in (pts[0], pts[1], pts[3], pts[2])]
                    bk_ = [frame(t - 0.022, ph, rad) for (t, ph, rad) in (pts[0], pts[1], pts[3], pts[2])]
                    axv = (frame(1, 0, 0) - frame(0, 0, 0)).normalized()
                    m.poly(fr_, DET, [uvr("alloy")[:2]] * 4, out=axv)
                    for a in range(4):
                        b = (a + 1) % 4
                        q = [bk_[a], bk_[b], fr_[b], fr_[a]]
                        mid = (fr_[a] + fr_[b]) / 2
                        cc = sum(fr_, Vector()) / 4
                        m.poly(q, DET, [uvr("alloy")[:2]] * 4, out=(mid - cc))
        elif style.startswith("steel"):
            face = [(tf - 0.02, rr - 0.012), (tf - 0.045, rr * 0.78), (tf - 0.04, rr * 0.6), (tf - 0.028, rr * 0.5),
                    (tf - 0.034, rr * 0.3), (tf - 0.02, rr * 0.17), (tf - 0.014, 0.0)]
            m.lathe(frame, face, segs, DET, face_uv_fn(face))
        else:   # hubcap: shallow dome
            face = [(tf - 0.02, rr - 0.012), (tf - 0.014, rr * 0.85), (tf - 0.008, rr * 0.55), (tf - 0.005, rr * 0.22), (tf - 0.004, 0.0)]
            m.lathe(frame, face, segs, DET, face_uv_fn(face))

    def wheels(self):
        style = self.o.get("wheel", self.sp["wheel"])
        steer = math.radians(self.o.get("steer", 0.0))
        for i, dw in enumerate(self.dws):
            for sg in (1, -1):
                self.wheel(dw, sg, steer if i == 0 else 0.0, style)

    # ---------------------------------------------------------------- interior (R1.6 #5)
    def interior(self):
        sp, m = self.sp, self.m
        if self.lod:
            return
        d_a, d_b = sp["dash"]
        rearmost = sp["rg"][0] - 0.05 if self.k != "kei_truck" else self.Lb - 0.05
        hwi = self.hw((d_a + rearmost) / 2) - 0.07
        zf = sp["zfl"] + 0.2
        # floor (faces up) and door cards (face inward), headliner (faces down)
        y0, y1 = self.Y(d_a), self.Y(rearmost)
        m.poly([(-hwi, y0, zf), (hwi, y0, zf), (hwi, y1, zf), (-hwi, y1, zf)], INT, out=(0, 0, 1))
        for sg in (1, -1):
            zb = min(self.belt(d) for d in (d_a, rearmost)) - 0.02
            x = sg * (hwi + 0.01)
            m.poly([(x, y0, zf), (x, y1, zf), (x, y1, zb), (x, y0, zb)], INT, out=(-sg, 0, 0))
        zr = min(self.top(d) for d in (sp["ws"][1], rearmost)) - 0.03
        m.poly([(-hwi, self.Y(sp["ws"][1]), zr), (hwi, self.Y(sp["ws"][1]), zr), (hwi, y1, zr), (-hwi, y1, zr)], INT, out=(0, 0, -1))
        # dashboard: slab under the windscreen, top a little below the belt, instrument hood on the right (RHD)
        bz = self.belt(d_b)
        prof = [(d_a, bz + 0.02), (d_a + 0.12, bz + 0.03), (d_b, bz - 0.04), (d_b, bz - 0.30), (d_a + 0.05, bz - 0.38)]
        hx = self.hw(d_b) - 0.06
        pts0 = [Vector((-hx, self.Y(d), z)) for d, z in prof]
        pts1 = [Vector((hx, self.Y(d), z)) for d, z in prof]
        cc = Vector((0, self.Y((d_a + d_b) / 2), bz - 0.15))
        for i in range(len(prof)):
            j = (i + 1) % len(prof)
            q = [pts0[i], pts0[j], pts1[j], pts1[i]]
            mid = sum(q, Vector()) / 4
            m.poly(q, INT, out=mid - cc)
        m.poly(pts1, INT, out=(1, 0, 0))
        m.poly(pts0, INT, out=(-1, 0, 0))
        wd, wz, tilt = sp["wheel_pos"]
        xw = -(self.hw(wd) - 0.40)     # steering wheel on the RIGHT (Blender -X is the car's right side)
        m.rbox((xw, self.Y(d_b - 0.04), bz + 0.02), (0.36, 0.10, 0.08), 0.03, INT)
        nrm = Vector((0, math.cos(tilt), math.sin(tilt))).normalized()
        u = Vector((1, 0, 0))
        v = nrm.cross(u).normalized()
        c = Vector((xw, self.Y(wd), wz))
        ring = [c + (u * math.cos(2 * math.pi * i / 16) + v * math.sin(2 * math.pi * i / 16)) * 0.185 for i in range(17)]
        m.tube(ring, 0.017, 6, TRIM)
        m.cyl(c, c - nrm * 0.25 + Vector((0, 0, -0.05)), 0.03, 6, TRIM)
        m.rbox(c - nrm * 0.01, (0.12, 0.05, 0.08), 0.02, TRIM, R=Matrix.Rotation(-(math.pi / 2 - tilt), 3, "X"))
        # seats with headrests: front pair, rear bench(es)
        sz = sp["seat_z"]
        for sg in (1, -1):
            self.seat(sg * 0.33, sp["seat_f"], sz, 0.48)
        for key in ("seat_r", "seat_r2"):
            if sp.get(key):
                # one bench per rear row (cushion + back across, two headrests); round 2: fewer triangles than two seats
                self.seat(0.0, sp[key], sz - 0.02, 1.2 if self.sp["W"] > 1.6 else 1.16, bench=True)

    def seat(self, x, d, zt, w, bench=False):
        m = self.m
        y = self.Y(d)
        m.rbox((x, y, zt - 0.07), (w, 0.5, 0.14), 0.05, INT)
        R = Matrix.Rotation(math.radians(-14), 3, "X")
        m.rbox((x, y + 0.27, zt + 0.28), (w, 0.13, 0.62), 0.05, INT, R=R)
        for hx in ((x - 0.32, x + 0.32) if bench else (x,)):
            m.rbox((hx, y + 0.33, zt + 0.70), (0.26 if not bench else 0.24, 0.11, 0.19), 0.04, INT)
            m.box((hx, y + 0.31, zt + 0.59), (0.012, 0.012, 0.06), INT)

    # ---------------------------------------------------------------- under-body (R1.6 #3)
    def underbody(self):
        m = self.m
        sp = self.sp
        if self.lod:
            return
        # rear axle beam and exhaust pipe, dark
        dr = self.dws[1]
        m.box((0, self.Y(dr), self.zc - 0.02), (self.track - self.tw - 0.08, 0.08, 0.08), TRIM, bottom=True)
        m.cyl((0.30, self.Y(self.dws[0] + 0.5), 0.16), (0.42, self.Y(min(self.L - 0.25, dr + 0.4)), 0.17), 0.03, 6, TRIM)

    # ---------------------------------------------------------------- kei truck: bed, guard frame, rear lights (R1.3 bed)
    def truck_bed(self):
        m, sp = self.m, self.sp
        L, hw = self.L, self.hw0
        dA, dB = self.Lb + 0.035, L
        yA, yB = self.Y(dA), self.Y(dB)
        zf = 0.65                                     # bed floor 0.65 m above ground (R1.3)
        # deck and its sub-frame
        m.box((0, (yA + yB) / 2, zf - 0.025), (2 * hw, yB - yA, 0.05), BODY, bottom=True)
        lod = self.lod
        for x in (-0.40, 0.40):
            m.box((x, (yA + yB) / 2, zf - 0.08), (0.06, yB - yA - 0.04, 0.06), TRIM, bottom=True)
        for d in (dA + 0.2, (dA + dB) / 2, dB - 0.15):
            m.box((0, self.Y(d), zf - 0.08), (2 * hw - 0.1, 0.05, 0.05), TRIM, bottom=True)
        # chassis rails from the cab to the rear
        for x in (-0.42, 0.42):
            m.box((x, self.Y((self.dws[0] + dB) / 2 - 0.1), 0.45), (0.05, dB - self.dws[0] - 0.3, 0.10), TRIM, bottom=True)
        # drop sides (アオリ, 0.29 high) with two pressed ribs, rear gate, front gate under the guard frame
        gh, gt = 0.29, 0.03
        for sg in (1, -1):
            x = sg * (hw - gt / 2)
            m.rbox((x, (yA + yB) / 2, zf + gh / 2), (gt, yB - yA - 0.01, gh), 0.006, BODY)
            for zz in (zf + 0.09, zf + 0.19) if not lod else ():
                m.rbox((x + sg * 0.012, (yA + yB) / 2, zz), (0.012, yB - yA - 0.1, 0.035), 0.005, BODY)
            for d in (dA + 0.02, dB - 0.02) if not lod else ():
                m.rbox((x + sg * 0.018, self.Y(d), zf + gh / 2), (0.02, 0.04, gh + 0.02), 0.006, TRIM)    # stake pockets / latches
            # mudguard behind the rear wheel and the tyre-house cover over it
            dw = self.dws[1]
            m.box((sg * (self.track / 2), self.Y(dw + self.tr + 0.06), 0.36), (self.tw + 0.04, 0.008, 0.34), TRIM,
                  mats={"front": TRIM, "back": TRIM, "top": TRIM})
            m.box((sg * (self.track / 2), self.Y(dw), zf - 0.065), (self.tw + 0.06, 2 * self.tr + 0.16, 0.012), TRIM, bottom=True)
        m.rbox((0, yB - gt / 2, zf + gh / 2), (2 * hw, gt, gh), 0.006, BODY)
        for zz in (zf + 0.09, zf + 0.19) if not lod else ():
            m.rbox((0, yB + 0.008, zz), (2 * hw - 0.1, 0.012, 0.035), 0.005, BODY)
        m.rbox((0, yA + gt / 2, zf + gh / 2), (2 * hw, gt, gh), 0.006, BODY)
        # guard frame (鳥居) behind the cab: posts, top bar, mid bars, vertical bars over the rear window
        yg = yA + 0.015
        ztop = 1.70
        for sg in (1, -1):
            m.box((sg * (hw - 0.03), yg, (zf + ztop) / 2), (0.04, 0.04, ztop - zf), BODY)
        m.box((0, yg, ztop), (2 * hw - 0.02, 0.05, 0.04), BODY)
        for zz in (zf + gh + 0.02, 1.18):
            m.box((0, yg, zz), (2 * hw - 0.06, 0.03, 0.03), BODY)
        for i in range(-5, 6) if not lod else ():
            m.box((i * 0.11, yg, (1.18 + ztop) / 2), (0.012, 0.012, ztop - 1.18), BODY)
        # rear lights on a bracket under the bed corners, rear bar, plate at the left (R1.5 kei truck plate at the left)
        yl = yB - 0.02
        for sg in (1, -1):
            m.box((sg * 0.56, yl - 0.05, 0.52), (0.26, 0.10, 0.14), TRIM, bottom=True)
            m.panel((sg * 0.56, yl + 0.002, 0.52), (-1, 0, 0), (0, 0, 1), 0.24, 0.12, TAIL, uv=uvr("tail_truck", CT.LAMPS))
        m.box((0, yl - 0.02, 0.36), (1.0, 0.05, 0.06), TRIM, bottom=True)
        m.box((0.28, yl - 0.02, 0.48), (0.36, 0.02, 0.2), TRIM, bottom=True)
        m.panel((0.28, yl + 0.0, 0.48), (-1, 0, 0), (0, 0, 1), 0.33, 0.165, DET, uv=self.rear_plate_uv(uvr(self.plate_cell(), f=0.01)))
        # cab back panel below the cab rear window and the fuel tank under the bed
        m.box((-0.45, self.Y(dA + 0.5), 0.42), (0.18, 0.5, 0.2), TRIM, bottom=True)

    # ---------------------------------------------------------------- build
    def build(self):
        self.body()
        if not self.lod:
            self.cut(self.cut_specs())
        self.front()
        self.rear()
        self.sides()
        self.wheels()
        self.interior()
        self.underbody()
        car_dress.dress(self, sys.modules[__name__])
        if self.k == "kei_truck":
            self.truck_bed()
            if self.o.get("rack"):
                self.ladder_rack()
        return self.m


# ------------------------------------------------------------------------------------------------ kit and layout hooks
# FBX name -> (body type, options). Variants: wheel style, mirrors folded on lock (R1.6 #7), front wheels turned (R1.2).
VARIANTS = {
    "Prop_KeiCar": ("kei_tall", {"shade": True, "plate": "kei_1"}),
    "Prop_KeiCar_T2": ("kei_tall", {"wheel": "alloy", "folded": True, "steer": 12.0, "plate": "kei_2"}),
    "Prop_KeiCar_B": ("kei_height", {"plate": "kei_3"}),
    "Prop_KeiCar_B2": ("kei_height", {"wheel": "alloy", "folded": True, "steer": -10.0, "plate": "kei_4"}),
    "Prop_KeiCar_Van": ("kei_van", {"plate": "kei_5"}),
    "Prop_KeiCar_Truck": ("kei_truck", {"steer": 8.0, "rack": True, "plate": "kei_2"}),
    "Prop_Minivan": ("minivan", {"folded": True, "shade": True, "plate": "white_1"}),
    "Prop_Minivan_2": ("minivan", {"wheel": "hubcap", "steer": -12.0, "plate": "white_2"}),
    "Prop_Car_Hatch": ("hatch", {"plate": "white_3"}),
    "Prop_Car_Hatch2": ("hatch", {"wheel": "alloy", "folded": True, "steer": 10.0, "plate": "white_4"}),
}


def wheel_winding(ob, car):
    """Round 2 (review MUST 1): ray test of face winding on every wheel of a built car object. The faces inside each wheel's
    cylinder are isolated; rays from outside (outer side: tyre sidewall, wheel face, spokes; inner sidewall band; radial on the
    tread) must hit a FRONT face first (Unity's Standard shader culls back faces). Returns the worst front-face fraction."""
    from mathutils.bvhtree import BVHTree
    me, mw = ob.data, ob.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    cents = [(sum((verts[k] for k in p.vertices), Vector()) / len(p.vertices), p) for p in me.polygons]
    worst = 1.0
    up = Vector((0, 0, 1))
    for i, dw in enumerate(car.dws):
        st = math.radians(car.o.get("steer", 0.0)) if i == 0 else 0.0
        for sg in (1, -1):
            ax = Vector((math.cos(st), math.sin(st), 0.0)) * sg
            cen = Vector((sg * car.track / 2, car.Y(dw), car.zc))
            vs, ps = [], []
            for c, p in cents:
                d = c - cen
                a = d.dot(ax)
                if abs(a) < car.tw / 2 + 0.03 and (d - ax * a).length < car.tr + 0.01:
                    ps.append(list(range(len(vs), len(vs) + len(p.vertices))))
                    vs += [verts[k] for k in p.vertices]
            t = BVHTree.FromPolygons(vs, ps)
            side = ax.cross(up).normalized()
            tests = []
            for k in range(10):
                r = car.tr * k / 10
                for ang in range(0, 360, 30):
                    off = side * (r * math.cos(math.radians(ang))) + up * (r * math.sin(math.radians(ang)))
                    tests.append((cen + off + ax * 0.5, -ax))
                    if car.rr + 0.03 < r < car.tr - 0.02:
                        tests.append((cen + off - ax * 0.5, ax))
            for ang in range(0, 360, 20):
                dv = side * math.cos(math.radians(ang)) + up * math.sin(math.radians(ang))
                for a in (-0.4, 0.0, 0.4):
                    tests.append((cen + dv * (car.tr + 0.3) + ax * (a * car.tw / 2), -dv))
            fr = bk = 0
            for o, d in tests:
                hit = t.ray_cast(o, d, 2.0)
                if hit[0] is None:
                    continue
                if hit[1].dot(d) < 0:
                    fr += 1
                else:
                    bk += 1
            worst = min(worst, fr / max(1, fr + bk))
    return worst


class CarKit:
    """Kit builder for one car FBX (streets_kit hook): to_objects(name) -> [<name>_LOD0, <name>_LOD1] (round 2, review SHOULD 7;
    R1.7 LOD1 2-3 k tris: no interior, opaque dark glass, coarse loft, simple wheels). Unity's importer makes the LODGroup from the
    suffixes. .collider = the body box for Prop_Colliders.json (body width + 0.05 m, mirrors ignored, review NIT 8)."""

    def __init__(self, name):
        self.kind, self.opts = VARIANTS[name]
        self.mats = []
        self.collider = None

    def to_objects(self, name):
        m0 = Car(self.kind, self.opts).build()
        o0 = m0.to_object(name + "_LOD0")
        c1 = Car(self.kind, self.opts, lod=1)
        m1 = c1.build()
        o1 = m1.to_object(name + "_LOD1")
        for ob, c in ((o0, Car(self.kind, self.opts)), (o1, c1)):
            w = wheel_winding(ob, c)
            if w < 0.95:
                raise SystemExit("%s: wheel faces wound inwards (front-face fraction %.3f < 0.95)" % (ob.name, w))
        self.wheel_check = w
        self.mats = list(dict.fromkeys(m0.mats + m1.mats))
        vs = [v.co for v in o0.data.vertices]
        y0, y1 = min(v.y for v in vs), max(v.y for v in vs)
        z1 = min(max(v.z for v in vs), 2.2)          # IwWorldConfig.PropColliderMaxHeight
        w = TYPES[self.kind]["W"] + 0.05
        r = lambda v: round(v, 4)  # noqa: E731
        # Unity kit-root frame (Blender (x, y, z) -> Unity (x, z, y)), like streets_kit.footprint_collider
        self.collider = {"center": [0.0, r(z1 / 2), r((y0 + y1) / 2)], "size": [r(w), r(z1), r(y1 - y0)]}
        return [o0, o1]

    def to_object(self, name):
        m0 = Car(self.kind, self.opts).build()
        ob = m0.to_object(name)
        self.mats = list(m0.mats)
        return ob


def car(name):
    kind, opts = VARIANTS[name]
    return Car(kind, opts).build()


def kit_defs():
    return {n: (lambda n=n: CarKit(n)) for n in VARIANTS}


def _h(s):
    h = 2166136261
    for ch in s.encode("utf-8"):
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


# Japanese body-colour weights for cars the layout gives no colour (R1.4 recommended mix; trucks/vans white-heavy)
KEI_MIX = [("white", 35), ("black", 20), ("silver", 10), ("grey", 5), ("cream", 8), ("pale_green", 6), ("pale_blue", 5),
           ("pink_beige", 5), ("dark_blue", 3), ("red", 3)]
WORK_MIX = [("white", 82), ("silver", 18)]
VAN_MIX = [("white", 45), ("black", 40), ("silver", 10), ("dark_blue", 5)]


def _pick(mix, h):
    t = h % sum(w for _, w in mix)
    for c, w in mix:
        if t < w:
            return c
        t -= w
    return mix[0][0]


# ------------------------------------------------------------------------------------------------ fit rule (round 2, review integration 1a)
# Minivan slots where the 4.72 m minivan hits a building, yard wall or gate post but the 3.95 m hatch clears (the reviewer's box test
# against the built b_* meshes); plus a general rule on the layout: a minivan whose body rectangle overlaps a building footprint
# rectangle while the hatch's does not becomes a hatch. Deterministic (layout only); positions may still be nudged by the layout owner.
FIT_HATCH = {"pr_minivan_007", "pr_minivan_008", "pr_minivan_009", "pr_minivan_010"}
_BLD = None


def _buildings():
    global _BLD
    if _BLD is None:
        import wlib
        _BLD = [((b["center"][0], b["center"][1]), (b["size"][0] / 2, b["size"][1] / 2), math.radians(180.0 - b["facing"]))
                for b in wlib.load_layout().get("buildings", []) if b.get("size")]
    return _BLD


def _rect_overlap(c1, h1, t1, c2, h2, t2):
    """Separating-axis test of two oriented rectangles (centre, half sizes along local x / y, rotation)."""
    ax = []
    for t in (t1, t2):
        ax += [(math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))]

    def proj(c, h, t, a):
        ux, uy = math.cos(t), math.sin(t)
        vx, vy = -uy, ux
        cc = c[0] * a[0] + c[1] * a[1]
        r = h[0] * abs(ux * a[0] + uy * a[1]) + h[1] * abs(vx * a[0] + vy * a[1])
        return cc - r, cc + r
    for a in ax:
        lo1, hi1 = proj(c1, h1, t1, a)
        lo2, hi2 = proj(c2, h2, t2, a)
        if hi1 <= lo2 or hi2 <= lo1:
            return False
    return True


def car_clashes(p, kind):
    """True when the body rectangle of TYPES[kind] at layout prop p overlaps a layout building footprint (5 cm margin)."""
    sp = TYPES[kind]
    c = (p["pos"][0], p["pos"][2])
    h = (sp["W"] / 2 + 0.05, sp["L"] / 2 + 0.05)
    t = math.radians(180.0 - p.get("facing", 0.0))
    return any(_rect_overlap(c, h, t, bc, bh, bt) for bc, bh, bt in _buildings()
               if (bc[0] - c[0]) ** 2 + (bc[1] - c[1]) ** 2 < (max(bh) * 1.5 + 4.0) ** 2)


def plan_instance(p):
    """Deterministic body type per layout car (by id hash + variant), colour kept from the layout (R1.4 weights if none).
    Prop_KeiCar: white cars become kei trucks (or vans) about 2 in 3, silver ones a kei van 1 in 3 (work vehicles are
    white or silver, R1.4); the rest are tall wagons (most common, ~65 %) or height wagons. Prop_Minivan: minivans, about 1 in 4 a compact hatch."""
    k = p["kit"]
    h = _h(p.get("id", "")) ^ (p.get("variant", 0) * 2654435761 & 0xFFFFFFFF)
    col = p.get("color")
    alt = (h >> 8) % 2 == 1
    if k == "Prop_KeiCar":
        if col == "white" and (h >> 4) % 3 != 2:
            fbx = "Prop_KeiCar_Truck" if (h >> 12) % 3 != 0 else "Prop_KeiCar_Van"
        elif col == "silver" and (h >> 4) % 3 == 0:
            fbx = "Prop_KeiCar_Van"
        elif (h >> 4) % 100 < 65:
            fbx = "Prop_KeiCar_T2" if alt else "Prop_KeiCar"
        else:
            fbx = "Prop_KeiCar_B2" if alt else "Prop_KeiCar_B"
        if not col:
            col = _pick(WORK_MIX if "Truck" in fbx or "Van" in fbx else KEI_MIX, h >> 16)
    else:
        fit = p.get("id") in FIT_HATCH or (car_clashes(p, "minivan") and not car_clashes(p, "hatch"))
        if fit or (h >> 4) % 4 == 0:
            fbx = "Prop_Car_Hatch2" if alt else "Prop_Car_Hatch"
        else:
            fbx = "Prop_Minivan_2" if alt else "Prop_Minivan"
        if not col:
            col = _pick(VAN_MIX, h >> 16)
    mats = {"IW_Car_Body": S.car_body_mat(col)} if col else {}
    return fbx, mats
