"""cafe_geo.py - the static geometry of よたか珈琲店 in the café-local frame (cafe_common.py): shell, built-in joinery, fixed props,
outside works. Returns {chunk: {object name: MB}}. Owner: café modeller. Plan: CD§3 (with the changes listed in reports/cafe.md).

Object names inside the chunks decide what the Unity side does with them (GameAssembler.Cafe): `Int_*` interior (lightmap scale
for ~10 texels/m), `Ext_*` exterior, `Floor_*` one footstep surface each (IwWorldBuilder: one collider = one PhysicsMaterial),
`Small_*` no collider (cups, jars, paper; removed by GameAssembler.Cafe).
"""
import math

import cafe_common as C
from cafe_lib import MB, box, cyl, sphere, wall_with_holes

WT, PT = C.WALL_T, C.PART_T
X0, X1 = WT, C.WIDTH - WT            # interior x 0.2 .. 11.8
Y0, Y1 = 0.12, C.DEPTH - WT          # interior y 0.12 .. 13.8 (front glazing 0 .. 0.12)
YS = C.Y_SERVICE                     # 10.6
ATLAS = {}                           # filled by cafe_build from Cafe_Atlas_index.json


def cellr(atlas, name):
    return ATLAS[atlas][name]


def sign_quad(mb, center, normal_axis, w, h, mat, rect, flip=False):
    """Flat sign quad centred at `center`, facing along normal_axis ('+x', '-x', '+y', '-y', '+z')."""
    cx, cy, cz = center
    if normal_axis in ("+y", "-y"):
        s = 1 if normal_axis == "+y" else -1
        # seen from +y the right-hand direction is -x; from -y it is +x
        r = -s
        pts = [(cx - r * w / 2, cy, cz - h / 2), (cx + r * w / 2, cy, cz - h / 2), (cx + r * w / 2, cy, cz + h / 2), (cx - r * w / 2, cy, cz + h / 2)]
        n = (0, s, 0)
    elif normal_axis in ("+x", "-x"):
        s = 1 if normal_axis == "+x" else -1
        r = s                                   # seen from +x the right-hand direction is +y
        pts = [(cx, cy - r * w / 2, cz - h / 2), (cx, cy + r * w / 2, cz - h / 2), (cx, cy + r * w / 2, cz + h / 2), (cx, cy - r * w / 2, cz + h / 2)]
        n = (s, 0, 0)
    else:
        pts = [(cx - w / 2, cy - h / 2, cz), (cx + w / 2, cy - h / 2, cz), (cx + w / 2, cy + h / 2, cz), (cx - w / 2, cy + h / 2, cz)]
        n = (0, 0, 1)
    # the café frame is mirrored in the world (cafe_lib): swap left / right so text reads correctly after to_object(world=True)
    pts = [pts[1], pts[0], pts[3], pts[2]] if not flip else pts
    u0, v0, u1, v1 = rect
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    from cafe_lib import dot, newell
    if dot(newell(pts), n) < 0:
        pts = pts[::-1]; uv = uv[::-1]
    mb.poly(pts, mat, uv)


def floor_rect(mb, x0, x1, y0, y1, mat, z=0.0):
    mb.poly_n([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, 1), mat)


def ceil_rect(mb, x0, x1, y0, y1, z, mat):
    mb.poly_n([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, -1), mat)


# ================================================================================================ shell
def shell():
    o = {}
    # ---------------------------------------------------------------- floors (one object per footstep surface)
    t = MB()
    floor_rect(t, 1.6, 10.2, Y0 - 0.06, 7.2, "IW_Cafe_TileGrey")
    floor_rect(t, 10.2, X1, 1.8, 7.2, "IW_Cafe_TileGrey")
    o["Floor_Tile"] = t
    ch = MB()
    floor_rect(ch, 10.2, X1, -0.06, 1.8, "IW_Cafe_Checker")
    o["Floor_Checker"] = ch
    s = MB()
    floor_rect(s, X0, 1.6, Y0 - 0.06, YS - 0.06, "IW_Cafe_AntiSlip")           # bar staff aisle
    floor_rect(s, X0, C.X_KITCHEN_E + 0.06, YS - 0.06, Y1, "IW_Cafe_AntiSlip")  # kitchen + corridor
    floor_rect(s, C.X_KITCHEN_E + 0.06, C.X_CORR_E - 0.06, YS - 0.06, Y1, "IW_Cafe_AntiSlip")
    floor_rect(s, C.X_STAFF_E - 0.06, X1, YS - 0.06, Y1, "IW_Cafe_AntiSlip")    # toilets
    o["Floor_Service"] = s
    w = MB()
    floor_rect(w, 1.6, X1, 7.2, 8.3, "IW_Cafe_PlankDark")
    floor_rect(w, 1.6, 4.75, 8.3, YS - 0.06, "IW_Cafe_PlankDark")
    floor_rect(w, 9.55, X1, 8.3, YS - 0.06, "IW_Cafe_PlankDark")
    floor_rect(w, C.X_CORR_E - 0.06, C.X_STAFF_E - 0.06, YS - 0.06, Y1, "IW_Cafe_PlankDark")   # staff room
    o["Floor_Wood"] = w
    cp = MB()
    floor_rect(cp, 4.75, 9.55, 8.3, YS - 0.06, "IW_Cafe_Carpet")
    o["Floor_Carpet"] = cp

    # ---------------------------------------------------------------- exterior walls, facade, upper floor, roof
    ext = MB()      # outer faces + structure
    iw = MB()       # interior wall faces (ground floor)
    # slab edge visible outside (z -0.25..0) and the front apron to the pavement
    box(ext, 0, C.WIDTH, 0, C.DEPTH, -0.25, -0.001, "IW_Cafe_RoofConcrete", skip="zZ")
    box(ext, 0, C.WIDTH, C.PAVEMENT_BACK_Y - 0.02, 0, -0.25, -0.02, "IW_Cafe_TileGrey", skip="zY")
    # NE wall (x 0 .. 0.2), full height to the roof; interior face only on the ground floor
    wall_with_holes(ext, "y", WT / 2, WT, C.DEPTH - WT, 0, C.PARAPET, [], WT, "IW_Cafe_ExtPlaster", "IW_Cafe_PaintWhite", "IW_Cafe_ExtPlaster", sides="-")
    wall_with_holes(iw, "y", WT / 2, Y0, Y1, 0, C.CEIL_FRONT, [], WT, "IW_Cafe_PaintWhite", "IW_Cafe_PaintWhite", sides="+", reveals=False, ends=False, top=False)
    # SW wall (x 11.8 .. 12.0): window-counter glazing y 2.0-7.0, upper window y 3.0-4.6
    sw_holes = [(2.0, 7.0, 0.12, 3.0), (3.0, 4.6, 4.9, 6.2)]
    wall_with_holes(ext, "y", C.WIDTH - WT / 2, WT, C.DEPTH - WT, 0, C.PARAPET, sw_holes, WT, "IW_Cafe_ExtPlaster", "IW_Cafe_ExtPlaster", "IW_Cafe_ExtPlaster", sides="+")
    wall_with_holes(iw, "y", C.WIDTH - WT / 2, Y0, Y1, 0, C.CEIL_FRONT, [(2.0, 7.0, 0.12, 3.0)], WT, "IW_Cafe_PaintWhite", "IW_Cafe_PaintWhite", sides="-", reveals=False, ends=False, top=False)
    # back wall (y 13.8 .. 14.0): back door x 3.7-4.6, kitchen window x 1.8-2.6, upper windows
    bk_holes = [(3.7, 4.6, 0, 2.05), (1.8, 2.6, 1.5, 2.1), (8.0, 9.2, 4.9, 6.0)]
    wall_with_holes(ext, "x", C.DEPTH - WT / 2, 0, C.WIDTH, 0, C.PARAPET, bk_holes, WT, "IW_Cafe_ExtPlaster", "IW_Cafe_ExtPlaster", "IW_Cafe_ExtPlaster", sides="+")
    wall_with_holes(iw, "x", C.DEPTH - WT / 2, X0, X1, 0, C.CEIL_LOW, [(3.7, 4.6, 0, 2.05), (1.8, 2.6, 1.5, 2.1)], WT, "IW_Cafe_KitchenPanel", "IW_Cafe_KitchenPanel", sides="-", reveals=False, ends=False, top=False)
    # front wall above the shop front (z 3.05 .. parapet), upper windows; the fascia covers its lower band outside
    fr_holes = [(1.6, 3.4, 4.9, 6.2), (7.6, 9.4, 4.9, 6.2)]
    wall_with_holes(ext, "x", WT / 2, 0, C.WIDTH, C.FASCIA0, C.PARAPET, fr_holes, WT, "IW_Cafe_ExtMosaic", "IW_Cafe_PaintWhite", "IW_Cafe_ExtMosaic", sides="-")
    # interior bulkhead above the glazing, front half
    box(iw, X0, X1, 0.12, 0.20, 3.0, C.CEIL_FRONT, "IW_Cafe_CeilingCharcoal", skip="yxX")
    # upper-floor inner faces (closed shell for the lightmapper; dark office), first-floor slab, roof slab, parapet
    box(ext, X0, X1, WT, C.DEPTH - WT, C.FLOOR2, C.ROOF - 0.25, "IW_Cafe_CeilingWhite", skip="")
    box(ext, 0, C.WIDTH, 0, C.DEPTH, C.ROOF - 0.25, C.ROOF, "IW_Cafe_RoofConcrete", skip="xXyY")
    box(ext, 0.05, C.WIDTH - 0.05, 0.05, C.DEPTH - 0.05, C.PARAPET - 0.02, C.PARAPET + 0.04, "IW_Cafe_AluFrame", skip="z")   # coping
    # parapet inner faces
    ext.poly_n([(WT, WT, C.ROOF), (C.WIDTH - WT, WT, C.ROOF), (C.WIDTH - WT, WT, C.PARAPET), (WT, WT, C.PARAPET)], (0, 1, 0), "IW_Cafe_ExtPlaster")
    ext.poly_n([(WT, C.DEPTH - WT, C.ROOF), (C.WIDTH - WT, C.DEPTH - WT, C.ROOF), (C.WIDTH - WT, C.DEPTH - WT, C.PARAPET), (WT, C.DEPTH - WT, C.PARAPET)], (0, -1, 0), "IW_Cafe_ExtPlaster")
    ext.poly_n([(WT, WT, C.ROOF), (WT, C.DEPTH - WT, C.ROOF), (WT, C.DEPTH - WT, C.PARAPET), (WT, WT, C.PARAPET)], (1, 0, 0), "IW_Cafe_ExtPlaster")
    ext.poly_n([(C.WIDTH - WT, WT, C.ROOF), (C.WIDTH - WT, C.DEPTH - WT, C.ROOF), (C.WIDTH - WT, C.DEPTH - WT, C.PARAPET), (C.WIDTH - WT, WT, C.PARAPET)], (-1, 0, 0), "IW_Cafe_ExtPlaster")
    # brick-tile base on the SW side and the back (old shop's base), 1.0 m
    box(ext, C.WIDTH, C.WIDTH + 0.02, 7.0, C.DEPTH, 0, 1.0, "IW_Cafe_BrickTile", skip="x")
    box(ext, C.WIDTH, C.WIDTH + 0.02, 0.0, 2.0, 0, 1.0, "IW_Cafe_BrickTile", skip="x")
    # upper windows: aluminium frames, blinds just behind the glass, one lit in the evening (front left, CD§4)
    for (axis, a0, a1, z0, z1, lit) in (("front", 1.6, 3.4, 4.9, 6.2, True), ("front", 7.6, 9.4, 4.9, 6.2, False),
                                        ("sw", 3.0, 4.6, 4.9, 6.2, False), ("back", 8.0, 9.2, 4.9, 6.0, False)):
        upper_window(ext, axis, a0, a1, z0, z1, lit)
    # ground floor front: black steel shop front (CD§4), showcase, door, fixed glass, vinyl letters
    shop_front(ext, iw)
    # SW glazing (window counter)
    for k in range(5):
        y = 2.0 + k * 1.25
        box(ext, C.WIDTH - WT, C.WIDTH, y - 0.03 if k else y, y + 0.03 if k < 4 else y, 0.12, 3.0, "IW_Cafe_SteelBlack")
    box(ext, C.WIDTH - 0.11, C.WIDTH - 0.09, 2.0, 7.0, 0.12, 3.0, "IW_Cafe_Glass", skip="")
    box(ext, C.WIDTH - WT, C.WIDTH, 2.0, 7.0, 0.05, 0.12, "IW_Cafe_SteelBlack")
    # fascia band (CD§4): charcoal box 0.7 m with the lit name and mark; doubles as the shutter box
    box(ext, 0, C.WIDTH, -0.32, 0.0, C.FASCIA0, C.FASCIA1, "IW_Cafe_FasciaCharcoal", skip="Y")
    sign_quad(ext, (3.9, -0.325, (C.FASCIA0 + C.FASCIA1) / 2), "-y", 3.6, 0.62, "IW_Cafe_SignsLit", cellr("signs", "fascia"))
    # fascia return on the SW side (seen from Route 122)
    box(ext, C.WIDTH, C.WIDTH + 0.06, -0.32, 2.6, C.FASCIA0, C.FASCIA1, "IW_Cafe_FasciaCharcoal", skip="x")
    sign_quad(ext, (C.WIDTH + 0.065, 1.15, (C.FASCIA0 + C.FASCIA1) / 2), "+x", 2.6, 0.48, "IW_Cafe_SignsLit", cellr("signs", "fascia"))
    # side shutter box above the SW glazing
    box(ext, C.WIDTH, C.WIDTH + 0.25, 1.9, 7.1, 3.0, 3.3, "IW_Cafe_SteelGrey", skip="x")
    # awning over the banquette window (deep-brown canvas), steel arms
    aw = [(0.3, 0.0, 3.0), (7.8, 0.0, 3.0), (7.8, -1.0, 2.62), (0.3, -1.0, 2.62)]
    ext.poly_n(aw, (0, -0.36, 0.93), "IW_Cafe_Awning")
    ext.poly_n(aw, (0, 0.36, -0.93), "IW_Cafe_Awning")
    box(ext, 0.3, 7.8, -1.01, -0.99, 2.40, 2.62, "IW_Cafe_Awning", skip="")
    for x in (0.4, 4.05, 7.7):
        box(ext, x - 0.015, x + 0.015, -1.0, 0.0, 2.6, 2.64, "IW_Cafe_SteelBlack")
    # projecting sign (突き出し看板) at the SW corner, faces +-x, seen from Route 122
    box(ext, C.WIDTH - 0.13, C.WIDTH - 0.05, -0.05, 0.0, 4.0, 5.1, "IW_Cafe_SteelBlack")
    box(ext, C.WIDTH - 0.11, C.WIDTH - 0.07, -0.85, -0.05, 4.95, 5.0, "IW_Cafe_SteelBlack")
    box(ext, C.WIDTH - 0.17, C.WIDTH - 0.01, -0.85, -0.1, 4.12, 4.9, "IW_Cafe_FasciaCharcoal")
    sign_quad(ext, (C.WIDTH - 0.009, -0.475, 4.51), "+x", 0.72, 0.72, "IW_Cafe_SignsLit", cellr("signs", "blade"))
    sign_quad(ext, (C.WIDTH - 0.171, -0.475, 4.51), "-x", 0.72, 0.72, "IW_Cafe_SignsLit", cellr("signs", "blade"))
    # upper side-door sign 「よたか珈琲店 事務所」 near the back on the SW side (CD§4)
    sign_quad(ext, (C.WIDTH + 0.01, 12.2, 1.6), "+x", 0.5, 0.125, "IW_Cafe_SignsFlat", cellr("signs", "office_sign"))
    # roof: AC outdoor units x2, hood duct up the back wall, a roof hatch
    for (x, y) in ((7.4, 12.2), (8.6, 12.2)):
        ac_unit(ext, x, y, C.ROOF, "y")
    box(ext, 2.75, 3.05, C.DEPTH, C.DEPTH + 0.3, 2.3, C.PARAPET + 0.6, "IW_Cafe_Stainless")
    box(ext, 2.65, 3.15, C.DEPTH - 0.1, C.DEPTH + 0.4, C.PARAPET + 0.6, C.PARAPET + 0.75, "IW_Cafe_Stainless")
    box(ext, 5.0, 5.8, 9.0, 9.8, C.ROOF, C.ROOF + 0.35, "IW_Cafe_SteelGrey", skip="z")
    o["Ext_Shell"] = ext

    # ---------------------------------------------------------------- interior partitions
    ip = MB()
    # y = 10.6 line: pass window, staff door, toilets doorway
    wall_with_holes(ip, "x", YS, X0, X1, 0, C.CEIL_LOW, [(0.9, 1.8, 1.05, 1.55), (3.7, 4.6, 0, 2.05), (9.7, 10.5, 0, 2.1)], PT,
                    "IW_Cafe_PlasterCream", "IW_Cafe_KitchenPanel", top=False)
    # kitchen | corridor | staff room | toilets
    wall_with_holes(ip, "y", C.X_KITCHEN_E, YS + PT / 2, Y1, 0, C.CEIL_LOW, [(11.0, 11.85, 0, 2.05)], PT, "IW_Cafe_KitchenPanel", "IW_Cafe_PaintWhite", top=False)
    wall_with_holes(ip, "y", C.X_CORR_E, YS + PT / 2, Y1, 0, C.CEIL_LOW, [(11.0, 11.85, 0, 2.05)], PT, "IW_Cafe_PaintWhite", "IW_Cafe_PaintWhite", top=False)
    wall_with_holes(ip, "y", C.X_STAFF_E, YS + PT / 2, Y1, 0, C.CEIL_LOW, [], PT, "IW_Cafe_PaintWhite", "IW_Cafe_ToiletTile", top=False)
    # pantry closet in the kitchen (x 0.2-1.4, y 12.8-13.8)
    wall_with_holes(ip, "x", 12.8, X0, 1.4, 0, C.CEIL_LOW, [(0.35, 1.15, 0, 2.05)], 0.08, "IW_Cafe_KitchenPanel", "IW_Cafe_KitchenPanel", top=False)
    wall_with_holes(ip, "y", 1.4, 12.84, Y1, 0, C.CEIL_LOW, [], 0.08, "IW_Cafe_KitchenPanel", "IW_Cafe_KitchenPanel", top=False)
    # toilets: lobby back wall y 11.76 with the two WC doors, WC split x 9.63
    wall_with_holes(ip, "x", C.Y_TOILET_LOBBY, C.X_STAFF_E + PT / 2, X1, 0, C.CEIL_LOW, [(8.3, 9.0, 0, 2.05), (10.2, 11.1, 0, 2.05)], PT,
                    "IW_Cafe_ToiletTile", "IW_Cafe_ToiletTile", top=False)
    wall_with_holes(ip, "y", C.X_WC_SPLIT, C.Y_TOILET_LOBBY + PT / 2, Y1, 0, C.CEIL_LOW, [], PT, "IW_Cafe_ToiletTile", "IW_Cafe_ToiletTile", top=False)
    # 風除室 (x 10.2-11.8, y 0.12-1.8): glass partitions in black frames, inner door opening x 10.35-11.35, stained-glass transom
    box(ip, 10.17, 10.23, Y0, 1.83, 0, 2.6, "IW_Cafe_SteelBlack", skip="")
    box(ip, 10.19, 10.21, Y0, 1.77, 0.05, 2.55, "IW_Cafe_Glass", skip="")
    box(ip, 10.2, X1, 1.77, 1.83, 2.2, 2.25, "IW_Cafe_SteelBlack")
    box(ip, 10.2, X1, 1.79, 1.81, 2.25, 2.6, "IW_Cafe_StainedGlass", skip="")
    box(ip, 11.35, 11.41, 1.77, 1.83, 0, 2.2, "IW_Cafe_SteelBlack")
    box(ip, 11.41, X1, 1.79, 1.81, 0.05, 2.2, "IW_Cafe_Glass", skip="")
    box(ip, 10.2, 10.35, 1.77, 1.83, 0, 2.2, "IW_Cafe_SteelBlack")
    box(ip, 10.2, X1, 1.77, 1.83, 2.6, C.CEIL_FRONT, "IW_Cafe_PaintWhite")       # header up to the soffit
    box(ip, 10.2, 10.23, Y0, 1.77, 2.6, C.CEIL_FRONT, "IW_Cafe_PaintWhite", skip="X")
    # door pocket guide for the inner sliding leaf (fixed glass screen x 9.3-10.2 at y 1.92)
    box(ip, 9.28, 10.17, 1.98, 2.02, 0, 2.6, "IW_Cafe_SteelBlack", skip="")
    o["Int_Partitions"] = ip

    # ---------------------------------------------------------------- wall claddings (front half white, back half wainscot + plaster)
    cl = MB()
    # back half guest walls: NE wall (siphon zone) brick tile y 7.2-10.54; SW wall wainscot + cream above, y 7.0-10.54
    box(cl, X0, X0 + 0.015, 7.2, YS - 0.06, 0.85, C.CEIL_LOW, "IW_Cafe_BrickTile", skip="x")
    box(cl, X1 - 0.02, X1, 7.0, YS - 0.06, 0, 1.1, "IW_Cafe_Walnut", skip="X")
    box(cl, X1 - 0.03, X1, 7.0, YS - 0.06, 1.1, 1.14, "IW_Cafe_WalnutPlain", skip="X")
    box(cl, X1 - 0.01, X1, 7.0, YS - 0.06, 1.14, C.CEIL_LOW, "IW_Cafe_PlasterCream", skip="X")
    # wainscot on the guest side of the y=10.6 partition (front face y 10.54), around the openings
    for (a0, a1) in ((2.4, 3.7), (4.6, 9.7), (10.5, X1)):
        box(cl, a0, a1, YS - 0.08, YS - 0.06, 0, 1.1, "IW_Cafe_Walnut", skip="Y")
        box(cl, a0, a1, YS - 0.09, YS - 0.06, 1.1, 1.14, "IW_Cafe_WalnutPlain", skip="Y")
    # light-oak slat feature wall behind the register / back bar (NE wall, y 1.0-7.2, z 1.0-2.9)
    box(cl, X0, X0 + 0.03, 1.0, 7.2, 0.9, 2.9, "IW_Cafe_Slats", skip="x")
    # kitchen: white panel walls (already), stainless splashback behind the range and sink
    box(cl, 2.55, 3.40, YS + 0.06, YS + 0.08, 0.85, 1.6, "IW_Cafe_Stainless", skip="y")
    box(cl, 2.05, 3.45, Y1 - 0.02, Y1, 0.85, 1.5, "IW_Cafe_Stainless", skip="Y")
    o["Int_Cladding"] = cl

    # ---------------------------------------------------------------- ceilings
    ce = MB()
    ceil_rect(ce, X0, X1, Y0, 7.2, C.CEIL_FRONT, "IW_Cafe_CeilingCharcoal")
    ceil_rect(ce, X0, X1, 7.2, YS, C.CEIL_LOW, "IW_Cafe_PlasterCream")
    ceil_rect(ce, X0, X1, YS, Y1, C.CEIL_LOW, "IW_Cafe_CeilingWhite")
    ce.poly_n([(X0, 7.2, C.CEIL_LOW), (X1, 7.2, C.CEIL_LOW), (X1, 7.2, C.CEIL_FRONT), (X0, 7.2, C.CEIL_FRONT)], (0, -1, 0), "IW_Cafe_CeilingCharcoal")
    box(ce, 10.23, X1, Y0, 1.77, 2.58, 2.6, "IW_Cafe_CeilingWhite", skip="Z")         # 風除室 ceiling
    # dark-stained beams every 0.9 m across the back half (CD§5)
    for y in (7.55, 8.45, 9.35, 10.25):
        box(ce, X0, X1, y - 0.075, y + 0.075, C.CEIL_LOW - 0.18, C.CEIL_LOW - 0.001, "IW_Cafe_WalnutPlain", skip="Z")
    box(ce, X0, X1, 7.2, 7.32, C.CEIL_LOW - 0.22, C.CEIL_LOW - 0.001, "IW_Cafe_WalnutPlain", skip="Z")
    # front half: exposed ducts, a round duct, cable tray (CD§5)
    box(ce, 5.75, 6.25, 0.5, 7.15, 2.95, 3.25, "IW_Cafe_Duct")
    for y in (1.6, 3.4, 5.2):
        box(ce, 5.4, 6.6, y - 0.2, y + 0.2, 2.9, 2.95, "IW_Cafe_Duct")
        box(ce, 5.5, 6.5, y - 0.15, y + 0.15, 2.895, 2.9, "IW_Cafe_Duct")
    cyl(ce, 4.0, 3.15, X0, X1, 0.14, "IW_Cafe_Duct", n=10, axis="x", caps=(False, False))
    box(ce, X0, X1, 1.85, 2.15, 3.0, 3.02, "IW_Cafe_Duct", skip="")
    for x in (0.8, 3.0, 5.0, 7.0, 9.0, 11.2):
        box(ce, x - 0.01, x + 0.01, 1.85, 2.15, 3.02, C.CEIL_FRONT, "IW_Cafe_Duct", skip="")
    o["Int_Ceiling"] = ce

    # ---------------------------------------------------------------- built-in joinery (bar, counters, booths, banquette, kitchen, toilets)
    o["Int_Joinery"] = joinery()
    return o


def upper_window(mb, side, a0, a1, z0, z1, lit):
    """Aluminium sash window with a blind behind the glass; `side`: front (y=0), sw (x=12), back (y=14)."""
    t = 0.05
    def B(u0, u1, d0, d1, w0, w1, mat, skip=""):
        if side == "front":
            box(mb, u0, u1, d0, d1, w0, w1, mat, skip=skip)
        elif side == "back":
            box(mb, u0, u1, C.DEPTH - d1, C.DEPTH - d0, w0, w1, mat, skip=skip)
        else:
            box(mb, C.WIDTH - d1, C.WIDTH - d0, u0, u1, w0, w1, mat, skip=skip)
    B(a0, a1, 0.02, 0.08, z0, z0 + t, "IW_Cafe_AluFrame")
    B(a0, a1, 0.02, 0.08, z1 - t, z1, "IW_Cafe_AluFrame")
    B(a0, a0 + t, 0.02, 0.08, z0, z1, "IW_Cafe_AluFrame")
    B(a1 - t, a1, 0.02, 0.08, z0, z1, "IW_Cafe_AluFrame")
    m = (a0 + a1) / 2
    B(m - 0.02, m + 0.02, 0.03, 0.08, z0, z1, "IW_Cafe_AluFrame")
    B(a0 + t, a1 - t, 0.05, 0.055, z0 + t, z1 - t, "IW_Cafe_Glass", skip="")
    B(a0 + t, a1 - t, 0.14, 0.15, z0 + t, z1 - t, "IW_Cafe_WindowLit" if lit else "IW_Cafe_Blind", skip="")
    # sill and reveals
    B(a0 - 0.05, a1 + 0.05, -0.06, 0.02, z0 - 0.04, z0, "IW_Cafe_AluFrame")
    B(a0, a1, 0.08, 0.2, z0, z0 + 0.001, "IW_Cafe_ExtPlaster")


def shop_front(ext, iw):
    """Ground-floor front (CD§4, CD§3.1 zones 1-3): black steel frames, mullions every ~1.2 m, showcase x 7.9-9.4, fixed glass
    x 9.4-10.5 (the outer leaf's pocket), outer automatic door x 10.5-11.5, vinyl letters."""
    H = 3.05
    # corner posts and head
    box(ext, 0, WT, 0, WT, 0, H, "IW_Cafe_SteelBlack")
    box(ext, C.WIDTH - WT, C.WIDTH, 0, WT, 0, H, "IW_Cafe_SteelBlack")
    box(ext, WT, C.WIDTH - WT, 0, 0.12, H - 0.08, H, "IW_Cafe_SteelBlack")
    box(ext, WT, 7.9, 0, 0.12, 0, 0.12, "IW_Cafe_SteelBlack")                     # sill
    # banquette glazing x 0.2-7.9, mullions every ~1.28
    xs = [WT + k * (7.9 - WT) / 6 for k in range(7)]
    for x in xs[1:-1]:
        box(ext, x - 0.03, x + 0.03, 0, 0.12, 0.12, H - 0.08, "IW_Cafe_SteelBlack")
    box(ext, 7.87, 7.93, 0, 0.12, 0, H - 0.08, "IW_Cafe_SteelBlack")
    box(ext, WT, 7.87, 0.055, 0.065, 0.12, H - 0.08, "IW_Cafe_Glass", skip="")
    # transom bar at 2.4 across the whole front
    box(ext, WT, C.WIDTH - WT, 0, 0.12, 2.38, 2.44, "IW_Cafe_SteelBlack")
    # showcase x 7.9-9.4: wood base 0-0.6, glass 0.6-1.7 (display box inside y 0.12-0.6), glass above
    box(ext, 7.93, 9.4, 0, 0.6, 0, 0.6, "IW_Cafe_WalnutPlain", skip="z")
    box(ext, 7.93, 9.4, 0.055, 0.065, 0.6, H - 0.08, "IW_Cafe_Glass", skip="")
    box(ext, 7.93, 9.4, 0.065, 0.6, 1.72, 1.78, "IW_Cafe_WalnutPlain")              # display box lid
    box(ext, 7.93, 9.4, 0.58, 0.62, 0.6, 1.72, "IW_Cafe_WalnutPlain")               # display box back
    box(ext, 7.95, 9.38, 0.1, 0.55, 1.69, 1.72, "IW_Cafe_Showcase", skip="")        # cool tube / light panel
    box(ext, 9.37, 9.43, 0, 0.12, 0, H - 0.08, "IW_Cafe_SteelBlack")
    # fixed glass (door pocket) x 9.4-10.5, door frame x 10.5-11.5, fixed x 11.5-11.8
    box(ext, 9.43, 10.47, 0.055, 0.065, 0.05, H - 0.08, "IW_Cafe_Glass", skip="")
    box(ext, 10.47, 10.53, 0, 0.12, 0, H - 0.08, "IW_Cafe_SteelBlack")
    box(ext, 11.47, 11.53, 0, 0.12, 0, H - 0.08, "IW_Cafe_SteelBlack")
    box(ext, 11.53, C.WIDTH - WT, 0.055, 0.065, 0.05, H - 0.08, "IW_Cafe_Glass", skip="")
    box(ext, 10.53, 11.47, 0.055, 0.065, 2.44, H - 0.08, "IW_Cafe_Glass", skip="")   # transom over the door
    box(ext, 10.5, 11.5, 0.0, 0.2, 2.30, 2.38, "IW_Cafe_SteelBlack")                # door head / operator box
    box(ext, 9.4, 11.5, 0.12, 0.2, 2.30, 2.44, "IW_Cafe_SteelBlack")                # sliding track inside
    # food samples in the showcase (CD§3.1 zone 2): Napolitan, pudding à la mode, cream soda x3, pizza toast, morning set
    samples(ext)
    # vinyl letters (white, cutout) on the glass: shop name on the banquette glass, hours on the fixed glass by the door
    sign_quad(ext, (2.2, -0.001, 1.55), "-y", 1.2, 0.3, "IW_Cafe_Vinyl", cellr("vinyl", "glass_name"))
    sign_quad(ext, (9.95, -0.001, 1.45), "-y", 0.9, 0.225, "IW_Cafe_Vinyl", cellr("vinyl", "door_hours"))
    sign_quad(ext, (9.95, -0.001, 1.15), "-y", 0.9, 0.225, "IW_Cafe_Vinyl", cellr("vinyl", "door_rules"))
    sign_quad(ext, (11.0, -0.001, 2.47), "-y", 0.8, 0.2, "IW_Cafe_Vinyl", cellr("vinyl", "door_auto"))
    sign_quad(ext, (11.65, -0.001, 1.30), "-y", 0.24, 0.06, "IW_Cafe_SignsFlat", cellr("signs", "cashless"))
    # お盆 notice taped inside the fixed glass, facing out
    sign_quad(ext, (9.7, 0.068, 1.0), "-y", 0.21, 0.30, "IW_Cafe_Paper", cellr("paper", "obon_notice"))
    # the exit sign above the inner door, facing into the café (CD§6, always lit)
    box(iw, 10.6, 11.2, 1.83, 1.9, 2.70, 2.92, "IW_Cafe_ExitGreen")
    sign_quad(iw, (10.9, 1.901, 2.81), "+y", 0.58, 0.2, "IW_Cafe_SignsAlways", cellr("signs", "exit"))


def samples(mb):
    """食品サンプル on the showcase shelf (z 0.6), with price cards (CD§3.1 zone 2). Simple shapes, own."""
    z = 0.6
    plates = [(8.15, "napolitan"), (8.5, "pudding"), (8.82, "soda_g"), (8.97, "soda_r"), (9.12, "soda_b"), (9.27, "toast")]
    for x, kind in plates:
        if kind.startswith("soda"):
            cyl(mb, x, 0.35, z, z + 0.16, 0.035, "IW_Cafe_Glass", n=8, r1=0.045)
            cyl(mb, x, 0.35, z + 0.01, z + 0.14, 0.032, {"soda_g": "IW_Cafe_FoodGreen", "soda_r": "IW_Cafe_FoodRed", "soda_b": "IW_Cafe_Showcase"}[kind] if kind != "soda_b" else "IW_Cafe_FoodGreen", n=8, r1=0.04)
            sphere(mb, x, 0.35, z + 0.165, 0.03, "IW_Cafe_FoodCream", n=8, m=4)
            sphere(mb, x + 0.01, 0.33, z + 0.2, 0.008, "IW_Cafe_FoodRed", n=6, m=3)
        else:
            cyl(mb, x, 0.33, z, z + 0.015, 0.11 if kind != "pudding" else 0.09, "IW_Cafe_Ceramic", n=14)
            if kind == "napolitan":
                cyl(mb, x, 0.33, z + 0.015, z + 0.05, 0.08, "IW_Cafe_FoodRed", n=10, r1=0.04)
            elif kind == "pudding":
                cyl(mb, x, 0.33, z + 0.015, z + 0.07, 0.04, "IW_Cafe_FoodYellow", n=10, r1=0.03)
                cyl(mb, x, 0.33, z + 0.07, z + 0.08, 0.03, "IW_Cafe_FoodBrown", n=10)
                sphere(mb, x + 0.055, 0.34, z + 0.03, 0.02, "IW_Cafe_FoodCream", n=6, m=3)
                sphere(mb, x - 0.055, 0.32, z + 0.03, 0.018, "IW_Cafe_FoodRed", n=6, m=3)
            else:
                box(mb, x - 0.06, x + 0.06, 0.27, 0.39, z + 0.015, z + 0.045, "IW_Cafe_FoodYellow")
                box(mb, x - 0.055, x + 0.055, 0.275, 0.385, z + 0.045, z + 0.05, "IW_Cafe_FoodRed")
    for k, x in enumerate((8.15, 8.5, 8.97, 9.27, 8.15, 8.82)):
        if k >= 4:
            continue
        sign_quad(mb, (x, 0.12, z + 0.04), "-y", 0.1, 0.05, "IW_Cafe_MenuFlat", cellr("menu", "card_%d" % (k + 1)))


def ac_unit(mb, x, y, z, along="x"):
    """AC outdoor unit 0.8 x 0.3 x 0.6 with a fan grille, standing on z."""
    box(mb, x - 0.4, x + 0.4, y - 0.15, y + 0.15, z, z + 0.6, "IW_Cafe_PlasticWhite", skip="z")
    cyl(mb, x - 0.08, z + 0.3, y - 0.152, y - 0.151, 0.2, "IW_Cafe_PlasticBlack", n=12, axis="y")


# ================================================================================================ joinery
def joinery():
    j = MB()
    # ---------------- bar strip (CD§3: back bar 0.2-0.65 h 0.85, aisle 0.65-1.6, counter 1.6-2.4)
    box(j, X0, 0.65, 1.0, YS - 0.06, 0, 0.82, "IW_Cafe_WalnutPlain", skip="z", mats={"X": "IW_Cafe_OakLight"})
    box(j, X0, 0.67, 1.0, 7.2, 0.82, 0.86, "IW_Cafe_Stainless")
    box(j, X0, 0.67, 7.2, YS - 0.06, 0.82, 0.86, "IW_Cafe_StoneGreen")
    # open shelves above the back bar (on the slat wall) and the brick wall
    for z in (1.75, 2.25):
        box(j, X0, 0.5, 1.2, 7.0, z, z + 0.03, "IW_Cafe_OakLight")
    for z in (1.4, 1.85):
        box(j, X0, 0.45, 7.4, 10.3, z, z + 0.04, "IW_Cafe_WalnutPlain")
    # customer counter front (chain part y 1.0-7.2): staff work top 0.9 (stainless), raised ledge 1.05 (black stone), slat front
    box(j, 1.6, 2.4, 1.0, 7.2, 0, 0.88, "IW_Cafe_SteelBlack", skip="z", mats={"X": "IW_Cafe_Slats", "y": "IW_Cafe_Slats"})
    box(j, 1.58, 2.12, 1.0, 7.2, 0.88, 0.92, "IW_Cafe_Stainless")
    box(j, 2.1, 2.42, 1.0, 7.2, 0.88, 1.03, "IW_Cafe_SteelBlack")
    box(j, 2.08, 2.46, 0.98, 7.2, 1.03, 1.07, "IW_Cafe_StoneBlack")
    box(j, 2.4, 2.43, 1.0, 7.2, 0.0, 0.1, "IW_Cafe_SteelBlack")                     # kick
    # siphon counter (kissaten, y 7.2-9.7): walnut front, green stone top at 1.0, brass foot rail
    box(j, 1.6, 2.4, 7.2, 9.7, 0, 0.96, "IW_Cafe_WalnutPlain", skip="z", mats={"X": "IW_Cafe_Walnut"})
    box(j, 1.56, 2.5, 7.2, 9.72, 0.96, 1.0, "IW_Cafe_StoneGreen")
    cyl(j, 2.55, 0.2, 7.3, 9.6, 0.022, "IW_Cafe_Brass", n=8, axis="y")
    for y in (7.4, 8.45, 9.5):
        box(j, 2.4, 2.56, y - 0.015, y + 0.015, 0.19, 0.21, "IW_Cafe_Brass")
    # bar end panel at the front (y 0.12-1.0) and the counter return to the back bar at the front end
    box(j, 1.6, 2.4, 0.5, 1.0, 0, 1.07, "IW_Cafe_Slats", skip="z")
    box(j, X0, 1.6, 0.5, 0.62, 0, 1.07, "IW_Cafe_WalnutPlain", skip="z")
    # under-counter: milk fridge carcass y 3.6-4.8 (door = kit), dishwasher under the back bar y 8.0-8.6, drawers carcass
    for (ya, yb, za, zb) in ((3.6, 4.8, 0.05, 0.08), (3.6, 4.8, 0.78, 0.8), (3.6, 3.62, 0.05, 0.8), (4.78, 4.8, 0.05, 0.8)):
        box(j, 1.58, 1.62, ya, yb, za, zb, "IW_Cafe_Stainless")                       # milk fridge frame (door = kit)
    box(j, 1.62, 2.05, 3.62, 4.78, 0.08, 0.78, "IW_Cafe_FridgeInside", skip="x")
    box(j, 0.64, 0.66, 8.0, 8.6, 0.05, 0.8, "IW_Cafe_Stainless")
    box(j, 1.58, 1.6, 2.35, 2.85, 0.7, 0.86, "IW_Cafe_PlasticBlack")                 # till drawer slot
    # ---------------- front banquette (x 3.0-7.8, against the glass): seat 0.45, depth 0.5, back to 0.9
    box(j, 3.0, 7.8, Y0 + 0.02, 0.65, 0, 0.42, "IW_Cafe_WalnutPlain", skip="z")
    box(j, 3.0, 7.8, Y0 + 0.02, 0.67, 0.42, 0.47, "IW_Cafe_Velvet")
    box(j, 3.0, 7.8, Y0 + 0.02, 0.22, 0.47, 0.9, "IW_Cafe_Velvet")
    box(j, 2.95, 3.0, Y0 + 0.02, 0.67, 0, 0.9, "IW_Cafe_WalnutPlain")
    box(j, 7.8, 7.85, Y0 + 0.02, 0.67, 0, 0.9, "IW_Cafe_WalnutPlain")
    # ---------------- window counter (x 11.35-11.8, y 2.0-7.0) at 1.0 m, light oak, black brackets
    box(j, 11.33, X1, 2.0, 7.0, 0.97, 1.0, "IW_Cafe_OakLight")
    for y in (2.2, 3.85, 5.5, 6.8):
        box(j, 11.75, X1, y - 0.02, y + 0.02, 0.75, 0.97, "IW_Cafe_SteelBlack")
    # ---------------- booths (x 4.75-9.55, y 8.4-10.54): 3 booths of 4, benches 0.5 deep, buttoned velvet, walnut frames
    for b in range(3):
        x0 = 4.75 + b * 1.6
        for (bx0, bx1, back_side) in ((x0, x0 + 0.5, "x"), (x0 + 1.1, x0 + 1.6, "X")):
            box(j, bx0, bx1, 8.7, YS - 0.06, 0, 0.4, "IW_Cafe_WalnutPlain", skip="z")
            box(j, bx0, bx1, 8.7, YS - 0.06, 0.4, 0.46, "IW_Cafe_Velvet")
            bk0, bk1 = (bx0, bx0 + 0.12) if back_side == "x" else (bx1 - 0.12, bx1)
            box(j, bk0, bk1, 8.7, YS - 0.06, 0.46, 1.15, "IW_Cafe_Velvet")
            box(j, bk0 - 0.005 if back_side == "x" else bk0, bk1 + (0.005 if back_side == "X" else 0), 8.68, YS - 0.06, 1.15, 1.2, "IW_Cafe_WalnutPlain")
            box(j, bx0, bx1, 8.66, 8.7, 0, 1.2 if True else 0.46, "IW_Cafe_WalnutPlain")
    # ---------------- kitchen fit-out (x 0.2-3.48, y 10.66-13.8)
    k0 = YS + PT / 2
    box(j, 1.05, 2.55, k0, k0 + 0.6, 0, 0.85, "IW_Cafe_Stainless", skip="z")         # cold table
    box(j, 1.04, 2.56, k0, k0 + 0.62, 0.85, 0.88, "IW_Cafe_Stainless")
    box(j, 2.6, 3.2, k0, k0 + 0.6, 0, 0.85, "IW_Cafe_Stainless", skip="z")           # 2-burner range
    for x in (2.75, 3.05):
        cyl(j, x, k0 + 0.3, 0.85, 0.88, 0.09, "IW_Cafe_PlasticBlack", n=10)
    box(j, 2.5, 3.3, k0, k0 + 0.6, 1.8, 2.2, "IW_Cafe_Stainless")                    # hood
    box(j, 2.8, 3.0, k0, k0 + 0.3, 2.2, C.CEIL_LOW, "IW_Cafe_Stainless", skip="Z")
    box(j, 2.05, 3.45, Y1 - 0.6, Y1, 0, 0.85, "IW_Cafe_Stainless", skip="z")         # 3-bowl sink (bowls as dark insets)
    for k in range(3):
        x = 2.15 + k * 0.45
        box(j, x, x + 0.4, Y1 - 0.5, Y1 - 0.12, 0.851, 0.852, "IW_Cafe_Duct")
    box(j, 1.45, 2.05, Y1 - 0.6, Y1, 0, 1.4, "IW_Cafe_Stainless")                    # door-type dishwasher
    box(j, X0, 1.0, 10.8, 12.0, 0, 1.9, "IW_Cafe_Stainless", skip="X")               # 2-door fridge carcass (front = kit doors)
    box(j, 0.98, 1.0, 10.8, 12.0, 0.0, 0.05, "IW_Cafe_Stainless")
    box(j, 0.6, 0.98, 10.85, 11.95, 0.08, 1.82, "IW_Cafe_FridgeInside", skip="x")
    box(j, 3.1, 3.46, 12.0, 12.4, 0.8, 0.95, "IW_Cafe_Ceramic")                     # hand-wash basin
    box(j, 3.44, 3.46, 12.05, 12.35, 1.2, 1.5, "IW_Cafe_PlasticWhite")              # paper towel
    for z in (1.5, 1.9):
        box(j, 0.2, 0.5, 12.1, 12.75, z, z + 0.03, "IW_Cafe_Stainless")              # wall shelves
    for z in (0.3, 0.8, 1.3, 1.8):
        box(j, X0, 1.36, 13.4, Y1, z, z + 0.03, "IW_Cafe_Stainless")                 # pantry shelving
    # ---------------- staff room: locker carcass (doors = kit), desk, bench frame lives in the kit
    # locker bank 6 x 0.3 m (CD§3.3): hollow compartments with a shelf, doors are kit pieces
    for k in range(7):
        x = 5.9 + k * 0.3
        box(j, x - 0.01, x + 0.01, Y1 - 0.5, Y1, 0.08, 1.8, "IW_Cafe_SteelGrey", skip="Y")
    box(j, 5.89, 7.71, Y1 - 0.5, Y1, 1.78, 1.8, "IW_Cafe_SteelGrey", skip="Y")
    box(j, 5.89, 7.71, Y1 - 0.5, Y1, 0, 0.08, "IW_Cafe_SteelGrey", skip="Yz")
    box(j, 5.9, 7.7, Y1 - 0.02, Y1, 0.08, 1.78, "IW_Cafe_SteelGrey", skip="Y")
    for k in range(6):
        x = 5.9 + k * 0.3
        box(j, x + 0.01, x + 0.29, Y1 - 0.48, Y1 - 0.02, 1.38, 1.4, "IW_Cafe_SteelGrey")
        cyl(j, x + 0.15, 1.65, Y1 - 0.4, Y1 - 0.1, 0.006, "IW_Cafe_Stainless", n=4, axis="y")
    box(j, 6.6, 7.6, k0, k0 + 0.6, 0.70, 0.73, "IW_Cafe_OakLight")                   # desk
    for x in (6.62, 7.56):
        box(j, x, x + 0.03, k0 + 0.02, k0 + 0.58, 0, 0.7, "IW_Cafe_SteelGrey")
    # switch panel backplate by the staff door (CD§7; the three switches are kit pieces Cafe_Switch)
    box(j, 3.08, 3.42, YS - PT / 2 - 0.012, YS - PT / 2, 1.14, 1.36, "IW_Cafe_SteelGrey", skip="Y")
    # ---------------- toilets
    box(j, C.X_STAFF_E + PT / 2, 8.5, 10.72, 11.64, 0.75, 0.82, "IW_Cafe_StoneBlack")  # lobby basin counter
    cyl(j, 8.23, 11.18, 0.70, 0.82, 0.17, "IW_Cafe_Ceramic", n=12)
    box(j, C.X_STAFF_E + PT / 2, C.X_STAFF_E + PT / 2 + 0.01, 10.75, 11.6, 1.0, 1.8, "IW_Cafe_Mirror")
    wc(j, 8.78, 13.45, -1)
    wc(j, 11.35, 13.1, -1)
    box(j, 10.95, 11.0, 12.4, 13.6, 0.7, 0.74, "IW_Cafe_Stainless")                  # grab rail
    box(j, 9.7, 9.72, 12.0, 13.0, 0.75, 0.78, "IW_Cafe_Stainless")
    box(j, 9.66, 9.76, 12.2, 12.9, 0.85, 1.3, "IW_Cafe_PlasticWhite")                # baby bench (folded)
    cyl(j, 9.9, 12.2, 0.72, 0.82, 0.16, "IW_Cafe_Ceramic", n=12)                     # accessible basin
    return j


def wc(mb, x, y, face):
    """Western WC pan with a washlet panel, front towards -y."""
    box(mb, x - 0.2, x + 0.2, y - 0.1, y + 0.35, 0, 0.42, "IW_Cafe_Ceramic")
    cyl(mb, x, y - 0.2, 0.0, 0.40, 0.18, "IW_Cafe_Ceramic", n=12)
    box(mb, x - 0.2, x + 0.2, y - 0.38, y + 0.3, 0.40, 0.44, "IW_Cafe_PlasticWhite")
    box(mb, x - 0.22, x + 0.22, y + 0.15, y + 0.33, 0.44, 0.85, "IW_Cafe_Ceramic")
    box(mb, x + 0.28, x + 0.33, y - 0.25, y + 0.05, 0.55, 0.7, "IW_Cafe_PlasticWhite")


# ================================================================================================ fixed props (CD§8)
def props():
    """Chunks Cafe_Props_Bar, Cafe_Props_Floor, Cafe_Props_Back: {chunk: {object: MB}}. Small things go to Small_* objects."""
    bar, bar_s = MB(), MB()
    zt = 0.92                      # staff work top
    # pastry case (y 1.1-2.1) on the ledge side
    box(bar, 1.75, 2.35, 1.1, 2.1, zt, zt + 0.08, "IW_Cafe_SteelBlack")
    box(bar, 1.76, 2.34, 1.11, 2.09, zt + 0.08, zt + 0.55, "IW_Cafe_Glass", skip="")
    box(bar, 1.77, 2.33, 1.12, 2.08, zt + 0.5, zt + 0.51, "IW_Cafe_PastryLight", skip="")
    for k in range(6):
        sphere(bar_s, 1.95 + (k % 2) * 0.2, 1.25 + (k // 2) * 0.3, zt + 0.12, 0.05, "IW_Cafe_FoodBrown" if k % 3 else "IW_Cafe_FoodCream", n=8, m=4, zcut=(0, 1))
    # register + card terminal (y 2.4-2.8), facing the guest (+x); order-here sign hangs above
    box(bar, 2.12, 2.42, 2.35, 2.85, 1.07, 1.12, "IW_Cafe_PlasticBlack")
    box(bar, 2.15, 2.4, 2.4, 2.8, 1.12, 1.36, "IW_Cafe_PlasticBlack")
    box(bar, 2.39, 2.41, 2.52, 2.68, 1.28, 1.34, "IW_Cafe_LEDGreen")                   # customer display (small)
    box(bar, 2.0, 2.15, 2.44, 2.76, 1.36, 1.39, "IW_Cafe_PlasticBlack")                  # staff touch screen on a stem
    box(bar, 1.97, 2.0, 2.44, 2.76, 1.34, 1.58, "IW_Cafe_PlasticBlack")
    box(bar, 1.969, 1.97, 2.46, 2.74, 1.36, 1.56, "IW_Cafe_Showcase", skip="X")
    box(bar, 2.3, 2.42, 2.9, 3.0, 1.07, 1.2, "IW_Cafe_PlasticBlack")
    sign_quad(bar, (2.4, 2.6, 2.05), "+x", 0.6, 0.15, "IW_Cafe_SignsLit", cellr("signs", "order_here"))
    box(bar, 2.38, 2.41, 2.3, 2.9, 1.97, 2.13, "IW_Cafe_SteelBlack")
    # grinders x2, espresso machine 2-group (y 3.6-4.42), knock box, ice bin, blender, pick-up
    for y in (3.25, 3.48):
        box(bar, 1.75, 2.05, y - 0.1, y + 0.1, zt, zt + 0.45, "IW_Cafe_SteelBlack")
        cyl(bar, 1.9, y, zt + 0.45, zt + 0.62, 0.06, "IW_Cafe_Glass", n=8, r1=0.08)
    box(bar, 1.7, 2.1, 3.6, 4.42, zt, zt + 0.42, "IW_Cafe_Stainless")
    box(bar, 1.68, 1.72, 3.62, 4.40, zt + 0.08, zt + 0.42, "IW_Cafe_SteelBlack")
    for y in (3.8, 4.22):
        cyl(bar, 1.66, y, zt + 0.22, zt + 0.26, 0.035, "IW_Cafe_Stainless", n=8)
        box(bar, 1.5, 1.68, y - 0.02, y + 0.02, zt + 0.2, zt + 0.22, "IW_Cafe_PlasticBlack")   # portafilter handles
    box(bar, 1.66, 1.69, 3.68, 3.72, zt + 0.32, zt + 0.34, "IW_Cafe_LEDRed")
    box(bar, 1.7, 2.1, 3.6, 4.42, zt + 0.42, zt + 0.5, "IW_Cafe_Stainless")
    box(bar, 1.75, 1.95, 4.55, 4.72, zt, zt + 0.12, "IW_Cafe_PlasticBlack")          # knock box
    box(bar, 1.65, 2.05, 5.1, 5.55, zt - 0.01, zt + 0.001, "IW_Cafe_Duct")           # ice bin lid line
    box(bar, 1.75, 1.95, 5.75, 5.97, zt, zt + 0.15, "IW_Cafe_SteelBlack")            # blender
    cyl(bar, 1.85, 5.86, zt + 0.15, zt + 0.42, 0.07, "IW_Cafe_Glass", n=8, r1=0.085)
    box(bar, 2.12, 2.42, 6.4, 7.0, 1.07, 1.075, "IW_Cafe_Stainless")                # pick-up plate
    cyl(bar, 2.25, 6.7, 2.2, C.CEIL_FRONT, 0.004, "IW_Cafe_SteelBlack", n=4)
    cyl(bar, 2.25, 6.7, 2.0, 2.2, 0.12, "IW_Cafe_SteelBlack", n=12, r1=0.03)
    cyl(bar, 2.25, 6.7, 1.998, 2.0, 0.115, "IW_Cafe_LightWarm", n=12)
    sign_quad(bar, (2.44, 6.7, 1.15), "+x", 0.4, 0.1, "IW_Cafe_SignsLit", cellr("signs", "pickup"))
    for k, y in enumerate((6.5, 6.62, 6.74)):                                           # number stands
        box(bar_s, 2.2, 2.26, y, y + 0.06, 1.07, 1.19, "IW_Cafe_SteelBlack")
    # back bar: batch brewer, hot-water tower, syrup rack, cup stacks, bean hoppers
    box(bar, 0.25, 0.6, 2.0, 2.5, 0.86, 1.46, "IW_Cafe_Stainless")
    box(bar, 0.25, 0.6, 2.7, 2.95, 0.86, 1.36, "IW_Cafe_Stainless")
    box(bar, 0.3, 0.6, 1.2, 1.6, 0.86, 1.16, "IW_Cafe_SteelBlack")
    for k in range(5):
        cyl(bar_s, 0.45, 1.25 + k * 0.07, 0.86, 1.15, 0.025, "IW_Cafe_Glass", n=6)
    for k in range(9):
        y = 3.2 + k * 0.25
        cyl(bar_s, 0.4, y, 0.86, 0.86 + 0.25 + (k % 3) * 0.05, 0.045, "IW_Cafe_CupPaper" if k % 2 else "IW_Cafe_Ceramic", n=8)
    for k in range(14):                                                               # ceramic cups on the open shelves
        y = 1.4 + k * 0.4
        cyl(bar_s, 0.35, y, 1.78, 1.86, 0.04, "IW_Cafe_Ceramic", n=8)
        cyl(bar_s, 0.35, y + 0.15, 2.28, 2.38, 0.035, "IW_Cafe_Glass", n=8)
    # milk jugs, tamper
    for y in (4.9, 5.0):
        cyl(bar_s, 1.85, y, zt, zt + 0.11, 0.04, "IW_Cafe_Stainless", n=8, r1=0.035)
    # menu boards above the bar (4 x 1.2 x 0.6, lit), facing the queue (+x)
    for k, nm in enumerate(("board_coffee", "board_other", "board_food", "board_morning")):
        y = 1.6 + k * 1.35
        box(bar, 1.92, 1.97, y - 0.62, y + 0.62, 2.22, 2.88, "IW_Cafe_SteelBlack")
        sign_quad(bar, (1.971, y, 2.55), "+x", 1.2, 0.6, "IW_Cafe_Menu", cellr("menu", nm))
        for dy in (-0.5, 0.5):
            cyl(bar, 1.945, y + dy, 2.88, C.CEIL_FRONT, 0.004, "IW_Cafe_SteelBlack", n=4)
    # track with spots above the bar front (3000 K)
    box(bar, 2.2, 2.25, 1.0, 7.0, 3.22, 3.26, "IW_Cafe_SteelBlack")
    for y in (1.6, 2.95, 4.3, 5.65):
        cyl(bar, 2.25, y, 3.05, 3.22, 0.045, "IW_Cafe_SteelBlack", n=8)
        cyl(bar, 2.25, y, 3.049, 3.05, 0.04, "IW_Cafe_LightWarm", n=8)
    # menu stand + tray stack at the queue start
    box(bar, 2.6, 2.64, 1.55, 1.59, 0, 1.1, "IW_Cafe_SteelBlack")
    box(bar, 2.5, 2.75, 1.45, 1.7, 0, 0.02, "IW_Cafe_SteelBlack")
    sign_quad(bar, (2.62, 1.57, 1.22), "-x", 0.2, 0.3, "IW_Cafe_MenuFlat", cellr("menu", "photo_1"))
    sign_quad(bar, (2.66, 1.57, 1.22), "+x", 0.2, 0.3, "IW_Cafe_MenuFlat", cellr("menu", "photo_2"))
    # siphon corner: 3 siphons on halogen heaters, nel-drip stand, kettles, bean jars, old brass scale
    for y in (7.8, 8.4, 9.0):
        box(bar, 1.75, 1.9, y - 0.12, y + 0.12, 1.0, 1.1, "IW_Cafe_SteelBlack")
        cyl(bar, 1.82, y, 1.1, 1.105, 0.05, "IW_Cafe_HeaterGlow", n=10)
        sphere(bar_s, 1.82, y, 1.17, 0.06, "IW_Cafe_Glass", n=8, m=5)
        cyl(bar_s, 1.82, y, 1.22, 1.42, 0.035, "IW_Cafe_Glass", n=8)
        box(bar_s, 1.86, 1.88, y - 0.04, y + 0.04, 1.1, 1.45, "IW_Cafe_Brass")
    box(bar, 0.3, 0.6, 9.3, 9.9, 0.86, 1.3, "IW_Cafe_WalnutPlain")                  # nel-drip stand
    for y in (9.45, 9.75):
        cyl(bar_s, 0.45, y, 1.3, 1.36, 0.06, "IW_Cafe_Ceramic", n=8, r1=0.03)
    for y in (8.3, 8.6):
        cyl(bar_s, 0.45, y, 0.86, 1.0, 0.07, "IW_Cafe_Stainless", n=8, r1=0.05)       # drip kettles
    for k in range(8):
        cyl(bar_s, 0.3, 7.6 + k * 0.32, 1.44, 1.62, 0.06, "IW_Cafe_Glass", n=8)
        cyl(bar_s, 0.3, 7.6 + k * 0.32, 1.44, 1.56, 0.055, "IW_Cafe_BeanJar", n=8)
    box(bar, 2.1, 2.35, 9.45, 9.65, 1.0, 1.08, "IW_Cafe_Brass")
    # siphon-counter pendants (3 small glass, 2700 K)
    for y in (7.8, 8.6, 9.4):
        cyl(bar, 2.2, y, 2.05, C.CEIL_LOW, 0.004, "IW_Cafe_SteelBlack", n=4)
        sphere(bar, 2.2, y, 1.97, 0.09, "IW_Cafe_LightWarm", n=10, m=6)
    o = {"Cafe_Props_Bar": {"Int_BarProps": bar, "Small_Bar": bar_s}}

    # ---------------- floor: tables, stools, sofa corner, condiments, lamps, plants, prints, clock
    fl, fl_s = MB(), MB()
    def table2(x, y, top="IW_Cafe_OakLight", w=0.6, d=0.6, h=0.72, pedestal=False):
        box(fl, x - w / 2, x + w / 2, y - d / 2, y + d / 2, h - 0.03, h, top)
        if pedestal:
            cyl(fl, x, y, 0, 0.03, 0.25, "IW_Cafe_SteelBlack", n=10)
            cyl(fl, x, y, 0.03, h - 0.03, 0.04, "IW_Cafe_SteelBlack", n=8)
        else:
            for (dx, dy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                box(fl, x + dx * (w / 2 - 0.05) - 0.015, x + dx * (w / 2 - 0.05) + 0.015, y + dy * (d / 2 - 0.05) - 0.015,
                    y + dy * (d / 2 - 0.05) + 0.015, 0, h - 0.03, "IW_Cafe_SteelBlack")
    for (x, y) in ((4.9, 3.0), (6.9, 3.0), (4.9, 5.2), (6.9, 5.2)):
        table2(x, y)
    table2(8.9, 5.0, w=0.75, d=1.2)
    for x in (3.7, 5.2, 6.7):
        table2(x, 1.1)
    for k in range(3):                                                                # booth tables: marble on black pedestals
        table2(4.75 + k * 1.6 + 0.8, 9.7, top="IW_Cafe_Marble", w=0.6, d=0.75, pedestal=True)
    # high stools: window counter x6, siphon counter x4
    for (x, y) in [(11.0, 2.4 + k * 0.8) for k in range(6)] + [(2.78, 7.6 + k * 0.6) for k in range(4)]:
        cyl(fl, x, y, 0.62, 0.66, 0.18, "IW_Cafe_SteelBlack" if x > 5 else "IW_Cafe_Leather", n=12)
        cyl(fl, x, y, 0.03, 0.62, 0.025, "IW_Cafe_SteelBlack", n=6)
        cyl(fl, x, y, 0.0, 0.03, 0.2, "IW_Cafe_SteelBlack", n=12)
        cyl(fl, x, y, 0.25, 0.27, 0.17, "IW_Cafe_SteelBlack", n=12, caps=(False, False))
    # sofa corner: leather 2-seat sofa against the SW wall, 2 armchairs, low table, brass floor lamp
    sofa(fl, 11.4, 8.9, 1.4, "x")
    sofa(fl, 10.85, 7.68, 0.72, "y")
    sofa(fl, 10.85, 10.15, 0.72, "Y")
    box(fl, 10.55, 10.95, 8.4, 9.4, 0.38, 0.42, "IW_Cafe_WalnutPlain")
    for (dx, dy) in ((0.57, 8.45), (0.93, 8.45), (0.93, 9.35), (0.57, 9.35)):
        box(fl, 10.0 + dx - 0.015, 10.0 + dx + 0.015, dy - 0.015, dy + 0.015, 0, 0.38, "IW_Cafe_WalnutPlain")
    cyl(fl, 11.55, 10.3, 0, 0.03, 0.16, "IW_Cafe_Brass", n=10)
    cyl(fl, 11.55, 10.3, 0.03, 1.4, 0.012, "IW_Cafe_Brass", n=6)
    cyl(fl, 11.55, 10.3, 1.4, 1.65, 0.2, "IW_Cafe_LightWarm", n=12, r1=0.12)
    # booth pendants (stained glass, 2400 K) and brass sconces
    for k in range(3):
        x = 4.75 + k * 1.6 + 0.8
        cyl(fl, x, 9.7, 1.85, C.CEIL_LOW - 0.18, 0.004, "IW_Cafe_SteelBlack", n=4)
        cyl(fl, x, 9.7, 1.55, 1.85, 0.19, "IW_Cafe_LightAmber", n=8, r1=0.06)
        cyl(fl, x, 9.7, 1.85, 1.88, 0.06, "IW_Cafe_Brass", n=8)
    for x in (6.35, 7.95):
        box(fl, x - 0.05, x + 0.05, YS - 0.1, YS - 0.06, 1.55, 1.75, "IW_Cafe_Brass")
        cyl(fl, x, YS - 0.18, 1.72, 1.86, 0.05, "IW_Cafe_LightAmber", n=8, r1=0.07)
    # window-counter linear pendants (3), main-floor downlights (12 cans)
    for y in (2.8, 4.5, 6.2):
        box(fl, 11.4, 11.5, y - 0.6, y + 0.6, 2.2, 2.26, "IW_Cafe_SteelBlack")
        box(fl, 11.405, 11.495, y - 0.58, y + 0.58, 2.199, 2.2, "IW_Cafe_LightLinear", skip="")
        for dy in (-0.5, 0.5):
            cyl(fl, 11.45, y + dy, 2.26, C.CEIL_FRONT, 0.003, "IW_Cafe_SteelBlack", n=4)
    for (x, y) in DOWNLIGHTS:
        cyl(fl, x, y, 2.95, C.CEIL_FRONT, 0.065, "IW_Cafe_SteelBlack", n=10)
        cyl(fl, x, y, 2.949, 2.95, 0.055, "IW_Cafe_LightWarm", n=10)
    # condiment station + tray return (x 9.0-10.6, y 6.6-7.2), newspaper rack
    box(fl, 9.0, 10.6, 6.6, 7.18, 0, 0.92, "IW_Cafe_WalnutPlain", skip="z")
    box(fl, 8.98, 10.62, 6.58, 7.18, 0.92, 0.95, "IW_Cafe_StoneBlack")
    box(fl, 9.0, 10.6, 7.1, 7.18, 0.95, 1.6, "IW_Cafe_WalnutPlain")
    box(fl, 9.9, 10.55, 6.65, 7.1, 1.25, 1.28, "IW_Cafe_WalnutPlain")                  # tray-return shelf
    sign_quad(fl, (10.22, 7.095, 1.45), "-y", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "return"))
    box(fl, 9.1, 9.4, 6.75, 7.05, 0.95, 1.45, "IW_Cafe_Stainless")                     # water dispenser
    sign_quad(fl, (9.5, 7.095, 1.5), "-y", 0.36, 0.09, "IW_Cafe_SignsFlat", cellr("signs", "self_water"))
    for k in range(6):
        cyl(fl_s, 9.5 + k * 0.07, 6.8, 0.95, 1.05, 0.03, "IW_Cafe_Glass", n=6)
    box(fl_s, 9.95, 10.4, 6.68, 7.0, 0.95, 1.0, "IW_Cafe_SteelBlack")                  # tray stack
    box(fl, 10.65, 11.05, 6.78, 7.15, 0, 1.1, "IW_Cafe_WalnutPlain")                   # newspaper rack
    for k in range(4):
        box(fl_s, 10.68, 11.02, 6.80 + k * 0.08, 6.82 + k * 0.08, 0.6, 1.08, "IW_Cafe_Paper")
    sign_quad(fl, (10.85, 6.775, 0.95), "-y", 0.36, 0.09, "IW_Cafe_SignsFlat", cellr("signs", "newspaper"))
    # floor signs: toilets, umbrella stand, coir mat, potted plants, framed prints, wall clocks
    sign_quad(fl, (10.1, YS - 0.061, 2.25), "-y", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "toilet"))
    cyl(fl, 10.45, 0.35, 0, 0.5, 0.12, "IW_Cafe_SteelBlack", n=10)
    box(fl, 10.3, 11.7, 0.15, 1.65, 0.0, 0.012, "IW_Cafe_Coir")
    for (x, y) in ((2.65, 6.9), (11.6, 1.95), (9.7, 0.4), (3.35, 10.25)):
        cyl(fl, x, y, 0, 0.35, 0.16, "IW_Cafe_Ceramic", n=10, r1=0.18)
        cyl(fl, x, y, 0.33, 0.34, 0.16, "IW_Cafe_Soil", n=10)
        sphere(fl, x, y, 0.85, 0.32, "IW_Cafe_Leaf", n=8, m=5)
        cyl(fl, x, y, 0.34, 0.6, 0.02, "IW_Cafe_FoodBrown", n=5)
    prints = [((11.79, 8.0, 1.6), "-x", "print_1"), ((11.79, 9.4, 1.6), "-x", "print_2"), ((6.35 - 0.8, YS - 0.07, 1.75), "-y", "print_3"),
              ((X0 + 0.01, 8.6, 2.05), "+x", "print_1"), ((9.2 - 0.4, YS - 0.07, 1.75), "-y", "print_2"), ((5.0, 0.2, 2.55), "+y", "print_3")]
    for (c, ax, nm) in prints:
        w = 0.45
        cx, cy, cz = c
        if ax in ("-x", "+x"):
            s = -1 if ax == "-x" else 1
            box(fl, cx - (0.03 if s < 0 else 0), cx + (0.03 if s > 0 else 0), cy - w / 2 - 0.03, cy + w / 2 + 0.03, cz - w / 2 - 0.03, cz + w / 2 + 0.03, "IW_Cafe_WalnutPlain")
            sign_quad(fl, (cx + s * 0.031, cy, cz), ax, w, w, "IW_Cafe_Paper", cellr("paper", nm))
        else:
            s = -1 if ax == "-y" else 1
            box(fl, cx - w / 2 - 0.03, cx + w / 2 + 0.03, cy - (0.03 if s < 0 else 0), cy + (0.03 if s > 0 else 0), cz - w / 2 - 0.03, cz + w / 2 + 0.03, "IW_Cafe_WalnutPlain")
            sign_quad(fl, (cx, cy + s * 0.031, cz), ax, w, w, "IW_Cafe_Paper", cellr("paper", nm))
    for (c, ax) in (((X0 + 0.02, 4.2, 3.05), "+x"), ((9.0, YS - 0.07, 2.2), "-y")):
        cx, cy, cz = c
        if ax == "+x":
            cyl(fl, cy, cz, cx, cx + 0.04, 0.16, "IW_Cafe_SteelBlack", n=14, axis="x")
            sign_quad(fl, (cx + 0.041, cy, cz), "+x", 0.28, 0.28, "IW_Cafe_Paper", cellr("paper", "clock"))
        else:
            cyl(fl, cx, cz, cy - 0.04, cy, 0.16, "IW_Cafe_Brass", n=14, axis="y")
            sign_quad(fl, (cx, cy - 0.041, cz), "-y", 0.28, 0.28, "IW_Cafe_Paper", cellr("paper", "clock"))
    # wall signs in the guest area
    sign_quad(fl, (4.15, YS - 0.061, 2.2), "-y", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "staff_only"))
    sign_quad(fl, (2.43, 5.0, 0.6), "+x", 0.5, 0.125, "IW_Cafe_SignsFlat", cellr("signs", "no_smoking"))
    sign_quad(fl, (X0 + 0.04, 3.2, 1.2), "+x", 0.36, 0.42, "IW_Cafe_SignsFlat", cellr("signs", "fire_manager"))
    sign_quad(fl, (X0 + 0.04, 5.0, 1.25), "+x", 0.32, 0.37, "IW_Cafe_SignsFlat", cellr("signs", "permit"))
    # floor arrows in the queue lane (thin dark quads)
    for y in (2.2, 3.4, 4.6, 5.8):
        fl.poly_n([(3.1, y + 0.25, 0.002), (3.3, y - 0.05, 0.002), (2.9, y - 0.05, 0.002)], (0, 0, 1), "IW_Cafe_FasciaCharcoal")
    # toilet lobby: in-use indicators, toilet signs
    sign_quad(fl, (8.65, C.Y_TOILET_LOBBY - 0.061, 2.2), "-y", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "toilet_wc"))
    sign_quad(fl, (10.65, C.Y_TOILET_LOBBY - 0.061, 2.2), "-y", 0.5, 0.125, "IW_Cafe_SignsFlat", cellr("signs", "toilet_acc"))
    sign_quad(fl, (9.15, C.Y_TOILET_LOBBY - 0.061, 1.5), "-y", 0.16, 0.04, "IW_Cafe_SignsLit", cellr("signs", "vacant"))
    sign_quad(fl, (11.3, C.Y_TOILET_LOBBY - 0.061, 1.5), "-y", 0.16, 0.04, "IW_Cafe_SignsLit", cellr("signs", "vacant"))
    for (x, y) in TOILET_LIGHTS:
        cyl(fl, x, y, C.CEIL_LOW - 0.01, C.CEIL_LOW, 0.08, "IW_Cafe_LightWarm", n=10)
    o["Cafe_Props_Floor"] = {"Int_FloorProps": fl, "Small_Floor": fl_s}

    # ---------------- back: kitchen, staff room, corridor
    bk, bk_s = MB(), MB()
    k0 = YS + PT / 2
    box(bk, 1.2, 1.65, k0 + 0.1, k0 + 0.45, 0.88, 1.18, "IW_Cafe_SteelBlack")       # toaster oven
    box(bk, 1.75, 2.25, k0 + 0.05, k0 + 0.45, 0.88, 1.17, "IW_Cafe_PlasticWhite")    # microwave
    box(bk, 1.78, 2.0, k0 + 0.04, k0 + 0.05, 0.92, 1.12, "IW_Cafe_PlasticBlack")
    for (x, y) in ((3.2, 13.0), (0.5, 12.5)):
        cyl(bk, x, y, 0, 0.65, 0.2, "IW_Cafe_PlasticWhite", n=10)                    # trash with lid
        cyl(bk, x, y, 0.65, 0.68, 0.21, "IW_Cafe_PlasticBlack", n=10)
    for z in (0.33, 0.83, 1.33):                                                        # pantry contents
        for k in range(4):
            box(bk_s, 0.25 + k * 0.27, 0.48 + k * 0.27, 13.45, 13.75, z, z + 0.25 + (k % 2) * 0.1, "IW_Cafe_Cardboard")
    for k in range(5):
        cyl(bk_s, 0.3 + k * 0.08, 12.4, 1.53, 1.75, 0.03, "IW_Cafe_Glass", n=6)          # syrup bottles
    box(bk, 0.98, 1.02, 11.0, 11.05, 1.5, 1.7, "IW_Cafe_PlasticWhite")                # thermometer
    sign_quad(bk, (1.03, 11.6, 1.6), "+x", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "fridge_temp"))
    sign_quad(bk, (3.47, 12.6, 1.5), "-x", 0.2, 0.3, "IW_Cafe_Paper", cellr("paper", "handwash_poster"))
    sign_quad(bk, (3.47, 12.2, 1.7), "-x", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "handwash"))
    sign_quad(bk, (2.0, Y1 - 0.01, 1.7), "-y", 0.21, 0.30, "IW_Cafe_Paper", cellr("paper", "fridge_log"))
    sign_quad(bk, (3.0, YS + 0.07, 2.3), "+y", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "gas_check"))
    cyl(bk, 1.8, YS + 0.07, 2.15, 2.19, 0.13, "IW_Cafe_SteelBlack", n=12, axis="y")
    sign_quad(bk, (1.8, YS + 0.111, 2.17), "+y", 0.24, 0.24, "IW_Cafe_Paper", cellr("paper", "clock"))
    # corridor: fire extinguisher, mop sink, bucket, signs
    cyl(bk, 4.55, 13.55, 0, 0.5, 0.08, "IW_Cafe_FoodRed", n=10)
    box(bk, 3.65, 4.15, 13.3, 13.78, 0, 0.45, "IW_Cafe_Stainless")                   # mop sink
    cyl(bk, 4.0, 12.9, 0, 0.3, 0.15, "IW_Cafe_SafetyYellow", n=10)                    # bucket
    sign_quad(bk, (4.15, Y1 - 0.01, 2.2), "-y", 0.6, 0.21, "IW_Cafe_SignsAlways", cellr("signs", "exit"))
    box(bk, 3.85, 4.45, Y1 - 0.06, Y1 - 0.011, 2.1, 2.31, "IW_Cafe_ExitGreen")
    sign_quad(bk, (4.15, Y1 - 0.011, 1.75), "-y", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "back_door"))
    sign_quad(bk, (4.15, YS + 0.061, 2.2), "+y", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "staff_only_en"))
    sign_quad(bk, (3.66, 11.43, 2.2), "+x", 0.3, 0.075, "IW_Cafe_SignsFlat", cellr("signs", "kitchen"))
    sign_quad(bk, (4.69, 11.43, 2.2), "-x", 0.3, 0.075, "IW_Cafe_SignsFlat", cellr("signs", "staff_room"))
    sign_quad(bk, (4.69, 13.12, 2.2), "-x", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "upstairs"))
    # security keypad by the back door
    box(bk, 3.53, 3.6, 13.3, 13.45, 1.3, 1.5, "IW_Cafe_PlasticWhite")
    box(bk, 3.525, 3.53, 13.33, 13.36, 1.45, 1.47, "IW_Cafe_LEDRed")
    # staff room: time clock + card rack, PC, receipt printer, ledger, safe, small fridge, mirror, coat rack, apron box, umbrella
    box(bk, C.X_CORR_E + 0.06, C.X_CORR_E + 0.2, 12.1, 12.3, 1.2, 1.45, "IW_Cafe_PlasticWhite")
    box(bk, C.X_CORR_E + 0.06, C.X_CORR_E + 0.1, 12.35, 12.75, 1.0, 1.6, "IW_Cafe_SteelGrey")
    for k in range(6):
        box(bk_s, C.X_CORR_E + 0.1, C.X_CORR_E + 0.11, 12.38 + k * 0.06, 12.42 + k * 0.06, 1.35, 1.55, "IW_Cafe_Paper")
    box(bk, 7.0, 7.45, k0 + 0.05, k0 + 0.1, 0.73, 1.05, "IW_Cafe_PlasticBlack")       # monitor
    box(bk, 7.15, 7.3, k0 + 0.1, k0 + 0.2, 0.73, 0.75, "IW_Cafe_PlasticBlack")
    box(bk, 6.7, 6.9, k0 + 0.1, k0 + 0.3, 0.73, 0.85, "IW_Cafe_PlasticWhite")        # receipt printer
    box(bk_s, 6.95, 7.3, k0 + 0.3, k0 + 0.55, 0.73, 0.76, "IW_Cafe_FoodGreen")        # ledger
    box(bk, 6.75, 7.2, k0 + 0.05, k0 + 0.5, 0, 0.5, "IW_Cafe_SteelGrey")             # floor safe
    box(bk, 6.74, 6.75, k0 + 0.1, k0 + 0.3, 0.3, 0.42, "IW_Cafe_PlasticBlack")
    box(bk, 4.9, 5.4, Y1 - 0.5, Y1, 0, 0.85, "IW_Cafe_PlasticWhite")                 # staff fridge
    box(bk, 4.92, 4.94, Y1 - 0.48, Y1 - 0.46, 0.7, 0.72, "IW_Cafe_LEDGreen")
    box(bk, C.X_CORR_E + 0.06, C.X_CORR_E + 0.07, 12.8, 13.2, 1.1, 1.8, "IW_Cafe_Mirror")
    cyl(bk, 5.6, 13.55, 0, 1.75, 0.015, "IW_Cafe_SteelBlack", n=6)                    # coat rack
    cyl(bk, 5.6, 13.55, 0, 0.02, 0.2, "IW_Cafe_SteelBlack", n=8)
    box(bk_s, 5.5, 5.7, 13.45, 13.65, 1.3, 1.65, "IW_Cafe_FabricGreen")
    box(bk, 6.0, 6.6, Y1 - 0.45, Y1 - 0.05, 1.8, 2.1, "IW_Cafe_Cardboard")            # box of spare aprons
    box(bk, 6.7, 7.5, Y1 - 0.45, Y1 - 0.05, 1.8, 2.25, "IW_Cafe_Cardboard")
    cyl(bk, 5.15, 12.6, 0, 0.9, 0.015, "IW_Cafe_PlasticBlack", n=6)                   # forgotten umbrella
    cyl(bk, 5.15, 12.6, 0.15, 0.85, 0.05, "IW_Cafe_ExitGreen", n=8, r1=0.02)
    sign_quad(bk, (C.X_CORR_E + 0.061, 12.0, 1.85), "+x", 0.32, 0.37, "IW_Cafe_SignsFlat", cellr("signs", "fire_manager"))
    o["Cafe_Props_Back"] = {"Int_BackProps": bk, "Small_Back": bk_s}
    return o


def sofa(mb, x, y, length, back):
    """Brown leather-look sofa / armchair. back: which side the backrest is on ('x' = -x side ... 'Y' = +y side)."""
    d = 0.75
    if back in ("x", "X"):
        x0, x1 = x - d / 2, x + d / 2
        y0, y1 = y - length / 2, y + length / 2
    else:
        x0, x1 = x - length / 2, x + length / 2
        y0, y1 = y - d / 2, y + d / 2
    box(mb, x0, x1, y0, y1, 0.08, 0.42, "IW_Cafe_Leather")
    for (a, b, c, e) in ((x0, x1, y0, y0 + 0.12), (x0, x1, y1 - 0.12, y1)) if back in ("x", "X") else ((x0, x0 + 0.12, y0, y1), (x1 - 0.12, x1, y0, y1)):
        box(mb, a, b, c, e, 0.08, 0.62, "IW_Cafe_Leather")
    if back == "x":
        box(mb, x0, x0 + 0.18, y0, y1, 0.42, 0.85, "IW_Cafe_Leather")
    elif back == "X":
        box(mb, x1 - 0.18, x1, y0, y1, 0.42, 0.85, "IW_Cafe_Leather")
    elif back == "y":
        box(mb, x0, x1, y0, y0 + 0.18, 0.42, 0.85, "IW_Cafe_Leather")
    else:
        box(mb, x0, x1, y1 - 0.18, y1, 0.42, 0.85, "IW_Cafe_Leather")
    for (a, b) in ((x0 + 0.05, y0 + 0.05), (x1 - 0.05, y0 + 0.05), (x1 - 0.05, y1 - 0.05), (x0 + 0.05, y1 - 0.05)):
        cyl(mb, a, b, 0, 0.08, 0.02, "IW_Cafe_WalnutPlain", n=6)


DOWNLIGHTS = [(x, y) for y in (1.0, 3.2, 5.4) for x in (3.6, 5.8, 8.0)] + [(10.1, 3.2), (10.1, 5.4), (6.9, 6.8)]
TOILET_LIGHTS = [(9.0, 11.2), (10.7, 11.2), (8.78, 12.8), (10.7, 12.8)]


# ================================================================================================ outside works
def outside():
    """Cafe_Outside: side passage slab and yard, block walls, bin enclosure, AC units on brackets, gas meter, stand sign."""
    o = MB()
    zg = -C.FFL + 0.05                                    # passage slab top = world y 0.05
    box(o, C.WIDTH, 13.5, -0.0, 15.6, zg - 0.15, zg, "IW_Cafe_SlabConcrete", skip="z")
    box(o, -0.4, C.WIDTH, C.DEPTH, 15.6, zg - 0.15, zg, "IW_Cafe_SlabConcrete", skip="zy")
    # block wall: along x 13.5 (y 0.43-15.6), along y 15.6 (x -0.4..13.5), NE stub along x -0.4 (y 13.0-15.6); h 1.2, t 0.12
    hw = 1.2 + zg
    box(o, 13.44, 13.56, 0.43, 15.66, zg - 0.15, hw, "IW_Cafe_BlockWall", skip="z")
    box(o, -0.46, 13.44, 15.54, 15.66, zg - 0.15, hw, "IW_Cafe_BlockWall", skip="z")
    box(o, -0.46, -0.34, 13.0, 15.54, zg - 0.15, hw, "IW_Cafe_BlockWall", skip="z")
    for (a0, a1, b0, b1) in ((13.42, 13.58, 0.43, 15.68), (-0.48, 13.42, 15.52, 15.68), (-0.48, -0.32, 13.0, 15.52)):
        box(o, a0, a1, b0, b1, hw, hw + 0.04, "IW_Cafe_RoofConcrete", skip="z")
    # bin enclosure (x 9.5-11.7, y 14.2-15.4): steel frame, mesh sides (dark), lid; 3 bins inside
    box(o, 9.5, 11.7, 14.2, 15.4, zg, zg + 0.03, "IW_Cafe_SteelGrey", skip="z")
    for (x, y) in ((9.5, 14.2), (11.7, 14.2), (9.5, 15.4), (11.7, 15.4)):
        box(o, x - 0.03, x + 0.03, y - 0.03, y + 0.03, zg, zg + 1.25, "IW_Cafe_SteelGrey")
    box(o, 9.47, 11.73, 14.17, 15.43, zg + 1.25, zg + 1.3, "IW_Cafe_SteelGrey")
    for (x0, x1, y0, y1) in ((9.5, 11.7, 15.39, 15.4), (9.49, 9.5, 14.2, 15.4), (11.7, 11.71, 14.2, 15.4)):
        box(o, x0, x1, y0, y1, zg + 0.1, zg + 1.2, "IW_Cafe_Duct", skip="")
    for k, mat in enumerate(("IW_Cafe_ExitGreen", "IW_Cafe_SafetyYellow", "IW_Cafe_FoodRed")):
        x = 9.85 + k * 0.7
        cyl(o, x, 14.85, zg, zg + 0.8, 0.26, mat, n=10)
        cyl(o, x, 14.85, zg + 0.8, zg + 0.84, 0.28, "IW_Cafe_PlasticBlack", n=10)
    sign_quad(o, (10.6, 14.17, zg + 1.0), "-y", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "garbage"))
    # AC outdoor units on brackets on the SW wall (CD§4) + gas meter + piping
    for y in (8.6, 9.6):
        box(o, C.WIDTH, C.WIDTH + 0.4, y - 0.4, y - 0.36, 2.25, 2.28, "IW_Cafe_SteelBlack")
        box(o, C.WIDTH, C.WIDTH + 0.4, y + 0.36, y + 0.4, 2.25, 2.28, "IW_Cafe_SteelBlack")
        box(o, C.WIDTH + 0.02, C.WIDTH + 0.34, y - 0.4, y + 0.4, 2.28, 2.88, "IW_Cafe_PlasticWhite")
        cyl(o, y - 0.08, 2.58, C.WIDTH + 0.34, C.WIDTH + 0.345, 0.2, "IW_Cafe_PlasticBlack", n=12, axis="x")
        box(o, C.WIDTH, C.WIDTH + 0.05, y + 0.2, y + 0.25, 2.88, 3.4, "IW_Cafe_PlasticWhite")
    box(o, C.WIDTH, C.WIDTH + 0.18, 12.8, 13.1, 1.0, 1.35, "IW_Cafe_PlasticWhite")
    box(o, C.WIDTH, C.WIDTH + 0.04, 12.93, 12.97, 0, 1.0, "IW_Cafe_SafetyYellow")
    # the old stand sign 「喫茶 よたか」 by the door (lit box on legs, CD§4)
    sx, sy = 8.9, -0.55
    for dx in (-0.18, 0.18):
        box(o, sx + dx - 0.015, sx + dx + 0.015, sy - 0.015, sy + 0.015, -0.02, 0.35, "IW_Cafe_SteelBlack")
    box(o, sx - 0.22, sx + 0.22, sy - 0.1, sy + 0.1, 0.35, 1.25, "IW_Cafe_WalnutPlain", skip="yY")
    sign_quad(o, (sx, sy - 0.101, 0.8), "-y", 0.44, 0.88, "IW_Cafe_SignsLit", cellr("signs", "stand"))
    sign_quad(o, (sx, sy + 0.101, 0.8), "+y", 0.44, 0.88, "IW_Cafe_SignsLit", cellr("signs", "stand"))
    return {"Cafe_Outside": {"Ext_Outside": o}}
