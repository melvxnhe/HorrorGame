"""nature_build.py - rebuild everything the nature owner makes (WORLD.md, W§3.5, W§6). Deterministic, idempotent.

  /home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py            # textures + registry + kit + chunks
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

CHUNK_BUDGET = 300000          # U1 (PLAN.md budgets, DECISIONS U1-1): world chunk FBX <= 300 k
KIT_BUDGET = 8000              # one kit piece (U1)
NATURE_BUDGET = 600000         # all nature chunks together (U1)


def main():
    py = sys.executable
    subprocess.check_call([py, os.path.join(wlib.REPO, "Tools", "world", "textures", "nature_textures.py")])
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
    chunks["Nature_Ground"] = nature_ground.build_ground(lay)
    chunks["Nature_Weeds"] = nature_ground.build_weeds(lay, M)
    for k, v in chunks.items():
        assert v["tris"] < CHUNK_BUDGET, (k, v)
    total = sum(v["tris"] for v in chunks.values())
    assert total < NATURE_BUDGET, total
    data = {
        "_comment": "Nature owner (WORLD.md). Not a material: keys here do not start with IW_. baked_ids = layout.vegetation ids "
                    "already modelled inside Nature_MoundTrees.fbx (at the mound surface height); the Unity builder must NOT "
                    "instance them. kind_to_kit: piece = pieces[variant % len]; uniform scale = height / kit[piece].model_height, "
                    "clamped to scale_clamp when present. baked_trunks = one collider capsule per baked id (pos [x, z], ground_y = mound surface, "
                    "trunk_radius, collider_height; the Unity builder adds them under World/Vegetation). Rebuild: Tools/world/blender/nature_build.py",
        "baked_ids": baked,
        "baked_trunks": trunks,
        "kind_to_kit": NL.KIND_TO_KIT,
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
