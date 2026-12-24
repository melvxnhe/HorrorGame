"""cafe_place.py - where the café's kit pieces, lights and probes go (CD§6, CD§7), written to Assets/Game/Content/cafe.json by
cafe_build.py and read by Assets/Game/Editor/GameAssembler.Cafe.cs. Owner: café modeller. No bpy here.

Coordinates in the JSON are Unity world (x east, y up, z north; WORLD.md), from café-local (x, y, z above FFL) through
cafe_common.world3. `facing` is the compass bearing of the kit front (kit -Y); the assembler sets root yaw = facing - 180 and the
"Model" child to IwWorldConfig.AxisWrapperEuler (as IwWorldBuilder does for kit props). `roll` (degrees, optional) turns the root
about its own forward axis (chairs upside down on the tables at night).

Directions in the JSON (openOffset, spot direction) are Unity world vectors. DoorHinged.openAngle follows Unity: positive = clockwise
seen from above (the free edge moves to a larger compass bearing).

All light intensities and ranges are first values to be tuned in the Unity bakes (lead): they follow the world's lamp scale
(practical lamps intensity ~1, Look Lab rooms 0.2 area fills, W25 linear bake).
"""
import math

import cafe_common as C

PT = C.PART_T
YS = C.Y_SERVICE
Y1 = C.DEPTH - C.WALL_T
TABLE_H = 0.72

K2700 = [1.0, 0.78, 0.55]
K2400 = [1.0, 0.66, 0.40]
K3000 = [1.0, 0.82, 0.63]
K3500 = [1.0, 0.87, 0.74]
K5000 = [1.0, 0.96, 0.92]
GREEN = [0.35, 1.0, 0.55]
COOL = [0.92, 0.96, 1.0]

# Scene states. The night scene has two (FR-260): "night" = closed, "night_open" = the shop is still open (19:20-22:00); GameAssembler.Cafe puts both
# into the one night scene and Game.CafeHours shows one of them.
DAY_LOW = ("down_01", "down_02", "down_03", "down_08", "down_11", "window_1", "window_2", "window_3")      # by day the ceiling spots along the two window fronts burn low, so that the daylight shows on tables and floor (FR-659)
ALL = ["evening", "night", "night_open", "day"]
OPEN = ["evening", "night_open", "day"]
# The open shop at night should look as in the evening, but the night look turns everything up by 2.0 instead of 1.3 (report §4.1) and the night bake
# keeps 0.1 of the bounce instead of 0.55 (IwWorldConfig indirectIntensity): the lamps give this share, their bounce is multiplied back.
# Unity turns intensity x bounceIntensity into linear light as one number (LightmapperUtils.ExtractIndirect, Gamma project), so the factor counts to the power 2.2:
# 5.5 times the bounce = 5.5 ** (1 / 2.2) = 2.17. With 5.5 itself the open café had 7.7 times the bounce of the evening: grey ceilings, flat and brighter than at dusk (FR-750)
LATE = 0.65                 # also the emission of the lit materials (cafe_materials.py, <Name>_Late)
LATE_BOUNCE = 2.17
DAY_LOOK = 0.35             # the pictures of the lamps in glass and lacquer by day (C4G-3, FR-586): at full strength two tubes glowed over the sky outside
LATE_WHITE = {}             # lamps of the open café with a share of their own; the small white rooms needed one (P7) only because of the wrong bounce (FR-750)
BACK_LAMP_SHUT = 0.38       # the lamp over the back door of the closed café (FR-492); in the open one it gives 0.52. 0.26 lit nothing one could see (FR-645)
# The baker drew the ceiling spots as discs of even light with a rim, and where two of them met the floor showed petals and dark blots that fit no piece of furniture
# (C5E-9; four judges on in_booths, FR-720). They are baked now as the street lamps are (IwWorldBakeLights): full light in the inner share of the cone only, then it runs
# out. The cone is a quarter wider for it; what lies under the lamp gets the same light, the floor as a whole a little less
SOFT_CONE, SOFT_INNER = 1.25, 0.3
LATE_BOUNCE_OUT = 2.0       # lamps outside: 0.84 of the evening's bounce (power 2.2, as above); at 5.5 the pavement lit the whole upper wall


def U(x, y, z=0.0):
    return C.world3(x, y, z)


def B(dx, dy):
    return C.bearing_of_local(dx, dy)


def wvec(dx, dy, dz=0.0, scale=1.0):
    """Local direction -> Unity world vector [east, up, north] (scaled)."""
    e = dx * C.SW[0] + dy * C.BACK[0]
    n = dx * C.SW[1] + dy * C.BACK[1]
    return [round(e * scale, 4), round(dz * scale, 4), round(n * scale, 4)]


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def hinge(leaf_dir, open_dir):
    """facing and openAngle of a hinged leaf whose free edge points along leaf_dir and should swing towards open_dir (local)."""
    bl, bo = B(*leaf_dir), B(*open_dir)
    return round((bl + 90.0) % 360.0, 3), round(wrap(bo - bl), 3)


def r3(v):
    return [round(float(a), 4) for a in v]


# Light probes either side of the back door (local y), between the lamp of that side and the leaf (y 13.9), so that a lamp never lies behind its probe as seen
# from the leaf. The two faces of the leaf are two renderers, each lit at `probeSides` metres before it (GameAssembler.Cafe): one blend of both sides for the
# whole leaf made its inside warm from the yard lamp and its outside green from the exit sign (C4E-5, FR-585)
BACK_PROBE_IN, BACK_PROBE_OUT = Y1 - 0.09, Y1 + 0.31
# the same for the door between corridor and staff room: its one probe took 58 % of its light from the dark staff room, and a white door beside a green wall was the
# blackest thing of the corridor (C6B-1, FR-641)
STAFF_PROBE = 0.2
SIDE_DOOR_Y = (C.Y_SIDE_DOOR0 + C.Y_SIDE_DOOR1) / 2


# ================================================================================================ interactables
def interactables():
    it = []

    def door(id_, kit, hx, hy, leaf_dir, open_dir, hz=0.01, **kw):
        f, a = hinge(leaf_dir, open_dir)
        d = {"id": id_, "type": "DoorHinged", "kit": kit, "local": [hx, hy, hz], "pos": U(hx, hy, hz), "facing": f, "openAngle": a,
             "locked": False, "keyItemId": "", "verb": "Use"}
        d.update(kw)
        it.append(d)
        return d

    # ---- hinged doors (CD§7)
    # review D1: the corridor stays clear. The staff door swings both ways (away from the player), the kitchen door slides along
    # the corridor wall, the staff-room door opens into the staff room, the back door opens into the yard on its NE jamb so its
    # open leaf does not stand in the way to the side passage.
    door("cafe_door_staff", "Cafe_Door_Staff", C.STAFF_DOOR_X0 + 0.01, YS, (1, 0), (0, 1), fields={"swingBothWays": True},
         note="floor <-> staff corridor; a swing door (swingBothWays): opens away from the player")
    door("cafe_door_staffroom", "Cafe_Door_Plain", C.X_CORR_E, C.Y_SIDE_DOOR0 + 0.02, (0, 1), (1, 0), probeSides=STAFF_PROBE,
         note="corridor -> staff room (y 11.55-12.40), swings into the staff room")
    door("cafe_door_back", "Cafe_Door_Back", C.BACK_DOOR_X0 + 0.01, Y1 + C.WALL_T / 2, (1, 0), (0, 1), locked=True, keyItemId="back_door_key",
         lockedPrompt="Locked", inBake=True, probeSides=round(BACK_PROBE_OUT - Y1 - C.WALL_T / 2, 3),
         note="back door to the yard and the side passage, hinged on the NE jamb; key in locker 3 (items.json back_door_key). inBake: shut in the bake, "
              "or the lamp over it lights the corridor's floor through the opening (FR-492)")
    door("cafe_door_wc", "Cafe_Door_WC", 8.32, C.Y_TOILET_LOBBY, (1, 0), (0, 1), note="standard WC, swings into the WC")
    door("cafe_door_upstairs", "Cafe_Door_Upper", C.UPPER_DOOR_X1, C.DEPTH + 0.03, (-1, 0), (0, 1), hz=C.FLOOR2, locked=True, keyItemId="",
         lockedPrompt="Locked", note="upper-floor office door on the external stair's landing (review A4; office not modelled): always locked")
    door("cafe_gate_side", "Cafe_Gate_Side", 13.40, 0.25, (-1, 0), (0, 1), hz=0.0, hz_street=True,
         note="side-passage gate (CD§2); unlocked, closed at start in every scene")
    # ---- lockers 1-6 (CD§3.3, §7): hinge on the +x side, the door swings out towards the room (-y)
    for k in range(6):
        x = 5.9 + k * 0.3
        d = door("cafe_locker_%d" % (k + 1), "Cafe_Locker_Door_Blank" if k == 2 else "Cafe_Locker_Door", x + 0.295, Y1 - 0.5 - 0.012,
                 (-1, 0), (0, -1), hz=0.09)
        if k != 2:
            d["locked"] = True
            d["lockedPrompt"] = "Locked"
            d["note"] = "a colleague's locker (locked, no key)"
        else:
            d["note"] = "the player's locker (blank name strip): apron + back-door key inside"
    # ---- fridge doors
    door("cafe_fridge_milk", "Cafe_Fridge_Door_Milk", 1.56, 3.62, (0, 1), (-1, 0), hz=0.09, note="under-counter milk fridge, staff side")
    door("cafe_fridge_kitchen", "Cafe_Fridge_Door_Tall", 1.02, 11.98, (0, -1), (1, 0), hz=0.06, note="kitchen 2-door fridge, right door")

    # ---- sliding
    ymid = (C.Y_SIDE_DOOR0 + C.Y_SIDE_DOOR1) / 2
    it.append({"id": "cafe_door_kitchen", "type": "DoorSliding", "kit": "Cafe_Door_Slide", "local": [C.X_CORR0 + 0.025, ymid, 0.01],
               "pos": U(C.X_CORR0 + 0.025, ymid, 0.01), "facing": B(1, 0), "openOffset": wvec(0, 1, scale=0.88),
               "locked": False, "keyItemId": "", "verb": "Use",
               "note": "corridor -> kitchen (review D1): sliding leaf on the corridor face, parks towards the back door (y 12.4-13.3)"})
    it.append({"id": "cafe_door_wc_acc", "type": "DoorSliding", "kit": "Cafe_Door_WCSlide", "local": [10.65, C.Y_TOILET_LOBBY - PT / 2 - 0.022, 0.01],
               "pos": U(10.65, C.Y_TOILET_LOBBY - PT / 2 - 0.022, 0.01), "facing": C.F_STREET, "openOffset": wvec(-1, 0, scale=0.95),
               "locked": False, "keyItemId": "", "verb": "Use", "note": "accessible WC, slides NE along the lobby wall"})
    # ---- automatic doors (sensor = the AutoDoor object; leaves move by openOffset in world space)
    it.append({"id": "cafe_door_outer", "type": "AutoDoor", "sensor": U(11.0, 0.1, 0.0), "radius": 1.4, "duration": 0.8, "locked": False,
               "leaves": [{"kit": "Cafe_AutoDoor_Leaf", "local": [11.0, 0.10, 0.0], "pos": U(11.0, 0.10, 0.0), "facing": C.F_STREET,
                           "openOffset": wvec(-1, 0, scale=1.0)}],
               "night": {"locked": True}, "note": "outer automatic door, single leaf sliding NE behind the fixed glass (plan change)"})
    it.append({"id": "cafe_door_inner", "type": "AutoDoor", "sensor": U(10.85, 1.86, 0.0), "radius": 1.2, "duration": 0.8, "locked": False,
               "leaves": [{"kit": "Cafe_Door_Inner", "local": [10.85, 1.86, 0.01], "pos": U(10.85, 1.86, 0.01), "facing": C.F_STREET,
                           "openOffset": wvec(-1, 0, scale=1.0)}],
               "night": {"locked": True}, "note": "inner 風除室 door, single leaf sliding NE behind the glass screen"})

    # ---- drawers (front faces the pull direction)
    it.append({"id": "cafe_drawer_register", "type": "Drawer", "kit": "Cafe_Drawer_Till", "local": [1.575, 2.6, 0.71], "pos": U(1.575, 2.6, 0.71),
               "facing": B(-1, 0), "openOffset": wvec(-1, 0, scale=0.3), "verb": "Open", "night": {"startOpen": True},
               "note": "till drawer under the register; night: open and empty (CD§6)"})
    for k, y in enumerate((5.0, 5.55, 6.1)):
        it.append({"id": "cafe_drawer_bar_%d" % (k + 1), "type": "Drawer", "kit": "Cafe_Drawer_Bar", "local": [0.675, y, 0.56],
                   "pos": U(0.675, y, 0.56), "facing": B(1, 0), "openOffset": wvec(1, 0, scale=0.32), "verb": "Open",
                   "note": ("cutlery", "napkins", "paper filters")[k]})

    # ---- switches (CD§7: 3 switches, Mixed lights 1-3; review A6: on the corridor side just past the staff door, x 4.70 face).
    # Night: closed and dark, every switch starts off (CD§6 night route: back door -> corridor -> switches).
    for k in range(3):
        y = 10.85 + k * 0.1
        it.append({"id": "cafe_switch_%d" % (k + 1), "type": "LightSwitch", "kit": "Cafe_Switch", "local": [C.X_CORR1 - 0.012, y, 1.19],
                   "pos": U(C.X_CORR1 - 0.012, y, 1.19), "facing": B(-1, 0), "on": True, "lights": ["mixed_%d" % (k + 1)],
                   "fixtures": [["fix_strip"], ["fix_kitchen_1", "fix_kitchen_2"], ["fix_staff"]][k], "verb": "Use",
                   "night": {"on": False}, "note": ("bar strip", "kitchen", "staff room")[k]})

    # ---- save point
    it.append({"id": "cafe_save_bench", "type": "SavePoint", "kit": "Cafe_Bench_Staff", "local": [7.56, 12.15, 0.0], "pos": U(7.56, 12.15, 0.0),
               "facing": round((B(0, 1) + 90.0) % 360.0, 3), "placeName": "Café staff room", "verb": "Use",
               "note": "bench along the toilet wall (its length along local y)"})

    # ---- readables (Inspectable, English transcript on R; texts are our own placeholders)
    # review D2: shift board on the west wall past the door (y 12.55-13.17); notice board on the toilet-side wall above the bench
    xs = C.X_STAFF_E - PT / 2
    it.append({"id": "cafe_shift_board", "type": "Inspectable", "kit": "Cafe_Board_Shift", "local": [C.X_CORR_E + PT / 2, 12.86, 1.25],
               "pos": U(C.X_CORR_E + PT / 2, 12.86, 1.25), "facing": B(1, 0), "verb": "Read",
               "title": "シフト表  Shift rota",
               "transcript": "Shift rota, August, week 3 (10-16 Aug). Manager Saeki; staff Miyashita, Higashi, Onodera, Hori, and a last line "
                             "\"(new)\" - you: late, late, off, B, B, off, B. Early 6:30-15:00, middle 10:00-19:00, late 14:00-21:45. "
                             "Obon (13-16 August): short hours 10:00-19:00, shifts A 9:30-15:00 and B 13:00-19:45. (placeholder)"})
    it.append({"id": "cafe_notice_board", "type": "Inspectable", "kit": "Cafe_Board_Notice", "local": [xs, 12.15, 1.25],
               "pos": U(xs, 12.15, 1.25), "facing": B(-1, 0), "verb": "Read",
               "title": "連絡ボード  Notice board",
               "transcript": "Four pinned notes. Sales target this month: 6.2 million yen, +4% on last month, 30 cream sodas a day. "
                             "Hygiene: wash hands every hour, log the fridge temperatures morning and evening, call in sick before your shift. "
                             "Lost property: a long black umbrella (8/9), a blue handkerchief (8/11), a paperback (8/12), kept in the box in "
                             "the staff room. Rubbish: the contractor collects Mon/Wed/Fri, out in the stocker behind the shop by 8 a.m.; cardboard on Thursdays, tied; used oil in a can, separately. (placeholder)"})
    it.append({"id": "cafe_staff_notice", "type": "Inspectable", "kit": "Cafe_Paper_Notice", "local": [xs - 0.02, 12.36, 1.42],
               "pos": U(xs - 0.02, 12.36, 1.42), "facing": B(-1, 0), "verb": "Read", "canKeep": True, "itemId": "staff_notice",
               "title": "スタッフへのお知らせ  Staff notice", "transcript": "@items", "note": "pinned over the board; keepable (items.json staff_notice)"})
    it.append({"id": "cafe_closing_list", "type": "Inspectable", "kit": "Cafe_Clipboard", "local": [C.X_CORR1, 11.33, 1.15],
               "pos": U(C.X_CORR1, 11.33, 1.15), "facing": B(-1, 0), "verb": "Read",
               "title": "閉店作業チェックリスト  Closing checklist",
               "transcript": "Closing checklist. 1 A-board inside, plaque to CLOSED. 2 Showcase food into the fridge. 3 Backflush the "
                             "espresso machine, soak the portafilters. 4 Clean the grinders. 5 Siphon cloth filters into water, in the fridge. "
                             "6 Drain the dishwasher, clean its filter. 7 Wipe tables, chairs up, clean the floor. 8 Check the toilets, refill paper. "
                             "9 Sort the rubbish, out to the stocker. 10 Close the till, daily report, cash to the safe. 11 Gas valve, "
                             "fridge temperatures. 12 Shutters down, lights off. 13 Set the alarm, lock the back door. (placeholder)"})
    it.append({"id": "cafe_newspaper", "type": "Inspectable", "kit": "Cafe_Newspaper", "local": [10.75, 8.95, 0.42], "pos": U(10.75, 8.95, 0.42),
               "facing": B(-1, 0), "verb": "Read", "title": "埼玉地域新報  Local newspaper",
               "transcript": "A local paper, Monday 11 August. Obon traffic on Route 122, a heat warning, the "
                             "Iwatsuki doll festival dates. (placeholder)"})
    it.append({"id": "cafe_menu", "type": "Inspectable", "kit": "Cafe_MenuBooklet", "local": [11.55, 3.25, 1.0], "pos": U(11.55, 3.25, 1.0),
               "facing": B(1, 0), "verb": "Read", "title": "メニュー  Menu",
               "transcript": "Blend coffee 380 / 430 / 480 yen, siphon coffee 580, café latte 450, cream soda 650, Napolitan 980, "
                             "pizza toast 680. Morning set 7:00-11:00: toast and a boiled egg for the price of the drink. (placeholder)"})
    # ---- pickables (PickupItem, items.json)
    it.append({"id": "cafe_apron", "type": "PickupItem", "kit": "Cafe_Apron", "local": [6.65, Y1 - 0.25, 0.78], "pos": U(6.65, Y1 - 0.25, 0.78),
               "facing": C.F_STREET, "itemId": "apron", "inspectFirst": True, "verb": "Use", "note": "hangs in locker 3, below the shelf"})
    it.append({"id": "cafe_keyring", "type": "PickupItem", "kit": "Cafe_Keyring", "local": [6.65, Y1 - 0.3, 1.40], "pos": U(6.65, Y1 - 0.3, 1.40),
               "facing": C.F_STREET, "itemId": "back_door_key", "inspectFirst": True, "verb": "Use", "note": "on the shelf of locker 3"})
    it.append({"id": "cafe_order_slip", "type": "PickupItem", "kit": "Cafe_OrderSlip", "local": [1.85, 2.05, 0.92], "pos": U(1.85, 2.05, 0.92),
               "facing": B(-1, 0), "itemId": "order_slip", "inspectFirst": True, "verb": "Use", "scenes": ["night"],
               "note": "on the work top by the pick-up (written 20:12: night only)"})
    it.append({"id": "cafe_receipt", "type": "PickupItem", "kit": "Cafe_Receipt", "local": [1.8, 2.95, 0.92], "pos": U(1.8, 2.95, 0.92),
               "facing": B(-1, 0) + 20.0, "itemId": "receipt", "inspectFirst": True, "verb": "Use", "scenes": ["night"],
               "note": "by the register after closing (receipt time 20:47: night only)"})
    for d in it:
        d.setdefault("scenes", ALL)
    for d in it:
        if d.get("hz_street"):
            d.pop("hz_street")
            d["pos"] = [d["pos"][0], round(d["pos"][1] - C.FFL + 0.05, 4), d["pos"][2]]    # passage slab top (outside works, y 0.05)
    return it


# ================================================================================================ static kit placements
CURTAIN_X, POST_X = (2.10, 6.00, 9.90), (0.15, 4.05, 7.95, 11.85)      # middle of the curtains and posts of the front shutter (FR-493)
PULLED = 1                 # the chair on the +y side of the first two-top


def props():
    pr = []

    def P(id_, kit, x, y, z, facing, scenes=ALL, roll=0.0, **kw):
        d = {"id": id_, "kit": kit, "local": [round(x, 4), round(y, 4), round(z, 4)], "pos": U(x, y, z), "facing": round(facing % 360.0, 3), "scenes": scenes}
        if roll:
            d["roll"] = roll
        d.update(kw)
        pr.append(d)
        return d

    # ---- chairs: day / evening on the floor, night upside down on the tables (CD§6)
    chairs = []      # (kit, table centre, table half-depth along d, d (unit local dir table -> chair), lateral sign)
    for (tx, ty) in C.TWO_TOPS:
        chairs.append(("Cafe_Chair_Bentwood", (tx, ty), 0.3, (0, -1), -1))
        chairs.append(("Cafe_Chair_Bentwood", (tx, ty), 0.3, (0, 1), 1))
    for (dx, dy, lat) in ((-1, 0, -1), (1, 0, 1)):
        for oy in (-0.3, 0.3):
            chairs.append(("Cafe_Chair_Plywood", (C.FOUR_TOP[0], C.FOUR_TOP[1] + oy), 0.375, (dx, dy), lat if oy < 0 else -lat))
    for k, (tx, ty) in enumerate(C.BANQ_TABLES):
        chairs.append(("Cafe_Chair_Bentwood" if k == 1 else "Cafe_Chair_Plywood", (tx, ty), 0.3, (0, 1), 1))
    for n, (kit, (tx, ty), hd, (dx, dy), lat) in enumerate(chairs):
        f = B(-dx, -dy)                                             # the sitter looks at the table
        cx, cy = tx + dx * (hd + 0.22), ty + dy * (hd + 0.22)
        if n == PULLED:                                             # IN-14: somebody just got up from the first table: 25 cm back, turned 20 degrees
            P("chair_%02d" % (n + 1), kit, cx + dx * 0.25 + 0.06, cy + dy * 0.25, 0.0, f + 20.0, scenes=OPEN)
        else:
            P("chair_%02d" % (n + 1), kit, cx, cy, 0.0, f, scenes=OPEN)
        # night: seat on the table top, the back hanging over this chair's own edge, shifted sideways so pairs do not collide
        px, py = -dy, dx
        off = hd + 0.02 - 0.21
        sx = 0.2 * lat if hd < 0.35 else 0.0
        nx, ny = tx + dx * off + px * sx, ty + dy * off + py * sx
        P("chair_%02d_night" % (n + 1), kit, nx, ny, TABLE_H + 0.46 + 0.002, f, scenes=["night"], roll=180.0)

    # ---- street side
    P("aboard", "Cafe_ABoard", 6.2, -0.6, -C.FFL + 0.15, C.F_STREET, scenes=OPEN)          # on the pavement (top 0.15)
    # review A7: the plaque hangs on a cord from the door head, inside the outer leaf's track (y 0.24), seen through the door glass
    P("plaque_open", "Cafe_Plaque_Open", 11.0, 0.24, 2.29, C.F_STREET, scenes=OPEN)
    P("plaque_closed", "Cafe_Plaque_Closed", 11.0, 0.24, 2.29, C.F_STREET, scenes=["night"])
    # summer street dressing (review B7): two のぼり on the pavement, a 氷 flag under the awning, a 風鈴 at the door (open scenes)
    P("nobori_morning", "Cafe_Nobori_Morning", 2.4, -0.75, -C.FFL + 0.15, C.F_STREET, scenes=OPEN)
    P("nobori_soda", "Cafe_Nobori_Soda", 7.55, -0.75, -C.FFL + 0.15, C.F_STREET, scenes=OPEN)
    P("kori_flag", "Cafe_KoriFlag", 1.6, -0.97, 2.4, C.F_STREET, scenes=OPEN)
    P("furin", "Cafe_Furin", 11.75, -0.22, C.FASCIA0, C.F_STREET, scenes=OPEN)
    # the front shutter (FR-493): three curtains and four posts, each its own thing with its own collider, so one can be up while the others are down.
    # The posts stand in line with the mullions at x 4.05 and 7.9, clear of the door (10.5-11.5), 8 cm deep: the pavement keeps its width
    for k, x in enumerate(CURTAIN_X):
        P("shutter_front_%d" % (k + 1), "Cafe_RollCurtain_%d" % (k + 1), x, -0.035, 0.0, C.F_STREET, scenes=["night"])
    P("shutter_name", "Cafe_PaintedName", CURTAIN_X[1], -0.035, 0.0, C.F_STREET, scenes=["night"])          # belongs to curtain 2
    for k, x in enumerate(POST_X):
        P("shutter_post_%d" % (k + 1), "Cafe_RollPost", x, -0.035, 0.0, C.F_STREET, scenes=["night"])
    P("shutter_side", "Cafe_Shutter_Side", C.WIDTH + 0.12, 4.5, 0.12, C.F_SW, scenes=["night"])
    # ---- night floor: wet strips and the caution sign (CD§6)
    for k, (x, y) in enumerate(((4.0, 4.2), (5.9, 4.2), (7.9, 3.9), (9.8, 4.6))):
        P("wet_%d" % (k + 1), "Cafe_WetStrip_Decal", x, y, 0.0, C.F_STREET + (k % 2) * 4.0, scenes=["night"])
    P("caution", "Cafe_CautionSign", 9.6, 2.6, 0.0, B(1, -1), scenes=["night"])
    # ---- switch fixtures (lit in every scene; the switches turn them off)
    P("fix_strip", "Cafe_Fixture_Strip", 0.42, 4.1, 1.745, (B(0, 1) + 90.0) % 360.0)
    P("fix_kitchen_1", "Cafe_Fixture_Panel", 1.25, 11.55, C.CEIL_LOW, C.F_STREET)
    P("fix_kitchen_2", "Cafe_Fixture_Panel", 2.45, 12.9, C.CEIL_LOW, C.F_STREET)
    P("fix_staff", "Cafe_Fixture_Panel", 6.3, 12.2, C.CEIL_LOW, C.F_STREET)
    # corridor motion-sensor bulkhead (review D5): its Realtime light is cafe_corr_sensor
    P("fix_corr_sensor", "Cafe_Fixture_Sensor", 4.15, 12.2, C.CEIL_LOW, C.F_STREET)
    # ---- the kitchen fridge's other door (static, cafe_fridge_kitchen opens): from the middle to the guest-room side, front into the room. It hung
    # inside out, gasket to the room (C4E-2, FR-584): one kit cannot serve both leaves
    P("fridge_kitchen_left", "Cafe_Fridge_Door_Tall_L", 1.02, 11.40, 0.06, B(1, 0))
    return pr


CLOCK_ENDS = {"bar": 24.0, "guests": 24.0, "kitchen": 6.8, "staff": 5.6}        # metres up to which the hands are drawn; behind walls as the Small_* things there


def clocks():
    """The hands of the wall clocks (C5D-6, FR-633): the middle of the face, the way it looks (compass bearing), the radius of the face. GameAssembler.CafeClocks
    puts two thin bars there and Game.StationClock turns them to the game's clock, in every state of the café."""
    out = []
    for id_, (at, axis, r, *_) in C.CLOCKS.items():
        s = 1 if axis[0] == "+" else -1; d = (s, 0) if axis[1] == "x" else (0, s)
        p = [round(at[0] + d[0] * C.CLOCK_FACE, 4), round(at[1] + d[1] * C.CLOCK_FACE, 4), at[2]]
        out.append({"id": "clock_" + id_, "local": p, "pos": U(*p), "facing": round(B(*d), 3), "face": round(r - C.CLOCK_RIM, 4), "drawTo": CLOCK_ENDS[id_]})
    return out


# ================================================================================================ lights
TOILET_LIGHTS = [(9.0, 11.2), (10.7, 11.2), (8.78, 12.8), (10.7, 12.8)]


def lights():
    """Café lights (CD§6; review D4, D5). Gamma, Built-in, baked: guest lights are Baked (evening / day scenes only); the 3 switch
    lights are the café's only Mixed lights (every scene; at night they start switched off and bake no bounce, so the closed café
    is dark but for the exit signs); the corridor motion-sensor light is Realtime (not Mixed: the café keeps 3 Mixed lights, and a
    small Realtime spot with hard shadows costs one per-pixel light only where the player is). Values are first values for the
    lead's bake (target: evening walk mean low-to-mid 20s of 255 after the x1.3 gain)."""
    L = []

    def add(id_, x, y, z, color, rng, inten, mode="Baked", scenes=OPEN, kind="Point", switch=0, spot=None, shadows="Soft", **kw):
        d = {"id": id_, "type": kind, "local": [x, y, z], "pos": U(x, y, z), "color": color, "range": rng, "intensity": inten,
             "mode": mode, "scenes": scenes, "switch": switch, "shadows": shadows}
        if spot:
            d["spotAngle"], d["direction"] = spot
        d.update(kw)
        L.append(d)

    def down(angle):
        return (angle, [0.0, -1.0, 0.0])

    def aim(x, y, z, tx, ty, tz, angle):
        dv = wvec(tx - x, ty - y, tz - z)
        ln = math.sqrt(sum(c * c for c in dv))
        return (angle, [round(c / ln, 4) for c in dv])

    # Graphics loop r1 (IN-2, IN-4, IN-5; FR-212): one even carpet of light became islands. The 12 cans (review D4) are spots over the tables, the
    # queue and the way in. They cast soft shadows again: C2-B M5 took them away because of blotches, and those came from lightmap pages of 0.1 to
    # 1 texel per metre, which cafe_lightmap.py ended.
    for k, (x, y, angle, inten) in enumerate(C.DOWN):
        add("down_%02d" % (k + 1), x, y, 2.93, K2700, 4.5, inten, kind="Spot", spot=down(round(angle * SOFT_CONE, 1)), inner=SOFT_INNER, radius=0.03)
    for k, y in enumerate((1.6, 2.95, 4.3, 5.65)):                                              # track over the work top
        add("track_%d" % (k + 1), 2.25, y, 2.99, K3000, 4.0, 1.0, kind="Spot", spot=aim(2.25, y, 2.99, 1.75, y, 0.92, 52.0), radius=0.03)
    # the counter: LED line under the ledge (four spots down the slats), the glow of the menu boards on the ledge, the lit pastry case
    for k, y in enumerate((1.8, 3.4, 5.0, 6.5)):
        add("counter_%d" % (k + 1), 2.50, y, 1.0, K2700, 1.8, 1.9, kind="Spot", spot=aim(2.5, y, 1.0, 2.42, y, 0.0, 120.0), shadows="None")      # 2.2 -> 1.9: the queue floor was the brightest of the room (FR-722)
    add("menu_glow", 2.0, 3.62, 2.2, K3000, 4.0, 0.7, kind="Area", spot=aim(2.0, 0, 2.2, 2.45, 0, 1.1, 0.0), size=[5.2, 0.5])
    add("pastry", 2.36, 1.6, 1.45, K3000, 1.3, 0.9, shadows="None")
    # the siphon corner: pendants, their glow on the ceiling, the burners, the LED lines under the cup shelves
    for k, y in enumerate((7.8, 8.6, 9.4)):                # review C2-B M3: 0.5 / 2.5 -> 0.8 / 3.0, so the cup wall (x 0.2-0.4) is lit
        add("siphon_%d" % (k + 1), 2.2, y, 1.84, K2700, 3.0, 0.9, radius=0.05)
        add("siphon_up_%d" % (k + 1), 2.2, y, 2.16, K2700, 1.2, 0.3, shadows="None")
    for k, y in enumerate((7.8, 8.4, 9.0)):
        add("burner_%d" % (k + 1), 1.91, y, 1.08, [1.0, 0.5, 0.2], 0.8, 0.25, shadows="None")
    for k, (y, z) in enumerate(((8.1, 1.84), (9.6, 1.84), (8.1, 2.14), (9.6, 2.14))):
        add("shelf_%d" % (k + 1), 0.43, y, z, K2700, 1.2, 0.9, kind="Spot", spot=down(140.0), shadows="None")
    # window tables: what a passer-by sees through the glass; the plants beside them
    for k, (x, y) in enumerate(C.BANQ_TABLES):
        add("banquette_%d" % (k + 1), x, y, 1.45, K2400, 2.8, 1.2, radius=0.05)
    for k, (x, y) in enumerate(((2.68, 0.5), (9.7, 0.4))):
        add("plant_%d" % (k + 1), x, y + 0.9, 2.9, K3000, 3.6, 0.8, kind="Spot", spot=aim(x, y + 0.9, 2.9, x, y, 0.8, 40.0), radius=0.03)
    # booths: a warm pool on each marble table, a faint one on the ceiling
    for k, x in enumerate(C.BOOTH_X):
        if k == C.DEAD_BOOTH:
            continue
        add("booth_%d" % (k + 1), x, C.BOOTH_Y, 1.42, K2400, 2.8, 1.3, radius=0.05)
        add("booth_up_%d" % (k + 1), x, C.BOOTH_Y, 1.98, K2400, 1.2, 0.25, shadows="None")
    for k, x in enumerate((4.75, 6.35, 7.95)):                                                 # grazes the walnut ends with their number plates
        add("aisle_%d" % (k + 1), x, 7.75, 2.3, K2700, 3.2, 0.9, kind="Spot", spot=aim(x, 7.75, 2.3, x, 8.95, 0.6, 62.0 * SOFT_CONE), inner=SOFT_INNER, radius=0.03)
    # the back bar: a wash down the oak slats, the brightest wall behind the counter and what the shop window shows of the room
    for k, y in enumerate((1.5, 3.0, 4.5, 6.0)):
        add("slats_%d" % (k + 1), 0.95, y, 2.95, K2700, 4.0, 1.5, kind="Spot", spot=aim(0.95, y, 2.95, 0.25, y, 1.2, 70.0), radius=0.03)
    for k, x in enumerate((6.35, 7.95)):
        add("sconce_%d" % (k + 1), x, YS - 0.2, 1.66, K2400, 1.8, 0.45)
    add("floorlamp", 11.55, 10.3, 1.36, K2400, 3.6, 1.7, radius=0.05)
    add("floorlamp_up", 11.55, 10.3, 1.72, K2400, 1.8, 0.9, shadows="None")
    add("tv", 11.27, YS - 0.3, 1.93, [0.62, 0.76, 1.0], 2.2, 0.25, shadows="None")
    for k, y in enumerate((2.8, 4.5, 6.2)):
        add("window_%d" % (k + 1), 11.45, y, 2.14, K2700, 3.2, 0.8, kind="Spot", spot=down(110.0))   # 0.5 -> 0.8 (M7)
    for k, (x, y) in enumerate(TOILET_LIGHTS):
        add("toilet_%d" % (k + 1), x, y, 2.4, K3000, 2.5, 0.5)
    # the shop window: showcase, lamps in the window head onto the pavement, the back door's bulkhead lamp in the yard
    add("showcase", 8.65, 0.35, 1.6, COOL, 1.6, 1.8)                                            # 0.3 -> 0.6 (M7) -> 1.2 (IN-2)
    for k, (x, z) in enumerate(((2.1, 2.5), (5.4, 2.5), (9.95, 2.9))):
        add("head_%d" % (k + 1), x, -0.3, z, K2700, 6.0, 2.2, kind="Spot", spot=aim(0, -0.3, z, 0, -1.6, 0.0, 120.0), shadows="None")
    # IN-9; FR-492: it burns on after closing time, at a third, the only light of the yard then (its body: IW_Cafe_LightBack_Night)
    add("back_lamp", (C.BACK_DOOR_X0 + C.BACK_DOOR_X1) / 2, C.DEPTH + 0.2, 2.3, K2700, 4.0, 0.8, scenes=["evening", "night", "night_open"],
        night={"intensity": BACK_LAMP_SHUT, "bounceIntensity": LATE_BOUNCE_OUT})
    add("yard_lamp", 7.95, C.DEPTH + 0.22, 2.2, K2700, 4.6, 0.6, scenes=["evening", "night_open"], radius=0.05)      # FR-354: over the meters, where the crew sits
    # review C2-B m6: the fascia sign box's spill on the upper tile (the front faces SE, away from the dusk sun, so only the ambient lit
    # the mosaic and it read brown). Two small Baked points just above the fascia, open scenes only.
    for k, x in enumerate((3.5, 8.5)):
        add("fascia_wash_%d" % (k + 1), x, -0.45, 3.85, K3000, 3.0, 0.3, shadows="None")
    add("vestibule", 11.0, 1.0, 2.55, K2700, 3.0, 0.4, kind="Spot", spot=down(90.0))            # 風除室 (review D5)
    # review C2-B M8: range 1.5 -> 3.5, 0.15 -> 0.3: a faint green pool under each 誘導灯, so the night route reads without a torch
    dark = lambda **kw: {"bounceIntensity": 5.0, **kw}                                       # the night bake keeps a tenth of the bounce: give it back indoors
    # by day the sky comes in through the big windows as soft light (the bake lets almost none of the sky through the opening): baked panels just inside
    DAYSKY = [0.80, 0.90, 1.0]
    for k, x in enumerate((3.2, 6.4)):
        add("day_front_%d" % (k + 1), x, 0.45, 1.75, DAYSKY, 9.0, 0.9, scenes=["day"], kind="Area", spot=aim(x, 0.45, 1.75, x, 4.5, 0.6, 0.0), size=[3.0, 1.3])
    add("day_side", 11.55, 4.4, 1.75, DAYSKY, 9.0, 0.9, scenes=["day"], kind="Area", spot=aim(11.55, 4.4, 1.75, 7.8, 4.4, 0.6, 0.0), size=[4.2, 1.3])
    add("exit_front", 10.9, 2.0, 2.78, GREEN, 3.5, 0.3, scenes=ALL, night=dark(intensity=0.5))
    add("corridor", 4.15, 12.2, 2.3, K3500, 3.4, 0.4, shadows="None")                       # FR-353: the lamp's glow on the walls; its cone alone left everything above the dado to the exit sign
    add("exit_back", 4.15, Y1 - 0.15, 2.2, GREEN, 3.5, 0.11, scenes=ALL, night={"bounceIntensity": 2.5, "intensity": 0.26})     # the walls are close: more turned the corridor into a green box
    # IN-5: the closed café has small lights of its own. The street lamp through the pipe grille of the side window lays long bars over floor and
    # tables; the pastry case hums on standby; the monitor of the cameras; the insect lamp in the kitchen.
    # FR-356: three narrow cones that fit the opening (z 0.12 to 3.0, seen from the lamp 28 to 59 degrees down). One wide cone also lit the wall above it.
    for k, y in enumerate((3.05, 4.5, 5.95)):
        add("night_street_%d" % (k + 1), 14.6, y, 4.4, [1.0, 0.80, 0.56], 13.0, 1.6, kind="Spot", spot=aim(14.6, y, 4.4, 12.0, y, 1.93, 31.0), scenes=["night"], radius=0.04,
            night=dark(bounceIntensity=(5.8, 4.8, 2.9)[k]))      # the one beside the step of the ceiling threw its light up to the beams, brighter than its own patch on the floor (FR-725)
    add("night_pastry", 2.05, 1.6, 1.4, [0.80, 0.90, 1.0], 3.2, 0.5, scenes=["night"], shadows="None", night=dark())
    add("night_monitor", 7.2, 11.3, 1.05, [0.55, 0.70, 1.0], 3.0, 0.24, scenes=["night"], night={"bounceIntensity": 2.5})
    add("night_insect", 3.0, Y1 - 0.2, 2.2, [0.58, 0.52, 1.0], 3.0, 0.26, scenes=["night"], night=dark())
    # its light through the pass window onto the siphon bar: a lamp close behind the opening, so the cone misses the kitchen wall. It lies along the bar and not on the
    # floor: there it was a violet field with the sharp edge of the sill, and no lamp in sight that could make it (judges on in_behindbar, FR-723)
    add("night_pass", 1.05, YS + 0.75, 1.52, [0.62, 0.58, 1.0], 6.0, 1.1, scenes=["night"], kind="Spot", spot=aim(1.0, YS + 0.75, 1.52, 1.95, 8.3, 1.2, 26.0), inner=SOFT_INNER, radius=0.05, night=dark())
    # the three Mixed lights = the switches (CD§6). Night: switched off (LightSwitch night override) and no baked bounce.
    # the closed café by night, a wall switch turned on: no bounce is baked there, and the night's gain is 2.0, not 1.3 (§10.5). At the evening's
    # intensity what a lamp hits directly stood half as high again as in the evening: 1.25 x 2.0 (FR-497, R4 light unsure 1). LATE = 1.3 / 2.0
    def night_mixed(i):
        return {"bounceIntensity": 0.0, "intensity": round(i * LATE, 3)}
    add("mixed_1", 0.8, 4.1, 1.6, K3500, 4.5, 0.8, mode="Mixed", scenes=ALL, switch=1, night=night_mixed(0.8))
    # review C2-B M7: the back of house paid for the front glow (mixed_2 1.0 -> 0.8, mixed_3 0.9 -> 0.7)
    # FR-352/353: 0.8 -> 1.25 (range 4.5 -> 5.5) and 0.7 -> 1.1: a kitchen in use is the brightest room of a shop; what a person does there has to be seen
    # C5D-2 (FR-629): those two were tuned on quick bakes. The full bake gives a small white room a fifth more bounce: in_kitchen 87 of 255 and in_staff 54
    # in the evening (wanted: 74 and 45), and the hatch was the brightest thing behind the siphon bar. 1.25 -> 1.05, 1.1 -> 0.92
    add("mixed_2", 1.8, 12.2, 2.35, K5000, 5.5, 1.05, mode="Mixed", scenes=ALL, switch=2, night=night_mixed(1.05))
    add("mixed_3", 6.3, 12.2, 2.35, K5000, 3.8, 0.92, mode="Mixed", scenes=ALL, switch=3, night=night_mixed(0.92))
    # corridor motion-sensor light (review D5): Realtime, small range, hard shadows (no bleed through the thin partitions). On in
    # the open scenes; off at night until the game's sensor logic (a MotionLight component, requested from the lead) switches it,
    # e.g. 1-2 s after the player enters the trigger box below.
    add("cafe_corr_sensor", 4.15, 12.2, 2.42, K3500, 3.2, 0.7, mode="Realtime", scenes=ALL, kind="Spot", spot=down(110.0),
        shadows="Hard", night={"enabled": False, "intensity": 0.455}, fixture="fix_corr_sensor",
        trigger={"center": U(4.15, 12.23, 0.9), "localCenter": [4.15, 12.23, 0.9], "size": [1.1, 1.8, 3.14], "yaw": C.FACING, "delay": 1.2,
                 "note": "corridor x 3.60-4.70, y 10.66-13.80 (size is local x, height, local y; rotate by the café facing)"})
    for d in L:
        if "night_open" in d["scenes"]:
            d["night_open"] = {"intensity": round(d["intensity"] * LATE_WHITE.get(d["id"], LATE), 3)}
            if d["mode"] != "Realtime":
                outside = d["local"][1] < 0.0 or d["local"][1] > 14.0
                d["night_open"]["bounceIntensity"] = LATE_BOUNCE_OUT if outside else LATE_BOUNCE
        if d["id"] in DAY_LOW:
            d["day"] = {"intensity": round(d["intensity"] * (0.2 if d["id"].startswith("window_") else 0.6), 3)}      # the counter by the window lies in the sun: with its lamps on top of that it was white (FR-735)
    return L


# ================================================================================================ pictures of the lamps
def lamp_images():
    """The lamp bodies for the shaders of polished things and window glass (IwRoomLamps.cginc; graphics loop r2, FR-350): where cafe_geo / cafe_dress draw
    them, how bright they look (Gamma, before the picture's gain), and the rooms from which they can be seen. They light nothing. At most 40 per state.
    follow: the light (`lights()` id) that has to burn; cone: a can that shines straight down is a bright spot only for what lies in its beam."""
    out = []
    guest, kitchen = (0.0, 0.0, 12.05, YS), (0.1, YS, C.X_KITCHEN_E, 14.1)
    corridor, staff, wc = (C.X_KITCHEN_E, YS, C.X_CORR_E, 14.1), (C.X_CORR_E, YS, C.X_STAFF_E, 14.1), (C.X_STAFF_E, YS, 11.9, 14.1)

    def add(id_, x, y, z, radius, color, bright, box=guest, tube=None, cone=180.0, scenes=OPEN, follow=None):
        d = {"id": id_, "pos": U(x, y, z), "radius": radius, "color": [round(c * bright, 3) for c in color], "scenes": scenes, "box": [round(v, 3) for v in box]}
        if tube:
            d["tube"] = wvec(*tube)
        if cone < 180.0:
            d["cone"] = cone
        if follow:
            d["follow"] = follow
        out.append(d)

    for k, (x, y, angle, inten) in enumerate(C.DOWN):
        add("down_%02d" % (k + 1), x, y, 2.949, 0.055, K2700, 4.5, cone=angle + 14.0)
    add("pickup", 2.25, 6.1, 2.0, 0.11, K2700, 3.2, cone=150.0)
    for k, y in enumerate((7.8, 8.6, 9.4)):
        add("siphon_%d" % (k + 1), 2.2, y, 1.97, 0.09, K2700, 3.0)
    for k, x in enumerate(C.BOOTH_X):
        if k == C.DEAD_BOOTH:
            continue
        add("booth_%d" % (k + 1), x, C.BOOTH_Y, 1.62, 0.16, K2400, 2.4)
    for k, (x, y) in enumerate(C.BANQ_TABLES):
        add("banquette_%d" % (k + 1), x, y, 1.67, 0.10, K2400, 2.6)
    for k, y in enumerate((2.8, 4.5, 6.2)):
        add("window_%d" % (k + 1), 11.45, y, 2.2, 0.014, K2700, 2.2, tube=(0.0, 0.58, 0.0))     # a flat strip that shines down: from the side a line, not a tube of 7 cm (C4E-4, FR-586)
    add("floorlamp", 11.55, 10.3, 1.52, 0.17, K2400, 2.0)
    # the LED line under the ledge: seen from the floor and the panels in front of the counter only
    add("counter_line", 2.44, 4.1, 1.02, 0.009, K2400, 1.6, box=(2.44, 0.0, 6.0, YS), tube=(0.0, 3.08, 0.0))
    add("bar_strip", 0.42, 4.1, 1.744, 0.012, K3500, 3.0, box=(0.0, 0.9, 2.44, 7.3), tube=(0.0, 2.6, 0.0), scenes=ALL, follow="mixed_1")
    add("vestibule", 11.0, 1.0, 2.57, 0.06, K2700, 4.0, box=(10.1, 0.0, 12.05, 1.9), cone=130.0)
    # back of house: panels as short thick tubes
    for k, (x, y) in enumerate(((1.25, 11.55), (2.45, 12.9))):
        add("kitchen_%d" % (k + 1), x, y, C.CEIL_LOW - 0.02, 0.2, K5000, 2.2, box=kitchen, tube=(0.12, 0.0, 0.0), scenes=ALL, follow="mixed_2")
    add("staff", 6.3, 12.2, C.CEIL_LOW - 0.02, 0.2, K5000, 2.0, box=staff, tube=(0.12, 0.0, 0.0), scenes=ALL, follow="mixed_3")
    add("corr_sensor", 4.15, 12.2, C.CEIL_LOW - 0.07, 0.11, K3500, 2.4, box=corridor, scenes=ALL, follow="cafe_corr_sensor")
    for k, (x, y) in enumerate(TOILET_LIGHTS):
        add("toilet_%d" % (k + 1), x, y, C.CEIL_LOW - 0.01, 0.08, K3000, 3.0, box=wc)
    # what is left on after closing time, long and thin in the wet floor
    add("exit_front", 10.9, 1.95, 2.81, 0.09, [0.12, 0.85, 0.42], 1.5, box=(0.0, 1.9, 12.05, YS), tube=(0.2, 0.0, 0.0), scenes=["night"])      # only when all else is off: under burning lamps it was a green stain on the tiles beside a table (FR-721)
    add("exit_back", 4.15, Y1 - 0.02, 2.2, 0.09, [0.12, 0.85, 0.42], 1.2, box=corridor, tube=(0.2, 0.0, 0.0), scenes=ALL)
    add("insect", 3.0, Y1 - 0.082, 2.2, 0.02, [0.40, 0.33, 1.0], 1.6, box=kitchen, tube=(0.15, 0.0, 0.0), scenes=ALL)
    add("pastry_standby", 2.36, 1.6, 1.40, 0.012, [0.80, 0.90, 1.0], 0.9, tube=(0.0, 0.45, 0.0), scenes=["night"])
    for st in ALL:
        n = sum(st in d["scenes"] for d in out)
        assert n <= 40, "%d lamp pictures in state %s, the shader has room for 40" % (n, st)
    return out


# ================================================================================================ probes
def _aabb(x0, x1, y0, y1, z0, z1):
    pts = [U(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return [round((lo[i] + hi[i]) / 2, 3) for i in range(3)], [round(hi[i] - lo[i], 3) for i in range(3)]


def reflection_probes():
    out = []
    # review C2-B m1: a third probe for the back of house (kitchen, corridor, staff room, toilets), captured in the kitchen: without it
    # the kitchen panels and the stainless reflected the street probe's sky (red at dusk, blue at night)
    for id_, (x0, x1, y0, y1, z1), at in (("front", (0.2, 11.8, 0.12, 7.2, 3.3), (6.0, 3.6, 1.5)),
                                          ("back", (0.2, 11.8, 7.2, 10.6, 2.5), (6.0, 8.9, 1.3)),
                                          ("service", (0.2, 11.8, 10.6, 13.8, 2.5), (1.8, 12.2, 1.3))):
        c, s = _aabb(x0, x1, y0, y1, 0.0, z1)
        out.append({"id": "cafe_probe_" + id_, "pos": U(*at), "boxCenter": c, "boxSize": s, "boxProjection": False, "resolution": 128 if id_ == "service" else 256,
                    "note": "world-aligned AABB of the rotated room (the café is at 145 degrees), so box projection stays off"})
    return out


WALLS_X = [C.X_KITCHEN_E, C.X_CORR_E, C.X_STAFF_E, C.X_WC_SPLIT]      # partitions along y (behind YS)


# points of the grid that lie inside the counter, the back bar, the shelves or a bench: they bake black and darken what stands beside them (FR-608; cafe_faces.py looks)
BURIED = ({(x, y, 0.5) for x in (0.6, 2.1) for y in (0.6, 2.05, 3.5, 4.95, 6.4, 7.85, 9.3)} | {(0.6, 2.05, 1.3), (2.1, 2.05, 1.3), (0.6, 13.65, 0.5), (0.6, 13.65, 1.3)}
          | {(8.1, 0.6, 1.3), (11.1, 7.85, 0.5), (5.1, 13.65, 0.5)})


def light_probes():
    pts = []
    zs = (0.5, 1.3, 2.2)
    xs = [0.6 + 1.5 * k for k in range(8)]                    # 0.6 .. 11.1
    ys = [0.6 + 1.45 * k for k in range(10)]                  # 0.6 .. 13.65
    for y in ys:
        for x in xs:
            if abs(y - YS) < 0.2:
                continue
            if y > YS and any(abs(x - w) < 0.2 for w in WALLS_X):
                continue
            for z in zs:
                if y > 7.2 and z > 2.4 or (round(x, 2), round(y, 2), z) in BURIED:
                    continue
                pts.append(U(x, y, z))
    # the doorways and the corridor get their own column
    for (x, y) in ((4.15, 10.0), (4.15, 11.4), (4.15, 12.8), (10.1, 10.0), (10.1, 11.2), (10.85, 1.0), (11.0, -0.6),
                   (7.74, 12.15),                                # before the notice board (x 7.83): a third of its light came from the toilets behind its wall (C4E-6, FR-585)
                   (4.62, 11.15)):                               # before the light switches and the closing list (x 4.69): 57 % came from the staff room and the booths
        for z in zs:
            pts.append(U(x, y, z))
    for x in (C.X_CORR_E - STAFF_PROBE, C.X_CORR_E + STAFF_PROBE):          # the staff-room door, both sides
        for z in (0.5, 1.3, 1.95):
            pts.append(U(x, SIDE_DOOR_Y, z))
    for k in range(6):                                           # the free aisle behind the bar: without the points in counter and back bar (BURIED) the lowest ones
        pts.append(U(1.25, round(2.05 + 1.45 * k, 2), 0.5))      # stood at z 1.3, and hands and fridge door took their light from the shop window and the kitchen (C6B-2, FR-642)
    for y in (BACK_PROBE_IN, BACK_PROBE_OUT):                    # the back door; the highest under the exit sign's box (z 2.1) and the yard lamp's glass (z 2.26)
        for z in (0.5, 1.3, 1.95):
            pts.append(U(4.15, y, z))
    return pts


def content():
    return {
        "note": "Café よたか珈琲店 (Phase C, CAFE_DESIGN.md CD§6-7). Written by Tools/world/cafe/cafe_build.py (cafe_place.py); read by "
                "Assets/Game/Editor/GameAssembler.Cafe.cs. Unity world coordinates; facing = compass bearing of the kit front; "
                "openOffset / direction = world vectors. Light values are first values to tune in the bakes. Texts are placeholders.",
        "kitDir": "Assets/Iwatsuki/Art/Kit",
        "scenes": ALL,
        "cafe": {"center": U(C.WIDTH / 2, C.DEPTH / 2, 0.0), "facing": C.FACING, "ffl": C.FFL, "width": C.WIDTH, "depth": C.DEPTH},
        "chunks": ["Cafe_Shell", "Cafe_Props_Bar", "Cafe_Props_Floor", "Cafe_Props_Back", "Cafe_Outside"],
        "chunkObjectScenes": {"Small_Open": OPEN},               # IN-14: things in use; gone when the café is closed
        "interactables": interactables(),
        "props": props(),
        "clocks": clocks(),
        "lights": lights(),
        "lampImages": lamp_images(),
        "lampLate": LATE,                                                         # the lamps look weaker in the open café of the night scene, as their materials do
        "lampDay": DAY_LOOK,
        "lampFrame": [round(v, 4) for v in (*C.to_world(0.0, 0.0), *C.SW)],      # the axes of the plan: origin (world x, z), direction of x
        "reflectionProbes": reflection_probes(),
        "lightProbes": light_probes(),
        "savePoint": "cafe_save_bench",
    }
