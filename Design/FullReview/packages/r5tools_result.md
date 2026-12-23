# r5tools: result (branch `fr/r5tools`, base 194a6c4e)

Decisions FR-540 to FR-544. No Unity, no player, no bake was run. No mesh, scene, texture or game C# was changed.

| Task | Cause | Change | Proof |
|---|---|---|---|
| R5S-2, four props in their neighbours (FR-540) | Props were only tested against buildings, walls, trees and cars | `PROP_NUDGE_PAIRS` in `build_layout.py`, the same by hand in `iwatsuki_layout.json`: `pr_nobori_015`, `pr_curvemirror_008`, `pr_bluesheet_002`, `pr_roadworksbarrier_016`, 0.15 to 0.30 m each | See "Checks" |
| R5S-2, bicycles in each other (FR-541) | The layout put the 18 bicycles of five racks nose to tail along the rack, each through the next. The review had taken that for a full rack | `rack_bicycles`: across the rack, one slot each (`pr_bicycle_040` to `057`) | Same |
| R5S-2, the test (FR-542) | | `check_clearance.py`: every prop against every other prop and the small lamps, the small lamps also against buildings, walls and poles; `--pairs-only`. Wanted up to a depth: bicycle and rack, two rope fences, gate and post | Old layout: FAIL, 29 pairs. New layout: 0 |
| Windows zips (FR-543) | A build split by hand had lost an engine file | `Tools/unity/zip_split.py` from PR 20. New: MB = 1,000,000 bytes, contents compared, old parts removed, `--verify`, `--selftest` | Self-test 0 FAIL. **No real Windows build was packed** |
| Checks that could not fail (FR-544) | Steps without their files crashed or counted as passed; some checks were started by nothing | See "Scripts" | See "Checks" |
| `fr_ledger.py` | Any argument made it write | Argument parser, `--check`. `LEDGER.md` written new (314 rows) | `--check` FAIL before, PASS after; an unknown argument ends with 2 |
| `check_ways_back.py` | The review had to edit the body radius by hand | `--radius` (0.30 as before), printed in the result | At 28, 58: 0.30 PASS, 0.38 one strip of 0.6 m2 (bank of the mound) |

## Scripts

- `verify_all.sh`: a step without its files or programs says NOT CHECKED. **Exit code 0 = every step ran and passed, 1 = a step failed, 2 = not a full run.** New steps: town_clips, transit_clips, figures, unit_tests (seven suites), zip_split, ledger.
- `test_all.sh`: new suites `lookcheck` and `smalllife`; now 23 suites and 4 long ones.
- `rebuild_all.sh --check`: fails when the script of a step is missing and when no script starts a check. It names gcc and python3 with numpy and pillow among its requirements; `setup_env.sh` notes when they are not there.
- `rail_smoke.sh`: fails without a result line.
- `Tools/unity/tests/town_audio` had not compiled since FR-504 (its stub lacked `DefaultExecutionOrder`). Repaired: 84 of 84.

## Checks

- On the new layout, with the meshes built in the main tree: `check_clearance.py` PASS (0 hits; 75 cars, 707 props, 62 lamps, 782 props in pairs). After that run only comments in it changed; it was parsed, not run again.
- `check_walkable.py`, `check_lanes.py`, `validate_layout.py`: PASS.
- `build_layout.py` and `cafe_layout.py` in a scratch copy: every entry equal to the committed JSON, only the order differs.
- `verify_all.sh` in this worktree (no LFS files): exit code 2, 16 steps PASS, 10 NOT CHECKED: look_check, game_foley, audio_levels, audio_levels_selftest, town_clips, transit_clips, bake_links, prop_instances, figures, station_pictures.
- An earlier version of it on a scratch overlay with the real files of the main tree: look_check, game_foley, audio_levels and its self-test, town_clips, transit_clips, figures, unit_tests PASS. FAIL there: `bake_links` (bakes not run yet) and `prop_instances` (step 2 below) are real; `check_secrets` (overlay is no git repository), `station_pictures` (pointer file in my worktree) and `ledger` (written new since) came from the overlay. **A full run with exit code 0 has not been seen.**
- `rebuild_all.sh --check` 0 FAIL, also on a trial merge with `fr/r5arms`; `--selftest` 0 FAIL. `test_look_check.py` 71 of 71.
- Not run: `smalllife`, `rail_smoke.sh`, `test_all.sh` as a whole, `check_ways_back.py` for the whole town.

## Integrator, in this order

1. Merge `fr/r5tools`. Two conflicts, take the file of `fr/r5tools` whole in both: `Tools/verify_all.sh` against `fr/r5arms` (both add `figures`; mine reads their exit code 2) and `Tools/unity/zip_split.py` against `fr/r5docs` (they brought in the PR's file unchanged).
2. `/home/user/bpyvenv/bin/python Tools/world/blender/streets_kit.py --instances`. The committed list and the one in the main tree still hold `pr_bicycle_058`, `pr_mailbox_018` and `pr_shed_026` from before c9c149c5. Commit `Prop_Instances.json`.
3. Commit the `iwatsuki_lanes.json` of the main tree: the committed one is older (66 values).
4. Unity: build the world, then bake, from the new layout. The meshes need no rebuild for the moved props; if they are rebuilt, run `check_clearance.py` again.
5. Fill in the states of the findings, then `python3 Tools/fr_ledger.py`; else the step `ledger` fails.
6. `bash Tools/verify_all.sh` must end with exit code 0, then `bash Tools/test_all.sh`.
7. After the Windows build: `python3 Tools/unity/zip_split.py Builds/Windows-Game <folder>/<name>`.

Written by Unity only: the town scenes, their bakes and generated assets. None is in this branch.

For HANDOVER.md (belongs to `fr/r5docs`): 23 suites instead of 21, `smalllife` now runs in `test_all.sh`, exit code 2 of `verify_all.sh`.

## Left

- Prop pairs further than 40 m from both walk routes: `pr_mailbox_036`/`037` (120 m), `pr_crates_006`/`pr_nobori_010` (95 m), `pr_bicycle_033`/`pr_hosereel_020` (92 m), `pr_vendingmachine_001`/`002` (57 m), `pr_nobori_004`/`pr_orangepost_002` (45 m).
- Edge strip of `b_plaza_canopy` from behind: needs a picture.
- `winding.py` on finished buildings: its rules do not fit them (rooms seen from inside, roof tubs), it reports many sound parts.
- `LimitMixedOverlap` passes over the willow lamp; `IwWorldValidate` counts it.
