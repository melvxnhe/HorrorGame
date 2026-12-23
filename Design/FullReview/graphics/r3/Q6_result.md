# Q6: stations (graphics round 3, repairs of review round 4)

Status: in progress. Branch `fr/q6`, DECISIONS FR-480 to FR-488. Pictures: `/home/user/fr_work/graphics/r3/Q6/`.

## Points

### R4R-1: glowing line of sky under the railway fences (FR-480)

- Cause: the retaining box of the corridor edge had become an upright face without a top (round 2), and the ground plane starts 0.3 m further out.
- Change: `StationBuilder.FenceFoot` (face + concrete kerb under the fence), used on all four edges.
- Proof: new RailTests row "no sky under the fence": 0 of 1540 sight lines open, PASS in all four stations. New views `fence_foot`.

### R4R-2: evening and night share one mesh file (FR-481)

- Cause: which tubes burn depends on the time, the file name did not.
- Change: a batch that asks for the time (`mb.Night`) gets a `_Night` twin: `Canopy_P1`, `Canopy_Island`, `Hi_Canopy`, `Hi_DeckShell`, `PlazaProps`.
- Every other shared path: a build of all six rail scenes in one Editor run compares everything they write (`RailAssets`): no other case, PASS in all six.
- Guard: `RailAssets` in `RailScenes.Build`. `rebuild_all.sh` builds evening and night in separate runs, so it cannot see it there; the RailTests rows "tubes" and "time twins" do.
- Proof, burning tubes evening / night: platform 1 68 / 38, island 80 / 44, Higashi 84 / 46, bicycle park 11 / 8.

### Critic 9: salmon sun patches (FR-482)

- Cause: the rail scenes kept the Realtime sun with sharp shadows; the town got the wide Baked one in FR-290.
- Change: `RailScenes.AddSky`, stations and running train; `LIGHTING.md` 14.1 and 16 say so. RailTests row "sun, moon and sky glow are Baked": PASS in all six.
