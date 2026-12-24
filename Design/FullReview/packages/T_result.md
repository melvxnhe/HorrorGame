# Package T: result (first full test run after the fix rounds, first smoke runs)

Branch `fr/t`, base 43796a20. Everything below ran in Unity in this copy (Linux, Editor and player). The game faults come first.

## Real game faults (all fixed here)

| # | Fault | Found by | Fix | Check that fails on it |
|---|---|---|---|---|
| 1 | **Occlusion culling did nothing in any player.** The engine module Umbra was not in `Packages/manifest.json`; the build left the data out with one log line and succeeded. The Editor culls without the module, so every Editor check was green. | the proof asked for in point 1 | module added (FR-155) | `IwWorldValidate.OcclusionProblem` (validate, scenes, before every build); `log_guard.sh` on the build log |
| 2 | After getting on a bike or rental again within 4 s the line "Temporary stop: the meter keeps running" stayed and held back "S  Back out" and "In a free slot: end the ride in Noriba" (both `share` failures) | ShareTests | `BikeRider.Mount` ends the line (FR-152) | ShareTests, 3 rows |
| 3 | Getting up from a platform bench left the player crouched inside the bench's solid use box | rail smoke | `BenchWait.Stand` steps to free ground first (FR-154) | rail smoke "a move key stands up, in front of the bench" |
| 4 | "E  Keep" in the inspect view threw a NullReferenceException each time (nothing visible, but an error in the log) | town smoke, café | `InspectView.Tick` ends when the view closed | town smoke "no exception in the log" |

## The eight failures

| Suite | Cause | Wrong was | Fix | Proof: the check fails when ... |
|---|---|---|---|---|
| validate, scenes | `StaticOcclusionCulling.umbraDataSize` reads 0 in a batch run | check | `OcclusionProblem` judges the file the scene names (FR-150); 2617 KB per town scene | scene names no data / another scene's / a missing file: 3 FAIL each; LFS pointer: the build refused it; module taken out: 3 FAIL |
| menu | edit mode never runs `GameFonts.Boot`; the glyphs are in the font and the player makes the fallback | check | test makes the fallback first | a letter outside the font (丂) in the credits: FAIL |
| phone (2 rows) | the test bench had no bus timetable, so the button had no reason to move; the feed text has two spaces around the dot | check | timetable on the bench; text compared without tags | button not moved, time not shown: 2 FAIL |
| share (2 rows) | fault 2 above | **game** | FR-152 | fix taken out: 3 FAIL |
| rail (8 rows) | the ceiling material is `Station_Ceiling`; the test looked for names that begin with "Ceiling" | check | name | ceiling of the stairs 10 cm higher: 8 FAIL (0.09 m) |
| rideplay | the test ride left the 80 m ground plane at x = 40 and fell: "downhill" | check | start at x = -38, the row also checks the height | `cruiseSpeed` 5.4: 2 FAIL (5.38 m/s) |
| transitgame | the Editor dies (139) right after its licence check, 30 log lines, when another Editor starts or ends; 4 times on 2026-12-22, in 4 different copies | neither | did not come back; `run_method.sh` repeats such a run once and says so (FR-151) | stand-in Editor: once / always / after an FTF line / exit 1 |

Not proven: the "nearly empty" branch of `OcclusionProblem` (a cut data file crashes Unity at import). `run_method.sh` now ends with the Editor's own exit code: `xvfb-run`
turned a good run into 5 when it could not remove its `/tmp` folder.

## Does culling work in the player's view?

Counted in the built Linux player (`render_census.sh`, evening, 8 places x 8 directions, 640x360), means per view, culling on / off:

| | visible renderers | draw calls | SetPass | triangles | shadow casters |
|---|---|---|---|---|---|
| mean of 60 views | 630 / 1309 (48 %) | 13,113 / 19,581 (67 %) | 6,446 / 9,046 (71 %) | 4.26 / 5.87 million (73 %) | 6,177 / 9,208 (67 %) |
| home (river lane) | 532 / 1151 | 10,604 / 17,955 | | | |
| Route 122 bus stop | 649 / 1527 | 14,419 / 23,718 | | | |
| inside the café | 534 / 1449 | 12,401 / 22,145 | | | |
| plaza | 677 / 1320 | 13,309 / 16,676 | | | |

No view shows more with culling than without. (Four of the 64 views came without counters in one of the two runs and are left out: a weakness of the census, not looked into.)

Before the fix every one of the 64 views had the same number of visible renderers with and without culling (mean 1245 / 1245).

Pictures, evening, Editor (same occlusion data):
- Two runs, `picture_diff.py` (lane, plaza, junction, prefectural road; 480x270): 3 identical, plaza 177 pixels differ by 1 of 255 (rounding).
- New `IwWorldCapture -iwCullCheck` renders each view twice at once: 75 places along the street graph, 320x180: nothing hidden (at most 5 pixels by 3 of 255, rounding).
  The tolerance was raised from 2 to 4 of 255 for that afterwards; not run again since.
- **One place with a visible difference**: Route 122 bus stop, looking south-east (yaw 134 to 136): a strip of 1.5 % of the picture at the left edge is sunlit instead of in shadow.
  No object is missing. The engine drops the sun shadow of a house outside the view (mainly `b_r122n_12`) together with the house; without sun shadows the pictures are equal.
  Not fixable in the data; left as it is (FR-155). Night and day were not scanned (same houses, own data files).

New flags: `-iwNoOcclusion`, `-iwCullCheck` (a view that changes is BAD, exit 1); `-censusNoOcclusion` and `visibleRenderers` in the census.

## Smoke runs (Linux player `-ftfDev`, 576f400c, no graphics device, speed 3)

`town_smoke.sh all 3 -townSmokeLimit 2`: first run 288 PASS, 17 FAIL, 6.7 min, exit 1 (so it can fail, and goes on after a failure). Now **341 PASS, 0 FAIL, 4.2 min, exit 0**, no exception in the log.

| Step | First run | Now | Time | | Step | First run | Now | Time |
|---|---|---|---|---|---|---|---|---|
| menu | 15 / 0 | 15 / 0 | 14 s | | pause | 20 / 1 | 21 / 0 | 2 s |
| start | 15 / 0 | 15 / 0 | 3 s | | scooter | 13 / 2 | 41 / 0 | 7 s |
| phone | 28 / 1 | 28 / 0 | 14 s | | skip | 14 / 1 | 15 / 0 | 3 s |
| bus | 32 / 1 | 32 / 0 | 80 s | | load | 9 / 5 | 30 / 0 | 13 s |
| bike | 25 / 1 | 25 / 0 | 6 s | | station | 14 / 0 | 14 / 0 | 14 s |
| taxi | 45 / 1 | 45 / 0 | 80 s | | chime | 9 / 0 | 9 / 0 | 5 s |
| cafe | 26 / 2 | 27 / 0 | 3 s | | midnight | 12 / 1 | 12 / 0 | 7 s |
| save | 11 / 1 | 12 / 0 | 2 s | | **total** | **288 / 17** | **341 / 0** | **4.2 min** |

`rail_smoke.sh`: first run 114 PASS, 1 FAIL (fault 3), now **115 PASS, 0 FAIL, 6.5 min, exit 0**.

Faults of the runs themselves, not of the game:
- Japanese text threw in TextMesh Pro in every run without a graphics device (phone, bus, bike, taxi, scooter, load, midnight). On the loading card it ended the coroutine, so the load
  from slot 2 never came to its end. With a picture (`TOWN_GFX=1`) the phone comes out without the exception it gives there without one; only this place was tried, the machine is too slow for more. Now switched off for such runs only (`PerfBoot`, FR-153).
- The run stood the player in a gap 5 cm too narrow between the open locker and the bench ("cannot walk", 4 steps). It now asks for the whole body's room.
- It stood in the swing of the staff-room door. The leaf waits for him by design; the run now steps back, and the door must then open.
- It counted the quiz rows from the top; the row chosen last keeps the focus. It now looks at the focus.

Remaining: the log of a run without a picture has about 4000 lines "Screen position out of view frustum" (virtual mouse without a screen, none with a picture). No effect.

## Suites run again after the fixes

With the last game code: validate 0 FAIL, scenes 0 FAIL, rail 135 PASS / 0 FAIL, gameplay 172 / 0. Before the smoke fixes and the module (none of their code changed after it): menu 113 / 0,
phone 128 / 0, share 123 / 0, rideplay 0 FAIL, transitgame 156 / 0. Compile check 12 x ok, key scan OK.
The other suites of `test_all.sh` were green in the full run and were not repeated.

## For the integrator

1. Merge `fr/t`. Conflicts possible: `DECISIONS.md` (FR-150..155), `Packages/manifest.json`. **Keep the Umbra line**: without it culling is gone again, now with a FAIL.
2. No new assembly: no changed file counts for the assembly or world stamp. The first Editor start recompiles everything once (new engine module).
3. After every rebuild of a town scene `IwWorldBuilder.OcclusionBatch` is needed (scenes and builds fail without). Then `town_smoke.sh` and `rail_smoke.sh` on a `-ftfDev` build.
4. **Every build made before this has no culling**: a new Windows build is needed before frame rates are judged again (`render_census.bat`, `perf_walk.bat`).
5. HANDOVER / LEDGER lines: 15-2 done (town smoke run green), 12-3 done only now (module, FR-155), 13-3 bench fixed, 15-3 guard also knows a missing engine module.
6. HUMAN_TODO: while walking, look for houses or things that vanish at the edge of a wall. Culling acts in a player for the first time.

Traps for the next one: `git checkout -- <LFS file>` in these copies leaves a pointer (the filter is off): copy the real file from the main tree instead. `uprev.sh` does not queue in order:
who chains runs keeps the slot; waits here were up to 85 minutes.
