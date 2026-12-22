"""streets_kit.py - street-furniture and car kit pieces (Assets/Iwatsuki/Art/Kit/Prop_*.fbx), brief W§3, W§5, W§5a, W§8.

Kit rules (WORLD.md): origin = footprint centre at ground level, front faces Blender -Y, metres, real size, low poly.
One FBX per `kit` name in layout.props (default variant) plus geometry variants where the layout asks for them
(arm length / mirrored arm, two mirrors, kei-car body B, shelter bike counts). Colour and text variants are material
swaps. Both are listed per layout prop id in Assets/Iwatsuki/Art/Kit/Prop_Instances.json:
  {"instances": {"<prop id>": {"fbx": "<path>", "materials": {"<slot material>": "<replacement material>"}}}}
A prop not listed uses Assets/Iwatsuki/Art/Kit/<kit>.fbx with its own materials.

Lit parts use emissive materials (W§8). Signal lenses: IW_Signal_<Green|Amber|Red>_<On|Off>, pedestrian faces
IW_PedSignal_<Red|Green>_<On|Off>, crossing lamps IW_Crossing_Lamp<L|R>_<On|Off>: a script swaps _Off <-> _On by name.
Default state in the FBX: vehicle green on, pedestrian red on, crossing lamps off.

Run on its own:  /home/user/bpyvenv/bin/python Tools/world/blender/streets_kit.py
  ... --instances   writes only Prop_Instances.json: after every change of the layout's props (cafe_layout.py patches them, too)
  ... --check       compares the file with what this layout gives, writes nothing; exit 1 = stale (Tools/verify_all.sh runs it)
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_lib as S  # noqa: E402
from streets_lib import MB  # noqa: E402
import wlib  # noqa: E402
import streets_cars  # noqa: E402
import streets_fill  # noqa: E402   fill pass U2 props (Tools/world/fill/PLAN.md 'streets')
from mathutils import Vector  # noqa: E402

KIT = wlib.KIT_DIR
KIT_REL = "Assets/Iwatsuki/Art/Kit/"
INSTANCES = os.path.join(KIT, "Prop_Instances.json")


# ------------------------------------------------------------------------------------------------ small helpers
def prism_x(m, prof, x0, x1, side_mat, loop_mats, skip=()):
    """Extrude a (y, z) profile polygon (counter-clockwise seen from +X) between x0 and x1.
    loop_mats[i] = material of the face between prof[i] and prof[i+1]; None or index in skip = no face."""
    n = len(prof)
    a = [(x0, y, z) for y, z in prof]
    b = [(x1, y, z) for y, z in prof]
    if side_mat:
        m.face(list(reversed(a)), side_mat)   # -X side
        m.face(b, side_mat)                    # +X side
    for i in range(n):
        j = (i + 1) % n
        mt = loop_mats[i] if i < len(loop_mats) else loop_mats[-1]
        if mt is None or i in skip:
            continue
        m.face([a[i], a[j], b[j], b[i]], mt)


def wheel(m, hw, y, r, sgn, sides=10, hub="IW_Car_Wheel"):
    """Wheel on the body side at x = sgn * hw: dark arch, tyre disc, hub, and the tread below the sill."""
    x = sgn * hw
    m.cyl((x - sgn * 0.16, y, r), (x + sgn * 0.004, y, r), r, sides, "IW_Prop_Rubber", cap0=False, cap1=False)
    m.disc((x + sgn * 0.002, y, r + 0.02), (sgn, 0, 0), r * 1.14, sides, "IW_Car_Trim", up=(0, 0, 1))
    m.disc((x + sgn * 0.005, y, r), (sgn, 0, 0), r, sides, "IW_Prop_Rubber", up=(0, 0, 1))
    m.disc((x + sgn * 0.007, y, r), (sgn, 0, 0), r * 0.6, sides, hub, up=(0, 0, 1))


# ------------------------------------------------------------------------------------------------ bicycles (W§5)
def bicycle(m=None, at=(0, 0), rot=0.0, lite=False):
    """Mamachari with a front basket, standing on its rear stand. Front wheel at -Y. U1 round 2 (full version): round tyres on chrome
    rims with 16 spokes and hubs, mudguards, 8-sided frame tubes, shaped saddle on a post, chain case, crank and pedals, swept bar
    with grips, wire basket with a rim, tubular rear carrier, dynamo lamp, double stand. `lite` (shelter rows) stays cheap."""
    m = m or MB()
    c, s = math.cos(rot), math.sin(rot)

    def P(x, y, z):
        return (at[0] + x * c - y * s, at[1] + x * s + y * c, z)
    F = "IW_Bike_Frame"
    R = 0.33
    if lite:
        for yw in (-0.56, 0.56):
            # U1 lead fix (Unity capture): 8-sided 3-sided-tube wheels read as black octagons at 1.5 m; 18 segments, slimmer tyre
            ring = [P(0, yw + (R - 0.016) * math.cos(2 * math.pi * k / 18), R + (R - 0.016) * math.sin(2 * math.pi * k / 18)) for k in range(19)]
            m.tube(ring, 0.016, 4, "IW_Prop_Rubber", smooth=True)
            m.cyl(P(-0.04, yw, R), P(0.04, yw, R), 0.02, 6, "IW_Prop_Chrome", cap0=True)
        tubes = [[(0, -0.42, 0.98), (0, -0.2, 0.45), (0, 0.0, 0.3)], [(0, 0.0, 0.3), (0, 0.16, 0.86)], [(0, 0.0, 0.3), (0, 0.56, R)],
                 [(0, 0.12, 0.72), (0, 0.56, R)], [(0, -0.42, 0.98), (0, -0.56, R)], [(-0.28, -0.30, 1.06), (0, -0.4, 1.08), (0.28, -0.30, 1.06)]]
        for t in tubes:
            m.tube([P(*q) for q in t], 0.018, 3, F)
        m.box(P(0, 0.16, 0.9), (0.14, 0.26, 0.06), "IW_Prop_PlasticBlack", rot_z=rot)
        m.box(P(0, -0.66, 0.98), (0.36, 0.28, 0.22), "IW_Prop_Chrome", rot_z=rot)
        return m
    seg = 20
    for yw in (-0.56, 0.56):
        # tyre (torus), rim, spokes, hub
        ring = [P(0, yw + (R - 0.022) * math.cos(2 * math.pi * k / seg), R + (R - 0.022) * math.sin(2 * math.pi * k / seg)) for k in range(seg + 1)]
        m.tube(ring, 0.022, 6, "IW_Prop_Rubber", smooth=True)
        rim = [P(0, yw + (R - 0.05) * math.cos(2 * math.pi * k / seg), R + (R - 0.05) * math.sin(2 * math.pi * k / seg)) for k in range(seg + 1)]
        m.tube(rim, 0.009, 4, "IW_Prop_Chrome", smooth=True)
        m.cyl(P(-0.05, yw, R), P(0.05, yw, R), 0.025, 8, "IW_Prop_Chrome", cap0=True)
        for k in range(16):
            a = 2 * math.pi * (k + 0.5 * (k % 2)) / 16
            sx = -0.04 if k % 2 else 0.04
            m.cyl(P(sx, yw, R), P(0, yw + (R - 0.055) * math.cos(a), R + (R - 0.055) * math.sin(a)), 0.0018, 3, "IW_Prop_Chrome",
                  cap1=False, smooth=False)
        # mudguard: U-section strip over the wheel, from behind the fork to the back
        a0, a1 = (math.radians(-25), math.radians(200)) if yw < 0 else (math.radians(-20), math.radians(205))
        rings = []
        for k in range(13):
            a = a0 + (a1 - a0) * k / 12
            ca, sa = math.cos(a), math.sin(a)
            rr0, rr1 = R + 0.03, R + 0.045
            rings.append([P(-0.035, yw + rr0 * ca, R + rr0 * sa), P(-0.03, yw + rr1 * ca, R + rr1 * sa), P(0.03, yw + rr1 * ca, R + rr1 * sa),
                          P(0.035, yw + rr0 * ca, R + rr0 * sa)])
        for k in range(12):
            for i in range(3):
                q = [rings[k][i], rings[k][i + 1], rings[k + 1][i + 1], rings[k + 1][i]]
                m.face(q, "IW_Prop_Chrome", smooth=True)
                m.face(q[::-1], "IW_Prop_Chrome", smooth=True)
    tubes = [
        [(0, -0.42, 0.98), (0, -0.38, 0.8), (0, -0.3, 0.58), (0, -0.16, 0.4), (0, 0.0, 0.3)],   # step-through down tube
        [(0, 0.0, 0.3), (0, 0.13, 0.76)],                                                         # seat tube
        [(0, 0.0, 0.3), (0, 0.56, R)],                                                            # chain stay
        [(0, 0.11, 0.72), (0, 0.56, R)],                                                          # seat stay
        [(0, -0.42, 0.98), (0, -0.46, 0.8), (0, -0.56, R)],                                       # fork
        [(0, -0.42, 0.98), (0, -0.41, 1.1)],                                                      # stem
    ]
    for t in tubes:
        m.tube([P(*q) for q in t], 0.018, 8, F, smooth=True)
    m.tube([P(0, 0.13, 0.76), P(0, 0.16, 0.88)], 0.013, 8, "IW_Prop_Chrome")                   # seat post
    m.tube([P(-0.27, -0.28, 1.07), P(-0.2, -0.33, 1.09), P(-0.08, -0.4, 1.1), P(0.08, -0.4, 1.1), P(0.2, -0.33, 1.09), P(0.27, -0.28, 1.07)],
           0.011, 6, "IW_Prop_Chrome")                                                           # swept-back bar
    for sx in (-1, 1):
        m.tube([P(sx * 0.21, -0.315, 1.083), P(sx * 0.29, -0.27, 1.066)], 0.016, 8, "IW_Prop_PlasticBlack")   # grips
    # saddle: lofted, wide at the back
    sp = []
    for k, (y, w, h) in enumerate(((0.26, 0.1, 0.05), (0.2, 0.11, 0.06), (0.12, 0.07, 0.05), (0.04, 0.035, 0.04), (-0.02, 0.02, 0.03))):
        ring = []
        for j in range(8):
            a = 2 * math.pi * j / 8
            ring.append(P(w * math.cos(a), y, 0.9 + (h * 0.5 * math.sin(a) if math.sin(a) > 0 else h * 0.3 * math.sin(a))))
        sp.append(ring)
    S.loft_rings(m, sp, "IW_Prop_PlasticBlack", smooth=True)
    # chain case: rounded plate from the crank to the rear hub
    out = [(0.03 + 0.11 * math.cos(math.radians(a)), 0.3 + 0.11 * math.sin(math.radians(a))) for a in range(90, 271, 30)] + \
          [(0.56 + 0.07 * math.cos(math.radians(a)), R + 0.07 * math.sin(math.radians(a))) for a in range(-90, 91, 30)]
    pts = [P(0.045, y, z) for y, z in out]
    pts_b = [P(0.07, y, z) for y, z in out]
    m.face(pts[::-1], "IW_Prop_PlasticBlack")
    m.face(pts_b, "IW_Prop_PlasticBlack")
    for i in range(len(out)):
        j = (i + 1) % len(out)
        m.face([pts[i], pts[j], pts_b[j], pts_b[i]], "IW_Prop_PlasticBlack")
    # crank and pedals
    for sx, a in ((-1, 0.9), (1, 0.9 + math.pi)):
        e = (0, 0.17 * math.cos(a), 0.3 + 0.17 * math.sin(a))
        m.cyl(P(sx * 0.06, 0, 0.3), P(sx * 0.075, e[1], e[2]), 0.012, 4, "IW_Prop_Chrome", smooth=False)
        m.box(P(sx * 0.13, e[1], e[2]), (0.1, 0.06, 0.02), "IW_Prop_PlasticBlack", rot_z=rot, bottom=True)
    # rear carrier (tubes) and stays
    for sx in (-0.07, 0.07):
        m.tube([P(sx, 0.36, 0.78), P(sx, 0.8, 0.78)], 0.007, 4, "IW_Prop_Chrome")
        m.tube([P(sx, 0.78, 0.78), P(sx * 1.1, 0.56, R + 0.02)], 0.007, 4, "IW_Prop_Chrome")
    for y in (0.45, 0.6, 0.78):
        m.tube([P(-0.08, y, 0.785), P(0.08, y, 0.785)], 0.006, 4, "IW_Prop_Chrome")
    m.tube([P(0, 0.2, 0.86), P(0, 0.36, 0.78)], 0.007, 4, "IW_Prop_Chrome")
    # double stand (folded down)
    m.tube([P(-0.08, 0.6, R - 0.02), P(-0.1, 0.66, 0.01), P(0.1, 0.66, 0.01), P(0.08, 0.6, R - 0.02)], 0.009, 4, "IW_Prop_Chrome")
    # front basket: wire mesh (cutout) with a chrome rim and two stays to the fork
    bc, bw, bd, bh = (0, -0.66, 0.98), 0.36, 0.28, 0.22
    m.box(P(*bc), (bw, bd, bh), "IW_Prop_Basket", rot_z=rot, bottom=True, top=False)
    zt = bc[2] + bh / 2
    rim = [(-bw / 2, bc[1] - bd / 2), (bw / 2, bc[1] - bd / 2), (bw / 2, bc[1] + bd / 2), (-bw / 2, bc[1] + bd / 2), (-bw / 2, bc[1] - bd / 2)]
    m.tube([P(x, y, zt) for x, y in rim], 0.006, 4, "IW_Prop_Chrome")
    for sx in (-0.1, 0.1):
        m.tube([P(sx, -0.75, bc[2] - bh / 2), P(sx * 0.3, -0.555, R + 0.03)], 0.005, 3, "IW_Prop_Chrome")
    # dynamo lamp on the fork
    m.lathe(P(0.05, -0.5, 0.72), [(0.022, 0.0), (0.028, 0.05), (0.03, 0.08), (0.001, 0.081)], 8, "IW_Prop_Chrome", axis=(s, -c, 0),
            cap_top=False)
    return m


# ------------------------------------------------------------------------------------------------ signals (W§5)
def visor(m, x, y, z, r, depth, mat="IW_Signal_Housing", axis_y=-1):
    """U1: open-bottom hood over a lens (top + two sides, real 3 mm sheet thickness shown on the front edge)."""
    yc = y + axis_y * depth / 2
    m.box((x, yc, z + r + 0.02), (2 * r + 0.06, depth, 0.006), mat, bottom=True)
    for sx in (-1, 1):
        m.box((x + sx * (r + 0.03), yc, z + 0.02), (0.006, depth, 2 * r), mat, top=False)


def traffic_signal_arm(arm=5.25, side=1):
    """Pole with a horizontal arm (+X, or -X when side=-1) and a horizontal 3-lamp head facing -Y.
    Lenses left to right as seen by the driver: green, amber, red (Japan). U1: tapered pole on a base flange, top cap,
    tapered arm with an end cap, chamfered housing, open hood visors, lens rims, back plate on brackets."""
    m = MB()
    H = 6.0
    m.lathe((0, 0, 0), [(0.2, 0.0), (0.2, 0.025), (0.13, 0.03), (0.12, 0.25), (0.11, 0.3), (0.09, H), (0.095, H + 0.01),
                        (0.06, H + 0.08), (0.001, H + 0.09)], 12, "IW_Prop_SteelGrey", cap_top=False)
    m.cyl((0, 0, 5.45), (side * arm, 0, 5.45), 0.07, 8, "IW_Prop_SteelGrey", r1=0.045, cap1=True)
    m.cyl((0, 0, 5.45), (side * 0.05, 0, 5.45), 0.1, 8, "IW_Prop_SteelGrey", cap1=False)
    m.cyl((0, 0, 4.6), (side * arm * 0.4, 0, 5.43), 0.03, 6, "IW_Prop_SteelGrey")  # brace
    hx = side * (arm - 0.55)
    hz = 5.12
    out = chamfer_rect(hx - 0.625, hx + 0.625, -0.13, 0.13, 0.04)
    pts3 = [(x, y) for x, y in out]
    prism_z(m, pts3, hz - 0.21, hz + 0.21, "IW_Signal_Housing", top=True, bottom=True)
    m.box((hx, 0.0, hz + 0.27), (0.06, 0.06, 0.12), "IW_Prop_SteelGrey")
    for k, nm in enumerate(("IW_Signal_Green_On", "IW_Signal_Amber_Off", "IW_Signal_Red_Off")):
        x = hx + (-0.4 + 0.4 * k)
        m.disc((x, -0.142, hz), (0, -1, 0), 0.15, 16, nm)
        m.lathe((x, -0.13, hz), [(0.17, 0.0), (0.17, 0.012), (0.152, 0.012)], 16, "IW_Prop_PlasticBlack", axis=(0, -1, 0), cap_top=False)
        visor(m, x, -0.142, hz, 0.15, 0.24)
    m.box((hx, 0.2, hz), (1.4, 0.02, 0.56), "IW_Prop_PlasticBlack", bottom=True)          # back plate
    for bx in (-0.4, 0.4):
        m.box((hx + bx, 0.16, hz), (0.05, 0.06, 0.05), "IW_Prop_SteelGrey")
    return m


def ped_signal():
    m = MB()
    m.lathe((0, 0, 0), [(0.15, 0.0), (0.15, 0.02), (0.09, 0.025), (0.08, 3.4), (0.085, 3.41), (0.05, 3.46), (0.001, 3.47)], 10,
            "IW_Prop_SteelGrey", cap_top=False)
    prism_z(m, chamfer_rect(-0.22, 0.22, -0.32, -0.08, 0.03), 2.44, 3.36, "IW_Signal_Housing", top=True, bottom=True)
    m.box((0, -0.06, 2.9), (0.1, 0.1, 0.3), "IW_Prop_SteelGrey")
    for z, nm in ((3.12, "IW_PedSignal_Red_On"), (2.68, "IW_PedSignal_Green_Off")):
        m.panel((0, -0.322, z), (1, 0, 0), (0, 0, 1), 0.38, 0.38, nm)
        m.box((0, -0.43, z + 0.2), (0.42, 0.22, 0.006), "IW_Signal_Housing", bottom=True)
        for sx in (-1, 1):
            m.box((sx * 0.21, -0.43, z + 0.03), (0.006, 0.22, 0.34), "IW_Signal_Housing", top=False)
    for zb in (2.6, 3.2):
        m.lathe((0, 0, zb), [(0.088, 0.0), (0.088, 0.05)], 10, "IW_Prop_SteelGrey", cap_top=False)
    return m


def curve_mirror(n=1):
    """カーブミラー (U1): orange pole with cap, clamp bands, convex mirror with a deep orange back shell and a short hood."""
    m = MB()
    H = 3.3
    m.lathe((0, 0, 0), [(0.038, 0.0), (0.038, H), (0.044, H + 0.005), (0.044, H + 0.04), (0.001, H + 0.05)], 10, "IW_Prop_Orange",
            cap_top=False)
    z = 2.85
    yaws = [0.0] if n == 1 else [-0.45, 0.45]
    if n == 2:
        m.cyl((-0.55, 0, z + 0.45), (0.55, 0, z + 0.45), 0.03, 6, "IW_Prop_Orange")
    for k, yaw in enumerate(yaws):
        ox = 0.0 if n == 1 else (-0.55 if k == 0 else 0.55)
        nrm = Vector((math.sin(yaw), -math.cos(yaw), -0.08)).normalized()
        c = Vector((ox, 0, z)) + nrm * 0.14
        m.disc(c + nrm * 0.012, nrm, 0.4, 20, "IW_Prop_Mirror")
        m.lathe(c - nrm * 0.07, [(0.2, 0.0), (0.36, 0.03), (0.42, 0.06), (0.43, 0.08), (0.43, 0.095), (0.405, 0.088)], 20, "IW_Prop_Orange",
                axis=tuple(nrm), cap_top=False, cap_bottom=True)
        m.lathe(c + nrm * 0.08, [(0.43, 0.0), (0.43, 0.06)], 20, "IW_Prop_Orange", axis=tuple(nrm), cap_top=False, mats=["IW_Prop_Orange"])
        m.lathe(c + nrm * 0.08, [(0.425, 0.06), (0.425, 0.0)], 20, "IW_Prop_Orange", axis=tuple(nrm), cap_top=False)
        m.cyl((ox, 0, z), tuple(c - nrm * 0.07), 0.03, 6, "IW_Prop_Orange")
    for zb in (z - 0.1, z + 0.12):
        m.lathe((0, 0, zb), [(0.046, 0.0), (0.046, 0.05)], 10, "IW_Prop_Orange", cap_top=True)
    return m


# ------------------------------------------------------------------------------------------------ crossing (W§3.5)
def crossing_barrier(length=5.0, side=1):
    m = MB()
    m.box((0, 0, 0.6), (0.38, 0.38, 1.2), "IW_Stripe_YB", top=True)
    m.box((0, 0, 1.25), (0.42, 0.42, 0.1), "IW_Prop_PlasticBlack")
    m.box((side * (length / 2 + 0.1), 0, 0.95), (length - 0.2, 0.09, 0.09), "IW_Stripe_YB")   # arm, down
    m.box((side * (length - 0.02), -0.05, 0.95), (0.06, 0.01, 0.06), "IW_Signal_Red_Off")
    m.box((-side * 0.35, 0, 0.95), (0.3, 0.12, 0.2), "IW_Prop_PlasticBlack")                   # counterweight
    return m


def crossing_lights():
    m = MB()
    H = 4.0
    m.cyl((0, 0, 0), (0, 0, H), 0.085, 8, "IW_Stripe_YB")
    # crossbuck X (yellow and black)
    for k, a in enumerate((math.radians(35), math.radians(-35))):
        R = (math.cos(a), 0, math.sin(a))
        U = (-math.sin(a), 0, math.cos(a))
        m.panel((0, -0.12 - 0.025 * k, 3.55), R, U, 1.25, 0.2, "IW_Stripe_YB", depth=0.02)
    # lamps both sides: L/R per side so they can flash alternately
    for face in (-1, 1):
        y = face * 0.1
        m.panel((0, y + face * 0.01, 2.75), (-face, 0, 0), (0, 0, 1), 1.05, 0.42, "IW_Prop_PlasticBlack", depth=0.02)
        for sx, nm in ((-0.32, "L"), (0.32, "R")):
            x = sx * -face
            m.disc((x, y + face * 0.025, 2.75), (0, face, 0), 0.13, 12, "IW_Crossing_Lamp%s_Off" % nm)
            m.box((x, y + face * 0.1, 2.9), (0.3, 0.16, 0.02), "IW_Prop_PlasticBlack", bottom=True)
    m.panel((0, -0.1, 2.05), (1, 0, 0), (0, 0, 1), 0.6, 0.3, "IW_Sign_CrossingWarn", depth=0.01)
    m.box((0, 0, H + 0.12), (0.26, 0.26, 0.24), "IW_Prop_PlasticBlack")   # bell / speaker housing
    m.box((0, 0, 0.05), (0.5, 0.5, 0.1), "IW_Kerb_Concrete")
    return m


# ------------------------------------------------------------------------------------------------ vending, store sign
def prism_z(m, pts, z0, z1, mat, top=True, bottom=False, side_mats=None):
    """Vertical prism from a counter-clockwise 2D outline (x, y) between z0 and z1 (U1: chamfered cabinets, posts)."""
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        mt = side_mats[i] if side_mats else mat
        if mt is None:
            continue
        (xa, ya), (xb, yb) = pts[i], pts[j]
        m.face([(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)], mt, None)
    if top:
        m.face([(x, y, z1) for x, y in pts], mat, None)
    if bottom:
        m.face([(x, y, z0) for x, y in reversed(pts)], mat, None)


def chamfer_rect(x0, x1, y0, y1, c):
    """Counter-clockwise rectangle outline with 45-degree chamfers of size c on the four corners."""
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def contact_shadow(m, x0, x1, y0, y1, reach=0.22, z=0.004):
    """U1 (RESEARCH 5 item 15): four mitred transparent strips around a footprint, dark at the object (v 0) fading out (v 1)."""
    o = reach
    inner = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    outer = [(x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o)]
    for i in range(4):
        j = (i + 1) % 4
        L = math.hypot(inner[j][0] - inner[i][0], inner[j][1] - inner[i][1])
        m.face([(outer[i][0], outer[i][1], z), (outer[j][0], outer[j][1], z), (inner[j][0], inner[j][1], z), (inner[i][0], inner[i][1], z)],
               "IW_Contact_Shadow", [(0, 1), (L / 2, 1), (L / 2, 0), (0, 0)])


def vending(front="Red", bins=0):
    """Drink vending machine (RESEARCH 3.5, U1): 1.0 x 0.74 x 1.83 m cabinet with chamfered edges on a set-back plinth, a separate
    100 mm door slab with the lit display recessed 70 mm behind a clear panel in three stepped rows (cans + sloped button strips),
    raised coin / note panel, recessed dark product outlet with a smoked flap, side louvres, top cap, contact shadow.
    UVs reuse the front atlas (1000 x 1830 px = 1.0 x 1.83 m: z = 1.83 - y / 1000). bins = +1 / -1 adds two recycle bins on +X / -X."""
    m = MB()
    FR, BD = "IW_Vend_Front_" + front, "IW_Vend_Body_" + front
    W, D, H = 1.0, 0.74, 1.83
    y0, yd = -D / 2, -D / 2 + 0.1          # door front, cabinet front

    def UV(x, z):
        return (x + 0.5, z / H)

    def frontq(xa, xb, za, zb, mat, y=y0, uv=True):
        m.face([(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)], mat,
               [UV(xa, za), UV(xb, za), UV(xb, zb), UV(xa, zb)] if uv else None)
    # plinth (set back 20 mm) and the cabinet (chamfered vertical edges, dark front behind the door gap)
    m.box((0, 0.01, 0.035), (W - 0.04, D - 0.06, 0.07), "IW_Prop_PlasticBlack")
    out = chamfer_rect(-W / 2, W / 2, yd, D / 2, 0.015)
    prism_z(m, out, 0.07, H, BD, top=True, side_mats=["IW_Vend_Dark"] + [BD] * 7)
    m.box((0, 0.0, H + 0.02), (W + 0.02, D + 0.01, 0.04), BD, bottom=True)
    # door slab: sides / top / bottom in body colour, inset 10 mm from the cabinet sides
    xl, xr, zb, zt = -W / 2 + 0.01, W / 2 - 0.01, 0.08, H - 0.03
    for (pa, pb) in (((xl, yd, zb), (xl, y0, zb)), ((xr, y0, zb), (xr, yd, zb))):
        m.face([pa, pb, (pb[0], pb[1], zt), (pa[0], pa[1], zt)], BD, None)
    m.face([(xl, y0, zt), (xr, y0, zt), (xr, yd, zt), (xl, yd, zt)], BD, None)
    m.face([(xl, yd, zb), (xr, yd, zb), (xr, y0, zb), (xl, y0, zb)], BD, None)
    # door front bands (display opening x -0.44..0.44, z 0.83..1.74; outlet x -0.3..0.3, z 0.16..0.36)
    dx, dz0, dz1 = 0.44, 0.83, 1.74
    frontq(xl, xr, dz1, zt, FR)                         # lit header band つめた～い (atlas y 20-85)
    frontq(xl, -dx, dz0, dz1, BD, uv=False)
    frontq(dx, xr, dz0, dz1, BD, uv=False)
    frontq(xl, xr, 0.36, dz0, BD, uv=False)
    frontq(xl, -0.3, 0.16, 0.36, BD, uv=False)
    frontq(0.3, xr, 0.16, 0.36, BD, uv=False)
    frontq(xl, xr, zb, 0.16, BD, uv=False)
    # display box: white reveals, clear panel 10 mm behind the door face, three stepped rows
    yg, yb = y0 + 0.012, y0 + 0.08
    for (pa, pb) in (((-dx, y0, dz0), (-dx, yb, dz0)), ((dx, yb, dz0), (dx, y0, dz0))):
        m.face([pa, pb, (pb[0], pb[1], dz1), (pa[0], pa[1], dz1)], "IW_Prop_PlasticWhite", None)
    m.face([(-dx, yb, dz1), (dx, yb, dz1), (dx, y0, dz1), (-dx, y0, dz1)], "IW_Prop_PlasticWhite", None)
    m.face([(-dx, y0, dz0), (dx, y0, dz0), (dx, yb, dz0), (-dx, yb, dz0)], "IW_Prop_PlasticWhite", None)
    m.face([(-dx, yg, dz0), (dx, yg, dz0), (dx, yg, dz1), (-dx, yg, dz1)], "IW_Vend_Glass", None)
    zpx = lambda ypx: H - ypx / 1000.0  # noqa: E731
    top_z = dz1
    for row in range(3):
        r0 = 120 + row * 295
        zc_top, zc_bot = zpx(r0), zpx(r0 + 210)          # cans
        zs_back, zs_front = zc_bot, zpx(r0 + 280)         # button strip, sloped forward
        frontq(-dx, dx, zc_bot, top_z, FR, y=yb)
        ys = yg + 0.02
        m.face([(-dx, ys, zs_front), (dx, ys, zs_front), (dx, yb, zs_back), (-dx, yb, zs_back)], FR,
               [UV(-dx, zpx(r0 + 275)), UV(dx, zpx(r0 + 275)), UV(dx, zpx(r0 + 210)), UV(-dx, zpx(r0 + 210))])
        nxt = zpx(r0 + 295) if row < 2 else dz0
        m.face([(-dx, ys, nxt), (dx, ys, nxt), (dx, ys, zs_front), (-dx, ys, zs_front)], "IW_Prop_PlasticWhite", None)
        m.face([(-dx, yb, nxt), (dx, yb, nxt), (dx, ys, nxt), (-dx, ys, nxt)], "IW_Prop_PlasticWhite", None)
        top_z = nxt
    # coin / note panel (atlas x 640-940, y 1060-1380), raised 25 mm, with a coin-return cup
    cx0, cx1, cz0, cz1 = 0.14, 0.44, zpx(1380), zpx(1060)
    yc = y0 - 0.025
    m.face([(cx0, yc, cz0), (cx1, yc, cz0), (cx1, yc, cz1), (cx0, yc, cz1)], FR, [UV(cx0, cz0), UV(cx1, cz0), UV(cx1, cz1), UV(cx0, cz1)])
    for (pa, pb) in (((cx0, y0, cz0), (cx0, yc, cz0)), ((cx1, yc, cz0), (cx1, y0, cz0))):
        m.face([pa, pb, (pb[0], pb[1], cz1), (pa[0], pa[1], cz1)], "IW_Prop_SteelDark", None)
    m.face([(cx0, yc, cz1), (cx1, yc, cz1), (cx1, y0, cz1), (cx0, y0, cz1)], "IW_Prop_SteelDark", None)
    m.face([(cx0, y0, cz0), (cx1, y0, cz0), (cx1, yc, cz0), (cx0, yc, cz0)], "IW_Prop_SteelDark", None)
    m.box((0.29, y0 - 0.02, 0.4), (0.12, 0.04, 0.06), "IW_Prop_SteelDark", bottom=True)
    # selection placard (atlas x 60-600, y 1060-1380), 5 mm proud
    px0, px1 = -0.44, 0.1
    m.face([(px0, y0 - 0.005, cz0), (px1, y0 - 0.005, cz0), (px1, y0 - 0.005, cz1), (px0, y0 - 0.005, cz1)], FR,
           [UV(px0, cz0), UV(px1, cz0), UV(px1, cz1), UV(px0, cz1)])
    # product outlet: dark pocket 140 mm deep with a smoked flap hinged at the top
    ox, oz0, oz1, od = 0.3, 0.16, 0.36, 0.14
    for (pa, pb) in (((-ox, y0, oz0), (-ox, y0 + od, oz0)), ((ox, y0 + od, oz0), (ox, y0, oz0))):
        m.face([pa, pb, (pb[0], pb[1], oz1), (pa[0], pa[1], oz1)], "IW_Vend_Dark", None)
    m.face([(-ox, y0 + od, oz1), (ox, y0 + od, oz1), (ox, y0, oz1), (-ox, y0, oz1)], "IW_Vend_Dark", None)
    m.face([(-ox, y0, oz0), (ox, y0, oz0), (ox, y0 + od, oz0), (-ox, y0 + od, oz0)], "IW_Vend_Dark", None)
    m.face([(-ox, y0 + od, oz0), (ox, y0 + od, oz0), (ox, y0 + od, oz1), (-ox, y0 + od, oz1)], "IW_Vend_Dark", None)
    m.face([(-ox + 0.01, y0 + 0.02, oz1 - 0.01), (ox - 0.01, y0 + 0.02, oz1 - 0.01), (ox - 0.01, y0 + 0.09, oz0 + 0.03),
            (-ox + 0.01, y0 + 0.09, oz0 + 0.03)][::-1], "IW_Car_Glass", None)
    # side louvres low at the back (both sides): dark backing + 7 slats
    for sg in (-1, 1):
        x = sg * (W / 2 + 0.002)
        q = [(x, 0.12, 0.12), (x, 0.34, 0.12), (x, 0.34, 0.44), (x, 0.12, 0.44)]
        m.face(q if sg > 0 else q[::-1], "IW_Vend_Dark", None)
        for k in range(7):
            z = 0.14 + k * 0.044
            m.box((sg * (W / 2 + 0.008), 0.23, z), (0.012, 0.22, 0.012), BD)
    # anti-tip bracket to the wall behind
    m.box((0, D / 2 + 0.02, H - 0.1), (0.3, 0.04, 0.03), "IW_Prop_SteelGrey")
    contact_shadow(m, -W / 2 + 0.02, W / 2 - 0.02, -D / 2 + 0.03, D / 2 - 0.01)
    if bins:
        for k in range(2):
            recycle_bin(m, bins * (W / 2 + 0.24 + 0.4 * k), -D / 2 + 0.22)
    return m


def recycle_bin(m, x, y):
    """Recycle bin beside the machines (RESEARCH 3.5): 0.36 x 0.36 x 0.86, blue body, white sloped lid with two round holes."""
    w = 0.36
    prism_z(m, chamfer_rect(x - w / 2, x + w / 2, y - w / 2, y + w / 2, 0.02), 0.0, 0.72, "IW_Vend_BinBlue")
    yf, yb = y - w / 2 - 0.01, y + w / 2 + 0.01
    zf, zb = 0.78, 0.88
    P = [(x - w / 2 - 0.01, yf, 0.72), (x + w / 2 + 0.01, yf, 0.72), (x + w / 2 + 0.01, yf, zf), (x - w / 2 - 0.01, yf, zf)]
    m.face(P, "IW_Prop_PlasticWhite", None)
    m.face([(x - w / 2 - 0.01, yf, zf), (x + w / 2 + 0.01, yf, zf), (x + w / 2 + 0.01, yb, zb), (x - w / 2 - 0.01, yb, zb)],
           "IW_Prop_PlasticWhite", None)
    m.face([(x + w / 2 + 0.01, yb, 0.72), (x - w / 2 - 0.01, yb, 0.72), (x - w / 2 - 0.01, yb, zb), (x + w / 2 + 0.01, yb, zb)],
           "IW_Prop_PlasticWhite", None)
    for sx in (-1, 1):
        xs = x + sx * (w / 2 + 0.01)
        q = [(xs, yf, 0.72), (xs, yb, 0.72), (xs, yb, zb), (xs, yf, zf)]
        m.face(q if sx > 0 else q[::-1], "IW_Prop_PlasticWhite", None)
    slope = Vector((0, -(zb - zf), (yb - yf))).normalized()
    for k in (-1, 1):
        c = Vector((x + k * 0.085, (yf + yb) / 2, (zf + zb) / 2 + 0.002))
        m.disc(c, slope, 0.055, 12, "IW_Vend_Dark", up=(0, 1, 0))
    contact_shadow(m, x - w / 2, x + w / 2, y - w / 2, y + w / 2, reach=0.15)


def store_pole_sign(height=8.0):
    """Tall lit pole sign of the invented chain ともしびマート (W§3.3, NAMES.md)."""
    m = MB()
    bh = 2.0
    for x in (-0.65, 0.65):
        m.box((x, 0, (height - bh) / 2), (0.22, 0.22, height - bh), "IW_Prop_SteelGrey")
    m.box((0, 0, height - bh / 2), (2.4, 0.45, bh), "IW_Prop_SteelGrey",
          mats={"front": ("IW_Sign_Store", [(0, 0), (1, 0), (1, 1), (0, 1)]),
                "back": ("IW_Sign_Store", [(0, 0), (1, 0), (1, 1), (0, 1)])})
    m.box((0, 0, height + 0.04), (2.5, 0.5, 0.08), "IW_Prop_SteelGrey")
    m.box((0, 0, 0.15), (1.8, 0.5, 0.3), "IW_Kerb_Concrete")
    return m


# ------------------------------------------------------------------------------------------------ signs (W§5, W§5a)
def pole_sign(H, panel_c, w, h, mat, r=0.035, depth=0.012, disc=False):
    m = MB()
    m.lathe((0, 0, 0), [(r, 0.0), (r, H), (r + 0.004, H + 0.003), (r + 0.004, H + 0.03), (0.001, H + 0.04)], 10, "IW_Prop_SteelGrey",
            cap_top=False)
    for zb in (panel_c + h * 0.3, panel_c - h * 0.3):
        m.lathe((0, 0, zb - 0.025), [(r + 0.006, 0.0), (r + 0.006, 0.05)], 10, "IW_Prop_SteelGrey", cap_top=True)
    depth = max(depth, 0.02)
    if disc:
        m.disc((0, -r - 0.02, panel_c), (0, -1, 0), w / 2, 20, mat, depth=depth, rim_mat="IW_Sign_Back")
    else:
        m.panel((0, -r - 0.02, panel_c), (1, 0, 0), (0, 0, 1), w, h, mat, depth=depth)
    m.box((0, -r / 2 - 0.01, panel_c + h * 0.3), (0.06, r + 0.02, 0.04), "IW_Prop_SteelGrey")
    m.box((0, -r / 2 - 0.01, panel_c - h * 0.3), (0.06, r + 0.02, 0.04), "IW_Prop_SteelGrey")
    return m


def two_post_board(w, h, zc, mat, post_mat="IW_Steel_Black", roof=True, H=None):
    m = MB()
    H = H or zc + h / 2 + 0.1
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        m.box((x, 0.04, H / 2), (0.06, 0.06, H), post_mat)
    m.panel((0, -0.0, zc), (1, 0, 0), (0, 0, 1), w, h, mat, depth=0.03, back_mat="IW_Sign_Back")
    if roof:
        m.box((0, 0.0, zc + h / 2 + 0.1), (w + 0.15, 0.3, 0.04), post_mat, bottom=True)
    return m


def detour_board():
    """FR 13-5 (FR-92): 歩行者通路 board hung on the front of a hoarding (kit origin = the hoarding's face + 1.5 cm). Two battens behind it,
    four screw heads. 2.4 x 1.44 m with the lower edge at 0.78 m: it covers the whole text of the 3 m hoarding panel behind it."""
    m = MB()
    for x in (-0.8, 0.8):
        m.box((x, -0.02, 1.5), (0.06, 0.04, 1.4), "IW_Steel_Galv", bottom=True)
    m.panel((0, -0.055, 1.5), (1, 0, 0), (0, 0, 1), 2.4, 1.44, "IW_Sign_Detour", depth=0.015)
    for x in (-1.15, 1.15):
        for z in (0.83, 2.17):
            m.disc((x, -0.0565, z), (0, -1, 0), 0.012, 8, "IW_Prop_SteelGrey", depth=0.0)
    return m


def parking_sign_white():
    m = MB()
    for x in (-0.25, 0.25):
        m.cyl((x, 0.02, 0), (x, 0.02, 1.95), 0.025, 6, "IW_Prop_SteelGrey")
    m.panel((0, -0.01, 1.5), (1, 0, 0), (0, 0, 1), 0.6, 0.8, "IW_Sign_ParkingWhite", depth=0.015)
    return m


def address_plate():
    m = MB()
    m.panel((0, -0.012, 0.05), (1, 0, 0), (0, 0, 1), 0.40, 0.10, "IW_Sign_Address2", depth=0.01)
    return m


def pay_machine():
    """Coin-parking pay machine (精算機, W§4 I). U1 round 2: chamfered concrete base, bevelled cabinet, rain hood with a drip lip,
    LCD hood, coin / note slot bosses, change cup pocket, side louvres and a status lamp; the front texture is unchanged
    (IW_Sign_PayMachine, UV 0-1 over the 0.5 x 1.4 m front)."""
    m = MB()
    S.bev_box(m, (0, 0, 0.05), (0.62, 0.52, 0.1), "IW_Kerb_Concrete", bev=0.02)
    S.bev_box(m, (0, 0.01, 0.1 + 0.7), (0.5, 0.4, 1.4), "IW_Prop_SteelGrey", bev=0.012, top=True)
    y = -0.201
    m.face([(-0.238, y, 0.112), (0.238, y, 0.112), (0.238, y, 1.488), (-0.238, y, 1.488)], "IW_Sign_PayMachine",
           [(0.024, 0.009), (0.976, 0.009), (0.976, 0.991), (0.024, 0.991)])
    zt = lambda py: 1.5 - py / 1000.0 * 1.4   # noqa: E731  (texture row -> height)
    xt = lambda px: (px - 250) / 1000.0       # noqa: E731
    # LCD hood: a frame 18 mm proud around the display, deeper top
    za, zb = zt(380), zt(220)
    xa, xb = xt(60), xt(440)
    for c, sz in (((0, y - 0.02, zb + 0.012), (xb - xa + 0.05, 0.04, 0.024)), ((0, y - 0.009, za - 0.008), (xb - xa + 0.05, 0.018, 0.016)),
                  ((xa - 0.013, y - 0.009, (za + zb) / 2), (0.016, 0.018, zb - za)), ((xb + 0.013, y - 0.009, (za + zb) / 2), (0.016, 0.018, zb - za))):
        m.box(c, sz, "IW_Prop_PlasticBlack", bottom=True)
    # coin and note slot bosses, change cup pocket with a lip
    for py in (650, 730):
        m.box((0, y - 0.012, zt(py)), (0.3, 0.024, 0.05), "IW_Prop_SteelDark", bottom=True)
        m.box((0, y - 0.0245, zt(py)), (0.24, 0.002, 0.012), "IW_Pit_Dark")
    zc0, zc1 = zt(920), zt(820)
    m.box((0, y - 0.0015, (zc0 + zc1) / 2), (0.2, 0.003, zc1 - zc0), "IW_Pit_Dark")
    m.box((0, y - 0.015, zc1 + 0.01), (0.24, 0.03, 0.02), "IW_Prop_SteelDark", bottom=True)
    m.box((0, y - 0.015, zc0 - 0.01), (0.24, 0.03, 0.02), "IW_Prop_SteelDark", bottom=True)
    for sx in (-1, 1):
        m.box((sx * 0.11, y - 0.015, (zc0 + zc1) / 2), (0.02, 0.03, zc1 - zc0 + 0.04), "IW_Prop_SteelDark", bottom=True)
    # side louvres (5 slats on a dark backing, both sides, low)
    for sx in (-1, 1):
        x = sx * 0.251
        m.box((x, 0.05, 0.42), (0.002, 0.24, 0.2), "IW_Prop_PlasticBlack")
        for k in range(5):
            m.box((x + sx * 0.006, 0.05, 0.34 + k * 0.04), (0.012, 0.22, 0.012), "IW_Prop_SteelGrey", bottom=True)
    # rain hood: sloped bevelled slab, 0.12 over the front, drip lip
    S.bev_box(m, (0, -0.04, 1.535), (0.64, 0.6, 0.05), "IW_Prop_SteelGrey", bev=0.012, bev_bottom=True, bottom=True)
    m.box((0, -0.335, 1.508), (0.62, 0.012, 0.03), "IW_Prop_SteelGrey", bottom=True)
    # status lamp
    m.lathe((0.18, 0.12, 1.56), [(0.035, 0.0), (0.035, 0.02), (0.03, 0.045), (0.015, 0.06), (0.001, 0.063)], 10, "IW_Prop_Yellow", cap_top=False)
    contact_shadow(m, -0.31, 0.31, -0.26, 0.26, reach=0.18)
    return m


def lock_plate():
    m = MB()
    m.box((0, 0, 0.015), (0.36, 0.55, 0.03), "IW_Prop_SteelDark")
    # raised flap (locks the car): a tilted yellow-black plate
    a = math.radians(40)
    y0, z0 = 0.12, 0.03
    L = 0.24
    y1, z1 = y0 - L * math.cos(a), z0 + L * math.sin(a)
    m.quad2((-0.15, y0, z0), (0.15, y0, z0), (0.15, y1, z1), (-0.15, y1, z1), "IW_Stripe_YB", two_sided=True)
    m.box((0, 0.18, 0.06), (0.3, 0.1, 0.06), "IW_Prop_Yellow")
    return m


def post_box():
    """Red Japanese post box, square top (W§3.6). 〒 / POST only, no operator logo. U1 round 2: base plate and bevelled pedestal with a
    flange, bevelled body, the front texture on a door 4 mm proud with a dark seam, two letter slots with hoods, a lock, an overhanging
    hipped cap with a lip."""
    m = MB()
    R = "IW_Prop_PostRed"
    S.bev_box(m, (0, 0, 0.012), (0.36, 0.34, 0.024), "IW_Prop_SteelDark", bev=0.008)
    S.bev_box(m, (0, 0, 0.024 + 0.2), (0.24, 0.22, 0.4), R, bev=0.02)
    S.bev_box(m, (0, 0, 0.43), (0.32, 0.3, 0.03), R, bev=0.008, bev_bottom=True, bottom=True)
    S.bev_box(m, (0, 0, 0.44 + 0.41), (0.46, 0.4, 0.82), R, bev=0.018)
    # door: dark seam then the textured door 4 mm proud
    y = -0.2
    m.face([(-0.205, y - 0.001, 0.475), (0.205, y - 0.001, 0.475), (0.205, y - 0.001, 1.225), (-0.205, y - 0.001, 1.225)], "IW_Pit_Dark")
    S.bev_box(m, (0, y - 0.003, 0.85), (0.4, 0.006, 0.74), R, bev=0.002, top=True)
    m.face([(-0.2, y - 0.0065, 0.48), (0.2, y - 0.0065, 0.48), (0.2, y - 0.0065, 1.22), (-0.2, y - 0.0065, 1.22)], "IW_Sign_PostBox",
           [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # letter slots (texture row 120-200 of 1000 = the slot) with a hood each: left letters, right large items
    zs = 1.22 - 0.74 * 0.16
    for x0, x1 in ((-0.15, -0.01), (0.03, 0.15)):
        m.box(((x0 + x1) / 2, y - 0.008, zs), (x1 - x0, 0.004, 0.035), "IW_Pit_Dark")
        S.bev_box(m, ((x0 + x1) / 2, y - 0.025, zs + 0.03), (x1 - x0 + 0.03, 0.04, 0.018), R, bev=0.005, bottom=True)
    # lock and handle
    m.cyl((0.16, y - 0.006, 0.62), (0.16, y - 0.018, 0.62), 0.014, 10, "IW_Prop_Chrome")
    # cap: overhang 30 mm, lip, low hip
    S.bev_box(m, (0, 0, 1.275), (0.52, 0.46, 0.03), R, bev=0.01, bev_bottom=True, bottom=True)
    hx, hy, z0, z1 = 0.25, 0.22, 1.29, 1.32
    ridge = [(-0.08, 0, z1), (0.08, 0, z1)]
    m.face([(-hx, -hy, z0), (hx, -hy, z0), ridge[1], ridge[0]], R)
    m.face([(hx, hy, z0), (-hx, hy, z0), ridge[0], ridge[1]], R)
    m.face([(hx, -hy, z0), (hx, hy, z0), ridge[1]], R)
    m.face([(-hx, hy, z0), (-hx, -hy, z0), ridge[0]], R)
    contact_shadow(m, -0.18, 0.18, -0.17, 0.17, reach=0.15)
    return m


def garbage_net(colour="Green"):
    """Garbage collection point (W§5): folded net against the wall + printed schedule board on a post. U1 round 2: the net is a lumpy
    folded roll (12-sided, sagging) with a draped flap and a weighted hem rope, the board has an aluminium frame on a capped post."""
    m = MB()
    net = "IW_Prop_Net" + colour
    # folded net: three rolls lying on each other, radius and height wobbling along x
    for k, (y, z, r, x0, x1) in enumerate(((0.12, 0.09, 0.09, -0.56, 0.5), (0.0, 0.08, 0.08, -0.5, 0.56), (0.07, 0.22, 0.075, -0.38, 0.42))):
        n = 10
        rings = []
        for i in range(n + 1):
            u = i / n
            x = x0 + (x1 - x0) * u
            rr = r * (0.75 + 0.25 * math.sin(math.pi * u) + 0.08 * math.sin(7.3 * u + k))
            zz = z * (0.9 + 0.1 * math.sin(5.1 * u + 2 * k))
            rings.append([(x, y + rr * math.cos(2 * math.pi * j / 12), max(0.005, zz + rr * 0.9 * math.sin(2 * math.pi * j / 12)))
                          for j in range(12)])
        # rings around the x axis: orientation for loft (counter-clockwise seen from +x)
        S.loft_rings(m, rings, net, cap0=True, cap1=True, smooth=True)
    # draped flap over the front, sloping to the ground
    flap = [(-0.45, -0.07, 0.15), (0.35, -0.07, 0.15), (0.38, -0.2, 0.01), (-0.47, -0.22, 0.01)]
    m.quad2(*flap, net, two_sided=True)
    m.tube([(-0.47, -0.22, 0.012), (-0.05, -0.23, 0.012), (0.38, -0.2, 0.012)], 0.012, 6, "IW_Prop_NetBlue")
    # board on a post: round post with cap and base, aluminium frame around the printed sheet
    px, py = -0.65, 0.2
    m.cyl((px, py, 0), (px, py, 0.03), 0.05, 10, "IW_Prop_SteelGrey")
    m.cyl((px, py, 0), (px, py, 1.45), 0.024, 10, "IW_Prop_SteelGrey", cap1=False)
    m.lathe((px, py, 1.45), [(0.026, 0.0), (0.026, 0.01), (0.015, 0.025), (0.001, 0.03)], 10, "IW_Prop_PlasticBlack", cap_top=False)
    bw, bh, zc = 0.5, 0.38, 1.2
    m.panel((px, py - 0.03, zc), (1, 0, 0), (0, 0, 1), bw, bh, "IW_Sign_Garbage", depth=0.008, back_mat="IW_Prop_SteelGrey")
    for (cx, cz, sx, sz) in ((0, bh / 2 + 0.01, bw + 0.04, 0.02), (0, -bh / 2 - 0.01, bw + 0.04, 0.02), (-bw / 2 - 0.01, 0, 0.02, bh),
                             (bw / 2 + 0.01, 0, 0.02, bh)):
        S.bev_box(m, (px + cx, py - 0.033, zc + cz), (sx, 0.016, sz), "IW_Prop_Chrome", bev=0.004, bottom=True)
    for zz in (zc + 0.12, zc - 0.12):
        m.box((px, py - 0.012, zz), (0.07, 0.02, 0.03), "IW_Prop_SteelGrey", bottom=True)
    return m


# ------------------------------------------------------------------------------------------------ small furniture
def cone():
    """Traffic cone 0.7 m (U1 round 2): square base with chamfered corners and a raised collar, 16-sided smooth body with a rolled top
    lip and an open top, two reflective white bands 2 mm proud."""
    m = MB()
    pts = chamfer_rect(-0.19, 0.19, -0.19, 0.19, 0.05)
    prism_z(m, pts, 0.0, 0.03, "IW_Prop_PlasticBlack", top=True, bottom=False)
    m.lathe((0, 0, 0.03), [(0.17, 0.0), (0.165, 0.025), (0.155, 0.03)], 16, "IW_Prop_PlasticBlack", cap_top=False)
    rs = lambda z: 0.155 - (z - 0.06) * 0.19   # noqa: E731
    prof = [(rs(z), z - 0.06) for z in (0.06, 0.24, 0.33, 0.42, 0.5, 0.68)]
    mats = ["IW_Prop_ConeRed", "IW_Prop_ConeRed", "IW_Prop_PlasticWhite", "IW_Prop_ConeRed", "IW_Prop_ConeRed"]
    m.lathe((0, 0, 0.06), prof, 16, "IW_Prop_ConeRed", cap_top=False, mats=mats)
    for z0, z1 in ((0.4, 0.5),):
        m.lathe((0, 0, z0), [(rs(z0) + 0.002, 0.0), (rs(z1) + 0.002, z1 - z0)], 16, "IW_Prop_PlasticWhite", cap_top=False)
    rt = rs(0.68)
    m.lathe((0, 0, 0.68), [(rt, 0.0), (rt + 0.008, 0.008), (rt + 0.006, 0.02), (rt - 0.004, 0.022), (rt - 0.012, 0.012),
                           (rt - 0.014, -0.06)], 16, "IW_Prop_ConeRed", cap_top=False)
    return m


def orange_post():
    m = MB()
    m.cyl((0, 0, 0), (0, 0, 0.04), 0.13, 8, "IW_Prop_PlasticBlack")
    for z0, z1, mt in ((0.04, 0.55, "IW_Prop_Orange"), (0.55, 0.62, "IW_Prop_PlasticWhite"), (0.62, 0.68, "IW_Prop_Orange"),
                       (0.68, 0.75, "IW_Prop_PlasticWhite"), (0.75, 0.8, "IW_Prop_Orange")):
        m.cyl((0, 0, z0), (0, 0, z1), 0.04, 8, mt, cap1=(z1 >= 0.8))
    return m


def stone_bollard():
    m = MB()
    s, H = 0.22, 0.72
    m.box((0, 0, H / 2), (s, s, H), "IW_Prop_Granite", top=False)
    h = s / 2
    apex = (0, 0, H + 0.08)
    q = [(-h, -h, H), (h, -h, H), (h, h, H), (-h, h, H)]
    for i in range(4):
        m.face([q[i], q[(i + 1) % 4], apex], "IW_Prop_Granite")
    return m


class PlanterMB(MB):
    """Granite trough + the plants of the nature owner (nature_trees.planter_plants) joined into one mesh with their normals and vertex colours."""
    collider = {"center": [0.0, 0.365, 0.0], "size": [1.2, 0.73, 0.45]}      # as before GR-6: trough and shrubs, not the loose shoots

    def to_objects(self, name):
        import random
        import nature_lib as NL
        import nature_trees as NT
        stone = self.to_object(name)
        stone.data.uv_layers[0].name = "UVMap"                              # join() matches layers by name
        n = len(stone.data.loops)
        stone.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", [1.0] * (4 * n))
        nb = NL.MB()
        NT.planter_plants(nb, random.Random("nature:planter"))
        plants = nb.to_object(name + "_plants")
        import bpy
        bpy.ops.object.select_all(action="DESELECT")
        for o in (stone, plants):
            o.select_set(True)
        bpy.context.view_layer.objects.active = stone
        bpy.ops.object.join()
        return [stone]


def planter():
    """Granite trough planter 1.2 x 0.45 x 0.45 (GR-6): 50 mm walls with a chamfered rim, one corner knocked off, a dark band of splashed soil
    6 cm high at the foot, a recessed plinth (shadow gap), dry soil 6 cm below the rim; two dwarf azaleas that have grown over the edge, a gap with
    soil and dry leaves between them, weeds at the rim."""
    m = PlanterMB()
    Gm = "IW_Prop_Granite"
    S.bev_box(m, (0, 0, 0.02), (1.14, 0.39, 0.04), "IW_Prop_SteelDark", bev=0.005, top=False)
    hx, hy, t, b = 0.6, 0.225, 0.05, 0.012
    out = chamfer_rect(-hx, hx, -hy, hy, b)
    inn = chamfer_rect(-hx + t, hx - t, -hy + t, hy - t, b)
    out_top = chamfer_rect(-hx + b, hx - b, -hy + b, hy - b, b)
    inn_top = chamfer_rect(-hx + t - b, hx - t + b, -hy + t - b, hy - t + b, b)
    z0, z1 = 0.04, 0.45

    def chip(x, y):                 # the front right corner lost a piece the size of a hand
        d = math.hypot(x - hx, y + hy)
        return max(0.0, 0.05 - 0.42 * d)

    def ring(pts, z, chipped=False):
        """Outline with extra points near the chipped corner (every ring has the same number of points)."""
        res = []
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            for f in (0.0,) + ((0.06 / L, 0.12 / L, 1 - 0.12 / L, 1 - 0.06 / L) if L > 0.2 else ()):
                res.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, z))
        if chipped:
            res = [(x * (1 - 0.35 * chip(x, y)), y * (1 - 0.6 * chip(x, y)), z - chip(x, y)) for x, y, z in res]
        return res
    S.loft_rings(m, [ring(out, z0), ring(out, 0.10)], "IW_Lot_Soil", cap0=False, cap1=False)
    S.loft_rings(m, [ring(out, 0.10), ring(out, z1 - b, True), ring(out_top, z1, True)], Gm, cap0=False, cap1=False)
    # rim top between the outer and inner chamfers, inner walls down to the soil
    ot, it = ring(out_top, z1, True), ring(inn_top, z1, True)
    for i in range(len(ot)):
        j = (i + 1) % len(ot)
        m.face([ot[i], ot[j], it[j], it[i]], Gm)
    # inner walls face inwards (rings run clockwise)
    S.loft_rings(m, [ring(inn, 0.36)[::-1], ring(inn, z1 - b, True)[::-1], ring(inn_top, z1, True)[::-1]], Gm, cap0=False, cap1=False)
    # soil: a little higher under the shrubs, sunk in the gap
    nx, zs = 8, lambda u: 0.385 - 0.02 * math.exp(-((u - 0.52) / 0.12) ** 2) + 0.012 * math.sin(9 * u)  # noqa: E731
    x0, x1, y0, y1 = -hx + t, hx - t, -hy + t, hy - t
    for i in range(nx):
        a, c = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
        za, zc = zs(i / nx), zs((i + 1) / nx)
        m.face([(a, y0, za), (c, y0, zc), (c, y1, zc), (a, y1, za)], "IW_Lot_Soil")
    contact_shadow(m, -0.6, 0.6, -0.225, 0.225, reach=0.15)
    return m


def ac_unit():
    m = MB()
    m.box((0, 0, 0.36), (0.8, 0.29, 0.56), "IW_Prop_PlasticWhite")
    for x in (-0.3, 0.3):
        m.box((x, 0, 0.04), (0.06, 0.32, 0.08), "IW_Prop_SteelDark")
    m.disc((-0.12, -0.147, 0.37), (0, -1, 0), 0.2, 12, "IW_Prop_PlasticBlack")
    m.box((0.28, -0.146, 0.37), (0.16, 0.005, 0.44), "IW_Prop_SteelDark")
    m.tube([(0.32, 0.15, 0.3), (0.32, 0.3, 0.3), (0.32, 0.3, 1.2)], 0.025, 4, "IW_Prop_Beige")
    return m


def gas_cylinders(n=2):
    """LPG cylinders (50 kg, 0.37 m x 1.3 m) on a concrete pad (U1 round 2): lathe body with a domed shoulder and a foot ring, a
    protective collar around the valve with openings, valve and regulator, pigtail hoses to a wall manifold, a restraining chain."""
    m = MB()
    S.bev_box(m, (0, 0, 0.025), (0.9, 0.45, 0.05), "IW_Kerb_Concrete", bev=0.015)
    G, D = "IW_Prop_SteelGrey", "IW_Prop_SteelDark"
    xs = [-0.21 + 0.42 * k for k in range(n)] if n == 2 else [0.0]
    for x in xs:
        m.lathe((x, 0, 0.05), [(0.15, 0.0), (0.16, 0.0), (0.16, 0.07), (0.17, 0.075), (0.18, 0.09), (0.185, 0.12), (0.185, 0.95),
                               (0.175, 1.03), (0.15, 1.08), (0.11, 1.11), (0.07, 1.12)], 16, G, cap_top=True)
        # collar (protector ring) with two openings: four arc plates between posts
        zc0, zc1 = 1.12, 1.27
        for q in range(4):
            a0 = q * math.pi / 2 + 0.35
            a1 = a0 + math.pi / 2 - 0.7
            arc = [(x + 0.085 * math.cos(a0 + (a1 - a0) * i / 4), 0.085 * math.sin(a0 + (a1 - a0) * i / 4)) for i in range(5)]
            if q % 2 == 0:
                for (xa, ya), (xb, yb) in zip(arc[:-1], arc[1:]):
                    m.face([(xa, ya, zc0), (xb, yb, zc0), (xb, yb, zc1), (xa, ya, zc1)], G)
                    m.face([(xb, yb, zc0), (xa, ya, zc0), (xa, ya, zc1), (xb, yb, zc1)], G)
        m.lathe((x, 0, zc1 - 0.015), [(0.088, 0.0), (0.092, 0.0), (0.092, 0.015), (0.088, 0.015)], 16, G, cap_top=False)
        # valve, regulator, pigtail to the manifold
        m.cyl((x, 0, 1.12), (x, 0, 1.2), 0.02, 8, "IW_Prop_Chrome")
        m.cyl((x - 0.025, 0, 1.18), (x + 0.04, 0, 1.18), 0.012, 6, "IW_Prop_Chrome")
        m.lathe((x + 0.05, 0, 1.15), [(0.03, 0.0), (0.035, 0.02), (0.035, 0.05), (0.02, 0.065)], 10, D, cap_top=True, cap_bottom=True)
        m.tube([(x + 0.05, 0.01, 1.215), (x + 0.07, 0.12, 1.32), (x * 0.3, 0.2, 1.36)], 0.009, 6, "IW_Prop_PlasticBlack")
    # wall manifold + main pipe down the wall
    m.box((0, 0.2, 1.36), (0.3, 0.05, 0.05), D, bottom=True)
    m.tube([(0.15, 0.2, 1.36), (0.38, 0.2, 1.36), (0.38, 0.2, 0.3)], 0.014, 6, "IW_Prop_SteelGrey")
    # restraining chain across both cylinders (links as short tubes) + wall eyes
    pts = [(-0.44, 0.2, 0.85), (-0.3, -0.12, 0.84), (0.0, -0.17, 0.83), (0.3, -0.12, 0.84), (0.44, 0.2, 0.85)] if n == 2 else \
        [(-0.2, 0.2, 0.85), (-0.1, -0.17, 0.84), (0.1, -0.17, 0.84), (0.2, 0.2, 0.85)]
    m.tube(pts, 0.006, 4, "IW_Prop_Chrome")
    for x in (pts[0][0], pts[-1][0]):
        m.cyl((x, 0.23, 0.85), (x, 0.19, 0.85), 0.012, 6, "IW_Prop_Chrome")
    contact_shadow(m, -0.45, 0.45, -0.225, 0.225, reach=0.12)
    return m


def water_heater():
    """Heat-pump hot-water tank cabinet (貯湯タンク, 0.62 x 0.66 x 1.8 m; U1 round 2): rounded vertical corners (40 mm), a top cap with
    a small overhang, a recessed lower service panel with a seam, a badge, four anchor feet on a plinth, insulated pipes leaving
    low at the back side."""
    m = MB()
    B = "IW_Prop_Beige"
    hx, hy = 0.31, 0.33
    r = 0.04

    def rr(hx, hy, r, n=3):
        pts = []
        for cx, cy, a0 in ((hx - r, -hy + r, -90), (hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180)):
            for i in range(n + 1):
                a = math.radians(a0 + 90 * i / n)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return pts
    out = rr(hx, hy, r)
    S.loft_rings(m, [[(x, y, 0.1) for x, y in out], [(x, y, 1.74) for x, y in out]], B, cap0=False, cap1=False, smooth=True)
    cap = rr(hx + 0.01, hy + 0.01, r + 0.01)
    S.loft_rings(m, [[(x, y, 1.74) for x, y in cap], [(x, y, 1.79) for x, y in cap], [(x * 0.97, y * 0.97, 1.8) for x, y in cap]], B,
                 cap0=True, cap1=True, smooth=False)
    # plinth and feet
    S.bev_box(m, (0, 0, 0.09), (0.58, 0.62, 0.02), "IW_Prop_SteelDark", bev=0.005, bottom=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((sx * 0.25, sy * 0.27, 0.04), (0.08, 0.08, 0.08), "IW_Prop_SteelDark")
            m.box((sx * 0.25, sy * 0.27 + sy * 0.06, 0.005), (0.1, 0.06, 0.01), "IW_Prop_SteelDark", bottom=True)
    # front: lower service panel (recess seam), badge, upper seam
    y = -hy - 0.001
    m.face([(-0.25, y, 0.2), (0.25, y, 0.2), (0.25, y, 0.78), (-0.25, y, 0.78)], "IW_Prop_SteelDark")
    S.bev_box(m, (0, y - 0.004, 0.49), (0.49, 0.008, 0.57), B, bev=0.003)
    m.box((0, y - 0.0015, 1.2), (0.56, 0.003, 0.006), "IW_Prop_SteelDark")
    m.box((0, y - 0.003, 1.45), (0.18, 0.006, 0.06), "IW_Prop_SteelDark")
    m.box((-0.2, y - 0.012, 0.25), (0.05, 0.02, 0.03), "IW_Prop_SteelDark", bottom=True)
    # pipes: insulated (white) out of the back side, down and away
    for k, x in enumerate((0.12, 0.2, -0.15)):
        m.tube([(x, hy - 0.05, 0.3 + 0.07 * k), (x, hy + 0.12, 0.3 + 0.07 * k), (x, hy + 0.12, 0.02)], 0.022, 8, "IW_Prop_PlasticWhite")
    contact_shadow(m, -0.31, 0.31, -0.33, 0.33, reach=0.15)
    return m


def bicycle_rack(slots=6):
    m = MB()
    L = slots * 0.55
    for y in (-0.25, 0.25):
        m.box((0, y, 0.04), (L, 0.06, 0.08), "IW_Prop_SteelGrey")
    for k in range(slots):
        x = -L / 2 + 0.275 + k * 0.55
        arc = [(x, -0.3 + 0.6 * t / 6, 0.08 + 0.35 * math.sin(math.pi * t / 6)) for t in range(7)]
        m.tube(arc, 0.015, 4, "IW_Prop_SteelGrey")
    return m


def bicycle_shelter(bikes=0):
    m = MB()
    n = max(bikes, 5)
    L = n * 0.6 + 0.6
    nposts = int(L // 2.2) + 2
    for k in range(nposts):
        x = -L / 2 + 0.1 + k * (L - 0.2) / (nposts - 1)
        m.box((x, 0.85, 1.1), (0.08, 0.08, 2.2), "IW_Prop_SteelGrey")
        m.tube([(x, 0.85, 2.15), (x, 0.0, 2.1), (x, -0.95, 1.98)], 0.03, 4, "IW_Prop_SteelGrey")
    roof = [(-L / 2, -1.0, 1.98), (L / 2, -1.0, 1.98), (L / 2, 0.9, 2.2), (-L / 2, 0.9, 2.2)]
    m.quad2(*[(x, y, z + 0.04) for x, y, z in roof], "IW_Prop_Roof", two_sided=True)
    m.box((0, -1.0, 1.98), (L, 0.06, 0.08), "IW_Prop_SteelGrey")
    m.box((0, 0.9, 2.2), (L, 0.06, 0.08), "IW_Prop_SteelGrey")
    for k in range(bikes):
        x = -L / 2 + 0.6 + k * 0.6
        bicycle(m, at=(x, 0.0), rot=math.pi, lite=True)
    return m


def sliding_gate(width=3.0):
    m = MB()
    H = 1.2
    m.box((0, 0, 0.01), (width, 0.06, 0.02), "IW_Prop_SteelGrey")
    for z in (0.12, H - 0.03):
        m.box((0, 0, z), (width, 0.05, 0.05), "IW_Steel_Black", bottom=True)
    nb = int(width / 0.12)
    for k in range(nb + 1):
        x = -width / 2 + k * width / nb
        m.box((x, 0, (0.1 + H) / 2), (0.025, 0.025, H - 0.1), "IW_Steel_Black", top=False)
    for x in (-width / 2 + 0.2, width / 2 - 0.2):
        m.cyl((x - 0.02, 0, 0.06), (x + 0.02, 0, 0.06), 0.05, 8, "IW_Prop_SteelDark")
    return m


def gate_post():
    m = MB()
    m.box((0, 0, 0.7), (0.3, 0.3, 1.4), "IW_Kerb_Concrete")
    m.box((0, 0, 1.425), (0.36, 0.36, 0.05), "IW_Kerb_Concrete", bottom=True)
    return m


def chain_barrier(width=6.0):
    m = MB()
    for x in (-width / 2, width / 2):
        m.cyl((x, 0, 0), (x, 0, 0.8), 0.045, 8, "IW_Stripe_YB")
        m.cyl((x, 0, 0), (x, 0, 0.02), 0.12, 8, "IW_Prop_SteelDark")
    pts = [(-width / 2 + width * t / 12, 0, 0.72 - 0.3 * 4 * (t / 12) * (1 - t / 12)) for t in range(13)]
    m.tube(pts, 0.018, 4, "IW_Stripe_YB")
    return m


def stop_sign():
    """止まれ regulatory sign (W§5, review 2026-12-09): red inverted equilateral triangle, side 0.8 m, centre 2.45 m, on a 2.95 m pole;
    the triangle is real geometry (front IW_Sign_Stop with its texture UVs, back IW_Sign_Back)."""
    m = MB()
    r, H, zc, side = 0.035, 2.95, 2.45, 0.8      # lower apex at 1.99 m (walk under it on a pavement)
    m.cyl((0, 0, 0), (0, 0, H), r, 6, "IW_Prop_SteelGrey")
    h = side * math.sqrt(3) / 2
    y = -r - 0.02
    top = zc + h / 3                    # centroid at zc
    pts = [(-side / 2, y, top), (side / 2, y, top), (0.0, y, top - h)]
    # texture: triangle spans the full width, top edge at v = 0.5 + h_px / 2 (square canvas, triangle centred vertically)
    hv = math.sqrt(3) / 2
    v_top, v_bot = 0.5 + hv / 2, 0.5 - hv / 2
    m.face([pts[2], pts[1], pts[0]], "IW_Sign_Stop", [(0.5, v_bot), (1.0, v_top), (0.0, v_top)])
    back = [(p[0], y + 0.012, p[2]) for p in pts]
    m.face(back, "IW_Sign_Back", None)
    for i in range(3):
        j = (i + 1) % 3
        m.face([pts[i], pts[j], back[j], back[i]], "IW_Sign_Back", None)
    m.box((0, -r / 2 - 0.01, zc + 0.12), (0.06, r + 0.02, 0.04), "IW_Prop_SteelGrey")
    m.box((0, -r / 2 - 0.01, zc - 0.12), (0.06, r + 0.02, 0.04), "IW_Prop_SteelGrey")
    return m


def roadworks_barrier(width=1.8):
    """Road-works barrier (W§2.3 'visibly closed' main-road ends, review 2026-12-09): two yellow-black striped boards on two posts
    with black rubber feet, an amber flasher lamp on the left post. Front = -Y (towards the core)."""
    m = MB()
    for x in (-width / 2 + 0.1, width / 2 - 0.1):
        m.box((x, 0.0, 0.04), (0.14, 0.55, 0.08), "IW_Prop_PlasticBlack")
        m.box((x, 0.0, 0.52), (0.05, 0.05, 0.96), "IW_Prop_PlasticWhite")
    for z in (0.86, 0.46):
        m.box((0.0, -0.035, z), (width, 0.02, 0.2), "IW_Stripe_YB")
    x = -width / 2 + 0.1
    m.box((x, -0.02, 1.1), (0.16, 0.1, 0.18), "IW_Prop_PlasticBlack")
    m.disc((x, -0.072, 1.1), (0, -1, 0), 0.065, 12, "IW_Roadworks_Lamp", depth=0.0)
    return m


def roadworks_sign():
    """Road-closed stand (通行止め) for the road works: A-frame legs, the sign board, an amber flasher on top."""
    m = MB()
    for x in (-0.42, 0.42):
        m.cyl((x, -0.3, 0.0), (x, 0.0, 1.35), 0.02, 4, "IW_Steel_Galv")
        m.cyl((x, 0.3, 0.0), (x, 0.0, 1.35), 0.02, 4, "IW_Steel_Galv")
    m.panel((0, -0.03, 1.05), (1, 0, 0), (0, 0, 1), 0.9, 0.45, "IW_Sign_RoadClosed", depth=0.01)
    m.box((0, -0.0, 0.55), (0.9, 0.02, 0.15), "IW_Stripe_YB")
    m.box((0, 0.0, 1.38), (0.16, 0.1, 0.12), "IW_Prop_PlasticBlack")
    m.disc((0, -0.052, 1.38), (0, -1, 0), 0.055, 12, "IW_Roadworks_Lamp", depth=0.0)
    return m


# ------------------------------------------------------------------------------------------------ catalogue
def kit_defs():
    """kit name -> builder. Every `kit` in layout.props must be here."""
    return {
        **streets_cars.kit_defs(),          # cars: Tools/world/blender/streets_cars.py (upgrade 2026-12-09, vehicles owner)
        **streets_fill.kit_defs(),          # U2 fill props: Tools/world/blender/streets_fill.py (sheds, bins, benches, signs, ...)
        "Prop_Bicycle": lambda: bicycle(),
        "Prop_VendingMachine": lambda: vending("Red"),
        "Prop_VendingMachine_BinsR": lambda: vending("Red", bins=1),     # U1: group end with two recycle bins on kit +X
        "Prop_VendingMachine_BinsL": lambda: vending("Red", bins=-1),
        "Prop_TrafficSignalArm": lambda: traffic_signal_arm(5.25, 1),
        "Prop_PedSignal": ped_signal,
        "Prop_CurveMirror": lambda: curve_mirror(1),
        "Prop_CurveMirror_2": lambda: curve_mirror(2),
        "Prop_PSign": lambda: pole_sign(3.0, 2.45, 0.6, 0.76, "IW_Sign_P"),
        "Prop_PayMachine": pay_machine,
        "Prop_LockPlate": lock_plate,
        "Prop_StorePoleSign": lambda: store_pole_sign(8.0),
        "Prop_CrossingBarrier": lambda: crossing_barrier(5.0, 1),
        "Prop_CrossingBarrier_M": lambda: crossing_barrier(5.0, -1),
        "Prop_CrossingLights": crossing_lights,
        "Prop_PostBox": post_box,
        "Prop_GarbageNet": lambda: garbage_net("Green"),
        "Prop_SignRound": lambda: pole_sign(2.9, 2.5, 0.6, 0.6, "IW_Sign_RoundPedBike", disc=True),
        "Prop_SignDirection": lambda: pole_sign(4.3, 3.6, 1.6, 1.0, "IW_Sign_Dir0", r=0.07, depth=0.03),
        "Prop_SignVertical": lambda: pole_sign(3.5, 2.75, 0.32, 1.28, "IW_Sign_Vertical", r=0.05, depth=0.02),
        "Prop_AddressPlate": address_plate,
        "Prop_SlidingGate": lambda: sliding_gate(3.0),
        "Prop_GatePost": gate_post,
        "Prop_ChainBarrier": lambda: chain_barrier(6.0),
        "Prop_Cone": cone,
        "Prop_OrangePost": orange_post,
        "Prop_StoneBollard": stone_bollard,
        "Prop_Planter": planter,
        "Prop_ACUnit": ac_unit,
        "Prop_GasCylinder": lambda: gas_cylinders(2),
        "Prop_WaterHeater": water_heater,
        "Prop_NoticeBoard": lambda: two_post_board(1.2, 0.8, 1.4, "IW_Sign_Notice"),
        "Prop_InfoBoard": lambda: two_post_board(1.4, 1.0, 1.35, "IW_Sign_Info0", post_mat="IW_Lamp_Post_Green"),
        "Prop_ParkingSignWhite": parking_sign_white,
        "Prop_BicycleRack": lambda: bicycle_rack(6),
        "Prop_BicycleShelter": lambda: bicycle_shelter(0),
        "Prop_SignStop": stop_sign,
        "Prop_DetourBoard": detour_board,
        "Prop_RoadworksBarrier": roadworks_barrier,
        "Prop_RoadworksSign": roadworks_sign,
    }


COLLIDER_MAX_H = 2.2      # IwWorldConfig.PropColliderMaxHeight


def footprint_collider(ob):
    """Ground-level collider box of a kit object (review 2026-12-09): the bounds of the mesh clipped to z <= COLLIDER_MAX_H (every
    edge crossing that height adds its intersection point), so signal arms, mirror and sign heads and other overhead parts get no
    collider. Returned in the Unity kit-root frame (Blender (x, y, z) -> Unity (x, z, y), WORLD.md) as {center, size}, or None."""
    me = ob.data
    skip = {i for i, ms in enumerate(me.materials) if ms and ms.name.split(".")[0] == "IW_Contact_Shadow"}
    keep = set()
    for poly in me.polygons:
        if poly.material_index not in skip:
            keep.update(poly.vertices)
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    pts = [v for i, v in enumerate(vs) if v.z <= COLLIDER_MAX_H and i in keep]
    for e in me.edges:
        if e.vertices[0] not in keep or e.vertices[1] not in keep:
            continue
        a, b = vs[e.vertices[0]], vs[e.vertices[1]]
        if (a.z - COLLIDER_MAX_H) * (b.z - COLLIDER_MAX_H) < 0:
            t = (COLLIDER_MAX_H - a.z) / (b.z - a.z)
            pts.append(a + (b - a) * t)
    if not pts:
        return None
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    if hi[2] - lo[2] < 0.01 and (hi[0] - lo[0]) * (hi[1] - lo[1]) < 1e-4:
        return None
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    sz = [hi[i] - lo[i] for i in range(3)]
    r = lambda v: round(v, 4)  # noqa: E731
    return {"center": [r(c[0]), r(c[2]), r(c[1])], "size": [r(sz[0]), r(sz[2]), r(sz[1])]}


def kit_rot_x(facing):
    """World 2D direction of the kit's +X axis for a layout facing (rotation_euler.z = 180 - facing)."""
    rz = wlib.facing_to_rot_z(facing)
    return Vector((math.cos(rz), math.sin(rz)))


def nearest_road_dist(p, roads):
    return min(S.dist_to_polyline(p, r["polyline"]) - r["width"] / 2 for r in roads)


def vend_bin_side(L, p):
    """U1: recycle bins go beside the last machine of a layout vending group (not in wall recesses): +1 = kit +X, -1 = kit -X, 0 = none."""
    g = p.get("group")
    if not g or p.get("recess"):
        return 0
    grp = [q for q in L["props"] if q["kit"] == "Prop_VendingMachine" and q.get("group") == g]
    x = kit_rot_x(p["facing"])
    proj = {q["id"]: Vector((q["pos"][0], q["pos"][2])).dot(x) for q in grp}
    if proj[p["id"]] >= max(proj.values()) - 1e-6:
        return 1
    if len(grp) == 1:
        return 1
    return 0


def plan_instances(L, defs):
    """Per-prop FBX / material choice (colour, text, arm side and length, mirrors, bike count)."""
    roads = [r for r in L["roads"]]
    inst = {}
    extra = {}
    for p in L["props"]:
        k = p["kit"]
        fbx, mats = k, {}
        pos = Vector((p["pos"][0], p["pos"][2]))
        if k in ("Prop_KeiCar", "Prop_Minivan"):
            fbx, mats = streets_cars.plan_instance(p)      # vehicles owner decides body type and colour swap per layout car
        elif k in streets_fill.KITS:
            fbx, mats = streets_fill.plan_instance(p)      # U2: colour / text swaps of the fill props
        elif k == "Prop_Bicycle":
            mats["IW_Bike_Frame"] = "IW_Bike_Frame_%d" % (p.get("variant", 0) % len(S.BIKE_COLOURS))
        elif k == "Prop_VendingMachine":
            c = {"red": "Red", "blue_white": "BlueWhite", "white": "White"}.get(p.get("color", "red"), "Red")
            if c != "Red":
                mats = {"IW_Vend_Front_Red": "IW_Vend_Front_" + c, "IW_Vend_Body_Red": "IW_Vend_Body_" + c}
            side = vend_bin_side(L, p)
            if side:
                fbx = "Prop_VendingMachine_BinsR" if side > 0 else "Prop_VendingMachine_BinsL"
        elif k == "Prop_GarbageNet" and p.get("net_color") == "blue":
            mats["IW_Prop_NetGreen"] = "IW_Prop_NetBlue"
        elif k == "Prop_CurveMirror" and p.get("mirrors", 1) == 2:
            fbx = "Prop_CurveMirror_2"
        elif k == "Prop_TrafficSignalArm":
            arm = float(p.get("arm_length", 5.25))
            x = kit_rot_x(p["facing"])
            side = 1 if nearest_road_dist(pos + x * (arm - 0.55), roads) <= nearest_road_dist(pos - x * (arm - 0.55), roads) else -1
            fbx = "Prop_TrafficSignalArm" if (abs(arm - 5.25) < 1e-3 and side == 1) else \
                "Prop_TrafficSignalArm_%03d%s" % (int(round(arm * 100)), "" if side == 1 else "M")
            if fbx not in defs:
                extra[fbx] = (lambda a=arm, s=side: traffic_signal_arm(a, s))
        elif k == "Prop_CrossingBarrier":
            x = kit_rot_x(p["facing"])
            ln = float(p.get("length", 5.0))
            side = 1 if nearest_road_dist(pos + x * ln / 2, roads) <= nearest_road_dist(pos - x * ln / 2, roads) else -1
            fbx = "Prop_CrossingBarrier" if side == 1 else "Prop_CrossingBarrier_M"
        elif k == "Prop_BicycleShelter":
            b = int(p.get("bikes", 0))
            if b:
                fbx = "Prop_BicycleShelter_B%d" % b
                if fbx not in defs:
                    extra[fbx] = (lambda b=b: bicycle_shelter(b))
        elif k == "Prop_SignRound":
            t = p.get("text", "")
            if t in ("40", "30"):
                mats["IW_Sign_RoundPedBike"] = "IW_Sign_Round" + t
        elif k == "Prop_SignDirection":
            mats["IW_Sign_Dir0"] = "IW_Sign_Dir%d" % (p.get("variant", 0) % 3)
            if mats["IW_Sign_Dir0"] == "IW_Sign_Dir0":
                mats = {}
        elif k == "Prop_InfoBoard":
            v = p.get("variant", 0) % 3
            if v:
                mats["IW_Sign_Info0"] = "IW_Sign_Info%d" % v
        elif k == "Prop_AddressPlate":
            t = p.get("text", "")
            for ch in ("3", "6"):
                if ("本町%s丁目" % ch) in t:
                    mats["IW_Sign_Address2"] = "IW_Sign_Address" + ch
        if fbx != k or mats:
            inst[p["id"]] = {"kit": k, "fbx": KIT_REL + fbx + ".fbx", "materials": mats}
    return inst, extra


def instances_text(inst):
    """Content of Prop_Instances.json."""
    return json.dumps({"note": "streets owner (Tools/world/blender/streets_kit.py): per layout prop id, the FBX to use and "
                               "material swaps {slot: replacement}. Props not listed use Assets/Iwatsuki/Art/Kit/<kit>.fbx.",
                       "instances": inst}, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def write_instances(inst):
    with open(INSTANCES, "w", encoding="utf-8") as f:
        f.write(instances_text(inst))


def instances_only(check):
    """--instances / --check: Prop_Instances.json for the present layout, no meshes. Returns the exit code."""
    inst, extra = plan_instances(wlib.load_layout(), kit_defs())
    for n in sorted({os.path.basename(v["fbx"]) for v in inst.values()}):
        if not os.path.exists(os.path.join(KIT, n)):
            print("[streets] Prop_Instances.json: FAIL no such kit piece %s: run the whole script" % n)
            return 1
    old = json.load(open(INSTANCES, encoding="utf-8"))["instances"] if os.path.exists(INSTANCES) else {}
    diff = sorted(k for k in set(old) | set(inst) if old.get(k) != inst.get(k))
    if not check:
        write_instances(inst)
        print("[streets] Prop_Instances.json: %d props, %d changed %s" % (len(inst), len(diff), " ".join(diff[:12])))
        return 0
    same = os.path.exists(INSTANCES) and open(INSTANCES, encoding="utf-8").read() == instances_text(inst)
    print("[streets] Prop_Instances.json: " + ("PASS, %d props as the layout gives them" % len(inst) if same else
          "FAIL stale, differs from the layout for %d props (%s): run streets_kit.py --instances" % (len(diff), " ".join(diff[:12]))))
    return 0 if same else 1


def build(only=None):
    """Build every kit FBX; returns {name: tris}. Writes Prop_Instances.json."""
    L = wlib.load_layout()
    defs = kit_defs()
    used = {p["kit"] for p in L["props"]}
    missing = sorted(used - set(defs))
    if missing:
        raise SystemExit("kit names in the layout without a builder: %s" % missing)
    inst, extra = plan_instances(L, defs)
    allb = dict(defs)
    allb.update(extra)
    tris = {}
    mats_used = set()
    cpath = os.path.join(KIT, "Prop_Colliders.json")
    colliders = {}
    if only and os.path.exists(cpath):
        colliders = json.load(open(cpath, encoding="utf-8")).get("colliders", {})
    for name in sorted(allb):
        if only and name not in only:
            continue
        S.clear_objects()
        m = allb[name]()
        if hasattr(m, "to_objects"):
            # U1 (lead): LOD hook. to_objects(name) -> [<name>_LOD0, <name>_LOD1, ...] mesh objects; Unity's importer builds an
            # LODGroup from the _LODn suffixes. Collider from LOD0; the tri count / budget is LOD0's.
            obs = m.to_objects(name)
            ob = obs[0]
            mats_used.update(m.mats)
            colliders[name] = getattr(m, "collider", None) or footprint_collider(ob)    # cars: body box without mirrors (review NIT 8)
            S.export(obs, os.path.join(KIT, name + ".fbx"))
            tris[name] = wlib.tri_count([ob])
            wlib.log("kit", name, tris[name], "tris (LOD0),", [wlib.tri_count([o]) for o in obs[1:]], "lower LODs")
            continue
        ob = m.to_object(name)
        mats_used.update(m.mats)
        colliders[name] = footprint_collider(ob)
        tris[name] = S.export([ob], os.path.join(KIT, name + ".fbx"))
        wlib.log("kit", name, tris[name], "tris")
    # material swaps must exist in the registry
    for v in inst.values():
        mats_used.update(v["materials"].values())
    write_instances(inst)
    with open(cpath, "w", encoding="utf-8") as f:
        json.dump({"note": "streets owner (Tools/world/blender/streets_kit.py footprint_collider): per kit FBX the one BoxCollider of "
                           "the Unity kit prefab, in the kit-root frame (Unity axes: x, y up, z; origin = footprint centre at ground): "
                           "the mesh bounds clipped to y <= %.1f m, so overhead parts (signal arms, mirror / sign heads) never block. "
                           "null = no collider." % COLLIDER_MAX_H,
                   "max_height": COLLIDER_MAX_H, "colliders": colliders}, f, indent=1, sort_keys=True)
        f.write("\n")
    S.clear_objects()
    return tris, mats_used


if __name__ == "__main__":
    if "--check" in sys.argv or "--instances" in sys.argv:
        sys.exit(instances_only("--check" in sys.argv))
    wlib.reset_scene()
    t, mu = build()
    print("[streets] kit pieces:", len(t), "max tris:", max(t.values()))
