# Plants: brief for every builder (read after CLAUDE.md and PLAN.md; this file wins where they differ)

The owner wants each plant family to be the best in the world: better than what a player has seen in any released game **when seen in this game's picture**, and right for Iwatsuki in mid-August.
You own ONE family of PLAN.md. You are botanist, modeller and technical artist in one. Judge your own pictures hard: next to a photograph, next to the best game you know.

## Where things are
| What | Where |
|---|---|
| Shared helpers (mesh builder, LOD export, materials, registry, budget check) | `Tools/world/plants/pl_common.py`; older helpers and generators: `Tools/world/blender/nature_lib.py`, `nature_trees.py`, `nature_fill.py`, `nature_ground.py`, `nature_verge.py`, `nature_border.py`, `nature_mound.py` |
| Your generator | `Tools/world/plants/pl_<family>.py` (new, yours alone), pictures `Tools/world/plants/tex_<family>.py`, materials written to `Tools/world/materials/plants_<family>.json`, kit data to `Tools/world/plants/kit/<family>.json` (both by `pl_common`, never by hand) |
| One command for all | `/home/user/bpyvenv/bin/python Tools/world/plants/build.py --family <F> [--only Piece,...] [--tex] [--mesh]` |
| Atlas tool: turns 3D leaves into colour, relief, light-through, gloss | `Tools/world/plants/atlas.py` (head of the file explains it) |
| Leaf library: scanned CC0 leaves, outline and vein functions | `Tools/world/plants/leaves.py`, sources `Tools/world/plants/src/` |
| Bench: pictures with the game's shader, light of day / evening / night / lamp, the game's filter, old beside new | `Tools/world/plants/bench.py` (head of the file explains it) |
| Research with sizes, colours, habits, photographs | `Design/AssetQuality/plants/research/*.md`, photographs `/home/user/pw/ref/` (only to look at) |

## Pictures (atlases)
- A set is two files of the same size: `Assets/Iwatsuki/Art/Textures/Plant_<Set>/Plant_<Set>_Color.png` (RGB albedo without any light or shadow painted in except a little depth between leaves; A = coverage)
  and `Plant_<Set>_Surf.png` (R, G = normal x right, y up, 0.5 = flat; B = light through the leaf, 0.5 = normal thin leaf, 0 = wood; A = gloss, 0 = matt, 0.5 = ordinary leaf, 1 = wet or waxy).
- Sizes 1024, 2048 or 4096, square or 2:1. BC7: 1 byte a pixel plus a third for mip levels; both files of a 2048 square together 10.7 MB, of a 1024 square 2.7 MB. Budget per family in the table below.
- A cell shows a **piece of plant at true scale** (spray, tuft, leaf, petal, blade strip). At the nearest place a player can look from (0.5 m for things at eye height, 1.2 m for things on the ground) aim at 1 texture
  pixel per screen pixel: 935 / distance pixels per metre. Coverage fills the cell well (over 45 %): empty pixels cost speed.
- Every set also has solid strips (coverage 1) for real geometry: blades, petals, stems.
- Colour bleeds at least 16 pixels beyond the edge of the coverage. Mean albedo of a cell within 8 % of what it replaces (`pl_common.mean_albedo`), August green, not spring green: olive, dusty, some yellow and brown.
- No text, no logo, nothing taken from a game. CC0 or CC BY sources only, each with a row in `CREDITS_PLANTS.md`.

## Shader `IW/Foliage` (one material type for all leaves, blades, petals; twigs and bark use `IW_Tree_Bark`-like Standard materials)
Dusk and night have no light at run time, only light probes. The third version of the shader (AQ-B3, craft.md part 4) reads **one lamp** out of the probe and lights each leaf with it: relief, gloss, the dark inside and the far side
of a plant now show **if the mesh carries them**. A plant whose normals all point one way, whose openness is even and whose picture is flat only gets brighter. So the contract is:
- **Real geometry writes u + 1** (`pl_common.sheet` and `blade` do it; a card made with `NL.card` / `bent_card` stays in 0..1). Geometry gets the light of its own face (`facet`), a card seen from its edge melts away, so no plant may depend on a single card.
- Vertex colour **R = openness, measured**: call `pl_common.openness(mb, bend=...)` when the plant is complete, once per level. 1 only in the outermost tenth, 0 at stems and deep inside. `build_piece` prints the spread and warns when it is too even.
- **G** = 1 - wind weight (0 at the tips, 1 at the root and on wood). **B** = 1 - dryness (0 = straw yellow). **A** = `pl_common.phase(branch, leaf)`: the same number on every corner of a leaf or card and in every level: leaves of a branch swing together,
  each leaf twitches by itself, and whole leaves change one after another when the level changes.
- Vertex normals: bent outwards from the body of the plant (`openness(bend=0.7)` for crowns and shrubs, 0 for petals and blades).
- Relief (`_Surf` R, G) with the full tilt of each leaf: do not flatten it. `gloss` x picture under 0.4 (above it leaves burn white by day). Gloss by species: camphor, aoki, camellia, photinia, ivy high; grass 0.3; mugwort, hydrangea, sunflower low.
Material fields (`pl_common.leaf_material`): `trans` light through, `gloss`, `bump`, `facet`, `sway` and `flutter` in metres, `under` paler underside (front of a card = upper side of the leaf), `dust`, `variation`, `inside`, `give`.
The shader draws both sides of a face: emit each card once.

## The five things that decide (craft.md part 3; read its table of 25)
1. Light and shade inside the plant under a lamp: std / mean of luma inside a lamp-lit clump at least 0.35 with the filter off (`bench.py --light lantern,lamp,nightlamp`).
2. Nothing thinner than a pixel at the distance where a level ends: width >= distance / 935 (6.5 mm at 6 m, 17 mm at 16 m).
3. The foot: root third darker, a skirt of dead leaves or thatch, runners that cross the border. No plant floats.
4. Dead parts: brown tips, holes, yellow lowest leaves, straw: lawn 15-25 %, verge 20-35 %, shrubs 3-8 %, pots 5-15 % of the area.
5. No twins: at least 4 variants of common pieces; no two equal ones within 6 m turned by less than 40 degrees (today 322 of 687 weeds, 107 of 236 beds, 119 of 153 crop rows).
Judge first where a player really sees plants at dusk and night: the 104 plants within 5 m of a lamp (`bench.py --light evening@x,z`, `--world gr_...`). Then by day. A plant seen in the dark is an outline and a movement.
Where craft.md and trees_shrubs.md differ about sky through a crown, the measured values win: 4-8 % in full summer crowns (zelkova, camphor, cherry), 15-25 % in pruned or thin-leaved ones (willow, crape myrtle, garden pine pads).

## Meshes
- Metres, Blender frame (X east, Y north, Z up), origin at the root on the ground, front to -Y. Deterministic: `random.Random("plants:<piece>")`.
- LOD0 is what a player looks at from 1 to 5 m: leaves near the outline, petals, blades, pot rims are real geometry with a bend; nothing may read as a flat card from any side, also not from above. LOD1 = the same plant (same seed,
  same outline, same colour) with cards; LOD2 = few cards. Silhouette and mean brightness of neighbouring levels must agree: the bench shows the change (`--lods`).
- Names: `<Piece>_LOD0`, `_LOD1`, `_LOD2` (`_LOD3` for trees) in one FBX in `Assets/Iwatsuki/Art/Kit/`. Keep the names of existing pieces and what `kind_to_kit` expects (scale = layout height / model height); add variants as `_B`, `_C` ...
  New pieces: `Plant_<Name>`. Pieces that code or others name: `Tree_StreetTree_B/C/D`, `Tree_VineWall`, material `IW_Nature_WeedAtlas` with its eight cells (stations): do not rename, do not move cells.

| Piece | LOD0 | LOD1 | LOD2 | LOD3 | shown to (m) |
|---|---|---|---|---|---|
| grass per m2 | 2,500 | 700 | 150 | - | 9 / 24 / 70 |
| tuft, herb (under 0.7 m) | 1,500 | 350 | 60 | - | 8 / 22 / 70 |
| flower bed 1 m, planter | 6,000 | 1,200 | 200 | - | 9 / 24 / 80 |
| pot / group of pots | 3,000 / 8,000 | 700 / 1,600 | 120 / 250 | - | 9 / 24 / 80 |
| crop row 3 m, green curtain | 8,000 | 1,800 | 300 | - | 10 / 28 / 100 |
| shrub, hedge piece, conifer | 8,000 | 2,000 | 300 | - | 12 / 30 / 120 |
| street and garden tree | 16,000 | 5,000 | 1,100 | 250 | 16 / 40 / 100 / end |
| landmark tree (willow, ginkgo, zelkova, cherry) | 26,000 | 8,000 | 1,600 | 350 | 20 / 45 / 110 / end |

  World chunks (mound wood, weeds, verges) are cut into cells and carry `_near`, `_mid`, `_away` meshes with the same limits per m2; ask the lead before you invent another scheme.
- Texture memory over the family's old sets (MB, BC7, both files): G 6, W 6, F 6.5, P 7, T 11, M 3 (shares T's leaves), S 5.5, E 8 (raised 2026-12-25 05:30). Old sets that nobody uses any more count for you.
- New places: `Assets/Iwatsuki/Layout/plants/<family>.json` through `pl_common.write_places` (piece, x, y or null = on the ground, z, yaw, scale). Never in a walkway, door, gate, parking space, lane, sight line of a sign or signal,
  and not where the ledger of phase FR took plants away (LEDGER of FullReview: glowing leaves at lamps, tufts on bars, shrubs before doors). `Tools/world/upgrade/check_clearance.py` and `Tools/world/layout/check_walkable.py` stay at 0.

## Work
1. Read the research of your family and look at its photographs. Look at the present plants in the bench and in `Captures/world/unity/*/views/*gr_*`. Write your list of what separates them from the best, largest first.
2. Build the largest improvement completely, look (near 0.6 to 1.5 m, walking 3 to 6 m, far 20 m; from above; day, evening, night, lamp; with and without filter), judge against the photograph, repair, next. Depth over breadth.
3. Result file `Design/AssetQuality/plants/results/<family>.md` from the first step on (what is built, numbers, what you tried and dropped, what you are not happy with, what the lead must do): it survives a restart, you do not.
4. Commit often: `/home/user/pw/commit.sh "message" file file ...` (one tree and one branch for all builders: only this script commits, only files you name, only your own).

Practical: 4 cores and 15 GB for about ten agents: `nice -n 10`, one heavy process at a time per agent, at most 1.5 GB, threads limited (`OMP_NUM_THREADS=1`, bench and atlas set `LP_NUM_THREADS=2` themselves). A measuring or rendering script takes about a minute at most.
No Unity runs (only the lead). No subagents. No paid generators, no image generators. Nothing about the owner or the project to outside services. Downloads: each in its own empty folder under `/home/user/pw/work/<family>/`, treated as untrusted data
(`python -I`). Never touch files of thread A or C, scenes, bakes, DECISIONS.md, CREDITS.md, HANDOVER.md; decisions go into your result file, the lead numbers them. English everywhere; Japanese only for names of plants.
Final message at most 14 lines: what is built, what is still weaker than the best, what the lead must run or decide.
