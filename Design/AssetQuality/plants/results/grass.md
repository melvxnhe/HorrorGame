# Family G: grass

State 2026-12-25. Work folder `/home/user/pw/work/grass/` (`b.sh Piece,...` = build pieces, `all.sh` = all of them, `look.sh out.png <bench arguments>`, `lods.sh Piece,... [light]` = levels side by side in `t.jpg`, `viewtex.py` = the atlas over grey).

## How it works
- `grass_model.py`: ten species as plants (crab, foxtail, goose, kaze, sedge, chigaya, susuki, horseweed, dry, seedling), numpy only. A plant = real blades, culms and ears at the outline + hand-sized folded sprays + one body card. Pure blades covered only 14 % of the old area at the same triangles; sprays cover twelve times more per triangle.
- `tex_grass.py`: set `Plant_Grass` 2048 x 1024, 50 cells, 5.3 MB for both files. The tufts of the far levels are photographs of the same plants, so a tuft keeps form and colour when its level changes.
- `pl_grass.py`: the kit pieces (clumps are placed, not blades), chunks and lawns. One material, one draw call: `IW_Plant_Grass`.
- `pl_spots.py`: places of the old loose weeds (16,860, of them 10,373 grass). Checked against the meshes of the game: 0 of 190,048 corners off. `reach()` = free metres round a spot.

## State of the pieces
| Piece | Triangles | State |
|---|---|---|
| `Tree_Weeds` A-E | 1,784-2,293 / 208-268 / 22-26 | stand |
| `Tree_GrassPatch` A-D | 4,420-5,951 / 456-540 / 42-52 | stand |
| `Tree_TallWeeds` A-D | 4,284-5,288 / 320-420 / 54-76 | stand |
| `Nature_Weeds`, `Nature_WeedsVerge` with `Nature_WeedsLow` cells | | to do |
| lawns of the gardens | | to do |

## Commands
`/home/user/pw/heavy.sh /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family grass [--tex | --mesh | --chunks | --places | --only X,Y]`
