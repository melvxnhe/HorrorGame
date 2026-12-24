"""cafe_common.py - shared frame and plan numbers of よたか珈琲店 (Design/PhaseC/CAFE_DESIGN.md, "CD§"). Owner: café modeller.

No bpy here: imported by cafe_layout.py (plain Python), cafe_build.py and cafe_preview.py (bpy).

Local café frame (CD§2): x = 0 at the NE end of the front, rising to 12.0 at the SW end (junction side); y = 0 at the front
glass, rising to 14.0 at the back wall; z = height above the café's finished floor level (FFL). The frame is anchored on the
front NE corner, which is the doll shop's (b_pref2_dollshop) front NE corner in layout v3 and never moves: the building grows
1 m to the SW and 3 m to the back (CD§2).

World grid (WORLD.md): x east, z north, y up. Blender: X east, Y north, Z up.
"""
import math

FACING = 145.0                                   # front bearing (Pref. Road 2, the museum road)
WIDTH, DEPTH = 12.0, 14.0                        # CD§2 footprint, frontage x depth
# front NE corner in the world grid: old doll shop centre (235.98, -20.72), size 11 x 11, facing 145 -> centre + 5.5 F - 5.5 SW
FRONT_NE = (243.64000664, -22.07066584)
FFL = 0.18                                       # café floor above street level (pavement top 0.15, kerb_height; one 3 cm threshold)
PAVEMENT_BACK_Y = -0.95                          # local y of the back edge of the Pref. Rd 2 pavement (width 4.0, road 7.5)

_f = math.radians(FACING)
FWD = (math.sin(_f), math.cos(_f))               # (east, north) of the front direction (towards the street)
SW = (math.sin(math.radians(FACING + 90.0)), math.cos(math.radians(FACING + 90.0)))   # bearing 235: local +x
BACK = (-FWD[0], -FWD[1])                        # bearing 325: local +y


def to_world(x, y):
    """Local (x, y) -> world grid (x east, z north)."""
    return (FRONT_NE[0] + x * SW[0] + y * BACK[0], FRONT_NE[1] + x * SW[1] + y * BACK[1])


def to_local(wx, wz):
    dx, dz = wx - FRONT_NE[0], wz - FRONT_NE[1]
    return (dx * SW[0] + dz * SW[1], dx * BACK[0] + dz * BACK[1])


def world3(x, y, z):
    """Local (x, y, z above FFL) -> layout/Unity [x, y, z] (y up)."""
    wx, wz = to_world(x, y)
    return [round(wx, 4), round(z + FFL, 4), round(wz, 4)]


def bearing_of_local(dx, dy):
    """Compass bearing of a local direction (dx along +x = SW, dy along +y = back)."""
    e = dx * SW[0] + dy * BACK[0]
    n = dx * SW[1] + dy * BACK[1]
    return (math.degrees(math.atan2(e, n)) + 360.0) % 360.0


# Facings of things inside the café, as compass bearings of their FRONT (kit -Y side)
F_STREET = FACING                                # front faces the street (towards -y)
F_BACK = (FACING + 180.0) % 360.0                # faces the back (towards +y)
F_SW = (FACING + 90.0) % 360.0                   # faces +x (junction side)
F_NE = (FACING - 90.0) % 360.0                   # faces -x

CENTER_WORLD = to_world(WIDTH / 2, DEPTH / 2)

# Storeys (z above FFL)
CEIL_FRONT = 3.30            # open charcoal soffit, front half (ducts hang to ~2.95, CD§5 "3.0 m")
CEIL_LOW = 2.50              # lowered beam ceiling, back half and service rooms (CD§5)
FASCIA0, FASCIA1 = 3.05, 3.75
FLOOR2 = 3.90                # upper floor level
ROOF = 7.00                  # roof slab top
PARAPET = 7.60
WALL_T = 0.20                # outer walls
PART_T = 0.12                # partitions

# Partition lines (CD§3 plan, adjusted so every door can open: see Design/PhaseC/reports/cafe.md "Plan changes")
Y_BACK_ZONE = 7.20           # front half / back half (ceiling step)
Y_SERVICE = 10.60            # guest floor / kitchen, staff, toilets (partition centre)
X_KITCHEN_E = 3.54           # kitchen x 0.2-3.48 | corridor 3.6-4.7 | staff room 4.82-7.84 | toilets 7.96-11.8
X_CORR_E = 4.76
X_STAFF_E = 7.90
Y_TOILET_LOBBY = 11.76       # toilet lobby y 10.66-11.70, WCs behind it
X_WC_SPLIT = 9.63            # standard WC x 7.96-9.57 | accessible WC x 9.69-11.8

# ---- review C1-B fixes (Design/PhaseC/reports/cafe_fixes_C1.md)
# D1: the staff corridor (x 3.60-4.70) stays clear from the staff door to the back door. The kitchen door (now sliding, on the
# corridor face of the kitchen wall, parks towards +y) and the staff-room door sit side by side at y 11.55-12.40, past the swing
# of the staff door (its open leaf lies along the kitchen wall up to y 11.46).
Y_SIDE_DOOR0, Y_SIDE_DOOR1 = 11.55, 12.40
X_CORR0, X_CORR1 = X_KITCHEN_E + PART_T / 2, X_CORR_E - PART_T / 2      # corridor clear faces 3.60 / 4.70
BACK_DOOR_X0, BACK_DOOR_X1 = 3.62, 4.62      # review D1: 1.0 m opening, 0.96 leaf (was 3.70-4.60)
# A4: external steel stair (外階段) in the yard along the back wall: bottom at the NE end, landing above the back door, the
# upper-floor door on the landing. 18 risers from the yard slab to FLOOR2.
YARD_Z = -FFL + 0.05                     # yard / side-passage slab top (world y 0.05) in café z
STAIR_Y0, STAIR_Y1 = 14.04, 14.84        # stair and landing footprint (the back wall's outer face is y 14.0)
STAIR_X0 = 0.32                          # first riser
STAIR_N, STAIR_GO = 18, 0.24             # risers, going
STAIR_RISE = (FLOOR2 - YARD_Z) / STAIR_N
LANDING_X0, LANDING_X1 = STAIR_X0 + (STAIR_N - 1) * STAIR_GO, 5.70
UPPER_DOOR_X0, UPPER_DOOR_X1 = 4.66, 5.52
# side-passage mouth: the second potted olive of cafe_layout.py moved NE so the passage keeps >= 0.9 m (was 12.35, -0.55)
OLIVE_2 = (11.76, -0.58)
OLIVE_1 = (9.85, -0.55)
# guest tables (review D8: the two-tops 0.4 m further back, the banquette tables 0.12 m closer to the bench; A2: long booth tables)
TWO_TOPS = [(4.9, 3.4), (6.9, 3.4), (4.9, 5.6), (6.9, 5.6)]
FOUR_TOP = (8.9, 5.0)
BANQ_TABLES = [(3.7, 0.98), (5.2, 0.98), (6.7, 0.98)]
BOOTH_Y, BOOTH_D = 9.62, 1.3
BOOTH_X = [4.75 + k * 1.6 + 0.8 for k in range(3)]
# the staff door (floor <-> corridor) widened to 0.98 m and hinged against the kitchen wall: its open leaf (with the lever, the
# collider is 0.2 m thick) leaves >= 0.9 m in the corridor and >= 0.8 m in the opening (review D1)
STAFF_DOOR_X0, STAFF_DOOR_X1 = 3.62, 4.60
STAFF_DOOR_W = 0.96
PANTRY_Y = 13.05             # review D1: the pantry wall moved back from 12.8 so 0.9 m stays clear between it and the fridge side (y 12.0)
LANDING_Y1 = 15.12           # review D1: the stair landing is 1.08 m deep (was 0.80, the stair width), so the upper door has 0.9 m in front
# ---- graphics loop r1 (IN-2, IN-4): the cans hang over what is used - tables, the queue, the way in - so the room has warm islands and dark
# between them, not one even carpet of light: (x, y, spot angle, intensity). cafe_geo draws the cans, cafe_place sets the baked spots down_01..12.
DOWN = [(3.1, 1.6, 62, 0.95), (4.9, 3.4, 60, 1.35), (6.9, 3.4, 60, 1.35), (3.15, 4.95, 62, 0.95), (4.9, 5.6, 60, 1.35), (6.9, 5.6, 60, 1.35),
        (8.9, 5.0, 68, 1.4), (10.4, 3.1, 74, 1.0), (9.8, 6.15, 62, 1.1), (2.95, 6.62, 60, 0.95), (8.4, 1.7, 60, 0.8), (7.4, 6.8, 64, 0.7)]
DOWNLIGHTS = [(d[0], d[1]) for d in DOWN]
# the pendant of the first booth, beside the staff door, has a dead bulb in every scene, so the warm row ends in the
# dark (FR-727). None = all three burn
DEAD_BOOTH = 0
# ---- wall clocks (C5D-6, FR-633): middle on the wall, the way it looks, radius of the case, its material (and colour). cafe_shapes.wall_clock draws case and
# face, cafe_place.clocks sends the place of the hands to Unity, where the game's clock turns them. Each stands on its wall (three hung 1 cm before it).
CLOCK_FACE, CLOCK_RIM = 0.02, 0.013         # the face stands so far before the wall and is so much smaller than the case
CLOCKS = {
    "bar": ((WALL_T + 0.03, 4.2, 2.6), "+x", 0.16, "IW_Cafe_SteelBlack"),
    "guests": ((9.0, Y_SERVICE - PART_T / 2, 2.2), "-y", 0.16, "IW_Cafe_Brass"),
    "kitchen": ((1.8, Y_SERVICE + PART_T / 2, 2.17), "+y", 0.14, "IW_Cafe_SteelBlack"),
    "staff": ((5.9, Y_SERVICE + PART_T / 2, 1.98), "+y", 0.15, "IW_Cafe_Plain", (0.88, 0.88, 0.85)),
}
