# Q8 code: repairs of review round 4 (result)

Branch `fr/q8`. State per finding; "row" = the test row that fails on the old code.

| Finding | Cause | Change | Proof | State |
|---|---|---|---|---|
| R4M-1 dock marks Messages | `RefreshDock` left the loop at an icon that already had its alpha, before digit and plate | own field `dockShown`: digit and plate are set once per change of the app and always the first time | `PhoneTests` "dock: a phone that comes up with an app of the save marks that app" | written |
| R4M-2 feed without its dark top edge | the strip is turned over round its upper edge, so it stood above the screen | turned over round its lower edge, which lies on the top of the screen (`FeedApp.cs`) | `PhoneTests` "feed: the upper shade is dark at the top edge ..." | written; **the scenes hold the phone: `GameAssembler.AssembleAllBatch`** |
| R4M-3 test without a sub page | page id "audio" does not exist | `MenuSettingsTable.Audio`, and the row asks that the page is really open | the row itself | written |
| R4_build unsure: "Shader error in" | the guard did not know the line | `log_guard.sh` stops at it; `Tools/unity/tests/log_guard_test.sh` (7 lines, step in `verify_all.sh`) | old guard rc 0, new rc 1 on the same log | done |
| R4L-3 quick or trial bakes could be shipped | the bake settings go back into the asset, nothing in the scene told | `IwWorldStamp.bake` = full / quick / trial, written after every town bake (`IwWorldSecondLight.cs`, `BakeStates`); `triedValues` stays in a scene whose lamps stand with `-iwBalance` / a lab run's "balance", so a full bake of it is still a trial; `GameSceneChecks.BakeProblem` refuses both. Rail scenes: judged by their `.lighting` (a quick bake leaves its sample counts there), no change in `RailScenes.cs`. A town scene that says nothing: WARN. `rebuild_all.sh --quick` tells its scene check (`-iwBakeQuick`), there a quick bake is a WARN; `GameBuild` never takes one without `-allowIncomplete`. `Scenes/Lab` is in `.gitignore`. No file of the world hash changed: no scene goes stale | `GameplayTests` "R4L-3: a quick bake, ..." | written |
