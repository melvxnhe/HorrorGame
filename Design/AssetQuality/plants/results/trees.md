# Plants: trees (family T)

State 2026-12-25, second part of round 1 (ROUND1B). Work folder `/home/user/pw/work/trees/`, pictures `/home/user/pw/show/trees/` (README.txt there says how each was made).

| File | What it is |
|---|---|
| `Tools/world/plants/tree_grow.py` | shared grower: skeleton (limb, space colonisation, pipe rule), wood as one blended surface with collars at the forks, sprays, levels. The mound builder may import it |
| `Tools/world/plants/tex_trees.py`, `tex_trees_leaf.py` | `Plant_TreeBark` (9 bark columns) and `Plant_TreeLeaf` (66 cells: sprays and single leaves of 12 species, blossom, moss, lichen, web, litter) |
| `Tools/world/plants/pl_trees.py` | the pieces, their variants (`KINDS`) and trunk capsules (`TRUNKS`) |
| `Tools/world/plants/src/bark_*.jpg` | strips of five CC0 bark scans, made by `tex_trees.py --src` |

## Commands
```
/home/user/pw/heavy.sh /home/user/bpyvenv/bin/python Tools/world/plants/tex_trees.py [--bark | --leaf cell ...]     both pictures 1 m 45 s
/home/user/pw/work/trees/m.sh '*' | Tree_X,Tree_Y      meshes without the shared merge (= build.py --family trees --mesh)
/home/user/pw/work/trees/be.sh name <bench arguments>  bench picture work/trees/n/name.png and .jpg
```

## Done in this part (findings of ROUND1B)
- Street trunks 16-28 cm thick (were 11-17); zelkova 28, cherry 30, ginkgo 26, dogwood 16 cm at model height (layout scale about 0.85).
- Willow: four topped limbs, every bough with a hem of its own; the curtain hangs to 1.4-2.1 m all round, dome-shaped outline, leaning trunk; strands take the ground spot of the plaza.
- Leaves: G / R 1.30-1.45, more saturated, less sky sheen and dust: far crowns are green, not grey-blue; no autumn gold at the lanterns.
- Crape myrtle in full bloom (pink instead of salmon), wider vase, more shoots.
- Second variants: zelkova `_F`, dogwood `_G`, cherry `_H`, crape myrtle `_I`; the six 2-3 m "broadleaf" of the lots are now persimmon and maple (were a 12 m tree shrunk to a fifth).
- Pictures 17.3 -> 10.7 MB: relief of the leaves 1024 x 1024, bark colour 1024 x 2048 (the filter smears to the side, rows stay sharp).
