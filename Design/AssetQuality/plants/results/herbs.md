# Family W: herbs and climbers - state

Builder's log. Orders: `../orders/herbs.md`. Modules: `Tools/world/plants/tex_herbs.py` (pictures), `Tools/world/plants/pl_herbs.py` (meshes, chunk, places). Work folder `/home/user/pw/work/herbs/`.

## Where it stands (end of round 2, 2026-12-25)

Pictures, nine kit pieces, chunk and night places are built from one state of `tex_herbs.py` and `pl_herbs.py`. Show folder `/home/user/pw/show/herbs/` (README.txt there). Everything below was judged on the bench (`bench.py`), nothing in the engine.

| What | Triangles near / middle / far | Size | Places |
|---|---|---|---|
| Pictures `Plant_Herbs` 2048 x 1024, 103 cells | | 5.6 MB as BC7 (limit 6) | |
| `Tree_VineWall` ivy, `_B` yabugarashi, `_C` hekusokazura, `_D` tsuta, `_E` ivy from behind the wall, `_F` karasu-uri | 7,696 to 7,824 / 1,054 to 1,954 / 160 to 176 (limit 8,000 / 2,000 / 300) | | 62 `vine_wall` of the layout (variants.json) |
| `Plant_GourdFlowers`, `_B`, `_C` (night scene only) | 352 to 544 / 88 to 136 / 22 to 34 | | 13 in `Layout/plants/night/herbs.json` |
| Chunk `Nature_WeedsHerbs`: 6,662 herbs, 30 climbers on fences and copings, 380 cells | 446,633 / 202,562 / 40,024 (limit 450,000 near), largest near mesh 16,307 | 41.5 MB FBX | herb_spots and climber_runs of `pl_spots.py` |

Vine walls beside main's at 2 m (new : main, `ratio.sh`; aim by day 0.9 to 1.1, beside lamps 1.0 to 1.4):

| | ivy | _B | _C | _D | _E | _F |
|---|---|---|---|---|---|---|
| day | 0.80 | 0.90 | 0.85 | 0.94 | 0.77 | 0.76 |
| shade | 0.86 | 1.04 | 1.03 | 0.97 | 0.85 | 0.92 |
| lamp | 1.30 | 1.36 | 1.26 | 1.43 | 1.41 | 1.09 |
| lantern | 1.46 | 1.41 | 1.31 | 1.53 | 1.54 | 1.07 |

### Round 2: the claims (`disprove/r1/R_low.json` herbs 1 to 7, `C_low.json` herbs 1 and 2)

| Claim | Cause | What was done | Proof (show folder) |
|---|---|---|---|
| R1, C2: karasu-uri leaves are kites folded once, no notch, no stalk, no vine | the leaves near the eye were two to four triangles over a drawn leaf; leaves that fill gaps had no stalk; thin stems were strips and vanished on edge | leaf outline with an open notch, shallow lobes and teeth in the picture; mesh of 12 / 8 / 4 triangles that never cuts the outline (`hold`), soft trough and waved rim instead of the crease; every leaf hangs on a stalk or twig that reaches the next stem (`reach_for`); stems are tubes of at least 1.1 mm; tendrils | `near_fence_day`, `fence_day` |
| R2: the same under the evening lamp, pale mint, all equally bright | pale undersides let through too much, every leaf cell had the same mean | undersides darker and warmer, light and dark leaves within a species, each leaf with its own share of light (`speckle`) | `evening`, `near_fence_evening` |
| R3: night flower is a woolly ball without the star | two full pictures of the flower crossed: ten petals under white wool | five broad petals in front (`gfl`), a ring of thin threads behind (`gthr`) | `near_fence_night`, `night` |
| R4: loose triangles beside the post, leaves over the road | leaves were pushed out of the cleared strip, their stems stayed | stems, leaves, stalks and flowers are held in the strip together; a shoot winds round the post (`twine`) | `near_lot_day` |
| R5: ivy as equal yellow-green kites, cut off straight, no stems | the mat ended at the end of its piece | ragged end with single shoots that run on along the coping (`run_out`), leaves at the ends look out (`sideways`), darker and cooler ivy with a sheen of sky, mixed sizes | `day`, `near_ivy_day` |
| R6: fleabane is perfect | one picture of a fresh head | 48 % open (a third of these tired, with gaps and lilac), 17 % in bud, 35 % brown | `near_lot_day` |
| R7: yabugarashi on a shaded wall is one black-green body | inner leaves lost nearly all light, all leaves equal | least light for inner leaves (`lighten`), own share of light for every leaf, lighter umbels | `near_wall_day`: single leaves can be told apart, the wall stays dark because the place is |
| C1: kudzu at the railway, lower two thirds a dark blot | flat dark picture close behind the leaves, light measured as in a bush | that picture is gone on board fences, `lighten`, leaf tones spread by 25 to 30 % | `rail_day` |

### Round 2: faults of the same kind found by myself, and repaired

1. The night flower had ten petals from the front (see R3).
2. Small leaves of dokudami, mugwort, commelina and the kudzu runner on the ground were kites too: flat pictures with their true outline now (`TINY`).
3. All leaves that fill gaps in a mat had no stalk, on every climber.
4. Stems of climbers were flat strips and vanished from the side.
5. No tendrils on karasu-uri and yabugarashi.
6. Seen along the fence, the ends of a mat were only leaf edges (lines): leaves there turn outward.
7. Leaves of three and five lost single leaflets where triangles were short: such a leaf stays or goes as a whole.
8. The winding shoot at the post had corners: more points, no thinning of helixes.
9. Bare dark stem ends stood 3 to 12 cm above the leaves of dokudami, mugwort, goldenrod, horseweed and pokeweed: the last leaf sits on the tip and is the last to be left out.
10. Goldenrod was thinnest at the top, where the real one is densest: leaves closer together and upright round the tip.
11. In the lighter form of the tall weeds one stem was black by day (picture whose light came from the side): lit from the sky like its leaves.
12. All mats of ivy and gourd had one mean brightness for young and old leaves: MEAN of the pictures spread.

### Still weaker than a photograph
- A climber on a wall that lies in shade by day, or away from a lamp in the evening, is still low in contrast (`near_wall_day`, `wall_evening`). The place gives it about 20 of 255.
- Leaves are at most 12 triangles: from under 0.4 m the edge of a karasu-uri leaf shows straight stretches in side view.
- Oxalis and clover mats are small cards on one picture: flat when seen from a crouch.
- The change from the middle to the far level of a climber (from 24 m) can be seen when looking for it.
- `gr_rail_verge` in the evening: main has white umbels at the near left of the verge, ours has only green weeds there.

### For the lead
- Unity import of the nine pieces, the pictures and the chunk; the night places need the night scene (`results/unity.md`).
- The cells of `Plant_Herbs` moved in commit f29d24aa. Whatever carries herbs from this picture and was built before must be built again: grass pieces and chunks with herbs (`pl_grass.py` through `pl_herbs.template`), the mound chunk with ivy (`pl_mound_wood.py` through `pl_herbs.Climber`).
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
bash /home/user/pw/work/herbs/all.sh n                                                       # kit pieces, chunk, places in one go; logs *_n.log
bash /home/user/pw/work/herbs/bg.sh day out "x,eye,z,bearing,down;..."                       # town views, single pictures in tw_out/
$PY /home/user/pw/work/herbs/kinds.py 1.0 0.9 7 doku,mug                                     # one camera per kind of herb, distance, eye, seed
$PY /home/user/pw/work/herbs/bed.py [0.45]                                                   # test piece Plant_TW: every herb side by side (share of leaves); delete it from Assets/Iwatsuki/Art/Kit afterwards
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
