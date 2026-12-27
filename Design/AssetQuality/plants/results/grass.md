# Family G: grass

## Round 2 (2026-12-25), in work: state 19:15
All pieces, pictures, town and lawn chunks built from one state. Work folder of the round: `/home/user/pw/work/grass/v2/` (`chain.sh`, `tex.sh`, `pic.sh`, `town.sh`, `count.py`).
Done: ears as tapered cards with a spindle of bristles on a crossed culm; corners of a blade by its bend; `runner` (creeping crabgrass with finger ears), rims of the patches fray; lawns roll over their border (`grass_lawn.border`, `bank`, cells `felt`, `sod2`), a quarter to a third straw;
lots: no single mats on bare soil, `fringe` at the gutter. Open: town chunks 855 of 800 thousand near triangles, lawn 473 of 450; self-disproof; show folder.

State 2026-12-25, 14:30 (round 1, last part). Work folder `/home/user/pw/work/grass/`: `chain.sh` = all pieces, lawn, town chunks; `all.sh`, `b.sh Piece,...` = pieces; `ch.sh lawn|town` = one chunk; `tex.sh [cells]` = pictures; `show.sh` = the show folder; `cmp.sh` = pieces beside main;
`line.py` = kit patches that lie over the edge line of a carriageway.

## How it works
- `grass_model.py`: eleven species as plants (crab, foxtail, plume, goose, kaze, sedge, chigaya, susuki, sorghum, dry, seedling), numpy only. A plant = real blades, culms and ears at the outline + hand-sized folded sprays + one body card. `Plant.age` makes single plants yellower (vertex colour B).
- `tex_grass.py`: set `Plant_Grass` 2048 x 1024, 50 cells, 5.3 MB for both files. The tufts of the far levels are photographs of the same plants, so a tuft keeps form and colour when its level changes.
- `pl_grass.py`: the kit pieces (clumps are placed, not blades). Two materials: `IW_Plant_Grass` and `IW_Plant_Herbs` (fleabane, horseweed, goldenrod, mugwort from `pl_herbs.template`).
- `grass_town.py`: the loose grass of the town, one plant a spot, species by place in drifts of 1.5 m, detail by the distance to the player's ways; `grass_lawn.py`: lawns and the green floor of the lots.
- `pl_spots.py`: places of the old loose weeds (16,860, of them 10,373 grass), checked against the meshes of the game.

## What stands (all built from the same code and pictures)
| Piece | Triangles near / mid / away | |
|---|---|---|
| `Tree_Weeds` A-E | 2,620-3,549 / 570-938 / 66-78 | radius 0.60-0.76 m, 2 to 8 tall foxtails with pale ears in each |
| `Tree_GrassPatch` A-D | 5,967-6,940 / 1,038-1,248 / 116-144 | radius 1.25 m |
| `Tree_TallWeeds` A-D | 5,926-7,422 / 1,314-1,690 / 156-212 | one plant in five stands over the others with pale ears; `stands` (0.78-0.84) = the height the layout means, the ears rise above it: highest plant of a patch in the town 0.87 / 0.97 / 1.35 m (10 / 50 / 90 % of the patches) |
| chunk `Nature_Weeds` | 370,539 / 71,056 / 11,558 | 331 cells (were 554), 27.5 MB file |
| chunk `Nature_WeedsVerge` with `Nature_WeedsLow` | 369,945 / 57,396 / 10,982 | 126 cells (were 137), 24.4 MB file; both together 740 of 800 thousand |
| chunk `Nature_WeedsLawn` | 447,631 / 227,010 / 38,864 | 135 cells; 844 m2 of lawn, 754 m2 of lots; limit 450 thousand |
| pictures | 5.3 MB (BC7, both files) | of 6 |

## Last part of round 1
1. The mats of lying crabgrass (`mat0`, `mat1`) are drawn anew: stems that radiate from three roots, fork and end at different lengths, soil between the arms; `mat1` is a bundle of runners that is laid where a green patch ends, pointing outwards. Three sizes, dome 2 to 5 cm, shoots of 2 to 8 cm rise from every
   mat within 7 m of a road. Olive (G / R 1.22 instead of 1.33), a third darker, in drifts yellower: beside the lantern they are warm like main's ground, single greener plants stay among them.
2. New species `plume`: foxtails of 65 to 110 cm in most patches with pale nodding brushes in two or three groups of a patch, geometry to 24 m. Tall weeds are narrower and higher (crabgrass 26 % -> 8 %), new : old brightness at 4 m 1.0 to 1.1.
3. Foxtail ears: dark plait and few long bristles; before, the bristles closed in the small mip levels and an ear was a green lolly.
4. Leaves G / R 1.28 (were 1.37); each plant has its own age.
5. Weeds pieces 8 % narrower in the town and higher, with a crown of pale ears (area at 4 m 0.79 of main, was 0.62 in between), clamp of the scale 1.25 (was 1.55): the widest patches at the railway fence reach 1.3 m instead of 1.7 m.
6. Thin cells of a 16 m square are one cell: 234 cells = 702 meshes fewer.

## Open, for the lead
- 48 patches of the layout reach more than 0.2 m over the edge of the carriageway, most of them weeds that stand 0.0 to 0.4 m from the edge of the carriageway (the row at the railway fence, `v_weeds_007` to `v_weeds_087`; `v_weeds_055` and `v_tall_weeds_010` 0.3 to 0.5 m inside it), as on main. Their outer leaves still cover 0.2 to 1.2 m of the lane and here and there the white
  line. The grass family can only make the pieces narrower (done). To free the line: a smaller factor for these ids in `variants.json` (third value; `variants.py` belongs to the engine family) or their places 0.4 m towards the fence in the layout. `line.py` prints them with distance and radius.
- `gr_lane_lot`: the tall patch at the left corner of the lot hangs over the gutter and about 20 cm over the yellow strip, as on main: same remedy.
- After `--merge`: `variants.py` again (scale clamp and radii have changed), then census.
- Weaker than the best: from near to middle level the tall weeds get 8 % brighter by day and 19 % beside a lantern (cards look up more than blades); outline shared 64 to 73 %. Culms are flat ribbons (two crossed ones on the tall plants). Mats follow no unevenness of the soil. No wind check in Unity yet.

- Second round of self-disproof: main's `Tree_Weeds` still shows a closer crown of pale heads from 4 m than ours (it has flowers of no plant); if a blind vote falls there, more fleabane in A, C and E (`herbs=` in `pl_grass.py`, each about 150 triangles).

- Show folder `/home/user/pw/show/grass/` (13 views of the town, each beside main, two pictures of pieces, README with the command of each). `lamp*`, `near_lot*`, `top` and `night` were made before the last step (tall patches 12 % larger, weeds fuller); `day`, `evening`, `rail_day` and the pieces are the last state except the size of the tall patches in `pieces_main`.

## Commands
`/home/user/pw/heavy.sh /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family grass [--tex | --mesh | --chunks | --places | --only X,Y]`
