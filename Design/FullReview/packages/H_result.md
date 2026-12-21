# Package H: result (branch fr/h)

"Unity" in the last column: the check exists but only the integrator can run it. Decisions: FR-80 to FR-89.

| Finding | Status | How | Check |
|---|---|---|---|
| 15-1 café bake lost at every assembly | done, needs batches | `GameAssembler.TakeBaked` keeps the baked objects and their file IDs; `restore_cafe_ids.py` repairs today's scenes: 91/91, 57/57, 55/55 linked on a copy (today 47, 47, 11). | "bake links kept"; `restore_cafe_ids.py --check`; validator and bake "every baked light and probe has bake output" (Unity) |
| 02-2 build from stale scenes | done | `AssemblyStamp` + `GameSceneChecks` before every build; a FAIL gives no player (`-allowIncomplete` = trial). | `GameSceneChecks.RunBatch` (Unity) |
| 12-2 details vanish early | done | `lodBias` 1 (was 0.3). | `FtfProjectSetup.ValidateBatch` |
| 12-3 no occlusion | code done, needs batch | `IwWorldBuilder.OcclusionBatch`; only opaque buildings and walls hide things. | validator "occlusion data"; pictures with and without (below) |
| 12-4 small props at any distance | done, needs batch | Layer 9 `SmallProp`, shadow 40 m, drawn to 200 m (`IwDrawDistance`); kits that glow are left out. | validator `CheckKitLayers` (Unity) |
| 12-6 no census | done | `-renderCensus` in the player, `render_census.sh` / `.bat` / `.py`: 8 places x 8 directions. | needs a build; the comparison is tested on made-up files |
| 12-7 flat chunks cast shadows | done, needs batch | Off for paint, decals, far strips, gratings; the ground keeps casting. | validator `CheckPerf` (Unity) |
| 12-10 build size and load | done | LZ4HC, ten largest assets per type in the report, `FTF-LOAD <scene> <s>` in the log. | build report |
| 12-11 probes with intensity 0 | done, needs batch | Not built any more; the patch removes them. | validator `CheckPerf` (Unity) |
| 14-1 licences | done | `Licences/` with 8 files next to the game. **The build FAILs until K's full Noto text is merged.** | `GameBuild.LicenceProblems` |
| 14-12, 15-4, 15-6, 15-13 | done | One build (`GameBuild`; `IwWorldBuild` deleted), 0.2.0, own icon, `build.json`, `BuildInfo.Label`, no analytics, no EmojiOne files. | `GameBuild`, `ProjectSettings` |
| 15-3 exceptions pass | done, one ask | `log_guard.sh` fails on exceptions, assertions and crashes; allow list with one entry. No false alarm on the 19 real logs. | made-up logs |
| 15-15 broken compile checks | done | `Tools/game/compile_check.sh [all\|runtime\|editor]`; runtime is compiled as a release player. Three old scripts deleted. | run: PASS; `UnityEditor` in run-time code: FAIL |
| 15-5 no single rebuild / test command | done | `Tools/rebuild_all.sh` (13 stages, each with its check, `--from`, `--only`, `--dry-run`), `Tools/test_all.sh` (20 suites, 3 more with `--all`). | both tried with stand-ins; layout + café patch and lanes run for real: files byte for byte the same |
| 15-11 café check only warns | done | `cafe_build.py` exits 1 when the walk-path check fails or cannot run; `Tools/setup_env.sh` makes the Python environments (scipy was missing: the layout could not be built either). | walk-path check run: 0 failing |
| 15-12 checks that cannot fail | done, asks | Own rows in five suites ("FR H" regions): no-parking zone, picker line, walk, layout, stop lanes, settings save. | the suites (Unity) |
| Validator's false FAIL | done | "first enabled scene hosts the main menu", "game scenes before the Look Lab scenes". | `IwWorldValidate` |
| 02-17 menu over the town | code done, needs batch | `MenuTownCapture.CaptureBatch`: glide start / middle / end and "with saves", 16:9 and 21:9, to `Captures/menu_town`. | `look_check.py Captures/menu_town` |

Not done: the riding captures C asks for (04-17); they need play mode and belong to no package.

## Batches for the integrator, in this order

0. Merging: conflicts only at the end of `DECISIONS.md` and, with C, D and J, at the end of `PhoneTests.cs` (keep both sides; tried with `git merge-tree` on 2026-12-21). Unity closed. `Tools/setup_env.sh` once (it adds scipy to `/home/user/bpyvenv`). Merge every package first: any later edit in `GameAssembler*`, `Runtime/Menu`,
   `Runtime/Phone`, `Runtime/UI` or `Content/*.json` makes the scenes stale and needs a new assembly.
1. **With a re-bake (the plan):** `Tools/rebuild_all.sh --from import`, or `--from layout` / `--from meshes` when package I changed the generators. It ends with tests, captures and builds;
   `--to occlusion` stops before them. `restore_cafe_ids.py` is not needed then.
2. **Without a re-bake:** `python3 Tools/world/restore_cafe_ids.py`, the same with `--check` (all PASS), then with `Tools/unity/run_method.sh`: `FtfLook.EditorTools.FtfProjectSetup.ApplyBatch`,
   `Iwatsuki.EditorTools.IwWorldBuilder.PatchPerfBatch`, `Game.EditorTools.GameAssembler.AssembleAllBatch`, `Iwatsuki.EditorTools.IwWorldBuilder.OcclusionBatch` (last).
3. Once, after the bakes: `AssembleAllBatch` a second time. "bake links kept" must PASS and `restore_cafe_ids.py --check` too. This is the proof for 15-1.
4. Occlusion must not change a pixel: `IwWorldCapture.CaptureBatch -iwRes 960x540 -iwOut /tmp/cull_on`, again with `-iwOut /tmp/cull_off -iwNoCull`, then
   `python3 Tools/unity/picture_diff.py /tmp/cull_on /tmp/cull_off`. `-iwNoCull` also lifts the 200 m limit: a few pixels of far small props are fine, a missing wall is not.
5. `GameBuild.BuildLinux -ftfDev`, then `SAVE_BASELINE=1 Tools/game/render_census.sh` and commit the baseline. Run it twice: the second run with `TOL=0` must PASS.

If the first bake reports baked lights without output although the picture is right, look at `light.bakingOutput.isBaked` in batch mode: I could not see it run. `restore_cafe_ids.py --check` is independent of it.

## Asks

- **A:** in `rail_smoke.sh`, after `rc=$?`: `source "$ROOT/Tools/unity/log_guard.sh"; ftf_log_guard "$LOG" rail_smoke || rc=3`.
- **F / integrator:** `MenuController`: `versionLabel.text = BuildInfo.Label;` and `SceneLoadLog.Begin();` before `LoadSceneAsync`. In `MenuSettingsApplier.ApplyQuality` the
  `IwDrawDistance.SetDistances` line of F's result file. My row "settings.Save ..." needs F's `GameSettings.PathOverride` and FAILs without it.
- **G / integrator:** `GameSession`: `SceneLoadLog.Begin();` before `LoadSceneAsync`. `SaveSystem`: `d.buildId = BuildInfo.Label;`.
- **K:** `restore_cafe_ids.py --check` in `verify_all.sh` (exit code 2 = LFS files missing, not a FAIL); the EmojiOne row can go, the files are deleted.
- **Owners of the old rows**, now covered by mine and better removed: RideTests "NoPark zones refuse parking" (literal `true`), GameplayTests "slot 1 shows its header" and the walk WARN,
  PhoneTests "layout not readable" WARN, IwTrafficTests "stop sign: N/A".
- **Lead:** `.gitattributes`: `OcclusionCullingData.asset filter=lfs diff=lfs merge=lfs -text`, before the first occlusion data is committed.

## What a tester should look at

- Streets with a long view (lanterns, plaza, P1, crossing): walk and turn fast. Does anything vanish that should be seen, above all behind fences, through windows and from the bike?
- Pots and bins at 200 m and their shadows at 40 m on a sunny street (day scene): does the edge show?
- Café in the evening: lamps as soft as in the captures before 2026-12-20, no hard second light.
- Menu: the version text with the commit still fits bottom left. Windows: icon, `Licences/`, start time.

## Lines for the tracking files

- **HANDOVER:** new section "Rebuild and check": `Tools/setup_env.sh`, `Tools/rebuild_all.sh --list`, `Tools/test_all.sh --list`; the run orders at lines 226, 258-262 and in the phase sections point there.
  Line 178: the guard also fails on exceptions, assertions and crashes. Line 218: `Game.EditorTools.GameBuild`. Line 263: with a `Library` folder `Tools/game/compile_check.sh all`, in a
  fresh container `Tools/world/unity/compile_check.sh`. Lines 259, 405: environments from `setup_env.sh`. Line 620: delete. Trap: "after an edit in assembler, menu or phone code the build refuses the scenes: run the assembly".
- **LIGHTING.md** 177 and **Tools/README.md** 28-29: `dev_cycle.sh`, `compile_check.sh`, `compile_check_pkg.sh` are gone. `Tools/world/README.md` 9: `setup_env.sh`.
- **CLAUDE.md** folder layout: `Tools/rebuild_all.sh`, `test_all.sh`, `setup_env.sh`.
- **HUMAN_TODO:** `Tools/game/render_census.bat` on the PC (GPU times at 64 fixed views); the icon is a placeholder drawing, a legal company or product name is still open.
- **LOOK_LOG:** a row for the captures after the rebuild (lodBias, shadows, occlusion) and one for the menu over the town.

## Checks I could not run

Everything in Unity: assembly twice, bakes, occlusion, all suites, captures, builds, census. Run here: 12 assemblies compile, both compile modes, secrets, and the script tests named above.
