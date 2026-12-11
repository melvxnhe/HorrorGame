"""cafe_geo.py - the static geometry of よたか珈琲店 in the café-local frame (cafe_common.py): shell, built-in joinery, fixed props,
outside works. Returns {chunk: {object name: MB}}. Owner: café modeller. Plan: CD§3 (with the changes listed in reports/cafe.md).

Object names inside the chunks decide what the Unity side does with them (GameAssembler.Cafe): `Int_*` interior (lightmap scale
for ~10 texels/m), `Ext_*` exterior, `Floor_*` one footstep surface each (IwWorldBuilder: one collider = one PhysicsMaterial),
`Small_*` no collider (cups, jars, paper; removed by GameAssembler.Cafe).
"""
import math

import cafe_common as C
from cafe_lib import MB, box, cyl, sphere, wall_with_holes, rod, slab

WT, PT = C.WALL_T, C.PART_T
X0, X1 = WT, C.WIDTH - WT            # interior x 0.2 .. 11.8
Y0, Y1 = 0.12, C.DEPTH - WT          # interior y 0.12 .. 13.8 (front glazing 0 .. 0.12)
YS = C.Y_SERVICE                     # 10.6
ATLAS = {}                           # filled by cafe_build from Cafe_Atlas_index.json

# Every object each world chunk must export (review C2-B X1: Int_Walls was built but never exported). cafe_build.check_exported()
# fails the build when one is missing or empty, when a chunk exports an object not listed here, or when a filled MB made by
# shell() / props() / outside() reaches no chunk. The list also goes into cafe.json "chunkObjects" for GameAssembler.CafeChunks.
EXPECTED_OBJECTS = {
    "Cafe_Shell": ["Floor_Tile", "Floor_Checker", "Floor_Service", "Floor_Wood", "Floor_Carpet", "Ext_Shell", "Int_Walls",
                   "Int_Partitions", "Int_Cladding", "Int_Ceiling", "Int_Joinery"],
    "Cafe_Props_Bar": ["Int_BarProps", "Small_Bar"],
    "Cafe_Props_Floor": ["Int_FloorProps", "Small_Floor"],
    "Cafe_Props_Back": ["Int_BackProps", "Small_Back"],
    "Cafe_Outside": ["Ext_Outside"],
}


def cellr(atlas, name):
    return ATLAS[atlas][name]


def sign_quad(mb, center, normal_axis, w, h, mat, rect, flip=False):
    """Flat sign quad centred at `center`, facing along normal_axis ('+x', '-x', '+y', '-y', '+z')."""
    import cafe_lib
    if cafe_lib.RECORD is not None:
        cafe_lib.RECORD.append(("quad", id(mb), (center, normal_axis, w, h), mat))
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


def paper_back(mb, center, w, h):
    """The blank back (+y side) of a sheet taped to the inside of the front glass facing the street (one-sided quads, cafe_faces)."""
    cx, cy, cz = center
    mb.poly_n([(cx - w / 2, cy, cz - h / 2), (cx + w / 2, cy, cz - h / 2), (cx + w / 2, cy, cz + h / 2), (cx - w / 2, cy, cz + h / 2)],
              (0, 1, 0), "IW_Cafe_CupPaper")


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
    # Outer walls (review F2): cream plaster up to the fascia line (FASCIA1 3.75), the 1979 ivory 二丁掛 tile above it on every
    # face (IW_Cafe_ExtMosaic, own texture Cafe_Mosaic), an aluminium drip band at the upper floor level.
    def outer_wall(axis, c, a0, a1, holes, side):
        lo = [h for h in holes if h[3] <= C.FASCIA1]
        hi = [h for h in holes if h[2] >= C.FASCIA1]
        wall_with_holes(ext, axis, c, a0, a1, 0, C.FASCIA1, lo, WT, "IW_Cafe_ExtPlaster", "IW_Cafe_ExtPlaster", "IW_Cafe_ExtPlaster", sides=side, top=False)
        wall_with_holes(ext, axis, c, a0, a1, C.FASCIA1, C.PARAPET, hi, WT, "IW_Cafe_ExtMosaic", "IW_Cafe_ExtMosaic", "IW_Cafe_ExtMosaic", sides=side)
    # NE wall (x 0 .. 0.2), full height to the roof; interior face only on the ground floor
    outer_wall("y", WT / 2, WT, C.DEPTH - WT, [], "-")
    wall_with_holes(iw, "y", WT / 2, Y0, Y1, 0, C.CEIL_FRONT, [], WT, "IW_Cafe_PaintWhite", "IW_Cafe_PaintWhite", sides="+", reveals=False, ends=False, top=False)
    # SW wall (x 11.8 .. 12.0): window-counter glazing y 2.0-7.0, upper window y 3.0-4.6
    sw_holes = [(2.0, 7.0, 0.12, 3.0), (3.0, 4.6, 4.9, 6.2)]
    outer_wall("y", C.WIDTH - WT / 2, WT, C.DEPTH - WT, sw_holes, "+")
    wall_with_holes(iw, "y", C.WIDTH - WT / 2, Y0, Y1, 0, C.CEIL_FRONT, [(2.0, 7.0, 0.12, 3.0)], WT, "IW_Cafe_PaintWhite", "IW_Cafe_PaintWhite", sides="-", reveals=False, ends=False, top=False)
    # back wall (y 13.8 .. 14.0): back door x 3.62-4.62 (review D1), kitchen window x 1.8-2.6, upper windows
    bk_holes = [(C.BACK_DOOR_X0, C.BACK_DOOR_X1, 0, 2.05), (1.8, 2.6, 1.5, 2.1), (8.0, 9.2, 4.9, 6.0)]
    outer_wall("x", C.DEPTH - WT / 2, 0, C.WIDTH, bk_holes, "+")
    # drip band at the upper floor (review F2): NE, SW, back and front
    zb0, zb1 = C.FLOOR2 - 0.04, C.FLOOR2 + 0.02
    box(ext, -0.03, 0.0, 0.0, C.DEPTH, zb0, zb1, "IW_Cafe_AluFrame", skip="X")
    box(ext, C.WIDTH, C.WIDTH + 0.03, 0.0, C.DEPTH, zb0, zb1, "IW_Cafe_AluFrame", skip="x")
    box(ext, -0.03, C.WIDTH + 0.03, C.DEPTH, C.DEPTH + 0.03, zb0, zb1, "IW_Cafe_AluFrame", skip="y")
    box(ext, -0.03, C.WIDTH + 0.03, -0.03, 0.0, zb0, zb1, "IW_Cafe_AluFrame", skip="Y")
    wall_with_holes(iw, "x", C.DEPTH - WT / 2, X0, X1, 0, C.CEIL_LOW, [(C.BACK_DOOR_X0, C.BACK_DOOR_X1, 0, 2.05), (1.8, 2.6, 1.5, 2.1)], WT, "IW_Cafe_KitchenPanel", "IW_Cafe_KitchenPanel", sides="-", reveals=False, ends=False, top=False)
    # back-door threshold (the 0.2 m wall depth had no floor: a slot into the slab, cafe_faces) and the kitchen window's frame
    # with frosted ribbed glass (the hole was open to the yard)
    box(iw, C.BACK_DOOR_X0, C.BACK_DOOR_X1, Y1, C.DEPTH, -0.02, 0.0, "IW_Cafe_Stainless", skip="z")
    kx0, kx1, kz0, kz1 = 1.8, 2.6, 1.5, 2.1
    for (a, b, c0, c1) in ((kx0, kx1, kz0, kz0 + 0.04), (kx0, kx1, kz1 - 0.04, kz1), (kx0, kx0 + 0.04, kz0, kz1), (kx1 - 0.04, kx1, kz0, kz1),
                           ((kx0 + kx1) / 2 - 0.015, (kx0 + kx1) / 2 + 0.015, kz0, kz1)):
        box(iw, a, b, Y1 + 0.04, C.DEPTH - 0.04, c0, c1, "IW_Cafe_AluFrame")
    box(iw, kx0 + 0.04, kx1 - 0.04, Y1 + 0.09, Y1 + 0.11, kz0 + 0.04, kz1 - 0.04, "IW_Cafe_GlassRibbed", skip="")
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
    for xc in (2.175, 5.925):                                                        # printed valance (review G1, extra atlas)
        sign_quad(ext, (xc, -1.0115, 2.51), "-y", 3.5, 0.2, "IW_Cafe_Extra", cellr("extra", "valance"))
    for x in (0.4, 4.05, 7.7):
        box(ext, x - 0.015, x + 0.015, -1.0, 0.0, 2.6, 2.64, "IW_Cafe_SteelBlack")
    # projecting sign (突き出し看板, review F1): a vertical name sign 0.45 x 1.35 at the SW corner, よたか珈琲店 top to bottom with
    # the mark small at the top (signs atlas 'blade', 1:3), lit both faces, on two black brackets; seen from Route 122
    bx0, bx1, by0, by1, bz0, bz1 = C.WIDTH - 0.17, C.WIDTH - 0.01, -0.64, -0.17, 3.95, 5.32
    for z in (4.12, 5.12):
        box(ext, C.WIDTH - 0.11, C.WIDTH - 0.07, by1, 0.0, z, z + 0.05, "IW_Cafe_SteelBlack")
    box(ext, bx0, bx1, by0, by1, bz0, bz1, "IW_Cafe_FasciaCharcoal")
    sign_quad(ext, (bx1 + 0.001, (by0 + by1) / 2, (bz0 + bz1) / 2), "+x", 0.45, 1.35, "IW_Cafe_SignsLit", cellr("signs", "blade"))
    sign_quad(ext, (bx0 - 0.001, (by0 + by1) / 2, (bz0 + bz1) / 2), "-x", 0.45, 1.35, "IW_Cafe_SignsLit", cellr("signs", "blade"))
    # roof: AC outdoor units x2, the kitchen exhaust as a rooftop cowl (the old duct up the back wall would cut the new external
    # stair, review A4), a roof hatch
    for (x, y) in ((7.4, 12.2), (8.6, 12.2)):
        ac_unit(ext, x, y, C.ROOF, "y")
    box(ext, 2.7, 3.1, 12.6, 13.0, C.ROOF, C.ROOF + 0.55, "IW_Cafe_Stainless", skip="z")
    box(ext, 2.6, 3.2, 12.5, 13.1, C.ROOF + 0.55, C.ROOF + 0.6, "IW_Cafe_Stainless")
    box(ext, 2.75, 3.05, 12.65, 12.95, C.ROOF + 0.6, C.ROOF + 0.75, "IW_Cafe_Duct", skip="z")
    box(ext, 5.0, 5.8, 9.0, 9.8, C.ROOF, C.ROOF + 0.35, "IW_Cafe_SteelGrey", skip="z")
    o["Ext_Shell"] = ext
    # review C2-B X1: the interior faces of the outer walls (NE, SW, back), the front bulkhead and the front exit sign. They were
    # built into `iw` but never exported, so Unity (back-face culling) showed the yard and the sky through the back rooms' walls.
    # cafe_build.check_exported() now fails the build if an expected object (EXPECTED_OBJECTS) or a filled MB is not exported.
    o["Int_Walls"] = iw

    # ---------------------------------------------------------------- interior partitions
    ip = MB()
    # y = 10.6 line: pass window, staff door, toilets doorway
    wall_with_holes(ip, "x", YS, X0, X1, 0, C.CEIL_LOW, [(0.9, 1.8, 1.05, 1.55), (C.STAFF_DOOR_X0, C.STAFF_DOOR_X1, 0, 2.05), (9.7, 10.5, 0, 2.1)], PT,
                    "IW_Cafe_PlasterCream", "IW_Cafe_KitchenPanel", top=False)
    # kitchen | corridor | staff room | toilets
    # review D1: kitchen and staff-room doors at y 11.55-12.40, past the staff door's swing (cafe_common)
    side_door = [(C.Y_SIDE_DOOR0, C.Y_SIDE_DOOR1, 0, 2.05)]
    wall_with_holes(ip, "y", C.X_KITCHEN_E, YS + PT / 2, Y1, 0, C.CEIL_LOW, side_door, PT, "IW_Cafe_KitchenPanel", "IW_Cafe_PaintWhite", top=False)
    wall_with_holes(ip, "y", C.X_CORR_E, YS + PT / 2, Y1, 0, C.CEIL_LOW, side_door, PT, "IW_Cafe_PaintWhite", "IW_Cafe_PaintWhite", top=False)
    # top track of the kitchen's sliding door on the corridor face (the leaf parks towards the back door side, +y)
    box(ip, C.X_CORR0, C.X_CORR0 + 0.07, C.Y_SIDE_DOOR0 - 0.05, C.Y_SIDE_DOOR1 + 0.9, 2.06, 2.13, "IW_Cafe_AluFrame")
    wall_with_holes(ip, "y", C.X_STAFF_E, YS + PT / 2, Y1, 0, C.CEIL_LOW, [], PT, "IW_Cafe_PaintWhite", "IW_Cafe_ToiletTile", top=False)
    # pantry closet in the kitchen (x 0.2-1.4, y 13.05-13.8; a reach-in 食品庫, review D1 keeps 0.9 m in front of its door)
    wall_with_holes(ip, "x", C.PANTRY_Y, X0, 1.4, 0, C.CEIL_LOW, [(0.35, 1.15, 0, 2.05)], 0.08, "IW_Cafe_KitchenPanel", "IW_Cafe_KitchenPanel", top=False)
    wall_with_holes(ip, "y", 1.4, C.PANTRY_Y + 0.04, Y1, 0, C.CEIL_LOW, [], 0.08, "IW_Cafe_KitchenPanel", "IW_Cafe_KitchenPanel", top=False)
    # toilets: lobby back wall y 11.76 with the two WC doors, WC split x 9.63
    wall_with_holes(ip, "x", C.Y_TOILET_LOBBY, C.X_STAFF_E + PT / 2, X1, 0, C.CEIL_LOW, [(8.3, 9.0, 0, 2.05), (10.2, 11.1, 0, 2.05)], PT,
                    "IW_Cafe_ToiletTile", "IW_Cafe_ToiletTile", top=False)
    wall_with_holes(ip, "y", C.X_WC_SPLIT, C.Y_TOILET_LOBBY + PT / 2, Y1, 0, C.CEIL_LOW, [], PT, "IW_Cafe_ToiletTile", "IW_Cafe_ToiletTile", top=False)
    # 風除室 (x 10.2-11.8, y 0.12-1.8): glass partitions in black frames, inner door opening x 10.35-11.35, stained-glass transom
    # review C2-B M6: the side screen is a black steel FRAME around the glass (two posts, head, sill), not a solid 6 cm slab
    box(ip, 10.17, 10.23, Y0, Y0 + 0.05, 0, 2.6, "IW_Cafe_SteelBlack", skip="")
    box(ip, 10.17, 10.23, 1.78, 1.83, 0, 2.6, "IW_Cafe_SteelBlack", skip="")
    box(ip, 10.17, 10.23, Y0 + 0.05, 1.78, 2.55, 2.6, "IW_Cafe_SteelBlack", skip="")
    box(ip, 10.17, 10.23, Y0 + 0.05, 1.78, 0, 0.05, "IW_Cafe_SteelBlack", skip="")
    box(ip, 10.19, 10.21, Y0 + 0.05, 1.78, 0.05, 2.55, "IW_Cafe_Glass", skip="")
    box(ip, 10.2, X1, 1.77, 1.83, 2.2, 2.25, "IW_Cafe_SteelBlack")
    box(ip, 10.2, X1, 1.79, 1.81, 2.25, 2.6, "IW_Cafe_StainedGlass", skip="")
    box(ip, 11.35, 11.41, 1.77, 1.83, 0, 2.2, "IW_Cafe_SteelBlack")
    box(ip, 11.41, X1, 1.79, 1.81, 0.05, 2.2, "IW_Cafe_Glass", skip="")
    box(ip, 10.2, 10.35, 1.77, 1.83, 0, 2.2, "IW_Cafe_SteelBlack")
    box(ip, 10.2, X1, 1.77, 1.83, 2.6, C.CEIL_FRONT, "IW_Cafe_PaintWhite")       # header up to the soffit
    box(ip, 10.2, 10.23, Y0, 1.77, 2.6, C.CEIL_FRONT, "IW_Cafe_PaintWhite", skip="X")
    # door pocket screen for the inner sliding leaf: fixed glass x 9.33-10.12 at y 1.99-2.01 in a black frame (review C2-B M6: it was
    # a solid 0.9 x 2.6 m black panel)
    for (a, b) in ((9.28, 9.33), (10.12, 10.17)):
        box(ip, a, b, 1.98, 2.02, 0, 2.6, "IW_Cafe_SteelBlack", skip="")
    box(ip, 9.33, 10.12, 1.98, 2.02, 2.55, 2.6, "IW_Cafe_SteelBlack", skip="")
    box(ip, 9.33, 10.12, 1.98, 2.02, 0, 0.05, "IW_Cafe_SteelBlack", skip="")
    box(ip, 9.33, 10.12, 1.99, 2.01, 0.05, 2.55, "IW_Cafe_Glass", skip="")
    o["Int_Partitions"] = ip

    # ---------------------------------------------------------------- wall claddings (front half white, back half wainscot + plaster)
    cl = MB()
    # back half guest walls: NE wall (siphon zone) brick tile y 7.2-10.54; SW wall wainscot + cream above, y 7.0-10.54
    box(cl, X0, X0 + 0.015, 7.2, YS - 0.06, 0.85, C.CEIL_LOW, "IW_Cafe_BrickTile", skip="x")
    box(cl, X1 - 0.02, X1, 7.0, YS - 0.06, 0, 1.1, "IW_Cafe_Walnut", skip="X")
    box(cl, X1 - 0.03, X1, 7.0, YS - 0.06, 1.1, 1.14, "IW_Cafe_WalnutPlain", skip="X")
    box(cl, X1 - 0.01, X1, 7.0, YS - 0.06, 1.14, C.CEIL_LOW, "IW_Cafe_PlasterCream", skip="X")
    # wainscot on the guest side of the y=10.6 partition (front face y 10.54), around the openings
    for (a0, a1) in ((2.4, C.STAFF_DOOR_X0), (C.STAFF_DOOR_X1, 9.7), (10.5, X1)):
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
    for y in (2.1, 4.3, 6.3):            # review C2-B M5: clear of the downlight cans at y 3.2 / 5.4 (was 1.6, 3.4, 5.2)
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
    # food samples in the showcase (CD§3.1 zone 2, review B2): three tiers, 15 replicas, price cards
    samples(ext)
    # vinyl letters (white, cutout) on the glass: shop name on the banquette glass, hours on the fixed glass by the door
    sign_quad(ext, (2.2, -0.001, 1.55), "-y", 1.2, 0.3, "IW_Cafe_Vinyl", cellr("vinyl", "glass_name"))
    sign_quad(ext, (9.95, -0.001, 1.45), "-y", 0.9, 0.225, "IW_Cafe_Vinyl", cellr("vinyl", "door_hours"))
    sign_quad(ext, (9.95, -0.001, 1.15), "-y", 0.9, 0.225, "IW_Cafe_Vinyl", cellr("vinyl", "door_rules"))
    sign_quad(ext, (11.0, -0.001, 2.47), "-y", 0.8, 0.2, "IW_Cafe_Vinyl", cellr("vinyl", "door_auto"))
    sign_quad(ext, (11.65, -0.001, 1.30), "-y", 0.24, 0.06, "IW_Cafe_SignsFlat", cellr("signs", "cashless"))
    # お盆 notice taped inside the fixed glass, facing out
    sign_quad(ext, (9.7, 0.068, 1.0), "-y", 0.21, 0.30, "IW_Cafe_Paper", cellr("paper", "obon_notice"))
    paper_back(ext, (9.7, 0.0685, 1.0), 0.21, 0.30)                                  # its blank back, seen from inside
    # the exit sign above the inner door, facing into the café (CD§6, always lit)
    box(iw, 10.6, 11.2, 1.83, 1.9, 2.70, 2.92, "IW_Cafe_ExitGreen")
    sign_quad(iw, (10.9, 1.901, 2.81), "+y", 0.58, 0.2, "IW_Cafe_SignsAlways", cellr("signs", "exit"))


def samples(mb):
    """食品サンプル window (review B2): a riser deck and two glass tiers at eye level in the showcase (x 7.95-9.38, y 0.1-0.56), 15
    replicas with price cards (menu atlas card_1..16). Simple own shapes."""
    xa, xb = 7.95, 9.38
    box(mb, xa, xb, 0.1, 0.56, 0.6, 0.8, "IW_Cafe_WalnutPlain", skip="z")                  # riser deck
    for (z, ya) in ((1.1, 0.24), (1.38, 0.40)):                                            # glass tiers on brackets
        box(mb, xa, xb, ya, 0.56, z - 0.01, z, "IW_Cafe_Glass", skip="")
        for x in (xa + 0.02, xb - 0.02):
            box(mb, x - 0.01, x + 0.01, 0.5, 0.56, 0.8, z, "IW_Cafe_Brass")
    def plate(x, y, z, r=0.1):
        cyl(mb, x, y, z, z + 0.015, r, "IW_Cafe_Ceramic", n=14)
        return z + 0.015
    def glass(x, y, z, liquid, top="IW_Cafe_FoodCream", h=0.16, cherry=True):
        cyl(mb, x, y, z, z + h, 0.032, "IW_Cafe_Glass", n=8, r1=0.042)
        cyl(mb, x, y, z + 0.01, z + h - 0.02, 0.029, liquid, n=8, r1=0.038)
        if top:
            sphere(mb, x, y, z + h + 0.005, 0.03, top, n=8, m=4)
        if cherry:
            sphere(mb, x + 0.01, y - 0.015, z + h + 0.04, 0.008, "IW_Cafe_FoodRed", n=6, m=3)
        cyl(mb, x - 0.015, y + 0.01, z + h - 0.02, z + h + 0.07, 0.003, "IW_Cafe_FoodRed", n=4)       # straw
    def card(x, y, z, k):
        sign_quad(mb, (x, y, z + 0.028), "-y", 0.1, 0.05, "IW_Cafe_MenuFlat", cellr("menu", "card_%d" % k))
        box(mb, x - 0.05, x + 0.05, y, y + 0.004, z, z + 0.003, "IW_Cafe_Glass", skip="")
    # deck (z 0.8): Napolitan, hot cake, pizza toast, morning set
    z, y = 0.8, 0.28
    t = plate(8.12, y, z); cyl(mb, 8.12, y, t, t + 0.04, 0.08, "IW_Cafe_FoodRed", n=10, r1=0.04); card(8.12, 0.115, z, 1)
    t = plate(8.48, y, z)
    for k in range(2):
        cyl(mb, 8.48, y, t + k * 0.022, t + k * 0.022 + 0.02, 0.07, "IW_Cafe_FoodBrown", n=12)
    box(mb, 8.465, 8.495, y - 0.015, y + 0.015, t + 0.044, t + 0.06, "IW_Cafe_FoodYellow"); card(8.48, 0.115, z, 6)
    t = plate(8.84, y, z)
    box(mb, 8.78, 8.9, y - 0.06, y + 0.06, t, t + 0.03, "IW_Cafe_FoodYellow")
    box(mb, 8.785, 8.895, y - 0.055, y + 0.055, t + 0.03, t + 0.035, "IW_Cafe_FoodRed"); card(8.84, 0.115, z, 4)
    t = plate(9.2, y, z, 0.11)
    box(mb, 9.13, 9.21, y - 0.05, y + 0.03, t, t + 0.025, "IW_Cafe_FoodYellow")
    cyl(mb, 9.25, y - 0.02, t, t + 0.04, 0.02, "IW_Cafe_Ceramic", n=8); sphere(mb, 9.25, y - 0.02, t + 0.05, 0.02, "IW_Cafe_FoodCream", n=6, m=4)
    sphere(mb, 9.23, y + 0.05, t + 0.02, 0.03, "IW_Cafe_Leaf", n=6, m=3); card(9.2, 0.115, z, 5)
    # tier 1 (z 1.1): cream soda x3, coffee float, parfait, lemon squash, pudding à la mode
    z, y = 1.1, 0.34
    glass(8.05, y, z, "IW_Cafe_FoodGreen"); glass(8.17, y, z, "IW_Cafe_FoodRed"); glass(8.29, y, z, "IW_Cafe_FoodBlue"); card(8.17, 0.245, z, 3)
    glass(8.47, y, z, "IW_Cafe_Coffee", cherry=False); card(8.47, 0.245, z, 8)
    cyl(mb, 8.66, y, z, z + 0.2, 0.028, "IW_Cafe_Glass", n=8, r1=0.045)                   # parfait
    for k, m in enumerate(("IW_Cafe_FoodBrown", "IW_Cafe_FoodCream", "IW_Cafe_FoodBrown", "IW_Cafe_FoodCream")):
        cyl(mb, 8.66, y, z + 0.01 + k * 0.045, z + 0.05 + k * 0.045, 0.026 + k * 0.004, m, n=8)
    sphere(mb, 8.66, y, z + 0.215, 0.035, "IW_Cafe_FoodCream", n=8, m=4); sphere(mb, 8.67, y - 0.01, z + 0.255, 0.01, "IW_Cafe_FoodRed", n=6, m=3)
    card(8.66, 0.245, z, 9)
    glass(8.85, y, z, "IW_Cafe_FoodYellow", top=None, cherry=False); card(8.85, 0.245, z, 16)
    t = plate(9.17, y, z, 0.09)
    cyl(mb, 9.17, y, t, t + 0.055, 0.04, "IW_Cafe_FoodYellow", n=10, r1=0.03); cyl(mb, 9.17, y, t + 0.055, t + 0.065, 0.03, "IW_Cafe_FoodBrown", n=10)
    sphere(mb, 9.23, y, t + 0.02, 0.02, "IW_Cafe_FoodCream", n=6, m=3); sphere(mb, 9.11, y, t + 0.02, 0.018, "IW_Cafe_FoodRed", n=6, m=3)
    card(9.17, 0.245, z, 2)
    # tier 2 (z 1.38): mixed sandwich, cheesecake, homemade pudding, cake set
    z, y = 1.38, 0.48
    t = plate(8.15, y, z, 0.07)
    for k in range(3):
        box(mb, 8.1 + k * 0.035, 8.13 + k * 0.035, y - 0.04, y + 0.04, t, t + 0.07, "IW_Cafe_FoodCream" if k != 1 else "IW_Cafe_FoodYellow")
    card(8.15, 0.405, z, 7)
    t = plate(8.48, y, z, 0.065)
    box(mb, 8.44, 8.52, y - 0.03, y + 0.03, t, t + 0.045, "IW_Cafe_FoodCream"); card(8.48, 0.405, z, 11)
    t = plate(8.8, y, z, 0.06)
    cyl(mb, 8.8, y, t, t + 0.05, 0.035, "IW_Cafe_FoodYellow", n=10, r1=0.027); cyl(mb, 8.8, y, t + 0.05, t + 0.058, 0.027, "IW_Cafe_FoodBrown", n=10)
    card(8.8, 0.405, z, 10)
    t = plate(9.13, y, z, 0.07)
    box(mb, 9.08, 9.15, y - 0.03, y + 0.03, t, t + 0.05, "IW_Cafe_FoodBrown")
    cyl(mb, 9.2, y + 0.01, t, t + 0.05, 0.028, "IW_Cafe_Ceramic", n=8); card(9.13, 0.405, z, 14)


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
    for z in (1.4, 1.85, 2.15):                                                        # cup wall shelves (review B4: + 2.15)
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
    # under-counter ice machine (review B5): stainless front with a louvre and a green LED, staff side y 5.1-5.6
    box(j, 1.57, 1.6, 5.1, 5.6, 0.05, 0.8, "IW_Cafe_Stainless")
    for k in range(5):
        box(j, 1.565, 1.57, 5.15, 5.55, 0.12 + k * 0.035, 0.135 + k * 0.035, "IW_Cafe_Duct")
    box(j, 1.565, 1.57, 5.5, 5.53, 0.72, 0.74, "IW_Cafe_LEDGreen")
    box(j, 1.565, 1.57, 5.18, 5.52, 0.6, 0.63, "IW_Cafe_Stainless")
    # bar hand basin on the back bar (review B5), y 6.45-6.75
    box(j, 0.3, 0.6, 6.45, 6.75, 0.86, 0.9, "IW_Cafe_Stainless")
    box(j, 0.33, 0.57, 6.48, 6.72, 0.899, 0.9015, "IW_Cafe_Duct")
    # return station at the end of the bar (review A5): 返却口 shelf, liquid / ice sink, three sorted slots, facing the floor
    box(j, 2.48, 2.98, 6.5, 7.15, 0, 0.9, "IW_Cafe_WalnutPlain", skip="z")
    box(j, 2.47, 2.99, 6.49, 7.16, 0.9, 0.93, "IW_Cafe_Stainless")
    box(j, 2.56, 2.8, 6.58, 6.86, 0.929, 0.931, "IW_Cafe_Duct")                      # liquid / ice sink
    box(j, 2.48, 2.53, 6.5, 7.15, 0.93, 1.27, "IW_Cafe_WalnutPlain")                 # back panel with the return sign
    for k in range(3):
        box(j, 2.98, 2.982, 6.56 + k * 0.2, 6.7 + k * 0.2, 0.62, 0.68, "IW_Cafe_PlasticBlack")
    # ---------------- front banquette (x 3.0-7.8, against the glass): seat 0.45, depth 0.5, back to 0.9
    box(j, 3.0, 7.8, Y0 + 0.02, 0.65, 0, 0.42, "IW_Cafe_WalnutPlain", skip="z")
    box(j, 3.0, 7.8, Y0 + 0.02, 0.67, 0.42, 0.47, "IW_Cafe_Velvet")
    box(j, 3.0, 7.8, Y0 + 0.02, 0.22, 0.47, 0.9, "IW_Cafe_Velvet")
    box(j, 2.95, 3.0, Y0 + 0.02, 0.67, 0, 0.9, "IW_Cafe_WalnutPlain")
    box(j, 7.8, 7.85, Y0 + 0.02, 0.67, 0, 0.9, "IW_Cafe_WalnutPlain")
    # ---------------- window counter (x 11.35-11.8, y 2.0-7.0) at 1.0 m, light oak, black brackets
    box(j, 11.33, X1, 2.0, 7.0, 0.97, 1.0, "IW_Cafe_OakLight")
    cyl(j, 11.42, 0.25, 2.1, 6.9, 0.016, "IW_Cafe_SteelBlack", n=6, axis="y")      # foot rail (review D9)
    for y in (2.15, 4.5, 6.85):
        box(j, 11.4, 11.44, y - 0.02, y + 0.02, 0.0, 0.25, "IW_Cafe_SteelBlack")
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
    # face frame round the two kit doors (z 0.06-1.82, y 10.82-11.98): the open front showed the carcass from inside (cafe_faces)
    box(j, 0.98, 1.0, 10.8, 12.0, 1.82, 1.9, "IW_Cafe_Stainless", skip="x")
    box(j, 0.98, 1.0, 10.8, 10.82, 0.05, 1.82, "IW_Cafe_Stainless", skip="x")
    box(j, 0.98, 1.0, 11.98, 12.0, 0.05, 1.82, "IW_Cafe_Stainless", skip="x")
    box(j, 0.6, 0.98, 10.85, 11.95, 0.08, 1.82, "IW_Cafe_FridgeInside", skip="x")
    box(j, 3.16, 3.48, 11.29, 11.52, 0.8, 0.95, "IW_Cafe_Ceramic")                   # hand-wash basin (beside the door, D1)
    box(j, 3.40, 3.48, 11.31, 11.5, 1.22, 1.47, "IW_Cafe_PlasticWhite")              # paper towel
    box(j, 1.95, 2.5, YS + PT / 2, YS + PT / 2 + 0.38, 1.6, 1.63, "IW_Cafe_Stainless")   # microwave shelf (review D3)
    floor_rect(j, 2.2, 2.5, 12.3, 12.6, "IW_Cafe_Duct", z=0.002)                       # floor drain
    floor_rect(j, 1.6, 2.0, 12.6, 12.95, "IW_Cafe_Stainless", z=0.002)  # grease-trap lid
    for z in (1.5, 1.9):
        box(j, 0.2, 0.38, 12.1, 12.95, z, z + 0.03, "IW_Cafe_Stainless")             # spice shelves on the NE wall (shallow: D1)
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
    # (review A6) on the corridor side, just past the staff door, x 4.70 face
    box(j, C.X_CORR1 - 0.012, C.X_CORR1, 10.80, 11.10, 1.14, 1.36, "IW_Cafe_SteelGrey", skip="X")
    # ---------------- toilets
    box(j, C.X_STAFF_E + PT / 2, 8.30, 10.72, 11.64, 0.75, 0.82, "IW_Cafe_StoneBlack")  # lobby basin counter, 0.34 deep (clear of the WC door, D1)
    cyl(j, 8.13, 11.18, 0.70, 0.82, 0.13, "IW_Cafe_Ceramic", n=12)
    box(j, C.X_STAFF_E + PT / 2, C.X_STAFF_E + PT / 2 + 0.01, 10.75, 11.6, 1.0, 1.8, "IW_Cafe_Mirror")
    wc(j, 8.78, 13.45, -1)
    wc(j, 11.35, 13.1, -1)
    box(j, 10.95, 11.0, 12.85, 13.6, 0.7, 0.74, "IW_Cafe_Stainless")                 # grab rail (starts past the door's 0.9 m, D1)
    box(j, 9.7, 9.72, 12.0, 13.0, 0.75, 0.78, "IW_Cafe_Stainless")
    box(j, 9.66, 9.76, 12.2, 12.9, 0.85, 1.3, "IW_Cafe_PlasticWhite")                # baby bench (folded)
    cyl(j, 9.9, 12.2, 0.72, 0.82, 0.16, "IW_Cafe_Ceramic", n=12)                     # accessible basin
    return j


# ------------------------------------------------------------------------------------------------ small table-top things (review B3, B4)
def oshibori(mb, mb_s, x0, x1, y0, y1, z, face="+x"):
    """おしぼりウォーマー: white cabinet with a glass door on `face` ('+x' or '-y'), rolled towels inside, a small orange LED."""
    box(mb, x0, x1, y0, y1, z, z + 0.3, "IW_Cafe_PlasticWhite", skip="z")
    if face == "+x":
        box(mb, x1, x1 + 0.004, y0 + 0.03, y1 - 0.03, z + 0.04, z + 0.25, "IW_Cafe_Glass", skip="")
        box(mb, x1, x1 + 0.005, y1 - 0.05, y1 - 0.035, z + 0.265, z + 0.28, "IW_Cafe_LEDRed")
    else:
        box(mb, x0 + 0.03, x1 - 0.03, y0 - 0.004, y0, z + 0.04, z + 0.25, "IW_Cafe_Glass", skip="")
        box(mb, x1 - 0.05, x1 - 0.035, y0 - 0.005, y0, z + 0.265, z + 0.28, "IW_Cafe_LEDRed")
    for k in range(4):                                     # rolled towels seen through the door
        if face == "+x":
            box(mb_s, x0 + 0.04, x1 - 0.03, y0 + 0.05 + k * 0.06, y0 + 0.1 + k * 0.06, z + 0.06, z + 0.11, "IW_Cafe_CupPaper")
        else:
            box(mb_s, x0 + 0.05 + k * 0.06, x0 + 0.1 + k * 0.06, y0 + 0.03, y1 - 0.04, z + 0.06, z + 0.11, "IW_Cafe_CupPaper")


def sugar_pot(mb, x, y, z):
    cyl(mb, x, y, z, z + 0.06, 0.04, "IW_Cafe_Ceramic", n=10, r1=0.045)
    cyl(mb, x, y, z + 0.06, z + 0.07, 0.047, "IW_Cafe_Ceramic", n=10, r1=0.02)


def napkin_holder(mb, x, y, z, along="x"):
    a, b = (0.05, 0.025) if along == "x" else (0.025, 0.05)
    box(mb, x - a, x + a, y - b, y + b, z, z + 0.012, "IW_Cafe_SteelBlack")
    box(mb, x - a + 0.005, x + a - 0.005, y - b + 0.006, y + b - 0.006, z + 0.012, z + 0.075, "IW_Cafe_CupPaper")


def table_pop(mb, x, y, z, facing_axis):
    """卓上POP: a small acrylic stand with the summer cream-soda card, both faces."""
    box(mb, x - 0.04, x + 0.04, y - 0.02, y + 0.02, z, z + 0.006, "IW_Cafe_Glass", skip="")
    for ax in ((facing_axis, "-" + facing_axis[1]) if facing_axis[0] == "+" else (facing_axis, "+" + facing_axis[1])):
        off = 0.0015 if ax[0] == "+" else -0.0015
        c = (x + (off if ax[1] == "x" else 0), y + (off if ax[1] == "y" else 0), z + 0.055)
        sign_quad(mb, c, ax, 0.09, 0.09, "IW_Cafe_MenuFlat", cellr("menu", "pop_soda"))


def bud_vase(mb, x, y, z):
    cyl(mb, x, y, z, z + 0.11, 0.022, "IW_Cafe_Glass", n=8, r1=0.012)
    cyl(mb, x, y, z + 0.1, z + 0.19, 0.003, "IW_Cafe_Leaf", n=4)
    sphere(mb, x, y, z + 0.2, 0.022, "IW_Cafe_FoodRed", n=6, m=3)


def extinguisher(mb, x, y, z=0.0, stand=True):
    """消火器 (review B6) on a low stand or a wall bracket: red body, black hose, grey head."""
    if stand:
        box(mb, x - 0.12, x + 0.12, y - 0.12, y + 0.12, z, z + 0.02, "IW_Cafe_SteelGrey")
        box(mb, x - 0.12, x + 0.12, y - 0.12, y - 0.1, z, z + 0.18, "IW_Cafe_SteelGrey")
        z0 = z + 0.02
    else:
        z0 = z
    cyl(mb, x, y, z0, z0 + 0.42, 0.075, "IW_Cafe_FoodRed", n=10)
    cyl(mb, x, y, z0 + 0.42, z0 + 0.47, 0.04, "IW_Cafe_SteelGrey", n=8)
    box(mb, x - 0.01, x + 0.01, y - 0.09, y + 0.09, z0 + 0.47, z0 + 0.49, "IW_Cafe_PlasticBlack")
    cyl(mb, x, y + 0.085, z0 + 0.1, z0 + 0.44, 0.012, "IW_Cafe_PlasticBlack", n=5)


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
    # customer display (review C2-B M4): a dim VFD with digits, dark at night (was a bright LEDGreen slab)
    box(bar, 2.39, 2.41, 2.52, 2.68, 1.28, 1.34, "IW_Cafe_PlasticBlack")
    sign_quad(bar, (2.411, 2.6, 1.31), "+x", 0.15, 0.055, "IW_Cafe_DisplayVFD", cellr("extra", "vfd_customer"))
    box(bar, 2.0, 2.15, 2.44, 2.76, 1.36, 1.39, "IW_Cafe_PlasticBlack")                  # staff touch screen on a stem
    box(bar, 1.97, 2.0, 2.44, 2.76, 1.34, 1.58, "IW_Cafe_PlasticBlack")
    # staff touch screen (review C2-B M2): a dim order-grid screen material, dark at night (was the showcase tube, a 255 slab)
    sign_quad(bar, (1.969, 2.6, 1.46), "-x", 0.28, 0.2, "IW_Cafe_ScreenPOS", cellr("extra", "pos"))
    # auto change machine (自動釣銭機, review B3): coin tray and note slot facing the guest; card terminal; receipt printer (staff side)
    box(bar, 2.1, 2.44, 2.92, 3.22, 1.07, 1.40, "IW_Cafe_SteelGrey")
    box(bar, 2.44, 2.445, 2.98, 3.16, 1.30, 1.34, "IW_Cafe_PlasticBlack")            # note slot
    box(bar, 2.38, 2.445, 2.99, 3.15, 1.10, 1.16, "IW_Cafe_Stainless")              # coin tray
    box(bar, 2.44, 2.442, 3.0, 3.14, 1.19, 1.26, "IW_Cafe_PlasticBlack")            # small display (review C2-B M4: VFD)
    sign_quad(bar, (2.443, 3.07, 1.225), "+x", 0.13, 0.065, "IW_Cafe_DisplayVFD", cellr("extra", "vfd_change"))
    box(bar, 2.26, 2.42, 2.2, 2.32, 1.07, 1.10, "IW_Cafe_PlasticBlack")              # card terminal
    sign_quad(bar, (2.35, 2.26, 1.1005), "+z", 0.1, 0.08, "IW_Cafe_ScreenPOS", cellr("extra", "card_screen"))   # (review C2-B M2)
    box(bar, 1.65, 1.85, 2.55, 2.75, zt, zt + 0.13, "IW_Cafe_PlasticWhite")         # receipt printer
    # allergen chart on a small acrylic stand on the ledge (review B8, extra atlas)
    box(bar, 2.3, 2.4, 3.3, 3.46, 1.07, 1.075, "IW_Cafe_Glass", skip="")
    sign_quad(bar, (2.35, 3.38, 1.19), "+x", 0.15, 0.212, "IW_Cafe_Extra", cellr("extra", "allergen"))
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
    for k in range(6):                                                                  # cups on the cup warmer (review B3)
        cyl(bar_s, 1.8 + (k % 2) * 0.16, 3.72 + (k // 2) * 0.28, zt + 0.5, zt + 0.56, 0.035, "IW_Cafe_Ceramic", n=8, r1=0.04)
    box(bar_s, 1.74, 1.96, 4.43, 4.53, zt, zt + 0.012, "IW_Cafe_Rubber")              # tamper mat + tamper
    cyl(bar_s, 1.85, 4.48, zt + 0.012, zt + 0.07, 0.028, "IW_Cafe_Stainless", n=8)
    box(bar, 1.75, 1.95, 4.55, 4.72, zt, zt + 0.12, "IW_Cafe_PlasticBlack")          # knock box
    box(bar, 1.65, 2.05, 5.1, 5.55, zt - 0.01, zt + 0.001, "IW_Cafe_Duct")           # ice bin lid line
    box(bar, 1.75, 1.95, 5.75, 5.97, zt, zt + 0.15, "IW_Cafe_SteelBlack")            # blender
    cyl(bar, 1.85, 5.86, zt + 0.15, zt + 0.42, 0.07, "IW_Cafe_Glass", n=8, r1=0.085)
    # pick-up 0.6 m nearer the register (review A5: the return station takes the bar end)
    box(bar, 2.12, 2.42, 5.8, 6.4, 1.07, 1.075, "IW_Cafe_Stainless")                # pick-up plate
    cyl(bar, 2.25, 6.1, 2.2, C.CEIL_FRONT, 0.004, "IW_Cafe_SteelBlack", n=4)
    cyl(bar, 2.25, 6.1, 2.0, 2.2, 0.12, "IW_Cafe_SteelBlack", n=12, r1=0.03)
    cyl(bar, 2.25, 6.1, 1.998, 2.0, 0.115, "IW_Cafe_LightWarm", n=12)
    sign_quad(bar, (2.44, 6.1, 1.15), "+x", 0.4, 0.1, "IW_Cafe_SignsLit", cellr("signs", "pickup"))
    box(bar, 2.426, 2.439, 5.9, 6.3, 1.075, 1.2, "IW_Cafe_SteelBlack")                # the sign's stand (it had no back, cafe_faces)
    for k, y in enumerate((5.9, 6.02, 6.14)):                                           # number stands
        box(bar_s, 2.2, 2.26, y, y + 0.06, 1.07, 1.19, "IW_Cafe_SteelBlack")
    # return station signs (review A5)
    sign_quad(bar, (2.531, 6.825, 1.13), "+x", 0.56, 0.14, "IW_Cafe_SignsFlat", cellr("signs", "return"))
    sign_quad(bar, (2.981, 6.825, 0.79), "+x", 0.44, 0.11, "IW_Cafe_SignsFlat", cellr("signs", "ice"))
    sign_quad(bar, (2.981, 6.825, 0.42), "+x", 0.5, 0.25, "IW_Cafe_SignsFlat", cellr("signs", "trash_sort"))
    for k in range(3):                                                                  # trays left on the return shelf
        box(bar_s, 2.6 + k * 0.03, 2.95, 6.9 - k * 0.04, 7.12 - k * 0.04, 0.93 + k * 0.012, 0.94 + k * 0.012, "IW_Cafe_SteelBlack")
    # bar hand basin: tap, soap, paper towel (review B5)
    cyl(bar, 0.27, 6.6, 0.9, 1.12, 0.012, "IW_Cafe_Stainless", n=6)
    box(bar, 0.27, 0.36, 6.59, 6.61, 1.1, 1.12, "IW_Cafe_Stainless")
    cyl(bar_s, 0.27, 6.8, 0.86, 1.02, 0.025, "IW_Cafe_PlasticWhite", n=6)
    box(bar, 0.23, 0.33, 6.48, 6.72, 1.22, 1.46, "IW_Cafe_PlasticWhite")
    # lids and sleeves beside the paper-cup stacks (review B3)
    box(bar, 0.28, 0.52, 5.42, 5.62, 0.86, 1.02, "IW_Cafe_PlasticBlack")
    box(bar_s, 0.3, 0.5, 5.66, 5.84, 0.86, 0.93, "IW_Cafe_Cardboard")
    # おしぼり warmer on the back bar (review B4)
    oshibori(bar, bar_s, 0.25, 0.58, 7.32, 7.66, 0.86)
    # water pitchers (review B4)
    for y in (8.95, 9.12):
        cyl(bar_s, 0.45, y, 0.86, 1.08, 0.055, "IW_Cafe_Stainless", n=10, r1=0.05)
        box(bar_s, 0.37, 0.4, y - 0.01, y + 0.01, 0.9, 1.04, "IW_Cafe_Stainless")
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
    box(bar, 2.62, 2.66, 1.47, 1.67, 1.07, 1.37, "IW_Cafe_SteelBlack")              # board between the two menus (open edges, cafe_faces)
    sign_quad(bar, (2.619, 1.57, 1.22), "-x", 0.2, 0.3, "IW_Cafe_MenuFlat", cellr("menu", "photo_1"))
    sign_quad(bar, (2.661, 1.57, 1.22), "+x", 0.2, 0.3, "IW_Cafe_MenuFlat", cellr("menu", "photo_2"))
    # siphon corner: 3 siphons on halogen heaters, nel-drip stand, kettles, bean jars, old brass scale
    for y in (7.8, 8.4, 9.0):
        box(bar, 1.75, 1.9, y - 0.12, y + 0.12, 1.0, 1.1, "IW_Cafe_SteelBlack")
        cyl(bar, 1.82, y, 1.1, 1.105, 0.05, "IW_Cafe_HeaterGlow", n=10)
        sphere(bar_s, 1.82, y, 1.17, 0.06, "IW_Cafe_Glass", n=8, m=5)
        sphere(bar_s, 1.82, y, 1.165, 0.05, "IW_Cafe_Coffee", n=8, m=5)                # coffee in the lower bulb (review C2-B m4)
        cyl(bar_s, 1.82, y, 1.22, 1.42, 0.035, "IW_Cafe_Glass", n=8)
        box(bar_s, 1.875, 1.885, y - 0.015, y + 0.015, 1.1, 1.45, "IW_Cafe_Brass")    # upright 1 x 3 cm (was 2 x 8, read as a post)
    box(bar, 0.3, 0.6, 9.3, 9.9, 0.86, 1.3, "IW_Cafe_WalnutPlain")                  # nel-drip stand
    for y in (9.45, 9.75):
        cyl(bar_s, 0.45, y, 1.3, 1.36, 0.06, "IW_Cafe_Ceramic", n=8, r1=0.03)
    for y in (8.3, 8.6):
        cyl(bar_s, 0.45, y, 0.86, 1.0, 0.07, "IW_Cafe_Stainless", n=8, r1=0.05)       # drip kettles
    for k in range(8):
        cyl(bar_s, 0.3, 7.6 + k * 0.32, 1.44, 1.62, 0.06, "IW_Cafe_Glass", n=8)
        cyl(bar_s, 0.3, 7.6 + k * 0.32, 1.44, 1.56, 0.055, "IW_Cafe_BeanJar", n=8)
    # the kissaten cup wall (review B4): 28 mismatched cups and saucers on the 1.85 and 2.15 shelves
    cups = ("IW_Cafe_CeramicCream", "IW_Cafe_CeramicCobalt", "IW_Cafe_Ceramic", "IW_Cafe_CeramicGreen", "IW_Cafe_CeramicBrown")
    for row, z in enumerate((1.89, 2.19)):
        for k in range(14):
            y = 7.55 + k * 0.195 + row * 0.07
            m = cups[(k * 3 + row * 2) % len(cups)]
            cyl(bar_s, 0.32, y, z, z + 0.012, 0.07, m, n=10)
            cyl(bar_s, 0.32, y, z + 0.012, z + 0.075, 0.036, m, n=8, r1=0.042)
            box(bar_s, 0.355, 0.375, y - 0.005, y + 0.005, z + 0.03, z + 0.06, m)
    box(bar, 2.1, 2.35, 7.25, 7.45, 1.0, 1.08, "IW_Cafe_Brass")                       # old brass scale (moved, phone took its spot)
    # pink rotary phone on the siphon counter (review B7, generic, no logo)
    box(bar, 2.08, 2.32, 9.42, 9.64, 1.0, 1.09, "IW_Cafe_PhonePink")
    box(bar, 2.1, 2.3, 9.44, 9.62, 1.09, 1.11, "IW_Cafe_PhonePink")
    cyl(bar, 2.2, 1.12, 9.38, 9.68, 0.022, "IW_Cafe_PhonePink", n=8, axis="y")
    for y in (9.39, 9.67):
        cyl(bar, 2.2, y, 1.1, 1.14, 0.035, "IW_Cafe_PhonePink", n=8)
    cyl(bar, 9.53, 1.045, 2.32, 2.33, 0.04, "IW_Cafe_PlasticWhite", n=12, axis="x")
    # table items on the siphon counter (review B3)
    for y in (7.9, 9.1):
        sugar_pot(bar_s, 2.38, y, 1.0)
    # siphon-counter pendants (3 small glass, 2700 K)
    for y in (7.8, 8.6, 9.4):
        cyl(bar, 2.2, y, 2.05, C.CEIL_LOW, 0.004, "IW_Cafe_SteelBlack", n=4)
        sphere(bar, 2.2, y, 1.97, 0.09, "IW_Cafe_LightGlobe", n=10, m=6)          # opal globe (review C2-B M3)
    o = {"Cafe_Props_Bar": {"Int_BarProps": bar, "Small_Bar": bar_s}}

    # ---------------- floor: tables, stools, sofa corner, condiments, lamps, plants, prints, clock
    fl, fl_s = MB(), MB()
    def table2(x, y, top="IW_Cafe_OakLight", w=0.6, d=0.6, h=0.72, pedestal=False, stems=(0.0,)):
        box(fl, x - w / 2, x + w / 2, y - d / 2, y + d / 2, h - 0.03, h, top)
        if pedestal:
            for dy in stems:
                cyl(fl, x, y + dy, 0, 0.03, 0.25, "IW_Cafe_SteelBlack", n=10)
                cyl(fl, x, y + dy, 0.03, h - 0.03, 0.04, "IW_Cafe_SteelBlack", n=8)
        else:
            for (dx, dy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                box(fl, x + dx * (w / 2 - 0.05) - 0.015, x + dx * (w / 2 - 0.05) + 0.015, y + dy * (d / 2 - 0.05) - 0.015,
                    y + dy * (d / 2 - 0.05) + 0.015, 0, h - 0.03, "IW_Cafe_SteelBlack")
    zt = 0.72
    for (x, y) in C.TWO_TOPS:                                                         # chain two-tops (review D8: y 3.4 / 5.6)
        table2(x, y)
        table_pop(fl_s, x + 0.2, y, zt, "+y")                                         # table-top items (review B3)
        napkin_holder(fl_s, x + 0.2, y + 0.14, zt)
        cyl(fl_s, x + 0.2, y - 0.14, zt, zt + 0.07, 0.03, "IW_Cafe_Glass", n=8)
        for k in range(5):
            box(fl_s, x + 0.19 + (k % 3) * 0.008, x + 0.197 + (k % 3) * 0.008, y - 0.15 + k * 0.004, y - 0.145 + k * 0.004, zt + 0.02, zt + 0.12, "IW_Cafe_CupPaper")
    table2(*C.FOUR_TOP, w=0.75, d=1.2)
    fx, fy = C.FOUR_TOP
    table_pop(fl_s, fx, fy, zt, "+x")
    napkin_holder(fl_s, fx, fy + 0.16, zt, along="y")
    sugar_pot(fl_s, fx, fy - 0.16, zt)
    for (x, y) in C.BANQ_TABLES:                                                      # banquette tables (review D8: 0.12 m nearer)
        table2(x, y)
        table_pop(fl_s, x + 0.18, y - 0.16, zt, "+y")
        napkin_holder(fl_s, x - 0.16, y - 0.18, zt)
    for x in C.BOOTH_X:                                                               # booth tables (review A2): 0.6 x 1.3, 2 pedestals
        table2(x, C.BOOTH_Y, top="IW_Cafe_Marble", w=0.6, d=C.BOOTH_D, pedestal=True, stems=(-0.4, 0.4))
        sugar_pot(fl_s, x - 0.16, C.BOOTH_Y + 0.5, zt)
        bud_vase(fl_s, x + 0.17, C.BOOTH_Y + 0.52, zt)
        box(fl_s, x - 0.04, x + 0.06, C.BOOTH_Y + 0.5, C.BOOTH_Y + 0.56, zt, zt + 0.01, "IW_Cafe_SteelBlack")     # menu stand
        sign_quad(fl_s, (x + 0.01, C.BOOTH_Y + 0.525, zt + 0.09), "-y", 0.1, 0.15, "IW_Cafe_MenuFlat", cellr("menu", "booklet"))
    # high stools: window counter x6, siphon counter x4 (review D9: seat 0.72, foot ring 0.30)
    for (x, y) in [(11.0, 3.0 + k * 0.75) for k in range(6)] + [(2.78, 7.6 + k * 0.6) for k in range(4)]:
        cyl(fl, x, y, 0.68, 0.72, 0.18, "IW_Cafe_SteelBlack" if x > 5 else "IW_Cafe_Leather", n=12)
        cyl(fl, x, y, 0.03, 0.68, 0.025, "IW_Cafe_SteelBlack", n=6)
        cyl(fl, x, y, 0.0, 0.03, 0.2, "IW_Cafe_SteelBlack", n=12)
        cyl(fl, x, y, 0.29, 0.31, 0.17, "IW_Cafe_SteelBlack", n=12, caps=(False, False))
    for y in (3.25, 4.75, 6.25):                                                       # window counter: sugar + napkins
        sugar_pot(fl_s, 11.65, y, 1.0)
        napkin_holder(fl_s, 11.65, y + 0.14, 1.0, along="y")
    # sofa corner: leather 2-seat sofa against the SW wall (back on the wall side, review fix), 2 armchairs, low table, floor lamp
    sofa(fl, 11.4, 8.9, 1.4, "X")
    sofa(fl, 10.85, 7.68, 0.72, "y")
    sofa(fl, 10.85, 10.15, 0.72, "Y")
    box(fl, 10.55, 10.95, 8.4, 9.4, 0.38, 0.42, "IW_Cafe_WalnutPlain")
    for (dx, dy) in ((0.57, 8.45), (0.93, 8.45), (0.93, 9.35), (0.57, 9.35)):
        box(fl, 10.0 + dx - 0.015, 10.0 + dx + 0.015, dy - 0.015, dy + 0.015, 0, 0.38, "IW_Cafe_WalnutPlain")
    bud_vase(fl_s, 10.75, 8.62, 0.42)
    cyl(fl, 11.55, 10.3, 0, 0.03, 0.16, "IW_Cafe_Brass", n=10)
    cyl(fl, 11.55, 10.3, 0.03, 1.4, 0.012, "IW_Cafe_Brass", n=6)
    cyl(fl, 11.55, 10.3, 1.4, 1.65, 0.2, "IW_Cafe_LightGlobe", n=12, r1=0.12)        # shade (review C2-B M3)
    # TV in the sofa corner (review B7): high-school baseball, a static emissive frame (extra atlas 'tv'), no channel logo
    box(fl, 10.88, 11.67, YS - 0.13, YS - 0.06, 1.70, 2.17, "IW_Cafe_PlasticBlack")
    sign_quad(fl, (11.275, YS - 0.131, 1.935), "-y", 0.75, 0.42, "IW_Cafe_TV", cellr("extra", "tv"))
    # booth pendants (stained glass, 2400 K) over the long tables, and brass sconces
    for x in C.BOOTH_X:
        cyl(fl, x, C.BOOTH_Y, 1.85, C.CEIL_LOW - 0.18, 0.004, "IW_Cafe_SteelBlack", n=4)
        cyl(fl, x, C.BOOTH_Y, 1.55, 1.85, 0.19, "IW_Cafe_LightAmber", n=8, r1=0.06)
        cyl(fl, x, C.BOOTH_Y, 1.85, 1.88, 0.06, "IW_Cafe_Brass", n=8)
    for x in (6.35, 7.95):
        box(fl, x - 0.05, x + 0.05, YS - 0.1, YS - 0.06, 1.55, 1.75, "IW_Cafe_Brass")
        cyl(fl, x, YS - 0.18, 1.72, 1.86, 0.05, "IW_Cafe_LightAmber", n=8, r1=0.07)
    # banquette pendants (review C2-B M7): three small opal cones over the window tables, the lamps a passer-by sees through the glass
    for (x, y) in C.BANQ_TABLES:
        cyl(fl, x, y, 1.78, C.CEIL_FRONT, 0.004, "IW_Cafe_SteelBlack", n=4)
        cyl(fl, x, y, 1.62, 1.78, 0.13, "IW_Cafe_LightGlobe", n=12, r1=0.05)
        cyl(fl, x, y, 1.78, 1.80, 0.05, "IW_Cafe_Brass", n=8)
    # window-counter linear pendants (3), main-floor downlights (12 cans)
    for y in (2.8, 4.5, 6.2):
        box(fl, 11.4, 11.5, y - 0.6, y + 0.6, 2.2, 2.26, "IW_Cafe_SteelBlack")
        box(fl, 11.405, 11.495, y - 0.58, y + 0.58, 2.199, 2.2, "IW_Cafe_LightLinear", skip="")
        for dy in (-0.5, 0.5):
            cyl(fl, 11.45, y + dy, 2.26, C.CEIL_FRONT, 0.003, "IW_Cafe_SteelBlack", n=4)
    for (x, y) in DOWNLIGHTS:
        cyl(fl, x, y, 2.95, C.CEIL_FRONT, 0.065, "IW_Cafe_SteelBlack", n=10)
        cyl(fl, x, y, 2.949, 2.95, 0.055, "IW_Cafe_LightWarm", n=10)
    # 風除室 downlight (review D5)
    cyl(fl, 11.0, 1.0, 2.57, 2.58, 0.06, "IW_Cafe_LightWarm", n=10)
    # ceiling services (review B1, D6): AC cassettes, detectors with a red LED, speakers, emergency lights, dome cameras
    for (x, y) in ((4.6, 2.65), (8.7, 2.65)):
        cassette(fl, x, y, C.CEIL_FRONT, 0.95, hung=0.3)
    cassette(fl, 7.2, 8.9, C.CEIL_LOW, 0.62, hung=0.0)
    for (x, y, z) in ((3.0, 4.6, C.CEIL_FRONT), (7.2, 1.2, C.CEIL_FRONT), (9.3, 6.3, C.CEIL_FRONT), (5.0, 8.0, C.CEIL_LOW),
                      (10.6, 8.9, C.CEIL_LOW), (9.6, 11.2, C.CEIL_LOW), (8.78, 13.3, C.CEIL_LOW), (10.7, 13.3, C.CEIL_LOW)):
        detector(fl, x, y, z)
    for (x, y, z) in ((4.0, 1.4, C.CEIL_FRONT), (8.6, 4.6, C.CEIL_FRONT), (3.2, 8.0, C.CEIL_LOW), (9.6, 9.8, C.CEIL_LOW)):
        speaker(fl, x, y, z)
    for (x, y, z) in ((5.0, 6.2, C.CEIL_FRONT), (10.75, 1.4, 2.58), (8.0, 9.8, C.CEIL_LOW)):
        emergency_light(fl, x, y, z)
    for (x, y, z) in ((2.9, 2.6, C.CEIL_FRONT), (11.0, 2.2, C.CEIL_FRONT), (6.0, 8.0, C.CEIL_LOW)):
        dome_camera(fl, x, y, z)
    # condiment station (x 9.0-10.6, y 6.6-7.2): self-service water, glasses, おしぼり warmer, newspapers (review A5, B4; the tray
    # return moved to the bar end, the newspaper rack that closed the SW aisle is gone, D7)
    box(fl, 9.0, 10.6, 6.6, 7.18, 0, 0.92, "IW_Cafe_WalnutPlain", skip="z")
    box(fl, 8.98, 10.62, 6.58, 7.18, 0.92, 0.95, "IW_Cafe_StoneBlack")
    box(fl, 9.0, 10.6, 7.1, 7.18, 0.95, 1.6, "IW_Cafe_WalnutPlain")
    box(fl, 9.1, 9.4, 6.75, 7.05, 0.95, 1.45, "IW_Cafe_Stainless")                     # water dispenser
    sign_quad(fl, (9.5, 7.095, 1.5), "-y", 0.36, 0.09, "IW_Cafe_SignsFlat", cellr("signs", "self_water"))
    sign_quad(fl, (10.2, 7.095, 1.5), "-y", 0.36, 0.09, "IW_Cafe_SignsFlat", cellr("signs", "wifi"))
    for k in range(6):
        cyl(fl_s, 9.5 + k * 0.07, 6.8, 0.95, 1.05, 0.03, "IW_Cafe_Glass", n=6)
    oshibori(fl, fl_s, 9.95, 10.3, 6.68, 6.98, 0.95, face="-y")
    box(fl, 10.6, 10.67, 6.66, 7.1, 0.4, 0.88, "IW_Cafe_WalnutPlain", skip="x")      # newspaper pocket on the end panel
    for k in range(3):
        box(fl_s, 10.665, 10.672, 6.7 + k * 0.12, 6.8 + k * 0.12, 0.5, 0.95, "IW_Cafe_Paper")
    sign_quad(fl, (10.671, 6.88, 0.95), "+x", 0.28, 0.07, "IW_Cafe_SignsFlat", cellr("signs", "newspaper"))
    # floor signs: toilets, umbrella stand, umbrella-bag stand, coir mat, potted plants, framed prints, wall clocks
    sign_quad(fl, (10.1, YS - 0.061, 2.25), "-y", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "toilet"))
    # (review D1: both stands stand beside the door paths, not in front of a door)
    cyl(fl, 10.37, 0.33, 0, 0.5, 0.12, "IW_Cafe_SteelBlack", n=10)                  # umbrella stand
    cyl(fl, 11.62, 1.45, 0, 0.02, 0.13, "IW_Cafe_SteelBlack", n=10)                  # umbrella-bag stand (review A3)
    cyl(fl, 11.62, 1.45, 0.02, 0.85, 0.015, "IW_Cafe_SteelBlack", n=6)
    box(fl, 11.5, 11.74, 1.4, 1.5, 0.85, 1.07, "IW_Cafe_PlasticWhite")
    sign_quad(fl, (11.62, 1.399, 0.96), "-y", 0.2, 0.1, "IW_Cafe_Extra", cellr("extra", "umbrella_bags"))
    box(fl, 10.3, 11.7, 0.15, 1.65, 0.0, 0.012, "IW_Cafe_Coir")
    # (review D1: the plant at (3.35, 10.25) blocked the bar -> staff door way, the one at (11.6, 1.95) the inner door's front;
    #  the latter is now a small pot on the window counter's end)
    cyl(fl, 11.6, 2.12, 1.0, 1.1, 0.06, "IW_Cafe_Ceramic", n=10, r1=0.07)
    sphere(fl, 11.6, 2.12, 1.17, 0.085, "IW_Cafe_Leaf", n=8, m=5)
    for (x, y, r) in ((9.7, 0.4, 0.32), (2.68, 0.5, 0.25)):
        cyl(fl, x, y, 0, 0.35, 0.16, "IW_Cafe_Ceramic", n=10, r1=0.18)
        cyl(fl, x, y, 0.33, 0.34, 0.16, "IW_Cafe_Soil", n=10)
        sphere(fl, x, y, 0.85, r, "IW_Cafe_Leaf", n=8, m=5)
        cyl(fl, x, y, 0.34, 0.6, 0.02, "IW_Cafe_FoodBrown", n=5)
    # framed pictures, each one different (review G2): 3 prints, the 1979 opening photo, a coffee-origin map
    for (c, ax, w, h, mat, atlas, nm) in (((11.79, 7.5, 1.6), "-x", 0.45, 0.45, "IW_Cafe_Paper", "paper", "print_1"),
                                          ((11.79, 9.9, 1.6), "-x", 0.45, 0.45, "IW_Cafe_Paper", "paper", "print_2"),
                                          ((5.55, YS - 0.07, 1.75), "-y", 0.45, 0.45, "IW_Cafe_Paper", "paper", "print_3"),
                                          ((11.79, 8.7, 1.65), "-x", 0.52, 0.39, "IW_Cafe_Extra", "extra", "sepia_photo"),
                                          ((8.8, YS - 0.07, 1.72), "-y", 0.48, 0.36, "IW_Cafe_Extra", "extra", "origin_map")):
        framed(fl, c, ax, w, h, mat, cellr(atlas, nm))
    # the summer festival poster taped inside the banquette glass, facing the street (review G2)
    sign_quad(fl, (7.3, 0.067, 1.35), "-y", 0.3, 0.4, "IW_Cafe_Extra", cellr("extra", "festival"))
    paper_back(fl, (7.3, 0.0675, 1.35), 0.3, 0.4)
    for (c, ax) in (((X0 + 0.02, 4.2, 2.6), "+x"), ((9.0, YS - 0.07, 2.2), "-y")):     # wall clocks (front one lowered to 2.6, A3)
        cx, cy, cz = c
        if ax == "+x":
            cyl(fl, cy, cz, cx, cx + 0.04, 0.16, "IW_Cafe_SteelBlack", n=14, axis="x")
            sign_quad(fl, (cx + 0.041, cy, cz), "+x", 0.28, 0.28, "IW_Cafe_Paper", cellr("paper", "clock"))
        else:
            cyl(fl, cx, cz, cy - 0.04, cy, 0.16, "IW_Cafe_Brass", n=14, axis="y")
            sign_quad(fl, (cx, cy - 0.041, cz), "-y", 0.28, 0.28, "IW_Cafe_Paper", cellr("paper", "clock"))
    # wall signs in the guest area; the permit, fire-manager and food-hygiene plates in the 風除室 where guests see them (review B9, B8)
    sign_quad(fl, (4.15, YS - 0.061, 2.2), "-y", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "staff_only"))
    sign_quad(fl, (X1 - 0.008, 0.55, 1.52), "-x", 0.32, 0.37, "IW_Cafe_SignsFlat", cellr("signs", "permit"))
    sign_quad(fl, (X1 - 0.008, 0.55, 1.2), "-x", 0.24, 0.12, "IW_Cafe_SignsFlat", cellr("signs", "hygiene_mgr"))
    sign_quad(fl, (X1 - 0.008, 1.2, 1.5), "-x", 0.36, 0.42, "IW_Cafe_SignsFlat", cellr("signs", "fire_manager"))
    # guest-side extinguisher by the 風除室 screen (review B6)
    extinguisher(fl, 10.0, 1.3)
    sign_quad(fl, (10.188, 1.3, 0.95), "-x", 0.24, 0.12, "IW_Cafe_SignsFlat", cellr("signs", "fire_ext"))   # a sticker on the glass (M6)
    # queue-lane floor stickers (review C2-B m5: the bare dark triangles read as stray shapes): cream round stickers with a brown
    # arrow towards the pick-up and 「お並びください」, extra atlas 'queue_arrow'
    for y in (2.2, 3.4, 4.6, 5.8):
        sign_quad(fl, (3.1, y, 0.002), "+z", 0.3, 0.3, "IW_Cafe_Extra", cellr("extra", "queue_arrow"))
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
    # kitchen (review D3): the toaster beside the pass window, the microwave on a wall shelf, one bin clear of the pantry door
    box(bk, 1.9, 2.35, k0 + 0.1, k0 + 0.45, 0.88, 1.18, "IW_Cafe_SteelBlack")       # toaster oven
    box(bk, 1.92, 2.3, k0 + 0.45, k0 + 0.451, 0.92, 1.1, "IW_Cafe_HeaterGlow")
    box(bk, 2.0, 2.48, k0 + 0.02, k0 + 0.36, 1.63, 1.92, "IW_Cafe_PlasticWhite")    # microwave on its shelf
    box(bk, 2.03, 2.33, k0 + 0.36, k0 + 0.365, 1.67, 1.87, "IW_Cafe_PlasticBlack")
    cyl(bk, 3.2, 12.92, 0, 0.65, 0.2, "IW_Cafe_PlasticWhite", n=10)                  # trash with lid
    cyl(bk, 3.2, 12.92, 0.65, 0.68, 0.21, "IW_Cafe_PlasticBlack", n=10)
    for z in (0.33, 0.83, 1.33):                                                        # pantry contents
        for k in range(4):
            box(bk_s, 0.25 + k * 0.27, 0.48 + k * 0.27, 13.45, 13.75, z, z + 0.25 + (k % 2) * 0.1, "IW_Cafe_Cardboard")
    for k in range(5):
        cyl(bk_s, 0.27 + k * 0.05, 12.4, 1.53, 1.75, 0.02, "IW_Cafe_Glass", n=6)        # syrup bottles on the wall shelf
    box(bk, 0.98, 1.02, 11.0, 11.05, 1.5, 1.7, "IW_Cafe_PlasticWhite")                # thermometer
    sign_quad(bk, (1.03, 11.6, 1.6), "+x", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "fridge_temp"))
    sign_quad(bk, (3.47, 12.6, 1.5), "-x", 0.2, 0.3, "IW_Cafe_Paper", cellr("paper", "handwash_poster"))
    sign_quad(bk, (3.47, 11.33, 1.72), "-x", 0.36, 0.09, "IW_Cafe_SignsFlat", cellr("signs", "handwash"))
    sign_quad(bk, (2.0, Y1 - 0.01, 1.7), "-y", 0.21, 0.30, "IW_Cafe_Paper", cellr("paper", "fridge_log"))
    sign_quad(bk, (2.25, YS + 0.07, 2.3), "+y", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "gas_check"))
    cyl(bk, 1.8, YS + 0.07, 2.15, 2.19, 0.13, "IW_Cafe_SteelBlack", n=12, axis="y")
    sign_quad(bk, (1.8, YS + 0.111, 2.17), "+y", 0.24, 0.24, "IW_Cafe_Paper", cellr("paper", "clock"))
    extinguisher(bk, 3.36, 10.79)                                                      # kitchen extinguisher by the range (B6)
    sign_quad(bk, (3.475, 10.79, 0.95), "-x", 0.24, 0.12, "IW_Cafe_SignsFlat", cellr("signs", "fire_ext"))
    split_ac(bk, 0.2, 11.0, 11.8, 2.1, "x")                                            # wall split AC above the fridge (B1)
    # corridor (review D1): nothing stands on the floor or hangs into the 1.10 m; its extinguisher is in the staff room by the door
    sign_quad(bk, (4.15, Y1 - 0.01, 2.2), "-y", 0.6, 0.21, "IW_Cafe_SignsAlways", cellr("signs", "exit"))
    box(bk, 3.85, 4.45, Y1 - 0.06, Y1 - 0.011, 2.1, 2.31, "IW_Cafe_ExitGreen")
    sign_quad(bk, (4.15, YS + 0.061, 2.2), "+y", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "staff_only_en"))
    ymid = (C.Y_SIDE_DOOR0 + C.Y_SIDE_DOOR1) / 2
    sign_quad(bk, (C.X_CORR0 + 0.001, ymid, 2.3), "+x", 0.3, 0.075, "IW_Cafe_SignsFlat", cellr("signs", "kitchen"))
    sign_quad(bk, (C.X_CORR1 - 0.001, ymid, 2.2), "-x", 0.3, 0.075, "IW_Cafe_SignsFlat", cellr("signs", "staff_room"))
    # security keypad by the back door, on the wall face (it sat inside the wall)
    box(bk, C.X_CORR0, C.X_CORR0 + 0.04, 13.40, 13.55, 1.3, 1.5, "IW_Cafe_PlasticWhite")
    box(bk, C.X_CORR0 + 0.04, C.X_CORR0 + 0.045, 13.43, 13.46, 1.45, 1.47, "IW_Cafe_LEDRed")
    detector(bk, 4.15, 11.3, C.CEIL_LOW)
    emergency_light(bk, 4.15, 13.1, C.CEIL_LOW)
    # staff room (review D2): west wall left to right with gaps - time clock, card rack | door | shift board (kit), uniform poster;
    # the notice board moved to the toilet-side wall above the save bench (kit), the mirror to the front wall
    xw = C.X_CORR_E + PT / 2                                                            # 4.82, the staff-room face
    box(bk, xw, xw + 0.14, 10.76, 10.96, 1.2, 1.45, "IW_Cafe_PlasticWhite")            # time clock
    box(bk, xw + 0.14, xw + 0.141, 10.8, 10.92, 1.33, 1.4, "IW_Cafe_LEDGreen")
    box(bk, xw, xw + 0.04, 11.04, 11.44, 1.0, 1.6, "IW_Cafe_SteelGrey")                # card rack
    for k in range(6):
        box(bk_s, xw + 0.04, xw + 0.05, 11.07 + k * 0.06, 11.11 + k * 0.06, 1.35, 1.55, "IW_Cafe_Paper")
    sign_quad(bk, (xw + 0.001, 13.4, 1.75), "+x", 0.25, 0.354, "IW_Cafe_Extra", cellr("extra", "uniform"))
    box(bk, 4.93, 5.37, k0, k0 + 0.008, 1.08, 1.82, "IW_Cafe_SteelGrey")              # mirror on the front wall: backing plate
    box(bk, 4.95, 5.35, k0 + 0.008, k0 + 0.011, 1.1, 1.8, "IW_Cafe_Mirror")           # and the glass on its face
    extinguisher(bk, 6.25, k0 + 0.08, z=0.15, stand=False)                              # the corridor's extinguisher, in reach of the door (B6, D1)
    box(bk, 6.21, 6.29, k0, k0 + 0.03, 0.3, 0.5, "IW_Cafe_SteelGrey")
    sign_quad(bk, (6.25, k0 + 0.001, 0.95), "+y", 0.24, 0.12, "IW_Cafe_SignsFlat", cellr("signs", "fire_ext"))
    sign_quad(bk, (C.X_STAFF_E - PT / 2 - 0.001, 13.05, 1.55), "-x", 0.27, 0.36, "IW_Cafe_Extra", cellr("extra", "calendar"))
    box(bk, 5.45, 5.8, Y1 - 0.12, Y1, 1.35, 1.65, "IW_Cafe_PlasticWhite")               # first-aid box (A3)
    sign_quad(bk, (5.625, Y1 - 0.121, 1.5), "-y", 0.24, 0.12, "IW_Cafe_SignsFlat", cellr("signs", "first_aid"))
    box(bk, 7.0, 7.45, k0 + 0.05, k0 + 0.1, 0.73, 1.05, "IW_Cafe_PlasticBlack")       # monitor with the CCTV split screen (D6)
    sign_quad(bk, (7.225, k0 + 0.101, 0.9), "+y", 0.4, 0.3, "IW_Cafe_Monitor", cellr("extra", "cctv"))
    box(bk, 7.15, 7.3, k0 + 0.1, k0 + 0.2, 0.73, 0.75, "IW_Cafe_PlasticBlack")
    box(bk, 6.7, 6.9, k0 + 0.1, k0 + 0.3, 0.73, 0.85, "IW_Cafe_PlasticWhite")        # receipt printer
    box(bk_s, 6.95, 7.3, k0 + 0.3, k0 + 0.55, 0.73, 0.76, "IW_Cafe_FoodGreen")        # ledger
    box(bk_s, 6.62, 6.9, k0 + 0.33, k0 + 0.55, 0.73, 0.735, "IW_Cafe_CupPaper")       # 連絡ノート
    box(bk, 6.75, 7.2, k0 + 0.05, k0 + 0.5, 0, 0.5, "IW_Cafe_SteelGrey")             # floor safe
    box(bk, 6.74, 6.75, k0 + 0.1, k0 + 0.3, 0.3, 0.42, "IW_Cafe_PlasticBlack")
    split_ac(bk, 6.7, k0, 7.5, 2.1, "y")                                               # split AC above the desk (B1)
    box(bk, 4.9, 5.4, Y1 - 0.5, Y1, 0, 0.85, "IW_Cafe_PlasticWhite")                 # staff fridge
    box(bk, 4.92, 4.94, Y1 - 0.48, Y1 - 0.46, 0.7, 0.72, "IW_Cafe_LEDGreen")
    for k, (x0, x1, z0, z1) in enumerate(((5.47, 5.87, 0.0, 0.36), (5.5, 5.84, 0.36, 0.7))):   # paper-cup boxes (A3)
        box(bk, x0, x1, Y1 - 0.42, Y1 - 0.02, z0, z1, "IW_Cafe_Cardboard")
    cyl(bk, 5.75, 11.0, 0, 1.75, 0.015, "IW_Cafe_SteelBlack", n=6)                    # coat rack
    cyl(bk, 5.75, 11.0, 0, 0.02, 0.2, "IW_Cafe_SteelBlack", n=8)
    for a in range(4):
        rod(bk, (5.75, 11.0, 1.68), (5.75 + 0.12 * math.cos(a * 1.571), 11.0 + 0.12 * math.sin(a * 1.571), 1.74), 0.008, "IW_Cafe_SteelBlack", n=4)
    box(bk_s, 5.64, 5.86, 10.86, 10.9, 1.2, 1.66, "IW_Cafe_FabricBrown")             # an apron on the hook
    rod(bk, (5.93, 11.13, 0.01), (5.8, 11.05, 0.9), 0.012, "IW_Cafe_PlasticBlack", n=6)   # forgotten umbrella, leaning on the rack (D3)
    rod(bk, (5.905, 11.115, 0.18), (5.82, 11.065, 0.78), 0.04, "IW_Cafe_FabricGreen", n=8)
    box(bk, 6.0, 6.6, Y1 - 0.45, Y1 - 0.05, 1.8, 2.1, "IW_Cafe_Cardboard")            # box of spare aprons
    box(bk, 6.7, 7.5, Y1 - 0.45, Y1 - 0.05, 1.8, 2.25, "IW_Cafe_Cardboard")
    detector(bk, 6.0, 12.9, C.CEIL_LOW)
    detector(bk, 2.0, 12.4, C.CEIL_LOW)
    o["Cafe_Props_Back"] = {"Int_BackProps": bk, "Small_Back": bk_s}
    return o


def framed(mb, c, ax, w, h, mat, rect):
    cx, cy, cz = c
    if ax in ("-x", "+x"):
        s = -1 if ax == "-x" else 1
        box(mb, cx - (0.03 if s < 0 else 0), cx + (0.03 if s > 0 else 0), cy - w / 2 - 0.03, cy + w / 2 + 0.03, cz - h / 2 - 0.03, cz + h / 2 + 0.03, "IW_Cafe_WalnutPlain")
        sign_quad(mb, (cx + s * 0.031, cy, cz), ax, w, h, mat, rect)
    else:
        s = -1 if ax == "-y" else 1
        box(mb, cx - w / 2 - 0.03, cx + w / 2 + 0.03, cy - (0.03 if s < 0 else 0), cy + (0.03 if s > 0 else 0), cz - h / 2 - 0.03, cz + h / 2 + 0.03, "IW_Cafe_WalnutPlain")
        sign_quad(mb, (cx, cy + s * 0.031, cz), ax, w, h, mat, rect)


def cassette(mb, x, y, zc, size, hung=0.0):
    """天井カセット形 AC: white square with a grille and 4 dark louvre slots; hung below an open soffit on 4 rods."""
    h = size / 2
    zb = zc - hung - 0.25 if hung else zc - 0.03
    box(mb, x - h, x + h, y - h, y + h, zb, zb + (0.25 if hung else 0.03), "IW_Cafe_PlasticWhite", skip="Z" if not hung else "")
    box(mb, x - h * 0.55, x + h * 0.55, y - h * 0.55, y + h * 0.55, zb - 0.004, zb, "IW_Cafe_SteelGrey", skip="Z")
    for (a0, a1, b0, b1) in ((-0.8, 0.8, -0.85, -0.68), (-0.8, 0.8, 0.68, 0.85), (-0.85, -0.68, -0.8, 0.8), (0.68, 0.85, -0.8, 0.8)):
        box(mb, x + a0 * h, x + a1 * h, y + b0 * h, y + b1 * h, zb - 0.003, zb, "IW_Cafe_PlasticBlack", skip="Z")
    if hung:
        for (dx, dy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            cyl(mb, x + dx * h * 0.8, y + dy * h * 0.8, zb + 0.25, zc, 0.006, "IW_Cafe_SteelBlack", n=4)


def detector(mb, x, y, z):
    cyl(mb, x, y, z - 0.035, z, 0.05, "IW_Cafe_PlasticWhite", n=10)
    box(mb, x + 0.02, x + 0.028, y - 0.004, y + 0.004, z - 0.037, z - 0.035, "IW_Cafe_LEDRed")


def speaker(mb, x, y, z):
    cyl(mb, x, y, z - 0.01, z, 0.1, "IW_Cafe_PlasticWhite", n=12)
    cyl(mb, x, y, z - 0.012, z - 0.01, 0.075, "IW_Cafe_SteelGrey", n=12)


def emergency_light(mb, x, y, z):
    box(mb, x - 0.12, x + 0.12, y - 0.05, y + 0.05, z - 0.05, z, "IW_Cafe_PlasticWhite")
    box(mb, x - 0.08, x + 0.08, y - 0.03, y + 0.03, z - 0.052, z - 0.05, "IW_Cafe_Glass", skip="Z")
    box(mb, x + 0.09, x + 0.1, y - 0.005, y + 0.005, z - 0.053, z - 0.05, "IW_Cafe_LEDGreen", skip="Z")


def dome_camera(mb, x, y, z):
    cyl(mb, x, y, z - 0.02, z, 0.07, "IW_Cafe_PlasticWhite", n=12)
    sphere(mb, x, y, z - 0.02, 0.06, "IW_Cafe_PlasticBlack", n=10, m=6, zcut=(-1.0, 0.0))
    box(mb, x + 0.04, x + 0.05, y - 0.005, y + 0.005, z - 0.03, z - 0.02, "IW_Cafe_LEDRed")


def split_ac(mb, a0, b0, b1, z, axis):
    """Wall split AC 0.8 x 0.25 x 0.28: axis 'x' = on a wall at x = a0 (body towards +x) spanning y b0..b1; 'y' = on a wall at y = b0
    spanning x a0..b1, body towards +y."""
    if axis == "x":
        box(mb, a0, a0 + 0.24, b0, b1, z, z + 0.28, "IW_Cafe_PlasticWhite")
        box(mb, a0 + 0.24, a0 + 0.242, b0 + 0.05, b1 - 0.05, z + 0.02, z + 0.06, "IW_Cafe_PlasticBlack")
        box(mb, a0 + 0.24, a0 + 0.242, b1 - 0.1, b1 - 0.08, z + 0.2, z + 0.21, "IW_Cafe_LEDGreen")
    else:
        box(mb, a0, b1, b0, b0 + 0.24, z, z + 0.28, "IW_Cafe_PlasticWhite")
        box(mb, a0 + 0.05, b1 - 0.05, b0 + 0.24, b0 + 0.242, z + 0.02, z + 0.06, "IW_Cafe_PlasticBlack")
        box(mb, b1 - 0.1, b1 - 0.08, b0 + 0.24, b0 + 0.242, z + 0.2, z + 0.21, "IW_Cafe_LEDGreen")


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
    """Cafe_Outside: side passage slab and yard, block walls, garbage stocker, outdoor sink, the external stair to the upper floor,
    AC units on brackets, gas meter, stand sign."""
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
    # garbage stocker (review D1: the old bin enclosure x 9.5-11.7 closed the yard; a low steel stocker against the block wall
    # leaves 1.07 m to the café wall; 0.42 deep)
    sx0, sx1, sy0, sy1 = 6.4, 8.4, 15.10, 15.52
    box(o, sx0, sx1, sy0, sy1, zg, zg + 0.82, "IW_Cafe_SteelGrey", skip="z")
    box(o, sx0 - 0.02, sx1 + 0.02, sy0 - 0.03, sy1, zg + 0.82, zg + 0.86, "IW_Cafe_SteelGrey")
    for x in (sx0 + 0.5, sx0 + 1.0, sx0 + 1.5):
        box(o, x - 0.01, x + 0.01, sy0 - 0.005, sy0, zg + 0.1, zg + 0.78, "IW_Cafe_Duct", skip="")
    box(o, sx0 + 0.1, sx1 - 0.1, sy0 - 0.03, sy0, zg + 0.7, zg + 0.74, "IW_Cafe_SteelBlack")                  # lid handle bar
    sign_quad(o, ((sx0 + sx1) / 2, sy0 - 0.031, zg + 0.5), "-y", 0.6, 0.15, "IW_Cafe_SignsFlat", cellr("signs", "garbage"))
    # outdoor sink (the mop sink, moved out of the corridor, review D1) and the bucket, under the stair, NE of the back door
    box(o, 2.9, 3.5, 14.04, 14.5, zg, zg + 0.5, "IW_Cafe_Stainless", skip="z")
    box(o, 2.95, 3.45, 14.08, 14.46, zg + 0.499, zg + 0.501, "IW_Cafe_Duct")
    cyl(o, 3.2, 14.06, zg + 0.5, zg + 0.85, 0.012, "IW_Cafe_Stainless", n=6)
    cyl(o, 2.6, 14.3, zg, zg + 0.3, 0.15, "IW_Cafe_SafetyYellow", n=10)
    stair(o, zg)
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


def stair(o, zg):
    """External steel stair (外階段, review A4) along the back wall: 18 risers from the yard slab (bottom at the NE end, x 0.32) up to
    a landing at FLOOR2 above the back door, with the upper-floor door (a kit, cafe_door_upstairs). The landing hangs on knee braces
    from the wall, so nothing stands in the yard between the back door and the side passage. Ext_ object: MeshCollider, walkable."""
    y0, y1 = C.STAIR_Y0, C.STAIR_Y1
    r, g = C.STAIR_RISE, C.STAIR_GO
    for k in range(C.STAIR_N - 1):                       # treads 1..17 (the 18th riser lands on the landing)
        x = C.STAIR_X0 + k * g
        z = zg + (k + 1) * r
        box(o, x, x + g + 0.02, y0 + 0.06, y1 - 0.06, z - 0.035, z, "IW_Cafe_SteelGrey")
        box(o, x, x + 0.02, y0 + 0.06, y1 - 0.06, z - r + 0.03, z - 0.035, "IW_Cafe_SteelGrey", skip="")   # open riser plate
    # stringers (side plates 0.25 deep along the slope), each side
    xa, za = C.STAIR_X0 - 0.05, zg
    xb, zb = C.LANDING_X0, C.FLOOR2
    for (ya, yb) in ((y0, y0 + 0.06), (y1 - 0.06, y1)):
        for yy, n in ((ya, (0, -1, 0)), (yb, (0, 1, 0))):
            o.poly_n([(xa, yy, za), (xb, yy, zb - 0.25), (xb, yy, zb + 0.05), (xa, yy, za + 0.3)], n, "IW_Cafe_SteelGrey")
        o.poly_n([(xa, ya, za), (xb, ya, zb - 0.25), (xb, yb, zb - 0.25), (xa, yb, za)], (0.68, 0, -0.73), "IW_Cafe_SteelGrey")
        o.poly_n([(xa, ya, za + 0.3), (xb, ya, zb + 0.05), (xb, yb, zb + 0.05), (xa, yb, za + 0.3)], (-0.68, 0, 0.73), "IW_Cafe_SteelGrey")
    box(o, xa - 0.04, xa + 0.04, y1 - 0.08, y1, zg, zg + 0.3, "IW_Cafe_SteelGrey")             # foot plate
    # handrail on the open side: posts every 3 treads, rail parallel to the slope at 0.9
    for k in range(0, C.STAIR_N - 1, 3):
        x = C.STAIR_X0 + k * g + g / 2
        z = zg + (k + 1) * r
        box(o, x - 0.02, x + 0.02, y1 - 0.05, y1 - 0.01, z, z + 0.9, "IW_Cafe_SteelGrey")
    rod(o, (C.STAIR_X0, y1 - 0.03, zg + r + 0.9), (C.LANDING_X0, y1 - 0.03, C.FLOOR2 + 0.9), 0.02, "IW_Cafe_SteelGrey", n=6)
    # landing x 4.40-5.70 at FLOOR2 with a chequer-plate deck, a kick plate and a 1.1 m railing on the open sides
    lx0, lx1, ly1 = C.LANDING_X0, C.LANDING_X1, C.LANDING_Y1          # 1.08 m deep (review D1: 0.9 m in front of the upper door)
    box(o, lx0, lx1, C.DEPTH, ly1, C.FLOOR2 - 0.12, C.FLOOR2, "IW_Cafe_SteelGrey")
    for (a0, a1, b0, b1) in ((lx0, lx1, ly1 - 0.04, ly1), (lx1 - 0.04, lx1, C.DEPTH, ly1), (lx0, lx0 + 0.04, y1, ly1)):
        box(o, a0, a1, b0, b1, C.FLOOR2, C.FLOOR2 + 0.1, "IW_Cafe_SteelGrey")
        box(o, a0, a1, b0, b1, C.FLOOR2 + 1.06, C.FLOOR2 + 1.1, "IW_Cafe_SteelGrey")
    for (x, y) in ((lx0 + 0.02, ly1 - 0.02), (lx0 + 0.65, ly1 - 0.02), (lx1 - 0.02, ly1 - 0.02), (lx1 - 0.02, C.DEPTH + 0.5)):
        box(o, x - 0.02, x + 0.02, y - 0.02, y + 0.02, C.FLOOR2, C.FLOOR2 + 1.06, "IW_Cafe_SteelGrey")
    for x in (lx0 + 0.15, lx1 - 0.15):                    # knee braces to the wall (above head height)
        rod(o, (x, C.DEPTH + 0.01, C.FLOOR2 - 1.15), (x, ly1 - 0.08, C.FLOOR2 - 0.12), 0.03, "IW_Cafe_SteelGrey", n=4)
        box(o, x - 0.06, x + 0.06, C.DEPTH, C.DEPTH + 0.02, C.FLOOR2 - 1.2, C.FLOOR2 - 1.05, "IW_Cafe_SteelGrey")
    # the upper door's steel frame on the wall (the leaf is the kit cafe_door_upstairs), the 事務所 sign beside it, a bulkhead lamp
    dx0, dx1 = C.UPPER_DOOR_X0, C.UPPER_DOOR_X1
    for (a0, a1, z0, z1) in ((dx0 - 0.06, dx0, C.FLOOR2, C.FLOOR2 + 2.09), (dx1, dx1 + 0.06, C.FLOOR2, C.FLOOR2 + 2.09),
                             (dx0 - 0.06, dx1 + 0.06, C.FLOOR2 + 2.03, C.FLOOR2 + 2.09)):
        box(o, a0, a1, C.DEPTH, C.DEPTH + 0.06, z0, z1, "IW_Cafe_SteelBlack")
    box(o, dx0, dx1, C.DEPTH, C.DEPTH + 0.005, C.FLOOR2, C.FLOOR2 + 2.03, "IW_Cafe_SteelBlack")
    sign_quad(o, (dx0 - 0.37, C.DEPTH + 0.011, C.FLOOR2 + 1.55), "+y", 0.5, 0.125, "IW_Cafe_SignsFlat", cellr("signs", "office_sign"))
    box(o, dx0 - 0.42, dx0 - 0.32, C.DEPTH, C.DEPTH + 0.1, C.FLOOR2 + 2.15, C.FLOOR2 + 2.3, "IW_Cafe_PlasticWhite")
    # and a small 事務所 arrow sign at the foot of the stair, on the yard's NE block wall
    sign_quad(o, (-0.339, 14.45, zg + 0.82), "+x", 0.4, 0.1, "IW_Cafe_SignsFlat", cellr("signs", "office_sign"))
