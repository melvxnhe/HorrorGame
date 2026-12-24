"""nature_build.py - rebuild everything the nature owner makes (WORLD.md, W§3.5, W§6). Deterministic, idempotent.

  /home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py            # textures + registry + kit + chunks
  /home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py --u2       # U2 partial: fill textures, registry, U2 kit, Nature_Ground
  /home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py --preview  # ... and Captures/world/nature_mound_night.png,
                                                                               #     Captures/world/nature_kit.png (Cycles, ~20 s)

Writes Tools/world/materials/nature.json, Tools/world/materials/nature_baked_ids.json (baked vegetation ids, kit mapping,
model heights, triangle counts), Assets/Iwatsuki/Art/Textures/Nature_*, Assets/Iwatsuki/Art/Kit/Tree_*.fbx,
Assets/Iwatsuki/Art/World/Nature_*.fbx.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wlib  # noqa: E402
import nature_lib as NL  # noqa: E402
import nature_kit  # noqa: E402
import nature_mound  # noqa: E402
import nature_ground  # noqa: E402
import nature_verge  # noqa: E402

CHUNK_BUDGET = 300000          # U1 (PLAN.md budgets, DECISIONS U1-1): world chunk FBX <= 300 k
KIT_BUDGET = 8000              # one kit piece (U1)
NATURE_BUDGET = 600000         # all nature chunks together (U1)


def main_u2():
    """--u2 (fill pass U2, partial rebuild while other owners edit their chunks): U2 textures, the registry, the U2 kit pieces and
    Nature_Ground only; merges kind_to_kit, kit, vegetable_ridges and the Nature_Ground count into the existing
    nature_baked_ids.json (mound, mound trees and weeds are left as they are)."""
    py = sys.executable
    subprocess.check_call([py, os.path.join(wlib.REPO, "Tools", "world", "textures", "nature_fill_textures.py")])
    NL.write_registry()
    lay = wlib.load_layout()
    kit = nature_kit.build_kit({k[0] for k in nature_kit.KIT_U2})
    with open(NL.BAKED_PATH, encoding="utf-8") as f:
        data = json.load(f)
    data["kind_to_kit"] = NL.KIND_TO_KIT
    data["kit"].update(kit)
    data["chunks"]["Nature_Ground"] = nature_ground.build_ground(lay)
    assert data["chunks"]["Nature_Ground"]["tris"] < CHUNK_BUDGET
    data["vegetable_ridges"] = nature_ground.VEG_RIDGES
    data["chunk_tris_total"] = sum(v["tris"] for v in data["chunks"].values())
    with open(NL.BAKED_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    wlib.log("nature U2: kit", len(kit), "pieces; Nature_Ground", data["chunks"]["Nature_Ground"], "; ridges",
             {k: len(v) for k, v in nature_ground.VEG_RIDGES.items()})


def main():
    if "--u2" in sys.argv:
        return main_u2()
    py = sys.executable
    subprocess.check_call([py, os.path.join(wlib.REPO, "Tools", "world", "textures", "nature_textures.py")])
    subprocess.check_call([py, os.path.join(wlib.REPO, "Tools", "world", "textures", "nature_wild_textures.py")])
    subprocess.check_call([py, os.path.join(wlib.REPO, "Tools", "world", "textures", "nature_shrine_textures.py")])
    NL.write_registry()
    lay = wlib.load_layout()
    kit = nature_kit.build_kit()
    for k, v in kit.items():
        assert v["tris"] <= KIT_BUDGET, (k, v["tris"])
    chunks = {}
    r, M = nature_mound.build_mound(lay)
    chunks["Nature_Mound"] = r
    r, baked = nature_mound.build_mound_trees(lay, M)
    trunks = r.pop("trunks")
    chunks["Nature_MoundTrees"] = r
    chunks["Nature_Shrine"] = nature_mound.build_shrine(M, trunks)
    chunks["Nature_Ground"] = nature_ground.build_ground(lay)
    chunks["Nature_Weeds"] = nature_ground.build_weeds(lay, M)
    chunks["Nature_WeedsVerge"] = nature_verge.build(lay)
    for k, v in chunks.items():
        assert v["tris"] < CHUNK_BUDGET, (k, v)
    total = sum(v["tris"] for v in chunks.values())
    assert total < NATURE_BUDGET, total
    data = {
        "_comment": "Nature owner (WORLD.md). Not a material: keys here do not start with IW_. baked_ids = layout.vegetation ids "
                    "already modelled inside Nature_MoundTrees.fbx (at the mound surface height); the Unity builder must NOT "
                    "instance them. kind_to_kit: piece = pieces[variant % len]; uniform scale = height / kit[piece].model_height, "
                    "clamped to scale_clamp when present (U2 kinds also carry segment / collider / note for the layout owner and the lead). vegetable_ridges (U2) = per vegetable_plot lot the tilled ridge lines of Nature_Ground (a, b = [x, z] ends, top = ridge top height, planted = low greens already on it; put crop_row items on the free ones). baked_trunks = one collider capsule per baked id (pos [x, z], ground_y = mound surface, "
                    "trunk_radius, collider_height; the Unity builder adds them under World/Vegetation). Rebuild: Tools/world/blender/nature_build.py",
        "baked_ids": baked,
        "baked_trunks": trunks,
        "kind_to_kit": NL.KIND_TO_KIT,
        "vegetable_ridges": nature_ground.VEG_RIDGES,
        "kit": kit,
        "chunks": chunks,
        "chunk_tris_total": total,
    }
    with open(NL.BAKED_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    wlib.log("nature chunks", {k: v["tris"] for k, v in chunks.items()}, "total", total, "| baked ids", len(baked))
    if "--preview" in sys.argv:
        pv = os.path.join(HERE, "nature_preview.py")
        cap = os.path.join(wlib.REPO, "Captures", "world")
        subprocess.check_call([py, pv, "mound", os.path.join(cap, "nature_mound_night.png"), "--night"])
        subprocess.check_call([py, pv, "kit", os.path.join(cap, "nature_kit.png")])


if __name__ == "__main__":
    main()
