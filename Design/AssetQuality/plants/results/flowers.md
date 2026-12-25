# Plants: flowers (family F)

State file for a successor; written after every finished piece. Work folder `/home/user/pw/work/flowers/`, pictures `/home/user/pw/show/flowers/`.

| File | What |
|---|---|
| `Tools/world/plants/tex_flowers.py` | set `Plant_Flowers` (2048 x 1024, 5.6 MB as BC7): 109 cells of leaves, petals, heads + 11 pictures of whole plants for the far level |
| `Tools/world/plants/cells/Flowers.json` | places and true sizes of the cells: `atlas.load_cells("Flowers")` |
| `Tools/world/plants/pl_flowers.py` | meshes, materials, kit, places |

## For the trees builder: blossom of the crape myrtle (サルスベリ)

Set `Flowers`, material `IW_Plant_Flowers` (or your own `leaf_material(..., "Flowers")`), cells at fixed places in the upper left corner; they will not move:

| Cell | What | Size | px per metre |
|---|---|---|---|
| `crape_a` | full panicle with a side branch, open flowers, few buds | 0.18 x 0.21 m | 1069 |
| `crape_b` | slimmer panicle, more buds | 0.135 x 0.19 m | 1186 |
| `crape_young` | tip in bud, few flowers, berries | 0.086 x 0.143 m | 1122 |
| `crape_petals` | fallen petals seen from above (ground, car roofs, gutter) | 0.09 x 0.06 m | 1067 |

Foot of the stalk at x = 0, y = 0 of the cell. Mix about 5 : 3 : 2. Load: `cells = atlas.load_cells("Flowers"); cells["crape_a"].card(nu, nv)`.

## Commands

```
PY=/home/user/bpyvenv/bin/python
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_flowers.py            # pictures (1 to 2 minutes)
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family flowers --mesh
```
