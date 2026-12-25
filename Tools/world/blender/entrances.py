"""entrances.py - doors and house entrances of the town (graphics loop r2, package P3; used by the modules of bldg/ and by buildings.py).

doorset()   one door in its frame: the leaf is a cell of Bldg_Door (textures/door_textures.py), handle, plate, rails and the meeting stiles of a
            sliding pair are geometry. About half of the leaves with glass have the hall light on behind them (IW_Window_LitDoor*).
entrance()  a recessed porch: opening in the front wall, tiled floor and steps, side walls, soffit, the door in the back wall, a side light, and
            what stands there (mat, umbrella stand, plants, intercom, blank plate). Nothing stands further out than the old porch steps did.
door()      the older plain door with canopy and steps (flats, shops, sheds); back_door() = 勝手口.
All choices come from core.own_rng() = random.Random(md5(building id : "p3" : ...)), so no other random row of the generator moves.
"""
from bldg.core import (CTX, FILL, M, T, V, YARD, Z, Fa, add, bevel_slab, dmb, fbox, fill_on, frect, mul, own_rng, pipe4, poles_on, props_on, rect_uv,
                       tube)
from bldg.fittings import lamp_box, pot_plant
from bldg.roofs import extrude_down, slope_basis
from bldg.walls import cut, holes_on, wallq
from bldg.windows import rim

M("IW_Bldg_Door", (1, 1, 1), T("Door"), None, 0.3, note="4 x 2 door leaves (textures/door_textures.py)")
M("IW_Window_LitDoor", (1, 1, 1), T("Door"), None, 0.3, emission=(0.52, 0.49, 0.44), emissionTex=T("Door", "Emission"),
  note="P3: the hall light is on behind the frosted glass, evening only")
M("IW_Window_LitDoor_Night", (1, 1, 1), T("Door"), None, 0.3, note="night state of IW_Window_LitDoor: the hall is dark")
M("IW_Window_LitDoorAll", (1, 1, 1), T("Door"), None, 0.3, emission=(0.52, 0.49, 0.44), emissionTex=T("Door", "Emission"), note="hall light on all night (the name begins like the lit windows, so the day scene puts it out)")
M("IW_Window_LitDoorAll_Night", (1, 1, 1), T("Door"), None, 0.3, emission=(0.27, 0.25, 0.23), emissionTex=T("Door", "Emission"),
  note="night gain is x2.0 instead of x1.3 (rule of FR-20); one lamp instead of two")
M("IW_Bldg_PorchTile", (0.74, 0.54, 0.44), T("PorchTile"), None, 0.25, tiling=(1 / 1.2, 1 / 1.2), note="P3: porch floor and steps, terracotta tile 300 mm")
M("IW_Bldg_PorchTileGrey", (0.76, 0.75, 0.72), T("PorchTile"), None, 0.25, tiling=(1 / 1.2, 1 / 1.2), note="the same tile, stone grey")

DOOR_CELLS = ["modern", "carved", "slide", "flat", "back", "steel", "shop", "timber"]       # textures/door_textures.py
GLASS = {"modern", "carved", "slide", "back", "timber"}
STAT = {"doors": 0, "lit": 0, "lit_all": 0, "porches": 0, "pairs": 0, "side_lights": 0}


def door_uv(kind, flip=False, part=(0.0, 0.0, 1.0, 1.0)):
    """UV rectangle of a door cell; part = (left, top, right, bottom) of the leaf, 0..1."""
    i = DOOR_CELLS.index(kind); e = 0.0012
    u0, v1 = (i % 4) * 0.25, 1.0 - (i // 4) * 0.5
    q = (u0 + e + (0.25 - 2 * e) * part[0], v1 - e - (0.5 - 2 * e) * part[3], u0 + e + (0.25 - 2 * e) * part[2], v1 - e - (0.5 - 2 * e) * part[1])
    return rect_uv((q[2], q[1], q[0], q[3]) if flip else q)


def leaf_material(kind, r, p=0.56):
    """Light behind the glass: most of it only in the evening, a few halls keep a lamp on (night)."""
    STAT["doors"] += 1
    x = r.random()
    if kind not in GLASS or x >= p:
        return "IW_Bldg_Door"
    STAT["lit"] += 1
    if x < 0.09:
        STAT["lit_all"] += 1
        return "IW_Window_LitDoorAll"
    return "IW_Window_LitDoor"


def hardware(dm, F, a0, a1, z0, z1, d, kind, flip):
    """Handle, plate and stops of a leaf; u, v as in the painted cell (v from the top)."""
    def X(u): return a1 - (a1 - a0) * u if flip else a0 + (a1 - a0) * u
    def Zv(v): return z1 - (z1 - z0) * v
    s = -1 if flip else 1
    if kind == "modern":                       # long bar
        x, b0, b1 = X(0.80), Zv(0.68), Zv(0.32)
        fbox(dm, F, x - 0.011, x + 0.011, b0, b1, d + 0.040, d + 0.058, "IW_Bldg_AluFrame", skip_back=False)
        for zz in (b0 + 0.06, b1 - 0.08):
            fbox(dm, F, x - 0.008, x + 0.008, zz, zz + 0.02, d, d + 0.042, "IW_Bldg_AluFrame")
    elif kind == "carved":                     # plate with a thumb latch and a bow handle
        x, zc = X(0.845), Zv(0.51)
        fbox(dm, F, x - 0.027, x + 0.027, zc - 0.15, zc + 0.15, d, d + 0.010, "IW_Bldg_Mailbox")
        tube(dm, [F.P(x, zc - 0.10, d + 0.008), F.P(x, zc - 0.075, d + 0.050), F.P(x, zc + 0.045, d + 0.050), F.P(x, zc + 0.07, d + 0.008)], 0.0095,
             "IW_Bldg_AluFrame", sides=6)
        fbox(dm, F, x - 0.014, x + 0.014, zc + 0.085, zc + 0.097, d + 0.008, d + 0.040, "IW_Bldg_AluFrame")
        tube(dm, [F.P(x, zc + 0.122, d + 0.008), F.P(x, zc + 0.122, d + 0.016)], 0.011, "IW_Bldg_AluFrame", sides=6, caps=True)
    elif kind in ("flat", "back", "steel"):    # lever or knob on a plate
        x, zc = X(0.895), Zv(0.51)
        if kind == "back":
            fbox(dm, F, x - 0.022, x + 0.022, zc - 0.10, zc + 0.09, d, d + 0.008, "IW_Bldg_AluFrame")
        tube(dm, [F.P(x, zc, d + 0.004), F.P(x, zc, d + 0.048)], 0.010, "IW_Bldg_AluFrame", sides=6)
        if kind == "steel":
            tube(dm, [F.P(x, zc, d + 0.040), F.P(x, zc, d + 0.070)], 0.026, "IW_Bldg_AluFrame", sides=8, caps=True)
        else:
            x1 = x - s * 0.115
            fbox(dm, F, min(x + s * 0.012, x1), max(x + s * 0.012, x1), zc - 0.010, zc + 0.010, d + 0.040, d + 0.055, "IW_Bldg_AluFrame", skip_back=False)
        if kind == "flat":                     # flap of the letter slot, door closer
            fbox(dm, F, a0 + (a1 - a0) * 0.31, a0 + (a1 - a0) * 0.69, Zv(0.620), Zv(0.582), d, d + 0.012, "IW_Bldg_AluFrame")
            c0, c1 = sorted((X(0.10), X(0.38)))
            fbox(dm, F, c0, c1, Zv(0.052), Zv(0.026), d, d + 0.055, "IW_Bldg_SteelGrey", skip_back=False)
    elif kind == "shop":
        x = X(0.945)
        tube(dm, [F.P(x, Zv(0.60), d + 0.045), F.P(x, Zv(0.40), d + 0.045)], 0.012, "IW_Bldg_AluFrame", sides=6, caps=True)
        for v in (0.585, 0.415):
            fbox(dm, F, x - 0.007, x + 0.007, Zv(v) - 0.007, Zv(v) + 0.007, d, d + 0.045, "IW_Bldg_AluFrame")


def doorset(mb, F, a, w, h, z, kind, r, frame="IW_Bldg_AluFrame", pair=False, side=0.0, side_at=1, lit_p=0.44):
    """Door leaf (or sliding pair) of clear width w at a, set back 100 mm in its frame; side = width of a frosted side light at side_at."""
    dm = dmb(mb)
    l0, l1 = a - w / 2, a + w / 2
    o0, o1 = (l0, l1 + side + 0.05) if side_at > 0 else (l0 - side - 0.05, l1)
    if not side:
        o0, o1 = l0, l1
    ofs = 0.0 if cut(mb, F, o0 - 0.06, o1 + 0.06, z, z + h + 0.06) else 0.08
    bk, pr = -0.10 + ofs, 0.03 + ofs
    fbox(dm, F, o0 - 0.06, o1 + 0.06, z + h, z + h + 0.06, bk, pr, frame)
    fbox(dm, F, o0 - 0.06, o0, z, z + h, bk, pr, frame, extra_skip=[Z])
    fbox(dm, F, o1, o1 + 0.06, z, z + h, bk, pr, frame, extra_skip=[Z])
    m = leaf_material(kind, r, lit_p)
    q = door_uv(kind); rim(mb, F, (o0 - 0.06, o1 + 0.06, z, z + h + 0.06), m, (min(u for u, _ in q), min(v for _, v in q), max(u for u, _ in q), max(v for _, v in q)), "Door")
    d = pr - 0.10
    if pair:
        STAT["pairs"] += 1
        c = (l0 + l1) / 2
        frect(mb, F, l0, c + 0.032, z + 0.012, z + h, d + 0.030, m, door_uv(kind))
        frect(mb, F, c - 0.032, l1, z + 0.012, z + h, d - 0.004, m, door_uv(kind, True))
        fbox(dm, F, c + 0.028, c + 0.036, z + 0.012, z + h, d - 0.004, d + 0.034, frame, extra_skip=[Z])      # edge of the front leaf
        fbox(dm, F, l0, l1, z + 0.004, z + 0.020, bk, d + 0.046, frame)                                       # rail
        fbox(dm, F, l0, l1, z + h - 0.035, z + h, d + 0.032, d + 0.052, frame, skip_back=False)
    else:
        flip = kind not in ("steel", "shop") and r.random() < 0.5
        frect(mb, F, l0, l1, z + 0.012, z + h, d, m, door_uv(kind, flip))
        hardware(dm, F, l0, l1, z + 0.012, z + h, d, kind, flip)
    if side:
        STAT["side_lights"] += 1
        s0, s1 = (l1 + 0.05, o1) if side_at > 0 else (o0, l0 - 0.05)
        fbox(dm, F, *((l1, s0) if side_at > 0 else (s1, l0)), z, z + h, bk, pr, frame, extra_skip=[Z])        # mullion
        fbox(dm, F, s0, s1, z, z + 0.10, bk, pr - 0.03, frame)
        ms = m if m != "IW_Bldg_Door" or kind in GLASS else "IW_Bldg_Door"
        frect(mb, F, s0, s1, z + 0.10, z + h, d + 0.02, ms, door_uv("modern", False, (0.162, 0.062, 0.243, 0.938)))
    frect(mb, F, l0, l1, z, z + 0.012, d + 0.002, "IW_Bldg_SteelDark")                                         # dark gap under the leaf
    fbox(dm, F, o0, o1, z - 0.01, z + 0.004, bk, pr + 0.01, "IW_Bldg_SteelGrey")                               # threshold
    return m


def umbrella_stand(dm, F, a, z, d, r):
    n = 8
    tube(dm, [F.P(a, z, d), F.P(a, z + 0.42, d)], 0.095, r.choice(("IW_Bldg_SteelDark", "IW_Bldg_PotTerracotta", "IW_Bldg_AluFrame")), sides=n)
    for i in range(r.randint(1, 3)):
        x, y = r.uniform(-0.05, 0.05), r.uniform(-0.04, 0.04)
        lx, ly = x * 1.5 + r.uniform(-0.03, 0.03), y * 1.2
        c = r.choice(("IW_Bldg_FabricWhite", "IW_Bldg_FabricBlue", "IW_Bldg_SteelDark", "IW_Bldg_FabricGrey", "IW_Bldg_SteelBrown"))
        q = [F.P(a + x, z + 0.10, d + y), F.P(a + lx, z + 0.66, d + ly), F.P(a + lx * 1.25, z + 0.86, d + ly * 1.2)]
        tube(dm, q[:2], 0.020, c, sides=5)
        tube(dm, q[1:], 0.007, "IW_Bldg_AluFrame", sides=4)
        top = q[2]
        tube(dm, [top, add(top, (0, 0, 0.035)), add(top, add(mul(F.r, 0.045), (0, 0, 0.040))), add(top, add(mul(F.r, 0.050), (0, 0, -0.01)))], 0.009,
             r.choice(("IW_Bldg_SteelBrown", "IW_Bldg_SteelDark")), sides=5)


def intercom(dm, F, a, z):
    fbox(dm, F, a - 0.045, a + 0.045, z, z + 0.14, 0.0, 0.026, "IW_Bldg_AluFrame")
    fbox(dm, F, a - 0.015, a + 0.015, z + 0.088, z + 0.118, 0.026, 0.031, "IW_Bldg_SteelDark", skip_back=False)
    fbox(dm, F, a - 0.020, a + 0.020, z + 0.020, z + 0.056, 0.026, 0.033, "IW_Bldg_LampFrost", skip_back=False)


def porch_roof(mb, F, a0, a1, z, depth, mat):
    """Small tiled roof over the door of an older house: slope, barge boards, two brackets."""
    dm = dmb(mb)
    for fa, fd, rr in poles_on(F, a0, a1, z, depth + 0.05):
        if fa < (a0 + a1) / 2: a0 = max(a0, fa + rr + 0.05)
        else: a1 = min(a1, fa - rr - 0.05)
    top = [F.P(a0, z, depth), F.P(a1, z, depth), F.P(a1, z + 0.30, 0.0), F.P(a0, z + 0.30, 0.0)]
    extrude_down(mb, top, 0.055, mat, slope_basis(top), lambda i: True)
    fbox(dm, F, a0 + 0.02, a1 - 0.02, z - 0.10, z - 0.035, depth - 0.10, depth - 0.06, "IW_Bldg_FasciaBrown", skip_back=False)
    for aa in (a0 + 0.12, a1 - 0.12):
        fbox(dm, F, aa - 0.03, aa + 0.03, z - 0.10, z - 0.035, 0.0, depth - 0.10, "IW_Bldg_FasciaBrown")
        pipe4(dm, F.P(aa, z - 0.42, 0.01), F.P(aa, z - 0.08, depth * 0.62), 0.045, "IW_Bldg_FasciaBrown")


def entrance(mb, F, a, base, style, wm, lim, roof_mat=None, sside=0, landing=0.35, steps=0.0, inner=None, slab=False, hood=True):
    """Recessed porch around the door at a; lim = (a0, a1) free part of the front wall. Returns True when it was built (else the caller sets a plain
    door). sside / landing: as in buildings.door (steps along the wall where a car or a narrow passage is in front)."""
    r = own_rng("entrance")
    old = style == "slide"
    aw = min(lim[1] - lim[0], 1.80 if old else r.choice((1.60, 1.75, 1.90)))
    if aw < (1.50 if old else 1.22):
        return False
    a0 = min(max(lim[0], a - aw / 2), lim[1] - aw); a1 = a0 + aw
    hs, dp = (2.16, 0.80) if old else ((2.30, 0.95) if slab else (2.24, 0.88))
    if not cut(mb, F, a0, a1, base, base + hs):
        return False
    STAT["porches"] += 1
    dm = dmb(mb)
    F2 = Fa(F.P(0.0, 0.0, -dp), F.r, F.n, F.L)
    wi = inner or wm
    p, q = F2.P(a0, 0.0), F2.P(a1, 0.0)
    wallq(mb, (p[0], p[1]), (q[0], q[1]), base, base + hs, wi)
    mb.poly_n([F.P(a0, base, 0), F.P(a0, base, -dp), F.P(a0, base + hs, -dp), F.P(a0, base + hs, 0)], F.r, wm)
    mb.poly_n([F.P(a1, base, 0), F.P(a1, base, -dp), F.P(a1, base + hs, -dp), F.P(a1, base + hs, 0)], mul(F.r, -1), wm)
    mb.poly_n([F.P(a0, base + hs, 0), F.P(a1, base + hs, 0), F.P(a1, base + hs, -dp), F.P(a0, base + hs, -dp)], (0, 0, -1), "IW_Bldg_Soffit")
    tile = r.choice(("IW_Bldg_PorchTile", "IW_Bldg_PorchTile", "IW_Bldg_PorchTileGrey")) if not slab else "IW_Bldg_PorchTileGrey"
    mb.poly_n([F.P(a0, base + 0.006, 0.0), F.P(a1, base + 0.006, 0.0), F.P(a1, base + 0.006, -dp), F.P(a0, base + 0.006, -dp)], Z, tile)
    # edge of the opening: a slim trim on siding and panels, a drip under the lintel
    fbox(dm, F, a0 - 0.02, a1 + 0.02, base + hs - 0.012, base + hs + 0.018, -0.02, 0.022, "IW_Bldg_SteelGrey", skip_back=False)
    # door in the back wall
    if old:
        w = min(1.66, aw - 0.14); c = (a0 + a1) / 2
        doorset(mb, F2, c, w, 2.02, base, "slide", r, "IW_Bldg_SteelBrown", pair=True)
        d0, d1 = c - w / 2 - 0.06, c + w / 2 + 0.06
    else:
        w = 0.90
        sl = 0.26 if aw >= 1.55 else 0.0
        sg = 1 if (a0 + a1) / 2 > a else -1
        need = w + 0.12 + (sl + 0.05 if sl else 0.0)
        c = min(max(a, a0 + 0.10 + w / 2 + 0.06 + (sl + 0.05 if sl and sg < 0 else 0)), a1 - 0.10 - w / 2 - 0.06 - (sl + 0.05 if sl and sg > 0 else 0))
        if need > aw - 0.2:
            sl = 0.0; c = min(max(a, a0 + 0.10 + w / 2 + 0.06), a1 - 0.10 - w / 2 - 0.06)
        doorset(mb, F2, c, w, 2.08, base, style, r, "IW_Bldg_SteelDark" if slab else ("IW_Bldg_SteelBrown" if style == "carved" else "IW_Bldg_AluFrame"),
                side=sl, side_at=sg)
        d0 = c - w / 2 - 0.06 - (sl + 0.05 if sl and sg < 0 else 0); d1 = c + w / 2 + 0.06 + (sl + 0.05 if sl and sg > 0 else 0)
    # steps: the porch floor is the landing now, so they stay nearer to the wall than before
    s0, s1 = a0 - 0.06, a1 + 0.06
    if steps > 0.05 and sside:
        n = max(1, int(round(steps / 0.16))); rise = steps / n
        bevel_slab(mb, F, s0, s1, 0.0, base, 0.0, landing, tile, bev=0.01)
        for i in range(1, n):
            e = s1 + 0.30 * (i - 1) if sside > 0 else s0 - 0.30 * i
            bevel_slab(mb, F, e, e + 0.30, 0.0, base - i * rise, 0.0, landing, tile, bev=0.01)
    else:
        n = max(1, int(round(base / 0.16))); rise = base / n; tread, nose = 0.30, 0.14
        for p0, p1, pd in props_on(F, s0 - 0.03, s1 + 0.03, nose + tread * (n - 1) + 0.03):       # a bicycle or a hose stands there: the steps make room
            if p0 - 0.09 > c + 0.50: s1 = min(s1, p0 - 0.09)
            elif p1 + 0.09 < c - 0.50: s0 = max(s0, p1 + 0.09)
            else: nose, tread = min(nose, max(0.03, pd - 0.04 - tread * (n - 1))), min(tread, max(0.0, (pd - 0.07) / max(1, n - 1)))
            STAT["steps_for_props"] = STAT.get("steps_for_props", 0) + 1
        for i in range(n):
            nw = 0.003 * i
            bevel_slab(mb, F, s0 + nw, s1 - nw, 0.0, (i + 1) * rise, 0.0, nose + tread * (n - 1 - i) - (0.0 if tread else 0.004 * i), tile, bev=0.012)
    if not hood:                    # a lower roof or the floor above covers the door already (forms of type A)
        pass
    elif old:
        porch_roof(mb, F, a0 - 0.28, a1 + 0.28, base + hs + 0.12, 0.72, roof_mat)
    elif not slab and r.random() < 0.6:
        z = base + hs + 0.10
        c0, c1 = a0 - 0.12, a1 + 0.12
        for fa, fd, rr in poles_on(F, c0, c1, z, 0.6):
            if fa < a: c0 = max(c0, fa + rr + 0.05)
            else: c1 = min(c1, fa - rr - 0.05)
        bevel_slab(dm, F, c0, c1, z, z + 0.07, 0.0, 0.52, "IW_Bldg_SteelGrey", bev=0.012)
        fbox(dm, F, c0, c1, z - 0.03, z, 0.50, 0.52, "IW_Bldg_SteelGrey", skip_back=False)
    # lamp (same two draws of the U2 row as buildings.porch_lamp): on the back wall beside the door, else in the soffit
    if fill_on():
        V().random()
        for x in (d1 + 0.10, d0 - 0.10):
            if a0 + 0.08 < x < a1 - 0.08:
                lamp_box(dm, F2, x, base + 1.62); break
        else:
            lamp_box(dm, F2, (a0 + a1) / 2, base + hs, down=True)
    # what stands there
    free = []
    if d0 - a0 > 0.24: free.append((a0 + 0.13, a0, d0))
    if a1 - d1 > 0.24: free.append((a1 - 0.13, d1, a1))
    fbox(dm, F2, c - 0.33, c + 0.33, base + 0.004, base + 0.018, 0.14, 0.55, r.choice(("IW_Bldg_SteelBrown", "IW_Bldg_PlantLeafDark", "IW_Bldg_SteelDark")))
    ic = c + (1 if a1 - c > c - a0 else -1) * 0.10
    corner = [(a0 + 0.13, 0.16), (a1 - 0.13, 0.16)] if old else [((a0 + 0.13) if c > (a0 + a1) / 2 else (a1 - 0.13), 0.20)]
    r.shuffle(corner)
    if r.random() < 0.8:
        x, dd = corner[0]
        umbrella_stand(dm, F2, x, base + 0.006, dd if dp - dd > 0.2 else 0.2, r)
    if r.random() < 0.75:
        x = (a0 + 0.15) if corner[0][0] > (a0 + a1) / 2 else (a1 - 0.15)
        pot_plant(dm, F2, x, base + 0.006, dp - 0.20, r)
        if r.random() < 0.5:
            pot_plant(dm, F2, x, base + 0.006, dp - 0.50, r)
    for x in (d1 + 0.09, d0 - 0.09):      # bell on the narrow wall beside the door, else on the front wall beside the porch
        if a0 + 0.06 < x < a1 - 0.06:
            intercom(dm, F2, x, base + 1.22); break
    else:
        x = a1 + 0.13 if lim[1] - a1 > 0.2 else a0 - 0.13
        if 0.08 < x < F.L - 0.08 and not any(h[0] - 0.08 < x < h[1] + 0.08 and h[2] < base + 1.4 < h[3] for h in holes_on(mb, F)):
            intercom(dm, F, x, base + 1.22)
            fbox(dm, F, x - 0.09, x + 0.09, base + 1.44, base + 1.53, 0.0, 0.014, "IW_Bldg_Nameplate")       # blank on purpose
    return True


def door(mb, F, a, w, h, kind, z=0.0, canopy=True, steps=0.0, frame="IW_Bldg_AluFrame", side_steps=0, landing=0.35):
    """Entrance door (R§2.5). U1: leaf set 70 mm back in an opening, frame 30 mm proud with reveals, dark threshold gap;
    canopy 0.85 deep slab with drip edge and two brackets at 2.3-2.4 m; porch steps of 0.15-0.18 rise, tread 0.30.
    U1 round 2: side_steps = +1 / -1 turns the porch steps along the wall (a `landing` deep landing at the door, the risers
    stepping down towards +F.r / -F.r) where a parked car stands in front of the door; the canopy is cut back around a pole.
    P3 (graphics loop r2): kind = a cell of the door atlas (DOOR_CELLS) or a tuple to choose from; the leaf with its
    handle comes from doorset."""
    dm = dmb(mb)
    r = own_rng("door", round(a, 2), round(F.n[0], 1), round(F.n[1], 1), round(z, 1))
    doorset(mb, F, a, w, h, z, kind if isinstance(kind, str) else r.choice(kind), r, frame)
    if canopy:
        cd = 0.85
        zc = z + h + 0.22
        c0, c1 = a - w / 2 - 0.4, a + w / 2 + 0.4
        for fa, fd, r in poles_on(F, c0, c1, zc, cd + 0.05):   # keep the canopy off a pole in front of the door
            if fa < a:
                c0 = max(c0, fa + r + 0.05)
            else:
                c1 = min(c1, fa - r - 0.05)
        bevel_slab(dm, F, c0, c1, zc, zc + 0.07, 0.0, cd, "IW_Bldg_SteelGrey", bev=0.012)
        fbox(dm, F, c0, c1, zc - 0.03, zc, cd - 0.02, cd, "IW_Bldg_SteelGrey", skip_back=False)
        for aa in (max(c0 + 0.08, a - w / 2 - 0.3), min(c1 - 0.08, a + w / 2 + 0.3)):   # diagonal brackets
            pipe4(dm, F.P(aa, zc - 0.45, 0.0), F.P(aa, zc, cd * 0.8), 0.03, "IW_Bldg_SteelGrey")
    if steps > 0.05 and side_steps:
        YARD["side_steps"] += 1
        n = max(1, int(round(steps / 0.16)))
        rise = steps / n
        l0, l1 = a - w / 2 - 0.15, a + w / 2 + 0.15
        bevel_slab(mb, F, l0, l1, 0.0, steps, 0.0, landing, "IW_Bldg_Stone", bev=0.01)
        for i in range(1, n):
            e = l1 + 0.30 * (i - 1) if side_steps > 0 else l0 - 0.30 * i
            bevel_slab(mb, F, e, e + 0.30, 0.0, steps - i * rise, 0.0, landing, "IW_Bldg_Stone", bev=0.01)
    elif steps > 0.05:
        n = max(1, int(round(steps / 0.16)))
        rise = steps / n
        for i in range(n):
            nw = 0.003 * i   # r3: each higher step 3 mm narrower each side, so the stacked end caps are not coplanar
            bevel_slab(mb, F, a - w / 2 - 0.3 + nw, a + w / 2 + 0.3 - nw, 0.0, (i + 1) * rise, 0.0, (n - i) * 0.30, "IW_Bldg_Stone",
                       bev=0.01)


def back_door(mb, F, a, base, occ):
    """勝手口: back door 0.78 x 1.85 in an opening, small steel canopy (霧除け) 0.45 deep, one or two block steps, a lamp."""
    dm, v = dmb(mb), V()
    FILL["back_doors"] += 1
    v.random()      # (the old choice of the leaf: the U2 row stays in step)
    door(mb, F, a, 0.78, 1.85, ("back", "back", "back", "back", "steel", "flat"), z=base, canopy=False,
         frame="IW_Bldg_AluFrame" if v.random() < 0.7 else "IW_Bldg_SteelDark")
    zc = base + 1.85 + 0.16
    cm = ("IW_Bldg_SteelGrey", "IW_Bldg_Fascia", "IW_Bldg_FasciaBrown")[int(v.random() * 3)]
    bevel_slab(dm, F, a - 0.62, a + 0.62, zc, zc + 0.05, 0.0, 0.45, cm, bev=0.01)
    fbox(dm, F, a - 0.62, a + 0.62, zc - 0.035, zc, 0.43, 0.45, cm, skip_back=False)
    if base > 0.1:
        n = 1 if base < 0.3 else 2
        for i in range(n):
            bevel_slab(mb, F, a - 0.45 + 0.003 * i, a + 0.45 - 0.003 * i, 0.0, base * (i + 1) / n - 0.01, 0.0, 0.32 * (n - i),
                       "IW_Bldg_Concrete", bev=0.01)
    lamp_box(dm, F, a + (0.62 if v.random() < 0.5 else -0.62), zc - 0.30, lit_p=CTX.fill.get("back_lit", 0.3) if CTX.fill else 0.3)
    occ.append((a - 0.75, a + 0.75, 0.0, zc + 0.1))
