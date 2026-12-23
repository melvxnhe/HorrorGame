# HANDOVER

The start point of a new session: what exists, how to set up, how to rebuild, how to check, the traps, and what is open.
Last full rewrite: 2026-12-23 (phase FR). Long history is not here: how each phase was built is in [Design/HANDOVER_HISTORY.md](Design/HANDOVER_HISTORY.md) and in the folders under `Design/`.

## Where things stand

The project is a playable first-person game world without a story yet: a summer evening in Iwatsuki (Saitama), a café, a phone, and a bike, rental scooter, car, taxi, bus and train to ride.
**Not built:** the story, characters that act, scares, drink-making in the café, real video clips for the phone's feed.

| Phase | What | State | Section |
|---|---|---|---|
| 1 | Look Lab: the look (post stack, lighting rules, camera feel, UI style) | finished, on `main` | "Look Lab" |
| B | Audio package | finished, on `main`; listening sign-off open | "Phase B (audio)" |
| W, U1, U2 | The town | built; look sign-off open | "Phase W" |
| C | Playable core and the café | built | "Phase C" |
| T | Town audio: bell, chime, cicadas | built | "Phase T" |
| TL | Town life: phone in the hand, place beats, traffic, trains | built | "Phase TL" |
| R | Train ride 岩槻 to 東岩槻 | built | "Phase R" |
| BK, CR, SC, TX | Bike, car rides, share scooters, taxi and bus | built | one section each |
| **FR** | **Full review of everything, repairs, and the graphics loop** | **in progress** | **"Phase FR"** |

Open on the owner's side: [HUMAN_TODO.md](HUMAN_TODO.md) (one playtest list and the open questions).

## Read in this order

1. [CLAUDE.md](CLAUDE.md): rules and key numbers (loaded by itself in every session).
2. This file.
3. [README.md](README.md): how to run the game, all keys. [LOOKLAB.md](LOOKLAB.md): the same for the Look Lab demo.
4. [DECISIONS.md](DECISIONS.md): every decision with its reason. Read the rows of the area you touch.
5. By area: town [WORLD.md](WORLD.md) and [Tools/world/README.md](Tools/world/README.md); light [LIGHTING.md](LIGHTING.md) sections 13 to 16; look package [Assets/FtfLook/README.md](Assets/FtfLook/README.md); audio package [Assets/FtfAudio/README.md](Assets/FtfAudio/README.md); all scripts [Tools/README.md](Tools/README.md).

[PLAN.md](PLAN.md), [REVIEW_LOG.md](REVIEW_LOG.md), [LOOK_LOG.md](LOOK_LOG.md) and [AUDIO_LOG.md](AUDIO_LOG.md) are history. They explain why things are as they are; they are no to-do list.

## What exists

| Folder | What |
|---|---|
| `Assets/FtfLook/` | Look package: camera, filter, presets, head bob, fades, UI prefabs. Knows nothing of the game. |
| `Assets/FtfAudio/` | Audio package: mixer, ambience, footsteps, stings, voice, 57 clips. |
| `Assets/Iwatsuki/` | The town: layout, models, materials, own shaders (`Shaders/`), traffic, trains, bus, town sound, stations, and the scenes. |
| `Assets/Game/` | The game: player, interaction, phone, menus, saving, rides, café wiring. Content as data in `Content/*.json`. |
| `Assets/LookLab/` | The measurement demo of phase 1. The town and the café still use some of its textures (`Art/Textures/`), so do not delete the folder. |
| `Tools/` | Generators, tests, players' scripts, checkers. |
| `Design/` | Plans and results per phase. `Design/FullReview/` = phase FR. |
| `Captures/` | Pictures and measurements (LFS). |
| `docs/` | The two reports (look and audio). Source of truth, never edited. |

**References go one way:** `Game` -> `Iwatsuki` -> `FtfAudio` -> `FtfLook` / `FtfLook.UI`. Each has an `.Editor` assembly. `LookLab` uses the packages; nobody uses `LookLab`.

**Scenes** (`Assets/Iwatsuki/Scenes/`): `Iwatsuki_Evening` (holds the main menu), `Iwatsuki_Night`, `Iwatsuki_Day`, and in `Station/` the two stations and the train carriage, each for evening and night. All nine are **made by code and never edited by hand**.
The Look Lab scenes are in `Assets/LookLab/Scenes/`.

## Setting up a fresh cloud session

```
git lfs pull && git lfs checkout      # textures, models, sounds, bakes; a pointer file gives odd errors later
bash Tools/setup_env.sh               # the two Python environments (bpy for models, audio for sounds); --check only looks
export PATH="$HOME/.local/bin:$PATH"
unity --version                       # Unity CLI; missing: curl -fsSL https://unity.com/install.sh | bash
unity editors                         # needs 6000.3.29f1
unity install 6000.3.29f1 -m windows-mono --yes --accept-eula --non-interactive --set-default    # about 9 GB
unity license status                  # needs "Unity Personal"
```

- **License:** signing in is a browser step only the owner can do (`unity auth login`, the link lives 5 minutes). Without it the Editor ends with code 198.
- **Editor path:** `/root/Unity/Hub/Editor/6000.3.29f1/Editor/Unity`. Elsewhere: set `UNITY_EDITOR` and `UNITY_DATA` (`Tools/unity/editor_env.sh`).
- `xvfb-run` must be there. Japanese letters in the generators need `fonts-noto-cjk`.
- The first Editor start imports the project; allow 15 minutes or more.
- No graphics card: pictures are drawn by software and are slow. Frame rate cannot be judged here, and the Windows game cannot run here.
- **ElevenLabs** only when you make a voice or a sting: read DECISIONS A1 first. In the cloud `ELEVENLABS_API_KEY` holds a placeholder; the real key is added on the way out. It never goes into a file, a log or a commit.

## Rebuild

`Tools/rebuild_all.sh` is the one rebuild order (FR-89). Each stage checks itself and stops at its first error. One Unity process at a time.

```
Tools/rebuild_all.sh --list                # the stages: env layout data meshes import world rail assemble bake occlusion tests captures build
Tools/rebuild_all.sh --dry-run             # print the commands only
Tools/rebuild_all.sh --from world          # after a change of the scene code
Tools/rebuild_all.sh --only assemble,occlusion    # after a change in menu, phone, café wiring or Assets/Game/Content/*.json
```

What to run after which change:

| You changed | Run |
|---|---|
| Game code that no scene stores (runtime code) | nothing; compile and test |
| `Assets/Game/Content/*.json`, menu, phone, assembler or café code | `assemble`, `occlusion` |
| `IwWorldBuilder*`, `IwWorldConfig`, `IwMaterialBuilder`, station or carriage builders, the layout | `--from world` (takes the bakes away, then makes new ones). When a patch batch covers the change: the patch, then `assemble`, `Game.EditorTools.GameSceneChecks.ConfirmWorldBatch`, `occlusion` |
| Layout (`Tools/world/layout/`) | `--from layout`. `cafe_layout.py` must follow `build_layout.py` |
| Models of the town | `--from meshes` |
| Vehicles, bike, scooter, bus, taxi, train models | `--only models`, then the patch batch of the part |
| Lamps, sky, light numbers | `Iwatsuki.EditorTools.IwWorldBuilder.RelightAndCaptureBatch` to try; the final scenes come from `--from world` |

**Four generators are not in `rebuild_all.sh`** (seen 2026-12-23). Run them by hand, with `/home/user/bpyvenv/bin/python`:

- `Tools/world/textures/town_wear.py` after a layout change (it paints where the ground is worn), before the `meshes` stage.
- `Tools/world/blender/streets_edges.py` **after** the `meshes` stage: it lays leaves and soil over the finished ground.
- `Tools/world/cafe/cafe_items.py`, then Unity `Game.EditorTools.ItemModelBuilder.BuildBatch`: the close-up models of the pocket items.
- `Tools/world/sky/make_skies.py`: the painted skies (`--check` compares only).

Patch batches change one part of the built town scenes and keep the bakes. All are in `Iwatsuki.EditorTools.IwWorldBuilder`: `PatchTrafficBatch`, `PatchTransitBatch`, `PatchTrainsBatch`, `PatchBeatsBatch`, `PatchTownBatch`, `PatchPropsBatch`, `PatchPerfBatch`.
Rail: `Game.EditorTools.GameAssembler.PatchTownRailBatch`, `PatchRailStationsBatch`.

**Always last:** `Iwatsuki.EditorTools.IwWorldBuilder.OcclusionBatch` (about 1 minute per scene).

## Check that nothing is broken

```
Tools/test_all.sh --list          # 21 suites, and 4 long ones
Tools/test_all.sh                 # all short ones, one table at the end; results in Logs/tests_<date>/
Tools/test_all.sh --only phone,menu
Tools/test_all.sh --all           # also UI stress, traffic soak, the scripted train ride and the scripted evening (build the Linux player first)
```

| Check | What it does | Needs |
|---|---|---|
| `bash Tools/verify_all.sh` | keys, credits, look, sound levels, bake links, prop list | Python and the real LFS files (with pointers the sound and bake checks fail or say NOT CHECKED), a few minutes |
| `bash Tools/game/compile_check.sh all` | compiles all 12 assemblies, for the Editor and for a release player | an imported project, no licence |
| `bash Tools/world/unity/compile_check.sh` | the same with stubs, for a container without Unity | dotnet 8 |
| `Tools/unity/run_method.sh Game.EditorTools.GameSceneChecks.RunBatch` | are the nine scenes complete and up to date | Unity |
| `bash Tools/game/town_smoke.sh [steps]` | a scripted evening in the player, 4 to 7 minutes | Linux player |
| `bash Tools/game/rail_smoke.sh [HH:MM]` | the scripted train ride, about 7 minutes | Linux player |
| `bash Tools/game/ui_stress.sh <round>` | every menu and phone page at 9 sizes; must report 0 issues | Unity |
| `bash Tools/game/ride_shots.sh` | 24 pictures from the bike and the scooter | Unity |
| `bash Tools/game/render_census.sh` | counts what is drawn at 64 fixed views and compares two versions | Linux player |
| `bash Tools/game/perf_walk.sh <out> evening` | CPU time on a walk | Linux player |

The Linux player: `Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev` -> `Builds/Linux-Game/Iwatsuki.x86_64`. The scripted runs work only in a `-ftfDev` build.
The game for Windows: `Game.EditorTools.GameBuild.BuildWindows` -> `Builds/Windows-Game/Iwatsuki.exe`. `GameBuild` refuses scenes that are incomplete or old; `-allowIncomplete` is for trials only.

After a change that can be seen: pictures with `Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch -iwRes 960x540`, then `python3 Tools/look_check.py <folder>` and `python3 Tools/walk_mean.py <walk folder> --target 23.5 --tol 0.5` (night 12.5), and a row in LOOK_LOG.md. The town's walk mean is the mean of both routes.

## Phase FR (full review and graphics loop)

Started 2026-12-21. The owner asked for a review of the whole game, then for all faults to be repaired, then for the best graphics the project can have. It is the current phase; the integration branch is `fr/int`.

- Plan [Design/FullReview/PLAN.md](Design/FullReview/PLAN.md); all findings with their state [LEDGER.md](Design/FullReview/LEDGER.md) (written by `Tools/fr_ledger.py`); result of each package `Design/FullReview/packages/*_result.md`; graphics [GRAPHICS_LOOP.md](Design/FullReview/GRAPHICS_LOOP.md), `graphics/R1_PLAN.md`, `graphics/R2_PLAN.md`, `graphics/r1/`, `graphics/r2/`.
- Decisions: DECISIONS FR-1 to FR-274 (which numbers belong to whom: the head of that table).

### What is different in the game now

- **Time.** A new game starts at **17:58** on Friday 15 August 2025 (FR-1). One game minute is one real minute. The town follows the clock whenever a scene is loaded: day 04:50-16:29, evening 16:30-19:19, night 19:20-04:49 (FR-2). The light does not change while you walk. A save loads into the town of its own hour (FR-71).
- **Start place.** The player starts on the south pavement of Route 122 (layout spawn `start`). The spawn `origin` is only for pictures and tests.
- **Café.** In the night town it is open and lit until **22:00**, then closed and dark (FR-260; `CafeHours.ClosesAt`). It changes only when nobody can see it. The evening scene has no hours.
- **Rides.** The last bus for a new game leaves the museum stop at 18:17. The called taxi comes in 1 to 2 minutes and drives to five places and to the station. The bus, the train and the taxi at 東岩槻 take money from the player's card or cash. Steering is calmer at speed (FR-31). Share port C is in the coin park on Prefectural Road 2 (FR-30).
- **Phone.** With the phone in the hand, E puts it away and uses the thing in reach with one press (FR-240). The phone has quiet sounds of its own.
- **Saving.** Autosaves also after rides and when you leave through the pause menu (FR-242). Closing the window does not save.
- **Sound.** Doors, drawers, switches, pickups, the café's rooms and night crickets have sounds. All levels are in one table (`Tools/audio_levels.json`).
- **Menus.** Credits page with every name, pad buttons in all prompts, key rebinding, no microphone question while nothing uses it.
- **Picture, round 1.** New painted skies, own shaders for street, plants, windows, paint and shop rooms, lamps that light the ground, furnished shop windows, worn ground with soil and leaves at its borders, new light in the café and at the stations. LIGHTING.md sections 14 to 16.
- **Speed.** Static occlusion data, shorter draw distance for small things, far versions, merged shadow casters. In 23 fixed evening views against the state before: about a third fewer triangles and draws (`graphics/r2/LO_result.md`).

> **PLACEHOLDER, graphics round 2:** packages P1 to P10 are being built (2026-12-23). Write here what they changed, with their DECISIONS rows FR-290 to FR-389, when they are merged.

> **PLACEHOLDER, final build:** the committed town scenes are still those of 43796a20 (2026-12-22, before graphics round 1). Write here the commit of the final scenes, the test table, the walk means, the build name and size.

### Traps of this phase

Scenes and builds:

- **Two stamps per scene.** `AssemblyStamp` (menu, phone, café, content: FR-81) and `IwWorldStamp` (streets, stations: FR-134). After an edit of their code the build refuses the scenes. Run the stage from the table above. `ConfirmWorldBatch` only when you know that the scenes are right.
- **A public number of a component is stored in the scenes.** Changing its default in C# does nothing until the scene is patched or assembled. `Tools/audio_levels.py` finds this for sounds; `--set IwBusSystem.fxGain=0.5` tries a value.
- **The night scene has two sets of light** (open and closed café). `BakeNightBatch` bakes both and takes twice as long (about 70 minutes, an estimate). Never bake it with `Lightmapping.Bake` by hand. The folder `Assets/Iwatsuki/Scenes/Iwatsuki_Night_Open/` belongs to the scene and must be committed with it.
- **A light bake needs 3 to 4 GB, the night bake 6 to 7 GB.** Run nothing else beside it: Linux kills the light baker without a clear message.
- **A quick bake** (`-iwBakeQuick`) is for judging only and is never committed.
- **Umbra.** The engine module `com.unity.modules.umbra` must stay in `Packages/manifest.json` (FR-155). Without it a build has no occlusion culling and says so in one log line only. Builds from before 2026-12-22 have none.
- **Merged shadows exist only in a built player** (`IwShadowMerge`, FR-274). A shadow that is wrong in the game and right in the Editor comes from there; `IwWorldCapture -iwShadowMerge` shows it in the Editor. After a change of that file raise its `BuildCallbackVersion`.
- **A run fails on any exception in its log**, also with exit code 0 (`Tools/unity/log_guard.sh`). Known harmless lines: `Tools/unity/log_allow.txt`. `run_method.sh` repeats a run once when the Editor crashes (139) before it prints its first line.
- **LFS in a worktree:** with the filter off, `git checkout -- <file>` leaves a pointer.

Town and pictures:

- **Large meshes are cut into cells:** look for `Streets_Walls_c08_09`, not `Streets_Walls` (FR-91). An FBX that did not really change: compare with `Tools/world/blender/fbx_diff.py <old> <new>` and restore it.
- After every change of the layout's props: `/home/user/bpyvenv/bin/python Tools/world/blender/streets_kit.py --instances` (`--check` runs in `verify_all.sh`).
- **How a material looks** is set in `Tools/world/materials/looks/*.json`, **how strong each lamp is** in `IwTimeSet` in `Assets/Iwatsuki/Editor/IwWorldConfig.cs`.
- A material with holes (leaves, letters) needs a shader that can cut out (FR-250); `IwMaterialBuilder` stops on others.
- All town textures together must stay under 290 MB (now 282).
- Layers 8 `Vehicle`, 9 `SmallProp`, 10 `LowProp` are in `ProjectSettings/TagManager.asset`; keep them.
- `render_census` can write 0 for one view and count its neighbour twice: leave such views out on both sides. The baseline file `Tools/game/render_census_baseline.json` does not exist yet (`SAVE_BASELINE=1` writes it).

Game code:

- **A new prompt outside `Interactor`** asks `TransitCommon.PromptAllowed` and `Interactor.UsePressed`, so that it also works with the phone in the hand.
- **A new black screen during a trip** uses `GameRoot.Blackout`; the phone's messages wait for it.
- Autosaves run over several frames: code that touches save files calls `SaveSystem.CompleteAutosave()` first. `SaveData.scene` is where a save was made; `GameScenes.AtClock` says where it loads.
- Things that exist only while playing, not in the scenes: `InteractionAudio`, `FirstHints`, `PhoneAudio`, `StationRoom`. For clean pictures set `FirstHints.Suppressed`.
- **Phone:** the screen is a mask. A new list takes `RectMask2D` with `PhoneStyle.MaskSlop`. A text with "..." shows nothing when its box is lower than 1.21 x the letter size. Positions on the map come from `MapLocation` / `MapApp.PlayerPose`, never from the scene's x and z.
- `places.json` and `walkgraph.json` are written by `Tools/game/map/build_map.py`; run `Tools/town_life/place_beats.py` after them. In `feed.json` `posted` is a day and time of the town's calendar.

Sound and credits:

- **A new clip** needs a row in `Tools/audio_levels.json` and its name in `CREDITS.md`. A work under CC BY also goes into `Assets/Game/Resources/Credits/credits.txt` (the page in the game). `Tools/check_credits.py` checks both.
- A new sound in the street multiplies its level by `IwTownSoundscape.OutsideGain` (quieter indoors). Loops of a ride fade through `TransitAudio.Run`.

### Open items of this phase

- Graphics round 2, then the final scenes, bakes, captures, test runs, census baseline and Windows build (the two placeholders above).
- The lit café still colours some ground and far houses outside in the evening and day scenes (repaired for the night only, FR-266). Belongs to P1 of round 2.
- `render_census.sh`, `ride_shots.sh` and the walk sets have not been run on final scenes.
- Written texts that do not agree (café hours, rota, dates on papers; things that messages name and the café does not have): list in HUMAN_TODO "Questions". They are story texts, so the owner decides.
- The death effect must obey "Reduce screen effects" before anything uses it (FR-67).

## Look Lab (phase 1)

The measured reference for the look. Its three scenes stay as they are. Rebuild, pictures and keys: [LOOKLAB.md](LOOKLAB.md). Checks, after a change of the look package:

```
Tools/unity/run_method.sh FtfLook.EditorTools.FtfProjectSetup.ValidateBatch      # Built-in, Gamma, Forward (§10.2)
Tools/unity/run_method.sh LookLab.EditorTools.UiLookCheck.Run                    # 50/50
Tools/unity/run_method.sh LookLab.EditorTools.CameraFeelCheck.Run                # 76/76
Tools/unity/run_method.sh LookLab.EditorTools.LookVerify.Run                     # 49/49
for t in camera_feel looklab ui_timing; do bash Tools/unity/tests/$t/run.sh; done   # 42/42, 35/35, 51/51
python3 Tools/look_check.py Captures/evening/                                    # 32/32
```

Traps:

- After `SetBuilder` or a bake run `LookLab.EditorTools.LookLabAssembler.AssembleAllBatch` again. It rebuilds the whole `LookLabRuntime` object and **puts only the three Look Lab scenes into the build settings** (the game build sets its own list, so this does not hurt it).
- Pictures in batch mode need `EditorLightingBind.BindNow()` after opening a scene, or every reflection is black (LL13).
- Brightness is the mean of a walk, not of one view (L32). Single evening views go from 12 to 56.
- Take final pictures from a clean, committed tree; otherwise they are marked `-dirty`.
- `look_check` fails a picture without a usable edge unless its JSON file says to skip that check.

## Phase B (audio)

Package `Assets/FtfAudio/`; rules and numbers: CLAUDE.md "Audio (phase B)"; reasons: DECISIONS A1-A106; full section: Design/HANDOVER_HISTORY.md.
The Python environment `/home/user/ftf_audio_work/venv` is made by `Tools/setup_env.sh audio`.

```
Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioSetup.ValidateBatch           # also FtfAudioMixerBuilder, FtfAudioPresetBuilder, FtfAudioImportRules .ValidateBatch
for t in audio_math mic step_event town_audio; do bash Tools/unity/tests/$t/run.sh; done
bash Tools/audio_check_set.sh Captures/audio/final                                  # 301 PASS in 104 blocks, 0 FAIL blocks
/home/user/ftf_audio_work/venv/bin/python Tools/audio_levels.py                      # all sounds of the game: level at the ear
```

If you change something that can be heard in the Look Lab set: build with `Tools/unity/build.sh linux`, render with `Tools/unity/audio_render.sh <scenario>`, check, add a row to AUDIO_LOG.md. All renders of a set come from one build.

Traps:

- WAV files must start with `RIFF` (`head -c 4 <file>`); otherwise they are LFS pointers.
- Never put an AudioListener on a camera or rig. Each scene has exactly one, with `FtfListenerFollower`.
- `FtfAudioMixerBuilder.RebuildBatch` breaks every reference to the mixer. `BuildBatch` is safe.
- A folder named `final` is checked strictly: a missing render is a FAIL (A93).
- `player_tour.sh` overwrites `Captures/player-tour/`: restore it with `git checkout`.
- Raw ElevenLabs files in `Tools/elevenlabs/raw/` are never deleted: a new call gives another sound.
- There is no limiter. Two scares at once are not measured (A94): the story phase needs a rule for it.
- No render path exists for the town itself: its levels are computed (`audio_levels.py`) and judged by ear.

Open: the owner's listening (H10), microphone on Windows (H11), sounds too close to the original? (H17).

## Phase W (the Iwatsuki street world)

Contract [WORLD.md](WORLD.md); generators [Tools/world/README.md](Tools/world/README.md); rows W1-W33, U1-*, U2-*, and from phase FR: FR-82..FR-86, FR-90..FR-95, FR-160..FR-257, FR-270..FR-274. The later passes U1 (cars, building depth) and U2 (filled empty land) are in `Tools/world/upgrade/` and `Tools/world/fill/`.

- Everything starts from one file, `Assets/Iwatsuki/Layout/iwatsuki_layout.json`, written by `Tools/world/layout/build_layout.py` and then changed by `Tools/world/cafe/cafe_layout.py`. `build_layout.py --banners` writes only the words of the banners.
- The dev console (key left of 1, or F1) exists in the Editor and in `-ftfDev` builds: `help` lists all commands, for example `spawn origin`, `clock 21:55`, `cafe open`, `fly`. `time` and the key N are switched off in the game: set the clock, then load a save or walk into the station and back.
- Pictures: `IwWorldCapture.CaptureBatch` with `-iwScene`, `-iwRes`, `-iwOnly`, `-iwNoWalk`, `-iwOut`; the flags are explained at the top of the file. The walk sets at 1920x1080 take four times as long as at 960x540.
- `check_walkable.py`, `Tools/world/upgrade/check_clearance.py` and `Tools/world/fill/audit_empty.py` must pass after a layout change.
- Every name on a sign is invented and listed in `Tools/world/layout/NAMES.md`.

## Phase C (playable core and café)

Plan and design `Design/PhaseC/` (PLAN.md, CAFE_DESIGN.md); rows C-1..C-52.

- `GameRoot` holds the mode of the game and the services; `GameSettings` the options (`settings.json`); `SaveSystem` 3 manual slots and 2 autosaves; `GamePlayer` the walker; `Interaction/` doors, drawers, switches, things to take and read; `Phone/` four apps: Kotozute (messages), Sukima (short clips), Michishirube (map), Noriba (scooters).
- Keys: `Assets/Game/Resources/GameControls.inputactions` is written by `Tools/game/make_inputactions.py`; never edit it by hand.
- Café: generators in `Tools/world/cafe/`; `cafe.json` has the states evening, day, night and `night_open`; placed by `GameAssembler.Cafe`. The café's kit pieces come without lightmap UVs on purpose.
- How bright the open café is at night: `LATE` (lamps), `LATE_BOUNCE` (the room), `LATE_BOUNCE_OUT` (pavement and wall) in `Tools/world/cafe/cafe_place.py`. Then `cafe_build.py`, `assemble` and a new night bake.
- Open: drink-making, real clips for Sukima, the story texts (all messages are placeholders), looking around with the arrow keys for players without a mouse.

## Phase T (town audio)

`Design/TownAudio/PLAN.md`; rows T-1..T-11. `IwTownClock`, `IwTownSoundscape` (at most 7 voices), `Assets/Iwatsuki/Audio/Town/town_sound.json`.

- The bell rings at 06:00, 12:00 and 18:00, the chime at 17:00. A new game hears the bell after two minutes. Cicadas end at dusk, crickets sing from 19:30 to 04:30.
- Inside a building (`IwIndoorZone`) the outdoor sound is lower, also the evening bed (`bedOffsetDb`).
- After a change of `town_sound.json` or a clip: `IwWorldBuilder.BuildTownProfileBatch`. Checks without Unity: `bash Tools/unity/tests/town_audio/run.sh`, `Tools/town_audio/simulate.py`, `Tools/town_audio/check.py` (`Tools/town_audio/README.md`).

## Phase TL (town life)

`Design/TownLife/` (PLAN.md, M0.md to M5.md, PLAYTEST.md, STORY_HOOKS.md); rows TL-1..TL-31.

- Phone in the hand (Tab), full screen while the right mouse button is held. Place beats: `Tools/town_life/place_beats.py` writes `beats.json`; a new TV beat needs a row in its `SCREENS`.
- Traffic: `Tools/world/traffic/build_lanes.py` and `check_lanes.py`, `Assets/Iwatsuki/Scripts/Traffic/`. Trains: `iwatsuki_trains.json` (real weekday timetable), `IwTrainSystem`, `IwLevelCrossing`.
- `IwTrafficTests` includes a long run (`IwTrafficSoak.cs`). A car leaves the game only after 3 s out of the picture (FR-130); cars pass a ride that stands at the kerb (FR-132); taxis keep off bus stops (FR-133). The lanes have a turn-round before the closed crossing.
- Traps: setting `Material.shader` clears the keywords; the Standard shader drops emission when the light flag is EmissiveIsBlack (TL-22); the town clock steps about 7 ms, so moving things must smooth it (TL-29); a development build for Windows is over 500 MB as a zip, make two zips.

## Phase R (rail)

`Design/Train/` (BUILD_PROMPT.md, CONTRACT.md, SOUNDS.md, STORY_HOOKS.md); rows R-1..R-24, FR-10..FR-25, FR-220..FR-229.

- Build: `Game.EditorTools.RailScenes.BuildAllBatch` or one kind (`BuildIwatsukiBatch`, `BuildHigashiBatch`, `BuildTrainBatch`), with `-railOnly=evening|night`, `-railNoBake`, `-railQuick`. Pictures: `Game.EditorTools.RailCapture.CaptureBatch -railRes 960x540`.
- The view from the train is made of tiles (`scenery.json`): after `Tools/world/station/scenery.py` run `Game.EditorTools.CarriageBuilder.RebuildTilesBatch`. A new plain colour in a station: run `Tools/world/station/station_art.py`.
- A ride follows the game's mode: a load or the way to the title ends it (FR-18). Every load asks the clock for the time of day (`RailTravel.TimeIn`, FR-16).
- Traps: `GetComponent<T>() ?? AddComponent<T>()` fails in the Editor, use `RailEditorUtil.Ensure<T>`; `SaveSystem.Restored` is an event of the instance; hold a black screen in `LateUpdate`, because `FtfRigSwitcher` writes its fade every frame.
- Open: voices for the announcements, other stations, Saturday timetable, mobile card.

## Phase BK (the city bike)

`Design/Bike/`; rows BK-1..BK-19, FR-31..FR-38. `BikeRider` (on the player) rides a `RideVehicle`; numbers in `RideMath` and `Assets/Game/Content/bike.json`.

- Model `Tools/world/bike/bike_build.py`, sounds `Tools/bike_audio/bike_audio.py`. The stage `assemble` places the bike.
- Steering has a limit of sideways force (`sideAccel`, FR-31); kerbs are found by `RideKerb`; the ride sounds come from the bike's place, not from the head (FR-34).
- Anything added to the bar must stay 0.35 m from the eye; the generator checks it. While the bike is pushed its colliders are off (BK-16).

## Phase CR (car rides as a passenger)

`Design/CarRides/`; rows CR-1..CR-15. The shared core of car, taxi and bus rides: `IwRoutePlanner`, `Rides/IwRide`, `CarPassenger`, `CarRideDirector`. Data `Assets/Game/Content/rides.json`: two placeholder rides, both switched off (`"enabled": false`) until the story uses them (`ride <id>` in the dev console starts one).

- Model `Tools/world/car/ride_body_build.py`, then `PatchTrafficBatch`. Sounds `Tools/car_audio/car_audio.py`.
- Traps: a new scene in an edit-mode test unloads assets, so load the lane graph again after it. No lane crosses the railway.

## Phase SC (rental share scooters)

`Design/Scooter/`; rows SC-1..SC-13, FR-30 to FR-36. `ShareModel`, `ShareSystem`, `ShareScooter`, `SharePort`, data `Assets/Game/Content/share.json`. Same riding code as the bike.

- Model `Tools/world/share/share_build.py`; signs and number plates `Tools/world/share/share_signs.py` (after a change of ports, fleet or prices); sounds `Tools/share_audio/share_audio.py`. Parked scooters are merged into `Assets/Game/Art/Share/Generated/` by the assembly.
- Traps: `NoRideZone.Motor` is static, tests reset it in `finally`; `CharacterController.velocity` is 0 in edit mode.

## Phase TX (taxis and the community bus)

`Design/Transit/` (BUILD_PROMPT.md, RUNTIME_CONTRACT.md); rows TX-1..TX-22, FR-40..FR-49. `IwBusTimetable`, `IwBusSystem`, `IwTaxiTariff` in the town; `TaxiDirector`, `BusDirector`, `TransitAudio` in the game.

- Data `Tools/town_life/bus_timetable.py`, `Tools/world/transit/transit_textures.py`; models `transit_build.py`, `taxi_build.py`, `bus_build.py`; then `PatchTrafficBatch`, `PatchTransitBatch`, `assemble`, `occlusion`.
- **The eastbound corridor is a car trap** (TL-31): a full-size ride starts there only with `ownerRemoves`. Called taxis use it on purpose when it is the nearest kerb that leads to the place (FR-40).
- **The bus starts on only 77 m of road** before the museum stop, so a player there sees it early (FR-46).
- An exit mark after the last stop holds a ride for good; give the ride a plain end stop. Hotspots added while playing need `Interactor.InvalidateLookups()`.

## Traps that always apply

- **One Unity process per project folder.** Editor runs, builds and player renders share `Library/`. A killed Editor leaves `Temp/UnityLockfile`; remove it.
- **After a build `git status` must show no change in `ProjectSettings/`** (a build adds the input actions to the preloaded assets and may change the scene list). Restore it; keep `TagManager.asset`.
- **Containers stop.** Background jobs die a few minutes after a turn ends, files stay. Watch long jobs in the foreground and commit often.
- **Cloud sessions cannot create GitHub releases or push tags** (HTTP 403).
- `python3 Tools/check_secrets.py` prints OK before every commit (about two minutes).

## Known leftovers of the look (accepted)

| Item | Value | Row |
|---|---|---|
| Look Lab menu brightness with its canvas | 25.9, report "about 23" | LL21 |
| Look Lab evening pictures with true blacks | 89 % (Editor), 87 % (player), target 90 % | G33 |
| Look Lab evening bake: reflection 0, indirect 0.5 (night 1 / 1) | differs between the two scenes | G32 |
| Fill lights | 9, report about 30 for a whole house | G31 |
| Lens flares on lamps outside | not built | L34 |
| Windows / Direct3D 11 picture of the Look Lab | built, never judged | HUMAN_TODO H5 |
