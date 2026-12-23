# Q6: stations (graphics round 3, repairs of review round 4)

Status: in progress. Branch `fr/q6`, DECISIONS FR-480.. Pictures: `/home/user/fr_work/graphics/r3/Q6/`.

## Points

### R4R-1: glowing line of sky under the railway fences (FR-480)

- Cause: the retaining box of the corridor edge had become an upright face without a top (round 2), and the ground plane starts 0.3 m further out.
- Change: `StationBuilder.FenceFoot` (face + concrete kerb under the fence) in `StationBuilder.Detail.cs`, used by `Track.cs` and `Higashi.Platform.cs` on all four edges.
- Proof: **not run yet** (code compiles).

### R4R-2: evening and night share one mesh file (FR-481)

- Cause: which tubes burn depends on the time, the file name did not.
- Change: `mb.Night` / `mb.Asset` in `StationBuilder.Kit.cs`: a batch that asks for the time gets a `_Night` twin. Batches concerned: `Canopy_P1`, `Canopy_Island`, `Hi_Canopy`, `Hi_DeckShell`, `PlazaProps`.
- Every other shared path, by reading: emissive station materials already have `_Night` twins; other station materials are written with equal values at both times; car materials carry `_Evening` / `_Night`; car meshes do not depend on the time; one `.lighting` file per scene. No second case found.
- Guard: `RailAssets` in `RailScenes.cs` compares what the scenes of one Editor run write to one path. `rebuild_all.sh` builds evening and night in separate runs, there only the RailTests rows can see it.
- Proof: **not run yet**.

### Critic 9: salmon sun patches (FR-482)

- Cause: the rail scenes kept the Realtime sun with sharp shadows; the town got the wide Baked one in FR-290.
- Change: `RailScenes.AddSky`, stations and running train. `LIGHTING.md` 14.1 and 16 say so.
- Proof: **not run yet**; needs a bake.
