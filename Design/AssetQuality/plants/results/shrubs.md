# Family S: shrubs, hedges, conifers

State 2026-12-25. Work folder `/home/user/pw/work/shrubs/` (`b.sh` = bench into `t/`, `go.sh Piece,Piece` = build, `view.py cell ...` = enlarged atlas cells).

## How it works
- `Tools/world/plants/tex_shrubs.py`: one set `Plant_Shrubs` 2048 x 1024 (5.3 MB both files). Leaf cells (real leaves), shoots photographed from the SAME templates that the meshes use (`SHOOTS`), juniper sprays, needles, bark, brown inside, web.
- `Tools/world/plants/pl_shrubs.py`: a plant = one list of shoots, equal in all levels. Level 0 = leaf by leaf (folded kite, 2 triangles), level 1 = one photograph a shoot, level 2 = one photograph for a handful.
- Two materials: `IW_Plant_ShrubLeaf`, `IW_Plant_Conifer`; stems use bark strips of the same set: one draw call a plant.

## State of the pieces
| Piece | State |
|---|---|
| `Tree_Hedge` A-D photinia, E-G inutsuge, H-J sasanqua, K-L privet | first version stands (A, E, H looked at); privet over the limit |
| junipers, pine, shrubs, wall shrubs | to do |

## Next
Junipers, pine, shrubs, places at `pl_spots.shrub_spots`, switch in `nature_border.py`, layout patch for the variants, own two rounds of disproof.
