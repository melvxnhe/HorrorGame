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
import nature_fill as NF  # noqa: E402
import nature_trees as NT  # noqa: E402

O = (0.0, 0.0, 0.0)

# piece name -> (layout kind, builder(mb, rng), note)
def soft(f, **kw):
    """Builder + nature_trees.soften: openness, bent normals and wind weight for the older generators (GR-4)."""
    def g(mb, r, *q):
        f(mb, r, *q)
        NT.soften(mb, 0, **kw)
    return g


KIT = [
    ("Tree_JuniperColumn", "juniper_column", lambda mb, r: NT.juniper(mb, r, 2.70, 0.62, 0), "clipped columnar Kaizuka juniper, W§3.1"),
    ("Tree_JuniperColumn_B", "juniper_column", lambda mb, r: NT.juniper(mb, r, 3.00, 0.52, 1), "narrow, open foot with the stem showing"),
    ("Tree_JuniperColumn_C", "juniper_column", lambda mb, r: NT.juniper(mb, r, 2.45, 0.70, 2), "broad and low"),
    ("Tree_JuniperColumn_D", "juniper_column", lambda mb, r: NT.juniper(mb, r, 3.15, 0.60, 3), "tall, leans"),
    ("Tree_JuniperColumn_E", "juniper_column", lambda mb, r: NT.juniper(mb, r, 2.25, 0.55, 4), "the replanted one: small"),
    ("Tree_PineNiwaki", "pine_niwaki", soft(lambda mb, r: NL.tree_pine(mb, r, O, 3.2, 1.3), voxel=0.13, reach=1.0), "cloud-pruned pine, W§3.6"),
    ("Tree_WeepingWillow", "weeping_willow", soft(lambda mb, r: NL.tree_willow(mb, r, O, 6.0, 3.0), voxel=0.22, reach=1.8, keep=0.4), "old weeping willow (shidare-yanagi), W§3.6"),
    ("Tree_Ginkgo", "ginkgo", soft(lambda mb, r: NL.tree_ginkgo(mb, r, O, 18.0, 6.0), voxel=0.45, reach=4.0), "large old ginkgo by the bell tower, W§3.7"),
    ("Tree_Bamboo", "bamboo", soft(lambda mb, r: NL.tree_bamboo(mb, r, O, 8.0, 2.0), voxel=0.3, reach=2.4, keep=0.4), "bamboo clump"),
    ("Tree_Shrub", "shrub", lambda mb, r: NT.shrub(mb, r, 2.3, 1.0, 0), "evergreen garden shrub on several stems"),
    ("Tree_Shrub_B", "shrub", lambda mb, r: NT.shrub(mb, r, 2.3, 1.0, 1), "same, leaning, thin on one side"),
    ("Tree_Hedge", "hedge", lambda mb, r: NT.hedge(mb, r, variant=0), "1.35 m clipped hedge piece along X, grown over the line"),
    ("Tree_Hedge_B", "hedge", lambda mb, r: NT.hedge(mb, r, variant=1), "with a thin place"),
    ("Tree_Hedge_C", "hedge", lambda mb, r: NT.hedge(mb, r, variant=2), "with a brown patch"),
    ("Tree_Weeds", "weeds", lambda mb, r: NL.weeds_patch(mb, r, O, 0.8, 1.0, grass=False, clumps=24), "weed patch, radius 1 m"),
    ("Tree_GrassPatch", "grass_patch", lambda mb, r: NL.weeds_patch(mb, r, O, 0.5, 1.0, grass=True, clumps=26), "grass patch, radius 1 m"),
    ("Tree_Potted_0", "potted", lambda mb, r: NL.potted(mb, r, 0), "three terracotta pots"),
    ("Tree_Potted_1", "potted", lambda mb, r: NL.potted(mb, r, 1), "plastic planter with annuals"),
    ("Tree_Potted_2", "potted", lambda mb, r: NL.potted(mb, r, 2), "morning glory on an andon trellis (sticks + rings)"),
    ("Tree_Potted_3", "potted", lambda mb, r: NL.potted(mb, r, 3), "planter, strings to a bar, morning glory climbing"),
]

# fill pass U2 (Tools/world/fill/PLAN.md "nature", nature_U2.md): builder(mb, rng, q), q = 1 LOD0, q < 1 LOD1. A piece over
# LOD_MIN tris also exports <Name>_LOD1 (<= LOD1_MAX x LOD0) in the same FBX; Unity's importer builds the LODGroup.
KIT_U2 = [
    ("Tree_Cherry", "cherry", lambda mb, r, q: NT.garden_tree(mb, r, O, 6.9, 3.2, "cherry", q), "cherry, summer leaf, W§3.4"),
    ("Tree_Broadleaf_0", "broadleaf", lambda mb, r, q: NT.garden_tree(mb, r, O, 12.0, 4.6, "zelkova", q), "zelkova, vase crown"),
    ("Tree_Broadleaf_1", "broadleaf", lambda mb, r, q: NT.garden_tree(mb, r, O, 12.0, 4.7, "camphor", q, fill=0.86, n_rim=40, bare=6, cards=2), "camphor, cloud dome"),
    ("Tree_FlowerBed", "flower_bed", lambda mb, r, q: NF.flower_bed(mb, r, 0, q), "1 m bed segment in a brick edging, marigold / petunia / salvia; tiles along X"),
    ("Tree_FlowerBed_B", "flower_bed", lambda mb, r, q: NF.flower_bed(mb, r, 1, q), "1 m informal flower strip (fence / wall foot), no edging; tiles along X"),
    ("Tree_GreenCurtain", "green_curtain", lambda mb, r, q: NF.green_curtain(mb, r, 0, q), "morning-glory green curtain on a net, 1.8 x 2.2 m, planters at the foot"),
    ("Tree_GreenCurtain_B", "green_curtain", lambda mb, r, q: NF.green_curtain(mb, r, 1, q), "goya green curtain on a net, 1.8 x 2.2 m, styrofoam planters"),
    ("Tree_CropRow", "crop_row", lambda mb, r, q: NF.crop_row(mb, r, 0, q), "3 m row of tomatoes on an A-frame of garden poles"),
    ("Tree_CropRow_B", "crop_row", lambda mb, r, q: NF.crop_row(mb, r, 1, q), "3 m row of eggplants on stakes"),
    ("Tree_CropRow_C", "crop_row", lambda mb, r, q: NF.crop_row(mb, r, 2, q), "3 m row of cucumbers on a net between poles"),
    ("Tree_CropRow_Taro", "crop_row", lambda mb, r, q: NF.crop_row(mb, r, 3, q), "3 m row of taro clumps"),
    ("Tree_Sunflower", "sunflower", lambda mb, r, q: NF.sunflower(mb, r, q), "clump of 3-5 sunflowers 1.6-2.0 m, heads nod to -Y"),
    ("Tree_TallWeeds", "tall_weeds", lambda mb, r, q: NF.tall_weeds(mb, r, q), "empty-lot summer weeds 0.6-1.1 m, patch radius 1 m"),
    ("Tree_TallWeeds_B", "tall_weeds", lambda mb, r, q: NF.tall_weeds(mb, r, q, wide=True), "U2 r2: dense empty-lot weed mat, radius 1.5 m, foxtail / mugwort layer under tall stalks"),
    ("Tree_StreetTree", "street_tree", lambda mb, r, q: NF.street_tree(mb, r, 0, q), "young zelkova 7.2 m in a 1.2 m cast-iron tree grate"),
    ("Tree_StreetTree_B", "street_tree", lambda mb, r, q: NF.street_tree(mb, r, 1, q), "dogwood 4.6 m in a 1.2 m cast-iron tree grate"),
    ("Tree_StreetTree_C", "crape_myrtle", lambda mb, r, q: NF.street_tree(mb, r, 2, q), "U2 r2: crape myrtle 4.2 m in pink bloom, 1.2 m tree grate"),
    ("Tree_StreetTree_D", "street_tree", lambda mb, r, q: NF.street_tree(mb, r, 3, q), "GR-5: young ginkgo 7.4 m, a narrow spire"),
    ("Tree_StreetTree_E", "street_tree", lambda mb, r, q: NF.street_tree(mb, r, 4, q), "GR-5: cherry 5.6 m, a wide low umbrella"),
    ("Tree_GardenTree", "garden_tree", lambda mb, r, q: NT.yard_tree(mb, r, 0, q), "round evergreen of a front garden (金木犀 / 木斛), 4.4 m, for a place beside a street lamp (FR-343)"),
    ("Tree_GardenTree_B", "garden_tree", lambda mb, r, q: NT.yard_tree(mb, r, 1, q), "crape myrtle in bloom without a grate, 4.1 m (FR-343)"),
    ("Tree_VineWall", "vine_wall", lambda mb, r, q: NF.vine_wall(mb, r, q), "ivy patch 2 m wide on a wall face (local y = 0), grows to -Y"),
    ("Tree_GardenMix", "garden_mix", lambda mb, r, q: NF.garden_mix(mb, r, 0, q), "front-garden mix 1.5 m: shrub, rocks, flowers, moss"),
    ("Tree_GardenMix_B", "garden_mix", lambda mb, r, q: NF.garden_mix(mb, r, 1, q), "front-garden mix 1.5 m, lower shrub"),
    ("Tree_PottedCluster", "potted_cluster", lambda mb, r, q: NF.potted_cluster(mb, r, 0, q), "6 pots + styrofoam box of green onions, 1.3 x 0.5 m"),
    ("Tree_PottedCluster_B", "potted_cluster", lambda mb, r, q: NF.potted_cluster(mb, r, 1, q), "3 pots + styrofoam box with a staked tomato"),
    ("Tree_PottedCluster_C", "potted_cluster", lambda mb, r, q: NF.potted_cluster(mb, r, 2, q), "8 items, back row on a low plank stand"),
]
LOD_MIN = 1000
LOD1_MAX = 0.30
TREES = ("street_tree", "crape_myrtle", "cherry", "broadleaf", "garden_tree")
U2_BUDGET = {k: 7000 for k in TREES}      # every other U2 piece <= 3000 tris LOD0


def build_one(name, builder):
    wlib.reset_scene()
    mb = NL.MB()
    builder(mb, random.Random("nature:kit:" + name))
    ob = mb.to_object(name)
    zs = [c[2] for c in mb.co]
    rad = max((c[0] ** 2 + c[1] ** 2) ** 0.5 for c in mb.co)
    path = wlib.export_fbx(os.path.join(wlib.KIT_DIR, name + ".fbx"), [ob])
    return {"tris": mb.tris(), "model_height": round(max(zs), 3), "model_radius": round(rad, 3), "fbx": os.path.relpath(path, wlib.REPO)}


def build_one_lod(name, builder, kind):
    """U2 piece: LOD0 (q = 1); when over LOD_MIN tris also LOD1 (q = 0.3, then lighter until <= LOD1_MAX x LOD0), both from
    the same seed. Objects <Name>_LOD0 / <Name>_LOD1 (Unity LODGroup), or <Name> alone when small."""
    wlib.reset_scene()
    mb = NL.MB()
    builder(mb, random.Random("nature:kit:" + name), 1.0)
    t0 = mb.tris()
    assert t0 <= U2_BUDGET.get(kind, 3000), (name, t0)
    zs = [c[2] for c in mb.co]
    rad = max((c[0] ** 2 + c[1] ** 2) ** 0.5 for c in mb.co)
    out = {"tris": t0, "model_height": round(max(zs), 3), "model_radius": round(rad, 3)}
    if t0 <= LOD_MIN:
        obs = [mb.to_object(name)]
    else:
        for q in ((0.7, 0.55, 0.42) if kind in TREES else ()) + (0.3, 0.2, 0.12, 0.06):
            m1 = NL.MB()
            builder(m1, random.Random("nature:kit:" + name), q)
            if m1.tris() <= LOD1_MAX * t0:
                break
        assert m1.tris() <= LOD1_MAX * t0, (name, t0, m1.tris())
        obs = [mb.to_object(name + "_LOD0"), m1.to_object(name + "_LOD1")]
        out["lod1_tris"] = m1.tris()
        out["lod1_q"] = q
    path = wlib.export_fbx(os.path.join(wlib.KIT_DIR, name + ".fbx"), obs)
    out["fbx"] = os.path.relpath(path, wlib.REPO)
    return out


def build_kit(only=None):
    info = {}
    for name, kind, builder, note in KIT:
        if only and name not in only:
            continue
        r = build_one(name, builder)
        r.update({"kind": kind, "note": note})
        info[name] = r
        wlib.log("kit", name, r["tris"], "tris, h", r["model_height"])
    for name, kind, builder, note in KIT_U2:
        if only and name not in only:
            continue
        r = build_one_lod(name, builder, kind)
        r.update({"kind": kind, "note": note})
        info[name] = r
        wlib.log("kit", name, r["tris"], "tris", ("LOD1 %d" % r["lod1_tris"]) if "lod1_tris" in r else "", "h", r["model_height"])
    return info


if __name__ == "__main__":
    build_kit(set(sys.argv[1:]) or None)
