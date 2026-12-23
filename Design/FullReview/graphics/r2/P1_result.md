# P1 result: light of the town (graphics loop, round 2)

Branch `fr/p1`. Pictures before | after (JPEG 85): `/home/user/fr_work/graphics/r2/P1/`. All pictures are quick bakes of the town as it stood at the start of round 2 (no other package merged).

## What is built

| Place / fault (R2_PLAN) | State | What it is |
|---|---|---|
| moon shadows on the junction, red knife edges on the walls at dusk | built (FR-290) | sun and moon are Baked and wide (`skyAngle` 32 / 7 degrees); a second Baked light `SkyGlow` is the bright side of the sky. Walls between two lamps have a light and a dark side now, the retaining wall carries the afterglow |
| pools like discs | built (FR-291) | light-baker delegate `IwWorldBakeLights.cs`: the cones of the street lamps run out softly (`LampInner` 0.3) |
| shrine gate and steps | built (FR-292) | wooden lantern with paper windows (献灯, "votive light") at the foot of the steps and beside the gate, bulb under an enamel shade at the hall. Mound: 3.5 / 3 / 2 texels per metre, so every step has its edge |
| plaza floor, bicycle stands | built (FR-292) | round lamps in every second bay of the canopy (nine, four burn at night), posts at the bicycle stands, at two benches and in the middle of the square |
| doll shops at night | built (FR-292) | one bulb under an enamel shade at two shops that burns all night |
| railway fence | built (FR-292) | relay cabinet with a small lamp on its mast behind the fence, before the dark stretch of the retaining wall |
| `li_lamp` wall | built | lane lamps and the wide sky light reach it |
| store sign at night | nothing to do | 49.9 of 255 in `li_store`, reads as lit, not burnt (r1's night emission did it) |
| café tint on far houses, evening and day (FR-266) | built (FR-294) | `GameAssembler.CafeMirror.cs`, check in the build gate for all three town scenes |
| light lab | built | `IwWorldBuilder.LabBatch`: many tries of the light in one Editor run, on cut-down copies of the scene (LIGHTING.md 18) |
| light from house windows | **dropped** | built, compared, taken out: at most 3 of 255 on the ground, less than the noise of a quick bake |
| `in_yard` at night | **not mine** | its lamp is the café's `back_lamp`, see Asks |

