"""house.py - detached houses (type A) and what the other types share with them: storeys, side windows, the filling of back and side walls.
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import functools

from . import fittings, form_choice, form_parts, form_recipes
from .core import CTX, FILL, MB, V, dmb, fill_on, own_rng, slots, to_local
from .walls import LOOK, base_vents, holes_on, siding_below, spot, wall_mat_of
from .windows import window
from entrances import back_door, door, entrance
from .roofs import ROOF_STYLE, cover_of, solar_heater
from .balcony import balcony
from .fittings import acunit, drain_pipe, elec_meter, gas_meter, porch_lamp, tv_antenna, vent_hood, water_heater_tank
from .yard import front_yard, house_edge, porch_steps_side, yard_cars
from .forms import OLD, Form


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


PAD_RIGHT = {"b_mlse_01", "b_mlnw_01", "b_southl_02"}         # parking pads without a car that lie on the right of the house (all others left): props count on them


# walls that stand out: a gable wing, the dark field by the door
FIELD = {"h1": ("BrickBoard_Brown", "Nicho_Brown", "SmallTile_Brown", "BrickBoard_Red", "Nicho_Tan"), "h10": ("Ledge_Umber", "SmallTile_Brown", "BrickBoard_Brown", "Ledge_Stone", "BrickBoard_Ash"),
         "r1": ("Kakunami_Black", "Ledge_Slate", "Spandrel_Wood", "Kakunami_Brown", "Groove_Navy")}


def clothes(f, b, era):
    """Looks of the two floors, of the field that stands out, and the board between the floors."""
    n = "IW_Bldg_"
    r = own_rng("clothes")
    f.high = wall_mat_of(b); f.low = siding_below(b, f.high) or f.high
    fin = LOOK.get(f.high, ("", 0))[0]
    pick = [k for k in FIELD.get(era, FIELD["h1"]) if not f.high.endswith(k)]
    f.accent = f.low if f.low != f.high else n + "W" + r.choice(pick)
    dark = r.random() < {"s40": 0.8, "s50": 0.7, "h1": 0.4, "h10": 0.4, "r1": 0.6}[era]
    board = n + ("FasciaBrown" if dark else "Fascia")
    if f.low != f.high:
        f.belt = (n + "Flashing", 0.07, 0.016) if fin in ("Corrugated", "Kakunami", "Spandrel") or era in OLD else (board, 0.15, 0.020)
    elif era in ("s50", "h1", "h10") and r.random() < {"s50": 0.25, "h1": 0.40, "h10": 0.45}[era]:
        f.belt = (board, 0.12 if era == "s50" else 0.16, 0.022)
    f.drip = era not in OLD or LOOK.get(f.low, ("", 0))[0] in ("Corrugated", "Kakunami", "Spandrel", "Boards") or r.random() < 0.4


def build_house(mb, b, rng):
    """Two-storey detached house: a form from form_recipes.py (which one: form_choice.py), its walls, openings, roofs, and what hangs on them."""
    W, D = b["size"]
    who = form_choice.of(b)
    CTX.era = who["era"]
    amado = "IW_Bldg_AmadoBrown" if rng.random() < 0.35 else "IW_Bldg_Amado"
    a_door = 1.1 if rng.random() < 0.5 else W - 1.1            # first two draws as ever: ways, lamps and props know where the doors are
    f = Form(mb, b, rng, who["era"], a_door, form_choice.gaps(b) if b["zone"] == "core" else {})
    mat, sheet = cover_of(b)
    if who["recipe"] in form_choice.SHEET_ONLY and ROOF_STYLE.get(mat):
        mat, sheet = own_rng("sheet").choice(("IW_Roof_MetalDark", "IW_Roof_MetalBlue", "IW_Roof_MetalRed")), "bar"
    style = ROOF_STYLE.get(mat, "metal")
    clothes(f, b, who["era"])
    f.tile = style == "jtile"
    f.front_clear = float(b.get("yard_depth", 1.0) or 0.0)
    openings = form_recipes.PARTS[who["recipe"]](f, who["variant"])
    look = {"sheet": sheet} if sheet else {}
    if f.tile and "layers" in f.look:
        look.update(layers=f.look["layers"], crest=0.8 + 0.35 * f.look.get("oni", 0.5))
    CTX.roof_style, CTX.roof_overhang = style, f.t["eave"]
    f.lay()
    f.reserve("F", 1, 0.0, 2.02, 0.0, f.base + 2.42)
    openings()
    if f.r.random() < 0.8:
        k = f.shade if f.shade != "F" or f.r.random() < 0.5 else "L"
        m = f.W if k in "FB" else f.D
        form_recipes.stair_window(f, k, [m * 0.5, m * 0.4, m * 0.62, m * 0.75, m * 0.28])
    f.raise_walls()
    porch(f, b, W, D, a_door, mat)
    for q in f.balconies:                                       # first: a recess is an opening in the wall, its window stands in the wall behind it
        r = next(r for r in f.runs_of(q["side"], 2) if r.lo - 0.01 <= q["p0"] and q["p1"] <= r.hi + 0.01)
        a = sorted((r.a(q["p0"]), r.a(q["p1"])))
        q["on"] = r, a, balcony(mb, r.F, a[0], a[1], f.f2, rng, depth=q["depth"], solid=q["kind"] == "box", wall_mat=f.high, laundry=True, ac=rng.random() < 0.4, kind=q["kind"])
    glaze(f, rng, amado)
    form_parts.roofs(f, mat, look)
    form_parts.decks(f, "IW_Bldg_SteelBrown" if f.era in OLD else "IW_Bldg_AluFrame")
    form_parts.porch_posts(f)
    form_parts.cutout(f)
    form_parts.carport_under(f)
    services(f, b)
    on_the_roof(f, b, rng)
    front_yard(mb, b, rng, W, D, a_door, f.cars)
    if fill_on():
        house_edge(f, b)


def porch(f, b, W, D, a_door, roof_mat):
    """The entrance where the plan has its door, steps, the vents of the crawl space."""
    mb = f.mb
    f.cars = cars = yard_cars(b, W, D) if (b.get("front") or {}).get("parking_pad") else []
    sside, land = porch_steps_side(b, W, D, a_door, 0.9, 0.3 * max(1, int(round(f.base / 0.16))), cars)
    yd = float(b.get("yard_depth", 1.0) or 0.0)
    if fill_on() and not sside and yd < 0.95:   # U2: front on a narrow passage: the porch steps run along the wall
        sside, land = (1 if a_door < W / 2 else -1), max(0.25, min(0.35, yd - 0.05))
    run = next(r for r in f.runs_of("F", 1) if r.lo - 0.01 <= 1.1 <= r.hi + 0.01)
    a = run.a(1.1)
    s = next(k for k in run.segs if k.a0 <= a <= k.a1)
    lim = (max(s.a0, a - 1.1) + 0.12, min(s.a1, a + 1.1) - 0.10)
    lim = (lim[0] if a < 1.3 or not f.mirror else max(lim[0], a - 0.92), lim[1] if f.mirror else min(lim[1], a + 0.92))
    if run.depth < D / 2 - 0.3 and f.porches:
        sside = 0
    style = f.door_style
    if not entrance(mb, run.F, a, f.base, style, s.mat, lim, roof_mat, sside, land, f.base, hood=f.hood and not f.lo_over_door()):
        door(mb, run.F, a, 0.9, 2.05, "carved" if style == "slide" else style, z=f.base, steps=f.base, side_steps=sside, landing=land, canopy=f.hood)
        porch_lamp(mb, run.F, a, 0.9, f.base, z_canopy=f.base + 2.05 + 0.22)
    side = [max(f.runs_of(k, 1), key=lambda q: q.L).F for k in "RL"]
    base_vents(mb, [run.F, side[0], None, side[1]], f.base, (a - 1.0, a + 1.0))


def glaze(f, rng, amado):
    for o in f.open:
        kw, F = {}, o["run"].F
        if o["kind"] != "sash" or o["w"] >= 0.5:
            kw["kind"] = o["kind"]
        for q in f.balconies:
            if q["on"][0] is o["run"] and q["on"][1][0] < o["a"] < q["on"][1][1]:
                F = q["on"][2]
        window(f.mb, F, o["a"], o["z"], o["w"], o["h"], rng, small=bool(o.get("frost")), amado=amado if o.get("shutter") else None, grille=bool(o.get("grille")), **kw)


@functools.lru_cache(None)
def _loose():
    """Places of the layout's small things without a collider (buckets, stacks of boxes); CTX.props knows only those with one."""
    import wlib
    return [(p["pos"][0], p["pos"][2]) for p in wlib.load_layout().get("props", []) if p["kit"] in ("Prop_BucketCorner", "Prop_BoxStack", "Prop_UmbrellaStand")]


def loose_at(F):
    """What of them stands at facade F, as taken places (a0, a1, z0, z1)."""
    out = []
    for x, y in _loose() if CTX.xf is not None else ():
        q = to_local(x, y); a, d = [(q[0] - F.o[0]) * k[0] + (q[1] - F.o[1]) * k[1] for k in (F.r, F.n)]
        if -0.1 < d < 0.4 and -0.5 < a < F.L + 0.5:
            out.append((a - 0.55, a + 0.55, 0.0, 1.3))
    return out


def services(f, b):
    """Meters, heater, outdoor units and the back door stand where the rooms behind the wall want them; the kit's services() fills in hoods, stacks and waste pipes."""
    mb, v, r = f.mb, V(), f.r
    def hang(k, floor, ps, w, z0, z1, margin=0.12):
        for q in f.runs_of(k, floor):
            a = spot(mb, q.F, q.occ + fittings.hung(q.F), [q.a(p) for p in ps if q.lo + margin < p < q.hi - margin], w, z0, z1, margin=margin)
            if a is not None:
                q.occ.append((a - w / 2, a + w / 2, z0, z1))
                return q, a
        return None
    base = f.base
    room = {k: f.front_clear if k == "F" else f.gap(k) for k in "FRBL"}         # a door or a cooler needs a passage one can stand in
    for k, x in f.back:
        if v.random() < 0.85 and room[k] > 0.85:
            h = hang(k, 1, [x + d for d in (0, 0.4, -0.4, 0.8, -0.8, 1.2, -1.2)], 1.44, 0.05, base + 2.3, 0.2)
            if h:
                back_door(mb, h[0].F, h[1], base, h[0].occ)
    # wet side: heater and gas meter; the electricity meter near the street, where the wire comes in
    n = lambda k: f.W if k in "FB" else f.D
    order = [f.shade] + [k for k in "RLB" if k != f.shade]
    for k in order:
        if k == "F":
            continue
        h = hang(k, 1, [n(k) * t for t in (0.62, 0.5, 0.75, 0.38, 0.86, 0.25)], 1.1, 0.1, 1.3)
        if h:
            gas_meter(mb, h[0].F, h[1] - 0.18)
            break
    for k, xs in (("L", (0.6, 0.9, 1.3, 1.9, 2.4)), ("R", (0.6, 0.9, 1.3, 1.9)), ("F", (2.3, 2.6, f.W - 0.4))):
        h = hang(k, 1, xs, 0.26, 1.45, 2.4)
        if h:
            elec_meter(mb, h[0].F, h[1])
            break
    # outdoor units: one for the living room, one for a bedroom
    left = 2 if r.random() < 0.7 else 1
    for k in (f.sun, "R", "L", "B", f.shade):
        if left == 0:
            break
        if room[k] < 0.9:
            continue
        h = hang(k, 1, [n(k) * t for t in ((0.93, 0.42, 0.55, 0.3) if k == "F" else (0.9, 0.6, 0.35, 0.75, 0.2, 0.48))], 1.05, 0.0, 2.35)
        if h:
            acunit(mb, h[0].F, h[1], 0.1); FILL["ac_units"] += 1; left -= 1
    if f.era in ("h10", "r1") and v.random() < 0.4:
        h = hang("B" if f.shade != "F" else "R", 1, [n("B") * t for t in (0.15, 0.85, 0.5)], 0.75, 0.0, 2.0)
        if h:
            water_heater_tank(mb, h[0].F, h[1])
    fl = [base, f.f2]
    for q in f.runs:
        if q.pside == "F" or q.L < 1.5:
            continue
        if q.floor == 1:
            up = [(o[0] + d, o[1] + d, o[2], o[3]) for p in f.runs if p.floor == 2 and p.side == q.side and abs(p.line - q.line) < 1e-4 for d in [(p.F.o[0] - q.F.o[0]) * q.F.r[0] + (p.F.o[1] - q.F.o[1]) * q.F.r[1]] for o in p.occ]
            fittings.services(mb, q.F, base, fl, q.occ + up + loose_at(q.F), want=None if room[q.pside] >= 0.9 else {"hood", "stack", "waste", "gas"})
        elif not any(p.floor == 1 and p.side == q.side and abs(p.line - q.line) < 1e-4 for p in f.runs):
            fittings.services(mb, q.F, base, fl, q.occ, want={"hood"})


def on_the_roof(f, b, rng):
    main = [q for q in f.hi if not hasattr(q, "group")]
    top = max((q.top() for q in main), key=lambda t: t[2])
    f.ridge = top[2]
    CTX.notes["house"] = dict(ridge=round(top[2] + 0.10, 2), eave=f.zp)
    old = f.era in OLD
    if rng.random() < (0.6 if old else 0.35):
        q = main[0]
        dx = (q.x1 - q.x0) * 0.22 * (1 if rng.random() < 0.5 else -1)
        for x, y in ((top[0] + dx, top[1]), (top[0], top[1]), (top[0], top[1] + dx)):
            z = max(k.h(x, y) for k in main if k.covers(x, y)) if any(k.covers(x, y) for k in main) else 0.0
            if z > top[2] - 0.15:
                tv_antenna(f.mb, x, y, z, rng)
                break
    if fill_on() and f.tile and V().random() < (0.4 if f.era == "s40" else 0.2):
        q = main[0]                                             # solar_heater works on a roof round the origin: build it apart and carry it over
        keep, CTX.det = CTX.det, MB()
        an, CTX.antenna = CTX.antenna, None
        cx, cy = (q.x0 + q.x1) / 2, (q.y0 + q.y1) / 2
        if an:
            CTX.antenna = (an[0] - cx, an[1] - cy)
        solar_heater(f.mb, q.x1 - q.x0, q.y1 - q.y0, q.z, q.top()[2], f.t["eave"])
        got, CTX.det, CTX.antenna = CTX.det, keep, an
        if CTX.det is not None:
            CTX.det.append(got, off=(cx, cy, 0.0))
