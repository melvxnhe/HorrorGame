# Family S: shrubs, hedges, conifers

State 2026-12-25. Work folder `/home/user/pw/work/shrubs/` (`b.sh` = bench into `t/`, `go.sh Piece,Piece` = build, `view.py cell ...` = enlarged atlas cells).

## How it works
- `Tools/world/plants/tex_shrubs.py`: one set `Plant_Shrubs` 2048 x 1024 (5.3 MB both files). Leaf cells (real leaves), shoots photographed from the SAME templates that the meshes use (`SHOOTS`), juniper sprays, needles, bark, brown inside, web.
- `Tools/world/plants/pl_shrubs.py`: a plant = one list of shoots, equal in all levels. Level 0 = leaf by leaf (folded kite, 2 triangles), level 1 = one photograph a shoot, level 2 = one photograph for a handful.
- Two materials: `IW_Plant_ShrubLeaf`, `IW_Plant_Conifer`; stems use bark strips of the same set: one draw call a plant.

- Dark inside: `dark()` sets openness 0 and turns the normal down (black in every light), `lift()` raises the openness of what is left, `shade()` takes light from the second row of leaves, `tilt()` turns the normals of a clipped face to the sky (a lamp in front is then not brighter than main's).
- `tex_shrubs.py` without names packs the sheet anew: every piece must be rebuilt after it. With names it redoes only those cells; near leaves are the cells `species_a/b/s`, photographs `species_f0`: name both.

## State of the pieces (triangles near / middle / far; limit 8000 / 2000 / 300)
| Piece | Triangles | State |
|---|---|---|
| `Tree_Hedge` A-D photinia, E-G inutsuge, H-J sasanqua, K-L privet | up to 7980 / 1806 / 282 | third version, colours fitted by day and lantern |
| `Tree_JuniperColumn` A-E (D half dead) | up to 7284 / 1426 / 266 | flames and cushions, stem hidden, rebuilt |
| `Tree_PineNiwaki` A-C | up to 7390 / 1798 / 264 | wider pads, rebuilt |
| `Tree_Shrub` A-I | up to 7870 / 1920 / 298 | second version, rebuilt |
| `Plant_Aoki` A-C, `Plant_Yatsude` A-C, `Plant_Nandina` | up to 4848 / 1452 / 228 | second version, rebuilt |

## Next
Pictures of all kinds against main, places, world views, show folder, two rounds of own disproof.
