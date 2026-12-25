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
Their brightness was left as it was (0.6 of daylight colour); all other petals of the set were raised by about 1.5 (`GAIN` in `tex_flowers.py`). If the blossom is too dark on the tree: `color=(1.45, 1.5, 1.45)` in your material.

## Second part of round 1 (after ROUND1B): state

- **Brightness**: petals x 1.4 to 1.8, leaves x 1.1 / 1.29 / 1.12 (mean 62, 88, 37; G : R 1.35 to 1.45), edging x 1.36.
- **Full beds**: every plant now carries its heads on its whole outline (`Plant.crown`): 11 to 17 a plant instead of 3 to 6; every fourth head has its petals one by one, the others are the photographed head on a cushion of 30 triangles (`lite`).
- **The town's own beds**: `Plant_RingBed*` (6, ring at the willow, 18 degrees each, kerb outside and inside), `Plant_StripBed*` (8, the straight rows of 6 to 16 beds at the plaza and the streets: orange, yellow, red sage).
  `KINDS["flower_bed"]["by"]["id"]` names for every bed of the layout which pieces may stand there; `variants.py` then leaves 0 twins and gives every bed what it wants (tested in memory with `/home/user/pw/work/flowers/town.py solve`).

## Commands

```
PY=/home/user/bpyvenv/bin/python
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_flowers.py            # pictures (2 minutes)
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family flowers --mesh
/home/user/pw/work/flowers/mk.sh 'Tree_FlowerBed*,Plant_RingBed'        # single pieces, goes on after a failure
$PY /home/user/pw/work/flowers/town.py out.png day,evening 332.5,1.54,13.2,340,16 --ref main      # the town with the variants solved in memory (variants.json stays)
```
