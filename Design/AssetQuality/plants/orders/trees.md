# TREES (T)
Research: `research/trees_shrubs.md`, chapters 1, 2, 3, 5, 7, 8. Modules: `pl_trees.py`, `tex_trees.py`.
The bar is Forza Horizon 6 by day, Ghostwire: Tokyo for a willow at night, Ghost of Tsushima for a crown. You beat them with a crown that is lit from the lamp's side and black behind (the shader does it if openness, normals and leaf faces are honest), the marks of the yearly
pruning, bark of the right species at eye height, forks with collars, flare and roots at the foot, dead twigs, suckers, August damage.
Write a shared grower first (skeleton by species with real angles, taper, collars at forks, phyllotaxis, twigs that carry leaf sprays from the atlas) and commit it early: the mound builder imports it and your leaf cells.
Pieces: `Tree_StreetTree`, `_B`, `_C` (crape myrtle), `_D`, `_E`, `Tree_GardenTree`, `_B` and more, `Tree_Broadleaf_0/_1`, `Tree_Cherry`, `Tree_WeepingWillow`, `Tree_Ginkgo` (planted 1896): names, heights, origins, trunk positions and what code and stations need
(`nature_trees.py`, `nature_lib.py`; kit field collider "trunk", trunk_radius) stay; add variants.
LOD0: trunk and low branches of high quality, sprays with leaf geometry at the ends a player can come near to (under about 3 m), cards above; trunk and big limbs are the same mesh in LOD0 to LOD2. Four levels.
Bark: own or CC0 (Poly Haven, ambientCG), one texture per species group, 1 texel per pixel at 0.6 m, with moss, lichen, lenticels, old pruning wounds; Standard material. Textures 11 MB (BC7, all files); the mound uses your leaf cells.
