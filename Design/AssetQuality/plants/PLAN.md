# Plants (asset quality update, thread B): plan

The owner, 2026-12-25: a "huge asset quality update" of grass, flowers and so on, each "the best in the entire world. if you think it is, try and disprove it each loop."
Shared workflow of the three threads (buildings, plants, other assets): plan, team, disprove loop, limits: copied in short below. State of every family: [LEDGER.md](LEDGER.md).
How a builder works: [BRIEF.md](BRIEF.md). How a disprover works: [DISPROVE.md](DISPROVE.md). Decisions: [DECISIONS_PLANTS.md](DECISIONS_PLANTS.md) rows AQ-B1 on, credits: [CREDITS_PLANTS.md](CREDITS_PLANTS.md); thread C merges both into the main files.

**Ours:** grass, weeds, flowers, shrubs, hedges, climbers, trees, bamboo, potted plants with their pots, vegetable plots, fallen leaves, soil, moss and ground cover of the nature
generators, plant wind, plant shading (`Assets/Iwatsuki/Shaders/IwFoliage.shader`, `IwWind.cs`, `IwWorldBuilder.Plants.cs`, `Tools/world/blender/nature*.py`, `Tools/world/textures/nature*.py`,
`Tools/world/materials/nature.json`, `streets_edges.py` + `town_edges.py` + `town_ground.py` (soil, moss, leaves over borders), new: `Tools/world/plants/`, looks in `looks/x_plants.json`). **Not ours:** houses (thread A);
roads, kerbs, gutters, paving, `nature_shrine.py`, the retaining wall and stairs in `nature_mound.py`, everything else (thread C); the shared files (scene builder, `IW/Town`, layout JSON). Three hooks in shared files are
agreed (one commit "Plants: hooks in shared files"). A change of the layout is a script in `Tools/world/layout/` that patches by id; the JSON is not committed. New plants are placed by `Assets/Iwatsuki/Layout/plants/*.json`.

## What is wrong with the present plants (pictures of main, 2026-12-25)
1. Everything is painted by numpy into 512-pixel cells: leaves are blobs, without veins, thickness, curl, insect holes, dust or gloss. No normal map, no light on a waxy leaf.
2. Cards: tufts and beds are crossed quads. From 1 to 3 m one sees planes, from the side a line. Lawns are a flat photograph.
3. Few species, each once: the same tuft along the whole town. The plants that say "Saitama in mid-August" are missing or generic.
4. Flower beds are orange heaps; pots are cylinders; soil is a flat colour.
5. Trees: leaf pads read as pads, one bark for all, forks without collars, one or two LODs that pop.
6. Wind is one sine for all; nothing moves when the player walks through it.

## The new way
1. **Leaves are modelled, then photographed.** Each species is built leaf by leaf in 3D (real outline, veins, fold, curl, damage; own geometry or CC0 scans) and rendered into an atlas with
   colour + coverage, normal, light-through and gloss. Tool: `Tools/world/plants/atlas.py`.
2. **Real geometry near the eye.** Grass blades, petals, big leaves, pot rims and thick twigs are meshes in LOD0; cards with the same picture in LOD1 and LOD2.
3. **One shader** with relief, gloss, light through the thin parts of the leaf, dust, two-sided light from probes and lamps, wind in three scales (gusts that travel over the town, branch, leaf) and a push from the player.
4. **Botany first.** Only species that stand in Iwatsuki in mid-August, in the state they have at that hour: morning glory closed in the evening, four-o'clock flower (オシロイバナ) open from dusk,
   snake gourd (カラスウリ) in bloom only at night.
5. **Places have reasons.** Weeds grow in joints, gutters, along fences and where nobody walks; pots stand in the sun by the door; litter lies downwind and in corners.

## Limits
- Look: the filter and its numbers, walk means (evening 23.5 +- 0.5, night 12.5 +- 0.5), no fog, real blacks, mid-August. No story content, no brands. Not brighter or greener than now on average: every
  atlas cell keeps the mean albedo of the thing it replaces within 8 % unless the plan of the family says why.
- Licences: own work, CC0, CC BY with credits. Every external source a row in CREDITS_PLANTS.md. Reference photographs only for looking (`/home/user/pw/ref/`, never committed). Nothing copied from games.
- Speed: draw calls of the fixed views not above main, triangles at most +5 % on average. Numbers per piece: BRIEF.md.
- Textures: at most +30 MB over the plants of main (about 28 MB), so about 58 MB in all.
- Play: colliders, walkways, doors, sight of signs and signals stay as they are.
- No scene, no light bake, and no change of DECISIONS.md, CREDITS.md, HANDOVER.md is committed by this thread.

## Families

Order = screen time x distance from the best. All run side by side.

| Id | Family | Pieces and chunks |
|---|---|---|
| G | Grass: lawn, verges, tufts in joints, tall grasses | `Nature_Weeds`, `Nature_WeedsLow`, `Nature_WeedsVerge` (grass part), `Tree_GrassPatch`, `Tree_Weeds`, `Tree_TallWeeds*`, lawns of the gardens |
| W | Wild herbs and climbers: dokudami, mugwort, fleabane, goldenrod, clover, plantain, commelina, kudzu, ivy, snake gourd, pokeweed | herb part of the weed chunks, `Tree_VineWall`, ivy and climbers of `nature_border.py`, `nature_verge.py` |
| F | Flowers: beds, sunflowers, hibiscus, four-o'clock, cockscomb, marigold, salvia, vinca, zinnia, hydrangea after bloom, blossom of the crape myrtle | `Tree_FlowerBed*`, `Tree_Sunflower`, `Tree_GardenMix*`, ring at the willow |
| P | Pots, planters, green curtains, vegetable plots | `Tree_Potted*`, `Tree_PottedCluster*`, `Tree_GreenCurtain*`, `Tree_CropRow*` |
| T | Street, garden and landmark trees: zelkova, camphor, cherry, dogwood, crape myrtle, ginkgo, willow; bark | `Tree_StreetTree*`, `Tree_GardenTree*`, `Tree_Broadleaf*`, `Tree_Cherry`, `Tree_WeepingWillow`, `Tree_Ginkgo` |
| M | The wood on the mound: trees, bamboo, ferns, undergrowth, roots | `Nature_MoundTrees`, `Tree_Bamboo` |
| S | Shrubs, hedges, conifers: juniper, cloud pine, box, photinia, azalea, aoki, nandina | `Tree_JuniperColumn*`, `Tree_PineNiwaki`, `Tree_Hedge*`, `Tree_Shrub*` |
| E | Earth: soil, furrows, moss, leaf litter, bare yards, gravel in grass, twigs, cicada shells | `Nature_Ground`, floor of `Nature_Mound`, `Streets_Edges`, `Nature_*` ground textures |

## Rounds
0. Foundation (renderer, atlas tool, shader, contract) and research run at the same time.
1. Builders, one per family. Technical review. Pictures in the bench (own OpenGL renderer with the shader, the probe light of the three times of day and the filter).
2. Disprovers (3 fresh ones per round: reference, craft, player's eye), verifiers, blind vote against main. Confirmed faults go to the ledger, worst first, and back to the builder.
3. In the engine as soon as Unity is signed in; only pictures from the engine count for passing. A family passes after two rounds in a row without a confirmed visible fault, a won blind vote, all three lights
   and the whole street, and a clean technical review. Three rounds without gain: the remaining weakness is written down as a limit.
4. One round on the whole street, then the branch goes to thread C.
