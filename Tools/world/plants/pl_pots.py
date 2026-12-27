"""pl_pots.py - the family POTS, GREEN CURTAINS AND VEGETABLES (Design/AssetQuality/plants/orders/pots.md): Tree_Potted_*, Tree_PottedCluster*, Tree_GreenCurtain*, Tree_CropRow*.

One group = one person's work of twenty years: pots of all ages and kinds mixed, tall ones at the wall, something dead, something empty, string, labels, dry leaves behind. Places as in nature_lib.py:
  Tree_Potted_*         free-standing, front -Y, within 0.48 m of its origin
  Tree_PottedCluster*   1.3 x 0.5 m along X, back edge y = +0.25 against the house wall, front -Y
  Tree_GreenCurtain*    net 1.8 m wide in the plane y = 0, planters at its foot, wall 0.15 to 0.3 m behind it (+Y)
  Tree_CropRow*         3 m along X on the line of its ridge
Code: pots_mesh.py (records, vessels), pots_plants.py (species), pots_things.py (pots, boxes, small things), pots_ware.py (wear atlas), tex_pots.py (leaf atlas)."""
import math

import numpy as np

import atlas as A
import pl_common as PC
import pots_mesh as PM
import pots_plants as PP
from pots_mesh import LEAF, MATT, SHINE, Frame, box, lerp, part, pole, polar, rng_of, soil_box, unit, ware
from pots_things import Group

FAMILY = "pots"
FAR_CELLS = {"far_" + k: tuple(max(20, 4 * round(q * 0.78 / 4)) for q in v[:2]) for k, v in PP.ARCH.items()}      # level 2 begins at 24 m: 40 pixels a metre are enough
SOIL = "IW_Nature_Soil"


# ---------------------------------------------------------------- pieces

def door(g):
    """The group at the door: a big hydrangea after its bloom in the glazed pot carries it; geranium, a fish box of onions, the fat little tree, periwinkle, one dead, three empty."""
    g.pot("blueglaze", 0.300, 0.060, 0.315, plant="ajisai_big", soil="soil_b", k=0.92, tilt=0.01)
    g.styro(-0.385, 0.085, 0.05, (0.50, 0.33, 0.20), plants=[("negi_a", -0.02, 0.05, 1.0, 0.0), ("shiso_b", 0.13, -0.075, 1.05, 1.0), ("weeds_b", -0.17, -0.09, 0.9, 0.0)])
    g.pot("clay", -0.105, -0.115, 0.205, plant="pela_a", saucer="clay", k=1.05)
    s = g.pot("glazed", 0.110, -0.185, 0.150, plant="crassula_b", soil="soil_b")
    s = g.pot("clay_moss", -0.330, -0.185, 0.125, plant="dead_b", soil="soil_c", tilt=0.05)
    g.label(s, 0.03, -0.015, 0.4)
    g.pot("green", 0.500, -0.150, 0.185, plant="vinca_b", k=1.05)
    g.empty("black", 0.610, 0.130, 0.115, n=4)
    g.litter((-0.62, -0.20, 0.62, 0.24), 22, seed=1)
    g.moss_foot(-0.105, -0.115, 0.10, n=2)
    g.moss_foot(0.300, 0.06, 0.12, n=2, a0=-2.6, spread=0.6)
    g.moss_foot(-0.385, -0.085, 0.0, n=3, a0=-1.57, spread=0.2)


def tomato_box(g):
    """Vegetables in the street: two tomatoes and an egg-plant in fish boxes and a tin, stakes, string, a can with water. The one with height."""
    s = g.styro(-0.34, 0.075, -0.06, (0.56, 0.33, 0.22), soil="soil_box", plants=[("tomato_a", -0.13, 0.02, 1.0, 0.4), ("weeds_b", 0.20, -0.09, 1.0, 0.0), ("weeds_b", -0.02, -0.10, 0.8, 2.0)])
    for x, y, h in ((-0.105, 0.035, 1.02), (0.13, 0.02, 0.92)):
        g.stake(s, x, y, -0.12, h, 0.0055, lean=0.02 * (1 if x > 0 else -1))
    for z in (0.22, 0.47, 0.72):
        g.tie(s, (-0.115, 0.030, z), 0.012)
    g.plant("tomato_d", s.then(Frame((0.12, 0.01, 0.0))), 0.95)
    g.tin(0.105, 0.115, 0.0, 0.12, plant="nasu_a", k=0.92)
    g.pot("clay", 0.385, 0.110, 0.225, plant="shiso_a", soil="soil_c", k=0.95)
    g.pot("black", 0.215, -0.150, 0.155, plant="nira_a", k=0.55, soil="soil_c")
    g.bucket(0.505, -0.110, soil="water", fill=0.62, d=0.265, h=0.245)
    g.empty("clay_new", 0.020, -0.165, 0.115, n=3)
    g.trowel(-0.02, -0.03, 0.012, 0.4, S=s)
    g.litter((-0.62, -0.18, 0.62, 0.24), 16, seed=2)
    g.moss_foot(-0.34, -0.105, 0.0, n=3, a0=-1.57, spread=0.2)


def plank_stand(g):
    """Two blocks, a plank, small pots in a row on it; before and beside it the big ones: a red hibiscus, white periwinkle."""
    z = g.block(-0.40, 0.115, 0.0, 0.04)
    g.block(0.16, 0.120, 0.0, -0.05)
    z = g.plank(-0.12, 0.115, z, 0.96, 0.20)
    g.pot("clay_moss", -0.520, 0.110, 0.140, z=z, plant="crassula_b", soil="soil_b", k=0.9)
    g.pot("white", -0.350, 0.120, 0.160, z=z, plant="mari_b", k=1.0)
    g.pot("glazed", -0.165, 0.105, 0.150, z=z, plant="omoto_b", soil="soil_b", k=0.95)
    g.pot("clay", 0.010, 0.125, 0.135, z=z, plant="weeds_b", soil="soil_c")
    g.pot("brown", 0.185, 0.110, 0.155, z=z, plant="pela_b", soil="soil_a", k=1.0)
    g.pot("white", 0.470, 0.060, 0.290, plant="hibi_a", soil="soil_a", k=0.95)
    g.pot("green", -0.430, -0.135, 0.215, plant="vinca_a", k=0.95)
    g.pot("clay", 0.000, -0.135, 0.205, plant="fern_b", soil="soil_b", saucer="brown")
    g.pot("clay", 0.260, -0.165, 0.140, plant="dead_b", soil="soil_c", k=0.9)
    g.empty("clay", -0.205, -0.165, 0.120, n=1, lying=True, yaw=0.7)
    g.litter((-0.58, -0.08, 0.60, 0.24), 18, seed=3)


def block_rail(g):
    """A row of blocks along the wall as a shelf, pots on it and at its foot, chrysanthemums for November with their stakes, a hibiscus in the middle."""
    z = g.block(-0.42, 0.125, 0.0, 0.02)
    g.block(-0.015, 0.130, 0.0, -0.02)
    g.block(0.395, 0.120, 0.0, 0.03)
    for i, (x, name, kind, d) in enumerate(((-0.50, "kiku_b", "brown", 0.180), (-0.285, "kiku_b", "brown", 0.180), (0.02, "hibi_b", "clay", 0.235))):
        s = g.pot(kind, x, 0.115, d, z=z, plant=name, soil="soil_c" if i == 1 else "soil_a", k=(1.05, 0.97, 1.0)[i])
        if i < 2:
            for q in range(3):
                a = 0.5 + q * 2.094
                g.stake(s, 0.052 * math.cos(a), 0.052 * math.sin(a), -0.08, 0.40 - 0.03 * i, 0.0034, "stick" if q else "pole_green", lean=0.03, to=a)
            g.tie(s, (0.0, 0.0, 0.26), 0.050)
            g.label(s, 0.05, -0.045, 0.2)
    g.pot("clay_moss", 0.265, 0.125, 0.155, z=z, plant="crassula_b", k=0.95, soil="soil_b")
    g.pot("glazed", 0.480, 0.115, 0.190, z=z, plant="aloe_b", soil="soil_c")
    g.pot("white", -0.350, -0.125, 0.205, plant="mari_a", k=1.0)
    g.pot("clay", -0.095, -0.140, 0.170, plant="omoto_a", k=0.9, soil="soil_b")
    g.pot("green", 0.335, -0.130, 0.205, plant="vinca_a", k=0.92, saucer="green")
    g.empty("black", 0.555, -0.120, 0.105, n=5)
    g.empty("clay_new", 0.130, -0.170, 0.105, n=2, upside=True)
    g.litter((-0.60, -0.06, 0.60, 0.10), 14, seed=4)
    g.moss_foot(-0.02, 0.02, 0.0, n=2, a0=-1.57, spread=0.3)


def fish_boxes(g):
    """Three fish boxes, askew on planks and stones: onions, garlic chives, perilla; the farthest gave up."""
    z0 = g.block(-0.40, 0.100, 0.0, 0.10)
    g.block(0.065, 0.120, 0.0, -0.08)
    z = g.plank(-0.17, 0.100, z0, 0.98, 0.20, yaw=0.02)
    g.styro(-0.33, 0.080, 0.07, (0.48, 0.31, 0.175), z=z, soil="soil_box", plants=[("negi_a", 0.0, 0.055, 0.98, 0.0), ("nira_a", 0.0, -0.075, 0.85, 0.3)], tilt=0.02)
    g.styro(0.155, 0.085, -0.09, (0.42, 0.30, 0.165), z=z, soil="soil_box", plants=[("shiso_a", -0.10, 0.03, 0.80, 0.0), ("shiso_b", 0.085, -0.03, 0.95, 1.3), ("weeds_b", 0.02, -0.08, 0.8, 0.0)])
    g.styro(0.375, -0.115, 0.12, (0.46, 0.25, 0.150), soil="soil_box", plants=[("vinca_row", 0.0, 0.0, 0.78, 0.0)], tilt=-0.015)
    g.pot("clay", 0.530, 0.120, 0.180, plant="negi_b", soil="soil_c", k=0.95)
    g.pot("blue", -0.030, -0.150, 0.160, plant="pela_b", k=0.92)
    g.empty("grey", -0.215, -0.150, 0.130, n=2, lying=True, yaw=2.4)
    g.can(-0.455, -0.150, 0.0, 0.35)
    g.litter((-0.60, -0.10, 0.60, 0.22), 14, seed=5)


def stock_corner(g):
    """Where the pots go when the plants are gone: stacks, a bucket of poles, the hose, the can; one pot still lives."""
    g.empty("clay", -0.500, 0.105, 0.235, n=4)
    g.empty("brown", -0.285, 0.135, 0.180, n=5)
    g.empty("clay_moss", -0.330, -0.085, 0.150, n=2, lying=True, yaw=0.9)
    g.empty("black", -0.120, 0.120, 0.120, n=6, yaw=0.3)
    s = g.bucket(0.090, 0.110, soil=None, d=0.265, h=0.25, fill=0.10)
    r = rng_of("poles")
    for i in range(5):
        a, q = i * 1.257 + 0.4, 0.075
        g.stake(s, -q * math.cos(a) * 0.7, -q * math.sin(a) * 0.7 - 0.02, 0.0, (0.86, 0.72, 0.93, 0.64, 0.80)[i], 0.0055 if i % 2 else 0.0075, "pole_green" if i % 2 else "bamboo", lean=0.10 + 0.02 * i, to=a)
    g.pot("white", 0.345, 0.095, 0.250, plant="shiso_a", soil="soil_b", k=0.92, tilt=0.03)
    g.planter(0.330, -0.150, -0.05, (0.56, 0.19, 0.155), "box_brown", soil="soil_c", plants=[("vinca_roww", 0.0, 0.0, 0.86, 0.0)])
    g.can(0.555, 0.105, 0.0, 2.6)
    g.hose(-0.130, -0.130, 0.0, 0.125, 2.4, end=0.25)
    g.saucer(-0.505, -0.120, 0.095, 0.0, "brown")
    g.saucer(-0.500, -0.117, 0.090, 0.012, "brown")
    g.litter((-0.60, -0.18, 0.62, 0.22), 26, seed=6)


def old_house(g):
    """Beside an old door: palm in the blue pot, kumquat, lily-turf straps, fern: nothing new for twenty years, everything alive; the white periwinkle sows itself."""
    g.pot("blueglaze", -0.420, 0.070, 0.290, plant="rhapis_a", soil="soil_b", k=1.0, tilt=0.012)
    g.pot("browngl", 0.355, 0.065, 0.300, plant="kumquat_a", soil="soil_b", k=1.12)
    g.pot("clay_moss", -0.110, 0.115, 0.200, plant="fern_b", soil="soil_b", lift=0.0)
    g.pot("glazed", -0.215, -0.130, 0.185, plant="omoto_a", soil="soil_b", k=0.95)
    g.pot("clay_moss", 0.080, -0.125, 0.165, plant="omoto_b", soil="soil_b")
    g.pot("white", 0.560, 0.120, 0.165, plant="spider_b", soil="soil_c", k=0.95)
    g.pot("white", 0.500, -0.130, 0.200, plant="vinca_a", soil="soil_b", k=1.0)
    g.empty("clay_moss", 0.215, -0.170, 0.110, n=2, upside=True)
    g.litter((-0.60, -0.20, 0.62, 0.22), 26, seed=7)
    g.moss_foot(-0.42, 0.07, 0.10, n=3, a0=-1.7, spread=0.8)
    g.moss_foot(0.355, 0.065, 0.11, n=3, a0=-1.4, spread=0.8)


def crate_group(g):
    """A crate turned over as a table, a fish box, geraniums: beside the kitchen door."""
    z = g.crate(-0.385, 0.075, 0.0, 0.06)
    g.pot("clay", -0.485, 0.090, 0.200, z=z, plant="pela_a", soil="soil_a", k=1.0)
    g.pot("white", -0.275, 0.060, 0.160, z=z, plant="spider_a", k=0.85, yaw=0.2)
    g.styro(0.145, 0.095, 0.03, (0.50, 0.29, 0.20), soil="soil_box", plants=[("nasu_a", -0.05, 0.02, 0.78, 2.0), ("nira_a", 0.15, -0.06, 0.55, 0.0)])
    g.pot("grey", 0.500, 0.080, 0.250, plant="ajisai_rose", k=0.90, soil="soil_c")
    g.pot("clay_moss", -0.085, -0.150, 0.150, plant="dead_b", soil="soil_c")
    g.pot("green", 0.150, -0.150, 0.185, plant="mari_b", k=1.05)
    g.pot("clay", 0.360, -0.160, 0.140, plant="crassula_b", k=0.78, soil="soil_b")
    g.empty("clay", -0.300, -0.175, 0.125, n=3)
    g.litter((-0.60, -0.18, 0.62, 0.22), 16, seed=8)


def proud(g):
    """The house where somebody waters twice a day: an oleander in the big pot, a box of pink periwinkle before it, marigold, geranium."""
    g.pot("browngl", -0.330, 0.045, 0.370, plant="olea_a", soil="soil_a", k=0.98, h=0.29)
    g.pot("clay", 0.045, 0.095, 0.240, plant="pela_c", soil="soil_a", k=1.12)
    g.pot("white", 0.310, 0.090, 0.235, plant="vinca_a", soil="soil_a", k=1.05)
    g.planter(0.080, -0.165, 0.02, (0.65, 0.21, 0.175), "box_salmon", soil="soil_a", plants=[("vinca_row", 0.0, 0.0, 1.0, 0.0)])
    g.pot("clay_moss", 0.545, 0.105, 0.170, plant="omoto_b", soil="soil_b", k=1.0)
    g.pot("green", 0.530, -0.120, 0.190, plant="mari_b", soil="soil_a", k=1.1)
    g.pot("clay", -0.420, -0.190, 0.130, plant="weeds_a", soil="soil_b")
    g.empty("clay", 0.660, 0.000, 0.110, n=3)
    g.can(-0.600, -0.090, 0.0, 1.9)
    g.litter((-0.60, -0.20, 0.62, 0.22), 16, seed=9)
    g.moss_foot(-0.330, 0.055, 0.13, n=2, a0=-1.7, spread=0.8)


def summer_row(g):
    """Two long boxes full of one colour, behind them the hydrangea that stood here in June and a hibiscus."""
    g.pot("grey", -0.340, 0.075, 0.295, plant="ajisai_rose", soil="soil_a", k=1.05)
    g.pot("brown", 0.060, 0.090, 0.245, plant="hibi_b", soil="soil_a", k=1.08)
    g.tin(0.400, 0.110, 0.0, 0.10, plant="shiso_a", k=0.95)
    g.planter(-0.290, -0.165, -0.02, (0.62, 0.21, 0.175), "box_brown", soil="soil_a", plants=[("vinca_roww", 0.0, 0.0, 0.97, 0.0)])
    g.planter(0.330, -0.160, 0.03, (0.56, 0.21, 0.175), "box_salmon", soil="soil_a", plants=[("mari_a", -0.130, 0.0, 0.95, 0.0), ("mari_b", 0.120, 0.0, 1.05, 1.5)])
    g.pot("clay_moss", 0.590, 0.110, 0.150, plant="dead_b", soil="soil_c")
    g.empty("black", -0.625, 0.060, 0.115, n=5)
    g.litter((-0.60, -0.10, 0.62, 0.22), 14, seed=23)


# ---------------------------------------------------------------- single places (Tree_Potted_*), within 0.48 m of the middle

def three_pots(g):
    g.pot("clay", -0.285, 0.030, 0.235, plant="pela_a", saucer="clay", k=1.05)
    g.pot("clay_moss", 0.050, 0.070, 0.240, plant="vinca_a", soil="soil_b", k=1.0)
    g.pot("brown", 0.320, -0.010, 0.195, plant="crassula_a", k=1.0)
    g.empty("clay", 0.130, -0.150, 0.100, n=1, lying=True, yaw=0.4)
    g.litter((-0.40, -0.10, 0.42, 0.16), 8, seed=10)


def salmon_box(g):
    s = g.planter(0.0, 0.0, 0.0, (0.65, 0.23, 0.185), "box_salmon", soil="soil_a", plants=[("vinca_row", 0.0, 0.0, 1.05, 0.0), ("weeds_b", 0.275, -0.05, 0.8, 1.0)])
    g.label(s, -0.14, -0.09, 0.1)
    g.pot("clay", 0.030, -0.215, 0.130, plant="mari_b", soil="soil_b", k=0.80)
    g.litter((-0.36, -0.20, 0.36, 0.16), 6, seed=11)


def school_andon(g):
    s = g.pot("blue", 0.0, 0.0, 0.300, plant="andon_a", soil="soil_c", yaw=0.4, h=0.245)
    g.andon(s, 0.135, 0.78, (0.27, 0.51, 0.745))
    g.label(s, 0.02, -0.115, 0.0, 0.085)
    g.empty("clay", 0.225, 0.100, 0.115, n=2)
    g.litter((-0.22, -0.24, 0.26, 0.20), 6, seed=12)


def string_box(g):
    """Planter with a bar over it and strings: morning glories that climb."""
    s = g.planter(0.0, 0.0, 0.0, (0.62, 0.24, 0.190), "box_brown", soil="soil_c", plants=[("weeds_b", 0.12, -0.06, 1.0, 0.0)])
    for x in (-0.275, 0.275):
        g.stake(s, x, 0.0, -0.12, 0.80, 0.0055, lean=0.01, to=0.0 if x > 0 else math.pi)
    if g.lod < 2:
        pole(g.mb, s, [(-0.305, 0, 0.785), (0, 0.002, 0.779), (0.305, 0, 0.787)], 0.0055, "bamboo", MATT, 5)
        for i in range(5):
            x = -0.22 + i * 0.11
            pole(g.mb, s, [(x, 0, 0.0), (x + 0.004, 0.003, 0.4), (x, 0, 0.782)], 0.0015, "jute", MATT, 3, cap=False)
        for x in (-0.275, 0.275):
            g.tie(s, (x, 0, 0.780), 0.010)
    g.plant("asagao_strings", s, 1.0)


def aloe_pot(g):
    g.pot("browngl", 0.0, 0.0, 0.300, plant="aloe_a", soil="soil_c", k=1.12, tilt=0.02)
    g.pot("clay", 0.255, -0.085, 0.120, plant="aloe_b", k=0.62, soil="soil_c")
    g.moss_foot(0.0, 0.0, 0.11, n=3, a0=-1.8)
    g.litter((-0.25, -0.20, 0.30, 0.20), 7, seed=14)


def blue_palm(g):
    g.pot("blueglaze", 0.0, 0.0, 0.310, plant="rhapis_b", soil="soil_b", tilt=0.012, k=1.05)
    g.moss_foot(0.0, 0.0, 0.10, n=2, a0=-1.2)
    g.litter((-0.24, -0.22, 0.26, 0.20), 8, seed=15)


def onion_box(g):
    s = g.styro(0.0, 0.0, 0.03, (0.56, 0.35, 0.215), soil="soil_box", plants=[("negi_a", -0.045, 0.075, 1.0, 0.0), ("negi_b", 0.20, 0.06, 1.0, 0.0), ("shiso_b", 0.165, -0.075, 1.0, 0.4), ("nira_a", -0.10, -0.085, 0.95, 0.1)])
    g.label(s, 0.03, -0.12, 0.1)
    g.trowel(-0.09, -0.01, 0.014, 2.4, S=s)
    g.moss_foot(0.0, -0.175, 0.0, n=3, a0=-1.57, spread=0.25)
    g.empty("black", 0.345, 0.085, 0.105, n=3)


def spider_stack(g):
    top = g.block(0.020, 0.040, 0.0, 0.15)
    g.pot("white", -0.030, 0.030, 0.200, z=top, plant="spider_a", soil="soil_b", yaw=0.3, k=1.05)
    g.empty("clay", 0.300, 0.050, 0.175, n=4)
    g.empty("black", 0.290, -0.145, 0.110, n=3, lying=True, yaw=0.6)
    g.pot("clay_moss", -0.310, -0.040, 0.150, plant="weeds_a", soil="soil_b")
    g.litter((-0.38, -0.18, 0.40, 0.18), 10, seed=17)


def mums(g):
    for i, (x, y, name, k) in enumerate(((-0.215, 0.030, "kiku_a", 1.0), (0.085, 0.055, "kiku_a", 0.90), (0.330, -0.010, "kiku_b", 1.0))):
        s = g.pot("brown" if i != 1 else "clay", x, y, (0.240, 0.225, 0.180)[i], plant=name, soil="soil_a" if i else "soil_c", k=k)
        for q in range(3 if i < 2 else 2):
            a = 0.4 + q * 2.094 + i
            g.stake(s, 0.062 * math.cos(a), 0.062 * math.sin(a), -0.10, (0.52, 0.46, 0.40)[i] + 0.03 * q, 0.0036, "stick" if (q + i) % 3 else "pole_green", lean=0.035, to=a)
        g.tie(s, (0, 0, 0.30 - 0.05 * i), 0.055)
        g.label(s, -0.05, -0.06, 0.3 * i)
    g.empty("clay", -0.030, -0.140, 0.100, n=2, upside=True)
    g.litter((-0.34, -0.16, 0.42, 0.16), 8, seed=18)


def hydrangea_pot(g):
    g.pot("grey", -0.065, 0.020, 0.320, plant="ajisai_big", soil="soil_a", k=0.98)
    g.pot("glazed", 0.305, -0.090, 0.170, plant="omoto_b", soil="soil_b")
    g.saucer(-0.300, -0.190, 0.075, 0.0, "brown")
    g.litter((-0.30, -0.20, 0.36, 0.18), 10, seed=19)


def hibiscus_pot(g):
    s = g.pot("white", -0.050, 0.020, 0.300, plant="hibi_a", soil="soil_a", k=1.05)
    g.stake(s, 0.03, 0.02, -0.15, 0.62, 0.0055, "bamboo", lean=0.03)
    g.tie(s, (0.02, 0.01, 0.34), 0.020)
    g.pot("clay", 0.265, -0.080, 0.165, plant="mari_b", soil="soil_a", k=0.95)
    g.empty("clay_moss", 0.300, 0.130, 0.125, n=2)
    g.litter((-0.30, -0.20, 0.36, 0.18), 8, seed=24)


def oleander_pot(g):
    g.pot("blueglaze", 0.0, 0.020, 0.410, plant="olea_a", soil="soil_a", k=1.0, tilt=0.01, h=0.33)
    g.moss_foot(0.0, 0.02, 0.11, n=3, a0=-1.4)
    g.litter((-0.30, -0.26, 0.32, 0.20), 10, seed=25)


def olive_pot(g, name="olive_a", yaw=0.0, seed=26):
    """Potted olive beside a door (the two at the cafe): a tall pale pot, stones and two dry leaves on the earth."""
    g.pot("white", 0.0, 0.0, 0.350, plant=name, soil="soil_b", k=1.0, tilt=0.006, h=0.345, yaw=yaw)
    g.litter((-0.24, -0.26, 0.26, 0.20), 5, seed=seed)


def olive_pot_b(g):
    olive_pot(g, "olive_b", 1.9, 27)


def tired_tomato(g):
    s = g.pot("black", -0.090, 0.020, 0.290, plant="tomato_a", soil="soil_c", fill=0.80, k=0.86)
    g.stake(s, 0.016, 0.012, -0.18, 0.86, 0.0055, lean=0.012)
    for z in (0.20, 0.43, 0.66):
        g.tie(s, (0.006, 0.006, z), 0.013)
    g.pot("clay", 0.235, 0.045, 0.185, plant="shiso_b", soil="soil_c")
    g.bucket(0.215, -0.185, soil="water", d=0.205, h=0.185, fill=0.55)
    g.litter((-0.28, -0.18, 0.12, 0.20), 9, seed=20)


def given_up(g):
    """Nobody waters here since the rains: a dead one, one full of weeds, the can still beside it."""
    g.pot("white", -0.225, 0.040, 0.240, plant="dead_a", soil="soil_c", tilt=0.035)
    g.pot("clay_moss", 0.055, 0.075, 0.215, plant="weeds_a", soil="soil_b", k=1.15)
    g.can(0.285, -0.060, 0.0, 2.5)
    g.empty("clay", -0.050, -0.165, 0.130, n=1, lying=True, yaw=2.9)
    g.litter((-0.36, -0.20, 0.30, 0.18), 14, seed=21)
    g.moss_foot(0.055, 0.075, 0.09, n=3, a0=-1.6)


# ---------------------------------------------------------------- green curtains

def _frame(g, w, h, y=0.0, bar=True):
    """Poles that carry the net, a bar on top, string at the corners."""
    F = Frame((0, 0, 0))
    for x in (-w / 2 - 0.02, w / 2 + 0.02):
        if g.lod < 2:
            pole(g.mb, F, [(x, y, 0.0), (x * 1.002, y + 0.006, h * 0.5), (x, y, h + 0.05)], 0.0085, "pole_green", SHINE, 6 if g.lod == 0 else 4, v=(0, 1))
    if bar and g.lod < 2:
        pole(g.mb, F, [(-w / 2 - 0.07, y, h), (0, y, h - 0.012), (w / 2 + 0.07, y, h + 0.004)], 0.0085, "bamboo", MATT, 6 if g.lod == 0 else 4)
        for x in (-w / 2 - 0.02, w / 2 + 0.02):
            g.tie(F, (x, y, h), 0.015, "tape_blue")


def asagao_curtain(g):
    """Morning glories on a net before a window. In the evening nothing is open: this morning's flowers hang as violet rags, tomorrow's are rolled up."""
    _frame(g, 1.76, 2.18)
    g.planter(-0.44, 0.0, 0.0, (0.72, 0.24, 0.190), "box_brown", soil="soil_c", plants=[("weeds_b", -0.2, -0.05, 1.0, 0.0)])
    g.planter(0.36, -0.01, 0.02, (0.65, 0.23, 0.185), "box_salmon", soil="soil_c", plants=[("tuft_a", 0.18, -0.03, 0.8, 0.0)])
    _net(g, "asagao_net", 2.18)
    g.pot("clay", 0.795, -0.115, 0.145, plant="dead_b", soil="soil_c")
    g.can(-0.60, -0.265, 0.0, 0.2)
    g.litter((-0.85, -0.24, 0.85, 0.12), 24, seed=30)


def goya_curtain(g):
    """Bitter melon: a wall of cut leaves with holes for the light, warty fruit, one that nobody picked has turned orange."""
    _frame(g, 1.78, 2.24)
    s = [g.planter(-0.46, 0.0, 0.0, (0.72, 0.26, 0.220), "box_salmon", soil="straw"), g.planter(0.38, 0.0, -0.02, (0.72, 0.26, 0.220), "box_salmon", soil="straw")]
    _net(g, "goya_net", 2.24)
    g.empty("black", 0.830, -0.080, 0.110, n=3)
    g.bucket(-0.72, -0.270, soil="water", d=0.235, h=0.215, fill=0.6)
    g.litter((-0.85, -0.24, 0.85, 0.12), 26, seed=31)


def goya_young(g):
    """The same idea with less success: the net half full, the feet bare, blue tape."""
    _frame(g, 1.76, 2.20)
    g.styro(-0.45, 0.0, 0.02, (0.60, 0.30, 0.22), soil="soil_box", plants=[("shiso_b", 0.20, -0.06, 0.8, 0.0)])
    g.styro(0.36, 0.0, -0.03, (0.60, 0.30, 0.22), soil="soil_box", plants=[("weeds_b", -0.2, -0.07, 1.0, 0.0)])
    _net(g, "goya_thin", 2.20)
    g.pot("clay", 0.780, -0.05, 0.180, plant="pela_c", k=0.85)
    g.hose(-0.05, -0.30, 0.0, 0.13, 2.2, end=0.3)
    g.litter((-0.85, -0.24, 0.85, 0.12), 22, seed=32)


def _net(g, name, h):
    if g.lod < 2:
        g.plant(name, Frame(), thin=0.50)
        return
    P = PP.plant(name)
    P.far(g.mb, Frame((0, -0.05, 0)), "far_" + name, 0.0, both=False)
    P.far(g.mb, Frame((0, 0.03, 0), yaw=math.pi), "far_" + name, 0.0, both=False)


# ---------------------------------------------------------------- vegetables: 3 m of a row with its ridge

def ridge(g, w=0.62, h=0.075, film=False, x0=-1.6, x1=1.6, mounds=()):
    """Earth heaped up along the row: middle at z = h - 0.03, borders under the ground of the plot. film: black sheet with holes, as every garden has it."""
    r = rng_of("ridge", g.seed)
    nx, ny = ((26, 6), (10, 4), (3, 2))[g.lod]
    X, Y = np.linspace(x0, x1, nx + 1), np.linspace(-w / 2, w / 2, ny + 1)
    H = np.zeros((nx + 1, ny + 1))
    for i, x in enumerate(X):
        for j, y in enumerate(Y):
            q = abs(y) / (w / 2)
            H[i, j] = h * (1 - q ** 2.4) - 0.045 * (q > 0.99) + (r.normal(0, 0.007) if g.lod == 0 else 0) - 0.012
            for mx in mounds:
                H[i, j] += 0.030 * math.exp(-((x - mx) ** 2 + y * y) / 0.018)
    if g.lod == 0:
        Y = Y[None] + np.where(np.abs(Y) > w / 2 - 1e-6, 1, 0)[None] * r.normal(0, 0.022, (nx + 1, 1)) * np.sign(Y)
    else:
        Y = np.repeat(Y[None], nx + 1, 0)
    gx, gy = np.gradient(H, X, np.linspace(-w / 2, w / 2, ny + 1))
    ids = [[g.mb.v((X[i], Y[i, j], H[i, j])) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            col = [(0.62 + 0.38 * abs(2 * t / ny - 1), 0.78 + 0.22 * abs(2 * t / ny - 1), 1.0, 1.0) for _, t in q]
            g.mb.face([ids[a][b] for a, b in q], [(X[a], Y[a, b]) for a, b in q], SOIL, [tuple(unit((-gx[a, b], -gy[a, b], 1))) for a, b in q], col)


def _row(g, names, xs, zs=0.05, thin=0.42, jitter=0.03, yaw=None, k=1.0):
    r = rng_of("row", g.seed)
    out = []
    for i, x in enumerate(xs):
        F = Frame((x + r.normal(0, jitter), r.normal(0, jitter), zs), yaw=r.uniform(0, 6.28) if yaw is None else yaw, lean=abs(r.normal(0, 0.03)), lean_to=r.uniform(0, 6.28))
        g.plant(names[i % len(names)], F, k * r.uniform(0.92, 1.06), thin)
        out.append(F)
    return out


def far_row(g, name, h):
    """Level 2 of a long plant: its picture along the row, twice, leaning apart, so the row has a body."""
    P = PP.plant(name)
    for s in (-1, 1):
        P.far(g.mb, Frame((0, 0.10 * s, 0.0), lean=0.10 * s, lean_to=math.pi, yaw=0.0 if s < 0 else math.pi), "far_" + name, 0.0, both=False)


def tomato_row(g, names=("tomato_b", "tomato_c"), seed=0):
    """Tomatoes at the end of their time on a frame of garden poles: brown below, the last fruit on top."""
    xs = [-1.28, -0.78, -0.27, 0.24, 0.75, 1.26]
    ridge(g, mounds=xs)
    F = Frame()
    r = rng_of("frame", g.seed)
    if g.lod < 2:
        for x in xs:
            for s in (-1, 1):
                a = np.array([x + r.normal(0, 0.02), 0.26 * s, -0.02])
                b = np.array([x + r.normal(0, 0.02), -0.055 * s, 1.80 + r.normal(0, 0.03)])
                if s < 0 or xs.index(x) % 2 == 0:
                    pole(g.mb, F, [a, b], 0.0080, "pole_green", SHINE, 5 if g.lod == 0 else 3)
        pole(g.mb, F, [(-1.46, 0, 1.63), (0, 0.004, 1.615), (1.46, 0, 1.635)], 0.0080, "pole_green", SHINE, 5 if g.lod == 0 else 3)
        for x in xs:
            g.tie(F, (x, 0, 1.625), 0.016, "tape_blue" if xs.index(x) % 2 else "jute", ends=xs.index(x) % 3 == 0)
    for i, x in enumerate(xs):
        F1 = Frame((x + 0.03, -0.170, 0.045), R=_lean_y(0.095))
        g.plant(names[i % len(names)], F1, (1.0, 0.94, 1.04, 0.97, 1.02, 0.90)[i], 0.45)
        P = PP.plant(names[i % len(names)])
        for z in (0.42, 0.98) if i % 2 == 0 else (min(0.80, 0.62 * P.pts[-1][2]),):
            q = P.pts[min(len(P.pts) - 1, int(round(z / P.pts[-1][2] * (len(P.pts) - 1))))]
            if (i + (z > 0.5)) % 2:
                g.bow(F1, q, 0.030, 1.9 * i)
            else:
                g.tie(F1, q, 0.015)
    g.litter((-1.4, -0.32, 1.4, 0.32), 14, z=0.02, seed=40)


def _lean_y(a):
    """Leans towards +y."""
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])


def _yaw(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def tomato_row2(g):
    tomato_row(g, ("tomato_c", "tomato_d", "tomato_b"), 1.0)


def nasu_row(g, names=("nasu_a", "nasu_b"), k=1.0, stakes=True):
    """Egg-plants, big tired leaves with holes, each on its stake, straw between."""
    xs = [-1.22, -0.61, 0.0, 0.61, 1.22]
    ridge(g, mounds=xs)
    Fs = _row(g, names, xs, 0.055, k=k)
    if stakes:
        for i, F in enumerate(Fs):
            g.stake(F, 0.02, 0.02, -0.05, 0.72 + 0.05 * (i % 3), 0.0080, "pole_green" if i % 2 else "bamboo", lean=0.10 * (-1) ** i, to=0.8)
            g.tie(F, (0.02, 0.02, 0.22), 0.016)
    g.litter((-1.4, -0.30, 1.4, 0.30), 12, z=0.03, seed=41)
    _weeds(g, 5)


def nasu_cut(g):
    """Cut back in July for the autumn crop: bare forks with new small leaves, the cut leaves lie dry in the row."""
    nasu_row(g, ("nasu_c",), 1.15, True)
    g.litter((-1.4, -0.34, 1.4, 0.34), 30, z=0.03, seed=42)


def _weeds(g, n):
    """What nobody pulled out along the foot of the ridge."""
    r = rng_of("rowweeds", g.seed)
    for i in range(n):
        s = -1 if i % 2 else 1
        F = Frame((r.uniform(-1.4, 1.4), s * r.uniform(0.24, 0.33), 0.0), yaw=r.uniform(0, 6.28))
        g.plant(("weeds_c", "tuft_a", "weeds_a")[i % 3], F, r.uniform(0.8, 1.2), 0.5, far=g.lod < 2)


def kyuri_row(g):
    """Cucumbers on a net between poles, over by Bon: paper-brown below, mildew above, one forgotten fruit gone yellow and thick."""
    ridge(g, 0.60)
    F = Frame()
    if g.lod < 2:
        for x in (-1.46, -0.49, 0.49, 1.46):
            pole(g.mb, F, [(x, 0.0, -0.05), (x + 0.01, 0.008, 0.9), (x, 0.0, 1.74)], 0.0085, "pole_green", SHINE, 5 if g.lod == 0 else 3)
        pole(g.mb, F, [(-1.52, 0, 1.66), (-0.49, 0.0, 1.655), (0.49, 0.0, 1.65), (1.52, 0, 1.665)], 0.0080, "bamboo", MATT, 5 if g.lod == 0 else 3)
        for x in (-1.46, -0.49, 0.49, 1.46):
            g.tie(F, (x, 0, 1.655), 0.017, "tape_blue")
        g.plant("kyuri_net", Frame((0, 0, 0.03)), thin=0.45)
    else:
        far_row(g, "kyuri_net", 1.7)
    g.litter((-1.4, -0.32, 1.4, 0.32), 22, z=0.03, seed=43)
    _weeds(g, 3)


def taro_row(g, names=("taro_a", "taro_b", "taro_c")):
    xs = [-1.24, -0.74, -0.26, 0.25, 0.76, 1.25]
    ridge(g, 0.70, 0.12, mounds=xs)
    _row(g, names, xs, 0.085, 0.30, 0.04, k=1.0)
    g.litter((-1.4, -0.34, 1.4, 0.34), 8, z=0.05, seed=44)
    _weeds(g, 4)


def taro_row2(g):
    taro_row(g, ("taro_b", "taro_b", "taro_a", "taro_c"))


def okra_row(g):
    xs = [-1.30, -0.93, -0.55, -0.18, 0.20, 0.57, 0.94, 1.31]
    ridge(g, 0.58, mounds=xs)
    _row(g, ("okra_a", "okra_b", "okra_a"), xs, 0.05, 0.42, 0.03)
    g.litter((-1.4, -0.30, 1.4, 0.30), 8, z=0.03, seed=45)
    _weeds(g, 4)


def negi_row(g):
    """Leeks for the winter: a line of clumps, the earth drawn up to them."""
    xs = np.linspace(-1.42, 1.42, 13)
    ridge(g, 0.46, 0.10)
    _row(g, ("negi_c", "negi_d"), list(xs), 0.075, 0.33, 0.018, yaw=None, k=1.0)
    _weeds(g, 5)


def imo_row(g):
    """Sweet potatoes: the whole ridge under leaves."""
    ridge(g, 0.72, 0.13)
    if g.lod < 2:
        g.plant("imo_a", Frame((0, 0, 0.075)), thin=0.30)
    else:
        far_row(g, "imo_a", 0.35)
        PP.plant("imo_a").far(g.mb, Frame((0, 0, 0.0)), "far_imo_a", 0.0, both=False)
    _weeds(g, 3)


def mame_row(g):
    xs = np.linspace(-1.35, 1.35, 9)
    ridge(g, 0.56, mounds=xs)
    _row(g, ("mame_a", "mame_b", "mame_a"), list(xs), 0.05, 0.56, 0.03)
    _weeds(g, 3)


# ---------------------------------------------------------------- the kit

def _bounds(mb, kind):
    """Leaves stay out of the house wall behind a group and out of the path before it: what would stand out is bent back, softly."""
    lim = {"potted_cluster": (0.17, 0.245, -0.27, -0.36, 0.62, 0.74), "potted": (0.17, 0.245, -0.24, -0.33, 0.40, 0.50), "green_curtain": (0.08, 0.145, -0.28, -0.40, 0.94, 1.02)}.get(kind)
    if not lim:
        return
    y1, y2, y3, y4, x1, x2 = lim
    soft = lambda v, a, b: v if v <= a else a + (b - a) * (1 - math.exp(-(v - a) / (b - a)))
    use = {i for f, m in zip(mb.faces, mb.mats) if m == LEAF for i in f}
    for i in use:
        x, y, z = mb.co[i]
        y = soft(y, y1, y2) if y > 0 else -soft(-y, -y3, -y4)
        x = soft(x, x1, x2) if x > 0 else -soft(-x, x1, x2)
        mb.co[i] = (x, y, max(z, 0.004))


def _even(mb, k=0.85, most=16):
    """The light inside a plant is measured at the corners; on a card with several leaves one covered corner drew a round black blot. Each card moves towards its own mean."""
    import nature_lib as NL
    boss = {}

    def root(v):
        while boss.setdefault(v, v) != v:
            boss[v] = boss[boss[v]]
            v = boss[v]
        return v
    cards = [i for i in range(len(mb.faces)) if NL.one_sheet(mb.mats[i]) and mb.cols[i] is not None and min(q[0] for q in mb.uvs[i]) < 1.0]
    for i in cards:
        f = mb.faces[i]
        for v in f[1:]:
            boss[root(v)] = root(f[0])
    group = {}
    for i in cards:
        group.setdefault(root(mb.faces[i][0]), []).append(i)
    for g in group.values():
        if len(g) > most or len({v for i in g for v in mb.faces[i]}) < 4:
            continue
        m = float(np.mean([c[0] for i in g for c in mb.cols[i]]))
        for i in g:
            mb.cols[i] = [(c[0] + (m - c[0]) * k, *c[1:]) for c in mb.cols[i]]


def _stems(mb, least):
    """Rays from the skin of a stem hit the stem itself, so every stem and stalk measured black: they get at least this much light."""
    r = PM.cells()["stems"].rect
    for i in range(len(mb.faces)):
        if mb.mats[i] == LEAF and mb.cols[i] is not None:
            u = mb.uvs[i][0]
            if r[0] <= u[0] % 1.0 <= r[2] and r[1] <= u[1] <= r[3]:
                mb.cols[i] = [(max(c[0], least), *c[1:]) for c in mb.cols[i]]


def piece(fn, cls="pots", kind="", bend=0.0, rays=40, reach=1.0):
    """Builder for PC.Piece: writes the group; a group that is over its limit leaves out some leaves (SQUEEZE) until it fits, the others grow by as much."""
    def build(mb, rng, lod):
        import nature_lib as NL
        lim = PC.LIMITS[cls][lod]
        for q in range(16):
            t = NL.MB()
            if lod < 2:
                PM.SQUEEZE[lod] = q * (0.02 if lod == 0 else 0.05)
            fn(Group(t, lod, fn.__name__))
            if t.tris() <= lim:
                break
        PM.SQUEEZE[:] = [0.0, 0.0]
        if q:
            print("   %s LOD%d: %d %% of the leaves left out for the limit" % (fn.__name__, lod, 100 * q * (0.02 if lod == 0 else 0.05)))
        _bounds(t, kind)
        mb.extend(t)
        if lod < 2:
            PC.openness(mb, 0, rays=rays if lod == 0 else 24, reach=reach, bend=bend)
            _even(mb)
            _stems(mb, 0.40)
    build.__name__, build.fn = fn.__name__, fn
    return build


def _p(name, kind, fn, cls, note, **k):
    reach = {"pot": 0.7, "pots": 0.9, "row": 1.2}[cls]
    bend = k.pop("bend", 0.5 if cls == "row" or kind == "green_curtain" else 0.25)
    return PC.Piece(name, kind, piece(fn, cls, kind, bend=bend, reach=k.pop("reach", reach), rays=k.pop("rays", 40)), cls, collider="box" if cls != "pot" else None, note=note, **k)


PIECES = [
    _p("Tree_PottedCluster", "potted_cluster", door, "pots", "at the door: hydrangea after bloom in a blue pot, geranium, fish box of onions, one dead, empties"),
    _p("Tree_PottedCluster_B", "potted_cluster", tomato_box, "pots", "tomatoes and egg-plant in a fish box and a tin, stakes, bucket of water"),
    _p("Tree_PottedCluster_C", "potted_cluster", plank_stand, "pots", "plank on two blocks with a row of small pots, red hibiscus beside it"),
    _p("Tree_PottedCluster_D", "potted_cluster", block_rail, "pots", "row of blocks as a shelf, chrysanthemums on stakes, hibiscus"),
    _p("Tree_PottedCluster_E", "potted_cluster", fish_boxes, "pots", "fish boxes askew on a plank: onions, chives, perilla"),
    _p("Tree_PottedCluster_F", "potted_cluster", stock_corner, "pots", "stacks of empty pots, bucket of poles, hose, watering can"),
    _p("Tree_PottedCluster_G", "potted_cluster", old_house, "pots", "old house: lady palm in the blue pot, kumquat, fern, omoto"),
    _p("Tree_PottedCluster_H", "potted_cluster", crate_group, "pots", "crate as a table, geranium, egg-plant in a fish box"),
    _p("Tree_PottedCluster_I", "potted_cluster", proud, "pots", "oleander in the big pot, box of pink periwinkle, marigold: watered twice a day"),
    _p("Tree_PottedCluster_J", "potted_cluster", summer_row, "pots", "two long boxes of white periwinkle and marigold, hydrangea and hibiscus behind"),
    _p("Tree_Potted_0", "potted", three_pots, "pot", "three pots: geranium, white periwinkle, money tree"),
    _p("Tree_Potted_1", "potted", salmon_box, "pot", "salmon planter full of pink periwinkle"),
    _p("Tree_Potted_2", "potted", school_andon, "pot", "blue school pot, morning glory on rings"),
    _p("Tree_Potted_3", "potted", string_box, "pot", "planter with a bar and strings, morning glory"),
    _p("Tree_Potted_4", "potted", aloe_pot, "pot", "aloe in a brown glazed pot"),
    _p("Tree_Potted_5", "potted", blue_palm, "pot", "lady palm in a blue glazed pot"),
    _p("Tree_Potted_6", "potted", onion_box, "pot", "fish box: onions, chives, perilla"),
    _p("Tree_Potted_7", "potted", spider_stack, "pot", "spider plant on a block, stacks of empty pots"),
    _p("Tree_Potted_8", "potted", mums, "pot", "three pots of chrysanthemums on stakes"),
    _p("Tree_Potted_9", "potted", hydrangea_pot, "pot", "hydrangea after bloom, omoto"),
    _p("Tree_Potted_10", "potted", tired_tomato, "pot", "tomato that dies from below, bucket of water"),
    _p("Tree_Potted_11", "potted", given_up, "pot", "a dead one, one full of weeds, the watering can"),
    _p("Tree_Potted_12", "potted", hibiscus_pot, "pot", "red hibiscus on a cane, marigold"),
    _p("Tree_Potted_13", "potted", oleander_pot, "pot", "oleander in a blue glazed pot"),
    _p("Tree_Potted_14", "potted", olive_pot, "pot", "olive in a pale pot (the cafe door)"),
    _p("Tree_Potted_15", "potted", olive_pot_b, "pot", "olive in a pale pot, its neighbour"),
    _p("Tree_GreenCurtain", "green_curtain", asagao_curtain, "pots", "morning glory on a net, closed in the evening", reach=0.6, rays=32),
    _p("Tree_GreenCurtain_B", "green_curtain", goya_curtain, "pots", "bitter melon on a net, fruit, straw on the planters", reach=0.6, rays=32),
    _p("Tree_GreenCurtain_C", "green_curtain", goya_young, "pots", "bitter melon, half a net full, fish boxes", reach=0.6, rays=32),
    _p("Tree_CropRow", "crop_row", tomato_row, "row", "tomatoes on a frame, dying from below", rays=32),
    _p("Tree_CropRow_B", "crop_row", nasu_row, "row", "egg-plants on stakes", rays=32),
    _p("Tree_CropRow_C", "crop_row", kyuri_row, "row", "cucumbers on a net, nearly over", rays=32, reach=0.7),
    _p("Tree_CropRow_Taro", "crop_row", taro_row, "row", "taro", rays=32),
    _p("Tree_CropRow_D", "crop_row", tomato_row2, "row", "tomatoes, more of them dead", rays=32),
    _p("Tree_CropRow_E", "crop_row", nasu_cut, "row", "egg-plants cut back for autumn", rays=32),
    _p("Tree_CropRow_Taro_B", "crop_row", taro_row2, "row", "taro, lower", rays=32),
    _p("Tree_CropRow_Okra", "crop_row", okra_row, "row", "okra, flowers shut", rays=32),
    _p("Tree_CropRow_Negi", "crop_row", negi_row, "row", "leeks", rays=32),
    _p("Tree_CropRow_Imo", "crop_row", imo_row, "row", "sweet potatoes", rays=32),
    _p("Tree_CropRow_Mame", "crop_row", mame_row, "row", "green soya", rays=32),
]
_names = lambda kind: [p.name for p in PIECES if p.kind == kind]
KINDS = {
    "potted": {"pieces": _names("potted"), "scale_clamp": [0.95, 1.08], "weights": {"Tree_Potted_2": 0.6, "Tree_Potted_3": 0.5, "Tree_Potted_11": 0.6, "Tree_Potted_10": 0.8, "Tree_Potted_14": 0.4, "Tree_Potted_15": 0.4},
               "by": {"note": {"potted olive by the caf\u00e9 door (CD\u00a74)": ["Tree_Potted_14", "Tree_Potted_15"]}}},
    "potted_cluster": {"pieces": _names("potted_cluster"), "scale_clamp": [0.95, 1.06], "collider": "box", "weights": {"Tree_PottedCluster_F": 0.7},
                       "note": "1.3 x 0.5 m along local X, back edge (+Y, y = 0.25) against the house wall, front -Y; pots keep their true sizes"},
    "green_curtain": {"pieces": _names("green_curtain"), "scale_clamp": [0.95, 1.08], "collider": "box",
                      "note": "1.8 m wide net plane at local y = 0, front -Y; back (+Y) 0.15-0.3 m from the house wall, facing = wall's outward bearing; height 2.2-2.5"},
    "crop_row": {"pieces": _names("crop_row"), "scale_clamp": [0.92, 1.08], "segment": 3.0, "collider": "box",
                 "by": {"crop": {"tomato": ["Tree_CropRow", "Tree_CropRow_D"], "eggplant": ["Tree_CropRow_B", "Tree_CropRow_E"], "cucumber": ["Tree_CropRow_C"], "taro": ["Tree_CropRow_Taro", "Tree_CropRow_Taro_B"], "edamame": ["Tree_CropRow_Mame"]}},
                 "note": "3 m row along local X on a ridge line (nature_baked_ids.json vegetable_ridges, planted: false); facing = ridge direction + 90"},
}


# ---------------------------------------------------------------- pictures of whole plants for level 2 (tex_pots.py far)

FAR_TONE = {"asagao_net": 0.85, "goya_net": 0.83, "goya_thin": 0.85, "kyuri_net": 0.83, "imo_a": 0.85, "vinca_row": 0.84, "vinca_roww": 0.84, "olea_a": 0.86, "ajisai_rose": 0.90, "taro_a": 1.22, "taro_b": 1.22, "taro_c": 1.22}       # measured with bench.py --lods: no jump of light where the picture takes over


def photograph_far(rects, names=None):
    import os

    import nature_lib as NL
    from PIL import Image
    pic = [np.asarray(Image.open(os.path.join(PC.REPO, PC.tex_path("Pots", q)))) for q in ("Color", "Surf")]
    m = A.Mat(pic[0], None, pic[1][..., :2], pic[1][..., 2].astype(np.float32) / 255, pic[1][..., 3].astype(np.float32) / 255, name="pots_atlas")
    at = A.Atlas("Pots", tuple(pic[0].shape[1::-1]), rects, update=True)
    if names is None:                                                             # all of them: their places may have moved
        for k in [k for k in at.cells if k.startswith("far_")]:
            del at.cells[k]
    for n in names or list(FAR_CELLS):
        P = PP.plant(n[4:])
        mb = NL.MB()
        P.write(mb, Frame(), 0)
        v, f, uv = [], [], []
        for face, u in zip(mb.faces, mb.uvs):
            k = len(v)
            v += [(mb.co[i][0], mb.co[i][2], -mb.co[i][1]) for i in face]
            uv += [(q[0] - 1.0, q[1]) for q in u]
            f += [(k, k + i, k + i + 1) for i in range(1, len(face) - 1)]
        t = FAR_TONE.get(n[4:], 1.0)
        at.cell(n, [A.Mesh(v, f, uv, m)], pad=1, depth=0.45, gain=(t, t, t))
    at.save()
