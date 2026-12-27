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

## Round 2 (2026-12-25): whole

Pictures, 37 pieces, material and kit entry come from the same code; every piece was built with the limits on.

**First step for the lead: `git apply Design/AssetQuality/plants/results/flowers_variants_wish.patch`, then `variants.py`, then `build.py --merge`.** Without the patch the solver keeps the first state without twins and ignores `by`: 17 beds got a piece they must not have, among them curved ring pieces in the straight rows. The patch adds `wish_cost` per kind (default 0.4, as before; `flower_bed` sets 9). Solved with it: every bed has a piece it may have.

### The claims
| Claim | Found | Done |
|---|---|---|
| R_garden 1: all sunflowers look north | true, 40 of 40; the layout says 0 | `sun_bearings`: each plant looks east, 75 to 105 degrees by the plant; where a house or fence stands within 3 m before it, further round to the south (four plants, 130 to 140). In KINDS as `turn_by` |
| R_garden 2: cockscomb like crinkled slabs | true, in `Tree_FlowerBed_F` and `Tree_GardenMix_D` | a thick folded cushion on a fan-shaped flank, two new cells: labyrinth of ridges from above (`ce_brain`), pleats and pale scales on the side (`ce_crest`) |
| C_low 1: kerb on one side only, soil open at the end, gaps between pieces | true. Cause of the gaps: the beds 051 to 081 stand 1.2 m apart, the pieces were 1.0 m long | kerb in front and behind, a stone across at both ends of a row (own end pieces), and a second set of 1.2 m pieces (`Plant_StripLong*`) |

### Faults found by myself, same kind
1. The home beds were open at the back; 125 of 157 have no wall within 3 m behind them. Closed all round (blocks, bricks, plank, stones, tiles, kerb); `_B` and `_H` keep their earth edge on purpose.
2. Sunflower leaves were blunt, smooth and sat beside their stalk: heart shape with a point, eight pairs of veins, the stalk meets the blade.
3. Ripe sunflower heads were green behind and sat on the stem like a plate: neck bends over in an arc, tan bowl, brown paper round it.
4. Dry sunflowers had green stems: brown.
5. Zinnias looked like daisies: three rows of rays, small core. Their pink, the four-o'clocks and the globe amaranth glowed in the sun: gain 10 to 12 % lower.
6. Globe amaranth: neon green bracts, and from above a ball was a line: darker bracts, a third picture across the stalk.
7. White periwinkles all of one size: 0.74 to 1.16.
8. The dug patch of mixes and wild bed ended in a cut line: thirty crumbs over the rim.
9. The same strip piece stood twice side by side (059/060, 074/075): the pieces of a row now follow each other in a fixed order.
10. No petals on the pavement before the rows: some, few.
11. Marigold heads on stalks that did not come out of the leaves; field stones with eight corners: ten.

### Pieces
| Pieces | Triangles near / middle / far |
|---|---|
| `Tree_FlowerBed`, `_B` to `_H` (8) | 4,475-5,979 / 665-1,191 / 28-188 |
| `Plant_RingBed`, `_B` to `_F` (6), as in round 1 | 5,139-5,913 / 916-990 / 52-56 |
| `Plant_StripBed`, `_B` to `_H` (8), 1.0 m; `_G` left end, `_H` right end | 5,136-5,965 / 884-996 / 60-70 |
| `Plant_StripLong`, `_B` to `_H` (8, new), 1.2 m; `_F` left end, `_G` right end | 5,525-5,898 / 962-1,032 / 60-70 |
| `Tree_Sunflower`, `_B`, `_C` (3) | 4,455-5,911 / 541-663 / 56-66 |
| `Tree_GardenMix`, `_B`, `_C`, `_D` (4) | 6,877-7,940 / 1,351-1,822 / 54-188 |

Pictures 6.3 MB of 6.5 (BC7; size unchanged), meshes 15.0 MB as FBX (round 1: 11.4).

**Beside main** (bench, 2 m, brightness new : old; thirteen pieces measured in this round)

| | day | evening | lantern | night lamp |
|---|---|---|---|---|
| marigold bed | 0.96 | 0.85 | 1.04 | 1.08 |
| red sage `_D` | 0.66 | 0.73 | 0.79 | 0.85 |
| cockscomb `_F` | 0.72 | 0.70 | 0.78 | 0.82 |
| zinnias `_G` | 0.84 | 0.80 | 0.85 | 0.94 |
| strip, 1.2 m | 0.96 | 0.87 | 1.00 | 1.05 |
| ring | 1.17 | 1.00 | 1.23 | 1.24 |
| sunflowers | 0.74-0.83 | 0.69-0.81 | 0.87-1.04 | 0.85-1.04 |
| garden mixes `_B` `_C` `_D` | 1.10-1.43 | 0.98-1.16 | 1.12-1.38 | 1.19-1.49 |

### Still weaker than a photograph
- Cockscomb: the ridges are painted, not modelled; below 0.5 m the cushion is a little speckled.
- The far level of six beds and the hydrangea mix is 10 to 20 % higher than the near one (warning of the builder). The jump at 24 / 30 m was not measured again; round 1 had 31 % darker at worst (dry sunflowers).
- Most heads of a full bed are one photographed head on a cushion; below 0.4 m the eye sees that.
- White petals at a flat angle still burn out in full sun with the filter.
- Red sage and cockscomb beds are 15 to 34 % darker than main's marigold bed (a darker flower, not the same plant).
- `variants.py` will report one pair of twins: 009 and 015, the same strip piece 5.995 m apart (the rule says 6 m; that row has twelve middle places and six middle pieces).
- Only the bench has seen them, not Unity.

## Round 1 (history, 2026-12-25, 14:40)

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
- Views to look at: `gr_willow`, `gr_bikes`, and the places in `/home/user/pw/show/flowers/README.txt` (`main_*.png` = the same view with main's plants). `/home/user/pw/heavy.sh /home/user/pw/work/flowers/show2.sh` makes them again (7 minutes, one slot).

## Commands

```
PY=/home/user/bpyvenv/bin/python
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_flowers.py            # pictures (2 minutes)
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family flowers --mesh
/home/user/pw/work/flowers/mk.sh 'Tree_FlowerBed*,Plant_RingBed'        # single pieces, goes on after a failure
$PY /home/user/pw/work/flowers/town.py out.png day,evening 332.5,1.54,13.2,340,16 --ref main      # the town with the variants solved in memory (variants.json stays)
```
