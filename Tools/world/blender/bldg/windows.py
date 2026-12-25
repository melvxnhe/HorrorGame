"""windows.py - windows: sash, frame, glass (dark or lit), rain shutters and their boxes, grilles, bamboo blinds, and the light of a lit window on the wall
round it (the geometry of that is window_rims.py). Contracts: Design/AssetQuality/buildings/MODULES.md."""
import os

import window_rims

from .core import CTX, FILL, M, MATERIALS, REPO, STATS, T, V, Z, bevel_slab, dmb, fbox, fill_on, frect, mul, pole_pieces, rect_uv, slots
from .walls import cut

# windows (W§8 evening = many lit windows, night = "a few lit windows"; review 2026-12-09): of the core windows ~15 % are lit in
# both scenes (LitWarm / LitCool), ~13 % only in the evening (LitWarmEve / LitCoolEve, whose registry entries <name>_Night are dark
# glass: IwNightEmissives swaps <name> -> <name>_Night in the night scene) and ~6 % only at night (LitNight, night_only_emission):
# evening ~28 %, night ~22 %. LI-13 (graphics loop r1): 9 % in both, 20 % only in the evening, 5 % only at night: evening ~29 %, night ~14 %.
M("IW_Window_Dark", (1, 1, 1), T("WinDark"), None, 0.88, note="unlit aluminium sash glass, 2x2 variant atlas")
WARM_WHITE = (0.95, 0.90, 0.80)      # LI-13: colour and brightness of each room are in the emission atlas (textures: WIN_LIT_TINT)
M("IW_Window_LitWarm", (1, 1, 1), T("WinLit"), None, 0.7, emission=WARM_WHITE, emissionTex=T("WinLit", "Emission"),
  note="warm lit window, evening and night (W§8)")
M("IW_Window_LitCool", (0.86, 0.92, 1.0), T("WinLit"), None, 0.7, emission=(0.72, 0.80, 0.88), emissionTex=T("WinLit", "Emission"),
  note="fluorescent-lit office / stair window, evening and night")
M("IW_Window_LitNight", (1, 1, 1), T("WinLit"), None, 0.7, emission=(0.92, 0.85, 0.72), emissionTex=T("WinLit", "Emission"),
  night=True, note="windows that light only in the night scene")
M("IW_Window_LitWarmEve", (1, 1, 1), T("WinLit"), None, 0.7, emission=WARM_WHITE, emissionTex=T("WinLit", "Emission"),
  note="warm lit window in the evening only; its _Night entry is dark glass (people go to bed)")
M("IW_Window_LitWarmEve_Night", (1, 1, 1), T("WinDark"), None, 0.88, note="night state of IW_Window_LitWarmEve: unlit (same UVs)")
M("IW_Window_LitCoolEve", (0.86, 0.92, 1.0), T("WinLit"), None, 0.7, emission=(0.72, 0.80, 0.88), emissionTex=T("WinLit", "Emission"),
  note="fluorescent-lit window in the evening only (offices close)")
M("IW_Window_LitCoolEve_Night", (1, 1, 1), T("WinDark"), None, 0.88, note="night state of IW_Window_LitCoolEve: unlit")
# shutters, grilles, blinds
M("IW_Bldg_Amado", (0.82, 0.82, 0.80), T("Amado"), T("Amado", "Normal"), 0.3, 0.3, note="closed rain shutters")
M("IW_Bldg_AmadoBrown", (0.60, 0.50, 0.42), T("Amado"), T("Amado", "Normal"), 0.3, 0.3)
M("IW_Bldg_Grille", (0.9, 0.9, 0.9), T("Grille"), None, 0.4, 0.5, cutout=True)
M("IW_Bldg_Sudare", (1, 1, 1), T("Sudare"), None, 0.1, tiling=(1, 1), note="sudare bamboo blind, UV in metres (1 m per tile)")


def wuv(row, col):
    """U2: UV rect of cell (row, col) of the 4 x 4 window atlases (WinDark / WinLit, 512 px cells): row 0 plain glass / room,
    1 lace and curtains, 2 blinds / screens / shoji, 3 small frosted. The row is the U1 2 x 2 variant (same rng draw)."""
    u0, v1 = col * 0.25, 1.0 - row * 0.25
    return (u0 + 0.002, v1 - 0.25 + 0.002, u0 + 0.248, v1 - 0.002)


def glass_for(rng, small=False, office=False):
    STATS["windows"] += 1
    r = rng.random()
    k = 3 if small else None

    lit = r < 0.34

    def cell():   # row from rng as before U2 (keeps the sequence), column from the U2 generator
        row = k if k is not None else rng.randrange(3)
        col = V().randrange(4) if CTX.fill is not None else 0
        if row < 2 and lit and CTX.win_z is not None and CTX.win_z < 2.6:
            col //= 2             # LI-13: on the ground floor the two dim cells of the row (curtains, one lamp)
        return wuv(row, col)
    if r < 0.09:              # lit evening and night (LI-13: it was 0.15)
        STATS["lit"] += 1
        return ("IW_Window_LitCool" if office else "IW_Window_LitWarm"), cell()
    if r < 0.29:              # lit in the evening only (night: dark glass via <name>_Night)
        STATS["lit_evening_only"] += 1
        return ("IW_Window_LitCoolEve" if office else "IW_Window_LitWarmEve"), cell()
    if r < 0.34:              # lit at night only
        STATS["lit_night"] += 1
        return "IW_Window_LitNight", cell()
    # U2 round 2 (review buildings S2): back-land houses keep more rooms lit at night (the back yards were pitch black); drawn
    # from the U2 generator, so the rng sequence and every non-back-land building stay as they were
    if CTX.fill is not None and CTX.fill.get("night_extra", 0.0) > 0.0 and V().random() < CTX.fill["night_extra"]:
        STATS["lit_night"] += 1
        STATS["lit_night_backland"] = STATS.get("lit_night_backland", 0) + 1
        return "IW_Window_LitNight", cell()
    return "IW_Window_Dark", cell()


def in_sash(q):
    """The two panes of a window picture without the sash drawn round them. That sash is pale aluminium: right in a pale frame, but in a dark steel
    frame it stood as a second, bright frame inside the black one (gr_shrine_steps, FR-712)."""
    u, v = (q[2] - q[0]) / 512.0, (q[3] - q[1]) / 512.0          # pixels of a cell: sash 4..19, 244..273, 492..507
    v0, v1 = q[1] + 23 * v, q[3] - 23 * v
    return (q[0] + 23 * u, v0, q[0] + 240 * u, v1), (q[0] + 277 * u, v0, q[0] + 489 * u, v1)


def window(mb, F, a, z, w, h, rng, small=False, office=False, amado=None, grille=False, frame="IW_Bldg_AluFrame",
           cheap=False, glass=None, closed_p=0.3, kind=None, era=None, hisashi=None, screen=None):
    """Aluminium sash window (R§2.1). U1: set in an opening cut into the wall; frame face 20 mm proud, frame depth 90 mm, two
    sliding panes stepped back 45 / 75 mm behind the frame face with a meeting-stile pair, sill flashing 25 mm proud;
    roll-shutter box 0.22 x 0.22 with guide rails; grille as real bars 85 mm off the wall. `cheap` keeps the old flat build."""
    fw, fo = 0.05, 0.05
    a0, a1, z0, z1 = a - w / 2 - fw, a + w / 2 + fw, z - fw, z + h + fw
    ia0, ia1, iz0, iz1 = a - w / 2, a + w / 2, z, z + h
    if glass is None:
        CTX.win_z = z
        g, q = glass_for(rng, small, office)
        CTX.win_z = None
        if amado and g == "IW_Window_Dark" and rng.random() < closed_p:
            g, q = amado, (0, 0, 1, 1); STATS["amado_closed"] += 1
    else:
        g, q = glass
    dm = dmb(mb); zt = z1
    if cheap:
        frect(mb, F, a0, a1, z0, iz0, 0.02, frame); frect(mb, F, a0, a1, iz1, z1, 0.02, frame)
        frect(mb, F, a0, ia0, iz0, iz1, 0.02, frame); frect(mb, F, ia1, a1, iz0, iz1, 0.02, frame)
        frect(mb, F, ia0, ia1, iz0, iz1, 0.012, g, rect_uv(q))
    else:
        fwj, fws = 0.035, 0.045            # jamb / head and sill face widths (R§2.1: 25-35, 40 mm)
        ia0, ia1, iz0, iz1 = a0 + fwj, a1 - fwj, z0 + fws, z1 - fwj
        ofs = 0.0 if cut(mb, F, a0, a1, z0, z1) else 0.075
        pr = 0.02 + ofs                    # frame face
        bk = -0.09 + ofs                   # frame back (inside the wall opening)
        for (b0, b1, c0, c1) in ((a0, a1, z0, iz0), (a0, a1, iz1, z1), (a0, ia0, iz0, iz1), (ia1, a1, iz0, iz1)):
            fbox(dm, F, b0, b1, c0, c1, bk, pr, frame)
        p_out, p_in = pr - 0.045, pr - 0.075
        full = q                           # what the light on the wall round the window is measured from
        if frame == "IW_Bldg_SteelDark" and g.startswith("IW_Window") and (ia1 - ia0) < 0.7:
            q = in_sash(q)[0]
        if g in ("IW_Bldg_Amado", "IW_Bldg_AmadoBrown") or (ia1 - ia0) < 0.7:
            frect(mb, F, ia0, ia1, iz0, iz1, p_out if g.startswith("IW_Window") else pr - 0.03, g, rect_uv(q))
        else:
            mid = (ia0 + ia1) / 2
            um = (q[0] + q[2]) / 2
            uo = (q[2] - q[0]) * 0.02
            left, right = in_sash(q) if frame == "IW_Bldg_SteelDark" and g.startswith("IW_Window") else ((q[0], q[1], um + uo, q[3]), (um - uo, q[1], q[2], q[3]))
            frect(mb, F, ia0, mid + 0.02, iz0, iz1, p_out, g, rect_uv(left))
            frect(mb, F, mid - 0.02, ia1, iz0, iz1, p_in, g, rect_uv(right))
            fbox(dm, F, mid - 0.004, mid + 0.03, iz0, iz1, p_out - 0.012, p_out + 0.012, frame, skip_back=False)
            fbox(dm, F, mid - 0.03, mid + 0.004, iz0, iz1, p_in - 0.012, p_in + 0.012, frame, skip_back=False)
            for zz in (iz0, iz1 - 0.03):   # sash rails of the two panes (r3: ends 4 mm inside the meeting stiles)
                fbox(dm, F, ia0, mid + 0.026, zz, zz + 0.03, p_out - 0.012, p_out + 0.006, frame, skip_back=False)
                fbox(dm, F, mid - 0.026, ia1, zz, zz + 0.03, p_in - 0.012, p_in + 0.006, frame, skip_back=False)
        # sill flashing (mizukiri) 25 mm beyond the frame face, bevelled front edge
        bevel_slab(dm, F, a0 - 0.02, a1 + 0.02, z0 - 0.018, z0 + 0.004, 0.0, pr + 0.025, frame, bev=0.006)
    if amado:
        boxmat = "IW_Bldg_SteelBrown" if amado == "IW_Bldg_AmadoBrown" else "IW_Bldg_SteelGrey"
        side = 0.12 if rng.random() < 0.5 else -0.12   # noqa: F841  (kept: the rng sequence of the layout choices)
        if cheap:
            fbox(mb, F, a0 - 0.05, a1 + 0.05, z1, z1 + 0.2, 0, 0.18, boxmat)
        else:   # roll-shutter box (R§2.1: 0.20-0.26 high x 0.20-0.25 deep, frame + 50 mm) and guide rails on both jambs
            # U1 round 2 (review U1-1 Buildings 3): box and rails are cut back around a layout pole standing in front of the wall
            for b0, b1, dd in pole_pieces(F, a0 - 0.03, a1 + 0.03, z1 + 0.12, 0.22):
                bevel_slab(dm, F, b0, b1, z1 + 0.005, z1 + 0.235, 0.0, dd, boxmat, bev=min(0.02, dd / 3))
                fbox(dm, F, b0 + 0.003, b1 - 0.003, z1 - 0.004, z1 + 0.006, 0.02, max(0.025, dd - 0.015), "IW_Bldg_SteelDark",
                     skip_back=False)   # r3: ends 3 mm inside the box caps
            for r0 in (a0 - 0.045, a1):
                if pole_pieces(F, r0, r0 + 0.045, (z0 + z1) / 2, 0.075) == [(r0, r0 + 0.045, 0.075)]:
                    fbox(dm, F, r0, r0 + 0.045, z0 - 0.024, z1 + 0.005, 0.0, 0.075, boxmat, extra_skip=[Z])   # r3: below the sill
    if grille:
        if cheap:
            frect(mb, F, a0, a1, z0, z1, 0.10, "IW_Bldg_Grille", [(0, 0), (1, 0), (1, 1), (0, 1)])
        else:
            grille_bars(dm, F, a0 - 0.02, a1 + 0.02, z0 - 0.01, z1 + 0.02, 0.085)
    if fill_on() and not cheap and not small and not office and not g.startswith("IW_Bldg_Amado"):   # U2: summer sudare
        zt = min(zt, window_sudare(dm, F, a0, a1, z0, z1, bool(amado), h) or zt)
    rim(mb, F, (a0, a1, z0, zt), g, q if cheap else full, frame=None if cheap else (ia0, ia1, iz0, min(iz1, zt), p_out + 0.006, pr, MATERIALS[frame]["color"][:3]))
    return g


def rim(mb, F, rect, g, q, picture="WinLit", frame=None):
    """Light of a lit opening on the wall round it (window_rims.py); rect = the part that is not behind a blind, q = its cell in the emission atlas."""
    if CTX.rims is not None and g in window_rims.WHEN:
        CTX.rims.note(mb, F, rect, g, *window_rims.cell_light(os.path.join(REPO, T(picture, "Emission")), q, MATERIALS[g]["emission"]), frame=frame)


def grille_bars(mb, F, a0, a1, z0, z1, d, mat="IW_Bldg_AluFrame"):
    """Window grille (men-goshi, R§2.1): frame 30 mm, vertical bars 16 mm at 105 mm pitch, 75-100 mm off the wall on brackets."""
    t = 0.03
    fbox(mb, F, a0, a1, z0, z0 + t, d - 0.02, d, mat, skip_back=False)
    fbox(mb, F, a0, a1, z1 - t, z1, d - 0.02, d, mat, skip_back=False)
    fbox(mb, F, a0, a0 + t, z0 + t, z1 - t, d - 0.02, d, mat, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    fbox(mb, F, a1 - t, a1, z0 + t, z1 - t, d - 0.02, d, mat, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    for aa in slots(a1 - a0 - 2 * t, 0.02, 0.105):
        x = a0 + t + aa
        fbox(mb, F, x - 0.008, x + 0.008, z0 + t, z1 - t, d - 0.017, d - 0.003, mat, skip_back=False, extra_skip=[Z, (0, 0, -1)])
    for aa in (a0 + 0.01, a1 - 0.03):
        for zz in (z0 + 0.06, z1 - 0.09):
            fbox(mb, F, aa, aa + 0.02, zz, zz + 0.03, 0.0, d - 0.02, mat)


def sudare(dm, F, a0, a1, ztop, zbot, d):
    """Sudare bamboo blind hung outside a window: blind 8 mm thick (both faces), top and bottom battens, two hanging cords, hooks."""
    FILL["sudare"] += 1
    uv = [(a0, zbot), (a1, zbot), (a1, ztop), (a0, ztop)]
    q = [F.P(a0, zbot, d), F.P(a1, zbot, d), F.P(a1, ztop, d), F.P(a0, ztop, d)]
    dm.poly_n(q, F.n, "IW_Bldg_Sudare", uv)
    dm.poly_n([F.P(a0, zbot, d - 0.008), F.P(a1, zbot, d - 0.008), F.P(a1, ztop, d - 0.008), F.P(a0, ztop, d - 0.008)],
              mul(F.n, -1), "IW_Bldg_Sudare", [(1 - u, vv) for u, vv in uv])
    fbox(dm, F, a0 - 0.015, a1 + 0.015, ztop - 0.03, ztop + 0.004, d - 0.022, d + 0.012, "IW_Bldg_Pallet", skip_back=False)
    fbox(dm, F, a0 - 0.01, a1 + 0.01, zbot - 0.012, zbot + 0.012, d - 0.02, d + 0.01, "IW_Bldg_Pallet", skip_back=False)
    for aa in (a0 + 0.12, a1 - 0.12):
        fbox(dm, F, aa - 0.006, aa + 0.006, ztop + 0.004, ztop + 0.10, d - 0.009, d + 0.003, "IW_Bldg_SteelDark", skip_back=False)
        fbox(dm, F, aa - 0.01, aa + 0.01, ztop + 0.10, ztop + 0.12, 0.0, d + 0.003, "IW_Bldg_SteelDark")   # hook in the wall


def window_sudare(dm, F, a0, a1, z0, z1, has_box, h):
    """Maybe hang a sudare over a just-built window (frame a0..a1, z0..z1), per the builder's SUDARE_P (mid-August). Returns the height of its lower
    edge."""
    p = (CTX.fill or {}).get("sudare_p", 0.0)
    if p <= 0 or a1 - a0 < 0.8:
        return None
    v = V()
    if v.random() >= p:
        return None
    d = 0.27 if has_box else 0.13
    ztop = z1 + (0.30 if has_box else 0.10)
    drop = (z1 - z0) * (0.55 + 0.4 * v.random()) + (0.30 if has_box else 0.10)
    zb = max(z0 + 0.15, ztop - drop)
    sudare(dm, F, a0 - 0.06, a1 + 0.06, ztop, zb, d)
    return zb
