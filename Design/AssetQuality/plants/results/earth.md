# Plants: soil, moss, litter, bare ground (family E, "earth")

State 2026-12-25, 14:27 (last part of round 1 done, ROUND1C). Work folder `/home/user/pw/work/earth/` (scans in `dl/`, 1.2 GB, may be deleted: the script fetches them again; scripts in `scripts/`), pictures `/home/user/pw/show/earth/`.

| File | What it is |
|---|---|
| `Tools/world/plants/tex_earth.py` | eight ground tiles out of CC0 scans: `Plant_Earth{Yard,Soil,Crust,Lawn,Straw,Moss,Litter,Gravel}` (colour + height, surf) |
| `Tools/world/plants/tex_earth_bits.py` | `Plant_EarthBits`, 1024 x 512: 48 fallen leaves of six species, bamboo sheaths, twigs, straw, husk, stones, petals |
| `Assets/Iwatsuki/Shaders/IwEarth.shader` | ground shader: two tiles laid into each other along their crumbs, thin layers that end at their own leaves, damp and trodden places by vertex colour; light and wear map of IW/Town |
| `Tools/world/plants/shader_check_earth.py` | compiles it without Unity |
| `Tools/world/plants/bench_earth.py` | the same shader in the bench: reads the lines out of the shader file |
| `Tools/world/materials/looks/x_plants.json` | which ground of the town wears which tiles |
| `Tools/world/plants/earth_town.py` | the plan of the finished town as pictures of 6 cm: ground, walls, props, lots |
| `Tools/world/plants/earth_litter.py` | where every leaf lies: falls from a tree of the layout, wind, walls, cars, feet, broom |
| `Tools/world/plants/pl_earth.py` | `ground()` = Nature_Ground, `films()` = Streets_Edges, `litter()` = Nature_LeafLitter |
| `Tools/world/blender/nature_ground.py`, `streets_edges.py` | call pl_earth; places, heights, ridge lines, strips and gum as before |

## State of the pieces
| Piece | State | Numbers |
|---|---|---|
| tiles, shader (176 compiles, 0 failed), looks of the 11 ground materials | done; first import in Unity is the lead's | 14.7 MB as BC7 for all nine sets; 24.0 MB of old ground pictures are not used any more (`scripts/pics.py`). The census says 11.0 of 8: 3.0 of it are `Town_WearMap` and `Town_Noise`, which the roads load anyway |
| Nature_Ground | whole | 88,000 triangles + 28,000 in `_decal`, 28 cells, 4.5 MB file |
| Streets_Edges | whole, built last from the final litter | 221,000 triangles, 80 objects, 11.9 MB file; `--check`: 0.00 m2 open, 0 places in a wrong light |
| Nature_LeafLitter | whole: 335 cells of 7 to 23 m, 852 meshes, leanest 42 near triangles | 188,000 / 42,000 / 13,000 triangles (limit 250,000 near), fullest square metre far under 700, 15.8 MB file |
| check_walkable | 0 failing, PASS | |

## What was wrong and is repaired
- The brown rectangles on the plaza were the atlas quads of the old `Streets_Edges.fbx` under the new material. No quad of an atlas is left in the chunk.
- Thin layers followed the triangles of their mesh (saw teeth along diagonal lines): the alpha of a corner now holds the cover from -1 to 1.5 and falls no steeper than the grid can draw.
- Leaves in the old bar and crescent on the plaza: now rows the wind drives, drifts at the drain, under the benches, a loose fall under every crown with yellow and green ones, pink petals round the crape myrtles.

## Last part of round 1 (ROUND1C)
| Order | State |
|---|---|
| 1 bank over edge line and kerb | gone. Cause: the pipe of the railing, 30 cm over the pavement, counted as a wall, leaves and soil piled up against it. `earth_town.py` now counts as a wall only what stands 3 to 14 cm over the ground, closes thin walls, and knows marks, kerbs, drives and swept yards. On paving a film is at most 25 cm wide and broken, none on marks and kerbs |
| 2 drive under the car | back, with about 60 other drives and door steps: they belong to the house chunks, which the plan did not read |
| 3 shops | `t.swept`: no leaf mould, no moss, fine gravel under the eaves; the open strip (`IW_Ground_Base`) wears the trodden yard instead of cracked crust; round house doors the same, weaker |
| 4 cells | 1,912 -> 852 meshes, 719 -> 335 cells, leanest 42 near triangles (`pl_earth.join`) |
| 5 pictures | all were 1024 already; the eight Surf pictures are 512 now: 22.7 -> 14.7 MB |

Also done in this part: petals under the crape myrtles three times as many, drifts at the plaza drain and benches fuller, leaves of the zelkova 6.4 cm.

## For others
- **grass** (`grass_lawn.py`): blades of the lawn stand on the concrete drive beside the van (`gr_mound_foot`, 60 drives like it). `earth_town.town().kind` is PAVE on every drive, step and pad, `T.at(x, z)` gives the cell: leave out what stands there.

## What is still weaker than the best
- Leaves are smeared by the picture filter from 3 m on: single leaves on the plaza read only as specks at 960 x 540; the drifts carry it.
- No wetness: the damp places are dark, they do not shine.
- Thin layers on a grid of 19 cm (38 cm from 6.5 m off the ways): their large outline is soft, the small one comes from the crumbs of the picture.

Commands: `/home/user/pw/work/earth/scripts/all.sh ground edges litter` (3 to 5 minutes, at most 1.5 GB) or `build.py --family earth --chunks`; views: `scripts/views.py out.png names light ref`.

