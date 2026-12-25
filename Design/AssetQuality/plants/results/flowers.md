# Plants: flowers (family F)

State file for a successor; written after every finished piece. Work folder `/home/user/pw/work/flowers/`, pictures `/home/user/pw/show/flowers/`.

| File | What |
|---|---|
| `Tools/world/plants/tex_flowers.py` | set `Plant_Flowers` (2048 x 1024, 5.6 MB as BC7): cells of leaves, petals, heads + pictures of whole plants for the far level; `Plant_BedWare` (1024 x 512, colour only, 0.7 MB): concrete, brick, plank, tile, stones, poles |
| `Tools/world/plants/cells/Flowers.json`, `BedWare.json` | places and true sizes of the cells: `atlas.load_cells("Flowers")` |
| `Tools/world/plants/pl_flowers.py` | meshes, materials, kit, which piece may stand where (`layout_kinds`) |

## For the trees builder: blossom of the crape myrtle (サルスベリ)

Set `Flowers`, material `IW_Plant_Flowers` (or your own `leaf_material(..., "Flowers")`), cells at fixed places in the upper left corner; they will not move:

| Cell | What | Size | px per metre |
|---|---|---|---|
| `crape_a` | full panicle with a side branch, open flowers, few buds | 0.18 x 0.21 m | 1069 |
| `crape_b` | slimmer panicle, more buds | 0.135 x 0.19 m | 1186 |
| `crape_young` | tip in bud, few flowers, berries | 0.086 x 0.143 m | 1122 |
| `crape_petals` | fallen petals seen from above (ground, car roofs, gutter) | 0.09 x 0.06 m | 1067 |

Foot of the stalk at x = 0, y = 0 of the cell. Mix about 5 : 3 : 2. Load: `cells = atlas.load_cells("Flowers"); cells["crape_a"].card(nu, nv)`.
Not touched in this part. Their brightness was left as it was (0.6 of daylight colour); all other petals of the set were raised by about 1.5 (`GAIN` in `tex_flowers.py`). If the blossom is too dark on the tree: `color=(1.45, 1.5, 1.45)` in your material.

## State at the end of round 1 (2026-12-25, 14:40): whole

Pictures, 29 pieces, material, kit entry and show folder come from the same code. No chunks in this family, no places of its own (`layout_kinds` says which piece may stand at which bed of the layout).

| Pieces | What | Triangles near / middle / far |
|---|---|---|
| `Tree_FlowerBed`, `_B` to `_H` (8) | marigolds in hollow blocks; four-o'clocks and periwinkle without a border; periwinkle behind bricks; red sage behind a plank; feather celosia and marigold behind field stones; cockscomb and globe amaranth behind roof tiles; zinnias on poles; a bed left to itself | 4,475-5,940 / 665-1,191 / 28-164 |
| `Plant_RingBed`, `_B` to `_F` (6) | eighteen degrees each of the ring at the willow | 5,139-5,913 / 916-990 / 52-56 |
| `Plant_StripBed`, `_B` to `_H` (8) | a metre of the long beds of plaza and streets | 5,114-5,939 / 886-998 / 60-64 |
| `Tree_Sunflower`, `_B`, `_C` (3) | open; two past their time; dry with one late flower | 3,111-4,259 / 527-675 / 56-66 |
| `Tree_GardenMix`, `_B`, `_C`, `_D` (4) | hydrangea after bloom; cotton rose; four-o'clocks and celosia; zinnias, sage, cockscomb | 6,759-7,844 / 1,321-1,822 / 54-188 |

Pictures 6.3 MB of 6.5 (BC7), meshes 11.4 MB as FBX. Distances 9 / 24 / 80 m (beds), 12 / 30 / 120 m (sunflowers, mixes).

**Beside main** (bench, 2 m, brightness new : old; beds against main's `Tree_FlowerBed`):

| | day | evening | lantern | night lamp |
|---|---|---|---|---|
| ring | 1.20 | 1.01 | 1.25 | 1.25 |
| strip | 0.93 | 0.86 | 1.00 | 1.06 |
| house beds | 0.85-0.97; red sage 0.66, cockscomb 0.75 | 0.70-0.86 | 0.78-1.03 | 0.83-1.10 |
| sunflowers | 0.75-0.81 | 0.68-0.79 | 0.85-1.02 | 0.83-0.99 |
| garden mixes | 1.11-1.46 | 0.99-1.18 | 1.13-1.41 | 1.20-1.51 |

The ring in `gr_willow` at dusk: 12.6 % of the pixels of its field are clearly orange (red - blue > 20), main's 8.9 %, before this part 6.0 %.

### What this part changed
- **Ring**: orange at the kerb, golden yellow in the middle row, low white periwinkle inside; heads a fifth larger (African marigold), 17 to 18 a plant, turned to the sky (at dusk the light comes from above: a head turned to the side gets half of it).
- **All heads**: openness (vertex colour R) at least 0.8 (`finish`): before, a full bed went out at dusk because its heads shaded each other.
- **Round 1 of the disproof** (0.45 to 1.1 m, no filter): orange read as yellow in the sun -> less green in it; periwinkle was a closed octagon -> five petals with gaps; cockscomb was folded paper -> a velvet lip in loops on a smooth flank; straw-coloured sticks under the globe amaranth -> small green bracts; neon pink of the zinnias quieter.
- **Round 2** (in the town, 8 places, day and evening beside main): the garden mixes lay on a dark rectangle like a doormat -> dug patch with a crooked round outline (`soil(oval=)`), tufts of the yard over its rim; the zinnia mix and the sunflowers lost a third of their area at 30 m -> fuller far level.

### Still weaker than the best
- Sunflowers and garden mixes change when the far level comes at 30 m (about 40 pixels wide there): worst are the dry sunflowers (31 % darker, 21 % smaller) and the zinnia mix (27 % darker, 22 % smaller).
- Heads of a full bed are mostly one photographed head on a cushion (`lite`); below 0.4 m the eye sees that. Between one in three (loose beds) and one in fifty (ring) has its petals one by one.
- Sunflower leaves are plain up close: few veins, a smooth surface.
- Dusk far from any lamp: house beds are 14 to 30 % darker than main's, which were lit flat; garden mixes beside a lantern are up to 1.41 of main (a hydrangea and pale flowers where main had a dark bush).
- Only the bench has seen them, not Unity.

### For the lead
- `variants.py` once more (`--check`: 0 twins, but the file is out of date because kits of all families changed), then `build.py --merge`.
- Views to look at: `gr_willow`, `gr_bikes`, and the places in `/home/user/pw/show/flowers/README.txt` (`main_*.png` = the same view with main's plants). `/home/user/pw/work/flowers/showall.sh` makes them again (5 minutes).

## Commands

```
PY=/home/user/bpyvenv/bin/python
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_flowers.py            # pictures (2 minutes)
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family flowers --mesh
/home/user/pw/work/flowers/mk.sh 'Tree_FlowerBed*,Plant_RingBed'        # single pieces, goes on after a failure
$PY /home/user/pw/work/flowers/town.py out.png day,evening 332.5,1.54,13.2,340,16 --ref main      # the town with the variants solved in memory (variants.json stays)
```
