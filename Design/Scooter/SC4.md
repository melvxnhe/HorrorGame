# Stage SC4: hooks, docs, hand-over

Dec 20, 2026 · BUILD_PROMPT section 9.

## What was done

- Dev console `share` (`ShareDevCommands.cs`): state, `ports`, `tp <port>`, `signup`, `rent <id>`, `return`, `stock` / `block <port> <n>`, `battery <id|rental> <0..1>`, `fail <id> [on|off]`. Console only in the Editor, development and GAME_DEV builds.
- UI stress pages for the app (`UiStressTest`: phone_share_unavailable, _signup, _quiz, _quiz_result, _ports, _port, _ride, _receipts, _inhand_ride).
- Docs: DECISIONS SC-1..SC-13, HANDOVER "Phase SC", HUMAN_TODO H38-H40, CLAUDE.md status line, STORY_HOOKS "Share scooters", `PLAYTEST.md`, stage notes SC1-SC4.
- Review round R1 (`reviews/R1.md`, 16 findings, answered there) was done before the Unity run.

## Merge of the bike branch head (1beab72)

The bike branch moved on (its Unity run fixes, main with PR #11 and #12 incl. the English phone, C-52). Merged into this branch; the bike thread's versions of the step probe (`FrontBlocked` box sweep, probeUp 0.5) and the home-spot ground probe are kept, mine dropped. The phone app is now labelled "Noriba" with dock letter N (SC-13); human items moved to H38-H40 because the car-rides branch uses H35-H37. Scenes taken from the bike branch and reassembled with `AssembleAllBatch`. Every gate below was run again on the merged tree.

## Merge of the train ride (bike branch b04cf8a, PR #17)

The bike branch took main with the train ride. Merged again: `StepShare` runs only in the town scenes (`!c.rail`), `SaveData` keeps both `share` and `rail`, docs kept both sides. Town scenes reassembled (0 FAIL x3). `AssembleAllBatch` also visits the four station scenes and reports "rail: station wired, no missing anchors: FAIL 17 missing" there; the rail thread rebuilds those with `RailScenes.Build*Batch` / `PatchRailStationsBatch`, not with this batch, so the station scenes and their assets were left as the bike branch has them. Rerun: ShareTests 69/0, RideTests 82/0 + play 0 FAIL, PhoneTests 66/0, MenuTests 64/0, GameplayTests 101/0, ui_stress sc3 0 issues.

## On main after the combined PR #18 (2026-12-20)

PR #15 was closed as contained in #18, but main's town scenes had no share ports (the share step never ran on the combined scenes). Main merged into this branch (main's versions kept), `AssembleAllBatch` run once: 0 FAIL in all 9 scenes (the 4 station and 2 carriage scenes report 0 missing once `git lfs pull` has filled the station files; station scenes and assets left as main has them), R-24 check PASS, 13 share objects in each town scene. Suites on the result: ShareTests 69/0, RideTests 82/0 + play 0 FAIL, PhoneTests 66/0, MenuTests 57/0, GameplayTests 101/0, CarRideTests 45/0, TransitGameTests 122/0, RailTests 55/0, IwTrafficTests 122/0, IwTransitTests 123/0, ui_stress sc4 0 issues. New `EdgeRideTests.RunPlayBatch` (real Iwatsuki_Evening in play mode): riding the bike west into the station edge stops the rider 5 m short of the portal, the bike parks outside the zone, the scene does not change, and the fromstation arrival is 2.5 m clear and does not send the player back (7 checks, 0 FAIL).

## Status of every gate

| Check | Result |
|---|---|
| Offline compile | 0 errors |
| ShareTests | 69 / 0 |
| RideTests edit / play | 82 / 0, 13 / 0 (incl. the bike branch's 16 deg ramp check) |
| PhoneTests | 66 / 0 |
| MenuTests | 64 / 0 |
| GameplayTests.RunBatch | 101 / 0 |
| step_event | 30 / 30 |
| ui_stress sc1 (before the merge) / sc2 (after) | 0 issues, 74 pages each |
| AssembleAllBatch, 3 scenes | 0 FAIL |
| look_check on the port captures | 4 / 4 PASS evening and night |
| `check_secrets.py` | OK before each commit |
| Windows release build (`GameBuild.BuildWindows`) | Succeeded, 0 errors, 18 warnings, 1258.9 MB; `/mnt/project-files/builds/Iwatsuki_Windows_Scooter.zip` (514 MB) |
| Windows development build (`-ftfDev`, dev console) | Succeeded, 0 errors, 17 warnings; `Iwatsuki_Windows_Scooter_Dev_part1.zip` + `_part2.zip` (extract both into one folder) |

Not run: an audio render (no player path, H39 by ear), GameplayTests play batch, IwTrafficTests (traffic code is unchanged in this phase).

## Open from review R1

- Return with E at the port (the app ends rides; SC-5).
- The mode letter on the scooter display (the speed lamp shows the mode).
- A 0-GC frame test while riding a scooter (the rider tick test covers the shared code).
