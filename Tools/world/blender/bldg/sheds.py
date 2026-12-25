"""sheds.py - back-land workshops, stores and garages (type J) with their clutter. Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from .core import CTX, FILL, M, V, Z, add, box, dmb, Fa, fbox, frect, mul, norm, obox, pipe4, rect, rect_facades, sub, tube
from .walls import corner_finish, cut, free_spot, holes_on, wall_mat_of, walls
from .windows import window
from entrances import door
from .roofs import add_roof, rainpipe, roof_flat, roof_pitched
from .fittings import lamp_box, vent_hood
from .shops import shutter

M("IW_Bldg_Plywood", (0.66, 0.55, 0.40), None, None, 0.15, 0.0, note="U2 r2: open-front workshop inside walls")
M("IW_Bldg_DrumBlue", (0.36, 0.48, 0.62), None, None, 0.35, 0.3, note="steel drum / clutter of the back-land workshops")
M("IW_Bldg_Crate", (0.80, 0.62, 0.30), None, None, 0.2, note="plastic crates (yellow-orange)")
M("IW_Bldg_Pallet", (0.66, 0.56, 0.42), None, None, 0.05, note="wooden pallets, ladders")


def clutter(dm, F, a, v):
    """Back-land workshop clutter along a wall: steel drum, crate stack, pallets leaning on the wall, a ladder, gas bottle."""
    k = v.random()
    FILL["clutter"] += 1
    if k < 0.25:     # 200 l steel drum (d 0.58, h 0.88)
        c = F.P(a, 0.0, 0.34)
        ring = [(c[0] + 0.29 * math.cos(2 * math.pi * i / 10), c[1] + 0.29 * math.sin(2 * math.pi * i / 10)) for i in range(10)]
        for i in range(10):
            j = (i + 1) % 10
            dm.poly_n([(ring[i][0], ring[i][1], 0.0), (ring[j][0], ring[j][1], 0.0), (ring[j][0], ring[j][1], 0.88), (ring[i][0], ring[i][1], 0.88)],
                      norm((math.cos(2 * math.pi * (i + 0.5) / 10), math.sin(2 * math.pi * (i + 0.5) / 10), 0.0)), "IW_Bldg_DrumBlue")
        dm.poly_n([(p[0], p[1], 0.88) for p in ring], Z, "IW_Bldg_DrumBlue")
        return 0.7
    if k < 0.5:      # crate stack 0.45 x 0.35 x 0.3 each
        n = 2 + int(v.random() * 3)
        for i in range(n):
            o = 0.02 * (i % 2)
            fbox(dm, F, a - 0.225 + o, a + 0.225 + o, i * 0.3 + 0.002 * i, (i + 1) * 0.3, 0.03, 0.38, "IW_Bldg_Crate")
        return 0.6
    if k < 0.7:      # pallets leaning on the wall (1.1 x 1.1, 0.14 thick), slightly tilted
        for i in range(2 + int(v.random() * 2)):
            d0 = 0.05 + i * 0.15
            obox(dm, F.P(a - 0.55, 0.0, d0 + 0.28), mul(F.r, 1.1), sub(F.P(0, 1.08, d0), F.P(0, 0.0, d0 + 0.28)), mul(F.n, 0.12), "IW_Bldg_Pallet")
        return 1.3
    if k < 0.85:     # aluminium ladder leaning on the wall
        h = 2.6
        for x in (a - 0.21, a + 0.21):
            pipe4(dm, F.P(x, 0.0, 0.55), F.P(x, h, 0.05), 0.04, "IW_Bldg_AluFrame")
        for i in range(1, 8):
            t = i / 8.5
            pipe4(dm, F.P(a - 0.2, h * t, 0.55 - 0.5 * t), F.P(a + 0.2, h * t, 0.55 - 0.5 * t), 0.025, "IW_Bldg_AluFrame")
        return 0.6
    # gas bottles (LPG 50 kg: d 0.37, h 1.3) chained to the wall
    for dx in (-0.22, 0.22):
        c = F.P(a + dx, 0.0, 0.24)
        tube(dm, [c, add(c, (0, 0, 1.2))], 0.185, "IW_Bldg_PotWhite", sides=8, caps=True)
        tube(dm, [add(c, (0, 0, 1.2)), add(c, (0, 0, 1.32))], 0.06, "IW_Bldg_SteelGrey", sides=6, caps=True)
    fbox(dm, F, a - 0.45, a + 0.45, 0.9, 0.92, 0.0, 0.44, "IW_Bldg_SteelDark", skip_back=False)
    return 0.9


def slide_door(mb, F, a0, a1, h, mat):
    """Steel sliding door (引き戸) of a storage shed: two leaves on a top rail box, closed, slightly staggered, handles, floor rail."""
    dm = dmb(mb)
    cut(mb, F, a0, a1, 0.0, h)
    am = (a0 + a1) / 2
    frect(mb, F, a0, a1, 0.0, h, -0.06, "IW_Bldg_SteelDark")                       # dark gap seen past the leaves' edges
    fbox(mb, F, a0 - 0.02, am + 0.03, 0.01, h - 0.02, 0.02, 0.06, mat, skip_back=False)
    fbox(mb, F, am - 0.03, a1 + 0.02, 0.01, h - 0.02, 0.075, 0.115, mat, skip_back=False)
    fbox(dm, F, a0 - 0.1, a1 + 0.1, h - 0.02, h + 0.16, 0.0, 0.14, "IW_Bldg_SteelGrey")   # rail box
    fbox(dm, F, a0 - 0.1, a1 + 0.1, 0.0, 0.015, 0.0, 0.13, "IW_Bldg_SteelGrey", skip_back=False)
    for aa, dd in ((am - 0.12, 0.06), (am + 0.12, 0.115)):
        fbox(dm, F, aa - 0.015, aa + 0.015, 0.9, 1.2, dd, dd + 0.03, "IW_Bldg_SteelGrey", skip_back=False)


J_WALLS = [("IW_Bldg_SidingMetal", 0.26), ("IW_Bldg_SidingCream", 0.16), ("IW_Bldg_SidingBlue", 0.11), ("IW_Bldg_SidingGreen", 0.09),
           ("IW_Bldg_MortarBeige", 0.10), ("IW_Bldg_MortarGrey", 0.10), ("IW_Bldg_WhitePanel", 0.10), (None, 0.08)]   # None: layout wall
J_ROOFS = [("IW_Roof_Galvalume", 0.5), ("IW_Roof_MetalRed", 0.2), ("IW_Roof_MetalBlue", 0.15), ("IW_Roof_MetalDark", 0.15)]
# U2 round 2 (review buildings S1): four J forms, picked by the U2 generator (id:variant), so the layout does not change:
# store = shed roof + shutter / sliding door; open = open-front 作業場 (gable or shed) with a lean-to canopy, timber rack, bench and
# stuff inside; prefab = プレハブ store, flat roof, aluminium door and sash windows on the front; garage = low gable, wide shutter.
J_FORMS = [("store", 0.30), ("open", 0.28), ("prefab", 0.20), ("garage", 0.22)]


def _pick(v, table):
    r = v.random() * sum(w for _, w in table)
    for k, w in table:
        r -= w
        if r <= 0:
            return k
    return table[-1][0]


def front_canopy(mb, F, a0, a1, z, depth, mat):
    """Lean-to canopy (庇 / 下屋) over a J front opening: galvalume slab sloping out 6 %, fascia, two steel brackets back to the wall."""
    dm = dmb(mb)
    fbox(mb, F, a0, a1, z, z + 0.07, 0.0, depth, mat)
    fbox(dm, F, a0, a1, z - 0.12, z - 0.002, depth - 0.04, depth, "IW_Bldg_SteelGrey", skip_back=False)
    for a in (a0 + 0.15, a1 - 0.15):
        pipe4(dm, F.P(a, z - 0.75, 0.02), F.P(a, z - 0.03, depth - 0.1), 0.045, "IW_Bldg_SteelGrey")
        fbox(dm, F, a - 0.03, a + 0.03, z - 0.04, z - 0.002, 0.0, depth - 0.06, "IW_Bldg_SteelGrey")


def open_bay(mb, F, a0, a1, base, h, dd, v):
    """Open front of a 作業場: the wall cut from base to h; inside a closed alcove dd deep (plywood back and sides, ceiling, the
    concrete floor of the base), a timber rack on the back wall, a workbench, a drum or crates; a ceiling tube lamp (night)."""
    if not cut(mb, F, a0, a1, base, h):
        return False
    dm = dmb(mb)
    frect(mb, F, a0, a1, base, h, -dd, "IW_Bldg_Plywood")                                       # back wall (faces out)
    for a, sg in ((a0, 1), (a1, -1)):
        mb.poly_n([F.P(a, base, 0.0), F.P(a, base, -dd), F.P(a, h, -dd), F.P(a, h, 0.0)], mul(F.r, sg), "IW_Bldg_Plywood")
    mb.poly_n([F.P(a0, h, 0.0), F.P(a1, h, 0.0), F.P(a1, h, -dd), F.P(a0, h, -dd)], (0, 0, -1), "IW_Bldg_Soffit")
    fbox(dm, F, a0, a1, h - 0.12, h, -0.05, 0.0, "IW_Bldg_SteelGrey", skip_back=False)             # header beam
    Fi = Fa(F.P(a0, 0.0, -dd), F.r, F.n, a1 - a0)                                              # the back wall as a facade
    L = a1 - a0
    # timber rack: 3 uprights, 3 arms, planks on the arms
    xr0, xr1 = 0.25, min(L - 0.3, 0.25 + 2.4)
    for x in (xr0, (xr0 + xr1) / 2, xr1):
        fbox(dm, Fi, x - 0.04, x + 0.04, base, base + 2.0, 0.0, 0.08, "IW_Bldg_SteelGrey", skip_back=False)
        for z in (0.55, 1.05, 1.55):
            fbox(dm, Fi, x - 0.03, x + 0.03, base + z, base + z + 0.05, 0.08, 0.5, "IW_Bldg_SteelGrey", skip_back=False)
    for z in (0.6, 1.1, 1.6):
        for k in range(1 + int(v.random() * 3)):
            d0 = 0.1 + k * 0.12
            fbox(dm, Fi, xr0 - 0.2 + 0.1 * v.random(), xr1 + 0.2 - 0.1 * v.random(), base + z + k * 0.03, base + z + 0.03 + k * 0.03,
                 d0, d0 + 0.1, "IW_Bldg_Pallet", skip_back=False)
    # workbench at the side, with a vice block
    wb = 1.6
    if L > 2.6 and dd > 1.4:
        Fs = Fa(F.P(a1, 0.0, -dd + 0.2), mul(F.n, 1.0), mul(F.r, -1.0), dd - 0.3)                   # inner side wall at a1
        fbox(dm, Fs, 0.05, min(wb, Fs.L - 0.1), base + 0.82, base + 0.87, 0.0, 0.6, "IW_Bldg_Plywood", skip_back=False)
        for x in (0.1, min(wb, Fs.L - 0.1) - 0.1):
            fbox(dm, Fs, x - 0.03, x + 0.03, base, base + 0.82, 0.05, 0.55, "IW_Bldg_SteelGrey", skip_back=False)
        fbox(dm, Fs, 0.3, 0.5, base + 0.87, base + 1.0, 0.4, 0.55, "IW_Bldg_SteelGrey", skip_back=False)
    a = min(L - 0.5, xr1 + 0.6)
    if a < L - 0.45:
        clutter(dm, Fi, a, v)
    # ceiling tube lamp: lit at night on half of the open workshops (night_only_emission)
    gm = "IW_Bldg_PorchLamp" if v.random() < (CTX.fill or {}).get("shop_lit", 0.4) else "IW_Bldg_LampFrost"
    fbox(dm, Fi, L / 2 - 0.6, L / 2 + 0.6, h - 0.06, h - 0.02, dd * 0.45, dd * 0.45 + 0.05, gm, skip_back=False)
    return True


def build_workshop(mb, b, rng):
    """U2 type J: one-storey back-land workshop / storage building / garage (作業所・倉庫・車庫), 4-8 m x 5-10 m, 3.2-4.8 m.
    U2 round 2 (review buildings S1): one of four forms (J_FORMS), wall from J_WALLS (light / mid siding and mortar; the layout's
    wall only 8 %), roof colour from J_ROOFS, door / window / lamp / canopy / clutter positions by the U2 generator; so two J
    facing each other differ. Every choice comes from V() (seed id:variant:u2): deterministic, layout unchanged."""
    FILL["workshops"] += 1
    W, D = b["size"]
    H = float(b["height"])
    v = V()
    form = _pick(v, J_FORMS)
    FILL["j_" + form] = FILL.get("j_" + form, 0) + 1
    wm = _pick(v, J_WALLS) or wall_mat_of(b)
    if wm == "IW_Bldg_Galvalume" and v.random() < 0.5:
        wm = "IW_Bldg_SidingMetal"
    if form == "prefab":
        wm = "IW_Bldg_WhitePanel" if v.random() < 0.55 else "IW_Bldg_SidingCream"
    rmat = _pick(v, J_ROOFS)
    base = 0.08
    roof = {"store": "shed", "garage": "gable", "prefab": "flat"}.get(form) or ("gable" if v.random() < 0.5 else "shed")
    if form == "store" and v.random() < 0.25:
        roof = b.get("roof", "shed") if b.get("roof") in ("shed", "gable") else "shed"
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    if roof == "gable":
        rise = max(0.45, min(0.95, 0.12 * min(W, D)))
        z_eave = H - rise
        top = z_eave
        walls(mb, rect(W, D), base, top, wm)
        roof_pitched(mb, W, D, z_eave, H, "gable", rmat, wm, overhang=0.30, verge=0.22, t=0.08, gutter=v.random() < 0.5,
                     style="metal")
    elif roof == "flat":
        top = H - (0.15 if form == "prefab" else 0.0)
        walls(mb, rect(W, D), base, top, wm)
        roof_flat(mb, rect(W, D), H, 0.15 if form == "prefab" else 0.3)
    else:
        top = H - 0.9
        walls(mb, rect(W, D), base, top, wm)
        add_roof(mb, dict(b, roof="shed"), W, D, top, wm, v, shed_mat=rmat)
    corner_finish(mb, W, D, base, top, wm, trim_only=True)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    zt = top - 0.45
    left = v.random() < 0.5
    lamp_p = CTX.fill.get("shop_lit", 0.4) if CTX.fill else 0.4
    s0 = sw = canopy_z = None
    if form == "open":
        sw = min(W - 0.9, max(2.4, W * (0.55 + 0.3 * v.random())))
        s0 = 0.45 if left else W - 0.45 - sw
        hb = min(2.6, zt)
        if open_bay(mb, F, s0, s0 + sw, base, hb, min(D - 0.6, 2.2 + 1.2 * v.random()), v):
            if hb + 0.35 < top:
                front_canopy(mb, F, s0 - 0.2, s0 + sw + 0.2, hb + 0.18, 0.9 + 0.4 * v.random(),
                             "IW_Roof_Galvalume" if rmat == "IW_Roof_MetalDark" else rmat)
        else:
            form = "store"
    if form == "prefab":
        dw = 0.8
        ad = 0.75 if left else W - 0.75
        v.random()
        door(mb, F, ad, dw, 1.95, ("steel", "back", "flat"), z=base, canopy=False, frame="IW_Bldg_AluFrame")
        lamp_box(dmb(mb), F, ad + (0.62 if left else -0.62), min(top - 0.3, base + 2.1), lit_p=lamp_p)
        nwin = 1 if W < 4.6 else 2
        for k in range(nwin):
            aw = (ad + dw / 2 + 0.6 + 0.85 + k * 1.9) if left else (ad - dw / 2 - 0.6 - 0.85 - k * 1.9)
            if 0.9 < aw < W - 0.9:
                window(mb, F, aw, base + 0.95, 1.6, 1.0, v)
        s0, sw = (ad - 0.5, 1.0)
    elif form in ("store", "garage"):
        if form == "garage" or (b.get("ground", "garage_shutter") == "garage_shutter" and v.random() < 0.6):
            sw = (min(W - 1.0, 2.8 + 0.8 * v.random()) if form == "garage" else min(W - 1.4, 2.6 + 1.0 * v.random())) if W >= 4.2 else W - 1.0
            s0 = 0.5 if left else W - 0.5 - sw
            shutter(mb, F, s0, s0 + sw, min(2.5, zt))
        else:
            sw = min(W - 1.4, 1.8 + 0.8 * v.random())
            s0 = 0.5 if left else W - 0.5 - sw
            slide_door(mb, F, s0, s0 + sw, min(2.2, zt), wm if v.random() < 0.5 else "IW_Bldg_SteelGrey")
        if v.random() < 0.4 and min(2.5, zt) + 0.5 < top:      # lean-to canopy over the door
            canopy_z = min(2.5, zt) + 0.42
            front_canopy(mb, F, s0 - 0.35, s0 + sw + 0.35, min(2.5, zt) + 0.42, 0.7 + 0.3 * v.random(),
                         "IW_Roof_Galvalume" if rmat == "IW_Roof_MetalDark" else rmat)
    if form != "prefab":
        rest = (s0 + sw + 0.25, W - 0.2) if s0 < 1.0 else (0.2, s0 - 0.25)
        if rest[1] - rest[0] > 1.15:   # side door (or a front window) beside the opening
            ad = (rest[0] + rest[1]) / 2
            if form == "open" or v.random() < 0.7:
                v.random()
                door(mb, F, ad, 0.78, 1.9, ("steel", "steel", "back"), z=base, canopy=False, frame="IW_Bldg_SteelDark")
                lamp_box(dmb(mb), F, ad, min(top - 0.35, base + 2.05), lit_p=lamp_p)
            else:
                window(mb, F, ad, base + 1.1, min(1.2, rest[1] - rest[0] - 0.3), 0.8, v, small=True, grille=v.random() < 0.5)
                lamp_box(dmb(mb), F, ad, min(top - 0.3, base + 2.15), lit_p=lamp_p)
        elif form != "open" and canopy_z is not None:          # no side door: a downlight under the canopy
            lamp_box(dmb(mb), F, s0 + sw / 2, canopy_z, lit_p=lamp_p, down=True)
        elif form != "open" and min(2.5, zt) + 0.75 < top:   # or a lamp over the opening (clear of the shutter box)
            lamp_box(dmb(mb), F, s0 + sw / 2, min(2.5, zt) + 0.47, lit_p=lamp_p)
    # windows on the sides / back: 0-2, at varied positions
    sides = [Fs[1], Fs[3], Fs[2]]
    v.shuffle(sides)
    nw = 1 + int(v.random() * 2) if form != "open" else int(v.random() * 2)
    for Fw in sides[:nw]:
        aw = free_spot(mb, Fw, [Fw.L * f for f in (0.25 + 0.5 * v.random(), 0.5, 0.3, 0.7)], 1.1, 1.0, 2.1)
        if aw is not None:
            big = form == "prefab" or v.random() < 0.3
            window(mb, Fw, aw, 1.25 if not big else base + 0.95, (1.6 if big else (0.9 if v.random() < 0.6 else 1.2)),
                   1.0 if big else 0.6, v, small=not big, grille=(not big) and v.random() < 0.5)
    Fv = sides[1]
    av = free_spot(mb, Fv, [Fv.L * 0.7, Fv.L * 0.3], 0.3, top - 0.9, top - 0.4)
    if av is not None and form != "prefab":
        vent_hood(mb, Fv, av, top - 0.85)
    # exterior clutter along a side / the back (0.3-0.6 m deep), and on 40 % beside the front opening
    dm = dmb(mb)
    for Fc, n_max in ((sides[2], 3), (sides[0], 1 if v.random() < 0.5 else 0)):
        a = 0.6 + 0.6 * v.random()
        for _ in range(1 + int(v.random() * n_max) if n_max else 0):
            if a > Fc.L - 0.8:
                break
            hs = holes_on(mb, Fc)
            if any(h[0] < a + 0.7 and h[1] > a - 0.7 and h[2] < 2.6 for h in hs):
                a += 0.8
                continue
            a += clutter(dm, Fc, a, v) + 0.25 + 0.4 * v.random()
    if form != "prefab" and v.random() < 0.4:
        a = (s0 + sw + 0.55) if s0 + sw + 1.2 < W else (s0 - 0.55)
        if 0.45 < a < W - 0.45 and not any(h[0] < a + 0.6 and h[1] > a - 0.6 and h[2] < 2.2 for h in holes_on(mb, F)):
            clutter(dm, F, a, v)
    if roof != "shed" and v.random() < 0.5:   # (the shed roof brings its own front downpipe)
        rainpipe(mb, Fs[2] if roof == "flat" else Fs[1], 0.15, top)
