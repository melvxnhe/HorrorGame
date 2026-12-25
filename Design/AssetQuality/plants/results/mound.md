# Plants: mound wood (family M)

State file for a successor; written after every finished piece. Work folder `/home/user/pw/work/mound/`, pictures `/home/user/pw/show/mound/`.

| File | What |
|---|---|
| `Tools/world/plants/tex_mound.py` | set `Plant_Mound` (1024 x 1024, 2.7 MB as BC7 with mips, both pictures): culms of five ages, bamboo plumes, ferns, sasa, aoki, yatsude, palm fan, litter, sticks, sheath |
| `Tools/world/plants/pl_mound.py` | material `IW_Plant_Mound`, makers of one culm (`Culm`, `culm_wood`, `culm_leaves`), small plants, light in the wood (`Fog`), kit pieces |
| `Tools/world/plants/pl_mound_wood.py` | puts `Nature_MoundTrees` together in cells (`chunks(lay)`) |

## State

| Piece | State |
|---|---|
| `Tree_Bamboo`, `_B`, `_C` | done: 14,600 / 1,962 / 544 / 218 triangles (11 culms), 12,252 (9 culms, two dead, two leaning), 15,540 (12 culms) |
| Small plants, floor | next |
| Trees, cells of the mound | after that |

## Commands

```
PY=/home/user/bpyvenv/bin/python
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_mound.py [cells]      # pictures, about 15 s
/home/user/pw/heavy.sh $PY /home/user/pw/work/mound/pieces.py [names]   # kit pieces without build.py's merge (the shared nature_baked_ids.json stays as it is)
/home/user/pw/work/mound/views.sh OUTDIR day,evening,night [views]      # the mound in the town through the bench; before: work/mound/base/
```
