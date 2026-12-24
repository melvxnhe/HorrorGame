# c7train: result of the train builder (round 7)

Branch `fr/c7train`, local. No Unity run, no bake: everything below is proven on numbers, on the compiled mesh code (run outside Unity) and by overlays on the pictures of now.

## C7F-1 one light per car: done (FR-690)
- **Cause:** a renderer with "blend probes" has one light for all of it, taken at one anchor per 20 m car. The station's lamps (sign at x -30, stairs at x 20-33, dark groups of tubes at night) change within metres.
- **Change:** `CarriageBuilder.PlatformLight.cs` (new): `LightFrom` moved there; the body carries a `LightProbeProxyVolume` (AutomaticLocal, 16 x 4 x 2, cell centres), two empty 1 mm renderers make the box 8.2 m wide so that its two rows stand over the platform edges (z +-2.05); door leaves use the body's volume. Not the box by hand the critic proposed: this engine reads it wrongly (FR-551).
- **Checks asked for:** the Standard shader samples the volume per pixel (`ShadeSHPerPixel`, UnityStandardUtils.cginc); `enableLPPV` is on in all tiers of GraphicsSettings; the volume moves with the car, but its contents do not, so `PlatformTrain` calls `Update()` on it after every 0.3 m (at speed 20 times a second) and `RailCapture` fills all volumes after the clock was set.
- **Proof** (baked probes of the four station scenes, side wall 1.6 m over the platform, largest step between two cars): Iwatsuki evening 42.9 / 47.4 / 44.9 -> 8.8 / 8.0 / 6.5, night 41.4 / 44.2 / 44.6 -> 3.7 / 4.3 / 3.8; Higashi evening 41.1 / 38.7 -> 6.8 / 7.1, night 35.6 / 35.6 -> 5.7 / 5.7. Error against the probes 11-16 -> 1-2.3 grey levels.
- **Brightness of the cars:** evening within 12 % of now; at night 13-28 % darker on average, because the one anchor of some cars stood right under a lamp (values of now on track 1: 48, 6, 42, 37, 21, 30).
- **Still worth it when the sign at x -30 moves:** yes. The stairs at x 20-33 and the unlit groups of tubes at night make the same steps (21 beside 40).
- **Cost:** one small 3D texture and 128 points per car, only while the train moves; no light, no triangles.

## C7F-3, C7F-5, C7F-6: done (FR-691)
- Advert: `WallAds` has `wall_dining` instead of the second `wall_dentist`. Left side: rent, dining, dentist, bath; right side: bath, garden, school, dining; no picture twice in a bay, also in the cars with a cab.
- Rings: `MeshKit.Tube` makes one closed skin with shared cross sections. Compiled code run outside Unity: open edges 0 (before: 80 per ring), no triangle turned the wrong way. 168 triangles for the ride's rings, 80 as before for the moving trains.
- Screen over the door: the bar rises from 1.98 to 2.20 m between the poles of a door. Covered part of the screen, straight bar -> now: standing opposite 15.6 -> 0 %, standing in the middle 4.4 -> 0, 1.5 m along 17.8 -> 0.7, seated 6.7 -> 0 and 6.7 -> 2.0, 3 m down the aisle 4.4 -> 4.4 (there the bar of the next bay is in front).
- **Cost:** 280 triangles per car of a moving train, 1.7 k of 86 k in `island_train`.

## Further step: the train lights the platform (FR-692)
- **Cause:** lit cars with 12 open doors stood on a platform that did not notice them.
- **Change:** `Tools/world/station/train_spill.py` calculates the light on the floor from the lamps, windows, doors, racks and panels of the car -> `Assets/Iwatsuki/Station/Art/CarSpill.png` (512 x 256, 43 KB); `IwTrainSpill.shader` lays it on (Blend DstColor One, like the light pools of the town); one piece per car, 12 mm over the platform; `PlatformTrain` sets how far the doors are open and where the platform ends.
- **Proof:** the compiled mesh and the written picture laid over the pictures of now with the shader's formula: `p1_train` 37.66 -> 41.29 (+9.6 %), `island_train` 44.98 -> 47.79 (+6.2 %), highest factor 2.35 in a doorway.
- **Cost:** 2 triangles, 1 draw per car.

## C7F-4 pale houses in the night scenery: done (FR-693)
- **Cause:** the render hangs a lamp a hand before a white wall; from 300 m the wall is one pale sheet.
- **Change:** `scenery.py`: table `PALE` and `tame` (runs after `grade`, so a new render gets it too); applied once to `scenery_far_night.png` (324 KB). Three walls, the third at x 372-399 was not in the finding.
- **Proof:** means 85 / 54 / 52 -> 33 / 23 / 28, neighbours 28; alpha unchanged, no pixel brighter; `scenery_view.py --check` 24 of 24 PASS; view from the seat before / after looked at.
- **Cost:** none.

## Dusk from the aisle: done, small (FR-694)
- **Change:** `SceneryEmissionEvening` 0.85 -> 1. Strips and materials both come from this constant when the train scenes are built. `scenery_view.py` now reads it from the builder; `scenery.py` keeps its 0.85, which only says what the pictures were divided by.
- **Proof:** `scenery_view.py`: land 18.5 -> 20.3 (seat), 19.0 -> 20.8 (aisle), sky unchanged at 31 to 33. If it is still too dark after the bake, 1.15 gives about 22; the constant may be over 1.

## Further step: the doors of a moving car from inside (FR-695)
- **Cause:** the room of a moving car glows by a map (no lights on moving things); the door leaves had the material of the body, which does not glow. Closed doors were black holes: 24 of 255, the panel beside them 133, the wall over them 155 (`n_train_side`).
- **Change:** the leaves of moving cars take `Car_Interior_Lit` (`_Night`). Same atlas, same surface; the map has 74 on the inside of a leaf and 0 on its outside.
- **Proof:** measured in `Car_AtlasEmitLit.png`: outside 0 in the first six smaller versions of the map (down to 3 pixels a door). Expected inside: 24 + 74 x 0.9 x 1.3 = about 110.
- **Cost:** none.

## Further step: the lamps light the track (FR-696)
- **Change:** `Beams` in `CarriageBuilder.PlatformLight.cs`, `CarBeam.png`; children `HeadBeamP` and so on of `Lamps`, so `PlatformTrain` and `SetLampsForDirection` switch them without a change.
- **Proof:** overlay on `n_front`: 28.10 -> 28.77, highest factor 1.88, the platforms stay as they are.
- **Cost:** 2 triangles, 2 draws a train.

## Compared with the town
- The town's trains have the same steel (metal 0.6, smoothness 0.55 there, 0.35 and 0.60 here) and no light on the ground either, but one never stands beside them; its cars light the road. The station's trains now do more than both. The paint shader of the town's cars (mirrors a sky picture) was not taken over: under a canopy there is no sky to mirror, and the reflection probes of the platform do that work.
- Left alone: an open door leaf slides past the first 0.4 m of the window beside it, because the windows begin 0.22 m from the door (a real car has 0.65 m of wall there). It shows only while the doors are open; the repair moves windows, adverts, seats' light and every carriage picture.

## For the integrator
1. Merge; no generator has to run (`CarSpill.png`, `CarBeam.png`, `scenery_far_night.png` are committed; the script is `train_spill.py`).
2. The full bake of all six rail scenes (the rail lines of `Tools/rebuild_all.sh`) makes the meshes (`Car_Interior*`, `Car_Strap*`, new `Car_Spill_*`, `Car_Beam_*`), the materials (`Car_Spill`, `Car_Beam_*`, `Scn_*_Evening`) and the wiring of the trains. The interiors changed shape, so the train scenes need their new light too.
3. `RailTests`: new check "cars take the light of the platform and give theirs" in all four station scenes.
4. Pictures: `RailCapture` with the eight new shots in `shots.json`: at night `p1_train`, `island_train` (both stations), `n_train_side`, `n_aboard`, `n_front`, `n_rear`; in the evening `n_aboard`.

**Look at after the bake:** joints between cars in `p1_train`, `island_train` (evening, night); light before the doors in the same (if too strong or weak: `SpillGain`, 10); inside of the far doors in `n_train_side`, `n_aboard`; track in `n_front`, `n_rear`; rings, bar and adverts in `aisle`, `door_lcd`, `bench`; dusk in `aisle`, `seat_eye`; far houses in `bench` and `n_door` at night. In the log: "light probe volumes: N filled" after every picture with a train, no "of N filled".

**Files of others I touched:** `Assets/Game/Runtime/Rail/PlatformTrain.cs` (fields, end of `Init`, `RefillLight`, `SpillLight`, one line each in `Step`, `Spawn`, `ApplyDoors`), `RailWiring.cs` (one argument), `RailTests.cs` (`TrainLight`), `shots.json`. Not touched: `StationBuilder.*`.
