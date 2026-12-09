"""nature_kit.py - tree and plant kit FBX (W§6): origin = trunk base at ground level, real size, front faces Blender -Y.
Unity places them from layout.vegetation with uniform scale = item.height / model_height (see nature_README.md).

Run alone:  /home/user/bpyvenv/bin/python Tools/world/blender/nature_kit.py      (normally via nature_build.py)
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
import nature_lib as NL  # noqa: E402

O = (0.0, 0.0, 0.0)

# piece name -> (layout kind, builder(mb, rng), note)
KIT = [
    ("Tree_JuniperColumn", "juniper_column", lambda mb, r: NL.tree_juniper(mb, r, O, 2.8, 0.64), "clipped columnar Kaizuka juniper, W§3.1"),
    ("Tree_PineNiwaki", "pine_niwaki", lambda mb, r: NL.tree_pine(mb, r, O, 3.2, 1.3), "cloud-pruned pine, W§3.6"),
    ("Tree_WeepingWillow", "weeping_willow", lambda mb, r: NL.tree_willow(mb, r, O, 6.0, 3.0), "old weeping willow (shidare-yanagi), W§3.6"),
    ("Tree_Ginkgo", "ginkgo", lambda mb, r: NL.tree_ginkgo(mb, r, O, 18.0, 6.0), "large old ginkgo by the bell tower, W§3.7"),
    ("Tree_Cherry", "cherry", lambda mb, r: NL.tree_broadleaf(mb, r, O, 7.0, 3.5, "cherry"), "cherry, summer leaf, W§3.4"),
    ("Tree_Broadleaf_0", "broadleaf", lambda mb, r: NL.tree_broadleaf(mb, r, O, 12.0, 5.0, "zelkova"), "zelkova-like vase crown"),
    ("Tree_Broadleaf_1", "broadleaf", lambda mb, r: NL.tree_broadleaf(mb, r, O, 12.0, 5.0, "round"), "camphor / oak-like round crown"),
    ("Tree_Bamboo", "bamboo", lambda mb, r: NL.tree_bamboo(mb, r, O, 8.0, 2.0), "bamboo clump"),
    ("Tree_Shrub", "shrub", lambda mb, r: NL.tree_shrub(mb, r, O, 1.6, 1.1), "rounded evergreen shrub"),
    ("Tree_Hedge", "hedge", lambda mb, r: NL.hedge(mb, r, 1.0, 1.0, 0.6), "1 m clipped hedge segment along X, tiles"),
    ("Tree_Weeds", "weeds", lambda mb, r: NL.weeds_patch(mb, r, O, 0.8, 1.0, grass=False, clumps=24), "weed patch, radius 1 m"),
    ("Tree_GrassPatch", "grass_patch", lambda mb, r: NL.weeds_patch(mb, r, O, 0.5, 1.0, grass=True, clumps=26), "grass patch, radius 1 m"),
    ("Tree_Potted_0", "potted", lambda mb, r: NL.potted(mb, r, 0), "three terracotta pots"),
    ("Tree_Potted_1", "potted", lambda mb, r: NL.potted(mb, r, 1), "plastic planter with annuals"),
    ("Tree_Potted_2", "potted", lambda mb, r: NL.potted(mb, r, 2), "morning glory on an andon trellis (sticks + rings)"),
    ("Tree_Potted_3", "potted", lambda mb, r: NL.potted(mb, r, 3), "planter, strings to a bar, morning glory climbing"),
]


def build_one(name, builder):
    wlib.reset_scene()
    mb = NL.MB()
    builder(mb, random.Random("nature:kit:" + name))
    ob = mb.to_object(name)
    zs = [c[2] for c in mb.co]
    rad = max((c[0] ** 2 + c[1] ** 2) ** 0.5 for c in mb.co)
    path = wlib.export_fbx(os.path.join(wlib.KIT_DIR, name + ".fbx"), [ob])
    return {"tris": mb.tris(), "model_height": round(max(zs), 3), "model_radius": round(rad, 3), "fbx": os.path.relpath(path, wlib.REPO)}


def build_kit():
    info = {}
    for name, kind, builder, note in KIT:
        r = build_one(name, builder)
        r.update({"kind": kind, "note": note})
        info[name] = r
        wlib.log("kit", name, r["tris"], "tris, h", r["model_height"])
    return info


if __name__ == "__main__":
    build_kit()
