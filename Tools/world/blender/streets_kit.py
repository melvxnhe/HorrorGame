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


# ------------------------------------------------------------------------------------------------ cars (W§5 'Cars')
def car(kind="kei_a"):
    m = MB()
    B, G, T, P = "IW_Car_Body", "IW_Car_Glass", "IW_Car_Trim", "IW_Car_Parts"
    if kind == "minivan":
        L, Wd, wr, wb = 4.7, 1.70, 0.32, 1.45
        low = [(-2.25, 0.24), (2.25, 0.24), (2.35, 0.36), (2.35, 1.02), (2.3, 1.05), (-1.5, 1.05), (-2.1, 0.97),
               (-2.33, 0.82), (-2.35, 0.36)]
        gh = [(-1.5, 1.05), (2.32, 1.05), (2.32, 1.72), (2.2, 1.85), (-0.8, 1.85), (-0.95, 1.78)]
        plate_uv = (0.5, 0.0, 1.0, 0.5)
        ghm = None
    elif kind == "kei_b":
        L, Wd, wr, wb = 3.4, 1.475, 0.28, 1.2
        low = [(-1.62, 0.22), (1.62, 0.22), (1.70, 0.32), (1.70, 0.96), (1.64, 0.98), (-1.0, 0.98), (-1.56, 0.91),
               (-1.69, 0.8), (-1.70, 0.32)]
        gh = [(-1.0, 0.98), (1.66, 0.98), (1.62, 1.22), (1.22, 1.55), (-0.38, 1.56), (-0.55, 1.52)]
        plate_uv = (0.0, 0.0, 0.5, 0.5)
        ghm = [None, B, G, B, B, G]
    else:
        L, Wd, wr, wb = 3.4, 1.475, 0.28, 1.2
        low = [(-1.62, 0.22), (1.62, 0.22), (1.70, 0.32), (1.70, 0.98), (1.66, 1.0), (-1.02, 1.0), (-1.58, 0.93),
               (-1.69, 0.82), (-1.70, 0.32)]
        gh = [(-1.02, 1.0), (1.68, 1.0), (1.68, 1.62), (1.6, 1.72), (-0.6, 1.72), (-0.74, 1.67)]
        plate_uv = (0.0, 0.0, 0.5, 0.5)
        ghm = None
    hw = Wd / 2
    ghm = ghm if kind == "kei_b" else [None, G, B, B, B, G]
    # lower body: bottom edge dark trim, the belt-line edge under the cabin skipped, the rest body colour
    zbot, zbelt = low[0][1], gh[0][1]
    lm = []
    for i in range(len(low)):
        (ya, za), (yb_, zb_) = low[i], low[(i + 1) % len(low)]
        lm.append(T if za == zbot and zb_ == zbot else (None if za == zbelt and zb_ == zbelt and min(ya, yb_) <= gh[0][0] + 1e-6
                                                         and max(ya, yb_) >= gh[1][0] - 0.1 else B))
    prism_x(m, low, -hw, hw, B, lm)
    # cabin (greenhouse), slightly narrower: windscreen and rear glass, roof in body colour, side glass on the caps
    gw = hw - 0.05
    prism_x(m, gh, -gw, gw, G, ghm)
    yb = (gh[0][0] + gh[1][0]) * 0.5 - 0.15
    zb = gh[0][1]

    def top_z(y):
        best = zb
        for i in range(1, len(gh)):
            (ya, za), (yb2, zb2) = gh[i], gh[(i + 1) % len(gh)]
            lo, hi = min(ya, yb2), max(ya, yb2)
            if lo <= y <= hi and hi - lo > 1e-6:
                best = max(best, za + (zb2 - za) * (y - ya) / (yb2 - ya))
        return best
    # B and D pillars (body colour, just outside the side glass)
    for x in (-gw - 0.004, gw + 0.004):
        sgn = 1 if x > 0 else -1
        for y0, y1 in ((yb - 0.07, yb + 0.07), (gh[1][0] - 0.26, gh[1][0] - 0.02)):
            p = [(x, y0, zb), (x, y1, zb), (x, y1, top_z(y1) - 0.01), (x, y0, top_z(y0) - 0.01)]
            m.face(p if sgn > 0 else list(reversed(p)), B)
    # bumpers, lights, blank plates (no badges, no numbers)
    yf, yr = -L / 2, L / 2
    m.box((0, yf - 0.03, 0.34), (Wd - 0.04, 0.08, 0.22), T)
    m.box((0, yr + 0.03, 0.34), (Wd - 0.04, 0.08, 0.22), T)
    zl = low[-1][1] - 0.02
    for sx in (-1, 1):
        m.panel((sx * (hw - 0.17), yf - 0.004, zl), (1, 0, 0), (0, 0, 1), 0.24, 0.12, P, uv=(0.02, 0.52, 0.48, 0.98))
        m.panel((sx * (hw - 0.1), yr + 0.004, 0.95 if kind != "kei_b" else 0.85), (-1, 0, 0), (0, 0, 1), 0.12, 0.3, P,
                uv=(0.52, 0.52, 0.98, 0.98))
    m.panel((0, yf - 0.075, 0.38), (1, 0, 0), (0, 0, 1), 0.33, 0.165, P, uv=plate_uv)
    m.panel((0, yr + 0.075, 0.55), (-1, 0, 0), (0, 0, 1), 0.33, 0.165, P, uv=plate_uv)
    # mirrors, sill trim, door seams and handles, grille
    for sx in (-1, 1):
        m.box((sx * (hw + 0.07), gh[0][0] + 0.12, zb + 0.08), (0.12, 0.05, 0.1), B)
        m.box((sx * (hw + 0.07), gh[0][0] + 0.09, zb + 0.02), (0.03, 0.03, 0.05), T)
        x = sx * (hw + 0.002)
        q = [(x, -L / 2 + 0.12, 0.23), (x, L / 2 - 0.12, 0.23), (x, L / 2 - 0.12, 0.33), (x, -L / 2 + 0.12, 0.33)]
        m.face(q if sx > 0 else q[::-1], T)
        seams = [gh[0][0] + 0.12, yb, yb + (1.0 if kind != "minivan" else 1.45)]
        for ys in seams:
            q = [(x, ys - 0.006, 0.34), (x, ys + 0.006, 0.34), (x, ys + 0.006, zb - 0.01), (x, ys - 0.006, zb - 0.01)]
            m.face(q if sx > 0 else q[::-1], T)
        for ys in seams[1:]:
            m.box((sx * (hw + 0.008), ys - 0.12, zb - 0.13), (0.016, 0.13, 0.03), T)
    m.panel((0, yf - 0.003, zl - 0.17), (1, 0, 0), (0, 0, 1), Wd - 0.5, 0.12, T)
    for y in (-wb, wb):
        for sx in (-1, 1):
            wheel(m, hw, y, wr, sx, sides=14)
    return m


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
def traffic_signal_arm(arm=5.25, side=1):
    """Pole with a horizontal arm (+X, or -X when side=-1) and a horizontal 3-lamp head facing -Y.
    Lenses left to right as seen by the driver: green, amber, red (Japan)."""
    m = MB()
    H = 6.0
    m.cyl((0, 0, 0), (0, 0, H), 0.11, 10, "IW_Prop_SteelGrey", r1=0.09)
    m.cyl((0, 0, 5.45), (side * arm, 0, 5.45), 0.06, 6, "IW_Prop_SteelGrey", r1=0.045)
    m.cyl((0, 0, 4.6), (side * arm * 0.4, 0, 5.43), 0.03, 4, "IW_Prop_SteelGrey")  # brace
    hx = side * (arm - 0.55)
    hz = 5.12
    m.box((hx, 0.0, hz), (1.25, 0.26, 0.42), "IW_Signal_Housing", bottom=True)
    m.box((hx, 0.0, hz + 0.25), (0.04, 0.04, 0.12), "IW_Prop_SteelGrey")
    for k, nm in enumerate(("IW_Signal_Green_On", "IW_Signal_Amber_Off", "IW_Signal_Red_Off")):
        x = hx + (-0.4 + 0.4 * k)
        m.disc((x, -0.135, hz), (0, -1, 0), 0.15, 12, nm)
        m.box((x, -0.27, hz + 0.17), (0.34, 0.27, 0.02), "IW_Signal_Housing", bottom=True)   # visor
    m.box((hx, 0.16, hz), (1.4, 0.03, 0.56), "IW_Prop_PlasticBlack", bottom=True)          # back plate
    return m


def ped_signal():
    m = MB()
    m.cyl((0, 0, 0), (0, 0, 3.4), 0.08, 8, "IW_Prop_SteelGrey")
    m.box((0, -0.2, 2.9), (0.44, 0.24, 0.92), "IW_Signal_Housing", bottom=True)
    m.box((0, -0.06, 2.9), (0.1, 0.1, 0.3), "IW_Prop_SteelGrey")
    for z, nm in ((3.12, "IW_PedSignal_Red_On"), (2.68, "IW_PedSignal_Green_Off")):
        m.panel((0, -0.322, z), (1, 0, 0), (0, 0, 1), 0.38, 0.38, nm)
        m.box((0, -0.43, z + 0.2), (0.42, 0.22, 0.02), "IW_Signal_Housing", bottom=True)
    return m


def curve_mirror(n=1):
    m = MB()
    H = 3.3
    m.cyl((0, 0, 0), (0, 0, H), 0.038, 8, "IW_Prop_Orange")
    z = 2.85
    yaws = [0.0] if n == 1 else [-0.45, 0.45]
    if n == 2:
        m.cyl((-0.55, 0, z + 0.45), (0.55, 0, z + 0.45), 0.03, 6, "IW_Prop_Orange")
    for k, yaw in enumerate(yaws):
        ox = 0.0 if n == 1 else (-0.55 if k == 0 else 0.55)
        nrm = Vector((math.sin(yaw), -math.cos(yaw), -0.08)).normalized()
        c = Vector((ox, 0, z)) + nrm * 0.12
        m.disc(c, nrm, 0.4, 16, "IW_Prop_Mirror", depth=0.08, rim_mat="IW_Prop_Orange")
        m.disc(c - nrm * 0.01, nrm, 0.45, 16, "IW_Prop_Orange")  # rim ring behind the glass edge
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
def vending(front="Red"):
    m = MB()
    w, d, h = 1.0, 0.78, 1.83
    m.box((0, 0, h / 2), (w, d, h), "IW_Vend_Body_" + front,
          mats={"front": ("IW_Vend_Front_" + front, [(0, 0), (1, 0), (1, 1), (0, 1)])})
    m.box((0, -0.05, h + 0.03), (w + 0.04, d + 0.02, 0.06), "IW_Vend_Body_" + front)
    m.box((0, 0, 0.03), (w - 0.04, d - 0.04, 0.06), "IW_Prop_PlasticBlack")
    return m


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
    m.cyl((0, 0, 0), (0, 0, H), r, 6, "IW_Prop_SteelGrey")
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
        "Prop_KeiCar": lambda: car("kei_a"),
        "Prop_KeiCar_B": lambda: car("kei_b"),
        "Prop_Minivan": lambda: car("minivan"),
        "Prop_Bicycle": lambda: bicycle(),
        "Prop_VendingMachine": lambda: vending("Red"),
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
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    pts = [v for v in vs if v.z <= COLLIDER_MAX_H]
    for e in me.edges:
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
            if k == "Prop_KeiCar" and p.get("variant", 0) % 2 == 1:
                fbx = "Prop_KeiCar_B"
            if p.get("color"):
                mats["IW_Car_Body"] = S.car_body_mat(p["color"])
        elif k == "Prop_Bicycle":
            mats["IW_Bike_Frame"] = "IW_Bike_Frame_%d" % (p.get("variant", 0) % len(S.BIKE_COLOURS))
        elif k == "Prop_VendingMachine":
            c = {"red": "Red", "blue_white": "BlueWhite", "white": "White"}.get(p.get("color", "red"), "Red")
            if c != "Red":
                mats = {"IW_Vend_Front_Red": "IW_Vend_Front_" + c, "IW_Vend_Body_Red": "IW_Vend_Body_" + c}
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
