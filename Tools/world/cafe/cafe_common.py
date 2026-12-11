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
