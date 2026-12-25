# Plants: pots, green curtains, vegetables (family P)

State file for a successor; written after every finished piece. Work folder `/home/user/pw/work/pots/`, pictures `/home/user/pw/show/pots/`.

| File | What |
|---|---|
| `Tools/world/plants/pots_ware.py` | wear atlas `Plant_PotWare` (1024 x 1024, colour only, 1.4 MB as BC7): 47 cells of clay, glaze, plastic, polystyrene, concrete, wood, earth; from CC0 scans in `src/potware.npz` |
| `Tools/world/plants/tex_pots.py` | leaf atlas `Plant_Pots` (2048 x 1024, colour + surf, 5.6 MB as BC7): left of x = 1628 leaves, stems, flowers, fruit; right of it pictures of whole plants for level 2 |
| `Tools/world/plants/pots_mesh.py` | records of leaves, blades, stems, fruit, written per level; vessels (loft, box, pole) |
| `Tools/world/plants/pots_plants.py` | the species as they stand in mid-August; `ARCH` = the plants that exist |
| `Tools/world/plants/pots_things.py` | pots, boxes, blocks, planks, cans, hose, litter; class `Group` |
| `Tools/world/plants/pl_pots.py` | the pieces, materials, kit |

Three materials for the whole family: `IW_PlantPots_Leaf` (IW/Foliage), `IW_PlantPots_Matt`, `IW_PlantPots_Shine` (Standard, one picture).

## Commands

```
PY=/home/user/bpyvenv/bin/python
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_pots.py                       # all pictures (1.5 minutes); parts: ware | leaves | far | names of cells
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family pots --mesh     # meshes and kit
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family pots --only Tree_PottedCluster
```
A new plant in `ARCH` needs `tex_pots.py far` before its first build. A group over its triangle limit leaves out leaves by itself and says so.

## State (round 1, last part, 2026-12-25)

All 40 pieces exist (10 groups at doors, 16 single places, 3 green curtains, 11 crop rows). After any change of `CELLS` the leaves move: `tex_pots.py leaves far`, then all meshes.
- **Sprays**: cells with several leaves (`tomatoC0/1`, `nasuC`, `mameC`, `hibiC`, `goyaC`, `asagaoC`, `kyuriC`, `vincaCW/CP`, `mariC`, `oliveC`) are bent like shells and make the body of a plant (`pots_plants.inner`); single leaves stand only at the outline. Level 1 keeps the sprays.
- **Brightness**: `tex_pots.LIFT` (green leaves), `pots_ware.GAIN` (white boxes, faded planters, poles, soil), material `inside` 0.50, `trans` 0.75, `bend` 0.5 in rows and curtains.
- **Strong plants**: `ajisai_big`, `ajisai_rose`, `hibi_a/b` (red hibiscus), `olea_a` (oleander), `vinca_row/roww`. Every group has at least one.
- **Oleander** (order of round 1C): bush of 0.86 m instead of 1.12 m, wider, denser leaves, pot 41 cm instead of 34 cm.
- **Olives** `Tree_Potted_14/15`: the layout has two "potted olive by the cafe door"; the draw gave a dying tomato and three old pots there. `KINDS["potted"]["by"]["note"]` now names the olives for these two places: **needs one run of `variants.py`** (lead).
- Chrysanthemums fuller, stalks of the palm fans visible, white pots and a white periwinkle in the group of the old house, light planters under the bitter melon.
- Cover at the change of level: what the triangle limit takes from level 1 in number comes back in size (`pots_mesh.write`); climbers, tomatoes and taro are excepted.
- White boxes and pots 10 % lighter; jade and tired tomato leaves greener (they turned gold beside a warm lamp).

Work scripts in `/home/user/pw/work/pots/`: `all.sh` (pictures, meshes, levels, show folder), `show.sh`, `table.sh` (pieces beside main), `lit.py` (the best lit pots of the town with a view for each), `near.sh`, `town.sh`.

## Table (build of 2026-12-25 14:21; brightness new : main at 2.2 m, filter on)

Single pots are measured against main's `Tree_Potted_0` and groups against main's `Tree_PottedCluster`: other plants, so the number says how light a piece is, not which is better.
Medians: PottedCluster: day 0.84, evening 0.85, lantern 0.96; Potted_: day 1.35, evening 1.21, lantern 1.45; GreenCurtain: day 0.91, evening 0.81, lantern 1.35; CropRow: day 1.31, evening 0.90, lantern 1.12.

| Piece | What | Triangles 0 / 1 / 2 | Height m | day / evening / lantern |
|---|---|---|---|---|
| `Tree_PottedCluster` | at the door: hydrangea after bloom in a blue pot, geranium, fish box of onions, one dead, empties | 7807 / 1584 / 132 | 0.89 | 0.89 / 0.86 / 0.96 |
| `Tree_PottedCluster_B` | tomatoes and egg-plant in a fish box and a tin, stakes, bucket of water | 5649 / 1583 / 111 | 1.22 | 0.81 / 0.85 / 0.93 |
| `Tree_PottedCluster_C` | plank on two blocks with a row of small pots, red hibiscus beside it | 6737 / 1527 / 213 | 0.91 | 0.85 / 0.85 / 0.96 |
| `Tree_PottedCluster_D` | row of blocks as a shelf, chrysanthemums on stakes, hibiscus | 7367 / 1579 / 215 | 0.86 | 0.82 / 0.83 / 0.94 |
| `Tree_PottedCluster_E` | fish boxes askew on a plank: onions, chives, perilla | 6947 / 1563 / 170 | 0.65 | 0.97 / 0.94 / 1.08 |
| `Tree_PottedCluster_F` | stacks of empty pots, bucket of poles, hose, watering can | 5414 / 1596 / 208 | 0.95 | 0.89 / 0.81 / 0.96 |
| `Tree_PottedCluster_G` | old house: lady palm in the blue pot, kumquat, fern, omoto | 6688 / 1541 / 151 | 1.34 | 0.83 / 0.79 / 0.94 |
| `Tree_PottedCluster_H` | crate as a table, geranium, egg-plant in a fish box | 7973 / 1530 / 154 | 0.83 | 0.83 / 0.86 / 0.95 |
| `Tree_PottedCluster_I` | oleander in the big pot, box of pink periwinkle, marigold: watered twice a day | 7933 / 1582 / 182 | 1.09 | 0.79 / 0.83 / 1.04 |
| `Tree_PottedCluster_J` | two long boxes of white periwinkle and marigold, hydrangea and hibiscus behind | 7528 / 1561 / 121 | 0.85 | 0.85 / 0.86 / 1.05 |
| `Tree_Potted_0` | three pots: geranium, white periwinkle, money tree | 2973 / 644 / 75 | 0.59 | 1.28 / 1.21 / 1.49 |
| `Tree_Potted_1` | salmon planter full of pink periwinkle | 1784 / 533 / 34 | 0.48 | 1.47 / 1.29 / 1.96 |
| `Tree_Potted_2` | blue school pot, morning glory on rings | 2042 / 625 / 34 | 1.10 | 1.36 / 1.19 / 1.41 |
| `Tree_Potted_3` | planter with a bar and strings, morning glory | 1802 / 584 / 18 | 1.00 | 1.41 / 1.21 / 1.53 |
| `Tree_Potted_4` | aloe in a brown glazed pot | 2213 / 390 / 38 | 0.62 | 1.23 / 1.10 / 1.30 |
| `Tree_Potted_5` | lady palm in a blue glazed pot | 2002 / 340 / 22 | 1.11 | 1.17 / 1.11 / 1.23 |
| `Tree_Potted_6` | fish box: onions, chives, perilla | 2994 / 675 / 38 | 0.55 | 1.66 / 1.53 / 1.78 |
| `Tree_Potted_7` | spider plant on a block, stacks of empty pots | 2420 / 542 / 75 | 0.47 | 1.32 / 1.29 / 1.37 |
| `Tree_Potted_8` | three pots of chrysanthemums on stakes | 2998 / 676 / 75 | 0.77 | 1.16 / 1.13 / 1.24 |
| `Tree_Potted_9` | hydrangea after bloom, omoto | 2841 / 606 / 41 | 0.92 | 1.34 / 1.34 / 1.53 |
| `Tree_Potted_10` | tomato that dies from below, bucket of water | 2398 / 627 / 59 | 1.11 | 1.19 / 1.11 / 1.21 |
| `Tree_Potted_11` | a dead one, one full of weeds, the watering can | 1726 / 579 / 92 | 0.60 | 1.44 / 1.20 / 1.32 |
| `Tree_Potted_12` | red hibiscus on a cane, marigold | 2687 / 674 / 53 | 0.98 | 1.36 / 1.29 / 1.56 |
| `Tree_Potted_13` | oleander in a blue glazed pot | 2963 / 686 / 22 | 1.14 | 1.17 / 1.17 / 1.40 |
| `Tree_Potted_14` | olive in a pale pot (the cafe door) | 1634 / 316 / 22 | 1.37 | 1.53 / 1.39 / 1.69 |
| `Tree_Potted_15` | olive in a pale pot, its neighbour | 1450 / 292 / 22 | 1.34 | 1.59 / 1.42 / 1.71 |
| `Tree_GreenCurtain` | morning glory on a net, closed in the evening | 7401 / 1565 / 87 | 2.27 | 0.88 / 0.78 / 1.23 |
| `Tree_GreenCurtain_B` | bitter melon on a net, fruit, straw on the planters | 7797 / 1569 / 54 | 2.36 | 0.91 / 0.81 / 1.35 |
| `Tree_GreenCurtain_C` | bitter melon, half a net full, fish boxes | 7928 / 1553 / 100 | 2.25 | 0.99 / 0.87 / 1.38 |
| `Tree_CropRow` | tomatoes on a frame, dying from below | 7984 / 1710 / 36 | 1.87 | 0.98 / 0.88 / 1.12 |
| `Tree_CropRow_D` | tomatoes, more of them dead | 7212 / 1780 / 36 | 1.84 | 1.13 / 0.92 / 1.10 |
| `Tree_CropRow_B` | egg-plants on stakes | 5835 / 1532 / 67 | 1.03 | 1.31 / 0.86 / 0.99 |
| `Tree_CropRow_E` | egg-plants cut back for autumn | 3675 / 688 / 67 | 1.03 | 1.42 / 0.90 / 0.99 |
| `Tree_CropRow_C` | cucumbers on a net, nearly over | 6785 / 1606 / 16 | 1.92 | 1.00 / 0.78 / 1.34 |
| `Tree_CropRow_Taro` | taro | 6242 / 1800 / 36 | 1.06 | 1.46 / 0.90 / 1.15 |
| `Tree_CropRow_Taro_B` | taro, lower | 6098 / 1758 / 36 | 1.16 | 1.51 / 0.92 / 1.29 |
| `Tree_CropRow_Okra` | okra, flowers shut | 5756 / 1739 / 44 | 1.31 | - / - / - |
| `Tree_CropRow_Negi` | leeks | 5282 / 1483 / 64 | 0.66 | - / - / - |
| `Tree_CropRow_Imo` | sweet potatoes | 5652 / 1109 / 18 | 0.35 | - / - / - |
| `Tree_CropRow_Mame` | green soya | 5412 / 1039 / 48 | 0.63 | - / - / - |

Pictures 7.0 of 7 MB (BC7 with mips: leaves 5.6, wear atlas 1.4). Kit files 12.2 MB for 40 pieces.

## What I could still see (own disproof, two rounds)

1. Groups are darker than main's in the open dusk (white cubes and orange balls of main shine there); in the pool of a lamp they are level.
2. Hydrangea (`Tree_Potted_9`) loses 21 % of its cover and gets 14 % lighter at 9 m; tomato rows lose 19 to 27 % at 28 m; the far picture of the oleander is wider than the plant at 24 m.
3. Morning glories keep some flowers open at dusk; botanically they are shut (kept on purpose: the curtain needs its colour by day, one mesh serves all times).
4. Beside the strong warm lantern (2 m) the curtains are an even yellow-green, 1.2 to 1.4 of main; none of the town's six stands that close to one.
5. Not measured against main: okra, leeks, sweet potatoes, green soya (main has no such rows).

Not mine, seen at the cafe door: a loose tuft of weeds lies on the clean tiles in front of the sign (`town_cafe.png`, right of the sign): herbs or grass.
