# MOUND WOOD (M)
Research: `research/trees_shrubs.md`, chapters 1, 2 (bamboo), 3, 4, 5, 8. Modules: `pl_mound.py`, `tex_mound.py`.
The wood on the shrine mound: bamboo, old trees, ferns, dwarf bamboo, floor, roots, as seen from the street before the retaining wall, on the stairs and on top; at night a black body with an outline, light only from the town's side.
The bar is Rise of the Ronin for bamboo, Lushfoil for black. You beat them with canes of three ages, dead and leaning canes, sheaths and culm leaves, nodes at right distances, roots over the edge of the wall, light that dies inside.
Read `Tools/world/blender/nature_mound.py` completely (retaining wall with its things, stairs and `nature_shrine.py` belong to another thread: not to be changed). Stairs, ways, sight windows and cleared places (`clear_way`, `sky_window`, `thin_inside`, `wood_edge`) are results of
earlier reviews and stay.
`Nature_MoundTrees` (154,552 triangles today, one mesh without levels) becomes cells of 6 to 8 m with `_near/_mid/_away`; `Tree_Bamboo` with 3 variants; undergrowth, litter, culm leaves, twigs on `Nature_Mound`. The earth builder owns the ground textures, you own what lies and grows on it.
Leaf cells and grower of the trees come from the trees builder (`pl_trees.py`, `tex_trees.py`, `results/trees.md`): begin with bamboo, ferns and floor, then use his grower. The outline of the wood against the evening sky stays as tall and dense as today, with a better edge.
Textures 3 MB of your own; the whole mound seen from the street not above today's 155,000 triangles on average; near cells within 6 m may be rich.
