# Family G: grass

State 2026-12-25. Work folder `/home/user/pw/work/grass/` (`b.sh Piece,...` = build pieces, `all.sh` = all of them, `look.sh out.png <bench arguments>`, `lods.sh Piece,... [light]` = levels side by side in `t.jpg`, `viewtex.py` = the atlas over grey).

## How it works
- `grass_model.py`: ten species as plants (crab, foxtail, goose, kaze, sedge, chigaya, susuki, horseweed, dry, seedling), numpy only. A plant = real blades, culms and ears at the outline + hand-sized folded sprays + one body card. Pure blades covered only 14 % of the old area at the same triangles; sprays cover twelve times more per triangle.
- `tex_grass.py`: set `Plant_Grass` 2048 x 1024, 50 cells, 5.3 MB for both files. The tufts of the far levels are photographs of the same plants, so a tuft keeps form and colour when its level changes.
- `pl_grass.py`: the kit pieces (clumps are placed, not blades), chunks and lawns. One material, one draw call: `IW_Plant_Grass`.
- `grass_town.py`: the chunks. One plant a spot; species by place in drifts of 1.5 m; detail by the distance to the player's ways (0.76 on the walk, cards only beyond 14 m from every road); light inside from all leaves of the cell.
- `pl_spots.py`: places of the old loose weeds (16,860, of them 10,373 grass). Checked against the meshes of the game: 0 of 190,048 corners off. `reach()` = free metres round a spot.

## State of the pieces
| Piece | Triangles | State |
|---|---|---|
| `Tree_Weeds` A-E | 2,613-3,208 / 372-466 / 64-76 | second version: green, radius 0.75 m, floor of lying crabgrass, fleabane, mugwort |
| `Tree_GrassPatch` A-D | 5,260-6,651 / 664-784 / 108-138 | second version |
| `Tree_TallWeeds` A-D | 5,498-6,963 / 800-1,098 / 156-216 | second version: foxtail with green ears, fleabane in flower, horseweed, goldenrod |
| chunks `Nature_Weeds`, `Nature_WeedsVerge` | 799,014 near | to be built again with the new pictures and distances 9 / 24 / 70 |
| `Nature_WeedsLawn` (lawns, floor of the lots) | 706,753 near | to do: limit 450,000, lots 50-60 % green |

## Second part of round 1 (ROUND1B)
- Pictures: greens G / R 1.33-1.37 (were 1.2: gold beside a lantern), sprays cover 25-40 % of their card (were 13-20 %: that made every clump thin), two mats seen from above (`mat0`, `mat1`), horseweed cell gone (herbs family has the better plant), far verge cells a quarter as large.
- Kit pieces carry `IW_Plant_Herbs` as a second material (fleabane, horseweed, goldenrod, mugwort from `pl_herbs.template`): a second draw per patch.
- Straw only as low thatch and in 6-18 % of the plants.
- `cmp.sh`, `sh.sh`, `town.sh`, `tex.sh`, `b2.sh` in the work folder: comparison with main, sheets, town views, pictures, single pieces.

## Commands
`/home/user/pw/heavy.sh /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family grass [--tex | --mesh | --chunks | --places | --only X,Y]`
