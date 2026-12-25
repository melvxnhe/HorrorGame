"""shops.py - shop houses (type C) and machiya (type D): shop fronts, roller shutters, shop doors and the rooms behind the glass (shop_rooms.py).
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math
import random

import bpy
import wlib
import shop_rooms

from .core import (CTX, FILL, M, MB, T, Z, bevel_slab, box, dmb, fbox, frect, get_bmat, own_rng, pole_pieces, quv, rect, rect_facades, rect_uv,
                   seed_of, slots, tube)
from .walls import TRIM_WALLS, corner_finish, cut, wall_mat_of, walls
from .windows import window
from entrances import door, door_uv, hardware, leaf_material
from .roofs import add_roof, extrude_down, flat_rainpipe, rainpipe, roof_pitched, slope_basis
from .balcony import balcony
from .fittings import acunit, gas_meter, porch_lamp
from .marks import mark
from .signs import SIGNS, bg_uv_mid, board_face, sign_band, sign_blade, text_board
from .house import back_fill, side_fill, side_windows, storey_plan

STORE_LIGHT = (0.77, 0.76, 0.71)     # mean of the old emission picture of the store front
M("IW_Bldg_Shutter", (0.80, 0.81, 0.82), T("Shutter"), T("Shutter", "Normal"), 0.35, 0.35, note="roll-up steel shutters (W§4 C)")
M("IW_Bldg_ShutterPaint", (0.96, 0.96, 0.96), T("ShopShutters"), T("ShopShutters", "Normal"), 0.28, 0.0,
  note="closed shops: grey, rusty, cream, green and dented roller shutters (cells of textures/shop_textures.py)")
M("IW_Bldg_Lattice", (1, 1, 1), T("Lattice"), None, 0.1, cutout=True, note="machiya lattice (W§4 D)")
M("IW_Bldg_ShopGlass", (0.55, 0.55, 0.56), T("ShopFront"), None, 0.85, note="closed shop, interior dim")
M("IW_Bldg_ShopGlassLit", (1, 1, 1), T("ShopFront"), None, 0.8, emission=(0.85, 0.80, 0.68),
  emissionTex=T("ShopFront", "Emission"), note="open shop, lit interior")
M("IW_Bldg_ShopGlassLit_Night", (0.55, 0.55, 0.56), T("ShopFront"), None, 0.85,
  note="night state of IW_Bldg_ShopGlassLit: closed, unlit like IW_Bldg_ShopGlass (lighting tuner 2026-12-09: small shops close in the "
       "evening; W§9 the convenience store is the only bright place at night; the lit shop fronts alone put 20-30 of 255 on Pref Rd 2 night frames)")
# ST-9 (graphics loop r1): fronts with a real room. The pane is clear glass in the evening and a closed shutter at night (<name>_Night); its
# emission is not drawn, it is the light on the pavement (IwWorldBuilder.LightSources finds the names IW_Bldg_ShopGlassLit*).
M("IW_Bldg_ShopRoom", (1, 1, 1), T("ShopGoods"), None, 0.22, note="rooms and goods behind the shop windows, light in the vertex colours",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 2.0, "_LampLeft": [0, 0, 0, 1]}})
M("IW_Bldg_ShopRoom_Night", (1, 1, 1), T("ShopGoods"), None, 0.22, note="night: only the lamp that a shop left on",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 0.0, "_LampLeft": [0.95, 0.62, 0.34, 1]}})
for _n, _e in {"Doll": (0.52, 0.43, 0.32), "Sweet": (0.50, 0.42, 0.31), "Cool": (0.47, 0.50, 0.49), "Cafe": (0.36, 0.24, 0.13)}.items():
    M(f"IW_Bldg_ShopGlassLit_{_n}", (0.05, 0.055, 0.055), None, None, 0.96, emission=_e, transparent=0.06, note="clear pane before a shop room",
      extra={"shader": "Iwatsuki/Shop Pane"})
    M(f"IW_Bldg_ShopGlassLit_{_n}_Night", (1, 1, 1), T("ShopShutters"), T("ShopShutters", "Normal"), 0.28, 0.0, note="closed: painted roller shutter, blind or curtain")
M("IW_Bldg_ShopGlassLit_Keep", (0.05, 0.055, 0.055), None, None, 0.96, emission=(0.52, 0.43, 0.32), transparent=0.06, extra={"shader": "Iwatsuki/Shop Pane"},
  note="pane of the one shop that leaves a lamp on at night")
M("IW_Bldg_ShopGlassLit_Keep_Night", (0.05, 0.055, 0.055), None, None, 0.96, emission=(0.07, 0.045, 0.024), transparent=0.06, extra={"shader": "Iwatsuki/Shop Pane"})
# P3 (graphics loop r2): the convenience store has a real room too, open and bright in the evening and at night (the brightest place at night, W§8). Its
# pane is clear glass; the emission is not drawn, it is the light on the car park and stays what the mean of the old shelf picture was.
M("IW_Bldg_StoreGlass", (0.05, 0.055, 0.055), None, None, 0.96, emission=STORE_LIGHT, transparent=0.06, extra={"shader": "Iwatsuki/Shop Pane"},
  note="clear pane of the convenience store")
M("IW_Bldg_StoreRoom", (1, 1, 1), T("StoreGoods"), None, 0.30, note="room of the convenience store, light in the vertex colours",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 2.0, "_LampLeft": [0, 0, 0, 1]}})
M("IW_Bldg_StoreRoom_Night", (1, 1, 1), T("StoreGoods"), None, 0.30, note="the same light at night (night gain x2.0 instead of x1.3, rule of FR-20)",
  extra={"shader": "Iwatsuki/Shop Room", "props": {"_Light": 1.3, "_LampLeft": [0, 0, 0, 1]}})


def room_object(name, rooms, rot, loc, collection):
    """ST-9: the rooms of one building as one mesh object with vertex colours (rgb evening light, alpha night lamp)."""
    V_, F_, UV_, C_ = [], [], [], []
    c, s_ = math.cos(rot), math.sin(rot)
    for F, a0, R in rooms:
        b = len(V_)
        for x, y, z in R.V:
            p = F.P(a0 + x, z, -y)
            V_.append((p[0] * c - p[1] * s_, p[0] * s_ + p[1] * c, p[2]))
        F_ += [tuple(i + b for i in f) for f in R.F]
        UV_ += R.UV; C_ += R.col
    me = bpy.data.meshes.new(name)
    me.from_pydata(V_, [], F_)
    li = [i for f in F_ for i in f]
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", [q for i in li for q in UV_[i]])
    col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    col.data.foreach_set("color_srgb", [q for i in li for q in C_[i]])
    me.materials.append(get_bmat("IW_Bldg_StoreRoom" if rooms[0][2].c is STORE_GOODS else "IW_Bldg_ShopRoom"))
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    collection.objects.link(ob)
    return ob


def shutter(mb, F, a0, a1, h, paint=None):
    """Roll-up steel shutter (R§2.7): box 0.40 high x 0.40 deep, guide rails, bottom rail and a dark gap under the curtain."""
    dm = dmb(mb)
    for b0, b1, dd in pole_pieces(F, a0 - 0.1, a1 + 0.1, h + 0.2, 0.40):   # U1 round 2: cut back around a layout pole
        bevel_slab(mb, F, b0, b1, h, h + 0.40, 0.0, dd, "IW_Bldg_SteelGrey", bev=min(0.02, dd / 3))
    if paint is None:
        frect(mb, F, a0, a1, 0.015, h, 0.16, "IW_Bldg_Shutter", [(a0, 0.015), (a1, 0.015), (a1, h), (a0, h)])
    else:   # ST-9: painted, rusty, dented curtains of 2-2.8 m between posts, no two shops alike
        n = max(1, int(round((a1 - a0) / 2.5)))
        pick = paint.sample(("grey", "grey_rust", "cream", "green", "blue_dent"), 5)
        base_ = pick[0]
        for i in range(n):
            p0, p1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            c = SHUT_CELLS.index(base_ if paint.random() < 0.7 else pick[1])
            u0, v1 = (c % 4) * 0.25 + 0.002, 1.0 - (c // 4) * 0.25 - 0.002
            q = (u0, v1 - 0.246, u0 + 0.246, v1)
            if (i + paint.randrange(2)) % 2:
                q = (q[2], q[1], q[0], q[3])
            frect(mb, F, p0, p1, 0.015, h, 0.16, "IW_Bldg_ShutterPaint", rect_uv(q))
            if i:
                fbox(dm, F, p0 - 0.035, p0 + 0.035, 0.0, h, 0.10, 0.196, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
    shutter_things(F, dm, a0, a1, h, n if paint is not None else 1, paint is not None)
    fbox(dm, F, a0, a1, 0.015, 0.07, 0.15, 0.19, "IW_Bldg_SteelDark", skip_back=False)        # bottom rail
    frect(mb, F, a0, a1, 0.0, 0.09, 0.145, "IW_Bldg_SteelDark")                               # dark backing in the gap
    fbox(mb, F, a0 - 0.09, a0, 0, h, 0, 0.2, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])
    fbox(mb, F, a1, a1 + 0.09, 0, h, 0, 0.2, "IW_Bldg_SteelGrey", extra_skip=[Z, (0, 0, -1)])


def shutter_things(F, dm, a0, a1, h, n, shop):
    """P3: what a closed shutter carries: lock with its two bolts, grips on the bottom rail, a letter slot, one or two notices (own random numbers)."""
    r = own_rng("shutter", round(a0, 2), round(a1, 2)); w = (a1 - a0) / n
    slot = r.randrange(n); used = []
    for i in range(n):
        m = a0 + w * (i + 0.5)
        bevel_slab(dm, F, m - 0.06, m + 0.06, 0.42, 0.50, 0.16, 0.176, "IW_Bldg_SteelGrey", bev=0.004)
        for s in (-1, 1):
            fbox(dm, F, m + s * 0.27 - 0.05, m + s * 0.27 + 0.05, 0.075, 0.095, 0.188, 0.215, "IW_Bldg_SteelGrey", skip_back=False)
        if shop and i == slot and w > 1.2:
            bevel_slab(dm, F, m + 0.30, m + 0.62, 0.96, 1.05, 0.16, 0.178, "IW_Bldg_AluFrame", bev=0.005)
            fbox(dm, F, m + 0.33, m + 0.59, 0.985, 1.025, 0.178, 0.181, "IW_Bldg_SteelDark")
    if CTX.dec is None:
        return
    kinds = [("n_closed", 0.42, 0.295), ("n_holiday", 0.36, 0.24), ("n_obon", 0.30, 0.43), ("n_parking", 0.46, 0.294)] if shop else [("n_parking", 0.52, 0.332)]
    r.shuffle(kinds)
    for k in range(2 if shop and n > 1 and r.random() < 0.45 else (1 if r.random() < (0.85 if shop else 0.6) else 0)):
        name, nw, nh = kinds[k]; i = r.choice([j for j in range(n) if j not in used]); used.append(i)
        x = a0 + w * (i + 0.5) + r.uniform(-0.22, 0.12) * w; z = r.uniform(1.28, 1.45) - nh / 2 + 0.1
        mark(F, name, x, z, nw, nh, d=0.176)
        FILL["notices"] = FILL.get("notices", 0) + 1


SHUT_CELLS = ["suika", "kyujudo", "hinatado", "chihagi", "obaido", "hibari", "tsukishiro", "arai",
              "kaneko", "grey", "grey_rust", "cream", "green", "blue_dent", "blind", "curtain"]     # textures/shop_textures.py
# ST-9: building -> theme, variant, pane material, painted shutter, the plain shutters beside it, curtain over the door
SHOP_ROOMS = {
    "b_pref2_dollshop2": ("doll", "a", "Doll", "suika", ("cream", "cream"), "noren_navy"),
    "b_p2se_08": ("doll", "b", "Keep", "kyujudo", ("grey",), "noren_plain"),
    "b_pref2_dollshop3": ("doll", "c", "Doll", "hinatado", ("cream",), "noren_navy"),
    "b_p2nw_11": ("doll", "w", "Doll", "chihagi", ("grey_rust", "grey"), None),
    "b_pref2_yellowsign": ("sweets", "", "Sweet", "obaido", ("cream",), "noren_kobai"),
    "b_west_pharmacy3": ("pharmacy", "", "Cool", "hibari", ("green",), None),
    "b_mound_apartment80s": ("cafe", "", "Cafe", "curtain", ("curtain",), None),
    "b_r122n_06": ("estate", "", "Cool", "tsukishiro", ("blue_dent",), None),
    "b_r122s_02": ("tatami", "", "Cool", "arai", ("grey_rust",), None),
    "b_p2nw_02": ("noodle", "", "Sweet", "kaneko", ("grey_rust",), None),              # its curtain hangs outside and moves (iwatsuki_smalllife.json, FR-381)
    "b_p2_clinic": ("clinic", "", "Cool", "blind", ("blind",), None),
}
GOODS = {}
STORE_GOODS = {}


def store_room(mb, F, a0, a1, h, bays, door_at, floor):
    """P3: opening, clear panes (own object with the collider in the old glass plane) and the room of the convenience store."""
    CTX.shop_floor = floor
    if not room_cut(mb, F, a0, a1, h, bays[door_at]):
        wlib.log("store room without an opening", CTX.bid)
        return False
    R = shop_rooms.build(STORE_GOODS, "store", "", [(p0 - a0, p1 - a0) for p0, p1 in bays], door_at, floor + 0.006, h - 0.08, h + 0.02, seed_of(CTX.bid, "room"),
                         sash=False, fittings=False)
    CTX.rooms.append((F, a0, R))
    pm = MB()
    for i, (p0, p1) in enumerate(bays):
        frect(pm, F, p0, p1, floor if i == door_at else 0.25, h - 0.08, 0.03, "IW_Bldg_StoreGlass", rect_uv((0, 0, 1, 1)))
    CTX.panes.append(pm)
    return True


def room_cut(mb, F, a0, a1, h, door_bay=None):
    """Opening of a shop front with a room: from the plinth to the head, at the door down to the floor."""
    ok = cut(mb, F, a0, a1, 0.25, h - 0.08)
    if ok and door_bay:
        cut(mb, F, door_bay[0] + 0.04, door_bay[1] - 0.04, max(0.1, CTX.shop_floor), 0.25)
    return ok


def shop_room(mb, F, a0, a1, h, bays, door_at, spec, floor, frame, opened=False):
    """ST-9: opening, pane (own object, keeps the collider in the old glass plane) and room mesh of one front."""
    theme, kind, pane, painted, plain, noren = spec
    CTX.shop_floor = floor
    if not opened and not room_cut(mb, F, a0, a1, h, bays[door_at] if door_at is not None else None):
        wlib.log("shop room without an opening", CTX.bid)
        return False
    rel = [(p0 - a0, p1 - a0) for p0, p1 in bays]
    wood = {"IW_Bldg_TimberDark": "wood_dark", "IW_Bldg_SteelBrown": "brown"}.get(frame, "metal")
    R = shop_rooms.build(GOODS, theme, kind, rel, door_at, floor + 0.006, h - 0.08, h + 0.02, seed_of(CTX.bid, "room"), noren=noren, wood=wood,
                         night_lamp=pane == "Keep")
    CTX.rooms.append((F, a0, R))
    pm = MB()
    mid = [i for i in range(len(bays)) if i != door_at]
    named = mid[len(mid) // 2] if mid else -1
    k = 0
    for i, (p0, p1) in enumerate(bays):
        name = painted if i == named else plain[k % len(plain)]
        k += i != named
        c = SHUT_CELLS.index(name)
        u0, v1 = (c % 4) * 0.25 + 0.002, 1.0 - (c // 4) * 0.25 - 0.002
        z0 = floor if i == door_at else 0.25
        v0 = v1 - 0.246 + 0.246 * (0.0 if i == door_at else 0.03)
        ue0, ue1 = (u0, u0 + 0.246) if i == named or i % 2 == 0 else (u0 + 0.246, u0)      # plain neighbours mirrored: no repeated stain
        frect(pm, F, p0, p1, z0, h - 0.08, 0.03, f"IW_Bldg_ShopGlassLit_{pane}", rect_uv((ue0, v0, ue1, v1)))
    CTX.panes.append(pm)
    return True


def shop_door(mb, F, q0, q1, h, gm, frame, lit):
    """P3: door bay of a closed shop: one leaf of 0.92 m with its card and a fixed pane beside it; a wooden house has a sliding pair."""
    r = own_rng("shop door", round(q0, 2))
    dm, d = dmb(mb), 0.03
    if frame == "IW_Bldg_TimberDark":
        mid = (q0 + q1) / 2
        m = leaf_material("timber", r, 0.75 if lit else 0.25)
        frect(mb, F, q0, mid + 0.04, 0.02, h, d + 0.024, m, door_uv("timber"))
        frect(mb, F, mid - 0.04, q1, 0.02, h, d, m, door_uv("timber", True))
        fbox(dm, F, mid + 0.034, mid + 0.042, 0.02, h, d, d + 0.028, frame, extra_skip=[Z])
        fbox(mb, F, q0, q1, 0.0, 0.03, 0.0, 0.08, "IW_Bldg_Stone")
        return
    w = min(0.92, q1 - q0)
    left = r.random() < 0.5
    a0, a1 = (q0, q0 + w) if left else (q1 - w, q1)
    frect(mb, F, a0, a1, 0.03, h, d, "IW_Bldg_Door", door_uv("shop"))
    hardware(dm, F, a0, a1, 0.03, h, d, "shop", False)
    fbox(mb, F, q0, q1, 0.0, 0.03, 0.0, 0.07, "IW_Bldg_Stone")
    g0, g1 = (a1, q1) if left else (q0, a0)
    if g1 - g0 > 0.12:
        x = g0 if left else g1
        fbox(dm, F, x - 0.02, x + 0.02, 0.03, h, 0.0, 0.075, frame, extra_skip=[Z])
        frect(mb, F, g0, g1, 0.25, h, d, gm, rect_uv((0.06, 0.55, 0.06 + 0.40 * min(1.0, (g1 - g0) / 1.6), 0.90)))
        fbox(mb, F, g0, g1, 0.03, 0.25, 0.0, 0.06, "IW_Bldg_SteelDark")


def shopfront(mb, F, a0, a1, h, lit, rng, store=False, frame="IW_Bldg_AluFrame", door_at=None, floor=0.1, opened=False, office=False):
    n = max(1, int(math.ceil((a1 - a0) / 2.0)))
    pw = (a1 - a0) / n
    spec = SHOP_ROOMS.get(CTX.bid)
    if spec is None and office and lit:
        spec = ("office", str(seed_of(CTX.bid, "office")), "Cool", "blind", ("blind",), None)
    if spec is not None and CTX.rooms is not None and not store:
        bays = [(a0 + i * pw, a0 + (i + 1) * pw) for i in range(n)]
        if door_at is not None and door_at >= n:
            door_at = None
        for i in range(n):
            if i != door_at:
                rng.randrange(4)          # the random row of the old picture fronts stays in step
        if shop_room(mb, F, a0, a1, h, bays, door_at, spec, floor, frame, opened):
            for i in range(n + 1):
                x = a0 + i * pw
                fbox(mb, F, x - 0.04, x + 0.04, 0.0, h - 0.08, 0, 0.09, frame)
            fbox(mb, F, a0, a1, h - 0.08, h, 0, 0.09, frame)
            for i, (p0, p1) in enumerate(bays):
                if i != door_at:
                    fbox(mb, F, p0, p1, 0.0, 0.25, 0, 0.06, "IW_Bldg_SteelDark")
                else:
                    fbox(mb, F, p0, p1, 0.0, floor, 0, 0.06, "IW_Bldg_Concrete")
            return
    gm = "IW_Bldg_StoreGlass" if store else ("IW_Bldg_ShopGlassLit" if lit else "IW_Bldg_ShopGlass")
    room = store and CTX.rooms is not None and store_room(mb, F, a0, a1, h, [(a0 + i * pw, a0 + (i + 1) * pw) for i in range(n)], n // 2, floor)
    for i in range(n):
        p0, p1 = a0 + i * pw, a0 + (i + 1) * pw
        if door_at is not None and i == door_at:
            shop_door(mb, F, p0 + 0.04, p1 - 0.04, min(2.1, h - 0.3), gm, frame, lit)
            frect(mb, F, p0 + 0.04, p1 - 0.04, min(2.1, h - 0.3), h - 0.08, 0.03, gm,
                  rect_uv((0.05, 0.75, 0.45, 0.95)) if not store else None)
        else:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)] if store else rect_uv(quv(rng.randrange(4)))
            if not room:
                frect(mb, F, p0, p1, 0.25, h - 0.08, 0.03, gm, uv)
            if store and i == n // 2:      # ST-9: the automatic door is glass down to the floor, two leaves in slim frames
                if not room:
                    frect(mb, F, p0, p1, 0.03, 0.25, 0.03, gm, rect_uv((0, 0, 1, 0.03)))
                dm = dmb(mb); mid = (p0 + p1) / 2
                for q0, q1 in ((p0 + 0.04, p0 + 0.09), (mid - 0.055, mid - 0.005), (mid + 0.005, mid + 0.055), (p1 - 0.09, p1 - 0.04)):
                    fbox(dm, F, q0, q1, 0.03, 2.2, 0.03, 0.07, frame)
                for q0, q1 in ((p0 + 0.09, mid - 0.055), (mid + 0.055, p1 - 0.09)):
                    fbox(dm, F, q0, q1, 0.03, 0.13, 0.03, 0.065, frame)
                    fbox(dm, F, q0, q1, 0.98, 1.03, 0.03, 0.06, frame)
                fbox(dm, F, p0 + 0.04, p1 - 0.04, 2.2, 2.34, 0.03, 0.14, frame)
                fbox(dm, F, mid - 0.11, mid + 0.11, 2.36, 2.42, 0.03, 0.11, "IW_Bldg_SteelDark")      # sensor
        fbox(mb, F, p0 - 0.04, p0 + 0.04, 0.0, h - 0.08, 0, 0.09, frame)   # r3: mullions stop under the head (no shared top face)
    fbox(mb, F, a1 - 0.04, a1 + 0.04, 0.0, h - 0.08, 0, 0.09, frame)
    fbox(mb, F, a0, a1, h - 0.08, h, 0, 0.09, frame)
    if store:
        d0, d1 = a0 + (n // 2) * pw + 0.04, a0 + (n // 2 + 1) * pw - 0.04
        fbox(mb, F, a0, d0, 0.0, 0.25, 0, 0.06, "IW_Bldg_AluFrame")
        fbox(mb, F, d1, a1, 0.0, 0.25, 0, 0.06, "IW_Bldg_AluFrame")
        fbox(mb, F, d0, d1, 0.0, 0.03, 0, 0.06, "IW_Bldg_SteelGrey")
    else:
        fbox(mb, F, a0, a1, 0.0, 0.25, 0, 0.06, "IW_Bldg_SteelDark")


def build_shop_house(mb, b, rng):
    """W§4 C: shop or garage on the ground floor behind grey roll-up shutters, sign band, living space above."""
    W, D = b["size"]; wm = wall_mat_of(b)
    H = float(b["height"]); st = int(b["storeys"])
    base = 0.1
    gh = 3.2
    fl, sh, z_eave = storey_plan(b, base, ground_h=gh)
    top = z_eave if b["roof"] not in ("flat", "shed") else (H if b["roof"] == "flat" else H - 0.9)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    walls(mb, rect(W, D), base, top, wm, bevel=0.0 if wm in TRIM_WALLS else 0.012)
    corner_finish(mb, W, D, base, top, wm)
    add_roof(mb, b, W, D, z_eave, wm, rng)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    shop = b.get("shop") or {}
    sb = SIGNS["by_building"].get(b["id"], {})
    ground = b.get("ground", "shop_shutter")
    lit_sign = rng.random() < 0.55 or bool(shop.get("lit"))
    r5 = random.Random(seed_of(b["id"], b["variant"], "v5 sign")).random()      # ST-12: two of three closed shops keep their sign off
    if ground != "shop_glass" and r5 >= 0.34:
        lit_sign = False
    store = b["id"] == "b_p3_store"
    zt = base + gh - 0.05 if st > 1 else (3.0 if store else top - 0.9)
    if ground == "garage_shutter":
        sw = float(b.get("shutter_width") or min(3.5, W - 2.0))
        left = rng.random() < 0.5 if b["id"] != "b_origin_garage" else False   # W§3.1: shutter towards the origin view
        s0 = 0.4 if left else W - 0.4 - sw
        shutter(mb, F, s0, s0 + sw, 2.5)
        ad = s0 + sw + 0.9 if left else s0 - 0.9
        door(mb, F, ad, 0.85, 2.0, ("carved", "carved", "modern"), z=base, canopy=True)
        porch_lamp(mb, F, ad, 0.85, base, z_canopy=base + 2.0 + 0.22)
        if W - sw > 3.6:
            window(mb, F, (ad + (W - 0.3 if left else 0.3)) / 2, 1.0, 0.6, 0.75, rng, small=True, grille=True)
    elif ground == "shop_glass":
        door_i = int(rng.random() * max(1, int(math.ceil((W - 0.6) / 2.0))))
        lit_front = store or rng.random() < 0.55
        shopfront(mb, F, 0.3, W - 0.3, zt - 0.1, lit=lit_front, rng=rng, store=store, door_at=None if store else door_i, floor=base)
        lit_sign = b["id"] in SHOP_ROOMS or lit_sign and (lit_front or r5 < 0.34)
    else:  # shop_shutter
        shutter(mb, F, 0.35, W - 1.45, zt - 0.5, paint=random.Random(seed_of(b["id"], b["variant"], "v5 shutter")))
        door(mb, F, W - 0.85, 0.8, 2.0, ("carved", "back", "steel"), z=base, canopy=False)
    if store:   # convenience store fascia, lit (W§3.3, W§8)
        fbox(mb, F, -0.2, W + 0.2, zt, top - 0.15, 0, 0.3, "IW_Bldg_WhitePanel", extra_skip=[(0, 0, -1)])
        r = SIGNS["band"]["store"]
        hh = (r[3] - r[1])
        z0f, z1f = zt + 0.12, top - 0.27
        frect(mb, F, -0.2, W + 0.2, z0f + 0.28, z0f + 0.3, 0.305, "IW_Bldg_SignBandLit", rect_uv(bg_uv_mid(r)))      # all of the fascia in one plane (FR-656)
        board_face(mb, F, -0.2, W + 0.2, z0f + 0.3, z1f, 0.305, "IW_Bldg_SignBandLit", (r[0], r[1] + hh * 0.2, r[2], r[3]))
        # brand stripes (yellow over purple, review 2026-12-09) along the whole fascia, sampled from the stripe rows of the cell
        purple = (r[0] + 0.001, r[1] + hh * 0.03, r[0] + 0.003, r[1] + hh * 0.06)
        yellow = (r[0] + 0.001, r[1] + hh * 0.12, r[0] + 0.003, r[1] + hh * 0.15)
        frect(mb, F, -0.2, W + 0.2, z0f, z0f + 0.14, 0.305, "IW_Bldg_SignBandLit", rect_uv(purple))
        frect(mb, F, -0.2, W + 0.2, z0f + 0.14, z0f + 0.28, 0.305, "IW_Bldg_SignBandLit", rect_uv(yellow))
        fbox(mb, F, -0.2, W + 0.2, 2.6, 2.75, 0, 1.2, "IW_Bldg_WhitePanel")   # flat canopy over the glass front
    elif "band" in sb:
        sign_band(mb, F, 0.25, W - 0.25, zt + 0.05, zt + 0.75, sb["band"], lit_sign)
    if "vert" in sb:
        sign_blade(mb, F, W - 0.35, max(zt + 0.9, 3.4), min(top - 0.3, max(zt + 0.9, 3.4) + 3.2), sb["vert"], True)
    if "roof" in sb:  # roof-edge sign (pharmacy, W§3.2)
        sw = min(W * 0.8, 8.0)
        zr0 = top if b["roof"] == "flat" else z_eave
        fbox(mb, F, (W - sw) / 2, (W + sw) / 2, zr0, zr0 + 1.3, 0.1, 0.35, "IW_Bldg_SteelGrey", skip_back=False)
        text_board(mb, F, (W - sw) / 2 + 0.05, (W + sw) / 2 - 0.05, zr0 + 0.05, zr0 + 1.25, 0.355, sb["roof"],
                   "IW_Bldg_SignBandLit")
    amado = "IW_Bldg_Amado" if rng.random() < 0.6 else None
    for k in range(1, len(fl)):
        zf = fl[k]
        bd = min(0.9, float(b.get("yard_depth", 1.0) or 0.0) + 0.3)
        has_bal = k == len(fl) - 1 and rng.random() < 0.4 and W > 6 and bd >= 0.55
        used = []
        if has_bal:
            bw = min(W - 1.0, 3.6)
            b0 = (W - bw) / 2
            window(mb, F, W / 2, zf + 0.05, 1.7, 1.9, rng, amado=amado)
            balcony(mb, F, b0, b0 + bw, zf, rng, depth=bd)
            used.append((b0 - 0.6, b0 + bw + 0.6))
        for a in slots(W, 1.2, 2.5):
            if any(u0 <= a <= u1 for u0, u1 in used) or ("vert" in sb and a > W - 1.3):
                continue
            window(mb, F, a, zf + 0.9, 1.65, 1.1, rng, amado=amado)
    if store:
        return
    for F2 in Fs[1:]:
        side_windows(mb, F2, fl[1:], sh, rng, density=0.5, amado=amado)
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    if len(fl) > 1:
        acunit(mb, Fside, Fside.L * 0.5, fl[1] + 0.2, bracket=True)
    gas_meter(mb, Fside, 1.0)
    if b["roof"] == "flat":
        rainpipe(mb, F, 0.1, top)
    back_fill(mb, b, Fs[2], base, fl, "shop")   # U2
    for F2 in (Fs[1], Fs[3]):
        side_fill(mb, F2, base, "shop")
    if b["roof"] == "flat":
        flat_rainpipe(mb, Fs[2], top)


def build_machiya(mb, b, rng):
    """W§4 D / W§3.6: traditional two-storey wooden shop house: heavy clay-tile roof, deep ground-floor eave,
    dark timber, wide glass shop windows, wooden roof signboard (kanban)."""
    W, D = b["size"]
    H = float(b["height"])
    base = 0.15; gh = 3.3
    fl, sh, z_eave = storey_plan(b, base, ground_h=gh)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Stone")
    walls(mb, rect(W, D), base, gh + base, "IW_Bldg_TimberDark")
    walls(mb, rect(W, D), gh + base, z_eave, "IW_Bldg_PlasterWhite" if rng.random() < 0.4 else "IW_Bldg_TimberDark")
    roof_pitched(mb, W, D, z_eave, H, "hip", "IW_Roof_TileDark", "IW_Bldg_TimberDark", overhang=0.95, t=0.24, caps=True,
                 gutter=False)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    shopfront(mb, F, 0.25, W - 0.25, gh - 0.15, lit=rng.random() < 0.7, rng=rng, frame="IW_Bldg_TimberDark",
              door_at=int(rng.random() * 3), floor=base)
    # deep ground-floor eave (hisashi), tiled lean-to
    zh = gh + base + 0.25
    dep = 1.35
    top = [(-W / 2 - 0.25, -D / 2 - dep, zh - 0.55), (W / 2 + 0.25, -D / 2 - dep, zh - 0.55),
           (W / 2 + 0.25, -D / 2, zh), (-W / 2 - 0.25, -D / 2, zh)]
    extrude_down(mb, top, 0.18, "IW_Roof_TileDark", slope_basis(top), lambda i: True)
    for a in (0.2, W - 0.2):  # timber posts / brackets
        fbox(mb, F, a - 0.09, a + 0.09, 0.0, gh, 0, 0.18, "IW_Bldg_TimberDark")
    sb = SIGNS["by_building"].get(b["id"], {})
    if "roof" in sb:   # kanban on the hisashi
        sw = min(W * 0.62, 6.0)
        fbox(mb, F, (W - sw) / 2, (W + sw) / 2, zh - 0.1, zh + 0.95, 0.35, 0.5, "IW_Bldg_TimberDark", skip_back=False)
        text_board(mb, F, (W - sw) / 2 + 0.06, (W + sw) / 2 - 0.06, zh - 0.04, zh + 0.89, 0.505, sb["roof"],
                   "IW_Bldg_SignSpot" if b["id"] in SHOP_ROOMS else "IW_Bldg_SignBand")
        if b["id"] in SHOP_ROOMS:      # ST-12: two gooseneck lamps over the board of an open shop
            dm = dmb(mb)
            for a in (W / 2 - sw * 0.26, W / 2 + sw * 0.26):
                tube(dm, [F.P(a, zh + 0.93, 0.42), F.P(a, zh + 1.10, 0.44), F.P(a, zh + 1.17, 0.62), F.P(a, zh + 1.12, 0.84)], 0.011, "IW_Bldg_SteelDark", sides=5)
                fbox(dm, F, a - 0.075, a + 0.075, zh + 1.03, zh + 1.12, 0.76, 0.92, "IW_Bldg_SteelDark", skip_back=False)
    # upper floor: lattice windows
    zf = fl[1] if len(fl) > 1 else gh + base
    for a in slots(W, 1.4, 2.6):
        g = window(mb, F, a, zf + 0.75, 1.8, 1.15, rng, frame="IW_Bldg_TimberDark")
        frect(mb, F, a - 0.95, a + 0.95, zf + 0.7, zf + 1.95, 0.08, "IW_Bldg_Lattice", [(0, 0), (1.9, 0), (1.9, 1), (0, 1)])
    for F2 in Fs[1:]:
        side_windows(mb, F2, fl[1:], sh, rng, density=0.4, cheap=True)
    gas_meter(mb, Fs[1], 1.2)
    back_fill(mb, b, Fs[2], base, fl, "machiya")   # U2
