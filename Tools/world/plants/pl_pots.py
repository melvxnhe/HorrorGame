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
FAR_CELLS = {"far_" + k: v[:2] for k, v in PP.ARCH.items()}
SOIL = "IW_Nature_Soil"


# ---------------------------------------------------------------- pieces

def door(g):
    """The group at the door: fish box with onions, geranium, aloe, spider plant on a block, the fat little tree, one dead, three empty."""
    g.styro(-0.385, 0.085, 0.05, (0.50, 0.33, 0.20), plants=[("negi_a", -0.02, 0.05, 0.95, 0.0), ("shiso_b", 0.13, -0.075, 0.95, 1.0), ("weeds_b", -0.17, -0.09, 0.9, 0.0)])
    g.pot("clay", -0.155, -0.125, 0.195, plant="pela_a", saucer="clay", k=0.95)
    top = g.block(0.075, 0.125, 0.0, 0.06)
    s = g.pot("white", 0.045, 0.110, 0.185, z=top, plant="spider_a", yaw=0.35, soil="soil_b")
    g.pot("brown", 0.385, 0.080, 0.245, plant="aloe_a", soil="soil_c", tilt=0.03)
    s = g.pot("glazed", 0.110, -0.130, 0.155, plant="crassula_b", soil="soil_b")
    s = g.pot("clay_moss", 0.300, -0.145, 0.125, plant="dead_b", soil="soil_c", tilt=0.05)
    g.label(s, 0.03, -0.015, 0.4)
    g.pot("green", 0.480, -0.130, 0.165, plant="vinca_b", k=1.0)
    g.empty("black", 0.590, 0.110, 0.115, n=4)
    g.litter((-0.62, -0.16, 0.62, 0.24), 22, seed=1)
    g.moss_foot(-0.155, -0.125, 0.10, n=2)
    g.moss_foot(0.385, 0.08, 0.10, n=2, a0=-2.6, spread=0.6)
    g.moss_foot(-0.385, -0.085, 0.0, n=3, a0=-1.57, spread=0.2)


def piece(fn, cls="pots", bend=0.0, rays=40, reach=1.0):
    """Builder for PC.Piece: writes the group; a group that is over its limit leaves out some leaves (SQUEEZE) until it fits, the others grow by as much."""
    def build(mb, rng, lod):
        import nature_lib as NL
        lim = PC.LIMITS[cls][lod]
        for q in range(14):
            t = NL.MB()
            if lod < 2:
                PM.SQUEEZE[lod] = q * (0.02 if lod == 0 else 0.05)
            fn(Group(t, lod, fn.__name__))
            if t.tris() <= lim:
                break
        PM.SQUEEZE[:] = [0.0, 0.0]
        if q:
            print("   %s LOD%d: %d %% of the leaves left out for the limit" % (fn.__name__, lod, 100 * q * (0.02 if lod == 0 else 0.05)))
        mb.extend(t)
        if lod < 2:
            PC.openness(mb, 0, rays=rays if lod == 0 else 24, reach=reach, bend=bend)
    build.__name__ = fn.__name__
    return build


PIECES = [
    PC.Piece("Tree_PottedCluster", "potted_cluster", piece(door), "pots", collider="box", note="group at the door: fish box of onions, geranium, aloe, spider plant on a block, one dead, empties"),
]
KINDS = {}


# ---------------------------------------------------------------- pictures of whole plants for level 2 (tex_pots.py far)

def photograph_far(rects, names=None):
    import os

    import nature_lib as NL
    from PIL import Image
    pic = [np.asarray(Image.open(os.path.join(PC.REPO, PC.tex_path("Pots", q)))) for q in ("Color", "Surf")]
    m = A.Mat(pic[0], None, pic[1][..., :2], pic[1][..., 2].astype(np.float32) / 255, pic[1][..., 3].astype(np.float32) / 255, name="pots_atlas")
    at = A.Atlas("Pots", tuple(pic[0].shape[1::-1]), rects, update=True)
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
        at.cell(n, [A.Mesh(v, f, uv, m)], pad=1, depth=0.45)
    at.save()
