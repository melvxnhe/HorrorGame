# HERBS AND CLIMBERS (W)
Research: `research/grass_herbs_ground.md`. Modules: `pl_herbs.py`, `tex_herbs.py`. Places: `pl_spots.herb_spots(lay)`, `climber_runs(lay)` (exist).
The bar is The Last of Us Part II for overgrown walls; you beat it with botany (right species, month, hour), three leaf sizes on one shoot, free hanging tips, old brown leaves behind green ones, bare wall between the shoots, honest depth.
Begin with `Tree_VineWall` (variants: ivy, hekusokazura, yabugarashi) and climbers on walls and chain-link fences, then the chunk `Nature_WeedsHerbs` (cells of 6 to 8 m, `_near/_mid/_away`).
Species in the order of the research ranking: dokudami without flowers, konishikiso in joints, katabami, yabugarashi, hekusokazura, oo-arechinogiku, mugwort, fleabane, ivy, kudzu at the railway, pokeweed, commelina (closed by afternoon), karasu-uri in bloom only at night
(a separate piece the scene builder can switch per scene, if `results/unity.md` gives a way; otherwise write down what is needed).
The old climbers come from `Tools/world/blender/nature_border.py` (climb, ivy) and `nature_fill.py` (vine_wall): your work replaces them; switch them off behind one constant in `nature_border.py` (yours, except the shrub functions, which belong to the shrubs builder) and keep the places.
Textures 5.5 MB (BC7, both files).
