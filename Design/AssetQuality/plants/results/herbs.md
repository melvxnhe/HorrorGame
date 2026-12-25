# Family W: herbs and climbers - state

Builder's log. Orders: `../orders/herbs.md`. Modules: `Tools/world/plants/tex_herbs.py` (pictures), `Tools/world/plants/pl_herbs.py` (meshes, chunk, places). Work folder `/home/user/pw/work/herbs/`.

## Where it stands (round 1B)

1. **Pictures** `Plant_Herbs` 2048 x 1024 (5.6 MB as BC7): green leaves raised to the brightness of main's climbers (table `MEAN` in `tex_herbs.py`; ivy 0.198 -> 0.27), G / R 1.2 to 1.5 so that lanterns do not turn them gold. Done.
2. **Wall pieces** (`vine_wall`, 62 places): six pieces rebuilt: `Climber.fill()` closes the mat with larger leaves (small and light at the rim), `Climber.under()` lays pictures of leaves behind them. Twice the covered area, day 0.77-0.85 of main at 2 m
   (the rest is real shade of leaf on leaf; no field of the material changes it), lantern 1.1-1.3.
3. **Chunk** `Nature_WeedsHerbs`: near meshes by the distance to the ways of the player (`detail()`): 0 bent leaves beside the walks and lamps, 3 plain leaves beside roads near a walk, 4 light ones beside other roads, 1 and 2 cards beyond.
   6662 plants, 30 climbers, 388 cells: 448,142 / 205,614 / 40,000 triangles (limit 450,000 near), largest near mesh 11,496, 44.6 MB (was 1,071,446 and 97 MB). White fleabane raised (larger looser heads, share on lots and railway).
4. **Night flower** `Plant_GourdFlowers` (352 / 88 / 22): lace stars of karasu-uri in the frame of `Tree_VineWall_F`. `--places` writes them to `Assets/Iwatsuki/Layout/plants/night/herbs.json` (11 places), which the engine reads in the
   night scene only. `wall_choice()` takes the pieces of `variants.json`, and solves the vine walls itself while that file is older than the six pieces (same result as the full run, 62 of 62).
5. **Old climbers** in `nature_border.py` off behind `CARD_CLIMBERS = False` (23 of 23 runs and all herb spots unchanged).
6. Next: two rounds of self-disproof, show folder, milestone commit of pictures and FBX.

## Commands

```
PY=/home/user/bpyvenv/bin/python; cd /home/user/HorrorGame
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_herbs.py                                   # pictures, 1 minute
/home/user/pw/heavy.sh $PY Tools/world/plants/build.py --family herbs --mesh | --chunks      # kit pieces, chunk
$PY Tools/world/plants/build.py --family herbs --places                                      # night flowers, after variants.py
$PY /home/user/pw/work/herbs/count3.py                                                       # near / mid / far triangles of the herbs by tier, without a build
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
