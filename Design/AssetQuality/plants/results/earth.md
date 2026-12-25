# Plants: soil, moss, litter, bare ground (family E, "earth")

State 2026-12-25. Work folder `/home/user/pw/work/earth/` (scans in `dl/`, 1.2 GB, may be deleted: the script fetches them again), pictures `/home/user/pw/show/earth/`.

| File | What it is |
|---|---|
| `Tools/world/plants/tex_earth.py` | eight ground tiles out of CC0 scans: `Plant_Earth{Yard,Soil,Crust,Lawn,Straw,Moss,Litter,Gravel}` (colour + height, surf) |
| `Assets/Iwatsuki/Shaders/IwEarth.shader` | ground shader: two tiles laid into each other along their crumbs, thin layers that end at their own leaves, damp and trodden places by vertex colour; light and wear map of IW/Town |
| `Tools/world/plants/shader_check_earth.py` | compiles it without Unity |
| `Tools/world/plants/bench_earth.py` | the same shader in the bench: reads the lines out of the shader file |
| `Tools/world/materials/looks/x_plants.json` | which ground of the town wears which tiles |

## State of the pieces
| Piece | State |
|---|---|
| tiles | done, no repeat to be seen from 12 m |
| shader | done, 176 compiles, 0 failed; first import in Unity is the lead's |
| looks of the 11 ground materials | done |
| Nature_Ground, Streets_Edges, Nature_LeafLitter | next |

Commands: see the head of each file.
