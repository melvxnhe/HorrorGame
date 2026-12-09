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
from mathutils import Vector  # noqa: E402

KIT = wlib.KIT_DIR
KIT_REL = "Assets/Iwatsuki/Art/Kit/"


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
    """Mamachari with a front basket, standing on its rear stand. Front wheel at -Y."""
    m = m or MB()
    c, s = math.cos(rot), math.sin(rot)

    def P(x, y, z):
        return (at[0] + x * c - y * s, at[1] + x * s + y * c, z)
    F = "IW_Bike_Frame"
    seg = 8 if lite else 12
    sides = 3 if lite else 4
    R = 0.33
    for yw in (-0.56, 0.56):
        ring = [P(0, yw + R * math.cos(2 * math.pi * k / seg), R + R * math.sin(2 * math.pi * k / seg)) for k in range(seg + 1)]
        m.tube(ring, 0.022, sides, "IW_Prop_Rubber")
        if not lite:
            m.cyl(P(-0.05, yw, R), P(0.05, yw, R), 0.03, 4, "IW_Prop_Chrome")
    tubes = [
        [(0, -0.42, 0.98), (0, -0.36, 0.72), (0, -0.2, 0.45), (0, 0.0, 0.3)],   # step-through down tube
        [(0, 0.0, 0.3), (0, 0.16, 0.86)],                                        # seat tube
        [(0, 0.0, 0.3), (0, 0.56, R)],                                           # chain stay
        [(0, 0.12, 0.72), (0, 0.56, R)],                                         # seat stay
        [(0, -0.42, 0.98), (0, -0.56, R)],                                       # fork
        [(0, -0.42, 0.98), (0, -0.40, 1.08)],                                    # stem
        [(-0.28, -0.30, 1.06), (-0.12, -0.38, 1.08), (0.12, -0.38, 1.08), (0.28, -0.30, 1.06)],  # swept-back bar
        [(0, 0.56, R), (0.0, 0.62, 0.0)],                                        # stand
    ]
    for t in tubes:
        m.tube([P(*q) for q in t], 0.018, sides, F if t[0][0] == 0 else "IW_Prop_Chrome")
    m.box(P(0, 0.16, 0.9), (0.14, 0.26, 0.06), "IW_Prop_PlasticBlack", rot_z=rot)       # saddle
    m.box(P(0, 0.62, 0.76), (0.16, 0.34, 0.03), "IW_Prop_Chrome", rot_z=rot)           # rear carrier
    m.box(P(0.04, 0.26, 0.36), (0.01, 0.5, 0.12), "IW_Prop_PlasticBlack", rot_z=rot)   # chain case
    # front basket (wire mesh, cutout)
    bc, bw, bd, bh = P(0, -0.66, 0.98), 0.36, 0.28, 0.22
    if lite:
        m.box(bc, (bw, bd, bh), "IW_Prop_Chrome", rot_z=rot)
    else:
        m.box(bc, (bw, bd, bh), "IW_Prop_Basket", rot_z=rot, bottom=True, top=False)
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
    m = MB()
    m.box((0, 0, 0.05), (0.6, 0.5, 0.1), "IW_Kerb_Concrete")
    m.box((0, 0, 0.1 + 0.7), (0.5, 0.4, 1.4), "IW_Prop_SteelGrey",
          mats={"front": ("IW_Sign_PayMachine", [(0, 0), (1, 0), (1, 1), (0, 1)])})
    m.box((0, -0.04, 1.55), (0.66, 0.56, 0.05), "IW_Prop_PlasticBlack", bottom=True)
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
    """Red Japanese post box, square top (W§3.6). 〒 / POST only, no operator logo."""
    m = MB()
    m.box((0, 0, 0.22), (0.26, 0.26, 0.44), "IW_Prop_PostRed")
    m.box((0, 0, 0.44 + 0.41), (0.46, 0.4, 0.82), "IW_Prop_PostRed",
          mats={"front": ("IW_Sign_PostBox", [(0, 0), (1, 0), (1, 1), (0, 1)])})
    m.box((0, 0, 1.28), (0.52, 0.46, 0.04), "IW_Prop_PostRed", bottom=True)
    return m


def garbage_net(colour="Green"):
    """Garbage collection point (W§5): folded net against the wall + printed schedule board on a post."""
    m = MB()
    net = "IW_Prop_Net" + colour
    m.box((0, 0.1, 0.1), (1.1, 0.35, 0.2), net)
    m.box((0.2, 0.12, 0.24), (0.6, 0.25, 0.1), net)
    m.cyl((-0.65, 0.2, 0), (-0.65, 0.2, 1.45), 0.025, 6, "IW_Prop_SteelGrey")
    m.panel((-0.65, 0.17, 1.2), (1, 0, 0), (0, 0, 1), 0.5, 0.38, "IW_Sign_Garbage", depth=0.01)
    return m


# ------------------------------------------------------------------------------------------------ small furniture
def cone():
    m = MB()
    m.box((0, 0, 0.02), (0.38, 0.38, 0.04), "IW_Prop_PlasticBlack")
    rs = lambda z: 0.16 - (z - 0.04) * 0.19   # noqa: E731
    for z0, z1, mt in ((0.04, 0.33, "IW_Prop_ConeRed"), (0.33, 0.5, "IW_Prop_PlasticWhite"), (0.5, 0.7, "IW_Prop_ConeRed")):
        m.cyl((0, 0, z0), (0, 0, z1), rs(z0), 8, mt, r1=rs(z1), cap1=(z1 > 0.6))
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


def planter():
    m = MB()
    m.box((0, 0, 0.225), (1.2, 0.45, 0.45), "IW_Prop_Granite", top=False)
    m.box((0, 0, 0.4), (1.1, 0.35, 0.02), "IW_Lot_Soil", top=True)
    for k, x in enumerate((-0.4, -0.13, 0.14, 0.41)):
        m.cyl((x, 0, 0.4), (x, 0, 0.68), 0.18, 6, "IW_Prop_Foliage", r1=0.07)
        m.box((x + 0.05, -0.08, 0.66), (0.08, 0.08, 0.06), "IW_Prop_Flowers")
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
    m = MB()
    m.box((0, 0, 0.025), (0.9, 0.45, 0.05), "IW_Kerb_Concrete")
    for k in range(n):
        x = -0.21 + 0.42 * k if n == 2 else 0
        m.cyl((x, 0, 0.05), (x, 0, 1.0), 0.18, 10, "IW_Prop_SteelGrey", cap1=False)
        m.cyl((x, 0, 1.0), (x, 0, 1.12), 0.18, 10, "IW_Prop_SteelGrey", r1=0.1)
        m.cyl((x, 0, 1.12), (x, 0, 1.25), 0.1, 8, "IW_Prop_SteelDark")
    m.tube([(-0.4, 0.15, 0.8), (0, 0.0, 0.78), (0.4, 0.15, 0.8)], 0.008, 3, "IW_Prop_Chrome")
    return m


def water_heater():
    m = MB()
    m.box((0, 0, 0.9), (0.62, 0.66, 1.8), "IW_Prop_Beige")
    m.box((0, -0.334, 1.45), (0.35, 0.01, 0.2), "IW_Prop_SteelDark")
    m.box((0, 0, 0.04), (0.66, 0.7, 0.08), "IW_Prop_SteelDark")
    m.tube([(0.2, 0.33, 0.3), (0.2, 0.45, 0.3), (0.2, 0.45, 0.0)], 0.02, 4, "IW_Prop_PlasticWhite")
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
        ob = m.to_object(name)
        mats_used.update(m.mats)
        colliders[name] = footprint_collider(ob)
        tris[name] = S.export([ob], os.path.join(KIT, name + ".fbx"))
        wlib.log("kit", name, tris[name], "tris")
    # material swaps must exist in the registry
    for v in inst.values():
        mats_used.update(v["materials"].values())
    with open(os.path.join(KIT, "Prop_Instances.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "streets owner (Tools/world/blender/streets_kit.py): per layout prop id, the FBX to use and "
                           "material swaps {slot: replacement}. Props not listed use Assets/Iwatsuki/Art/Kit/<kit>.fbx.",
                   "instances": inst}, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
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
    wlib.reset_scene()
    t, mu = build()
    print("[streets] kit pieces:", len(t), "max tris:", max(t.values()))
