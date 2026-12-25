"""house.py - detached houses (type A) and what the other types share with them: storeys, side windows, the filling of back and side walls.
Contracts: Design/AssetQuality/buildings/MODULES.md."""
from .core import CTX, FILL, V, bevel_slab, box, dmb, fill_on, fprofile, own_rng, rect, rect_facades, slots
from .walls import TRIM_WALLS, base_vents, corner_finish, free_spot, holes_on, siding_below, spot, wall_mat_of, walls
from .windows import window
from entrances import back_door, door, entrance
from .roofs import add_roof, flat_rainpipe, roof_mat_of, solar_heater
from .balcony import balcony
from .fittings import acunit, drain_pipe, elec_meter, gas_meter, porch_lamp, tv_antenna, vent_hood, water_heater_tank
from .yard import front_yard, porch_steps_side, yard_cars

def back_fill(mb, b, F, base, fl, kind, door_p=0.85, services=True):
    """Back wall of a catalogue building (U2): what real houses / shops / offices have there, placed clear of the openings and
    of each other: back door, bath (frosted, grille) and toilet windows, kitchen window with range-hood vent and drain, vent
    hoods, AC units or a heat-pump water heater on the ground, one window per upper floor where the floor is still blank,
    a downpipe for flat roofs."""
    if not fill_on() or F.L < 3.0:
        return
    v = V()
    occ = []
    L = F.L
    cands = [L * f for f in (0.72, 0.28, 0.5, 0.85, 0.15)]
    v.shuffle(cands)
    if v.random() < door_p:
        a = spot(mb, F, occ, cands, 1.5, 0.0, base + 2.4)
        if a is not None:
            back_door(mb, F, a, base, occ)
    if kind in ("house", "box", "shop", "machiya"):
        a = spot(mb, F, occ, cands, 0.9, base + 1.2, base + 2.2)        # bath: frosted, high, often a grille
        if a is not None:
            window(mb, F, a, base + 1.35, 0.6, 0.55, v, small=True, grille=v.random() < 0.5)
            FILL["back_windows"] += 1
            occ.append((a - 0.4, a + 0.4, base + 1.2, base + 2.0))
            av = spot(mb, F, occ, [a + 0.65, a - 0.65], 0.24, base + 1.85, base + 2.15, gap=0.04)
            if av is not None:
                vent_hood(mb, F, av, base + 1.9); FILL["vent_hoods"] += 1
                occ.append((av - 0.12, av + 0.12, base + 1.85, base + 2.15))
        a = spot(mb, F, occ, cands, 1.5, base + 0.95, base + 2.2)        # kitchen window over the sink, range-hood vent, drain
        if a is not None:
            window(mb, F, a, base + 1.1, 1.2, 0.7, v, grille=v.random() < 0.3)
            FILL["back_windows"] += 1
            occ.append((a - 0.7, a + 0.7, base + 0.95, base + 1.9))
            av = spot(mb, F, occ, [a + 0.95, a - 0.95], 0.24, base + 1.95, base + 2.25, gap=0.04)
            if av is not None:
                vent_hood(mb, F, av, base + 2.0); FILL["vent_hoods"] += 1
                occ.append((av - 0.12, av + 0.12, base + 1.95, base + 2.25))
            ad = spot(mb, F, occ, [a - 0.45, a + 0.45], 0.08, 0.0, base + 0.9, gap=0.03)
            if ad is not None:
                drain_pipe(dmb(mb), F, ad, base + 0.55)
                occ.append((ad - 0.05, ad + 0.05, 0.0, base + 0.6))
        if kind != "machiya":
            a = spot(mb, F, occ, cands, 0.55, base + 1.3, base + 2.1)    # toilet: narrow frosted
            if a is not None and v.random() < 0.6:
                window(mb, F, a, base + 1.45, 0.35, 0.5, v, small=True)
                FILL["back_windows"] += 1
                occ.append((a - 0.25, a + 0.25, base + 1.3, base + 2.05))
    else:   # office: two small windows (toilet / tea kitchen)
        for _ in range(2):
            a = spot(mb, F, occ, cands, 0.9, base + 1.2, base + 2.2)
            if a is not None:
                window(mb, F, a, base + 1.35, 0.6, 0.6, v, small=True, grille=v.random() < 0.4)
                FILL["back_windows"] += 1
                occ.append((a - 0.4, a + 0.4, base + 1.2, base + 2.05))
    # upper floors: one window where a floor band is still blank (not on machiya: their cheap side windows cut no openings)
    for zf in (fl[1:] if kind != "machiya" else []):
        if not any(h[2] < zf + 2.2 and h[3] > zf + 0.6 for h in holes_on(mb, F)):
            a = spot(mb, F, occ, [L * 0.5, L * 0.3, L * 0.7], 1.9, zf + 0.6, zf + 2.2)
            if a is not None:
                if kind == "office":
                    window(mb, F, a, zf + 0.9, 1.6, 1.2, v, office=True)
                elif v.random() < 0.5:
                    window(mb, F, a, zf + 0.9, 1.65, 1.1, v)
                else:
                    window(mb, F, a, zf + 1.3, 0.6, 0.6, v, small=True)
                FILL["back_windows"] += 1
    if not services:
        return
    # ground services: AC bank for offices; AC unit and / or heat-pump water heater for homes and shops
    nac = 2 + int(v.random() * 2) if kind == "office" else (1 if v.random() < 0.65 else 0)
    for _ in range(nac):
        a = spot(mb, F, occ, cands + [L * 0.4, L * 0.6], 1.0, 0.0, 2.3)
        if a is None:
            break
        acunit(mb, F, a, 0.1)
        FILL["ac_units"] += 1
        occ.append((a - 0.5, a + 0.55, 0.0, 2.3))
    if kind in ("house", "box") and v.random() < 0.35:
        a = spot(mb, F, occ, cands, 0.75, 0.0, 2.0)
        if a is not None:
            water_heater_tank(mb, F, a)
            occ.append((a - 0.38, a + 0.38, 0.0, 2.0))


def side_fill(mb, F, base, kind):
    """A side wall whose ground floor is blank gets a small window (and a vent hood on houses)."""
    if not fill_on() or F.L < 3.5:
        return
    v = V()
    if any(h[2] < base + 2.2 and h[3] > base + 0.4 for h in holes_on(mb, F)) or v.random() > 0.75:
        return
    a = spot(mb, F, [], [F.L * 0.5, F.L * 0.3, F.L * 0.7], 1.3, base + 0.8, base + 2.3)
    if a is None:
        return
    if kind == "office" or v.random() < 0.5:
        window(mb, F, a, base + 1.3, 0.6, 0.6, v, small=True, grille=v.random() < 0.5, office=kind == "office")
    else:
        window(mb, F, a, base + 0.9, 1.2, 1.0, v)
    FILL["side_windows"] += 1


def storey_plan(b, base, ground_h=None, parapet=0.5):
    """Returns (floor z list, storey height, z_eave or wall top)."""
    H = float(b["height"]); st = int(b["storeys"])
    roof = b["roof"]
    if roof in ("hip", "hip_tile", "gable"):
        span = min(b["size"]) / 2
        rise = max(1.1, min(3.0, H - (base + st * 2.75)))
        rise = min(rise, span * 0.6)
        z_eave = H - rise
        top = z_eave
    elif roof == "shed":
        top = H - 0.9
        z_eave = top
    else:
        top = H - parapet
        z_eave = H
    if ground_h is not None and st > 1:
        sh = (top - base - ground_h) / (st - 1)
        fl = [base] + [base + ground_h + i * sh for i in range(st - 1)]
    else:
        sh = (top - base) / st
        fl = [base + i * sh for i in range(st)]
    return fl, sh, z_eave


def side_windows(mb, F, fl, sh, rng, density=0.6, amado=None, office=False, z_limit=None, cheap=False, small_p=0.4):
    for k, zf in enumerate(fl):
        for a in slots(F.L, 1.2, 2.6):
            if rng.random() > density:
                continue
            small = rng.random() < small_p
            if small:
                window(mb, F, a, zf + 1.2, 0.6, 0.75, rng, small=True, grille=(k == 0 and rng.random() < 0.6), cheap=cheap)
            else:
                w = 1.65 if not office else 1.8
                window(mb, F, a, zf + 0.9, w, 1.1 if not office else 1.35, rng, office=office, amado=amado, cheap=cheap)


def build_house(mb, b, rng):
    """W§4 A: two-storey detached house (also the fallback for 1-storey and odd types)."""
    W, D = b["size"]; wm = wall_mat_of(b)
    base = 0.45
    fl, sh, z_eave = storey_plan(b, base)
    top = z_eave if b["roof"] not in ("flat", "shed") else (float(b["height"]) if b["roof"] == "flat" else float(b["height"]) - 0.9)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    low, bev = siding_below(b, wm) if len(fl) > 1 else None, 0.0 if wm in TRIM_WALLS else 0.012
    if low:      # P3: ceramic siding up to the belt board under the first floor
        zb = fl[1] - 0.16
        walls(mb, rect(W, D), base, zb, low, bevel=bev)
        walls(mb, rect(W, D), zb, top, wm, bevel=bev)
        belt = "IW_Bldg_FasciaBrown" if own_rng("belt").random() < 0.35 else "IW_Bldg_Fascia"
        for i, F_ in enumerate(rect_facades(-W / 2, W / 2, -D / 2, D / 2)):
            bevel_slab(dmb(mb), F_, -0.020 - 0.002 * (i % 2), F_.L + 0.020 + 0.002 * (i % 2), zb - 0.075, zb + 0.075, 0.0, 0.020, belt, bev=0.006)
    else:
        walls(mb, rect(W, D), base, top, wm, bevel=bev)
    add_roof(mb, b, W, D, z_eave, wm, rng)
    amado = "IW_Bldg_AmadoBrown" if rng.random() < 0.35 else "IW_Bldg_Amado"
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    for F_ in Fs:   # U1: steel drip strip (mizukiri) 22 mm proud on top of the foundation (R§2.3)
        fprofile(dmb(mb), F_, -0.020, F_.L + 0.024, [(0.0, base - 0.012), (0.022, base - 0.006), (0.022, base + 0.004),   # r3: ends
                                                                                                         # off the neighbour's face
                                                     (0.0, base + 0.012)], "IW_Bldg_SteelGrey")
    F = Fs[0]
    dl = rng.random() < 0.5
    a_door = 1.1 if dl else W - 1.1
    cars = yard_cars(b, W, D) if (b.get("front") or {}).get("parking_pad") else []
    sside, land = porch_steps_side(b, W, D, a_door, 0.9, 0.3 * max(1, int(round(base / 0.16))), cars)
    yd = float(b.get("yard_depth", 1.0) or 0.0)
    if fill_on() and not sside and yd < 0.95:   # U2: front on a narrow passage: the porch steps run along the wall
        sside, land = (1 if a_door < W / 2 else -1), max(0.25, min(0.35, yd - 0.05))
    # P3: recessed porch; older roofs get a sliding pair, the others a panelled or a plain modern leaf
    near = [a for a in slots(W, 1.3, 2.6) if abs(a - a_door) >= 1.5]
    lim = (max([0.24] + [a + 1.02 for a in near if a < a_door]), min([W - 0.24] + [a - 1.02 for a in near if a > a_door]))
    style = "slide" if b["roof"] == "hip_tile" or CTX.roof_style == "jtile" and own_rng("style").random() < 0.35 else (
        "carved" if own_rng("style2").random() < 0.55 else "modern")
    if not (b["type"] == "A" and entrance(mb, F, a_door, base, style, low or wm, lim, roof_mat_of(b), sside, land, base)):
        door(mb, F, a_door, 0.9, 2.05, "carved" if style == "slide" else style, z=base, steps=base, side_steps=sside, landing=land)
        porch_lamp(mb, F, a_door, 0.9, base, z_canopy=base + 2.05 + 0.22)
    if b["type"] == "A" and own_rng("vents").random() < 0.75:
        base_vents(mb, Fs, base, (min(lim[0], a_door - 1.0), a_door + 1.0) if a_door < W / 2 else (a_door - 1.0, max(lim[1], a_door + 1.0)))
    # ground floor front windows
    for a in slots(W, 1.3, 2.6):
        if abs(a - a_door) < 1.5:
            continue
        window(mb, F, a, fl[0] + 0.9, 1.65, 1.1, rng, amado=amado, grille=rng.random() < 0.3)
    # upper floors front: balcony + tall sash, other windows
    for k in range(1, len(fl)):
        zf = fl[k]
        bd = min(0.9, float(b.get("yard_depth", 1.0) or 0.0) + 0.3)   # keep balconies off the pavement
        has_bal = k == len(fl) - 1 and rng.random() < 0.8 and W > 6 and bd >= 0.55
        used = []
        if has_bal:
            bw = min(W - 1.2, 3.6 + rng.random() * 1.2)
            b0 = (W - bw) / 2 + (rng.random() - 0.5) * (W - bw - 0.6)
            b0 = max(0.4, min(W - bw - 0.4, b0))
            window(mb, F, b0 + bw / 2, zf + 0.05, 1.7, 1.9, rng, amado=amado)
            balcony(mb, F, b0, b0 + bw, zf, rng, depth=bd, laundry=True, ac=rng.random() < 0.5)
            used.append((b0 - 0.6, b0 + bw + 0.6))
        for a in slots(W, 1.3, 2.6):
            if any(u0 <= a <= u1 for u0, u1 in used):
                continue
            if rng.random() < 0.75:
                window(mb, F, a, zf + 0.9, 1.65 if rng.random() < 0.7 else 0.9, 1.1, rng, amado=amado)
    for F2 in Fs[1:]:
        side_windows(mb, F2, fl, sh, rng, density=0.55, amado=amado)
    # services: AC unit and gas water heater + meter on a side (R§2.6); downpipes come with the roof's gutters (U1)
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    acunit(mb, Fside, Fside.L * 0.35, 0.1)
    gas_meter(mb, Fside, 1.0)
    if b["roof"] in ("hip", "hip_tile", "gable"):
        if rng.random() < 0.45:
            tv_antenna(mb, (rng.random() - 0.5) * W * 0.4, D * 0.12, float(b["height"]) - 0.25, rng)
    # electricity meter (clear of the window openings), kitchen vent hood on the other side
    ae = free_spot(mb, Fside, [0.6, 2.0, Fside.L - 0.55, Fside.L * 0.5], 0.3, 1.45, 2.0)
    if ae is not None:
        elec_meter(mb, Fside, ae)
    Fv = Fs[3] if Fside is Fs[1] else Fs[1]
    av = free_spot(mb, Fv, [Fv.L - 0.7, Fv.L * 0.5, 1.2], 0.3, base + 1.6, base + 2.0)
    if av is not None:
        vent_hood(mb, Fv, av, base + 1.65)
    back_fill(mb, b, Fs[2], base, fl, "house")   # U2: back door, wet-room / kitchen windows, vents, AC / water heater
    if b["roof"] == "flat":
        flat_rainpipe(mb, Fs[2], top)
    if fill_on() and CTX.roof_style == "jtile" and V().random() < (0.4 if b["roof"] == "hip_tile" else 0.15):
        solar_heater(mb, W, D, z_eave, float(b["height"]), CTX.roof_overhang)
    corner_finish(mb, W, D, base, top, wm)
    front_yard(mb, b, rng, W, D, a_door, cars)
