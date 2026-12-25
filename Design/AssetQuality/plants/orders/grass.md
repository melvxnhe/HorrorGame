# GRASS (G)
Research: `research/grass_herbs_ground.md`. Modules: `pl_grass.py`, `tex_grass.py` (in `Tools/world/plants/`), `pl_spots.py` (exists: the places of all loose weeds; yours to correct; the herbs and shrubs builders read it).
Lawns, verges, tufts in joints and along kerbs and walls, tall summer grasses. Pieces and chunks: `Nature_Weeds`, `Nature_WeedsVerge`, `Nature_WeedsLow` (grass part; cells of 6 to 8 m with `_near/_mid/_away`), `Tree_GrassPatch`, `Tree_Weeds`, `Tree_TallWeeds`
and new variants, lawn pieces for gardens where today's lawn is a flat picture (through `write_places`).
Blades are geometry near the eye; they get wider and fewer per level at equal covered area; clumps, not blades, are placed; straw and dead thatch, runners over the kerb, seed heads (own cells or geometry), roots sunk at uneven heights, foot darkened towards the soil.
No plant in a walkway, door, gate, parking space or in front of a sign. Near meshes are only drawn within 6 m of a cell: watch the density per m2 and the number of cells. Textures 5.5 MB (BC7, both files).
