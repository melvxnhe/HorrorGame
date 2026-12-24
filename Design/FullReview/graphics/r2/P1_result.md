# P1 result: light of the town (graphics loop, round 2)

Branch `fr/p1`. Pictures before | after (JPEG 85, 640x360 each, with the filter): `/home/user/fr_work/graphics/r2/P1/<view>_<evening|night>.jpg`; `_after` = a new camera without an old picture. Quick bakes of cut-down copies of the town, 26 m on each side of the two walk routes.
No other package of round 2 is in these pictures.

## What is built

| Place / fault (R2_PLAN) | State | What it is |
|---|---|---|
| moon shadows on the junction, red knife edges on the walls at dusk | built (FR-290) | sun and moon are Baked and wide (`skyAngle` 32 / 7 degrees); a second Baked light `SkyGlow` is the bright side of the sky. Walls between two lamps have a light and a dark side now, the retaining wall carries the afterglow |
| pools like discs | built (FR-291) | light-baker delegate `IwWorldBakeLights.cs`: the cones of the street lamps run out softly (`LampInner` 0.3) |
| shrine gate and steps | built (FR-292) | wooden lantern with paper windows (献灯, "votive light") at the foot of the steps and beside the gate; at the hall a light in P6's paper lantern |
| plaza floor, bicycle stands | built (FR-292) | round lamps in every second bay of the canopy (nine, four burn at night), posts at the bicycle stands, at two benches and in the middle of the square |
| doll shops at night | built (FR-292) | one bulb under an enamel shade at two shops, burns all night |
| railway fence | built (FR-292) | relay cabinet with a small lamp on its mast behind the fence, before the dark stretch of the retaining wall |
| `li_lamp` wall | built | the lane lamps with their soft rim and the wide sky light reach it |
| café tint on far houses, evening and day (FR-266) | built (FR-294) | `GameAssembler.CafeMirror.cs`, check in the build gate for all three town scenes |
| light lab | built | `IwWorldBuilder.LabBatch`: many tries of the light in one Editor run, on cut-down copies of the scene or on the whole town (LIGHTING.md 18); turns every value of the balance block and the sky |
| store sign at night | nothing to do | 49.9 of 255 in `li_store`: reads as lit, not burnt (the night emission of round 1 did it) |
| light from house windows | **dropped** | built, compared, taken out: at most 3 of 255 on the ground, less than the noise of a quick bake |
| enamel shade at the shrine hall | **replaced** | P6 hangs a paper lantern there; my entry is only its light (`"bare": true`) |
| `in_yard` at night | P7's | lit in the open café (P7's `back_lamp`, `yard_lamp`), black in the closed one; see Asks |

## Numbers

Mean of the picture, before -> after (of 255; the after pictures are quick bakes):

| View | evening | night |
|---|---|---|
| shrine steps `gr_shrine_steps` | 4.2 -> 24.0 | 5.1 -> 19.1 |
| shrine gate `gr_shrine_gate` | 4.7 -> 14.9 | 4.6 -> 12.3 |
| bicycle stands `gr_bikes` | 15.6 -> 30.9 | 11.7 -> 21.5 |
| doll shop `st_shop_doll` | 39.5 -> 45.8 | 3.8 -> 9.2 |
| doll shop `li_shopfront` | 29.3 -> 40.6 | 4.3 -> 7.9 |
| retaining wall `st_mound_wall` | 35.6 -> 37.5 | 16.7 -> 21.4 |
| railway fence `gr_rail_verge` | 29.0 -> 30.5 | 14.5 -> 17.0 |
| junction `li_junction` | 40.2 -> 25.7 | 16.2 -> 13.8 |
| lane without a lamp `st_lane_dark` | 20.4 -> 13.1 | 7.0 -> 6.1 |
| plaza `li_plaza` (the middle stays dark on purpose) | 21.6 -> 19.6 | 11.9 -> 10.5 |

Cost: `Light_Fittings.fbx` has 3 742 triangles in 11 objects (252 to 420 each, one per place, so what is out of sight costs nothing), 10 small materials, one picture of 256 x 160 (paper): about +0.1 MB of texture memory.
No new run-time light; two Realtime lights less (sun and moon: no shadow map at dusk and at night). Counted with `IwDrawCount` in the evening scene, 36 fixed views: at most +0.6 % triangles (3 742) and +1.4 % draws (+17 of 1 216 at `st_shop_doll`; +40 of 6 660 at `gr_mound_foot`) in the frustum, nothing in 8 views.
Light probes in the town: 13 009 of 14 000 (P6 adds its own group on top).

## Balance: one block, `IwTimeSet` in `IwWorldConfig.cs`

Walk means of this package alone (12 m steps, 24 + 17 frames, 640x360, quick bakes of the two route labs):

| | walk | walk2 | both routes | target |
|---|---|---|---|---|
| evening | 20.7 | 25.2 | **22.9** | 23.5 +- 0.5 |
| night | 11.1 | 13.3 | **12.2** | 12.5 +- 0.5 |

Darkest 1 % of a frame: at most 4.5 (evening) and 1.8 (night): true blacks. What stands more than 26 m off the routes had no baked light of its own in these runs, so the real town should come out
a little brighter (not measured: a bake of the whole town was killed for lack of memory beside two other Editors). P2 makes the ground about 6 % brighter in the evening, which I expect to be +0.5 to +1 on the walk mean; at night
P2 wrote +0.4 %. **So bake the merged town with the values as committed, and turn only then.** `ReflDusk` is unchanged: P2's sky on the ground needs nothing.

If the walk means of the merged town are off, turn in this order (evening 23.5 +- 0.5, night 12.5 +- 0.5, always the mean of both routes):

d = target - measured mean of both routes.

| Order | Value (as committed) | Measured step | walk / walk2 / both | Bake? |
|---|---|---|---|---|
| 1, evening | `SkyDuskExposure` 0.76 | -10 % (0.684) | -0.47 / -0.62 / **-0.55** | no: `IwWorldBuilder.SkiesBatch` |
| 2, evening | `glowIntensity` 0.3 (light on walls and ground between the pools, even on both routes) | +0.1 | +0.57 / +0.51 / **+0.54** | yes |
| 3, evening | the four lamp scales together: `poleLampScale` 2.3, `laneLampScale` 2.5, `securityLampScale` 2.2, `lanternLampScale` 1.9 | +20 % | +1.44 / +0.61 / **+1.0** | yes |
| 1, night | the four lamp scales together: 1.0, 1.0, 1.15, 1.05 | +20 % | +1.00 / +0.67 / **+0.85** | yes |
| 2, night | `SkyNightExposure` 0.55 | -10 % (0.495) | -0.12 / -0.18 / **-0.15** | no |

- **Evening**: `SkyDuskExposure` += 0.14 x d, but stay between 0.68 and 0.84 (that is up to +-0.6 of the mean). What is left goes into one bake:
  too dark: `glowIntensity` += 0.18 x rest, at most to 0.45; too bright: all four lamp scales x (1 + 0.20 x rest).
  Example: measured 24.6, d = -1.1: sky 0.76 -> 0.68 (-0.6), rest -0.5: lamps x 0.90 (2.07 / 2.25 / 1.98 / 1.71).
  Example: measured 22.4, d = +1.1: sky 0.76 -> 0.84 (+0.6), rest +0.5: `glowIntensity` 0.39.
- **Night**: all four lamp scales x (1 + 0.23 x d). Example: measured 13.4, d = -0.9: x 0.79. The sky moves the night too little; take it only for the last 0.2. (`glowIntensity` at night was not measured alone.)
- If only one route is off: `poleLampScale` and `laneLampScale` act on walk, `lanternLampScale` on walk2 (walk has 14 poles, lane and security lamps within 20 m and no lantern, walk2 has 13 lanterns and no pole).
- The road under the strongest lamps is at 65 to 75 of 255 in the evening and 45 to 50 at night now (with +20 %: 80 to 90 and 55 to 60, which looks lit from a stage). So **not more than +10 % on the lamps**; Do not turn the cones (`PoleSpotAngle` ..., `LampInner`) or `skyIntensity` for the mean: they change the shape of the light.
- Leave `smallLampScale` and `parkLampScale` alone: they light single places.

A single place, not the mean: the `intensity` of its lamp in `Tools/world/layout/lights_r2.py` (run it alone, it patches the committed layout), then a bake.

## What the integrator must run (in this order)

1. Merge `fr/p1`. Tested with `git merge-tree` at 11:30 against `fr/int` (with P2, P9), P3 to P8, P10, F1 to F3: clean except `LIGHTING.md` against `fr/int` (both add at the end: keep both, mine is section 18, and drop the placeholder and the "Known: ..."
   line about the café's reflections in section 17).
2. Layout: if `iwatsuki_layout.json` conflicts, take the other side and run `python3 Tools/world/layout/lights_r2.py` (puts the 18 lamps `lamp_g2_*` back, touches nothing else).
3. `/home/user/bpyvenv/bin/python Tools/world/blender/light_build.py` (seconds): writes `Light_Fittings.fbx`, `Tools/world/materials/light.json`, the paper picture. After Unity's import commit the new files with their `.meta`:
   `Assets/Iwatsuki/Art/World/Light_Fittings.fbx`, `Assets/Iwatsuki/Materials/IW_Light_*.mat`.
4. Unity: `IwMaterialBuilder.BuildBatch`, `IwWorldBuilder.BuildAllBatch`, `GameAssembler.AssembleAllBatch` (writes the café mirrors; `GameAssembler.PatchCafeMirrorBatch` does that part alone).
5. Judge first: `IwWorldBuilder.LabBatch -iwLabFile runs.json -iwBakeQuick -iwOneState -iwRes 640x360 -iwOut <dir>` with `{"labs": {}, "runs": [{"name": "e", "time": "Evening", "only": "_walk"}, {"name": "n", "time": "Night", "only": "_walk"}]}`
   and `IW_WARMUP=0 IW_WALK_STEP=12`: both walk sets of evening and night in one Editor run, quick bakes. **It needs about 7 GB free: at most one other Editor on the machine** (a whole-town bake beside two others was killed
   today). `"balance": {"glowIntensity": 0.4}` in a run tries a value without a change of the code; with `"keep": true` a sky value is tried without a bake.
   With less memory (3 GB, beside two other Editors): `-iwLabFile Design/FullReview/graphics/r2/P1_route_labs.json`, the two route labs my numbers come from (4 runs, 40 to 60 minutes on the loaded machine; delete `Assets/Iwatsuki/Scenes/Lab` after a new world build).
6. Then **full bakes of all three town scenes**: evening and night because sun and moon are in the lightmap now, day because of the fittings and the density of the mound. Stations and train: none for my part.
7. `IwWorldBuilder.OcclusionBatch`, `IwWorldValidate`, `Tools/walk_mean.py`.

From now on a change of `skyIntensity`, `skyAngle`, `skyElevation` or a `glow...` value needs a bake (in round 1 the moon did not); the exposure of the sky does not (`IwWorldBuilder.SkiesBatch`).

## Asks

- **P7** (small): in the closed café (`night`) no lamp burns in the yard, `in_yard` is black there. A back door lamp usually stays on: `back_lamp` at about a third in the state `night` too, if you like it. In the open café it is lit.
- **LO / integrator**: evening and night have no Realtime sun any more. In those two scenes only the six Mixed lamps and the lamps of rooms and vehicles still draw shadow maps, so `IwShadowMerge` needs casters near those alone (43 MB of meshes per scene today, `LO_result.md`). Not checked by me.
- P6: places and strengths of the shrine lanterns are yours; if the steps come out too bright or dark under the full bake, turn `shrine_foot` / `shrine_top` in `lights_r2.py`.

## Checks

`wcompile` 12 of 12. `check_clearance`, `check_walkable`, `validate_layout` PASS with the new lamps. `GameAssembler.PatchCafeMirror`: PASS in all three scenes (evening 53 ground cells and houses, day 53, night none left).
`check_credits` OK. Relight of the evening town: 0 FAIL, 0 WARN. Black probes beside the roads in the route labs: evening 8 of 2908 and 1 of 2702, night 20 of 2870 and 5 of 2674 (limit 1 %; P3 had one night lab over it: look at this
line at the full bakes). `IwWorldValidate` on this tree: two FAIL that only say that its evening scene is relit without a bake and its night scene is still the old one.
Not run: a whole-town bake with these values (memory), a full-quality bake, the day under the new values, a player build, frame rate.

Not happy with: walk and walk2 lie 4.5 of 255 apart in the evening (20.7 and 25.2), because the lanes at the mound are really dark between their lamps (`st_lane_dark` 13); the middle of the plaza stays an empty dark floor.

## Lines for the tracking files

DECISIONS.md: FR-290 to FR-294 are committed. LIGHTING.md: section 18 is committed. CREDITS.md: one row for the paper picture (own work, drawn by `light_build.py` with Klee One) is committed.
