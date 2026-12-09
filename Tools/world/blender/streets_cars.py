"""streets_cars.py - parked cars (kit pieces Prop_KeiCar*, Prop_Minivan*, Prop_Car_*), owner: vehicles (asset upgrade U1, 2026-12-09).

Hooks used by streets_kit.py (keep their signatures):
  kit_defs()         -> {fbx_name: builder}; a builder returns an object with .to_object(name) -> one bpy mesh object and
                        .mats (list of IW_ material names used), like streets_lib.MB.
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

# ------------------------------------------------------------------------------------------------ materials (registry)
BODY, GLASS, PRIV, TRIM = "IW_Car_Body", "IW_Car_Glass", "IW_Car_GlassPrivacy", "IW_Car_Trim"
DET, HEAD, TAIL, INT = "IW_Car_Detail", "IW_Car_Headlamp", "IW_Car_TailLamp", "IW_Car_Interior"

# paint per layout colour name (R1.4 values where given; sRGB), smoothness, metallic. Names stay those of streets_lib.CAR_COLOURS.
PAINT = {"white": ((0.86, 0.86, 0.83), 0.75, 0.1), "silver": ((0.62, 0.63, 0.64), 0.7, 0.6),
         "black": ((0.04, 0.04, 0.045), 0.8, 0.2), "pale_green": ((0.66, 0.78, 0.68), 0.7, 0.1),
         "cream": ((0.84, 0.78, 0.63), 0.7, 0.1), "pale_blue": ((0.62, 0.73, 0.83), 0.7, 0.15),
         "dark_blue": ((0.09, 0.13, 0.27), 0.75, 0.35), "pink_beige": ((0.84, 0.71, 0.66), 0.7, 0.1),
         "red": ((0.55, 0.08, 0.08), 0.75, 0.2), "grey": ((0.38, 0.39, 0.4), 0.7, 0.4)}
S.reg("IW_Car_Body", PAINT["white"][0], smooth=PAINT["white"][1], metal=PAINT["white"][2])
for _k, (_c, _s, _m) in PAINT.items():
    S.reg(S.car_body_mat(_k), _c, smooth=_s, metal=_m)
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

SHARP = math.radians(38.0)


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
        r = min(r, min(size) * 0.45)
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
                # normal of the profile segment in (t, rad): (dr, -dt) rotated so it points to +rad for a tread, +t for a face
                want = radial.normalized() * (-dt) + ax.normalized() * dr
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
        return MB.to_object(self, name, collection, triangulate)


# ------------------------------------------------------------------------------------------------ body types (R1.1, R1.3)
G_, P_ = GLASS, PRIV
TYPES = {
    # Kei tall wagon, "super-height" (R1.1 N-BOX class: 3.395 x 1.475 x 1.79, wb 2.52, 155/65R14; R1.3 tall-wagon row)
    "kei_tall": dict(
        L=3.395, W=1.475, wb=2.52, foh=0.53, track=1.305, tyre=(0.557, 0.155, 0.356), zfl=0.15, crown=0.018,
        r_front=0.22, r_rear=0.12, rake=0.10, rake_z0=0.56, rake_D=0.36, zmid=0.55, kei=True, wheel="hubcap",
        top=[(0, 0.92), (0.03, 0.955), (0.10, 0.975), (0.35, 0.995), (0.62, 1.03), (1.0, 1.395), (1.30, 1.665),
             (1.40, 1.735), (1.55, 1.775), (2.5, 1.79), (3.30, 1.785), (3.335, 1.775), (3.395, 1.08)],
        belt=[(0, 0.88), (0.1, 0.93), (0.62, 0.985), (1.2, 1.0), (3.395, 1.02)],
        bot=[(0, 0.27), (0.06, 0.23), (0.2, 0.215), (3.2, 0.215), (3.33, 0.235), (3.395, 0.28)],
        tum=[(0, 0.03), (0.62, 0.05), (1.4, 0.075), (3.395, 0.07)],
        ws=(0.62, 1.42), rg=(3.335, 3.395),
        windows=[(0.72, 1.04, G_), (1.12, 1.88, G_), (2.00, 2.66, P_), (2.76, 3.10, P_)],
        black=[(1.04, 1.12), (1.86, 2.02), (2.64, 2.78)], doors=[(1.08, 1.95), (1.96, 2.70)], sliding=(2.70, 3.08),
        front=dict(bumper=(0.22, 0.56, "body"), lamp=("head_tall", 0.74, 0.905, 0.27, 0.13), grille=("grille_slat", 0.76, 0.88, 0.25),
                   intake=("grille_honey", 0.27, 0.35, 0.42), plate_z=0.37),
        rear=dict(bumper=(0.22, 0.52, "body"), lamp=("tail_vert", 0.56, 1.05, -0.13, 0.05), plate_z=0.66, spoiler=True),
        dash=(0.70, 1.12), seat_f=1.72, seat_r=2.58, seat_z=0.64, wheel_pos=(1.20, 1.02, 0.42),
    ),
    # Kei height wagon (R1.1 Wagon R class: 3.395 x 1.475 x 1.65, wb 2.46; R1.3 height-wagon row), 4 hinged doors, raked tailgate
    "kei_height": dict(
        L=3.395, W=1.475, wb=2.46, foh=0.55, track=1.295, tyre=(0.557, 0.155, 0.356), zfl=0.15, crown=0.02,
        r_front=0.25, r_rear=0.15, rake=0.08, rake_z0=0.55, rake_D=0.36, zmid=0.53, kei=True, wheel="hubcap",
        top=[(0, 0.86), (0.04, 0.895), (0.15, 0.915), (0.68, 0.955), (1.0, 1.20), (1.35, 1.485), (1.50, 1.58),
             (1.70, 1.635), (2.6, 1.65), (3.05, 1.64), (3.17, 1.615), (3.30, 1.33), (3.36, 1.10), (3.395, 1.04)],
        belt=[(0, 0.82), (0.1, 0.87), (0.68, 0.935), (1.3, 0.95), (3.395, 0.98)],
        bot=[(0, 0.28), (0.07, 0.23), (0.2, 0.215), (3.2, 0.215), (3.33, 0.235), (3.395, 0.28)],
        tum=[(0, 0.03), (0.68, 0.05), (1.5, 0.085), (3.395, 0.085)],
        ws=(0.68, 1.62), rg=(3.17, 3.355),
        windows=[(0.95, 1.93, G_), (2.06, 2.80, G_), (2.86, 3.08, P_)],
        black=[(1.93, 2.06), (2.80, 2.86)], doors=[(0.90, 2.00), (2.02, 2.86)], sliding=None,
        front=dict(bumper=(0.22, 0.55, "body"), lamp=("head_tall", 0.70, 0.845, 0.28, 0.14), grille=("grille_slat", 0.70, 0.83, 0.26),
                   intake=("grille_honey", 0.27, 0.36, 0.45), plate_z=0.375),
        rear=dict(bumper=(0.22, 0.52, "body"), lamp=("tail_vert", 0.62, 1.0, -0.12, 0.06), plate_z=0.70, spoiler=True),
        dash=(0.74, 1.15), seat_f=1.66, seat_r=2.52, seat_z=0.58, wheel_pos=(1.18, 0.97, 0.45),
    ),
    # Kei van, semi-cab-over, high roof (R1.1 Every / Hijet Cargo: 3.395 x 1.475 x 1.875-1.895, wb 2.43-2.45, 145/80R12 steel)
    "kei_van": dict(
        L=3.395, W=1.475, wb=2.43, foh=0.55, track=1.305, tyre=(0.537, 0.145, 0.305), zfl=0.15, crown=0.012,
        r_front=0.16, r_rear=0.08, rake=0.05, rake_z0=0.50, rake_D=0.3, zmid=0.56, kei=True, wheel="steel_silver",
        top=[(0, 0.90), (0.04, 0.935), (0.15, 0.955), (0.32, 0.975), (0.40, 1.03), (0.70, 1.47), (0.86, 1.70),
             (0.98, 1.82), (1.15, 1.87), (2.4, 1.88), (3.375, 1.875), (3.395, 1.12)],
        belt=[(0, 0.86), (0.38, 0.95), (1.0, 1.04), (3.395, 1.05)],
        bot=[(0, 0.30), (0.06, 0.25), (0.2, 0.235), (3.2, 0.235), (3.35, 0.25), (3.395, 0.30)],
        tum=[(0, 0.03), (0.4, 0.04), (1.0, 0.055), (3.395, 0.05)],
        ws=(0.38, 1.0), rg=(3.375, 3.395),
        windows=[(0.62, 1.48, G_), (1.60, 2.45, P_), (2.52, 3.12, P_)],
        black=[(1.48, 1.60), (2.45, 2.52)], doors=[(0.58, 1.53), (1.55, 2.50)], sliding=(2.50, 3.05),
        front=dict(bumper=(0.24, 0.48, "trim"), lamp=("head_tall", 0.70, 0.86, 0.36, 0.10), grille=("vent", 0.62, 0.70, 0.34),
                   intake=("grille_honey", 0.28, 0.34, 0.35), plate_z=0.42),
        rear=dict(bumper=(0.24, 0.44, "trim"), lamp=("tail_vert", 0.50, 0.95, -0.12, 0.04), plate_z=0.78, spoiler=False),
        dash=(0.42, 0.85), seat_f=1.28, seat_r=2.16, seat_z=0.68, wheel_pos=(0.86, 1.05, 0.6),
    ),
    # Kei truck, cab-over, flat bed with drop sides (R1.1 Carry KC: 3.395 x 1.475 x 1.765, wb 1.905; R1.3 bed numbers)
    "kei_truck": dict(
        L=3.395, Lc=1.40, W=1.475, wb=1.905, foh=0.50, track=1.30, tyre=(0.537, 0.145, 0.305), zfl=0.28, crown=0.01,
        r_front=0.10, r_rear=0.05, rake=0.0, rake_z0=0.5, rake_D=0.3, zmid=0.6, kei=True, wheel="steel_silver",
        top=[(0, 0.97), (0.02, 1.02), (0.22, 1.62), (0.30, 1.72), (0.42, 1.755), (1.30, 1.765), (1.375, 1.755), (1.40, 1.12)],
        belt=[(0, 0.93), (0.3, 0.985), (1.40, 1.0)],
        bot=[(0, 0.33), (0.05, 0.30), (0.15, 0.29), (1.40, 0.29)],
        tum=[(0, 0.02), (0.3, 0.05), (1.4, 0.05)],
        ws=(0.0, 0.33), rg=(1.375, 1.40),
        windows=[(0.30, 1.24, G_)], black=[], doors=[(0.27, 1.30)], sliding=None,
        front=dict(bumper=(0.25, 0.42, "trim"), lamp=("head_round", 0.66, 0.84, 0.43, -0.02), grille=("vent", 0.70, 0.80, 0.30),
                   intake=None, plate_z=0.27),
        rear=None,
        dash=(0.22, 0.52), seat_f=0.98, seat_r=None, seat_z=0.80, wheel_pos=(0.56, 1.10, 0.95),
    ),
    # Mid minivan, 2 sliding doors (R1.1 Voxy / Serena class: 4.695 x 1.73 x 1.895, wb 2.85, 205/60R16)
    "minivan": dict(
        L=4.695, W=1.73, wb=2.85, foh=0.95, track=1.50, tyre=(0.652, 0.205, 0.406), zfl=0.14, crown=0.022,
        r_front=0.30, r_rear=0.16, rake=0.10, rake_z0=0.55, rake_D=0.45, zmid=0.56, kei=False, wheel="alloy",
        top=[(0, 0.93), (0.05, 0.965), (0.15, 0.99), (0.45, 1.025), (0.90, 1.08), (1.20, 1.35), (1.50, 1.62), (1.65, 1.74),
             (1.85, 1.86), (2.2, 1.895), (4.3, 1.895), (4.50, 1.875), (4.60, 1.62), (4.695, 1.12)],
        belt=[(0, 0.89), (0.15, 0.94), (0.9, 1.04), (1.6, 1.05), (4.695, 1.06)],
        bot=[(0, 0.28), (0.08, 0.23), (0.25, 0.215), (4.45, 0.215), (4.62, 0.24), (4.695, 0.30)],
        tum=[(0, 0.03), (0.9, 0.05), (1.8, 0.08), (4.695, 0.075)],
        ws=(0.90, 1.86), rg=(4.50, 4.675),
        windows=[(1.10, 1.40, G_), (1.48, 2.32, G_), (2.44, 3.32, P_), (3.42, 4.32, P_)],
        black=[(1.40, 1.48), (2.32, 2.44), (3.32, 3.42)], doors=[(1.44, 2.38), (2.40, 3.38)], sliding=(3.38, 4.10),
        front=dict(bumper=(0.24, 0.56, "body"), lamp=("head_tall", 0.76, 0.92, 0.37, 0.16), grille=("grille_slat", 0.62, 0.90, 0.36),
                   intake=("grille_honey", 0.27, 0.38, 0.55), plate_z=0.40),
        rear=dict(bumper=(0.24, 0.55, "body"), lamp=("tail_vert", 0.66, 1.10, -0.14, 0.07), plate_z=0.72, spoiler=True),
        dash=(1.00, 1.48), seat_f=2.12, seat_r=3.0, seat_r2=3.85, seat_z=0.66, wheel_pos=(1.52, 1.04, 0.45),
    ),
    # 5-door compact hatch (R1.1 Yaris class: 3.95 x 1.695 x 1.495, wb 2.55; 185/60R15)
    "hatch": dict(
        L=3.95, W=1.695, wb=2.55, foh=0.80, track=1.49, tyre=(0.603, 0.185, 0.381), zfl=0.14, crown=0.025,
        r_front=0.38, r_rear=0.22, rake=0.10, rake_z0=0.52, rake_D=0.42, zmid=0.52, kei=False, wheel="hubcap",
        top=[(0, 0.76), (0.05, 0.80), (0.2, 0.83), (0.6, 0.865), (0.95, 0.905), (1.25, 1.15), (1.55, 1.38), (1.75, 1.465),
             (2.0, 1.495), (2.9, 1.49), (3.30, 1.45), (3.42, 1.42), (3.62, 1.24), (3.84, 1.04), (3.95, 1.00)],
        belt=[(0, 0.72), (0.2, 0.80), (0.95, 0.88), (2.5, 0.92), (3.6, 0.965), (3.95, 0.96)],
        bot=[(0, 0.30), (0.08, 0.24), (0.25, 0.22), (3.65, 0.22), (3.85, 0.26), (3.95, 0.32)],
        tum=[(0, 0.03), (0.95, 0.05), (1.8, 0.10), (3.95, 0.10)],
        ws=(0.95, 1.80), rg=(3.40, 3.84),
        windows=[(1.22, 2.26, G_), (2.36, 3.06, P_)],
        black=[(2.26, 2.36)], doors=[(1.18, 2.31), (2.33, 3.10)], sliding=None,
        front=dict(bumper=(0.22, 0.52, "body"), lamp=("head_tall", 0.62, 0.745, 0.33, 0.20), grille=("grille_honey", 0.30, 0.46, 0.42),
                   intake=None, plate_z=0.31),
        rear=dict(bumper=(0.22, 0.54, "body"), lamp=("tail_horiz", 0.82, 0.95, -0.36, 0.16), plate_z=0.66, spoiler=True),
        dash=(1.02, 1.48), seat_f=2.05, seat_r=2.86, seat_z=0.52, wheel_pos=(1.50, 0.93, 0.42),
    ),
}


# ------------------------------------------------------------------------------------------------ the car generator
class Car:
    def __init__(self, kind, opts=None):
        self.k = kind
        self.sp = sp = dict(TYPES[kind])
        self.o = dict(opts or {})
        self.m = CarMB()
        self.L = sp["L"]
        self.Lb = sp.get("Lc", sp["L"])           # loft length (cab only for the truck)
        self.hw0 = sp["W"] / 2 - 0.006
        self.top = pchip(sp["top"])
        self.belt = pchip(sp["belt"])
        self.bot = pchip(sp["bot"])
        self.tum = pchip(sp["tum"])
        dia, w, rim = sp["tyre"]
        self.tr, self.tw, self.rr = dia / 2, w, rim / 2
        self.zc = self.tr - 0.006                  # contact patch flattened 6 mm (R1.2)
        self.R = self.tr + 0.045                   # arch radius = tyre radius + 45 mm (R1.2)
        self.dws = [sp["foh"], sp["foh"] + sp["wb"]]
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

    def hw(self, d):
        """Half width in plan with rounded corners (radius r_front / r_rear)."""
        e_f, e_r = d, self.Lb - d
        h = self.hw0
        for e, r in ((e_f, self.sp["r_front"]), (e_r, self.sp["r_rear"])):
            if e < r:
                h = min(h, self.hw0 - r + math.sqrt(max(0.0, r * r - (r - e) ** 2)))
        return h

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
        pts = [("A", hw - 0.24, zA), ("B", hw - 0.24, zsb), ("C", hw - 0.035, zsb), ("C2", hw - 0.008, zsb + 0.022),
               ("D", hw, zD), ("E", hw + 0.006, zE), ("F", hw + 0.002, zF), ("G", hw - 0.012, zG), ("H", hw - 0.026, zH),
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
        keys = {0.0, Lb}
        for e in (0.004, 0.015, 0.035, 0.065, 0.10, 0.15, 0.21, 0.28, 0.36):
            if e < sp["r_front"] * 1.3 or e < sp["rake_D"]:
                keys.add(e)
            if e < sp["r_rear"] * 1.3:
                keys.add(Lb - e)
        for dw in self.arch_ds:
            for i in range(19):
                keys.add(dw - self.R * math.cos(math.pi * i / 18))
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
            n = int(math.ceil(gap / 0.15))
            for i in range(1, n):
                res.append(prev + gap * i / n)
            res.append(k)
        return res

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
                 ("C2", "C"): "sill", ("C", "B"): "liner", ("B", "A"): "liner", ("A", "A"): "floor"}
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
                        mat = w[2]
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
                    mat = GLASS
                    add("ws", f)
                elif rg0 <= dm < rg1 and lab == "roof":
                    mat = PRIV if sp["windows"] and sp["windows"][-1][2] == PRIV else GLASS
                    add("rg", f)
            if lab in door_rows:
                dr = inr(dm, sp["doors"])
                if dr:
                    add(("door", sp["doors"].index(dr), side), f)
            f.material_index = mi(mat)
        if ws0 <= 0.0:
            reg.pop("bonnet", None)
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
            ns = max(1, int(math.ceil(abs(s1 - s0) / 0.04)))
        nz = max(nz, int(math.ceil(abs(z1 - z0) / 0.05)))     # follow the curved (raked) nose; a flat chord would cut through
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

    def sweep(self, end, s0, s1, prof, mat, zmid, step=0.04):
        """Profile [(n, z)] swept along the outline at zmid from s0 to s1 (bumpers); open ends capped."""
        m = self.m
        ss = []
        n = max(2, int(math.ceil((s1 - s0) / step)))
        for a in range(n + 1):
            ss.append(s0 + (s1 - s0) * a / n)
        rows = []
        for s in ss:
            base, nrm = self.at(end, zmid, s, 0.0)
            row = []
            for (o, z) in prof:
                p, nn = self.at(end, z, s, o)
                row.append((p, nn))
            rows.append(row)
        for a in range(len(rows) - 1):
            for k in range(len(prof) - 1):
                q = [rows[a][k][0], rows[a + 1][k][0], rows[a + 1][k + 1][0], rows[a][k + 1][0]]
                # outward = profile normal in (n, z): (dz, -dn) mapped onto (plan normal, up)
                dn = prof[k + 1][0] - prof[k][0]
                dz = prof[k + 1][1] - prof[k][1]
                want = rows[a][k][1] * dz - Vector((0, 0, 1)) * dn
                m.poly(q, mat, None, out=want)
        for a, sgn in ((0, -1), (len(rows) - 1, 1)):
            pts = [r[0] for r in rows[a]]
            tang = (rows[min(a + 1, len(rows) - 1)][0][0] - rows[max(a - 1, 0)][0][0]).normalized()
            m.poly(pts, mat, None, out=tang * sgn)

    # ---------------------------------------------------------------- front / rear dressing
    def bumper(self, end, z0, z1, mat_key):
        mat = BODY if mat_key == "body" else TRIM
        e_end = (self.dws[0] if end == "f" else self.Lb - self.dws[1]) - self.R - 0.04 if (end == "f" or self.dws[1] < self.Lb) else 0.4
        e_end = max(0.12, e_end)
        zm = (z0 + z1) / 2
        S1 = self.s_of_e(end, zm, e_end)
        prof = [(-0.006, z0), (0.012, z0 + 0.004), (0.026, z0 + 0.03), (0.032, zm), (0.03, z1 - 0.04), (0.02, z1 - 0.008),
                (-0.006, z1)]
        self.sweep(end, -S1, S1, prof, mat, zm, step=0.05)
        # dark split line where the bumper meets the body (top) and a black lower lip
        self.sweep(end, -S1 + 0.01, S1 - 0.01, [(-0.006, z0 - 0.012), (0.018, z0 - 0.008), (0.022, z0 + 0.012)], TRIM, zm, step=0.05)
        return 0.032

    def front(self):
        sp, fr = self.sp, self.sp["front"]
        b0, b1, bm = fr["bumper"]
        boff = self.bumper("f", b0, b1, bm)
        ch = self.cap_half("f", (b0 + b1) / 2)
        # headlamps: wrapped around the front corners (R1.3 glass and light units, R1.6 #9)
        key, z0, z1, s_in, wrap = fr["lamp"]
        chl = self.cap_half("f", (z0 + z1) / 2)
        s1 = chl + wrap if wrap > 0 else chl + wrap
        for sg in (1, -1):
            a, b = (s_in, s1) if sg > 0 else (-s1, -s_in)
            self.pad("f", a, b, z0, z1, 0.010, HEAD, uvr(key, CT.LAMPS), nz=2, flip_u=(sg < 0))
            # bezel ring: a slightly larger dark pad behind the lens
            self.pad("f", a - 0.012, b + 0.012, z0 - 0.012, z1 + 0.012, 0.004, TRIM, uvr("black"), nz=2)
        if fr.get("grille"):
            gk, g0, g1, gw = fr["grille"]
            self.pad("f", -gw, gw, g0, g1, 0.006, DET, uvr(gk), ns=max(2, int(gw / 0.08)), nz=1)
        if fr.get("intake"):
            ik, i0, i1, iw = fr["intake"]
            i0 = b0 + 0.02                        # the lower intake runs down to the bumper's black lip
            self.pad("f", -iw, iw, i0, i1, boff - 0.004, DET, uvr(ik), ns=max(2, int(iw / 0.08)), nz=1)
        # amber indicators / fog lamps at the bumper corners
        zi = b0 + (b1 - b0) * 0.55
        for sg in (1, -1):
            a = ch - 0.18
            lo, hi = (a, a + 0.12) if sg > 0 else (-a - 0.12, -a)
            self.pad("f", lo, hi, zi, zi + 0.045, boff + 0.004, DET, uvr("amber"), nz=1)
        # front plate (R1.5: 330 x 165 mm, kei yellow / white), on the bumper
        self.plate("f", fr["plate_z"], boff + 0.006)

    def plate(self, end, z0, off):
        key = "plate_kei" if self.sp["kei"] else "plate_white"
        self.pad(end, -0.165, 0.165, z0, z0 + 0.165, off + 0.004, DET, uvr(key, f=0.01), ns=4, nz=1, base=off - 0.004)
        self.pad(end, -0.175, 0.175, z0 - 0.01, z0 + 0.175, off, TRIM, uvr("black"), ns=4, nz=1, base=off - 0.01)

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
        for sg in (1, -1):
            a, b = (a0, a1) if sg > 0 else (-a1, -a0)
            self.pad("r", a, b, z0, z1, 0.01, TAIL, uvr(key, CT.LAMPS), nz=3, flip_u=(sg < 0))
        # rear plate in a dark recess on the tailgate, plate lamp above it, garnish strip (R1.3, R1.5)
        pz = rr["plate_z"]
        self.pad("r", -0.21, 0.21, pz - 0.03, pz + 0.215, 0.002, TRIM, uvr("black"), ns=4, nz=1)
        self.plate("r", pz, 0.004)
        self.pad("r", -0.06, 0.06, pz + 0.185, pz + 0.2, 0.012, DET, uvr("clear"), ns=2, nz=1)
        self.pad("r", -0.32, 0.32, pz + 0.235, pz + 0.27, 0.006, DET, uvr("chrome"), ns=6, nz=1)
        # the plate seal cap (封印, R1.5) on the rear plate's left bolt
        p, n = self.at("r", pz + 0.15, 0.105, 0.016)
        self.m.cyl(p - n * 0.006, p + n * 0.006, 0.014, 8, DET, cap1=True)
        # reflectors low in the bumper corners
        ch = self.cap_half("r", (b0 + b1) / 2)
        zr = b0 + (b1 - b0) * 0.45
        for sg in (1, -1):
            a = ch - 0.16
            self.pad("r", a if sg > 0 else -a - 0.1, a + 0.1 if sg > 0 else -a, zr, zr + 0.035, boff + 0.004, DET, uvr("reflector"), nz=1)
        # tailgate shut lines (dark 8 mm strips) just inside the lamps, from the bumper to the glass
        zt = self.top(self.Lb) - 0.02
        for sg in (1, -1):
            s = sg * (a0 - 0.012)
            self.pad("r", s - 0.004, s + 0.004, b1 + 0.005, zt, 0.0015, TRIM, uvr("black"), ns=1, nz=2, sides=None)
        self.pad("r", -(a0 - 0.012), a0 - 0.012, b1 + 0.008, b1 + 0.016, 0.0015, TRIM, uvr("black"), ns=6, nz=1, sides=None)
        # exhaust tip under the left (+x) of the rear bumper (R1.6 #16)
        y = self.Y(self.Lb) + 0.02
        self.m.cyl((0.42, y - 0.22, b0 - 0.02), (0.42, y + 0.02, b0 - 0.03), 0.028, 8, DET, cap1=False, cap0=False)
        self.m.disc((0.42, y + 0.021, b0 - 0.03), (0, 1, 0), 0.022, 8, TRIM)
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
            for i, (d0, d1) in enumerate(doors):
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

    # ---------------------------------------------------------------- wheels (R1.2)
    def wheel(self, dw, sg, steer=0.0, style="hubcap"):
        m = self.m
        tr, tw, rr = self.tr, self.tw, self.rr
        cx = sg * (self.sp["track"] / 2)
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
                for sg in (1, -1):
                    self.seat(sg * 0.32, sp[key], sz - 0.02, 0.56 if self.sp["W"] > 1.6 else 0.6, bench=True)

    def seat(self, x, d, zt, w, bench=False):
        m = self.m
        y = self.Y(d)
        m.rbox((x, y, zt - 0.07), (w, 0.5, 0.14), 0.05, INT)
        R = Matrix.Rotation(math.radians(-14), 3, "X")
        m.rbox((x, y + 0.27, zt + 0.28), (w, 0.13, 0.62), 0.05, INT, R=R)
        m.rbox((x, y + 0.33, zt + 0.70), (0.26 if not bench else 0.24, 0.11, 0.19), 0.04, INT)
        m.box((x, y + 0.31, zt + 0.59), (0.012, 0.012, 0.06), INT)

    # ---------------------------------------------------------------- under-body (R1.6 #3)
    def underbody(self):
        m = self.m
        sp = self.sp
        # rear axle beam and exhaust pipe, dark
        dr = self.dws[1]
        m.box((0, self.Y(dr), self.zc - 0.02), (sp["track"] - self.tw - 0.08, 0.08, 0.08), TRIM, bottom=True)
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
            for zz in (zf + 0.09, zf + 0.19):
                m.rbox((x + sg * 0.012, (yA + yB) / 2, zz), (0.012, yB - yA - 0.1, 0.035), 0.005, BODY)
            for d in (dA + 0.02, dB - 0.02):
                m.rbox((x + sg * 0.018, self.Y(d), zf + gh / 2), (0.02, 0.04, gh + 0.02), 0.006, TRIM)    # stake pockets / latches
            # mudguard behind the rear wheel and the tyre-house cover over it
            dw = self.dws[1]
            m.box((sg * (sp["track"] / 2), self.Y(dw + self.tr + 0.06), 0.36), (self.tw + 0.04, 0.008, 0.34), TRIM,
                  mats={"front": TRIM, "back": TRIM, "top": TRIM})
            m.box((sg * (sp["track"] / 2), self.Y(dw), zf - 0.065), (self.tw + 0.06, 2 * self.tr + 0.16, 0.012), TRIM, bottom=True)
        m.rbox((0, yB - gt / 2, zf + gh / 2), (2 * hw, gt, gh), 0.006, BODY)
        for zz in (zf + 0.09, zf + 0.19):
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
        for i in range(-5, 6):
            m.box((i * 0.11, yg, (1.18 + ztop) / 2), (0.012, 0.012, ztop - 1.18), BODY)
        # rear lights on a bracket under the bed corners, rear bar, plate at the left (R1.5 kei truck plate at the left)
        yl = yB - 0.02
        for sg in (1, -1):
            m.box((sg * 0.56, yl - 0.05, 0.52), (0.26, 0.10, 0.14), TRIM, bottom=True)
            m.panel((sg * 0.56, yl + 0.002, 0.52), (-1, 0, 0), (0, 0, 1), 0.24, 0.12, TAIL, uv=uvr("tail_truck", CT.LAMPS))
        m.box((0, yl - 0.02, 0.36), (1.0, 0.05, 0.06), TRIM, bottom=True)
        m.box((0.28, yl - 0.02, 0.48), (0.36, 0.02, 0.2), TRIM, bottom=True)
        m.panel((0.28, yl + 0.0, 0.48), (-1, 0, 0), (0, 0, 1), 0.33, 0.165, DET, uv=uvr("plate_kei", f=0.01))
        # cab back panel below the cab rear window and the fuel tank under the bed
        m.box((-0.45, self.Y(dA + 0.5), 0.42), (0.18, 0.5, 0.2), TRIM, bottom=True)

    # ---------------------------------------------------------------- build
    def build(self):
        self.body()
        self.front()
        self.rear()
        self.sides()
        self.wheels()
        self.interior()
        self.underbody()
        if self.k == "kei_truck":
            self.truck_bed()
        return self.m


# ------------------------------------------------------------------------------------------------ kit and layout hooks
# FBX name -> (body type, options). Variants: wheel style, mirrors folded on lock (R1.6 #7), front wheels turned (R1.2).
VARIANTS = {
    "Prop_KeiCar": ("kei_tall", {}),
    "Prop_KeiCar_T2": ("kei_tall", {"wheel": "alloy", "folded": True, "steer": 12.0}),
    "Prop_KeiCar_B": ("kei_height", {}),
    "Prop_KeiCar_B2": ("kei_height", {"wheel": "alloy", "folded": True, "steer": -10.0}),
    "Prop_KeiCar_Van": ("kei_van", {}),
    "Prop_KeiCar_Truck": ("kei_truck", {"steer": 8.0}),
    "Prop_Minivan": ("minivan", {"folded": True}),
    "Prop_Minivan_2": ("minivan", {"wheel": "hubcap", "steer": -12.0}),
    "Prop_Car_Hatch": ("hatch", {}),
    "Prop_Car_Hatch2": ("hatch", {"wheel": "alloy", "folded": True, "steer": 10.0}),
}


def car(name):
    kind, opts = VARIANTS[name]
    return Car(kind, opts).build()


def kit_defs():
    return {n: (lambda n=n: car(n)) for n in VARIANTS}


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
        if (h >> 4) % 4 == 0:
            fbx = "Prop_Car_Hatch2" if alt else "Prop_Car_Hatch"
        else:
            fbx = "Prop_Minivan_2" if alt else "Prop_Minivan"
        if not col:
            col = _pick(VAN_MIX, h >> 16)
    mats = {"IW_Car_Body": S.car_body_mat(col)} if col else {}
    return fbx, mats
