"""boxes.py - box houses (type B). Contracts: Design/AssetQuality/buildings/MODULES.md."""
from .core import V, box, dmb, fbox, fill_on, own_rng, rect, rect_facades, slots
from .walls import corner_finish, wall_mat_of, wallq
from .windows import window
from entrances import door, entrance
from .roofs import add_roof, flat_rainpipe, roof_flat
from .fittings import acunit, bs_dish, faces_sw, gas_meter, porch_lamp
from .yard import front_yard, yard_cars
from .house import back_fill, storey_plan

def build_box_house(mb, b, rng):
    """W§4 B: 2010s box house, dark galvalume mixed with white panels, small high windows, car park in front."""
    W, D = b["size"]; wm = wall_mat_of(b)
    other = "IW_Bldg_WhitePanel" if wm != "IW_Bldg_WhitePanel" else "IW_Bldg_Galvalume"
    base = 0.15
    H = float(b["height"])
    fl, sh, z_eave = storey_plan(b, base, parapet=0.25)
    top = H if b["roof"] == "flat" else (H - 0.9 if b["roof"] == "shed" else z_eave)
    box(mb, -W / 2, W / 2, -D / 2, D / 2, 0, base, "IW_Bldg_Base")
    split = W * (0.35 + 0.25 * rng.random())
    pts = rect(W, D)
    # front split in two materials, other walls in the main one
    wallq(mb, (-W / 2, -D / 2), (-W / 2 + split, -D / 2), base, top, other)
    wallq(mb, (-W / 2 + split, -D / 2), (W / 2, -D / 2), base, top, wm)
    for i in range(1, 4):
        wallq(mb, pts[i], pts[(i + 1) % 4], base, top, wm if i != 3 else other)
    if b["roof"] == "flat":
        roof_flat(mb, pts, H, 0.25, coping="IW_Bldg_SteelDark", inset=0.08)
    else:
        add_roof(mb, b, W, D, z_eave, wm, rng, overhang=0.25, gutter=False)
    Fs = rect_facades(-W / 2, W / 2, -D / 2, D / 2)
    F = Fs[0]
    a_door = split * 0.5
    r_ = own_rng("inner").random()      # P3: recessed porch, half of them lined with wood
    if not entrance(mb, F, a_door, base, "modern", other, (0.24, split - 0.16), slab=True,
                              inner="IW_Bldg_TimberDark" if r_ < 0.5 else wm):
        door(mb, F, a_door, 0.9, 2.1, "modern", z=base, canopy=False, frame="IW_Bldg_SteelDark")
        porch_lamp(mb, F, a_door, 0.9, base, z_canopy=base + 2.3)
    fbox(mb, F, a_door - 0.9, a_door + 0.9, base + 2.3 + 0.02, base + 2.42, 0, 1.0, "IW_Bldg_SteelDark")
    for k, zf in enumerate(fl):
        n = 1 + (rng.random() < 0.6)
        for i in range(n):
            a = split + (W - split) * (i + 1) / (n + 1)
            if rng.random() < 0.5:   # r3: narrower when the slots are closer than the window (frames overlapped)
                window(mb, F, a, zf + 1.65, min(1.2, (W - split) / (n + 1) - 0.25), 0.45, rng, frame="IW_Bldg_SteelDark")
            else:
                window(mb, F, a, zf + 0.35, 0.4, 1.8, rng, frame="IW_Bldg_SteelDark")
    for F2 in Fs[1:]:
        for k, zf in enumerate(fl):
            for a in slots(F2.L, 1.0, 3.0):
                if rng.random() < 0.45:
                    window(mb, F2, a, zf + 1.5, 1.2 if rng.random() < 0.6 else 0.6, 0.6, rng, frame="IW_Bldg_SteelDark")
    Fside = Fs[1] if rng.random() < 0.5 else Fs[3]
    acunit(mb, Fside, 1.2, 0.1); gas_meter(mb, Fside, 2.2)
    back_fill(mb, b, Fs[2], base, fl, "box", door_p=0.6)   # U2
    if b["roof"] == "flat":
        flat_rainpipe(mb, Fs[2], H)
    if fill_on() and b["roof"] == "flat" and V().random() < 0.15:   # BS dish on a short mast at the back parapet
        Fb_ = Fs[2] if faces_sw(Fs[2]) else (Fs[1] if faces_sw(Fs[1]) else (Fs[3] if faces_sw(Fs[3]) else None))
        if Fb_ is not None:
            bs_dish(dmb(mb), Fb_, Fb_.L * 0.3, H - 0.35, 0.12, V())
    corner_finish(mb, W, D, base, top, wm, trim_only=True)
    front_yard(mb, b, rng, W, D, a_door, yard_cars(b, W, D) if (b.get("front") or {}).get("parking_pad") else [])
