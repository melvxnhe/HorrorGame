# 15 Tools, tests, docs, repository

**Read completely:** GameAssembler (core, Rail), GameBuild, IwWorldBuild, LookLabBuild, IwWorldBuilder (core, Lighting), GameplayTests, EdgeRideTests, RailSmoke, run_method / log_guard / verify_all, all compile checks, README, WORLD, HANDOVER, HUMAN_TODO, CLAUDE.md, .gitignore, .gitattributes. **Partly:** GameAssembler.Cafe / Car / Transit, RailScenes, RideTests, MenuTests, ShareTests; of the other suites every check name, every early exit and every WARN, not every line. DECISIONS.md and PLAN.md only by search.

**Not checked:** anything that needs Unity (no suite, bake or build was run). `Tools/game/compile_check.sh` needs `Library/`. Not run: `audio_check_set.sh`, `test_audio_check.py`, `audit_empty.py`. `test_look_check.py` was stopped after 75 s; the lines printed until then were OK.

**Run today without Unity, all green:** world compile check (17 assemblies, 25 s), the 7 suites in `Tools/unity/tests` (377 checks), check_secrets, look_check on `Captures/evening` (32 / 32), check_lanes, test_build_lanes, test_build_map, validate_layout, check_walkable, check_clearance, town / transit / bike audio checks, clip checks for bike, car, share, transit. **Broken:** `cafe_clearance.py` (15-11), `Tools/game/compile_check.sh` in a fresh container (15-15).

**Answers to the questions that are not findings**
- Running a step twice is safe: the assembler and all patch batches delete their own root first. The game holds no stored links into the world objects a patch replaces, so world patches after assembly are fine. The harm comes from re-assembling without a bake (15-1) and from building without assembling (15-4).
- The build packs only the nine game scenes. The developer console is only in GAME_DEV / development builds. Left over but harmless: the LookLab assembly with three start-up hooks (`-ftfCapture`, `-ftfKeyTour`, audio capture) is compiled into every player, and `-railSmoke` / `-perfWalk` work in release builds. Eight Look Lab textures and skies are used by the town on purpose, so `Assets/LookLab/Art` must stay.
- Dead code is small: no runtime class of the game is unused; only `FtfMicTrigger` in the audio package is referenced nowhere.

**Good, leave alone:** assembly borders; the generated-scene approach; the taxi, bus, train and traffic suites (real code, early exits count as FAIL); RailSmoke as the pattern for the player test; LFS rules; the key scan.

**Target for the documents:** README (what it is, play, build) - CLAUDE.md (rules, area table, rebuild and check commands, 6-8 KB) - HANDOVER.md (state, setup, one rebuild order, traps, open items) - `Design/<Phase>/HANDOVER.md` (details per phase) - HUMAN_TODO.md (Play / Listen / Decide / Done) - DECISIONS.md unchanged - PLAN.md, REVIEW_LOG, LOOK_LOG, AUDIO_LOG in a history folder.

**Missing tests, most useful first:** the `-gameSmoke` player run (15-2); exceptions as FAIL (15-3); "every baked light and probe is really baked" (15-1); "all nine scenes assembled with the current assembler" (15-4); Continue across scenes; saving in a station; night and day scenes in play; a 20-minute soak.
