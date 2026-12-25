# Plants: soil, moss, litter, bare ground (family E, "earth")

State 2026-12-25, 14:00 (last part of round 1 at work, ROUND1C). Work folder `/home/user/pw/work/earth/` (scans in `dl/`, 1.2 GB, may be deleted: the script fetches them again; scripts in `scripts/`), pictures `/home/user/pw/show/earth/`.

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
| Piece | State |
|---|---|
| tiles, shader (176 compiles, 0 failed), looks of the 11 ground materials | done; first import in Unity is the lead's |
| Streets_Edges | new, built: thin layers of soil and moss, gravel, litter; one object per 60 m cell and material (`Streets_Edges[_gravel|_litter]_decal_cXX_ZZ`) |
| Nature_LeafLitter | new, built: cells of 7 m with `_near/_mid/_away` (9 / 24 / 60 m) |
| Nature_Ground | built with new grounds, paths, ridges, stones; to be looked at again |

## What was wrong and is repaired
- The brown rectangles on the plaza were the atlas quads of the old `Streets_Edges.fbx` under the new material. No quad of an atlas is left in the chunk.
- Thin layers followed the triangles of their mesh (saw teeth along diagonal lines): the alpha of a corner now holds the cover from -1 to 1.5 and falls no steeper than the grid can draw.
- Leaves in the old bar and crescent on the plaza: now rows the wind drives, drifts at the drain, under the benches, a loose fall under every crown with yellow and green ones, pink petals round the crape myrtles.

Commands: `/home/user/pw/work/earth/scripts/all.sh ground edges litter` (3 to 5 minutes, at most 1.5 GB) or `build.py --family earth --chunks`; views: `scripts/views.py out.png names light ref`.

## Last part of round 1 (ROUND1C)
| Order | State |
|---|---|
| 1 bank over edge line and kerb | gone. Cause: the pipe of the railing, 30 cm over the pavement, counted as a wall, leaves and soil piled up against it. `earth_town.py` now counts as a wall only what stands 3 to 14 cm over the ground, closes thin walls, and knows marks, kerbs, drives and swept yards. On paving a film is at most 25 cm wide and broken, none on marks and kerbs |
| 2 drive under the car | back, with about 60 other drives and door steps: they belong to the house chunks, which the plan did not read |
| 3 shops | `t.swept`: no leaf mould, no moss, fine gravel under the eaves; the open strip (`IW_Ground_Base`) wears the trodden yard instead of cracked crust; round house doors the same, weaker |
| 4 cells | 1,912 -> 850 meshes, 334 cells, leanest 42 near triangles (`pl_earth.join`) |
| 5 pictures | all were 1024 already; the eight Surf pictures are 512 now |
