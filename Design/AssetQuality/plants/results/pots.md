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

## State (round 1b, 2026-12-25)

All 38 pieces exist (10 groups at doors, 14 single places, 3 green curtains, 11 crop rows). Round 1b so far:
- **Sprays**: cells with several leaves (`tomatoC0/1`, `nasuC`, `mameC`, `hibiC`, `goyaC`, `asagaoC`, `kyuriC`, `vincaCW/CP`, `mariC`) are bent like shells and make the body of a plant (`pots_plants.inner`); single leaves stand only at the outline. Level 1 keeps the sprays.
- **Brightness**: `tex_pots.LIFT` (green leaves), `pots_ware.GAIN` (white boxes, faded planters, poles, soil), material `inside` 0.50, `trans` 0.75, `bend` 0.5 in rows and curtains.
- **Strong plants**: `ajisai_big`, `ajisai_rose`, `hibi_a/b` (red hibiscus), `olea_a` (oleander), `vinca_row/roww`. Every group has at least one.
- Atlas: `SPLIT` 1712; far pictures 78 % of the old size. The far part has room for about 15 more plants, the leaf part is full (a new cell means shrinking another).

Against main at 2.2 m (`/home/user/pw/work/pots/b.sh`): see the table at the end of this file.
