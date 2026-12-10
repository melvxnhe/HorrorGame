"""nature_fill.py - fill pass U2 plant kit of the nature owner (Tools/world/fill/PLAN.md "nature", nature_U2.md).

Generators for the U2 kit pieces (built and exported by nature_kit.py): flower beds, green curtains, crop rows, sunflowers, tall
weeds, street trees with a tree grate, ivy on walls, small front-garden mixes and clusters of pots and styrofoam boxes.
Same frame and style as the U1 plants (nature_lib): origin = footprint centre on the ground, front = Blender -Y, real sizes in
metres, double-sided cutout cards (Nature_GardenAtlas cells, GARDEN rects), custom normals (plants light like their volume).
Every generator takes (mb, rng, q): q = 1.0 builds LOD0; q < 1 builds a lighter LOD1 (fewer, larger cards; fewer tube sides).
Deterministic: the callers seed rng with a string.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nature_lib as NL  # noqa: E402
from mathutils import Vector  # noqa: E402

GA = "IW_Nature_GardenAtlas"


def gcard(mb, p, n, w, h, cell, ln=None, anchor=0.0, roll=0.0, up_hint=None, double=True):
    NL.card(mb, p, n, w, h, NL.GARDEN[cell], GA, roll=roll, ln=ln, anchor=anchor, up_hint=up_hint, double=double)


def cnt(n, q, lo=1):
    return max(lo, int(round(n * q)))


def plant(mb, rng, p, h, w, cell, n=2, face=None, lean=0.08, up=0.8, sink=0.03):
    """Crossed upright cards standing on p (side-view cell, base at the bottom edge). face: first card's normal angle (radians,
    e.g. -pi/2 = towards the front -Y) so one card shows its full face to the street. Normals blend outward + up."""
    p = Vector(p)
    a0 = face if face is not None else rng.uniform(0, math.pi)
    a0 += rng.uniform(-0.35, 0.35)
    for i in range(n):
        a = a0 + math.pi * i / n
        nrm = Vector((math.cos(a), math.sin(a), rng.uniform(-lean, lean)))
        ww = w * rng.uniform(0.9, 1.1)
        gcard(mb, p + Vector((0, 0, -sink)), nrm, ww, h * rng.uniform(0.92, 1.05), cell, anchor=0.0, roll=rng.uniform(-0.08, 0.08),
              ln=(0.45 * math.cos(a), 0.45 * math.sin(a), up))


def top_card(mb, rng, p, s, cell=NL.G_BEDTOP, tilt=0.25):
    n = Vector((rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt) - 0.15, 1.0))
    gcard(mb, p, n, s, s * rng.uniform(0.8, 1.0), cell, anchor=0.5, roll=rng.uniform(-3, 3), ln=(0, -0.2, 1.0), up_hint=(1, 0, 0),
          double=False)


def pole(mb, a, b, r=0.008, mat="IW_Nature_GardenPole", sides=4):
    NL.tube(mb, [a, b], [r, r * 0.9], sides, mat, ln_smooth=True)


# ---------------------------------------------------------------- flower bed (1 m segment along X, tiles like the hedge)

def flower_bed(mb, rng, variant, q=1.0):
    """1 m planted segment along local X, 0.6 m deep (front = -Y). Variant 0: raised bed in a brick edging (both long sides,
    open ends so segments tile); variant 1: informal strip along a fence / house wall, soil mound, no edging.
    Rows front to back: marigold / petunia low, petunia / marigold middle, salvia spikes at the back."""
    L, D = 1.0, 0.6
    if variant == 0:
        for sy in (-1, 1):
            NL.add_box(mb, (0, sy * (D / 2 - 0.04), 0.07), (L, 0.08, 0.17), "IW_Nature_Brick", scale=1.0)
        soil_z = 0.10
        NL.add_poly(mb, [(-L / 2, -D / 2 + 0.08, soil_z), (L / 2, -D / 2 + 0.08, soil_z), (L / 2, D / 2 - 0.08, soil_z),
                         (-L / 2, D / 2 - 0.08, soil_z)], "IW_Nature_Soil", ln=(0, 0, 1))
    else:
        soil_z = 0.035
        prof = [(-D / 2, 0.006), (-D / 4, soil_z), (D / 4, soil_z), (D / 2, 0.006)]
        for i in range(3):
            (y0, z0), (y1, z1) = prof[i], prof[i + 1]
            NL.add_poly(mb, [(-L / 2, y0, z0), (L / 2, y0, z0), (L / 2, y1, z1), (-L / 2, y1, z1)], "IW_Nature_Soil", ln=(0, 0, 1))
    rows = [(-0.17, (NL.G_MARIGOLD, NL.G_PETUNIA, NL.G_MARIGOLD), (0.24, 0.32)),
            (0.0, (NL.G_PETUNIA, NL.G_MARIGOLD, NL.G_BEDTOP if variant else NL.G_PETUNIA), (0.30, 0.40)),
            (0.17, (NL.G_SALVIA, NL.G_SALVIA, NL.G_MARIGOLD), (0.40, 0.52))]
    n_per = cnt(4, q, 2)
    for y, cells, (h0, h1) in rows:
        for k in range(n_per):
            x = -L / 2 + (k + rng.uniform(0.2, 0.8)) * L / n_per
            h = rng.uniform(h0, h1)
            cell = rng.choice(cells)
            plant(mb, rng, (x, y + rng.uniform(-0.04, 0.04), soil_z), h, h * 1.35 / max(q, 0.6), cell, n=2, face=-math.pi / 2)
            if q >= 1 and rng.random() < 0.7:
                top_card(mb, rng, (x + rng.uniform(-0.05, 0.05), y, soil_z + h * 0.62), h * 0.9)


# ---------------------------------------------------------------- green curtain (morning glory / goya on a net)

def green_curtain(mb, rng, variant, q=1.0):
    """Green curtain (緑のカーテン) 1.8 m wide x 2.2 m: two long planters at the foot, two green-coated garden poles with a top bar,
    a 10 cm garden net and the vine grown over it (variant 0 morning glory, 1 goya), denser low, a few vine tips over the bar
    and hanging at the sides. Plane of the net at local y = 0; front (street side) = -Y; the house wall stands behind (+Y)."""
    W, H = 1.8, 2.2
    cell = NL.G_MGCURTAIN if variant == 0 else NL.G_GOYACURTAIN
    pmat = "IW_Nature_Styrofoam" if variant == 1 else "IW_Nature_PotOrange"
    for sx in (-1, 1):
        NL.planter(mb, (sx * 0.45, 0.0, 0.0), 0.82, 0.26, 0.22, pmat)
    sides = 6 if q >= 1 else 4
    for sx in (-1, 1):
        pole(mb, (sx * 0.9, 0.0, 0.0), (sx * 0.9, 0.0, H), 0.011, sides=sides)
    pole(mb, (-0.93, 0.0, H - 0.06), (0.93, 0.0, H - 0.06), 0.01, sides=sides)
    # net: 0.45 x ~0.49 m cards (the cell spans 0.5 m), from the planter soil up to the bar
    u0, v0, u1, v1 = NL.GARDEN[NL.G_NET]
    z0, z1 = 0.2, H - 0.06
    nz = 4
    for ix in range(4):
        for iz in range(nz):
            xa, xb = -0.9 + 0.45 * ix, -0.9 + 0.45 * (ix + 1)
            za, zb = z0 + (z1 - z0) * iz / nz, z0 + (z1 - z0) * (iz + 1) / nz
            NL.quad_pts(mb, [Vector((xa, 0.004, za)), Vector((xb, 0.004, za)), Vector((xb, 0.004, zb)), Vector((xa, 0.004, zb))],
                        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], GA, (0, -0.6, 0.8))
    # foliage over the net: jittered grid, full up to about 1.7 m, thinning to the bar
    sc = 0.56 / math.sqrt(max(q, 0.25))
    step = 0.30 / math.sqrt(max(q, 0.25))
    z = 0.42
    row = 0
    while z < H + 0.05:
        x = -0.9 + step * (0.5 if row % 2 else 0.25)
        fill = 1.0 if z < 1.7 else 1.0 - (z - 1.7) / 0.7
        while x < 0.92:
            if rng.random() < 0.15 + 0.85 * fill:
                y = rng.uniform(-0.07, 0.05)
                n_ = Vector((rng.uniform(-0.25, 0.25), -1.0, rng.uniform(-0.1, 0.3)))
                gcard(mb, (x + rng.uniform(-0.06, 0.06), y, z + rng.uniform(-0.06, 0.06)), n_, sc * rng.uniform(0.85, 1.15),
                      sc * rng.uniform(0.85, 1.15), cell, anchor=0.5, roll=rng.uniform(-0.5, 0.5), ln=(0, -0.7, 0.55))
            x += step * rng.uniform(0.85, 1.15)
        z += step * 0.9
        row += 1
    # volume: cards turned out of the net plane (leaves stand out towards the light), tips over the bar, at the sides
    for k in range(cnt(14, q, 4)):
        x = rng.uniform(-0.85, 0.85)
        zz = rng.uniform(0.4, 1.9)
        a = rng.uniform(-1.0, 1.0)
        n_ = Vector((math.sin(a), -math.cos(a) * 0.6, 0.5))
        gcard(mb, (x, -0.1, zz), n_, sc * 0.8, sc * 0.8, cell, anchor=0.5, roll=rng.uniform(-1, 1), ln=(0, -0.6, 0.7))
    for k in range(cnt(6, q, 2)):
        x = rng.uniform(-0.8, 0.8)
        gcard(mb, (x, rng.uniform(-0.05, 0.05), H - 0.16), (rng.uniform(-0.3, 0.3), -1, 0.2), 0.3, 0.3, cell, anchor=0.0,
              roll=rng.uniform(-0.4, 0.4), ln=(0, -0.5, 0.8))
    for sx in (-1, 1):
        for k in range(cnt(2, q)):
            gcard(mb, (sx * rng.uniform(0.92, 1.02), -0.02, rng.uniform(0.9, 1.9)), (sx * 0.3, -1, 0), 0.3, 0.6, cell, anchor=0.5,
                  roll=sx * rng.uniform(0.0, 0.3), ln=(sx * 0.4, -0.6, 0.6))


# ---------------------------------------------------------------- crop rows (3 m along X)

def crop_row(mb, rng, variant, q=1.0):
    """3 m vegetable row along local X (ridge line at y = 0; the plot's furrows are the ground owner's Nature_Ground):
    0 tomatoes on an A-frame of garden poles (合掌式, 1.8 m), 1 eggplants on single stakes (1.0 m), 2 cucumbers on a net between
    poles (1.9 m), 3 taro (里芋) clumps, 1.1-1.3 m, big leaves."""
    L = 3.0
    sides = 4
    if variant == 0:
        xs = [-1.25 + 0.5 * k for k in range(6)]
        for x in xs:
            for sy in (-1, 1):
                pole(mb, (x, sy * 0.28, -0.05), (x + rng.uniform(-0.03, 0.03), -sy * 0.06, 1.85), 0.008, sides=sides)
        pole(mb, (-1.45, 0.0, 1.62), (1.45, 0.0, 1.62), 0.009, sides=sides)
        for x in xs:
            for sy in (-1, 1):
                h = rng.uniform(1.25, 1.55)
                plant(mb, rng, (x + rng.uniform(-0.06, 0.06), sy * 0.2, 0), h, 0.8, NL.G_TOMATO, n=3, face=-math.pi / 2)
                plant(mb, rng, (x + 0.1, sy * 0.25, 0), h * 0.6, 0.7, NL.G_TOMATO, n=1, face=-math.pi / 2 + 0.5)
    elif variant == 1:
        for k in range(5):
            x = -1.2 + 0.6 * k + rng.uniform(-0.05, 0.05)
            pole(mb, (x + 0.06, 0.03, -0.05), (x + 0.06, 0.03, 1.0), 0.007, mat="IW_Tree_Stick", sides=sides)
            h = rng.uniform(0.8, 1.0)
            plant(mb, rng, (x, 0, 0), h, 0.95, NL.G_EGGPLANT, n=3, face=-math.pi / 2)
            plant(mb, rng, (x + 0.12, 0.05, 0), h * 0.65, 0.8, NL.G_EGGPLANT, n=2, face=-math.pi / 2 + 0.7)
    elif variant == 2:
        for x in (-1.45, 0.0, 1.45):
            pole(mb, (x, 0, -0.05), (x, 0, 1.9), 0.011, sides=sides)
        pole(mb, (-1.47, 0, 1.86), (1.47, 0, 1.86), 0.009, sides=sides)
        u0, v0, u1, v1 = NL.GARDEN[NL.G_NET]
        for ix in range(6):
            for iz in range(3):
                xa, xb = -1.45 + 0.4833 * ix, -1.45 + 0.4833 * (ix + 1)
                za, zb = 0.25 + 0.5 * iz, 0.25 + 0.5 * (iz + 1) + (0.11 if iz == 2 else 0)
                NL.quad_pts(mb, [Vector((xa, 0, za)), Vector((xb, 0, za)), Vector((xb, 0, zb)), Vector((xa, 0, zb))],
                            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], GA, (0, -0.6, 0.8))
        sc = 0.6 / math.sqrt(max(q, 0.3))
        nx = cnt(9, q ** 0.5, 4)
        for ix in range(nx):
            for iz in range(cnt(5, q ** 0.5, 2)):
                x = -1.35 + 2.7 * (ix + rng.uniform(0.2, 0.8)) / nx
                z = 0.35 + (1.5 * (iz + rng.uniform(0.1, 0.9)) / cnt(5, q ** 0.5, 2))
                if z > 1.4 and rng.random() < 0.4:
                    continue
                sy = rng.choice((-1, 1))
                gcard(mb, (x, sy * rng.uniform(0.02, 0.09), z), (rng.uniform(-0.3, 0.3), -sy, rng.uniform(0, 0.3)), sc, sc,
                      NL.G_CUCUMBER, anchor=0.5, roll=rng.uniform(-0.6, 0.6), ln=(0, -0.6 * sy, 0.7))
        for k in range(cnt(8, q, 3)):
            plant(mb, rng, (-1.3 + 2.6 * (k + 0.5) / cnt(8, q, 3), 0.05, 0), 0.45, 0.45, NL.G_CUCUMBER, n=1, face=-math.pi / 2)
    else:
        n = 5
        for k in range(n):
            x = -1.2 + 0.6 * k + rng.uniform(-0.06, 0.06)
            h = rng.uniform(1.05, 1.3)
            plant(mb, rng, (x, rng.uniform(-0.05, 0.05), 0), h, h * 1.0, NL.G_TARO, n=3 if q >= 1 else 2, face=-math.pi / 2, up=0.6)
            if q >= 1:
                plant(mb, rng, (x + 0.25, 0.08, 0), h * 0.55, h * 0.55, NL.G_TARO, n=1, face=-math.pi / 2 + 1.0, up=0.6)


# ---------------------------------------------------------------- sunflowers

def sunflower(mb, rng, q=1.0):
    """Clump of 3-5 sunflowers 1.6-2.0 m (August): stalk with alternating big heart leaves, drooping lower leaves, the head
    nodding forward (towards local -Y, i.e. the layout `facing`; real heads face east in August). Head = single-sided front card
    over a shallow green cone (back of the head)."""
    n = rng.randint(3, 5)
    sides = 5 if q >= 1 else 4
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.4, 0.4)
        r = rng.uniform(0.08, 0.32) if k else 0.0
        b = Vector((math.cos(a) * r, math.sin(a) * r, -0.03))
        H = rng.uniform(1.6, 2.0) if k < 3 else rng.uniform(1.2, 1.6)
        lean = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.18, 0.02), 0))
        pts = [b + lean * (t / 4) ** 2 + Vector((0, 0, H * t / 4)) for t in range(5)]
        NL.tube(mb, pts, [0.024, 0.021, 0.018, 0.015, 0.012], sides, "IW_Nature_PlantGreen")
        top = pts[-1]
        # leaves: alternating up the stalk, bigger low, drooping
        nl = cnt(8, q, 3)
        for j in range(nl):
            t = 0.15 + 0.75 * j / nl
            p = b + lean * t * t + Vector((0, 0, H * t))
            az = j * 2.4 + rng.uniform(-0.3, 0.3)
            out = Vector((math.cos(az), math.sin(az), 0))
            droop = rng.uniform(0.1, 0.5) + (0.3 if t < 0.4 else 0)
            dirv = (out * math.cos(droop) + Vector((0, 0, 1)) * math.sin(0.6 - droop)).normalized()
            s = (0.36 - 0.14 * t) * rng.uniform(0.85, 1.1) * (1.3 if q < 1 else 1.0)
            side = Vector((-out.y, out.x, 0))
            nrm = dirv.cross(side).normalized()
            if nrm.z < 0:
                nrm = -nrm
            gcard(mb, p, nrm, s * 0.95, s, NL.G_SUNLEAF, anchor=0.0, up_hint=tuple(dirv), ln=tuple((out * 0.5 + Vector((0, 0, 0.8))).normalized()))
        # head: nods forward and down
        nod = rng.uniform(0.35, 0.75)
        az = -math.pi / 2 + rng.uniform(-0.5, 0.5)
        f = Vector((math.cos(az) * math.cos(nod), math.sin(az) * math.cos(nod), -math.sin(nod) + 0.15)).normalized()
        D = rng.uniform(0.24, 0.34) if k < 3 else rng.uniform(0.16, 0.22)
        c = top + f * 0.05 + Vector((0, 0, 0.02))
        NL.tube(mb, [top - Vector((0, 0, 0.1)), top + Vector((0, 0, 0.03)), c - f * 0.05], [0.012, 0.012, 0.016], sides, "IW_Nature_PlantGreen")
        gcard(mb, c, f, D, D, NL.G_SUNHEAD, anchor=0.5, roll=rng.uniform(0, 6.28), ln=tuple((f * 0.6 + Vector((0, 0, 0.6))).normalized()), double=False)
        # back of the head: shallow cone of 6-8 tris, apex behind the disc
        nseg = 8 if q >= 1 else 6
        right = f.cross(Vector((0, 0, 1)))
        right = right.normalized() if right.length > 1e-4 else Vector((1, 0, 0))
        up = right.cross(f).normalized()
        apex = c - f * 0.07
        ring = [c - f * 0.004 + (right * math.cos(2 * math.pi * i / nseg) + up * math.sin(2 * math.pi * i / nseg)) * D * 0.36 for i in range(nseg)]
        ai = mb.v(apex)
        ri = [mb.v(p) for p in ring]
        for i in range(nseg):
            j = (i + 1) % nseg
            nn = ((ring[i] + ring[j]) / 2 - c).normalized() * 0.6 - f * 0.8
            geo = (ring[j] - apex).cross(ring[i] - apex)
            tri = [ai, ri[j], ri[i]] if geo.dot(-f) > 0 else [ai, ri[i], ri[j]]
            mb.face(tri, [(0.5, 0.5), (0, 1), (1, 1)], "IW_Nature_PlantGreen", tuple(nn.normalized()))
    # a few weeds / low leaves at the foot
    for k in range(cnt(3, q)):
        a = rng.uniform(0, 6.28)
        plant(mb, rng, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0), 0.3, 0.35, NL.G_SUNLEAF, n=1)


# ---------------------------------------------------------------- tall weeds of an empty lot

def tall_weeds(mb, rng, q=1.0, wide=False):
    """Summer weeds of an empty lot, 0.6-1.1 m, patch about 2 m across (radius 1 m): horseweed / goldenrod stalks and tall grass
    in the middle, the U1 WeedAtlas species clumps (foxtail, fleabane, mugwort, crabgrass) lower towards the edge.
    U2 round 2 (review nature S2, 70-90 % cover): A gets 8 more low clumps between the tufts; wide=True is Tree_TallWeeds_B, a dense
    mat of radius 1.5 m (about 2.5x the cards): tall stalks over the inner 80 %, a continuous layer of foxtail / mugwort clumps
    0.35-0.7 m over the whole disc on a jittered grid (no ground between them), low crabgrass / rosette cards at the rim."""
    import nature_ground as NG   # lazy: nature_ground imports nature_lib
    R = 1.5 if wide else 1.0
    for k in range(cnt(34 if wide else 16, q, 5)):
        a = rng.uniform(0, 2 * math.pi)
        r = R * (0.8 if wide else 0.75) * math.sqrt(rng.random())
        p = (math.cos(a) * r, math.sin(a) * r, 0)
        h = rng.uniform(0.7, 1.1) * (1 - 0.3 * r / R)
        cell = NL.G_TALLWEED if rng.random() < (0.4 if wide else 0.5) else NL.G_TALLGRASS
        plant(mb, rng, p, h, h * rng.uniform(0.7, 0.95) / max(q, 0.5) ** 0.5, cell, n=2, up=1.0)
    if wide:
        # mid layer on a jittered grid (0.42 m) so the clumps touch: the dense part of the cover
        g = 0.42 / max(q, 0.35) ** 0.5
        n = int(R / g) + 1
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x = i * g + rng.uniform(-0.35, 0.35) * g
                y = j * g + rng.uniform(-0.35, 0.35) * g
                r = math.hypot(x, y)
                if r > R * 0.97:
                    continue
                h = rng.uniform(0.35, 0.7) * (1 - 0.45 * (r / R) ** 2)
                NG.weed_clump(mb, rng, (x, y), h / max(q, 0.6) ** 0.3, z=0.0,
                              away=(x / max(r, 1e-3), y / max(r, 1e-3)), flat=0.4 if q >= 1 else 0.0)
        for k in range(cnt(14, q, 3)):        # low rim: crabgrass / rosettes, the patch fades into the ground
            a = rng.uniform(0, 2 * math.pi)
            r = R * rng.uniform(0.85, 1.0)
            NG.weed_clump(mb, rng, (math.cos(a) * r, math.sin(a) * r), rng.uniform(0.15, 0.3), z=0.0,
                          away=(math.cos(a), math.sin(a)), flat=0.6 if q >= 1 else 0.0)
        return
    for k in range(cnt(26, q, 4)):
        a = rng.uniform(0, 2 * math.pi)
        r = R * math.sqrt(rng.uniform(0.2, 1.0))
        h = rng.uniform(0.3, 0.65) * (1 - 0.3 * r / R)
        NG.weed_clump(mb, rng, (math.cos(a) * r, math.sin(a) * r), h / max(q, 0.6) ** 0.3, z=0.0, away=(math.cos(a), math.sin(a)),
                      flat=0.25 if q >= 1 else 0.0)


# ---------------------------------------------------------------- street tree with a tree grate

GRATE = 1.2          # cast-iron grate, square (real 1.0-1.5 m)
GRATE_HOLE = 0.6     # opening for the trunk


def tree_grate(mb):
    """Square cast-iron grate flush on the pavement (top 15 mm up), central opening with soil 6 mm up (the pavement shows nowhere
    inside; >= 4 mm from the pavement top, no z-fight)."""
    h, i = GRATE / 2, GRATE_HOLE / 2
    zt = 0.015
    O = [(-h, -h), (h, -h), (h, h), (-h, h)]
    I_ = [(-i, -i), (i, -i), (i, i), (-i, i)]
    uv = lambda x, y: (x / GRATE + 0.5, y / GRATE + 0.5)  # noqa: E731
    for k in range(4):
        a, b = O[k], O[(k + 1) % 4]
        c, d = I_[(k + 1) % 4], I_[k]
        pts = [(a[0], a[1], zt), (b[0], b[1], zt), (c[0], c[1], zt), (d[0], d[1], zt)]
        NL.add_poly(mb, pts, "IW_Nature_TreeGrate", uv=[uv(*a), uv(*b), uv(*c), uv(*d)], ln=(0, 0, 1))
        NL.add_poly(mb, [(a[0], a[1], -0.01), (b[0], b[1], -0.01), (b[0], b[1], zt), (a[0], a[1], zt)], "IW_Nature_TreeGrate",
                    uv=[(0, 0), (1, 0), (1, 0.02), (0, 0.02)])
    NL.add_poly(mb, [(-i, -i, 0.006), (i, -i, 0.006), (i, i, 0.006), (-i, i, 0.006)], "IW_Nature_Soil", ln=(0, 0, 1))


STREET_LEAF_QUAD = {0: 0, 1: 2, 2: 1}     # variant -> Nature_StreetLeafAtlas quadrant (zelkova q0, dogwood q2, crape myrtle q1)


def _street_leaves(mb, f0, quad):
    """U2 round 2 (review nature S1): faces from f0 on that use the U1 leaf atlas / foliage core move to the street-tree leaf atlas
    (same QUAD layout: broadleaf cell q0 -> quadrant `quad`) and the lighter core. U1 trees are untouched."""
    du = (quad % 2) * 0.5
    dv = -0.5 if quad >= 2 else 0.0
    for i in range(f0, len(mb.faces)):
        if mb.mats[i] == "IW_Tree_LeafAtlas":
            mb.mats[i] = "IW_Tree_StreetLeafAtlas"
            mb.uvs[i] = [(u + du, v + dv) for (u, v) in mb.uvs[i]]
            n = mb.lnor[i]
            if n is not None:      # normals tilted toward the sky: the crown underside (seen from the pavement) is sky-lit, not black
                def up(x):
                    w = Vector(x) + Vector((0.0, 0.0, 0.7))
                    return tuple(w.normalized()) if w.length > 1e-6 else tuple(x)
                mb.lnor[i] = up(n) if isinstance(n[0], (int, float)) else [up(x) for x in n]
        elif mb.mats[i] == "IW_Tree_FoliageCore":
            mb.mats[i] = "IW_Tree_StreetFoliageCore"


def street_tree(mb, rng, variant, q=1.0):
    """Plaza / pavement tree in a tree grate. Variant 0: young zelkova (ケヤキ) 7.5 m, vase crown r 3.2 m, trunk 0.26 m;
    variant 1: dogwood (ハナミズキ) 4.6 m, low round crown r 2.1 m, trunk 0.18 m; variant 2 (U2 round 2): crape myrtle (サルスベリ)
    in pink bloom, 4.2 m, round crown r 2.0 m, trunk 0.14 m. LOD0 = the U1 broadleaf generator (branch skeleton + leaf clumps);
    LOD1 (q < 1) = trunk, scaffolds and 16 larger clumps without twigs. Leaves: Nature_StreetLeafAtlas (luma 0.31-0.36)."""
    O = (0.0, 0.0, 0.0)
    H, R, style, rt = {0: (7.5, 3.2, "zelkova", 0.13), 1: (4.6, 2.1, "round", 0.09), 2: (4.2, 2.0, "round", 0.07)}[variant]
    tree_grate(mb)
    f0 = len(mb.faces)
    if q >= 1:
        NL.tree_broadleaf(mb, rng, O, H, R, style, detail=1.0, trunk_r=rt)
        _street_leaves(mb, f0, STREET_LEAF_QUAD[variant])
        return
    # LOD1
    b = Vector(O)
    fork, cz, rz = (0.27 * H, 0.63 * H, 0.38 * H) if style == "zelkova" else (0.24 * H, 0.58 * H, 0.42 * H)
    top = b + Vector((0, 0, fork))
    NL.tube(mb, [b + Vector((0, 0, -0.15)), b + Vector((0, 0, 0.25)), top], [rt * 1.5, rt * 1.1, rt * 0.85], 6, "IW_Tree_Bark")
    c = b + Vector((0, 0, cz))
    crown_r = Vector((R, R * 0.94, rz))
    limbs = []
    nsc = 5
    for i in range(nsc):
        az = 2 * math.pi * i / nsc + rng.uniform(-0.25, 0.25)
        el = 1.05 if style == "zelkova" else 0.75
        dirv = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        end = top + dirv * R * 0.8
        limbs.append(NL.branch(mb, rng, top, end, rt * 0.6, rt * 0.2, sides=4, segs=3, bend=0.08))
    rc = R * 0.3
    cl = NL._sample_clumps(rng, 16, c, R, R * 0.94, rz, rc, zmin=-0.45, vase=0.3 if style == "zelkova" else 0.0, spacing=1.0)
    for p, rk in cl:
        NL.leaf_clump(mb, rng, p, rk, 7, rk * 1.6, NL.QUAD[NL.LEAF_BROAD], c, crown_r, flat=0.8, core=0.5)
    _street_leaves(mb, f0, STREET_LEAF_QUAD[variant])


# ---------------------------------------------------------------- ivy on a wall

def vine_wall(mb, rng, q=1.0):
    """Ivy / Boston ivy patch on a wall or fence, 2 m wide, ragged top 1.4-2.3 m. Wall face = local plane y = 0, the patch grows
    in front of it (y -0.02 .. -0.13, front = -Y): leaf cards nearly parallel to the wall at jittered depth, a second layer of
    cards turned out, woody stems climbing from the foot. Place the origin on the wall foot line, facing = the wall's outward
    bearing."""
    W = 2.0
    for k in range(5):     # woody stems at the foot fanning up the wall
        x0 = rng.uniform(-0.7, 0.7)
        pts = [Vector((x0, -0.03, -0.02))]
        for j in range(5):
            pts.append(pts[-1] + Vector((rng.uniform(-0.18, 0.18), 0, 0.25)))
        NL.tube(mb, pts, [0.012, 0.010, 0.008, 0.006, 0.005, 0.004], 3, "IW_Tree_Bark")
    ph = rng.uniform(0, 6.28)

    def top(x):
        return 1.7 + 0.35 * math.sin(x * 2.3 + ph) + 0.2 * math.sin(x * 5.1 + 2 * ph)
    step = 0.27 / math.sqrt(max(q, 0.25))
    sc = 0.5 / math.sqrt(max(q, 0.25))
    z = 0.22
    row = 0
    while z < 2.4:
        x = -W / 2 + step * (0.5 if row % 2 else 0.1)
        while x < W / 2 - 0.05:
            t = top(x)
            edge = (x / (W / 2)) ** 2
            if z < t * (1 - 0.35 * edge) and rng.random() < 0.92:
                y = -rng.uniform(0.02, 0.06)
                n_ = Vector((rng.uniform(-0.15, 0.15), -1.0, rng.uniform(-0.05, 0.2)))
                gcard(mb, (x + rng.uniform(-0.05, 0.05), y, z + rng.uniform(-0.05, 0.05)), n_, sc * rng.uniform(0.85, 1.2),
                      sc * rng.uniform(0.85, 1.2), NL.G_IVY, anchor=0.5, roll=rng.uniform(-0.6, 0.6), ln=(0, -0.75, 0.5))
            x += step * rng.uniform(0.85, 1.15)
        z += step * 0.85
        row += 1
    for k in range(cnt(10, q, 3)):     # outer layer: leaves turned towards the light, standing a little off the wall
        x = rng.uniform(-0.85, 0.85)
        zz = rng.uniform(0.3, top(x) * 0.85)
        n_ = Vector((rng.uniform(-0.3, 0.3), -0.9, 0.45))
        gcard(mb, (x, -0.08, zz), n_, sc * 0.7, sc * 0.7, NL.G_IVY, anchor=0.5, roll=rng.uniform(-1, 1), ln=(0, -0.6, 0.8))
    for k in range(cnt(4, q, 2)):      # a few runners on the ground at the foot
        x = rng.uniform(-0.8, 0.8)
        gcard(mb, (x, -0.2, 0.012), (0, -0.25, 1), 0.4, 0.3, NL.G_IVY, anchor=0.5, roll=rng.uniform(-3, 3), ln=(0, 0, 1),
              up_hint=(1, 0, 0), double=False)


# ---------------------------------------------------------------- small front-garden mix

def garden_rock(mb, rng, c, r, h):
    NL.blob(mb, (c[0], c[1], h * 0.25), r, r * rng.uniform(0.7, 0.95), h, "IW_Nature_Stone", sub=1,
            lump=NL.lump_fn(rng, 0.22, 4), zmin=-0.02, uv_scale=0.6)


def garden_mix(mb, rng, variant=0, q=1.0):
    """Small front garden 1.5 m (radius 0.75): a clipped shrub (azalea / box), 3 garden rocks, flowers in front, grass tufts and
    moss / rosette ground cards. Front = -Y."""
    import nature_ground as NG
    NL.tree_shrub(mb, rng, (-0.22, 0.18, 0.0), 0.95 if variant == 0 else 0.75, 0.55, detail=1.0 if q >= 1 else 0.0)
    for (x, y, r, h) in ((0.35, 0.25, 0.22, 0.18), (0.5, -0.12, 0.14, 0.11), (-0.55, -0.3, 0.12, 0.09)):
        garden_rock(mb, rng, (x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05)), r, h)
    for k in range(cnt(5, q, 2)):
        x = -0.45 + 0.9 * (k + rng.uniform(0.2, 0.8)) / cnt(5, q, 2)
        h = rng.uniform(0.25, 0.42)
        plant(mb, rng, (x, -0.42 + rng.uniform(-0.06, 0.06), 0), h, h * 1.3, rng.choice((NL.G_MARIGOLD, NL.G_PETUNIA, NL.G_SALVIA)),
              n=2, face=-math.pi / 2)
    for k in range(cnt(4, q, 1)):
        a = rng.uniform(0, 6.28)
        NL.tuft(mb, rng, (math.cos(a) * 0.6, math.sin(a) * 0.5, 0), rng.uniform(0.15, 0.3), 0.3, NL.QUAD[NL.PLANT_GRASS], n=2)
    if q >= 1:
        for k in range(3):
            NG.ground_card(mb, rng, (rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4)), 0.0, 0.45, 0.4,
                           NL.W_MOSS if k else NL.W_ROSETTE)


# ---------------------------------------------------------------- pots and styrofoam boxes at a house front

def styro_box(mb, rng, c, L, W, H, crop, q):
    NL.planter(mb, c, L, W, H, "IW_Nature_Styrofoam")
    x0, y0, z0 = c
    top = z0 + H - 0.02
    if crop == "onion":     # green onions / herbs: grass-like tufts in a row
        for k in range(cnt(4, q, 2)):
            NL.tuft(mb, rng, (x0 - L / 2 + (k + 0.5) * L / cnt(4, q, 2), y0, top), rng.uniform(0.25, 0.4), 0.2,
                    NL.QUAD[NL.PLANT_GRASS], n=2)
    elif crop == "tomato":
        pole(mb, (x0, y0 + 0.05, top - 0.1), (x0, y0 + 0.05, top + 1.0), 0.007, sides=4)
        plant(mb, rng, (x0, y0, top), 0.9, 0.45, NL.G_TOMATO, n=2, face=-math.pi / 2)
    else:                   # flowers
        for k in range(cnt(3, q, 1)):
            plant(mb, rng, (x0 - L / 3 + k * L / 3, y0, top), rng.uniform(0.25, 0.35), 0.35,
                  rng.choice((NL.G_MARIGOLD, NL.G_PETUNIA)), n=2, face=-math.pi / 2)


def pot_plant(mb, rng, c, r0, r1, h, mat, kind, q):
    NL.pot(mb, c, r0, r1, h, mat, sides=10 if q >= 1 else 6)
    x, y, z = c
    top = z + h - 0.03
    if kind == "leafy":
        for k in range(cnt(4, q, 2)):
            a = rng.uniform(0, 6.28)
            s = r1 * 2.6
            NL.card(mb, (x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, top), (math.cos(a), math.sin(a), 0.4), s, s,
                    NL.QUAD[NL.LEAF_BROAD], "IW_Tree_LeafAtlas", anchor=0.0, ln=(0, 0, 1))
    elif kind == "grass":
        NL.tuft(mb, rng, (x, y, top), r1 * 3.0, r1 * 2.6, NL.QUAD[NL.PLANT_GRASS], n=3)
    else:
        cell = {"marigold": NL.G_MARIGOLD, "petunia": NL.G_PETUNIA, "salvia": NL.G_SALVIA}[kind]
        plant(mb, rng, (x, y, top), r1 * 2.6, r1 * 3.2, cell, n=2, face=-math.pi / 2)


def potted_cluster(mb, rng, variant, q=1.0):
    """4-8 pots and styrofoam boxes together at a house front (very common, W§6): footprint about 1.3 x 0.5 m along local X
    (back edge at y = +0.25 against the wall, front = -Y). Variant 0: 6 items (styrofoam box of green onions, terracotta and
    plastic pots with flowers and a leafy plant); 1: 4 items + a tomato in a styrofoam box on a stake; 2: 8 items, the back row on
    a low plank stand."""
    pots = ["IW_Tree_PotTerracotta", "IW_Nature_PotCream", "IW_Nature_PotGrey", "IW_Tree_PotTerracotta", "IW_Nature_PotOrange",
            "IW_Nature_PotCream", "IW_Nature_PotGreen"]
    kinds = ["marigold", "petunia", "leafy", "salvia", "grass", "leafy"]
    if variant == 0:
        styro_box(mb, rng, (-0.38, 0.08, 0), 0.55, 0.34, 0.24, "onion", q)
        spots = [(0.12, 0.1, 0.13, 0.17, 0.28), (0.45, 0.12, 0.10, 0.13, 0.22), (0.3, -0.16, 0.08, 0.10, 0.17),
                 (-0.05, -0.18, 0.07, 0.09, 0.15), (-0.55, -0.2, 0.09, 0.11, 0.2)]
    elif variant == 1:
        styro_box(mb, rng, (0.2, 0.06, 0), 0.6, 0.38, 0.28, "tomato", q)
        spots = [(-0.3, 0.1, 0.12, 0.16, 0.26), (-0.55, -0.12, 0.09, 0.12, 0.2), (0.62, -0.1, 0.08, 0.1, 0.16)]
    else:
        for x in (-0.55, 0.55):     # plank stand: two blocks, one plank (back row 0.3 m up)
            NL.add_box(mb, (x, 0.12, 0.14), (0.1, 0.24, 0.28), "IW_Nature_ConcretePad")
        NL.add_box(mb, (0, 0.12, 0.295), (1.35, 0.26, 0.03), "IW_Tree_Stick")
        spots = [(-0.45, 0.12, 0.08, 0.10, 0.17, 0.31), (-0.15, 0.12, 0.07, 0.09, 0.14, 0.31), (0.15, 0.12, 0.08, 0.10, 0.16, 0.31),
                 (0.45, 0.12, 0.07, 0.09, 0.15, 0.31)]
        styro_box(mb, rng, (-0.35, -0.16, 0), 0.5, 0.3, 0.22, "flowers", q)
        spots += [(0.12, -0.18, 0.11, 0.14, 0.24), (0.42, -0.15, 0.09, 0.12, 0.2), (0.66, -0.2, 0.07, 0.09, 0.15)]
    for i, s in enumerate(spots):
        x, y, r0, r1, h = s[:5]
        z = s[5] if len(s) > 5 else 0.0
        mat = pots[(i + variant) % len(pots)]
        pot_plant(mb, rng, (x, y, z), r0, r1, h, mat, kinds[(i + 2 * variant) % len(kinds)], q)
