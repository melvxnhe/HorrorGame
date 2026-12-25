"""blocks.py - flats (type E) and office blocks (type F, also the clinic on pilotis). Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

import window_rims

from .core import CTX, M, MB, T, box, Fa, fbox, obox, rect, rect_facades, slots
from .walls import flush_walls, wall_mat_of, walls
from .windows import window
from entrances import door
from .roofs import flat_rainpipe, rainpipe, roof_flat
from .balcony import balcony
from .fittings import acunit
from .signs import SIGNS, sign_band, sign_blade, sign_quad, text_board
from .shops import room_cut, shopfront
from .house import back_fill, side_fill, side_windows, storey_plan
from .scaffold import scaffolding

M("IW_Bldg_PilotisFloor", (1, 1, 1), T("PilotisFloor"), None, 0.1, note="clinic pilotis floor, bay numbers (W§3.3)")


def build_apartment(mb, b, rng):
    """W§4 E: small apartment block: external corridor with rows of identical doors and meter cabinets, external
    steel stair, balconies on the other side. Built with the corridor at -y, turned 180 deg when the balconies face the
    street. b_mound_apartment80s: café on the ground floor, wrapped in scaffolding (W§3.5)."""
    W, D = b["size"]; wm = wall_mat_of(b)
    H = float(b["height"]); st = int(b["storeys"])
    corridor_front = b["id"] == "b_west_brown4" or (rng.random() < 0.35 and b["id"] not in ("b_mound_apartment80s", "b_pref2_brick4"))
    cafe = b.get("ground") == "shop_glass"
    base = 0.1
    par = 0.6
    sh = (H - par - base) / st
    fl = [base + i * sh for i in range(st)]
    body = MB()
    xs0, xs1 = -W / 2, -W / 2 + 2.6
    yc = -D / 2 + 1.3
    yb = D / 2 - 1.0
    core = rect(W / 2 - xs1, yb - yc, xs1, yc)
    walls(body, core, 0, H, wm)
    roof_flat(body, core, H, par)
    Fc = Fa((xs1, yc, 0), (1, 0, 0), (0, -1, 0), W / 2 - xs1)
    Fb = Fa((W / 2, yb, 0), (-1, 0, 0), (0, 1, 0), W / 2 - xs1)
    Fr = Fa((W / 2, yc, 0), (0, 1, 0), (1, 0, 0), yb - yc)
    det_saved = CTX.det
    if CTX.fill is not None:   # U2: the body is turned by 180 deg when the balconies face the street (BS dish direction)
        CTX.fill["extra_rot"] = 0.0 if corridor_front else math.pi
    if det_saved is not None:
        CTX.det = MB()     # body-frame detail mesh, turned with the body below
    rims_saved = CTX.rims
    CTX.rims = window_rims.Rims() if rims_saved is not None else None
    nu = max(2, int(round((W - 2.6) / 4.3)))
    uw = (W - 2.6) / nu
    solid = rng.random() < 0.5
    for k, zf in enumerate(fl):
        for i in range(nu):
            a = uw * i
            door(body, Fc, a + uw * 0.28, 0.85, 2.0, "flat", z=zf, canopy=False)
            fbox(body, Fc, a + uw * 0.28 + 0.6, a + uw * 0.28 + 1.1, zf + 0.9, zf + 1.75, 0, 0.24, "IW_Bldg_SteelGrey")
            window(body, Fc, a + uw * 0.72, zf + 1.1, 0.9, 0.85, rng, small=True, grille=True)
            # balcony side
            if not (k == 0 and cafe):
                window(body, Fb, a + uw * 0.38, zf + 0.05, 1.7, 1.95, rng)
                window(body, Fb, a + uw * 0.78, zf + 0.9, 0.9, 1.1, rng)
        if k >= 1 or not cafe:
            if k >= 1:
                balcony(body, Fb, 0.0, Fb.L, zf, rng, depth=1.0, solid=solid, wall_mat=wm, laundry=True, ac=False, units=nu,
                        unit_ac=True)
                for i in range(1, nu):   # partitions
                    fbox(body, Fb, uw * i - 0.03, uw * i + 0.03, zf, zf + sh - 0.2, 0, 0.95, "IW_Bldg_WhitePanel")
                for i in range(nu):
                    if rng.random() < 0.7:
                        acunit(body, Fb, uw * i + uw * 0.8, zf + 0.02, d0=0.3)
    # corridor slabs and parapets (floors 2..n), roof over the top corridor
    for k in range(1, st + 1):
        zf = base + k * sh
        box(body, xs0, W / 2, -D / 2, yc, zf - 0.22, zf, "IW_Bldg_Concrete", skip=())
        if k < st:
            box(body, xs1, W / 2, -D / 2, -D / 2 + 0.12, zf, zf + 1.1, wm, skip=((0, 0, -1),))
            box(body, W / 2 - 0.12, W / 2, -D / 2 + 0.12, yc, zf, zf + 1.1, wm, skip=((0, 0, -1),))
            # R4F-1: the stair bay had no parapet: from the top corridor one walked over the neighbours' roofs into closed yards
            box(body, xs0, xs1, -D / 2, -D / 2 + 0.12, zf, zf + 1.1, wm, skip=((0, 0, -1), (1, 0, 0)))
            box(body, xs0, xs0 + 0.12, -D / 2 + 0.12, yc - 0.12, zf, zf + 1.1, wm, skip=((0, 0, -1), (0, -1, 0)))
            if k == st - 1:                                       # nothing goes up from here: a rail where the next flight would begin
                box(body, xs0 + 0.12, xs0 + 1.29, yc - 0.06, yc, zf, zf + 1.05, "IW_Bldg_SteelDark", skip=((0, 0, -1),))
        else:
            box(body, xs0, W / 2, -D / 2, -D / 2 + 0.12, zf, zf + 0.5, wm, skip=((0, 0, -1),))
    # steel stair (W§4 E), two flights per storey with a landing
    sd = 4.4
    for k in range(st - 1):
        za = base + k * sh; zm = za + sh / 2; zb = za + sh
        ya, yl = -D / 2 + 1.3, -D / 2 + sd - 1.0
        obox(body, (xs0 + 0.1, ya, za - 0.15), (1.15, 0, 0), (0, yl - ya, zm - za), (0, 0, 0.15), "IW_Bldg_SteelDark")
        obox(body, (xs0 + 1.35, yl, zm - 0.15), (1.15, 0, 0), (0, ya - yl, zb - zm), (0, 0, 0.15), "IW_Bldg_SteelDark")
        box(body, xs0, xs1, yl, -D / 2 + sd, zm - 0.15, zm, "IW_Bldg_SteelDark", skip=())
        pts = [(xs0, ya, za), (xs0, yl, zm), (xs0, yl, zm + 1.0), (xs0, ya, za + 1.0)]
        L = yl - ya
        body.poly_n(pts, (-1, 0, 0), "IW_Bldg_Rail", [(0, 0), (L, 0), (L, 1), (0, 1)])
        box(body, xs0, xs1, -D / 2 + sd - 0.06, -D / 2 + sd, zm, zm + 1.0, "IW_Bldg_SteelDark", skip=((0, 0, -1),))
        body.poly_n(pts, (1, 0, 0), "IW_Bldg_Rail", [(0, 0), (L, 0), (L, 1), (0, 1)])                                   # the rail as one sees it from the stairs
        box(body, xs0, xs0 + 0.04, yl, -D / 2 + sd - 0.06, zm, zm + 1.0, "IW_Bldg_SteelDark", skip=((0, 0, -1), (0, 1, 0)))   # the landing's open side
    for (px, py) in ((xs0, -D / 2), (xs0, -D / 2 + sd - 0.12), (xs1 - 0.12, -D / 2 + sd - 0.12)):   # r3: 5 mm proud of the slab edges
        box(body, px - 0.005, px + 0.125, py - 0.005, py + 0.125, 0, H - par + 0.3, "IW_Bldg_SteelDark")
    side_windows(body, Fr, fl, sh, rng, density=0.4)
    rot = 0.0 if corridor_front else math.pi
    opened = False
    if cafe and not corridor_front and st > 1:   # ST-9: the café front lies in the turned body's balcony wall (same a, same plane)
        ca0, ca1, ch = 0.2, 0.2 + (W - 2.6) - 0.4, fl[1] - 0.6
        cn = max(1, int(math.ceil((ca1 - ca0) / 2.0)))
        opened = room_cut(body, Fb, ca0, ca1, ch, (ca0 + (ca1 - ca0) / cn, ca0 + 2 * (ca1 - ca0) / cn))
    flush_walls()
    if det_saved is not None:
        det_saved.append(CTX.det, rot=rot)
        CTX.det = det_saved
    if rims_saved is not None:
        rims_saved.take(CTX.rims, rot)
        CTX.rims = rims_saved
    mb.append(body, rot=rot)
    if CTX.fill is not None:
        CTX.fill["extra_rot"] = 0.0
    # street-side extras in the final frame
    Ffront = Fa((-W / 2, -D / 2 + (0 if corridor_front else 1.0), 0), (1, 0, 0), (0, -1, 0), W)
    sb = SIGNS["by_building"].get(b["id"], {})
    if cafe and not corridor_front:
        x0 = -W / 2 + 2.6 if corridor_front else -W / 2
        a0 = x0 + W / 2 + 0.2; a1 = a0 + (W - 2.6) - 0.4
        shopfront(mb, Ffront, a0, a1, fl[1] - 0.6 if st > 1 else 3.0, lit=True, rng=rng, door_at=1, floor=base,
                  opened=opened)
        if "band" in sb:
            sign_band(mb, Ffront, a0 + 0.5, a1 - 0.5, fl[1] - 0.72, fl[1] - 0.18, sb["band"], True, d_out=0.12, d0=0.9, rim="IW_Bldg_FasciaBrown", sheets=False)      # one long board, one name
            # FR-716: the shop front goes on over the slab edge as brown sheet metal: the bare pale edge under the LED lamp was a blue band over the warm sign
            fbox(mb, Ffront, 0.0, W - 2.6, fl[1] - 0.215, fl[1] + 0.066, 1.0, 1.012, "IW_Bldg_FasciaBrown", skip_back=False)
    if "apt" in sb:
        yd = float(b.get("yard_depth", 0) or 0)
        ax = -W / 2 + (1.3 if corridor_front else W - 1.3)
        if yd >= 0.6:
            box(mb, ax - 0.9, ax + 0.9, -D / 2 - 0.42, -D / 2 - 0.22, 0, 1.3, "IW_Bldg_Concrete")
            sign_quad(mb, (ax, -D / 2 - 0.425, 0.95), (0, -1, 0), 1.5, 0.37, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])
        else:
            sign_quad(mb, (ax, -D / 2 - 0.02, 2.5), (0, -1, 0), 1.5, 0.37, "IW_Bldg_SignBand", SIGNS["band"][sb["apt"]])
    if b.get("scaffolding"):
        scaffolding(mb, W, D, H, rng)


def build_office(mb, b, rng):
    """W§4 F: small office / clinic / builder: mosaic or brick-tile cladding, ribbon windows, pilotis parking.
    b_p2_clinic (W§3.3): red-brick-tile ground floor, white curved upper floor, red medical sign with a white cross."""
    W, D = b["size"]; wm = wall_mat_of(b)
    H = float(b["height"]); st = int(b["storeys"])
    clinic = b["id"] == "b_p2_clinic"
    pil = b.get("ground") == "pilotis"
    gh = 3.0
    base = 0.1
    par = 0.6
    fl, sh, z_top = storey_plan(b, base, ground_h=gh, parapet=par)
    up_mat = "IW_Bldg_WhitePanel" if clinic else wm
    gmat = "IW_Bldg_BrickRed" if clinic else wm
    sb = SIGNS["by_building"].get(b["id"], {})
    # upper volume footprint (clinic: rounded front corner at +x, -y, toward the origin)
    if clinic:
        r = 3.2
        cx, cy = W / 2 - r, -D / 2 + r
        up = [(-W / 2, -D / 2), (cx, -D / 2)]
        for i in range(1, 8):
            ang = -math.pi / 2 + i * (math.pi / 2) / 8
            up.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        up += [(W / 2, cy), (W / 2, D / 2), (-W / 2, D / 2)]
    else:
        up = rect(W, D)
    zg = base + gh
    if pil:
        walls(mb, up, zg, H, up_mat)
        mb.poly([(p[0], p[1], zg) for p in up][::-1], "IW_Bldg_Concrete")
        # enclosed ground part
        if clinic:
            encl = rect(W / 2 + 0.5, D, -W / 2, -D / 2)
            back = rect(W / 2 - 0.5, 4.0, 0.5, D / 2 - 4.0)
            for e in (encl, back):
                walls(mb, e, 0, zg, gmat)
            box(mb, 0.5, W / 2 - 0.005, -D / 2 + 0.005, D / 2 - 4.0, 0, 0.02, "IW_Bldg_PilotisFloor", skip=((0, 0, -1),))   # r3: 5 mm
                                                                                               # inside the column faces
            Fe = Fa((-W / 2, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2 + 0.5)
            shopfront(mb, Fe, 1.0, W / 2 - 0.8, 2.6, lit=True, rng=rng, door_at=1, floor=0.05)
            cols = [(W / 2 - 0.25, -D / 2 + 0.25), (W / 2 - 0.25, 0.0), (W / 2 - 0.25, D / 2 - 4.25), (0.75, -D / 2 + 0.25)]   # r3:
            # the back column ends at the back block instead of standing 5 cm into its wall face
        else:
            encl = rect(W, D / 2, -W / 2, 0.0)
            walls(mb, encl, 0, zg, gmat)
            box(mb, -W / 2 + 0.005, W / 2 - 0.005, -D / 2 + 0.005, 0.0, 0, 0.02, "IW_Bldg_ConcretePad", skip=((0, 0, -1),))   # r3
            Fe = Fa((-W / 2, 0.0, 0), (1, 0, 0), (0, -1, 0), W)
            shopfront(mb, Fe, W * 0.55, W - 0.6, 2.6, lit=rng.random() < 0.6, rng=rng, door_at=0, floor=0.05, office=True)
            cols = [(-W / 2 + 0.25, -D / 2 + 0.25), (W / 2 - 0.25, -D / 2 + 0.25)]
            if W > 9:
                cols.append((0.0, -D / 2 + 0.25))
        for (px, py) in cols:
            box(mb, px - 0.25, px + 0.25, py - 0.25, py + 0.25, 0, zg, "IW_Bldg_Concrete" if not clinic else "IW_Bldg_BrickRed")
    else:
        walls(mb, up, 0, H, wm)
        box(mb, -W / 2 - 0.01, W / 2 + 0.01, -D / 2 - 0.01, D / 2 + 0.01, 0, base, "IW_Bldg_Base")   # r3: plinth 10 mm proud
    if clinic:
        # floor plate UVs: map the PilotisFloor face to 5 m per texture
        for fi in range(len(mb.F) - 1, -1, -1):
            if mb.mats[mb.MI[fi]] == "IW_Bldg_PilotisFloor":
                mb.UV[fi] = [((mb.V[v][0] - 0.5) / (W / 2 - 0.5), (mb.V[v][1] + D / 2) / 5.0) for v in mb.F[fi]]
    roof_flat(mb, up, H, par)
    if rng.random() < 0.6:  # rooftop water tank / plant box
        box(mb, -W / 4, -W / 4 + 1.6, D / 4, D / 4 + 1.2, H - par, H + 0.8, "IW_Bldg_SteelGrey")
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    # ribbon windows on upper floors
    r_end = W - (3.4 if clinic else 0.0)
    for k in range(1, len(fl)):
        zf = fl[k]
        for a in slots(r_end, 0.9, 2.2):
            window(mb, F, a, zf + 0.85, 1.8, 1.35, rng, office=True)
    if clinic:
        Fr = Fa((W / 2, -D / 2 + 3.2, 0), (0, 1, 0), (1, 0, 0), D - 3.2)
        for k in range(1, len(fl)):
            for a in slots(Fr.L, 0.9, 2.2):
                window(mb, Fr, a, fl[k] + 0.85, 1.8, 1.35, rng, office=True)
        sign_band(mb, F, 0.8, 7.8, H - 1.45, H - 0.3, "clinic", True)
        # red cross box on the rounded corner roof edge
        fbox(mb, Fs[3], 0.6, 2.4, H - 0.2, H + 1.6, 0.0, 0.3, "IW_Bldg_SteelGrey", skip_back=False)
        sign_blade(mb, F, 0.15, zg + 0.2, zg + 3.0, "clinic_v", True)
        Fl = Fs[3]
        for k in range(1, len(fl)):
            for a in slots(Fl.L, 1.5, 3.0):
                window(mb, Fl, a, fl[k] + 0.85, 1.6, 1.3, rng, office=True, cheap=True)
    else:
        if not pil:
            Fg = F
            ad = W * 0.25
            shopfront(mb, Fg, 0.4, W * 0.5, 2.7, lit=rng.random() < 0.5, rng=rng, door_at=0, floor=base, office=True)
            for a in slots(W, W * 0.5 + 0.8, 2.2):
                if a > W * 0.55:
                    window(mb, Fg, a, 0.95, 1.6, 1.2, rng, office=True)
        if "band" in sb:
            sign_band(mb, F, 0.3, W - 0.3, zg + 0.05, zg + 0.7, sb["band"], rng.random() < 0.6)
        if "raised" in sb:   # builder's old raised characters on the mosaic facade (W§3.4)
            text_board(mb, F, W * 0.15, W * 0.85, H - 1.55, H - 0.75, 0.03, sb["raised"], "IW_Bldg_SignBand")
        for F2 in Fs[1:]:
            side_windows(mb, F2, fl[1:], sh, rng, density=0.5, office=True)
    rainpipe(mb, F, 0.1, H)
    back_fill(mb, b, Fs[2], base, fl, "office", door_p=0.9)   # U2: back door, small windows, AC bank
    for F2 in (Fs[1], Fs[3]):
        side_fill(mb, F2, base, "office")
    flat_rainpipe(mb, Fs[2], H)
