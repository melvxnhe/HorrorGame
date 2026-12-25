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

## State

| Piece | State |
|---|---|
| `Tree_PottedCluster` (group at the door) | first version stands |
| all others | next |
