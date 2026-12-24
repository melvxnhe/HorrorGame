"""cafe_kits.py - the café's kit pieces (one FBX each in Assets/Iwatsuki/Art/Kit/Cafe_*.fbx): every interactable of CD§7, the movable
chairs and the scene-state props (A-board, plaques, shutters, caution sign, wet strips, switch fixtures). Owner: café modeller.

Kit frame (WORLD.md): Blender X right seen from the front, Y back, Z up; the front faces -Y. Origins:
  - hinged leaves (doors, gate, lockers, fridge doors): the hinge at the bottom of the leaf, the leaf runs along +X, thickness
    centred on Y = 0. GameAssembler.Cafe puts DoorHinged on the root, so the root pivot is the hinge.
  - sliding leaves: bottom centre of the leaf, thickness centred on Y = 0.
  - drawers: bottom centre of the front face; the front is at Y <= 0, the body runs to +Y.
  - wall-hung things (boards, switch plates): bottom centre of the back face, the back on Y = 0, the front towards -Y.
  - flat things (paper, newspaper, keys): centre of the underside, lying on Z = 0, the text up and readable from the front.
  - furniture and floor props: centre of the footprint on the floor.
Every kit returns {object name: (MB, location)}; vertices are relative to the object's location (only Cafe_Switch has a second
object, its Toggle, whose origin is the rocker pivot so LightSwitch.toggle can rotate it).
"""
import math

import cafe_geo as G
from cafe_lib import MB, box, cyl, lm_key, norm, sphere


def _sign(mb, center, axis, w, h, mat, atlas, cell):
    G.sign_quad(mb, center, axis, w, h, mat, G.cellr(atlas, cell), flip=True)    # kit frame is not mirrored


def _lever(mb, x, z, t, both=True, mat="IW_Cafe_Stainless", sides=None):
    """Lever handle at (x, z) on a leaf of thickness t, the lever pointing back towards the hinge (-X)."""
    for s in sides or ((-1, 1) if both else (-1,)):
        y0 = s * t / 2
        y1 = y0 + s * 0.06
        box(mb, x - 0.025, x + 0.025, min(y0, y0 + s * 0.008), max(y0, y0 + s * 0.008), z - 0.035, z + 0.035, mat)    # rose
        cyl(mb, x, z, min(y0, y1), max(y0, y1), 0.009, mat, n=6, axis="y")
        box(mb, x - 0.12, x + 0.01, min(y1, y1 - s * 0.018), max(y1, y1 - s * 0.018), z - 0.01, z + 0.01, mat)


# ================================================================================================ hinged leaves
def door_staff():
    """Staff door (CD§7: ribbed glass panel): walnut leaf 0.86 x 2.03, ribbed glass vision panel, kick plate, STAFF ONLY plate
    on the guest side (+Y here: the door faces the corridor, its back faces the floor)."""
    m = MB(); w, h, t = 0.96, 2.03, 0.042                   # review D1: 0.96 wide (opening 0.98)
    gx0, gx1, gz0, gz1 = 0.24, 0.70, 1.05, 1.85
    # leaf with a glazed hole: four rails around the glass
    box(m, 0, w, -t / 2, t / 2, 0, gz0, "IW_Cafe_Walnut")
    box(m, 0, w, -t / 2, t / 2, gz1, h, "IW_Cafe_Walnut")
    box(m, 0, gx0, -t / 2, t / 2, gz0, gz1, "IW_Cafe_Walnut", skip="zZ")
    box(m, gx1, w, -t / 2, t / 2, gz0, gz1, "IW_Cafe_Walnut", skip="zZ")
    box(m, gx0, gx1, -0.004, 0.004, gz0, gz1, "IW_Cafe_GlassRibbed", skip="xXzZ")
    for s in (-1, 1):                                  # black beads round the glass
        y = s * (t / 2 + 0.004)
        for (a, b, c, d) in ((gx0 - 0.02, gx1 + 0.02, gz0 - 0.02, gz0), (gx0 - 0.02, gx1 + 0.02, gz1, gz1 + 0.02),
                             (gx0 - 0.02, gx0, gz0, gz1), (gx1, gx1 + 0.02, gz0, gz1)):
            box(m, a, b, min(y, y - s * 0.008), max(y, y - s * 0.008), c, d, "IW_Cafe_SteelBlack")
        box(m, 0.03, w - 0.03, min(s * t / 2, s * (t / 2 + 0.002)), max(s * t / 2, s * (t / 2 + 0.002)), 0.02, 0.25, "IW_Cafe_Stainless")
    _lever(m, w - 0.07, 1.0, t)
    _sign(m, (w / 2, t / 2 + 0.003, 1.54), "+y", 0.24, 0.06, "IW_Cafe_SignsFlat", "signs", "staff_only")
    box(m, w / 2 - 0.13, w / 2 + 0.13, t / 2, t / 2 + 0.002, 1.505, 1.575, "IW_Cafe_SteelBlack")
    return {"Cafe_Door_Staff": (m, (0, 0, 0))}


def door_plain(w=0.83, h=2.03, name="Cafe_Door_Plain", mat="IW_Cafe_PaintWhite", sign=None, indicator=False, halves=False):
    """White leaf with applied panels. halves: the +Y half with its panels and its lever is an object of its own, Side_In, a child of the other half, so the leaf
    turns as one while each face takes the light of its own room (as door_back; C6B-1, FR-641)."""
    m = MB(); t = 0.04; side = {-1: m, 1: MB() if halves else m}
    if halves:
        box(m, 0, w, -t / 2, 0, 0, h, mat, skip="Y"); box(side[1], 0, w, 0, t / 2, 0, h, mat, skip="y")
    else:
        box(m, 0, w, -t / 2, t / 2, 0, h, mat)
    for s in (-1, 1):                                  # shallow applied panels
        y = s * t / 2
        for (z0, z1) in ((0.25, 0.95), (1.15, 1.85)):
            for (a, b, c, d) in ((0.1, w - 0.1, z0, z0 + 0.02), (0.1, w - 0.1, z1 - 0.02, z1), (0.1, 0.12, z0, z1), (w - 0.12, w - 0.1, z0, z1)):
                box(side[s], a, b, min(y, y + s * 0.006), max(y, y + s * 0.006), c, d, mat)
        _lever(side[s], w - 0.07, 1.0, t, sides=(s,))
    if sign:
        _sign(m, (w / 2, -t / 2 - 0.007, 1.55), "-y", 0.16, 0.16, "IW_Cafe_SignsFlat", "signs", sign)
    if indicator:                                      # 使用中 / 空き indicator above the lever (outer side)
        _sign(m, (w - 0.07, -t / 2 - 0.007, 1.13), "-y", 0.07, 0.035, "IW_Cafe_SignsFlat", "signs", "vacant")
    return {name: (m, (0, 0, 0)), **({"Side_In": (side[1], (0, 0, 0))} if halves else {})}


def door_back(inside=-1, name="Cafe_Door_Back", sign="back_door", w=0.86, halves=False):
    """Steel door: grey leaf, keyhole outside, thumb-turn, closer arm and sign inside. inside = -1: the inside is the kit front (-Y);
    +1: the inside is +Y (the back door since review D1 hangs on its NE jamb, so its front faces the yard).
    halves: the +Y half of the leaf and what sits on it is an object of its own, Side_In: outside and inside hang on different light probes (FR-585)."""
    m = MB(); h, t = 2.03, 0.05
    s_in = inside; side = {-1: m, 1: MB() if halves else m}
    if halves:
        box(m, 0, w, -t / 2, 0, 0, h, "IW_Cafe_SteelGrey", skip="Y"); box(side[1], 0, w, 0, t / 2, 0, h, "IW_Cafe_SteelGrey", skip="y")
    else:
        box(m, 0, w, -t / 2, t / 2, 0, h, "IW_Cafe_SteelGrey")
    for s in (-1, 1):
        box(side[s], 0.04, w - 0.04, min(s * t / 2, s * (t / 2 + 0.003)), max(s * t / 2, s * (t / 2 + 0.003)), 0.06, 0.08, "IW_Cafe_SteelGrey")
        _lever(side[s], w - 0.07, 1.0, t, sides=(s,), mat="IW_Cafe_SteelBlack")
    mi, mo = side[s_in], side[-s_in]
    def Y(a, b):                                       # a y-range on the inside (a, b measured outwards from the leaf face)
        return (min(s_in * a, s_in * b), max(s_in * a, s_in * b))
    y0, y1 = Y(t / 2, t / 2 + 0.012)
    cyl(mi, w - 0.07, 1.15, y0, y1, 0.018, "IW_Cafe_Brass", n=8, axis="y")                      # thumb-turn rose (inside)
    y0, y1 = Y(t / 2 + 0.012, t / 2 + 0.028)
    box(mi, w - 0.075, w - 0.065, y0, y1, 1.13, 1.17, "IW_Cafe_Brass")
    y0, y1 = Y(-t / 2, -t / 2 - 0.006)
    cyl(mo, w - 0.07, 1.15, y0, y1, 0.016, "IW_Cafe_Brass", n=8, axis="y")                      # cylinder (outside)
    y0, y1 = Y(t / 2, t / 2 + 0.04)
    box(mi, 0.02, 0.2, y0, y1, 1.8, 1.86, "IW_Cafe_SteelBlack")                                  # door closer arm (inside)
    if sign:
        _sign(mi, (w / 2, s_in * (t / 2 + 0.002), 1.5), "-y" if s_in < 0 else "+y", 0.3, 0.075, "IW_Cafe_SignsFlat", "signs", sign)
    return {name: (m, (0, 0, 0)), **({"Side_In": (side[1], (0, 0, 0))} if halves else {})}


def door_slide_kitchen():
    """Kitchen door (review D1): a white sliding leaf 0.9 x 2.03 on a top track on the corridor side; recessed pulls, a small
    window, 厨房 plate. Origin bottom centre, thickness centred on Y = 0."""
    m = MB(); w, h, t = 0.9, 2.03, 0.04
    gx0, gx1, gz0, gz1 = -0.15, 0.15, 1.35, 1.75
    box(m, -w / 2, w / 2, -t / 2, t / 2, 0, gz0, "IW_Cafe_PaintWhite")
    box(m, -w / 2, w / 2, -t / 2, t / 2, gz1, h, "IW_Cafe_PaintWhite")
    box(m, -w / 2, gx0, -t / 2, t / 2, gz0, gz1, "IW_Cafe_PaintWhite", skip="zZ")
    box(m, gx1, w / 2, -t / 2, t / 2, gz0, gz1, "IW_Cafe_PaintWhite", skip="zZ")
    box(m, gx0, gx1, -0.003, 0.003, gz0, gz1, "IW_Cafe_Glass", skip="xXzZ")
    for s in (-1, 1):
        y0, y1 = sorted((s * t / 2, s * (t / 2 + 0.004)))
        for x in (-w / 2 + 0.06, w / 2 - 0.06):
            box(m, x - 0.02, x + 0.02, y0, y1, 0.85, 1.15, "IW_Cafe_Stainless")
        box(m, -w / 2 + 0.03, w / 2 - 0.03, y0, y1, 0.02, 0.22, "IW_Cafe_Stainless")
    _sign(m, (0, -t / 2 - 0.005, 1.9), "-y", 0.2, 0.05, "IW_Cafe_SignsFlat", "signs", "kitchen")
    for x in (-w / 2 + 0.1, w / 2 - 0.1):                                                       # hanger wheels on the track
        cyl(m, 0.0, h + 0.04, x - 0.01, x + 0.01, 0.025, "IW_Cafe_SteelBlack", n=8, axis="x")
        box(m, x - 0.01, x + 0.01, -0.005, 0.005, h, h + 0.04, "IW_Cafe_SteelBlack")
    return {"Cafe_Door_Slide": (m, (0, 0, 0))}


def gate_side():
    """Side-passage gate (CD§2: a gate closes it at night): black steel bar gate 1.36 x 1.1 on the post's hinge."""
    m = MB(); w, h = 1.36, 1.1
    for z in (0.08, h - 0.04):
        box(m, 0, w, -0.02, 0.02, z, z + 0.04, "IW_Cafe_SteelBlack")
    for x in (0.0, w - 0.04):
        box(m, x, x + 0.04, -0.02, 0.02, 0.05, h, "IW_Cafe_SteelBlack")
    n = 13
    for k in range(1, n):
        x = k * w / n
        box(m, x - 0.008, x + 0.008, -0.008, 0.008, 0.12, h - 0.04, "IW_Cafe_SteelBlack")
    box(m, w - 0.12, w - 0.02, -0.05, 0.05, 0.85, 0.92, "IW_Cafe_SteelBlack")                 # latch box
    return {"Cafe_Gate_Side": (m, (0, 0, 0))}


def locker_door(blank=False):
    """Locker door 0.29 x 1.70 grey steel: louvres, handle, name strip (blank on the player's locker 3)."""
    m = MB(); w, h, t = 0.29, 1.70, 0.02
    box(m, 0, w, -t / 2, t / 2, 0, h, "IW_Cafe_SteelGrey")
    for k in range(5):
        z = 1.38 + k * 0.045
        box(m, 0.06, w - 0.06, -t / 2 - 0.006, -t / 2, z, z + 0.012, "IW_Cafe_PlasticBlack")
    for k in range(3):
        z = 0.12 + k * 0.045
        box(m, 0.06, w - 0.06, -t / 2 - 0.006, -t / 2, z, z + 0.012, "IW_Cafe_PlasticBlack")
    box(m, w - 0.05, w - 0.02, -t / 2 - 0.02, -t / 2, 0.9, 1.05, "IW_Cafe_Stainless")         # pull at the free edge (hinge at x = 0)
    box(m, w / 2 - 0.05, w / 2 + 0.05, -t / 2 - 0.003, -t / 2, 1.28, 1.31, "IW_Cafe_PlasticWhite" if blank else "IW_Cafe_CupPaper")
    return {"Cafe_Locker_Door" + ("_Blank" if blank else ""): (m, (0, 0, 0))}


def fridge_door(w, h, name, left=False):
    """left: the leaf hung on the other side (its handle at x = 0, no plate: the fridge log hangs there; C4E-2, FR-584)."""
    m = MB(); t = 0.04
    box(m, 0, w, -t / 2, t / 2, 0, h, "IW_Cafe_Stainless")
    box(m, 0.01, w - 0.01, t / 2, t / 2 + 0.01, 0.02, h - 0.02, "IW_Cafe_Rubber")             # gasket (inside face)
    if h > 1.0:
        hx = 0.035 if left else w - 0.06
        box(m, hx, hx + 0.025, -t / 2 - 0.05, -t / 2, 0.7, 1.4, "IW_Cafe_Stainless")         # vertical bar handle
        if not left:
            _sign(m, (w / 2, -t / 2 - 0.002, 1.55), "-y", 0.2, 0.05, "IW_Cafe_SignsFlat", "signs", "fridge_temp")
    else:
        box(m, 0.08, w - 0.08, -t / 2 - 0.04, -t / 2, h - 0.08, h - 0.055, "IW_Cafe_Stainless")
    return {name: (m, (0, 0, 0))}


# ================================================================================================ sliding leaves
def auto_leaf():
    """Outer automatic door leaf 0.98 x 2.28: black aluminium frame, clear glass, a red/white safety band."""
    m = MB(); w, h, t, f = 0.98, 2.28, 0.04, 0.05
    x0, x1 = -w / 2, w / 2
    box(m, x0, x1, -t / 2, t / 2, 0, 0.1, "IW_Cafe_AluFrame")
    box(m, x0, x1, -t / 2, t / 2, h - f, h, "IW_Cafe_AluFrame")
    box(m, x0, x0 + f, -t / 2, t / 2, 0.1, h - f, "IW_Cafe_AluFrame")
    box(m, x1 - f, x1, -t / 2, t / 2, 0.1, h - f, "IW_Cafe_AluFrame")
    box(m, x0 + f, x1 - f, -0.003, 0.003, 0.1, h - f, "IW_Cafe_Glass", skip="xXzZ")
    for s in (-1, 1):
        box(m, x0 + f, x1 - f, min(s * 0.0035, s * 0.004), max(s * 0.0035, s * 0.004), 1.0, 1.04, "IW_Cafe_PlasticWhite", skip="xXzZ")
    return {"Cafe_AutoDoor_Leaf": (m, (0, 0, 0))}


def inner_leaf():
    """Inner (風除室) automatic leaf 0.98 x 2.05: black steel frame, glass, brass pull bar."""
    m = MB(); w, h, t, f = 0.98, 2.05, 0.04, 0.045
    x0, x1 = -w / 2, w / 2
    box(m, x0, x1, -t / 2, t / 2, 0, 0.12, "IW_Cafe_SteelBlack")
    box(m, x0, x1, -t / 2, t / 2, h - f, h, "IW_Cafe_SteelBlack")
    box(m, x0, x0 + f, -t / 2, t / 2, 0.12, h - f, "IW_Cafe_SteelBlack")
    box(m, x1 - f, x1, -t / 2, t / 2, 0.12, h - f, "IW_Cafe_SteelBlack")
    box(m, x0 + f, x1 - f, -0.003, 0.003, 0.12, h - f, "IW_Cafe_Glass", skip="xXzZ")
    sign_quad_qr = G.cellr("extra", "qr")                      # shop QR / payment sticker on the street face (review A3)
    G.sign_quad(m, (x0 + 0.2, -0.0035, 1.3), "-y", 0.14, 0.07, "IW_Cafe_Extra", sign_quad_qr, flip=True)
    for s in (-1, 1):
        cyl(m, x1 - 0.1, (s * (t / 2 + 0.035)), 0.75, 1.35, 0.012, "IW_Cafe_Brass", n=8)
        for z in (0.8, 1.3):
            box(m, x1 - 0.105, x1 - 0.095, min(s * t / 2, s * (t / 2 + 0.035)), max(s * t / 2, s * (t / 2 + 0.035)), z - 0.005, z + 0.005, "IW_Cafe_Brass")
    return {"Cafe_Door_Inner": (m, (0, 0, 0))}


def wc_slide():
    """Accessible WC sliding leaf 0.94 x 2.03: white, recessed pull, accessible-toilet sign and 使用中 indicator on the lobby side (-Y)."""
    m = MB(); w, h, t = 0.94, 2.03, 0.04
    box(m, -w / 2, w / 2, -t / 2, t / 2, 0, h, "IW_Cafe_PaintWhite")
    for s in (-1, 1):
        box(m, -w / 2 + 0.05, -w / 2 + 0.08, min(s * t / 2, s * (t / 2 + 0.03)), max(s * t / 2, s * (t / 2 + 0.03)), 0.7, 1.3, "IW_Cafe_Stainless")
    _sign(m, (0, -t / 2 - 0.002, 1.55), "-y", 0.2, 0.2, "IW_Cafe_SignsFlat", "signs", "toilet_acc")
    _sign(m, (-w / 2 + 0.065, -t / 2 - 0.032, 1.38), "-y", 0.07, 0.035, "IW_Cafe_SignsFlat", "signs", "vacant")
    return {"Cafe_Door_WCSlide": (m, (0, 0, 0))}


# ================================================================================================ drawers
def drawer_till():
    """Cash drawer under the register: black front 0.42 x 0.14, tray 0.36 deep with note and coin compartments (empty)."""
    m = MB(); w, h, d = 0.42, 0.14, 0.36
    box(m, -w / 2, w / 2, -0.02, 0, 0, h, "IW_Cafe_PlasticBlack")
    box(m, -w / 2 + 0.01, w / 2 - 0.01, 0, d, 0.01, 0.02, "IW_Cafe_PlasticBlack")
    for x in (-w / 2 + 0.01, w / 2 - 0.02):
        box(m, x, x + 0.01, 0, d, 0.02, 0.1, "IW_Cafe_PlasticBlack")
    box(m, -w / 2 + 0.01, w / 2 - 0.01, d - 0.01, d, 0.02, 0.1, "IW_Cafe_PlasticBlack")
    for k in range(1, 5):                              # note slots (back) and coin cups (front)
        x = -w / 2 + k * w / 5
        box(m, x - 0.003, x + 0.003, 0.14, d - 0.01, 0.02, 0.08, "IW_Cafe_Stainless")
    box(m, -w / 2 + 0.01, w / 2 - 0.01, 0.135, 0.14, 0.02, 0.08, "IW_Cafe_Stainless")
    for k in range(6):
        cyl(m, -w / 2 + 0.045 + k * 0.066, 0.07, 0.02, 0.06, 0.027, "IW_Cafe_PlasticBlack", n=8, caps=(True, False))
    box(m, -0.05, 0.05, -0.022, -0.02, 0.05, 0.09, "IW_Cafe_Stainless")
    return {"Cafe_Drawer_Till": (m, (0, 0, 0))}


def drawer_bar():
    """Back-bar drawer: walnut front 0.5 x 0.2, steel box 0.4 deep, brass bar pull."""
    m = MB(); w, h, d = 0.5, 0.2, 0.4
    box(m, -w / 2, w / 2, -0.02, 0, 0, h, "IW_Cafe_WalnutPlain")
    box(m, -w / 2 + 0.02, w / 2 - 0.02, 0, d, 0.01, 0.02, "IW_Cafe_Stainless")
    for x in (-w / 2 + 0.02, w / 2 - 0.03):
        box(m, x, x + 0.01, 0, d, 0.02, h - 0.04, "IW_Cafe_Stainless")
    box(m, -w / 2 + 0.02, w / 2 - 0.02, d - 0.01, d, 0.02, h - 0.04, "IW_Cafe_Stainless")
    cyl(m, -0.12, h * 0.6, -0.05, -0.02, 0.006, "IW_Cafe_Brass", n=6, axis="y")
    cyl(m, 0.12, h * 0.6, -0.05, -0.02, 0.006, "IW_Cafe_Brass", n=6, axis="y")
    box(m, -0.13, 0.13, -0.058, -0.046, h * 0.6 - 0.006, h * 0.6 + 0.006, "IW_Cafe_Brass")
    return {"Cafe_Drawer_Bar": (m, (0, 0, 0))}


# ================================================================================================ switches, fixtures
def switch():
    """Rocker switch: plate 0.07 x 0.12 on the wall (back on Y = 0); the Toggle object pivots at its centre."""
    p = MB()
    box(p, -0.035, 0.035, -0.01, 0, 0, 0.12, "IW_Cafe_PlasticWhite")
    t = MB()
    box(t, -0.018, 0.018, -0.008, 0.004, -0.03, 0.03, "IW_Cafe_PlasticWhite")
    box(t, -0.004, 0.004, -0.0085, -0.008, 0.012, 0.022, "IW_Cafe_LEDGreen")
    return {"Cafe_Switch": (p, (0, 0, 0)), "Toggle": (t, (0, -0.01, 0.06))}


def fixture_strip(length=5.4):
    """LED strip under the back-bar shelf (3500 K, switch 1): along X, light face down."""
    m = MB()
    box(m, -length / 2, length / 2, -0.015, 0.015, 0.0, 0.012, "IW_Cafe_AluFrame", skip="z")
    box(m, -length / 2 + 0.01, length / 2 - 0.01, -0.012, 0.012, -0.001, 0.0, "IW_Cafe_LightStrip", skip="Z")
    return {"Cafe_Fixture_Strip": (m, (0, 0, 0))}


def fixture_sensor():
    """Corridor bulkhead with a motion sensor (人感センサー, review D5): round opal diffuser 0.24 and a small PIR dome; origin at the
    ceiling plane, light face down. Its light is the Realtime cafe_corr_sensor (id for the game)."""
    m = MB()
    cyl(m, 0, 0, -0.06, 0.0, 0.14, "IW_Cafe_PlasticWhite", n=16)
    cyl(m, 0, 0, -0.075, -0.06, 0.12, "IW_Cafe_LightSensor", n=16, r1=0.1)
    box(m, 0.15, 0.21, -0.03, 0.03, -0.02, 0.0, "IW_Cafe_PlasticWhite")
    sphere(m, 0.18, 0, -0.02, 0.022, "IW_Cafe_PlasticWhite", n=8, m=4, zcut=(-1.0, 0.0))
    box(m, 0.19, 0.198, -0.004, 0.004, -0.032, -0.03, "IW_Cafe_LEDRed")
    return {"Cafe_Fixture_Sensor": (m, (0, 0, 0))}


def nobori(cell, name):
    """のぼり (review B7): cloth 0.45 x 1.8 beside a 2.45 m pole on a water-filled base, both faces printed (extra atlas)."""
    m = MB()
    cyl(m, 0, 0, 0, 0.22, 0.17, "IW_Cafe_PlasticBlack", n=12, r1=0.12)
    cyl(m, 0, 0, 0.22, 2.45, 0.014, "IW_Cafe_AluFrame", n=6)
    cyl(m, 0.0, 2.36, 0.0, 0.5, 0.006, "IW_Cafe_AluFrame", n=4, axis="x")
    for s, ax in ((-1, "-y"), (1, "+y")):
        _sign(m, (0.255, s * 0.001, 1.45), ax, 0.45, 1.8, "IW_Cafe_Extra", "extra", cell)
    return {name: (m, (0, 0, 0))}


def kori_flag():
    """氷 flag (review B7) hanging from a short rod: cloth 0.5 x 0.5, both faces; origin at the rod's hook (top centre)."""
    m = MB()
    cyl(m, 0, -0.03, -0.3, 0.3, 0.006, "IW_Cafe_SteelBlack", n=4, axis="x")
    for s, ax in ((-1, "-y"), (1, "+y")):
        _sign(m, (0, s * 0.001, -0.28), ax, 0.5, 0.5, "IW_Cafe_Extra", "extra", "kori_flag")
    return {"Cafe_KoriFlag": (m, (0, 0, 0))}


def furin():
    """風鈴 (review B7): glass bell, clapper, paper strip (extra atlas); origin at the hook (top)."""
    m = MB()
    cyl(m, 0, 0, -0.12, 0.0, 0.002, "IW_Cafe_PlasticWhite", n=4)
    sphere(m, 0, 0, -0.15, 0.04, "IW_Cafe_Glass", n=10, m=6, zcut=(0.0, 1.0))
    cyl(m, 0, 0, -0.32, -0.15, 0.0015, "IW_Cafe_PlasticWhite", n=4)
    for s, ax in ((-1, "-y"), (1, "+y")):
        _sign(m, (0, s * 0.001, -0.42), ax, 0.05, 0.2, "IW_Cafe_Extra", "extra", "furin_strip")
    return {"Cafe_Furin": (m, (0, 0, 0))}


def fixture_panel():
    """Recessed 600 x 600 ceiling panel (5000 K, switches 2 and 3): origin at the ceiling plane, light face down."""
    m = MB()
    box(m, -0.31, 0.31, -0.31, 0.31, -0.02, 0.0, "IW_Cafe_PlasticWhite", skip="zZ")
    box(m, -0.31, 0.31, -0.31, 0.31, -0.021, -0.02, "IW_Cafe_PlasticWhite", skip="Z")
    box(m, -0.29, 0.29, -0.29, 0.29, -0.022, -0.021, "IW_Cafe_LightCool", skip="Z")
    return {"Cafe_Fixture_Panel": (m, (0, 0, 0))}


# ================================================================================================ furniture
def bench():
    """Staff-room bench 1.2 x 0.38, walnut seat at 0.45 on black steel legs (save point)."""
    m = MB()
    box(m, -0.6, 0.6, -0.19, 0.19, 0.42, 0.45, "IW_Cafe_WalnutPlain")
    for x in (-0.52, 0.52):
        box(m, x - 0.02, x + 0.02, -0.16, 0.16, 0.0, 0.42, "IW_Cafe_SteelBlack", skip="Z")
    box(m, -0.5, 0.5, -0.01, 0.01, 0.15, 0.18, "IW_Cafe_SteelBlack")
    return {"Cafe_Bench_Staff": (m, (0, 0, 0))}


def chair_bentwood():
    """Bentwood café chair: dished round seat 0.42 at 0.46 with a cane-coloured panel, splayed round legs, leg ring, and a back of two bent rods
    running down into the back legs, top at 0.88 at the back (+Y). Warm mid-brown, so it stands out from the dark floor (IN-14)."""
    from cafe_shapes import arc, lathe, tube
    m = MB(); mat = "IW_Cafe_OakLight"
    m.tint = (0.74, 0.50, 0.33)
    lathe(m, (0, 0, 0), [(0.19, 0.425), (0.21, 0.435), (0.21, 0.455), (0.196, 0.463), (0.17, 0.457)], mat, n=12)
    m.tint = (1.0, 0.86, 0.62)
    m.poly_n([(0.17 * math.cos(k * math.pi / 6), 0.17 * math.sin(k * math.pi / 6), 0.457) for k in range(12)], (0, 0, 1), mat)
    m.tint = (0.35, 0.24, 0.16)
    m.poly_n([(0.19 * math.cos(k * math.pi / 6), 0.19 * math.sin(k * math.pi / 6), 0.425) for k in range(12)], (0, 0, -1), mat)
    m.tint = (0.74, 0.50, 0.33)
    for a in (-50, -130):                                                                # front legs
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        tube(m, [(c * 0.205, s * 0.205, 0.0), (c * 0.165, s * 0.165, 0.43)], 0.016, mat, n=5, rs=[0.013, 0.017], caps=False)
    tube(m, arc((0, 0, 0.2), 0.155, 0, 324, 10, plane="xy"), 0.009, mat, n=3, closed=True)                      # leg ring
    r, zc = 0.165, 0.70                                                                  # back legs and hoop in one bent rod
    pts = [(-0.175, 0.20, 0.0), (-0.165, 0.165, 0.42)] + [(-r * math.cos(math.radians(a)), 0.19 + 0.02 * math.sin(math.radians(a)), zc + (0.88 - zc - 0.018) * math.sin(math.radians(a))) for a in range(0, 181, 20)] + [(0.165, 0.165, 0.42), (0.175, 0.20, 0.0)]
    tube(m, pts, 0.018, mat, n=5, rs=[0.013] + [0.018] * (len(pts) - 2) + [0.013], caps=False)
    tube(m, [(-0.09, 0.175, 0.45)] + [(-0.09 * math.cos(math.radians(a)), 0.19 + 0.01 * math.sin(math.radians(a)), 0.68 + 0.115 * math.sin(math.radians(a))) for a in range(0, 181, 30)] + [(0.09, 0.175, 0.45)], 0.011, mat, n=5, caps=False)
    return {"Cafe_Chair_Bentwood": (m, (0, 0, 0))}


def chair_plywood():
    """Moulded-plywood chair: light-oak seat and back on black steel legs; the back at +Y."""
    m = MB()
    box(m, -0.21, 0.21, -0.2, 0.2, 0.44, 0.455, "IW_Cafe_OakLight")
    box(m, -0.2, 0.2, -0.24, -0.2, 0.43, 0.445, "IW_Cafe_OakLight")                    # rolled front edge
    # back panel, slightly reclined
    q = [(-0.2, 0.2, 0.62), (0.2, 0.2, 0.62), (0.2, 0.24, 0.86), (-0.2, 0.24, 0.86)]
    for dy, nrm in ((0.0, (0, -1, 0.17)), (0.012, (0, 1, -0.17))):
        m.poly_n([(p[0], p[1] + dy, p[2]) for p in q], nrm, "IW_Cafe_OakLight")
    m.poly_n([(-0.2, 0.24, 0.86), (0.2, 0.24, 0.86), (0.2, 0.252, 0.86), (-0.2, 0.252, 0.86)], (0, 0, 1), "IW_Cafe_OakLight")
    for x in (-0.18, 0.18):
        for y in (-0.17, 0.17):
            cyl(m, x, y, 0.0, 0.44, 0.011, "IW_Cafe_SteelBlack", n=6)
        cyl(m, x, 0.205, 0.44, 0.63, 0.009, "IW_Cafe_SteelBlack", n=6)
    box(m, -0.18, 0.18, -0.008, 0.008, 0.18, 0.192, "IW_Cafe_SteelBlack")
    return {"Cafe_Chair_Plywood": (m, (0, 0, 0))}


# ================================================================================================ readables, pickables
def board_shift():
    """Shift board: white board 0.62 x 0.46 with the printed rota (paper atlas 'shift_board')."""
    m = MB()
    box(m, -0.31, 0.31, -0.015, 0, 0, 0.46, "IW_Cafe_AluFrame")
    _sign(m, (0, -0.0155, 0.23), "-y", 0.58, 0.42, "IW_Cafe_Paper", "paper", "shift_board")
    return {"Cafe_Board_Shift": (m, (0, 0, 0))}


def board_notice():
    """Cork notice board 0.62 x 0.46 with pinned sheets (paper atlas 'notice_board')."""
    m = MB()
    box(m, -0.31, 0.31, -0.018, 0, 0, 0.46, "IW_Cafe_WalnutPlain")
    box(m, -0.29, 0.29, -0.0185, -0.018, 0.02, 0.44, "IW_Cafe_Cork", skip="Y")
    _sign(m, (0, -0.019, 0.23), "-y", 0.56, 0.41, "IW_Cafe_Paper", "paper", "notice_board")
    return {"Cafe_Board_Notice": (m, (0, 0, 0))}


def paper_notice():
    """The folded staff notice pinned on the board (A5 sheet, 'obon_notice'): the keepable item staff_notice."""
    m = MB()
    box(m, -0.074, 0.074, -0.002, 0, 0, 0.21, "IW_Cafe_CupPaper", skip="y")
    _sign(m, (0, -0.0021, 0.105), "-y", 0.148, 0.21, "IW_Cafe_Paper", "paper", "obon_notice")
    cyl(m, 0, 0.19, -0.012, -0.002, 0.006, "IW_Cafe_FoodRed", n=6, axis="y")          # push pin
    return {"Cafe_Paper_Notice": (m, (0, 0, 0))}


def clipboard():
    """Closing checklist on a clipboard (paper atlas 'closing_list'), hung on a hook."""
    m = MB()
    box(m, -0.115, 0.115, -0.006, 0, 0, 0.33, "IW_Cafe_Cardboard")
    _sign(m, (0, -0.0065, 0.15), "-y", 0.21, 0.28, "IW_Cafe_Paper", "paper", "closing_list")
    box(m, -0.05, 0.05, -0.02, -0.006, 0.29, 0.32, "IW_Cafe_SteelGrey")
    return {"Cafe_Clipboard": (m, (0, 0, 0))}


def apron():
    """Folded-over work apron hung by its neck strap (dark brown, items.json 'apron'): 0.26 x 0.58."""
    m = MB()
    box(m, -0.13, 0.13, -0.012, 0, 0, 0.42, "IW_Cafe_FabricBrown")
    box(m, -0.11, 0.11, -0.012, 0, 0.42, 0.5, "IW_Cafe_FabricBrown")
    for x in (-0.1, 0.1):                                  # neck strap
        box(m, x - 0.012, x + 0.012, -0.006, -0.002, 0.5, 0.58, "IW_Cafe_FabricBrown")
    box(m, -0.1, 0.1, -0.006, -0.002, 0.57, 0.585, "IW_Cafe_FabricBrown")
    box(m, -0.09, 0.09, -0.016, -0.012, 0.12, 0.24, "IW_Cafe_FabricBrown")            # front pocket
    box(m, -0.035, 0.035, -0.0125, -0.012, 0.3, 0.36, "IW_Cafe_CupPaper")             # stitched name patch
    return {"Cafe_Apron": (m, (0, 0, 0))}


def keyring():
    """Back-door key on a ring with a white plastic tag (items.json 'back_door_key'), lying flat."""
    m = MB()
    for k in range(10):                                    # ring
        a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        r = 0.014
        x0, y0, x1, y1 = math.cos(a0) * r, math.sin(a0) * r, math.cos(a1) * r, math.sin(a1) * r
        m.poly_n([(x0, y0, 0.0), (x1, y1, 0.0), (x1, y1, 0.003), (x0, y0, 0.003)], (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0), "IW_Cafe_Stainless")
    box(m, 0.012, 0.032, -0.009, 0.009, 0.0, 0.003, "IW_Cafe_Brass")                  # key bow
    box(m, 0.032, 0.072, -0.004, 0.004, 0.0, 0.0025, "IW_Cafe_Brass")                 # blade
    for k in range(4):
        box(m, 0.04 + k * 0.008, 0.044 + k * 0.008, -0.007, -0.004, 0.0, 0.0025, "IW_Cafe_Brass")
    box(m, -0.07, -0.012, -0.011, 0.011, 0.0, 0.003, "IW_Cafe_PlasticWhite")          # tag
    return {"Cafe_Keyring": (m, (0, 0, 0))}


def flat_paper(name, w, d, cell, mat="IW_Cafe_Paper", atlas="paper", thick=0.0015, under="IW_Cafe_CupPaper"):
    m = MB()
    box(m, -w / 2, w / 2, -d / 2, d / 2, 0, thick, under, skip="Z")
    if cell:
        _sign(m, (0, 0, thick + 0.0001), "+z", w, d, mat, atlas, cell)
    else:
        box(m, -w / 2, w / 2, -d / 2, d / 2, thick, thick + 0.0001, under, skip="xXyYz")
    return {name: (m, (0, 0, 0))}


def newspaper():
    """Folded local paper (paper atlas 'newspaper', a made-up masthead marked 見本・架空), 0.29 x 0.41 folded."""
    m = MB()
    box(m, -0.145, 0.145, -0.205, 0.205, 0, 0.008, "IW_Cafe_CupPaper", skip="Z")
    _sign(m, (0, 0, 0.0081), "+z", 0.29, 0.41, "IW_Cafe_Paper", "paper", "newspaper")
    return {"Cafe_Newspaper": (m, (0, 0, 0))}


def menu_booklet():
    """Closed menu booklet 0.22 x 0.31 (menu atlas 'booklet' cover)."""
    m = MB()
    box(m, -0.11, 0.11, -0.155, 0.155, 0, 0.012, "IW_Cafe_FasciaCharcoal", skip="Z")
    _sign(m, (0, 0, 0.0121), "+z", 0.22, 0.31, "IW_Cafe_MenuFlat", "menu", "booklet")
    return {"Cafe_MenuBooklet": (m, (0, 0, 0))}


# ================================================================================================ scene-state props
def aboard():
    """A-board (sandwich board) 0.5 x 0.9: walnut frame, the chalk menu on both faces (signs atlas 'aboard')."""
    m = MB(); w, hgt, foot = 0.5, 0.9, 0.22
    ang = math.atan2(foot, hgt)
    for s in (-1, 1):
        # a leaning panel from (y = s*foot, z = 0) to (y = 0, z = hgt)
        def P(x, t):
            return (x, s * foot * (1 - t), hgt * t)
        pts = [P(-w / 2, 0), P(w / 2, 0), P(w / 2, 1), P(-w / 2, 1)]
        nrm = (0, s * math.cos(ang), math.sin(ang))
        m.poly_n(pts, nrm, "IW_Cafe_WalnutPlain")
        inner = [(p[0], p[1] - s * 0.02 * math.cos(ang), p[2] - 0.02 * math.sin(ang)) for p in pts]
        m.poly_n(inner, (0, -nrm[1], -nrm[2]), "IW_Cafe_WalnutPlain")
        # chalk face, a little proud of the frame
        u0, v0, u1, v1 = G.cellr("signs", "aboard")
        c = [P(-w / 2 + 0.04, 0.08), P(w / 2 - 0.04, 0.08), P(w / 2 - 0.04, 0.95), P(-w / 2 + 0.04, 0.95)]
        c = [(p[0], p[1] + s * 0.003 * math.cos(ang), p[2] + 0.003 * math.sin(ang)) for p in c]
        if s > 0:     # seen from +Y the right-hand side is -X
            c = [c[1], c[0], c[3], c[2]]
        m.quad_uv(c, nrm, "IW_Cafe_SignsFlat", (u0, v0, u1, v1))
    box(m, -w / 2, w / 2, -0.01, 0.01, hgt - 0.02, hgt + 0.02, "IW_Cafe_Brass")
    return {"Cafe_ABoard": (m, (0, 0, 0))}


def plaque(cell, name):
    """Hanging plaque 0.28 x 0.11 (signs atlas plaque_open / plaque_closed) on a cord from a suction hook; origin = the hook."""
    m = MB()
    box(m, -0.14, 0.14, -0.012, 0, -0.27, -0.16, "IW_Cafe_WalnutPlain")
    _sign(m, (0, -0.0122, -0.215), "-y", 0.26, 0.1, "IW_Cafe_SignsFlat", "signs", cell)
    for s in (-1, 1):                                       # cord
        q = [(s * 0.1, -0.006, -0.16), (s * 0.1 + s * 0.003, -0.006, -0.16), (s * 0.003, -0.006, -0.01), (0, -0.006, -0.01)]
        m.poly_n(q, (0, -1, 0), "IW_Cafe_PlasticBlack")
        m.poly_n(q, (0, 1, 0), "IW_Cafe_PlasticBlack")
    cyl(m, 0, 0, -0.008, 0.0, 0.02, "IW_Cafe_PlasticWhite", n=10, axis="y")
    return {name: (m, (0, 0, 0))}


CURTAIN_W, CURTAIN_H = 3.80, 3.055          # one curtain of the front shutter: from post to post, up into the shutter box (its underside is at 3.05)
MARKS = {}                                  # cells of the wall marks atlas (Bldg_WallMarks): paper notices, rust and soot runs


def marks(name):
    if not MARKS:
        import json
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Assets", "Iwatsuki", "Art", "Textures", "Bldg_WallMarks", "Bldg_WallMarks_index.json"), encoding="utf-8") as f:
            MARKS.update(json.load(f))
    return MARKS[name]


def roll_curtain(name, seed, dents, lift=0.0, papers=(), slot=None):
    """One of the three curtains of the front shutter by night (critic r3 4, FR-493): slats in the texture, bent by a few dents, dirty towards the
    ground; a bottom bar that hangs `lift` metres higher at its right end; lock plate; optional letter slot and papers.
    dents: (x, z, radius, depth). papers: (x, z, w, h, cell) - they take the place of the slats behind them, in the same plane: a sheet hung in
    front came out of the bake with a black slab behind it. Origin bottom centre, front -Y = outside. The back is flat: only slats."""
    import random
    r = random.Random(seed)
    m = MB(); w, h, y0 = CURTAIN_W, CURTAIN_H, -0.01
    G_, B_ = "IW_Cafe_SteelGrey", "IW_Cafe_Shutter"
    xs = {-w / 2 + w * i / 9 for i in range(10)}; zs = {0.07, 0.32, 0.6, 0.95, 1.35, 1.8, 2.3, h}
    for (px, pz, pw, ph, _) in papers:
        xs = {x for x in xs if abs(x - px) > pw / 2 + 0.08} | {px - pw / 2, px + pw / 2}
        zs = {z for z in zs if abs(z - pz) > ph / 2 + 0.05} | {pz - ph / 2, pz + ph / 2}
    xs, zs = sorted(xs | {-w / 2, w / 2}), sorted(zs | {0.07, h})

    def rise(x):
        return lift * (x + w / 2) / w

    def Y(x, z):
        if any(abs(x - p[0]) < p[2] / 2 + 0.02 and abs(z - p[1]) < p[3] / 2 + 0.02 for p in papers):
            return y0
        return y0 + sum(d * math.exp(-((x - a) ** 2 + ((z - c) * 1.3) ** 2) / (q * q)) for a, c, q, d in dents)

    def N(x, z):
        e = 0.05
        return norm(((Y(x + e, z) - Y(x - e, z)) / e, -1.0, (Y(x, z + e) - Y(x, z - e)) / e))
    run = {x: r.uniform(0.80, 1.0) for x in xs}                     # rain runs: darker from top to bottom

    def dirt(x, z):
        low = max(0.0, 1.0 - z / 0.9)
        k = run[x] * (1.0 - 0.38 * low * low) * (0.90 if z > 2.9 else 1.0)
        return (k, k * (1.0 - 0.05 * low), k * (1.0 - 0.11 * low))
    key = lm_key()
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            q = [(xs[i], zs[j]), (xs[i + 1], zs[j]), (xs[i + 1], zs[j + 1]), (xs[i], zs[j + 1])]
            pts = [(x, Y(x, z), z + (rise(x) if z < 0.1 else 0.0)) for x, z in q]
            mx, mz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            p = next((p for p in papers if abs(mx - p[0]) < p[2] / 2 and abs(mz - p[1]) < p[3] / 2), None)
            if p:
                u0, v0, u1, v1 = marks(p[4]); f = 0.02
                uv = [(u0 + (u1 - u0) * (f + (1 - 2 * f) * ((x - p[0]) / p[2] + 0.5)), v0 + (v1 - v0) * (f + (1 - 2 * f) * ((z - p[1]) / p[3] + 0.5))) for x, z in q]
                m.poly_n(pts, (0, -1, 0), "IW_Cafe_Notice", uv=uv, lm=(key, q))
            else:
                m.poly_n(pts, (0, -1, 0), B_, uv=[(x + seed * 0.31, z) for x, z in q], nrm=[N(x, z) for x, z in q], col=[dirt(x, z) for x, z in q], lm=(key, q))
    m.poly_n([(-w / 2, 0.012, 0.05), (w / 2, 0.012, 0.05), (w / 2, 0.012, h), (-w / 2, 0.012, h)], (0, 1, 0), B_, col=[(0.8, 0.8, 0.8)] * 4)
    # bottom bar: a T profile, its lower lip knocked about
    bar = [(-w / 2, 0.0), (-w * 0.17, 0.004), (w * 0.12, 0.0), (w / 2, 0.0)]
    for (a, da), (b, db) in zip(bar[:-1], bar[1:]):
        for (ya, yb, n) in ((-0.026, -0.026, (0, -1, 0)), (0.02, 0.02, (0, 1, 0)), (-0.026, 0.02, (0, 0, 1)), (-0.026, 0.02, (0, 0, -1))):
            za, zb = rise(a) + da, rise(b) + db
            lo, hi = (za, zb), (za + 0.072 - da, zb + 0.072 - db)
            if n[2] == 0:
                q = [(a, ya, lo[0]), (b, ya, lo[1]), (b, ya, hi[1]), (a, ya, hi[0])]
            else:
                e = hi if n[2] > 0 else lo
                q = [(a, ya, e[0]), (b, ya, e[1]), (b, yb, e[1]), (a, yb, e[0])]
            m.poly_n(q, n, G_, col=[(0.72, 0.70, 0.67)] * 4)
    # lock plate with its cylinder in the middle, a pull in the bar at both sides
    m.tint = (0.50, 0.49, 0.47)
    box(m, -0.085, 0.085, -0.022, y0, 0.20, 0.31, G_, skip="Y")
    m.tint = (0.16, 0.16, 0.17)
    cyl(m, 0.0, 0.255, -0.027, -0.022, 0.014, G_, n=8, axis="y")
    for x in (-w * 0.36, w * 0.36):
        z = rise(x)
        box(m, x - 0.075, x + 0.075, -0.0285, -0.026, z + 0.022, z + 0.052, G_, skip="Y")
    if slot:
        x, z = slot                                                  # letter slot: frame, dark flap
        m.tint = (0.62, 0.61, 0.58); box(m, x - 0.16, x + 0.16, -0.020, y0, z - 0.045, z + 0.045, G_, skip="Y")
        m.tint = (0.10, 0.10, 0.11); box(m, x - 0.135, x + 0.135, -0.0225, -0.020, z - 0.022, z + 0.022, G_, skip="Y")
    m.tint = None
    return {name: (m, (0, 0, 0))}


def painted_name():
    """The shop's name painted on the middle curtain: letters cut out of a sheet 11 mm in front of the slats. A thing of its own, outside the bake (lit by the
    light probes like the plaque): a sheet that near would take the bake from the slats behind it. Dark paint, so its light hardly counts. Origin as the curtain's."""
    m = MB()
    _sign(m, (0.0, -0.021, 1.85), "-y", 2.1, 0.525, "IW_Cafe_ShutterPaint", "vinyl", "glass_name")
    return {"Cafe_PaintedName": (m, (0, 0, 0))}


def roll_post():
    """Post between two curtains (\u4e2d\u67f1): stands there by night only, is lifted out when the shop opens. Origin on the floor, curtains run in its two grooves."""
    m = MB(); G_ = "IW_Cafe_SteelGrey"
    m.tint = (0.86, 0.85, 0.82)
    for (a, b) in ((-0.050, -0.030), (0.030, 0.050)):                # two flanges and the web set back: seen from the street a groove of shadow
        box(m, a, b, -0.045, 0.030, 0.0, CURTAIN_H, G_, skip="zZ")
    box(m, -0.030, 0.030, -0.030, 0.030, 0.0, CURTAIN_H, G_, skip="zZxX")
    m.tint = (0.5, 0.49, 0.47)
    box(m, -0.08, 0.08, -0.060, 0.030, 0.0, 0.012, G_, skip="z")     # foot plate and the drop bolt
    cyl(m, 0.0, -0.036, 0.012, 0.24, 0.008, G_, n=6)
    box(m, -0.012, 0.012, -0.060, -0.036, 0.17, 0.185, G_)
    m.tint = None
    return {"Cafe_RollPost": (m, (0, 0, 0))}


def grille(w, h, name):
    """Pipe grille (パイプシャッター) of the side window by night (IN-5): pipes and link bars as a cutout, so the street lamp comes through; solid
    bottom bar and guide rails as the front shutter. The box collider of the prop stays the same."""
    m = MB()
    z0 = 0.06
    q = [(-w / 2, 0.0, z0), (w / 2, 0.0, z0), (w / 2, 0.0, h), (-w / 2, 0.0, h)]
    uv = [(p[0] + w / 2, p[2]) for p in q]
    m.poly_n(q, (0, -1, 0), "IW_Cafe_Grille", uv=uv)
    m.poly_n([(p[0], 0.004, p[2]) for p in q], (0, 1, 0), "IW_Cafe_Grille", uv=uv)
    box(m, -w / 2, w / 2, -0.025, 0.025, 0.0, 0.06, "IW_Cafe_SteelGrey")
    box(m, -w / 2 - 0.04, -w / 2, -0.04, 0.04, 0.0, h, "IW_Cafe_SteelGrey")
    box(m, w / 2, w / 2 + 0.04, -0.04, 0.04, 0.0, h, "IW_Cafe_SteelGrey")
    return {name: (m, (0, 0, 0))}


def caution_sign():
    """Yellow A-frame floor sign 0.3 x 0.62, 足元注意 on both faces (signs atlas 'caution_floor')."""
    m = MB(); w, hgt, foot = 0.3, 0.62, 0.13
    ang = math.atan2(foot, hgt)
    for s in (-1, 1):
        def P(x, t):
            return (x, s * foot * (1 - t), hgt * t)
        pts = [P(-w / 2, 0), P(w / 2, 0), P(w / 2, 1), P(-w / 2, 1)]
        nrm = (0, s * math.cos(ang), math.sin(ang))
        m.poly_n(pts, nrm, "IW_Cafe_SafetyYellow")
        m.poly_n([(p[0], p[1] - s * 0.012, p[2] - 0.004) for p in pts], (0, -nrm[1], -nrm[2]), "IW_Cafe_SafetyYellow")
        c = [P(-w / 2 + 0.03, 0.15), P(w / 2 - 0.03, 0.15), P(w / 2 - 0.03, 0.85), P(-w / 2 + 0.03, 0.85)]
        c = [(p[0], p[1] + s * 0.002, p[2] + 0.0005) for p in c]
        if s > 0:
            c = [c[1], c[0], c[3], c[2]]
        m.quad_uv(c, nrm, "IW_Cafe_SignsFlat", G.cellr("signs", "caution_floor"))
    box(m, -0.04, 0.04, -0.015, 0.015, hgt - 0.01, hgt + 0.06, "IW_Cafe_SafetyYellow")   # handle
    return {"Cafe_CautionSign": (m, (0, 0, 0))}


def wet_strip(w=0.7, d=2.6):
    """A freshly mopped strip of floor (night): a glossy quad 2 mm above the floor (name has 'Decal': no collider)."""
    m = MB()
    pts = []
    n = 10
    for k in range(n + 1):                             # ragged long edges
        y = -d / 2 + d * k / n
        pts.append((w / 2 + 0.04 * math.sin(k * 2.1), y))
    left = [(-w / 2 + 0.05 * math.sin(k * 1.7 + 1.0), -d / 2 + d * k / n) for k in range(n + 1)]
    for k in range(n):
        q = [(left[k][0], left[k][1], 0.002), (pts[k][0], pts[k][1], 0.002), (pts[k + 1][0], pts[k + 1][1], 0.002), (left[k + 1][0], left[k + 1][1], 0.002)]
        m.poly_n(q, (0, 0, 1), "IW_Cafe_WetFloor", uv=[(p[0], p[1]) for p in q])
    return {"Cafe_WetStrip_Decal": (m, (0, 0, 0))}


# ================================================================================================ registry
def all_kits():
    """Kit name -> {object name: (MB, location)}. The kit name is the FBX file name."""
    k = {}
    k["Cafe_Door_Staff"] = door_staff()
    k["Cafe_Door_Plain"] = door_plain(halves=True)                           # only the staff-room door
    k["Cafe_Door_WC"] = door_plain(w=0.68, name="Cafe_Door_WC", mat="IW_Cafe_PaintWhite", sign="toilet_wc", indicator=True)
    k["Cafe_Door_Back"] = door_back(inside=1, w=0.96, halves=True)           # review D1: 1.0 m opening
    k["Cafe_Door_Upper"] = door_back(inside=-1, name="Cafe_Door_Upper", sign=None)
    k["Cafe_Door_Slide"] = door_slide_kitchen()
    k["Cafe_Fixture_Sensor"] = fixture_sensor()
    k["Cafe_Nobori_Morning"] = nobori("nobori_1", "Cafe_Nobori_Morning")
    k["Cafe_Nobori_Soda"] = nobori("nobori_2", "Cafe_Nobori_Soda")
    k["Cafe_KoriFlag"] = kori_flag()
    k["Cafe_Furin"] = furin()
    k["Cafe_Gate_Side"] = gate_side()
    k["Cafe_Locker_Door"] = locker_door(False)
    k["Cafe_Locker_Door_Blank"] = locker_door(True)
    k["Cafe_Fridge_Door_Milk"] = fridge_door(1.14, 0.68, "Cafe_Fridge_Door_Milk")
    # review C2-B m2: 0.57 -> 0.58, so the two kitchen fridge doors (hinges at y 10.82 and 11.98) meet at y 11.40 and the lit
    # interior no longer shows as a full-height seam
    k["Cafe_Fridge_Door_Tall"] = fridge_door(0.58, 1.76, "Cafe_Fridge_Door_Tall")
    k["Cafe_Fridge_Door_Tall_L"] = fridge_door(0.58, 1.76, "Cafe_Fridge_Door_Tall_L", left=True)
    k["Cafe_AutoDoor_Leaf"] = auto_leaf()
    k["Cafe_Door_Inner"] = inner_leaf()
    k["Cafe_Door_WCSlide"] = wc_slide()
    k["Cafe_Drawer_Till"] = drawer_till()
    k["Cafe_Drawer_Bar"] = drawer_bar()
    k["Cafe_Switch"] = switch()
    k["Cafe_Fixture_Strip"] = fixture_strip()
    k["Cafe_Fixture_Panel"] = fixture_panel()
    k["Cafe_Bench_Staff"] = bench()
    k["Cafe_Chair_Bentwood"] = chair_bentwood()
    k["Cafe_Chair_Plywood"] = chair_plywood()
    k["Cafe_Board_Shift"] = board_shift()
    k["Cafe_Board_Notice"] = board_notice()
    k["Cafe_Paper_Notice"] = paper_notice()
    k["Cafe_Clipboard"] = clipboard()
    k["Cafe_Apron"] = apron()
    k["Cafe_Keyring"] = keyring()
    k["Cafe_OrderSlip"] = flat_paper("Cafe_OrderSlip", 0.08, 0.18, "order_slip")
    k["Cafe_Receipt"] = flat_paper("Cafe_Receipt", 0.058, 0.15, None)
    k["Cafe_Newspaper"] = newspaper()
    k["Cafe_MenuBooklet"] = menu_booklet()
    k["Cafe_ABoard"] = aboard()
    k["Cafe_Plaque_Open"] = plaque("plaque_open", "Cafe_Plaque_Open")
    k["Cafe_Plaque_Closed"] = plaque("plaque_closed", "Cafe_Plaque_Closed")
    # the front shutter in three curtains with posts (FR-493). Not called Cafe_Shutter*: those get their lightmap UVs from Unity (IwImportRules)
    k["Cafe_RollCurtain_1"] = roll_curtain("Cafe_RollCurtain_1", 1, [(-1.1, 0.75, 0.45, 0.014), (0.9, 0.45, 0.30, 0.016)], lift=0.012)
    k["Cafe_RollCurtain_2"] = roll_curtain("Cafe_RollCurtain_2", 2, [(1.2, 0.55, 0.50, 0.017), (-1.35, 1.0, 0.35, 0.010)])
    k["Cafe_RollCurtain_3"] = roll_curtain("Cafe_RollCurtain_3", 3, [(1.45, 0.50, 0.35, 0.015), (0.2, 0.7, 0.4, 0.010)], lift=0.016,
                                           papers=[(-1.05, 1.55, 0.42, 0.29, "n_closed")], slot=(-1.05, 1.02))
    k["Cafe_RollPost"] = roll_post()
    k["Cafe_PaintedName"] = painted_name()
    k["Cafe_Shutter_Side"] = grille(5.0, 2.95, "Cafe_Shutter_Side")
    k["Cafe_CautionSign"] = caution_sign()
    k["Cafe_WetStrip_Decal"] = wet_strip()
    return k
