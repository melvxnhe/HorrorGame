# c4test: the test suites on the merged state (branch fr/c4test, FR-598 to FR-601)

Base 7476e293 (r5arms, r5rail, r5screens, r5tools, r5docs merged). No light bake, no player build. FR-602 to FR-604 are not used.

**Result: every suite that can pass without a full light bake passes.** Two stay red until then: `scenes` and the step `bake_links` of `offline`. Four faults are repaired: two in the game (one found by two test rows, one by eye on a page that its test had passed) and two in checks that called good things wrong.

Built before the runs, all with 0 FAIL: the six rail scenes (`RailScenes.SeqBatch`, steps `make` and `car`) and `AssembleAllBatch`. Two states of the towns were tested:
- **A**: the towns with the trial bakes, built before the last 22 props moved; then `OcclusionBatch` (446 s).
- **B**: the towns built new from the merged layout (`IwWorldBuilder.BuildAllBatch`, 75 s, 17 WARN, 18 before) and assembled again. No light in them.

| Suite | First result (A) | Cause | Repair | Last result | s |
|---|---|---|---|---|---|
| offline | FAIL, step bake_links; the other 20 steps PASS | (1) The check counted the painted name on the café's curtain as a baked prop: it failed after every bake. (2) The rail scenes are built without light | (1) FR-598, check repaired; the wet strips are now checked, too. (2) needs the bake | bake_links PASS on the baked scenes of the main tree (1,293 of 1,293), FAIL here because of (2). The whole suite was not run again | 951 |
| lookcheck | PASS 71 of 71 | | | same | 578 |
| compile | PASS | | | PASS, after the last change | 37 |
| validate | FAIL 3 | no occlusion data after a world build | `OcclusionBatch` run | A: PASS, 0 FAIL, 0 WARN. B: 3 FAIL, occlusion only (not computed again) | 51 |
| scenes | FAIL 15 | world stamp older than the layout, trial bake, no occlusion data, rail scenes without light | needs the full build and bake | B: FAIL 13, only "without bake output" and "no occlusion data" | 31 |
| gameplay | 238 PASS, 1 FAIL | **Game**: after binding "Put back" to another key the lines still said RMB | FR-599 | B: 239 PASS | 21 |
| transitgame | 160 PASS, 1 FAIL | the same, taxi list | FR-599 | B: 161 PASS | 19 |
| phone | PASS 139, but the page test showed "Numpad Ente" | **Game**: key names under the outer icons ran into the round corner of the screen; the row measured only the width | FR-601, row rewritten: 29 of 96 names fail on the old sizes, 0 on the new | 139 PASS | 31 |
| smalllife | 46 PASS, 3 FAIL | **Test**: took a floor cloth and a lost glove, which lie still on purpose, for moving cloth. In no script until FR-544 | FR-600, plus a new row: what hangs must have its movement | B: 52 PASS | 26 |
| gameplayload | killed (137) | The machine ran out of memory (4.3 GB in this Editor) | run again | A: 0 FAIL. B: 4 FAIL, all "light closed" in the open café: there are no lightmaps to swap | 61 |
| ui | PASS, 0 issues (127 pages, 9 sizes) | | looked at: the nine pages with long key names | B, with the repaired dock: PASS, 0 issues | 502 |
| rail | 197 PASS | | | same, after new assembly | 105 |
| ride / share | 122 / 129 PASS | | | B: same | 25 / 20 |
| car / menu | 50 / 129 PASS | | | B: same | 20 / 20 |
| traffic / train | 173 / 37 PASS | | | B: same | 25 / 21 |
| beat / transit | 31 / 128 PASS | | | B: same | 20 / 25 |
| gameplayplay | 0 FAIL | | | B: same | 41 |
| rideplay / edgeplay | 0 / 0 FAIL | | | B: same | 92 / 40 |
| soak (long) | 3 seeds, 12 PASS | | | B: same | 26 |

Not run: `bakelinks` (as told), `railsmoke` and `townsmoke` (they need a Linux player; `GameBuild` refuses trial bakes and scenes without light).

## New rows of round 5, first time in Unity

All pass except the two of R5U-2 above: arms on bike and scooter (R5V-1), walking through things (44,215 and 41,532 places, nothing open; the rail suite takes 105 s), own maps, humming machines, prompts with long keys, credits, café lamps.

## Unsteady

- **The Editor crashes at the start** (exit code 139, before it opens the project): 3 times in about 50 starts (menu, smalllife, train). `run_method.sh` repeats such a run once and `test_all.sh` names it in the result line; the second start always worked. The cause is not known.
- `gameplayload` needs more than 4.3 GB. With other Editors on 16 GB it can be killed: exit code 137, no result line.
- No test row changed its result between two runs of the same state.

## For the integrator

1. Merge, then `AssembleAllBatch`: `PhoneUiBuilder.cs` belongs to the assembly stamp, so all nine scenes need it.
2. After the full bake and `OcclusionBatch`: `offline` has to end with exit code 0, then `scenes`, `validate` and `gameplayload` on the baked towns. Only this shows that the light of the open café is right on the new layout.
3. Linux player, then `railsmoke` and `townsmoke`.
4. Still by eye (r5screens): glass hall of the museum from 0.5 to 1.5 m, plate in the phone box, kitchen light in the closed café. The hum in the stations is by ear.

## Seen on the way, not changed

- `/home/user/fr_work/uprev.sh`: when its time runs out, `timeout` ends the script but not the Editor. One went on for more than three minutes with 3.2 GB after "end rc 124".
