# Phase C: the playable core and the café

Brief (Melvin, 2026-12-11): build the playable core: a first-person controller, picking up and using objects, a phone
(messenger, a short-video app that is part of the story, a map app with navigation), saving, a real main menu after
in-depth research of good horror games, and a very in-depth, realistic café where the main character works, a mix of a
modern chain and a kissaten, at the busiest spot of the map. Drink-making is planned for later, not built now. A separate
performance thread follows this one: keep new systems cheap, but no optimisation pass here. The story premise is not
confirmed: all story content is data with placeholder text.

Research (done 2026-12-11): [RESEARCH_MENUS.md](RESEARCH_MENUS.md) ("RM"), [RESEARCH_CAFE.md](RESEARCH_CAFE.md) ("RC"),
[RESEARCH_PHONE_INTERACTION.md](RESEARCH_PHONE_INTERACTION.md) ("RP"). Café design: [CAFE_DESIGN.md](CAFE_DESIGN.md) ("CD").
Branch: `claude/project-thread-9idzfr`. Decisions: DECISIONS rows **C-1 ...** (this phase).

## 1. Decisions taken for the build (changeable by Melvin)

| # | Decision | Why / source |
|---|---|---|
| 1 | Game code in `Assets/Game/` with assemblies `Game` (runtime) and `Game.Editor`. `Game` references `FtfLook`, `FtfLook.UI`, `FtfAudio`, `Iwatsuki`, Input System, TMP, uGUI. Nothing references `Game` back; `Game` never references `LookLab`. | HANDOVER "Rules for the next phase"; rule 8 |
| 2 | The game runs in the three Iwatsuki scenes (evening, night, day). `Game.Editor` adds one root **`GameRuntime`** to each scene after the world builder (generator code only, no hand edits) and replaces `IwWalker` on the player with `GamePlayer`. Build entry `Game.EditorTools.GameBuild.*` = world build + game assembly + bake + player build. | WORLD.md pipeline, audio rule 2 pattern |
| 3 | The **main menu lives in the evening scene** as a menu rig (FOV 47.3, Menu preset, smeared canvas), like LL21: New Game switches rigs without a load. Continue loads another scene only when the save is in one. | RM C.2 |
| 4 | Input: one actions asset `Assets/Game/Input/GameControls.inputactions` so every key can be rebound; debug keys of the Look Lab / world stay device-polled and are disabled in game builds (dev console only with the define `GAME_DEV`). | RP R1, D7 |
| 5 | Controls: WASD, mouse, Shift sprint (no stamina), C crouch (toggle), **E / left mouse interact**, Tab phone (tap = use, hold = peek), 1-3 apps, I pockets, R read, RMB/Q put back, Esc pause. | RP R1 |
| 6 | Interaction: crosshair (existing `FtfCrosshair`) + one prompt line "E  Open"; reach 2.0 m; press by default, hold 0.6 s only for consequential acts; animated doors (hinged, sliding, automatic), drawers, switches, pick-up, inspect (drag rotate, wheel zoom, R reads), readables; **pockets: at most 6 key items**, used automatically on their target. No physics dragging. | RP R5, R6 |
| 7 | Phone: overlay canvas, our own design; peek (walk with it) and use (cursor, movement stops); time never stops. Apps: **ことづて (Kotozute)** messenger with typing indicator, 既読, 2-3 reply choices; **スキマ (Sukima)** short-video feed (9:16, wheel/drag, like, comments); **みちしるべ (Michishirube)** map with blue dot, heading cone, A* route along the streets, 残り m / 徒歩 N分. Names are invented placeholders (trademark check = human task). | RP R2-R4 |
| 8 | Map picture generated offline from `iwatsuki_layout.json` (Python, deterministic), day and night palettes; walking graph JSON from the same script; A* at run time. Map labels Japanese, with a small English gloss on the player's own places (home, work, station). | RP R4 |
| 9 | Videos: placeholder clips rendered from our own world scenes (camera path, 9:16, phone-camera look) and encoded to 540x960 VP8 WebM; needs `com.unity.modules.video`. Filler clips may be stills with a slow pan. No stock or AI footage. | RP R3 |
| 10 | Saving: **2 rolling autosaves + 3 manual slots** at diegetic save points (café staff-room bench now; the futon when the home exists). No quick save, no Save in pause. JSON per save, atomic write + `.bak`, `saveVersion`; settings in their own file. Continue = newest save. | RM C.4, RP R7 |
| 11 | Menus: first-launch cards (notice, brightness, subtitles, headphones + mic opt-in), main menu (Continue / New Game / Load / Options / Extras / Quit, missing entries hidden), loading card (date and place typed), pause (world freezes, Resume / Options / Load / Return to title / Quit, "Last saved ..."). Options pages crisp on an overlay canvas over a flat 70 % black panel. Full settings list of RM C.5 (display, camera and comfort incl. FOV 55-80 and head bob Full/Reduced/Off with footsteps kept, controls with rebinding, audio sliders on the exposed mixer parents, subtitles, microphone). | RM C.1-C.6 |
| 12 | Not offered at launch: a switch that turns the camcorder filter off (only "Reduce screen effects"). Subtitle size default "Original" (33 px) with Large / Extra large offered on the first-launch card. | RM C.8 (Melvin may overrule) |
| 13 | Café: **よたか珈琲店** on the NE corner of the P7 junction, replacing the doll shop 人形の松葉屋; 12 x 14 m, 44 seats; front half chain, back half kissaten; evening and day scenes open (lit, empty), night scene closed (closing state, three switchable lights). | CD §1-§6 |
| 14 | Story content: placeholder chapter "Shift 0" only, as data: a few message threads from the café manager and a friend, 8-12 feed clips, map places, one save point. No premise is assumed beyond "the player works at the café". | coordinator note |

## 2. Work packages and owners (agent team: research, plan, build, review)

| WP | Content | Owner | Writes |
|---|---|---|---|
| C0 | Foundation: folders, asmdefs, input asset, `GameRoot` state machine (Boot, Menu, Playing, Paused, Phone, Inspect, Loading), settings model, save schema, service locator, offline compile check, game assembler skeleton, DECISIONS C-rows | lead | `Assets/Game/Runtime/Core/`, `Assets/Game/Editor/`, `Tools/game/` |
| C1 | Player: `GamePlayer` (walk 1.5 / sprint 2.0, crouch 1.05 m eye, mouse look with sensitivity / invert / smoothing, FOV setting, bob scale with steps kept), teleport, save state | gameplay | `Assets/Game/Runtime/Player/` |
| C2 | Interaction: raycaster, prompt, interactable base + door / auto door / drawer / switch / pickup / inspectable / readable / save point, inspect view, pockets, persistent ids + validator | gameplay | `Assets/Game/Runtime/Interaction/` |
| C3 | Phone shell + 3 apps, notification hook, data loaders; map generator + walking graph (Python) | phone | `Assets/Game/Runtime/Phone/`, `Tools/game/map/`, `Assets/Game/Content/` |
| C4 | Save system: slots, autosave rotation, thumbnails, save points, story flags store, clock | gameplay | `Assets/Game/Runtime/Save/` |
| C5 | Menus: first launch, main, pause, options (all pages), loading card, transitions, settings apply (display, audio mixer, brightness multiplier, subtitles, mic, rebinding) | menus | `Assets/Game/Runtime/Menu/`, small `FtfLook` additions with DECISIONS rows |
| C6 | Café: layout patch (`cafe_layout.py`), Blender shell + props + interactable kit, textures, materials registry, signs; Unity placement, lights, probes, bakes | café modeller + lead | `Tools/world/cafe/`, `Assets/Iwatsuki/Art/*/Cafe_*`, `Tools/world/materials/cafe.json`, `Assets/Game/Content/cafe.json` |
| C7 | Placeholder content: threads, feed clips (render + encode), places, "Shift 0" beats | phone + lead | `Assets/Game/Content/`, `Tools/game/clips/` |
| C8 | Review (two independent reviewers), fixes, captures + look check + walk means, Windows build to `/mnt/project-files/builds/`, HANDOVER / CLAUDE.md / DECISIONS / CREDITS / HUMAN_TODO updates | lead + reviewers | docs |

Only the lead runs git and Unity (one Unity process at a time, HANDOVER trap). Workers compile with `Tools/game/compile_check.sh`
(offline, against the Editor's managed DLLs) and hand Unity runs to the lead.

## 3. Acceptance checks

1. Unity compiles with 0 errors and 0 "Script error" lines (log guard); the existing validators still pass
   (FtfProjectSetup, audio validators, `IwWorldValidate`), the golden step test is unchanged.
2. `Game.EditorTools.GameValidate.Run` (new): one `GameRuntime` per Iwatsuki scene, exactly one AudioListener, no
   `IwWalker` left enabled, every interactable has a unique persistent id, every content id resolves, the café is present.
3. Play-mode tests (batch, `Tools/game/tests/`): controller moves and steps fire at bob Off; interact opens a door;
   pick-up adds to pockets (max 6); phone delivers a message, the map routes from P0 to the café (path length within 10 %
   of the hand-measured walk); save to slot 1, change state, load restores position, pockets, flags, doors, phone state;
   autosave rotation keeps 2; the menu flow Boot -> Menu -> New Game -> Pause -> Return to title works without errors.
4. Look: café captures (evening open, night closed, day) through the filter pass `look_check.py`; the evening and night
   walk means still pass (23.5 / 12.5 ± 0.5); the menu view mean about 23 (RM C.2). Rows in LOOK_LOG.md.
5. Windows build with 0 errors, zipped to `/mnt/project-files/builds/Iwatsuki_Windows_PhaseC.zip`; the previous build kept.
6. `python3 Tools/check_secrets.py` OK before every commit.

## 4. Later phases (not now)

Drink-making at the bar (the bar items are placed now, CD §7), NPCs and customers, the player's home and its futon save
point, real story content, gamepad glyphs, Japanese UI language, the performance pass (separate thread).

## 5. Open questions for Melvin (defaults above are used until he answers)

1. App names: ことづて / スキマ / みちしるべ, or others?
2. Café name よたか珈琲店 (old kissaten name 喫茶 よたか)?
3. A camcorder-filter off switch in Options: no (default) or yes?
4. Subtitle size default: Original 33 px (default) or Large 46 px?
5. Menu backdrop after the first night: the café closed at night, or the dusk view for the whole game?
