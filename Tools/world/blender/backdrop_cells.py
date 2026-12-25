"""backdrop_cells.py - where each part lies in the picture Bldg_FacadeTown (2048 x 2048): the windows, doors, balcony fronts, walls and roofs of the far town.
Plain Python: the painter (textures/bldg_tex/facade.py, tex_far_town) and the builder (blender/bldg/backdrop.py) read the same table.
Openings are drawn with 80 px per metre, walls and roofs with 32. Walls and roofs may be cut anywhere: their u and v run in metres from the lower left corner."""
SIZE = 2048
PX, WPX = 80, 32        # pixels per metre: openings, walls and roofs
GAP = 8                 # pixels between two cells, filled with the edge of the cell (mips)

# kind: (width m, height m, how many)
OPENINGS = {
    "floor4": (2.60, 2.02, 6),      # balcony door, four sashes
    "shop": (2.70, 2.50, 6),        # shop front between two posts
    "garage": (2.70, 2.30, 3),      # roll-up shutter
    "entry": (1.35, 2.25, 6),       # front door with a side light, with its frame
    "lattice": (1.75, 2.10, 3),     # sliding front door
    "door": (0.90, 2.05, 5),        # plain steel door of a flat, back door
    "floor": (1.70, 2.02, 16),      # balcony door, two sashes
    "shutf": (1.70, 2.02, 2),       # the same behind its closed storm shutters
    "office": (1.75, 1.45, 7),
    "wide": (2.60, 1.35, 5),        # bay-wide window of the living room, four sashes
    "case": (0.76, 1.36, 7),        # casement of the newer houses
    "slit": (0.42, 1.25, 5),        # stairs, hall
    "sash": (1.69, 1.13, 18),       # the window of the Japanese house: two sashes
    "shut": (1.69, 1.13, 3),
    "small": (0.78, 0.92, 9),       # kitchen, lavatory: small sash
    "bars": (1.60, 1.10, 2),        # balcony fronts: upright bars, boards, clouded pane, slats
    "front": (1.60, 1.10, 4),
    "bath": (0.64, 0.64, 6),        # frosted
    "ac": (0.80, 0.62, 2),          # outdoor unit from the front
    "vent": (0.24, 0.24, 2),
    "meter": (0.42, 0.62, 2),
}
WALL_W, WALL_H = 16.0, 3.0
WALLS = ("render", "lap", "rib", "block", "tile", "board", "panel", "concrete")     # each as ground storey (_g, with the foot of the wall) and as upper storey (_u)
ROOF_W, ROOF_H = 16.0, 8.0
ROOFS = ("kawara", "slate", "seam", "flat")
PLAIN = "plain"         # smooth painted parts: eaves, gutters, slabs


def _pack():
    """name -> (x, y from the top, width, height) in pixels, without the gap round it: every cell in the first row of cells with room for it."""
    out, rows = {}, []       # rows: [y, height, x so far]

    def put(name, w, h):
        r = next((r for r in rows if r[1] >= h + 2 * GAP and r[2] + w + 2 * GAP <= SIZE), None)
        if r is None:
            r = [sum(q[1] for q in rows), h + 2 * GAP, 0]; rows.append(r)
        out[name] = (r[2] + GAP, r[0] + GAP, w, h); r[2] += w + 2 * GAP
    for k in ROOFS:
        put("roof_" + k, int(ROOF_W * WPX) - 2 * GAP, int(ROOF_H * WPX) - 2 * GAP)
    for q in "gu":
        for k in WALLS:
            put(f"{k}_{q}", int(WALL_W * WPX) - 2 * GAP, int(WALL_H * WPX))
    for k, (w, h, n) in sorted(OPENINGS.items(), key=lambda q: -q[1][1]):
        for i in range(n):
            put(f"{k}{i}", round(w * PX), round(h * PX))
    put(PLAIN, 32, 32)
    used = sum(q[1] for q in rows); assert used <= SIZE, (used, "the picture is full")
    out["_used"] = (0, 0, SIZE, used)
    return out


CELLS = _pack()


def uv(name, inset=1.0):
    """(u0, v0, u1, v1) of an opening, v up; inset: pixels left out at the edge."""
    x, y, w, h = CELLS[name]
    return ((x + inset) / SIZE, 1 - (y + h - inset) / SIZE, (x + w - inset) / SIZE, 1 - (y + inset) / SIZE)


def metres(name):
    """(u0, v0, du per metre, dv per metre, width m, height m) of a wall or a roof."""
    x, y, w, h = CELLS[name]
    return (x / SIZE, 1 - (y + h) / SIZE, WPX / SIZE, WPX / SIZE, w / WPX, h / WPX)
