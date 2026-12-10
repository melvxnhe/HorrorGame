"""streets_build.py - one command that rebuilds everything the streets owner delivers (WORLD.md, brief W§2.2-W§8):

  1. Tools/world/textures/streets_textures.py   -> Assets/Iwatsuki/Art/Textures/Streets_*/   (procedural, own)
  2. Tools/world/blender/streets_kit.py         -> Assets/Iwatsuki/Art/Kit/Prop_*.fbx + Prop_Instances.json
  3. Tools/world/blender/streets_world.py       -> Assets/Iwatsuki/Art/World/Streets_*.fbx
  4. Tools/world/materials/streets.json         (material registry of every IW_ material above)

  /home/user/bpyvenv/bin/python Tools/world/blender/streets_build.py            (about 1 min)
  /home/user/bpyvenv/bin/python Tools/world/blender/streets_build.py --notex    (skip the textures, about 5 s)

Previews (self-check, not the look check): Tools/world/blender/streets_preview.py.
Deterministic: fixed seeds everywhere; re-running rewrites only the streets owner's outputs.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "textures"))

import streets_lib as S  # noqa: E402
import streets_kit  # noqa: E402
import streets_world  # noqa: E402
import wlib  # noqa: E402


def main():
    if "--notex" not in sys.argv:
        import streets_textures
        streets_textures.main()
        import streets_cars_textures          # U1: car textures (vehicles owner)
        streets_cars_textures.main()
        import streets_fill_textures          # U2: fill-pass prop, fence and parking-pad textures (Streets_Fill_*)
        streets_fill_textures.main()
    wlib.reset_scene()
    kit_tris, kit_mats = streets_kit.build()
    wlib.reset_scene()
    world_tris, world_mats = streets_world.build()
    path, n = S.write_registry(kit_mats | world_mats)
    print("[streets] kit pieces: %d (max %d tris)" % (len(kit_tris), max(kit_tris.values())))
    for k in sorted(kit_tris):
        print("  %-32s %6d" % (k, kit_tris[k]))
    print("[streets] world chunks: %d, total %d tris" % (len(world_tris), sum(world_tris.values())))
    for k in streets_world.CHUNKS:
        if k in world_tris:
            print("  %-32s %6d" % (k, world_tris[k]))
    print("[streets] materials: %d -> %s" % (n, os.path.relpath(path, wlib.REPO)))
    over = [k for k, v in world_tris.items() if v > 300000] + [k for k, v in kit_tris.items() if v > (20000 if k.startswith(("Prop_KeiCar", "Prop_Minivan", "Prop_Car")) else 8000)]
    if over:
        raise SystemExit("over budget: %s" % over)


if __name__ == "__main__":
    main()
