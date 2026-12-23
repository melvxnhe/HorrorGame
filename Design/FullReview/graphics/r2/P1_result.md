# P1 result: light of the town (graphics loop, round 2)

Branch `fr/p1`. Pictures before | after (JPEG 85, 640x360 each, with the filter): `/home/user/fr_work/graphics/r2/P1/<view>_<evening|night>.jpg`; `_after` = a new camera without an old picture. They come from quick bakes of two cut-down copies of the town (light lab).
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
| shrine steps `gr_shrine_steps` | 4.2 -> 15.9 | 5.1 -> 12.3 |
| shrine gate `gr_shrine_gate` | 4.7 -> 11.0 | 4.6 -> 7.8 |
| bicycle stands `gr_bikes` | 15.6 -> 30.5 | 11.7 -> 21.0 |
| doll shop `st_shop_doll` | 39.5 -> 45.5 | 3.8 -> 9.0 |
| doll shop `li_shopfront` | 29.3 -> 40.7 | 4.3 -> 7.9 |
| retaining wall `st_mound_wall` | 35.6 -> 37.2 | 16.7 -> 21.3 |
| railway fence `gr_rail_verge` | 29.0 -> 30.3 | 14.5 -> 16.7 |
| junction `li_junction` | 40.2 -> 27.0 | 16.2 -> 13.6 |

Cost: `Light_Fittings.fbx` has 3 742 triangles in 11 objects (252 to 420 each, one per place, so what is out of sight costs nothing), 10 small materials, one picture of 256 x 160 (paper): about +0.1 MB of texture memory.
No new run-time light; two Realtime lights less (sun and moon: no shadow map at dusk and at night). Draw calls: see below.

## Balance: one block, `IwTimeSet` in `IwWorldConfig.cs`

Walk means: being measured (light labs along both walk routes).

If the walk means of the merged town are off, turn in this order (evening 23.5 +- 0.5, night 12.5 +- 0.5, always the mean of both routes):

1. `SkyDuskExposure` / `SkyNightExposure` (no bake). 2. `glowIntensity`. 3. the lamp scales together. (steps follow)

A single place, not the mean: the `intensity` of its lamp in `Tools/world/layout/lights_r2.py` (run it alone, it patches the committed layout), then a bake.

## What the integrator must run (in this order)

1. Merge `fr/p1`. Tested with `git merge-tree` against P2 to P10 at 08:15 today: only `LIGHTING.md` conflicts with `fr/docs` / `fr/int` (both add at the end: keep both, mine is section 18, and drop the placeholder and the "Known: ..."
   line about the café's reflections in section 17).
2. Layout: if `iwatsuki_layout.json` conflicts, take the other side and run `python3 Tools/world/layout/lights_r2.py` (puts the 18 lamps `lamp_g2_*` back, touches nothing else).
3. `/home/user/bpyvenv/bin/python Tools/world/blender/light_build.py` (seconds): writes `Light_Fittings.fbx`, `Tools/world/materials/light.json`, the paper picture. After Unity's import commit the new files with their `.meta`:
   `Assets/Iwatsuki/Art/World/Light_Fittings.fbx`, `Assets/Iwatsuki/Materials/IW_Light_*.mat`.
4. Unity: `IwMaterialBuilder.BuildBatch`, `IwWorldBuilder.BuildAllBatch`, `GameAssembler.AssembleAllBatch` (writes the café mirrors; `GameAssembler.PatchCafeMirrorBatch` does that part alone).
5. Judge first: `IwWorldBuilder.LabBatch -iwLabFile runs.json -iwBakeQuick -iwOneState -iwRes 640x360 -iwOut <dir>` with `{"labs": {}, "runs": [{"name": "e", "time": "Evening", "only": "_walk"}, {"name": "n", "time": "Night", "only": "_walk"}]}`
   and `IW_WARMUP=0 IW_WALK_STEP=12`: both walk sets of evening and night in one Editor run, quick bakes. **It needs about 7 GB free: at most one other Editor on the machine** (a whole-town bake beside two others was killed
   today). `"balance": {"glowIntensity": 0.4}` in a run tries a value without a change of the code; with `"keep": true` a sky value is tried without a bake.
6. Then **full bakes of all three town scenes**: evening and night because sun and moon are in the lightmap now, day because of the fittings and the density of the mound. Stations and train: none for my part.
7. `IwWorldBuilder.OcclusionBatch`, `IwWorldValidate`, `Tools/walk_mean.py`.

From now on a change of `skyIntensity`, `skyAngle`, `skyElevation` or a `glow...` value needs a bake (in round 1 the moon did not); the exposure of the sky does not (`IwWorldBuilder.SkiesBatch`).

## Asks

- **P7** (small): in the closed café (`night`) no lamp burns in the yard, `in_yard` is black there. A back door lamp usually stays on: `back_lamp` at about a third in the state `night` too, if you like it. In the open café it is lit.
- **LO / integrator**: evening and night have no Realtime sun any more. In those two scenes only the six Mixed lamps and the lamps of rooms and vehicles still draw shadow maps, so `IwShadowMerge` needs casters near those alone (43 MB of meshes per scene today, `LO_result.md`). Not checked by me.
- P6: places and strengths of the shrine lanterns are yours; if the steps come out too bright or dark under the full bake, turn `shrine_foot` / `shrine_top` in `lights_r2.py`.

## Checks

`wcompile` 12 of 12. `check_clearance`, `check_walkable`, `validate_layout` PASS with the new lamps. `GameAssembler.PatchCafeMirror`: PASS in all three scenes (evening 53 ground cells and houses, day 53, night none left).
Not run: a whole-town bake in this package's last state (memory), a player build, frame rate.

## Lines for the tracking files

DECISIONS.md: FR-290, FR-291, FR-292, FR-294 are committed (FR-293 is free). LIGHTING.md: section 18 is committed. CREDITS.md: none (no external file; the paper picture is drawn by `light_build.py` with fonts of the project).
