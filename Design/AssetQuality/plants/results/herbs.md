# Family W: herbs and climbers - state

Builder's log. Orders: `../orders/herbs.md`. Modules: `Tools/world/plants/tex_herbs.py` (pictures), `Tools/world/plants/pl_herbs.py` (meshes, chunk, places). Work folder `/home/user/pw/work/herbs/`.

## Where it stands (end of round 1, 2026-12-25)

The family is whole: pictures, nine kit pieces, chunk and night places are built from the same state of `tex_herbs.py` and `pl_herbs.py`. Show folder `/home/user/pw/show/herbs/` (README.txt there).

| What | Triangles near / middle / far | Size | Places |
|---|---|---|---|
| Pictures `Plant_Herbs` 2048 x 1024, 99 cells | | 5.6 MB as BC7 (limit 6) | |
| `Tree_VineWall` ivy, `_B` yabugarashi, `_C` hekusokazura, `_D` tsuta, `_E` ivy from behind the wall, `_F` karasu-uri | 7,762 to 7,876 / 1,208 to 1,964 / 160 to 176 | 3.8 MB with the next row | 62 `vine_wall` of the layout (variants.json) |
| `Plant_GourdFlowers`, `_B`, `_C` (night scene only) | 352 to 544 / 88 to 136 / 22 to 34 | | 13 in `Layout/plants/night/herbs.json` |
| Chunk `Nature_WeedsHerbs`: 6,662 herbs, 30 climbers on fences and copings, 388 cells | 442,286 / 206,812 / 40,024 (limit 450,000 near), largest near mesh 11,592 | 44.4 MB FBX | herb_spots and climber_runs of `pl_spots.py` |

Vine walls beside main's at 2 m (new : main, `bench.py`; target by day 0.9 to 1.1, beside lamps 1.0 to 1.4; before this part by day 0.71 to 0.85):

| | ivy | _B | _C | _D | _E | _F |
|---|---|---|---|---|---|---|
| day | 0.93 | 0.90 | 0.86 | 0.94 | 0.84 | 0.85 |
| evening | 0.89 | 0.92 | 0.89 | 0.89 | 0.87 | 0.90 |
| lamp | 1.32 | 1.28 | 1.24 | 1.29 | 1.34 | 1.24 |
| lantern | 1.38 | 1.29 | 1.28 | 1.33 | 1.39 | 1.20 |

### Last part: faults found by myself, and the repair
Round one: (1) climbers by day too dark: pictures of the climbers 8 to 16 % lighter (`VINES` in `tex_herbs.py`), `inside` 0.42 -> 0.62; more would burn beside lanterns. (2) Hanging masses had straight sides and a cut lower edge: no shoot is piled up at the end of a piece (`at()` in `curtain`), 2 to 6 single long shoots with small leaves hang
out of the edge (`trail`). (3) Every ivy on a coping was the same bib: five forms (`COPING`).
Round two: (1) behind the wires of the fence at the crossing hung a flat dark sheet with straight edges (picture of leaves with no leaf before it): such a picture stays only where a net of points finds leaves on both sides (`under(cover=)`). (2) At 30 m the far level was 14 to 30 % lighter than the middle one by day: now +5 to +19 % by day,
-11 to -14 % in the evening, 0 to +5 % under a lamp (`with_wall(most=)`; the pictures of the far level shade nothing in the sun, so both cannot be 0). (3) `Tree_VineWall_B` had fallen into the plain level (4,276 triangles): fill smaller, 7,866.

### Still weaker than the best
- By day `_C`, `_E`, `_F` stay at 0.84 to 0.86 of main (real shade of leaf on leaf). Walls that are in shade by day, and walls away from lamps in the evening, are one dark green body with little contrast (`near_wall_day.png`, `wall_evening.png`); main is no better there.
- The change from the middle to the far level of a climber at 30 m shares 49 to 71 % of the outline: seen when looking for it.
- `gr_rail_verge` in the evening: main has white umbels at the near left of the verge, ours is green there (goldenrod before its flowers, right for August).
- Not judged in the engine: no Unity run. The fence climbers have no measured change of level of their own (only looked at from 0.8, 2.2 and 14 m).

### For the lead
- Unity import of the nine pieces, the pictures and the chunk; the night places need the night scene (`results/unity.md`).
- `CARD_CLIMBERS = False` in `nature_border.py`: the old climbers and ivy of main are off, all 23 runs are in the new chunk.

## Commands

```
PY=/home/user/bpyvenv/bin/python; cd /home/user/HorrorGame
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_herbs.py                                   # pictures, 1 minute
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family herbs --mesh | --chunks      # kit pieces, chunk
$PY Tools/world/plants/build.py --family herbs --places                                      # night flowers, after variants.py
$PY /home/user/pw/work/herbs/count3.py                                                       # near / mid / far triangles of the herbs by tier, without a build
bash /home/user/pw/work/herbs/show.sh                                                        # show folder, 7 minutes
/home/user/pw/work/herbs/ratio.sh out --light day,evening,lamp,lantern --dist 2              # vine walls beside main
$PY /home/user/pw/work/herbs/rv.py | near.py 1.6 9 | lampnear.py 1.7 9                       # cameras: every climber of the chunk, densest herbs beside the walk, herbs beside lamps
/home/user/pw/work/herbs/tw.sh day,evening out 2 "gr_lane_lot;gr_rail_verge" --ref main     # several town views in one run
$PY /home/user/pw/work/herbs/try.py [piece]                                                  # triangles of every level, no export
python3 /home/user/pw/work/herbs/vw.py 020,045 day,evening b/x.png 1.9 0.4 [bench arguments]     # vine walls 020 and 045 of the layout at their places in the town
```

## Decisions (for the lead to number)

- One picture set and one material `IW_Plant_Herbs` for all herbs, climbers, stems, flowers: one draw call per chunk cell; stems are tubes with a strip of the same picture.
- `vine_wall` pieces are made for a wall of 1.40 m; `Piece(height=1.40)` (new, optional, `pl_common.py`) writes that as `model_height`, because the plants rise above their wall. `scale_clamp` 0.56 to 1.3 (0.7
  before), so a vine on a 0.8 m wall is a small vine and no longer stands over it.
- Species by piece: `Tree_VineWall` ivy from the foot, `_B` yabugarashi, `_C` hekusokazura in flower, `_D` tsuta, `_E` ivy from behind the wall, `_F` karasu-uri with green fruits (its flowers open at night only).
- Three levels are the same plant: level 0 every leaf as bent geometry, level 1 half of the leaves as kites and larger, level 2 pictures of patches at the centres of the same leaves.
- The light behind a climber: `with_wall()` puts the wall into the openness measurement, so leaves near the wall are dark.

## Tried and dropped

- Generated palmate leaves (library "ivy") show crossing veins: the ivy leaves are the CC0 scans of `leaves.scan_leaf`; tsuta and karasu-uri have own half outlines with veins from the foot.
- Library "skunkvine": wrong foot (arrow with hollow sides): own outlines, broad and narrow form.
