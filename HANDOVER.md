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
5. By area: town [WORLD.md](WORLD.md) and [Tools/world/README.md](Tools/world/README.md); light [LIGHTING.md](LIGHTING.md) sections 13 to 18; look package [Assets/FtfLook/README.md](Assets/FtfLook/README.md); audio package [Assets/FtfAudio/README.md](Assets/FtfAudio/README.md); all scripts [Tools/README.md](Tools/README.md).

[PLAN.md](PLAN.md), [REVIEW_LOG.md](REVIEW_LOG.md), [LOOK_LOG.md](LOOK_LOG.md) and [AUDIO_LOG.md](AUDIO_LOG.md) are history. They explain why things are as they are; they are no to-do list.

## What exists

| Folder | What |
|---|---|
| `Assets/FtfLook/` | Look package: camera, filter, presets, head bob, fades, UI prefabs. Knows nothing of the game. |
| `Assets/FtfAudio/` | Audio package: mixer, ambience, footsteps, stings, voice, 57 clips. |
| `Assets/Iwatsuki/` | The town: layout, models, materials, own shaders (`Shaders/`), traffic, trains, bus, town sound, small life, stations, and the scenes. |
| `Assets/Game/` | The game: player, interaction, phone, menus, saving, rides, café wiring. Content as data in `Content/*.json`. |
| `Assets/LookLab/` | The measurement demo of phase 1. The town and the café still use some of its textures (`Art/Textures/`), so do not delete the folder. |
| `Tools/` | Generators, tests, players' scripts, checkers. |
| `Design/` | Plans and results per phase. `Design/FullReview/` = phase FR. |
| `Captures/` | Pictures and measurements (LFS). |
| `docs/` | The two reports (look and audio). Source of truth, never edited. |

**References go one way:** `Game` -> `Iwatsuki` -> `FtfAudio` -> `FtfLook` / `FtfLook.UI`. Each has an `.Editor` assembly. `LookLab` uses the packages; nobody uses `LookLab`.

**Scenes** (`Assets/Iwatsuki/Scenes/`): `Iwatsuki_Evening` (holds the main menu), `Iwatsuki_Night`, `Iwatsuki_Day`, and in `Station/` the two stations and the train carriage, each for evening and night. All nine are **made by code and never edited by hand**. The café, the bike, the car rides, the scooter ports, the taxis and the bus are in the three town scenes only (`GameAssembler`).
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

`Tools/rebuild_all.sh` is the one rebuild order (FR-89, FR-423): 15 stages, each a list of steps. A finished step leaves a marker in `Logs/rebuild/`. The run stops at its first error, and the same command goes on there after the repair or after a restart of the machine. One Unity process at a time; a bake waits until no other Editor runs and 7 GB are free.

```
Tools/rebuild_all.sh --list                    # stages and steps: layout data textures meshes models import patch world rail bake finish checks tests captures build
Tools/rebuild_all.sh                           # everything, or goes on with an unfinished run (--status shows how far it is, --new drops it)
Tools/rebuild_all.sh --from world              # after a change of the scene code: world, bakes, assembly, checks, tests, pictures, players
Tools/rebuild_all.sh --quick --to checks       # coarse bakes (3 to 9 minutes a scene) to judge a change by; never commit those scenes
Tools/rebuild_all.sh --keep-bakes              # patches the finished scenes, keeps the light
Tools/rebuild_all.sh --only assemble,occlusion # single stages or steps; add --dry-run to any call to see the commands only
```

What to run after which change:

| You changed | Run |
|---|---|
| Game code that no scene stores (runtime code) | nothing; compile and test |
| `Assets/Game/Content/*.json`, menu, phone, assembler or café code | `--only assemble,occlusion` |
| `IwWorldBuilder*`, `IwWorldConfig`, `IwMaterialBuilder`, station or carriage builders | `--from world` (removes the bakes, makes new ones). When a patch covers the change, for example traffic: `--only patch_traffic,assemble,confirm_world,occlusion` |
| Layout (`Tools/world/layout/`) | `--from layout`. `cafe_layout.py` must follow `build_layout.py` |
| Models or textures of the town and the café | `--from textures` or `--from meshes`. The borders of the ground (`streets_edges.py`) are always the last model |
| Vehicles, people in them, bike, scooter, bus, taxi, train, station pictures | `--only models` (this stage runs **only when you name it**), then `--only materials,patch_traffic,assemble,confirm_world,occlusion` or the patch of the part |
| Lamps, sky, light numbers | try it in the light lab (LIGHTING.md section 18); the final scenes come from `--from world` |
| `Assets/Iwatsuki/Audio/Town/town_sound.json` | `Iwatsuki.EditorTools.IwWorldBuilder.BuildTownProfileBatch` |
| `Assets/Iwatsuki/Layout/iwatsuki_smalllife.json` | `Iwatsuki.EditorTools.IwWorldBuilder.PatchSmallLifeBatch` (one minute per scene, no bake), then `occlusion` |

Patches change one part of the built town scenes and keep the bakes. All are in `Iwatsuki.EditorTools.IwWorldBuilder`: `PatchTrafficBatch`, `PatchTransitBatch`, `PatchTrainsBatch`, `PatchBeatsBatch`, `PatchTownBatch`, `PatchPropsBatch`, `PatchPerfBatch` (the stage `patch` runs these) and `PatchSmallLifeBatch` (by hand).
Rail: `Game.EditorTools.GameAssembler.PatchTownRailBatch`, `PatchRailStationsBatch`. Café mirrors in the town: `GameAssembler.PatchCafeMirrorBatch`.

**Always last in a town scene:** `IwWorldBuilder.OcclusionBatch` (about 1 minute per scene).

Made once and committed, so no stage runs them (the reasons are in the list `NOT_RUN` of the script; `--check` fails for any other generator without a place):

- The people in the vehicles: `Tools/world/people/people_prepare.py --mh <folder>`; its three CC0 packs are not in the repository. The vehicle generators read only `people/src/*.npz`.
- The pictures in the phone's feed: `Game.EditorTools.PhoneClipRender.StillsBatch`, then `Tools/game/clips/make_stills.py`, after the town is finished.
- Sound generators.

## Check that nothing is broken

```
Tools/test_all.sh --list          # 23 suites, and 4 long ones
Tools/test_all.sh                 # all short ones, one table at the end; results in Logs/tests_<date>/
Tools/test_all.sh --only phone,menu
Tools/test_all.sh --all           # also UI stress, traffic soak, the scripted train ride and the scripted evening (build the Linux player first)
```

| Check | What it does | Needs |
|---|---|---|
| `bash Tools/verify_all.sh` | every check that needs no Editor: keys, credits, look, sounds, bake links, props, figures in the vehicles, view from the train, unit tests, rebuild order, papers | both Python environments, the real LFS files, the Editor's folder (its compiler builds the unit tests); about 4 minutes |
| `bash Tools/game/compile_check.sh all` | compiles all 12 assemblies, for the Editor and for a release player | an imported project, no licence |
| `bash Tools/world/unity/compile_check.sh` | the same with stubs, for a container without Unity | dotnet 8 |
| `python3 Tools/world/unity/shader_check.py <shader>` | compiles a surface shader in all keyword pairs with the HLSL compiler of the installed Editor (no licence), counts texture reads | an installed Editor |
| `Tools/unity/run_method.sh Game.EditorTools.GameSceneChecks.RunBatch` | are the nine scenes complete and up to date | Unity |
| `bash Tools/game/town_smoke.sh [steps]` | a scripted evening in the player, 4 to 7 minutes | Linux player |
| `bash Tools/game/rail_smoke.sh [HH:MM]` | the scripted train ride, about 7 minutes | Linux player |
| `bash Tools/game/ui_stress.sh <round>` | every menu and phone page at 9 sizes; must report 0 issues | Unity |
| `bash Tools/game/ride_shots.sh` | 24 pictures from the bike and the scooter | Unity |
| `bash Tools/game/render_census.sh` | counts what is drawn at 64 fixed views and compares two versions | Linux player |
| `Tools/unity/run_method.sh Iwatsuki.EditorTools.IwDrawCount.CountBatch -iwScene Evening -iwViews <a.json> -iwOut <folder>` | triangles and draws of any list of views, one minute (lists: `Design/FullReview/graphics/views/`) | Unity |
| `bash Tools/game/perf_walk.sh <out> evening` | CPU time on a walk | Linux player |

**Exit codes of `verify_all.sh`:** 0 = every step ran and passed. 1 = a step failed; the last line names it. 2 = nothing failed, but it was not a full run: a step had nothing to work with (LFS pointers, no `bpy`, no Editor) and is named under NOT CHECKED. Then run `git lfs pull` and `Tools/setup_env.sh`. `test_all.sh` counts 2 as a FAIL of its suite `offline`.
**The papers are checked too** (`Tools/check_docs.py`, FR-605, under a second): the names of files, entry points, options and test suites, and the light numbers of LIGHTING.md. Change the paper together with the code, or `verify_all.sh` fails.

The Linux player: `Tools/unity/run_method.sh Game.EditorTools.GameBuild.BuildLinux -ftfDev` -> `Builds/Linux-Game/Iwatsuki.x86_64`. The scripted runs work only in a `-ftfDev` build.
The game for Windows: `Game.EditorTools.GameBuild.BuildWindows` -> `Builds/Windows-Game/Iwatsuki.exe`. `GameBuild` refuses scenes that are incomplete, old, or baked only for a trial (FR-500); `-allowIncomplete` is for trials only.
For zip files build with `-ftfZip` too: without it all data lies in one file of about 800 MB, larger than a part may be (FR-758). Pack a Windows build only with `python3 Tools/unity/zip_split.py Builds/Windows-Game <folder>/<name>`: it makes zip files under 500 MB each and stops when one file of the build is missing in them. A build that was split by hand on 2026-12-20 had lost `unity default resources` and crashed at the start.

After a change that can be seen: pictures with `Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch -iwRes 960x540`, then `python3 Tools/look_check.py <folder>` and `python3 Tools/walk_mean.py <scene folder>/walk <scene folder>/walk2 --target 23.5 --tol 0.5` (night 12.5), and a row in LOOK_LOG.md. The town has two walk routes; give both folders, the target counts for the mean of both. One route alone can say FAIL when all is right (the last evening bake: 21.89 and 24.58, mean 23.24). `rebuild_all.sh` prints the result and does not stop at it.

## Phase FR (full review and graphics loop)

Started 2026-12-21. The owner asked for a review of the whole game, then for all faults to be repaired, then for the best graphics the project can have. It is the current phase, on branch `claude/project-thread-1dr5wr`.

- Plan [Design/FullReview/PLAN.md](Design/FullReview/PLAN.md). All findings with their state: [LEDGER.md](Design/FullReview/LEDGER.md) (written by `Tools/fr_ledger.py`). Result of each package: `Design/FullReview/packages/*_result.md`.
- Graphics: rules [GRAPHICS_LOOP.md](Design/FullReview/GRAPHICS_LOOP.md), what was done and why [graphics/VISUAL_LOG.md](Design/FullReview/graphics/VISUAL_LOG.md), result files in `graphics/r1/` to `graphics/r6/`.
- Decisions: DECISIONS FR-1 on (which numbers belong to whom: the head of that table). Review rounds and their answers in short: REVIEW_LOG.md, last section.

**State on 2026-12-24: finished, one pull request to `main`.** Graphics rounds 1 to 3, eleven review rounds, four picture checks and round 8 (what the blind judges named) are merged; all nine scenes were rebuilt and baked from that state and lie in the repository.

| What | Value |
|---|---|
| Scenes | `git log -1 --format='%h %ad' -- Assets/Iwatsuki/Scenes` |
| Walk means, both routes | evening 21.89 and 24.58 = **23.24** (target 23.5 +- 0.5), night 11.62 and 13.21 = **12.42** (12.5 +- 0.5); LIGHTING.md section 17 |
| Textures of the town | 281.7 MB (limit 480) |
| Tests | `Tools/test_all.sh`: 17 Editor suites, 0 FAIL (gameplay 246, menu 129, phone 139, ride 122, share 129, car 50, transit 161 + 128, rail 213, traffic 173, trains 38, beats 31, small life 52 checks, and four suites in Play Mode); `ValidateBatch` and `GameSceneChecks` 0 FAIL; traffic soak PASS; in the Linux player `town_smoke.sh` 370 PASS and `rail_smoke.sh` 118 PASS; 127 pages in 9 window sizes, 0 issues |
| Draw calls, triangles | 64 evening views: mean 4,472 draw calls and 1.85 M triangles. In the 63 views counted both times that is 70 % fewer draw calls and 59 % fewer triangles than after graphics round 1, before the speed work; no view got heavier. The heaviest is still the station plaza looking west: 21,841 draw calls, 8.4 M triangles (`Captures/perf/render_census_fr.json`) |
| Builds | `builds/` in the project folder: `Iwatsuki_Windows_Review_part1.zip` and `_part2.zip` (725 MB, unzipped 2.0 GB), `Iwatsuki_Windows_Review_Dev_part1.zip` and `_part2.zip` (753 MB); both from 5a597392 |
| Pictures | before and after `Design/FullReview/graphics/final/`; all final views `Captures/world/unity/`, `Captures/rail/` |

Open for the owner: HUMAN_TODO.md (questions at the top, then the playtest).

### What is different in the game now

- **Time.** A new game starts at **17:58** on Friday 15 August 2025 (FR-1). One game minute is one real minute. The town follows the clock whenever a scene is loaded: day 04:50-16:29, evening 16:30-19:19, night 19:20-04:49 (FR-2). The light does not change while you walk. A save loads into the town of its own hour (FR-71).
- **Start place.** The player starts on the south pavement of Route 122 (layout spawn `start`). The spawn `origin` is only for pictures and tests.
- **Café.** In the night town it is open and lit until **22:00**, then closed and dark (FR-260; `CafeHours.ClosesAt`). It changes only when nobody can see it (FR-264, FR-408). The evening scene has no hours; a save made there keeps the café open (FR-409).
- **Rides.** The last bus for a new game leaves the museum stop at 18:17. The called taxi comes in 1 to 2 minutes and drives to five places and to the station. The bus, the train and the taxi at 東岩槻 take money from the player's card or cash. Steering is calmer at speed (FR-31). Share port C is in the coin park on Prefectural Road 2 (FR-30).
- **Phone.** With the phone in the hand, E puts it away and uses the thing in reach with one press (FR-240). It looks like a phone of 2025, its feed shows photographs of the finished town, its map is drawn anew (FR-372 to FR-374).
- **Saving.** Autosaves also after rides and when you leave through the pause menu (FR-242). Closing the window does not save. The load page shows the picture of every save (FR-376).
- **Sound.** Doors, drawers, switches, pickups and the café's rooms have sounds. Insects sing the whole evening and at the stations (FR-412, FR-415). Drinks machines, air conditioners and transformers hum (FR-413). The bus has a cabin sound; a closed car, taxi or bus lowers the street by 10 dB (FR-410, FR-411). At a load the world's sound follows the picture (FR-414). The night drone plays once per game night (FR-417). The sound goes on after headphones are plugged in or out (FR-401).
- **Menus.** Credits page with every name, pad buttons in all prompts, key rebinding, no microphone question while nothing uses it.
- **Picture.** Own painted skies, own shaders, soft light of sky and lamps, lit windows that light the wall round them. Worn roads with stones, doors with porches, shops with rooms behind the glass, a real convenience store, the shrine, plants at the lamps. On the plaza a telephone box, a furnished glass hall, benches and a lamp under the willow; by the railway a damaged fence and a track bed one can see. People instead of dolls in the vehicles. Small life: insects, cloth in the wind, an old tube. New stations; the view from the train is rendered from the town's own models. The closed café has roller curtains and a worn upper floor. What each package did, what was dropped and what it cost: VISUAL_LOG.md.
- **The rider's own body.** On bike and scooter one sees hands, arms and legs. The hand turns with the bar, forearm and upper arm follow it, the shoulder stays behind the eye (`RideArms`, FR-520 to FR-523).
- **Ground and stations.** Earth, yards of fine gravel and fallen leaves sound like grass under the feet (FR-510). The way over the roofs of the flats is closed (FR-430). In each station one ticket machine works; the others are out of order or asleep and give no prompt (FR-488). The printed timetables show the real trains (FR-472), 東岩槻 has its own maps (FR-526), and its drinks machines hum like those in the street (FR-527).
- **Speed.** Static occlusion data, shorter draw distance for small things, far versions, merged shadow casters: in 60 fixed evening views 54 % fewer draw calls and 21 % fewer triangles than before (`graphics/r2/LO_result.md`; before the other packages of round 2). A Linux development player is 904 MB instead of 1041 (FR-420, FR-426); a scene load took 0.97 s instead of 1.64 s in it (FR-425). Frame rate on a real graphics card has not been measured.

### Traps of this phase

Scenes and builds:

- **Two stamps per scene.** `AssemblyStamp` (menu, phone, café, content: FR-81) and `IwWorldStamp` (streets, stations: FR-134). After an edit of their code the build refuses the scenes. Run the stage from the table above. `ConfirmWorldBatch` only when you know that the scenes are right.
- **A public number of a component is stored in the scenes.** Changing its default in C# does nothing until the scene is patched or assembled. `Tools/audio_levels.py` finds this for sounds; `--set IwBusSystem.fxGain=0.5` tries a value.
- **The night scene has two sets of light** (open and closed café). `BakeNightBatch` bakes both and takes twice as long (about 70 minutes, an estimate). Never bake it with `Lightmapping.Bake` by hand. The folder `Assets/Iwatsuki/Scenes/Iwatsuki_Night_Open/` belongs to the scene and must be committed with it.
- **A light bake needs 3 to 4 GB, the night bake 6 to 7 GB.** Run nothing else beside it: Linux kills the light baker without a clear message.
- **A quick bake** (`-iwBakeQuick`, `-railQuick`) is for judging only and is never committed. A town scene says what kind of bake it has (`IwWorldStamp.bake`: full, quick or trial). The scene checks refuse quick and trial bakes; a scene baked before FR-500 says nothing and gets a warning. Lamps placed with tried values (`-iwBalance`) make even a full bake a trial: place them again without it first.
- **Umbra.** The engine module `com.unity.modules.umbra` must stay in `Packages/manifest.json` (FR-155). Without it a build has no occlusion culling and says so in one log line only.
- **A built player is not the same as the Editor.** Merged shadow casters (`IwShadowMerge`, FR-274, FR-420) and static meshes without unused tangents and lightmap coordinates (`IwMeshTrim`, FR-426) exist only there. A shadow, a normal map or a lightmap that is right in the Editor and wrong in the game: look there. `IwWorldCapture -iwShadowMerge` shows both in the Editor.
- The first build of each kind, and a build after a change of these steps, runs without Unity's cache and takes longer (FR-421). That is right.
- **A run fails on any exception in its log**, also with exit code 0 (`Tools/unity/log_guard.sh`). It also fails at "Shader error in" (FR-507). Known harmless lines: `Tools/unity/log_allow.txt`. `run_method.sh` repeats a run once when the Editor crashes (139) before it prints its first line.
- **Run each test suite in an Editor of its own** (`test_all.sh` does). Several in one Editor give false FAILs. `MenuTests` needs an evening scene assembled after FR-370.
- `Resources.UnloadUnusedAssets` in an Editor batch destroys render targets that only a local variable holds: grey pictures that still count as ok (FR-424).
- In a copied `Library` scripts can lack their class ("missing or no valid script", "no FtfLookCamera", "walking rig missing"): force a reimport of `Assets/FtfLook`, `Assets/Iwatsuki/Scripts` and `Assets/Game/Runtime`, then start Unity again.
- **LFS in a worktree:** with the filter off, `git checkout -- <file>` leaves a pointer.

Town and pictures:

- **Large meshes are cut into cells:** look for `Streets_Walls_c08_09`, not `Streets_Walls` (FR-91). An FBX that did not really change: compare with `Tools/world/blender/fbx_diff.py <old> <new>` and restore it.
- After every change of the layout's props: `/home/user/bpyvenv/bin/python Tools/world/blender/streets_kit.py --instances` (`--check` runs in `verify_all.sh`).
- **After a change of layout, houses or walls** also `Tools/world/layout/check_ways_back.py`: it finds places the player can drop into and never leave (FR-430). All checks of the town in one table: WORLD.md, "Pipeline".
- **After work on a mesh** `Tools/world/blender/winding.py <fbx>`: Blender shows both sides of a face, Unity only the front. The whole track bed was invisible from the first build of the town until round 3 because of that (FR-450). The nature, railway, wall and border generators stop by themselves; the others do not.
- **After a change of people, bike, scooter or bus** `Tools/world/people/check_figures.py`.
- **How a material looks** is set in `Tools/world/materials/looks/*.json`, **how strong each lamp is** in `IwTimeSet` in `Assets/Iwatsuki/Editor/IwWorldConfig.cs`.
- A material with holes (leaves, letters) needs a shader that can cut out (FR-250); `IwMaterialBuilder` stops on others.
- **All town textures together must stay under 480 MB**, `IwMaterialBuilder` stops above it. Everything merged stood at 281.4 on 2026-12-24; phase AQ shares the rest out (`Design/AssetQuality/other/LEAD_DECISIONS.md`). First thing to give back: the people at 512 pixels (`size=512` in `CHARS`, `people_prepare.py`), 3 MB.
- **Names that code looks for.** Small life finds laundry by `IW_Bldg_Cloth*`, a hose, a fan and a curtain rod by `IW_Bldg_PipeGrey`, `ACBody`, `SteelDark` (`KEEP` in `buildings.py`). Lit door glass goes dark by day because its name begins with `IW_Window_Lit`. The stations take `Streets_PlazaStone`, `Streets_Asphalt2` and `Bldg_Facade` by name. Do not rename these.
- A blended material on Unity's **Standard** shader cannot be drawn before 2501: Unity puts its queue back to 3000 at the next import, only a line in the log says so. What lies on a wall and needs its shadow uses `Iwatsuki/WallMark` (FR-755).
- `Iwatsuki/Prop` reads its dirt by world position: only for things that stand still. Things that move keep `Iwatsuki/Paint`. `streets_ao.py` skips meshes that already have a colour layer `Col`.
- In `TownRoad_Paint_Color` (and in the road texts above 0.5) alpha is the order in which the paint wears off, not opacity (FR-302).
- The café's table of mirrored lamps is full: 40 of 40. One more needs a larger `IW_ROOM_LAMPS` and `IwRoomLamps.Most` (FR-350).
- A changed wheel or seat position in a vehicle: change the pose constants in `Tools/world/people/people_prepare.py` and make that pose again; it prints how far each hand misses its grip (at most 0.005).
- Layers 8 `Vehicle`, 9 `SmallProp`, 10 `LowProp` are in `ProjectSettings/TagManager.asset`; keep them.
- `render_census` can write 0 for one view and count its neighbour twice: leave such views out on both sides. The baseline file `Tools/game/render_census_baseline.json` is the finished evening town of 2026-12-24.

Game code:

- **A new prompt outside `Interactor`** asks `TransitCommon.PromptAllowed` and `Interactor.UsePressed`, so that it also works with the phone in the hand.
- **A new black screen during a trip** uses `GameRoot.Blackout`; the phone's messages wait for it. "Is the picture black now?" is `FtfScreenFade.AnyFull`, "can the player see it?" is `IwSight.Blocked` (FR-408).
- Autosaves run over several frames: code that touches save files calls `SaveSystem.CompleteAutosave()` first. `SaveData.scene` is where a save was made; `GameScenes.AtClock` says where it loads.
- Things that exist only while playing, not in the scenes: `InteractionAudio`, `FirstHints`, `PhoneAudio`, `StationRoom`. For clean pictures set `FirstHints.Suppressed`.
- Test rows press real keys in edit mode with `TestInput` (`Assets/Game/Editor/TestInput.cs`). Numbers are written with `InvariantCulture`; `ShareTests` scans the sources for it (FR-405).
- **Phone:** the screen is a mask. A new list takes `RectMask2D` with `PhoneStyle.MaskSlop`. A text with "..." shows nothing when its box is lower than 1.21 x the letter size. Positions on the map come from `MapLocation` / `MapApp.PlayerPose`, never from the scene's x and z.
- `places.json` and `walkgraph.json` are written by `Tools/game/map/build_map.py`; run `Tools/town_life/place_beats.py` after them. In `feed.json` `posted` is a day and time of the town's calendar.

Sound and credits:

- **A new clip** needs a row in `Tools/audio_levels.json` and its name in `CREDITS.md`. A work under CC BY also goes into `Assets/Game/Resources/Credits/credits.txt` (the page in the game). `Tools/check_credits.py` checks both.
- A new sound in the street multiplies its level by `IwTownSoundscape.OutsideGain` (quieter indoors). Loops of a ride fade through `TransitAudio.Run`.
- **A source that has to survive a change of the output device** is made known once with `FtfAudioDevice.Keep(source)`. Sources whose owner tests `isPlaying` every frame need nothing (FR-401).

### Open items of this phase

- **Windows.** The two builds of 2026-12-24 were made and packed here, but nobody has started them on Windows yet. The frame rate, the picture under Direct3D 11 and the sound by ear are open (HUMAN_TODO, the playtest).
- **The station plaza looking west** is the heaviest view (21,841 draw calls): open ground, little that hides. The next gain in speed is there. Counted is the evening town only, not the night town, the day town and the stations.
- What the last critics and judges named and what stayed: the rows without a repair in [LEDGER.md](Design/FullReview/LEDGER.md) and the last lists in `Design/FullReview/checks/`.
- Weak spots the builders name themselves: the lanes at the mound are very dark between the lamps; people in vehicles do not move; the player has arms and legs on bike and scooter, but no body; the right side of the train ride is darker than the left; a mast stands in the title picture.
- A gap of about 3 m between the road works in the south-west and a garden fence lets the player behind the edge of the town (at 205, -49; `packages/FIX5_result.md`).
- Written texts that do not agree (café hours, rota, dates on papers; things that messages name and the café does not have): list in HUMAN_TODO "Questions". They are story texts, so the owner decides.
- The death effect must obey "Reduce screen effects" before anything uses it (FR-67).
- Built and switched off, for the owner to decide: crickets that stop for some seconds (FR-418), Low quality without contact shadows (FR-63).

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

Contract [WORLD.md](WORLD.md); generators [Tools/world/README.md](Tools/world/README.md); rows W1-W33, U1-1..U1-7, U2-1..U2-5, and from phase FR: FR-82..FR-86, FR-90..FR-95, FR-160..FR-208, FR-230..FR-236, FR-250..FR-257, FR-270..FR-274, FR-290..FR-344, FR-380..FR-389, FR-430..FR-457, FR-465, FR-466, FR-500, FR-502, FR-508..FR-512, FR-533, FR-534, FR-540..FR-542, FR-550..FR-582, FR-591..FR-597, FR-610..FR-628, FR-636..FR-640, FR-647..FR-658, FR-660, FR-661; town trains FR-662. The later passes U1 (cars, building depth) and U2 (filled empty land) are in `Tools/world/upgrade/` and `Tools/world/fill/`.

- Everything starts from one file, `Assets/Iwatsuki/Layout/iwatsuki_layout.json`, written by `Tools/world/layout/build_layout.py` and then changed by `Tools/world/cafe/cafe_layout.py`. `build_layout.py --banners` writes only the words of the banners.
- The dev console (key left of 1, or F1) exists in the Editor and in `-ftfDev` builds: `help` lists all commands, for example `spawn origin`, `clock 21:55`, `cafe open`, `fly`. `time` and the key N are switched off in the game: set the clock, then load a save or walk into the station and back.
- Pictures: `IwWorldCapture.CaptureBatch` with `-iwScene`, `-iwRes`, `-iwOnly`, `-iwNoWalk`, `-iwOut`; the flags are explained at the top of the file. The walk sets at 1920x1080 take four times as long as at 960x540.
- `check_walkable.py`, `Tools/world/upgrade/check_clearance.py` and `Tools/world/fill/audit_empty.py` must pass after a layout change.
- Every name on a sign is invented and listed in `Tools/world/layout/NAMES.md`.
- New in rounds 2 and 3: small lamps `Tools/world/layout/lights_r2.py` (ids `lamp_g2_*`) and garden trees `plants_r2.py` (`v_g2_*`); `build_layout.py` calls both, and each can be run alone on the committed layout. Doors `entrances.py`, drinks machines `streets_vending.py`, poles `streets_poles.py`, the shrine `nature_shrine.py`, plants at the lamps `nature_border.py`, people `Tools/world/people/`. The whole list: WORLD.md "Pipeline".
- **Small life** (insects, cloth in the wind, old tube, drips, noodle shop, televisions, bats): data `Assets/Iwatsuki/Layout/iwatsuki_smalllife.json`, builder `IwWorldBuilder.SmallLife.cs`. What the builder does not find is a WARN `small life: ...` in the build log. New banners and laundry move by themselves when the prop is `Prop_Nobori*`, `Prop_LaundryPole*` or `Prop_BlueSheet`.
- Pictures of moving things: a view in `IW_EXTRA_SHOTS` may have `"at"` (seconds); views 0.1 s apart make a series. Vehicles and seats: `IwVehicleShots.CaptureBatch -vehPoses <json>`.

## Phase C (playable core and café)

Plan and design `Design/PhaseC/` (PLAN.md, CAFE_DESIGN.md); rows C-1..C-52; from phase FR the café: FR-210..FR-218, FR-260..FR-266, FR-350..FR-358, FR-490..FR-497, FR-513, FR-532, FR-583..FR-589, FR-608, FR-629..FR-635, FR-641..FR-645, FR-659; player, menus, saving and phone: FR-1, FR-2, FR-60..FR-78, FR-100..FR-109, FR-145, FR-240..FR-249, FR-370..FR-378, FR-400..FR-409, FR-505, FR-530, FR-531, FR-535, FR-601, FR-609.

- `GameRoot` holds the mode of the game and the services; `GameSettings` the options (`settings.json`); `SaveSystem` 3 manual slots and 2 autosaves; `GamePlayer` the walker; `Interaction/` doors, drawers, switches, things to take and read; `Phone/` four apps: Kotozute (messages), Sukima (short clips), Michishirube (map), Noriba (scooters).
- Keys: `Assets/Game/Resources/GameControls.inputactions` is written by `Tools/game/make_inputactions.py`; never edit it by hand.
- Café: generators in `Tools/world/cafe/`; `cafe.json` has the states evening, day, night and `night_open`; placed by `GameAssembler.Cafe`. Mirror images of the lamps in lacquer and stone: `lamp_images()` in `cafe_place.py` (FR-350). The café's kit pieces come without lightmap UVs on purpose.
- The title picture looks from the pavement of Prefectural Road 2 at junction P7 (`MenuPoseFinder`, FR-370). If a pole or a sign is moved there, look at the title again.
- The four papers in the pockets are drawn by `Tools/world/cafe/item_paper.py`; `cafe_items.py --atlas` draws only the two pictures (FR-378).
- How bright the open café is at night: `LATE` (lamps), `LATE_WHITE` (kitchen, staff room, corridor), `LATE_BOUNCE` (the room), `LATE_BOUNCE_OUT` (pavement and wall) in `Tools/world/cafe/cafe_place.py`. Then `cafe_build.py`, `assemble` and a new night bake.
- Open: drink-making, real clips for Sukima, the story texts (all messages are placeholders), looking around with the arrow keys for players without a mouse.

## Phase T (town audio)

`Design/TownAudio/PLAN.md`; rows T-1..T-11, FR-58, FR-59, FR-412..FR-418, FR-437, FR-504, FR-510. `IwTownClock`, `IwTownSoundscape` (at most 7 voices), `IwTownHums` (machines, 2 more voices), `Assets/Iwatsuki/Audio/Town/town_sound.json`.

- The bell rings at 06:00, 12:00 and 18:00, the chime at 17:00. A new game hears the bell after two minutes. From 17:58 to 19:30 the kinds of insects hand over without a gap (FR-412); crickets sing from about 18:45 to 04:30. Machines hum where the layout has an emitter for them.
- Inside a building (`IwIndoorZone`) the outdoor sound is lower, also the evening bed (`bedOffsetDb`).
- Crickets that stop for some seconds at three dark places are built and off (`hush` in `town_sound.json`; the console command `hush` plays it once at night).
- After a change of `town_sound.json` or a clip: `IwWorldBuilder.BuildTownProfileBatch`. Checks without Unity: `bash Tools/unity/tests/town_audio/run.sh`, `Tools/town_audio/simulate.py`, `Tools/town_audio/check.py` (`Tools/town_audio/README.md`).

## Phase TL (town life)

`Design/TownLife/` (PLAN.md, M0.md to M5.md, PLAYTEST.md, STORY_HOOKS.md); rows TL-1..TL-31, FR-50..FR-57, FR-130..FR-133, FR-253, FR-501.

- Phone in the hand (Tab), full screen while the right mouse button is held. Place beats: `Tools/town_life/place_beats.py` writes `beats.json`; a new TV beat needs a row in its `SCREENS`.
- Traffic: `Tools/world/traffic/build_lanes.py` and `check_lanes.py`, `Assets/Iwatsuki/Scripts/Traffic/`. Trains: `iwatsuki_trains.json` (real weekday timetable), `IwTrainSystem`, `IwLevelCrossing`.
- `IwTrafficTests` includes a long run (`IwTrafficSoak.cs`). A car leaves the game only after 3 s out of the picture (FR-130); cars pass a ride that stands at the kerb (FR-132); taxis keep off bus stops (FR-133). The lanes have a turn-round before the closed crossing.
- Traps: setting `Material.shader` clears the keywords; the Standard shader drops emission when the light flag is EmissiveIsBlack (TL-22); the town clock steps about 7 ms, so moving things must smooth it (TL-29); a development build for Windows is over 500 MB as a zip, pack it with `Tools/unity/zip_split.py`.

## Phase R (rail)

`Design/Train/` (BUILD_PROMPT.md, CONTRACT.md, SOUNDS.md, STORY_HOOKS.md); rows R-1..R-24, FR-10..FR-25, FR-100..FR-102 (the way there and the map), FR-135, FR-220..FR-229, FR-360..FR-367, FR-415..FR-417, FR-470..FR-475, FR-480..FR-488, FR-503, FR-525..FR-528.

- Build: `Game.EditorTools.RailScenes.BuildAllBatch` or one kind (`BuildIwatsukiBatch`, `BuildHigashiBatch`, `BuildTrainBatch`), with `-railOnly=evening|night`, `-railNoBake`, `-railQuick`. Pictures: `Game.EditorTools.RailCapture.CaptureBatch -railRes 960x540`.
- **The view from the train** is 44 pictures that Blender renders from the town's own models (`Tools/world/station/scenery.py`, FR-470). `scenery.py --json` writes only the data, `--missing` only pictures that are not there; **without a flag it renders all 44 again** (5 minutes on a free machine, an hour on a loaded one). Look at the result with `scenery_view.py --out <folder>` and check it with `scenery_view.py --check`, both without Unity; then run `Game.EditorTools.CarriageBuilder.RebuildTilesBatch`. The pictures of the stations: `Tools/world/station/station_art.py` (it calls `station_surfaces.py`); `station_art.py --check` compares the printed timetables with the trains.
- The stations use drinks machines, cars, trees and bicycles of the town (FR-483, FR-484): run the town's material step before the rail scenes.
- `RailCapture` prints triangles and draws of every view. `RailScenes.SeqBatch -railSeq=...` builds, takes pictures and tests in one Editor run (for trials).
- The stations have the town's insects (`StationRoom`, made while playing). Rail joints: `RailJoints`. The opening drone of the night: `SceneAmbience`, once per game night, never in the car.
- A ride follows the game's mode: a load or the way to the title ends it (FR-18). Every load asks the clock for the time of day (`RailTravel.TimeIn`, FR-16).
- Traps: `GetComponent<T>() ?? AddComponent<T>()` fails in the Editor, use `RailEditorUtil.Ensure<T>`; `SaveSystem.Restored` is an event of the instance; hold a black screen in `LateUpdate`, because `FtfRigSwitcher` writes its fade every frame.
- Open: voices for the announcements, other stations, Saturday timetable, mobile card.

## Phase BK (the city bike)

`Design/Bike/`; rows BK-1..BK-19, FR-31..FR-38, FR-330, FR-460, FR-461, FR-520..FR-523. `BikeRider` (on the player) rides a `RideVehicle`; numbers in `RideMath` and `Assets/Game/Content/bike.json`.

- Model `Tools/world/bike/bike_build.py` (the player's arms and legs come from `Tools/world/people/`), sounds `Tools/bike_audio/bike_audio.py`. The stage `assemble` places the bike.
- Steering has a limit of sideways force (`sideAccel`, FR-31); kerbs are found by `RideKerb`; the ride sounds come from the bike's place, not from the head (FR-34).
- Anything added to the bar must stay 0.35 m from the eye; the generator checks it. While the bike is pushed its colliders are off (BK-16).

## Phase CR (car rides as a passenger)

`Design/CarRides/`; rows CR-1..CR-15, FR-45, FR-335, FR-411, FR-465. The shared core of car, taxi and bus rides: `IwRoutePlanner`, `Rides/IwRide`, `CarPassenger`, `CarRideDirector`. Data `Assets/Game/Content/rides.json`: two placeholder rides, both switched off (`"enabled": false`) until the story uses them (`ride <id>` in the dev console starts one).

- Model `Tools/world/car/ride_body_build.py` (it reads `taxi_atlas.json`, which `taxi_textures.py` writes), then `PatchTrafficBatch`. Sounds `Tools/car_audio/car_audio.py`.
- Traps: a new scene in an edit-mode test unloads assets, so load the lane graph again after it. No lane crosses the railway.

## Phase SC (rental share scooters)

`Design/Scooter/`; rows SC-1..SC-13, FR-30..FR-36, FR-460, FR-520..FR-523. `ShareModel`, `ShareSystem`, `ShareScooter`, `SharePort`, data `Assets/Game/Content/share.json`. Same riding code as the bike.

- Model `Tools/world/share/share_build.py`; signs and number plates `Tools/world/share/share_signs.py` (after a change of ports, fleet or prices); sounds `Tools/share_audio/share_audio.py`. Parked scooters are merged into `Assets/Game/Art/Share/Generated/` by the assembly.
- Traps: `NoRideZone.Motor` is static, tests reset it in `finally`; `CharacterController.velocity` is 0 in edit mode.

## Phase TX (taxis and the community bus)

`Design/Transit/` (BUILD_PROMPT.md, RUNTIME_CONTRACT.md); rows TX-1..TX-22, FR-40..FR-49, FR-330..FR-336, FR-410, FR-411, FR-462..FR-464. `IwBusTimetable`, `IwBusSystem`, `IwTaxiTariff` in the town; `TaxiDirector`, `BusDirector`, `TransitAudio` in the game.

- Data `Tools/town_life/bus_timetable.py`, `Tools/world/transit/transit_textures.py`; models `transit_build.py`, `taxi_build.py`, `bus_build.py`; then `PatchTrafficBatch`, `PatchTransitBatch`, `assemble`, `occlusion`.
- **The eastbound corridor is a car trap** (TL-31): a full-size ride starts there only with `ownerRemoves`. Called taxis use it on purpose when it is the nearest kerb that leads to the place (FR-40).
- **The bus starts on only 77 m of road** before the museum stop, so a player there sees it early (FR-46).
- Sound in the bus: `TransitAudio.BeginBus` (five loops by speed, gear and stop). `IwCabin.closedDb` lowers the street in every closed cabin; an open window or door switches it off.
- An exit mark after the last stop holds a ride for good; give the ride a plain end stop. Hotspots added while playing need `Interactor.InvalidateLookups()`.

## Traps that always apply

- **One Unity process per project folder.** Editor runs, builds and player renders share `Library/`. A killed Editor leaves `Temp/UnityLockfile`; remove it.
- **After a build `git status` must show no change in `ProjectSettings/`** (a build adds the input actions to the preloaded assets and may change the scene list). Restore it; keep `TagManager.asset`.
- **Containers stop.** Background jobs die a few minutes after a turn ends, files stay. Watch long jobs in the foreground and commit often.
- **Cloud sessions cannot create GitHub releases or push tags** (HTTP 403).
- `python3 Tools/check_secrets.py` prints OK before every commit (about two minutes).
- **No story on your own.** The story is worked out with the owner (rule of 2026-12-12; `Design/FullReview/PLAN.md`, "Not touched"). Build places, things and systems; ask before you write or change messages, notes, names or events. All texts of that kind in the game today are placeholders.

## Known leftovers of the look (accepted)

| Item | Value | Row |
|---|---|---|
| Look Lab menu brightness with its canvas | 25.9, report "about 23" | LL21 |
| Look Lab evening pictures with true blacks | 89 % (Editor), 87 % (player), target 90 % | G33 |
| Look Lab evening bake: reflection 0, indirect 0.5 (night 1 / 1) | differs between the two scenes | G32 |
| Fill lights | 9, report about 30 for a whole house | G31 |
| Lens flares on lamps outside | not built | L34 |
| Windows / Direct3D 11 picture of the Look Lab | built, never judged | HUMAN_TODO H5 |
