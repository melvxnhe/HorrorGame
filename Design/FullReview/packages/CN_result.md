# Package CN: result (the café of the night town is open and lit until 22:00)

Branch `fr/cn`, base 5bf15221. DECISIONS FR-260..FR-266 (FR-267..FR-269 free). Pictures: `/home/user/fr_work/graphics/r1/CN/`.
Everything below ran in this worktree, on the scenes of 2026-12-22 with a **quick** bake. The real bake is the integrator's.

## What is built

- One night scene, two cafés, two sets of baked light. `CafeHours` (on `GameRuntime/Cafe/CafeHours`) shows one of the two before the first frame: things, lit materials, lamps, locks,
  lightmap pages, light probes, the café's three reflection pictures, the light on the plants outside.
- Closing time = `CafeHours.ClosesAt` (22:00). Another hour needs a build, no bake. **Closed all night as before:** set it to `GameScenes.NightFrom`; the bake then skips the second state.
- 22:00 while playing: it closes when nobody sees it (FR-264). Dev console: `cafe open`, `cafe closed`, `cafe auto`. Pictures: `-cafeState open|closed` with `IwWorldCapture`.
- Saves: doors, drawers and switches of the open café have keys of their own; things to take or read are one thing in both.
- The lit room shines on nothing outside but through its windows: 52 ground cells and merged houses no longer take the café's reflection pictures (FR-266).
- Content: state `night_open` in `Tools/world/cafe/` and `cafe.json`; 18 materials `<Name>_Late`. The generator run gives exactly the committed JSON files.

## What the integrator runs, in this order

1. Merge `fr/cn`. Conflicts are likely only in `DECISIONS.md` and `LIGHTING.md`. No model or picture changed, so no Blender step is needed.
2. `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch`: writes the 18 `_Late` materials (commit them).
3. `Game.EditorTools.GameAssembler.AssembleAllBatch`: must run before the bake. One WARN is right here: "no baked light for the open café yet".
4. `Iwatsuki.EditorTools.IwWorldBuilder.BakeNightBatch`: **bakes twice, about 70 minutes instead of 35** (estimate: twice the
   34 minutes of 2026-12-22; quick: 550 s open, 325 s closed). The evening and day bakes are not touched by this package.
   Must log "both states have every renderer in the same place of the same page: PASS ... 0 differ".
   Leave the machine alone meanwhile: 6 to 7 GB go to it, and a second Unity beside it can get the light baker killed.
   A run that is killed half way has not saved the scene, but the folder holds an unfinished bake: run it again.
5. The rest of the list as planned (patches, `AssembleAllBatch`, `ConfirmWorldBatch`, `OcclusionBatch`, `GameSceneChecks.RunBatch`). The world stamp is stale, because
   `IwWorldBuilder.Lighting.cs` changed: `ConfirmWorldBatch`, no new world build. A new bake of the night scene always bakes both; a scene baked without its second light is refused.
6. `GameplayTests.RunBatch` and `GameplayTests.RunLoadBatch` (play mode, with the café's evening), then pictures.
7. Commit the folder `Assets/Iwatsuki/Scenes/Iwatsuki_Night_Open/` and its `.meta` too. It goes to Git LFS (new line in `.gitattributes`).

## Cost

- Build: at most **about 17 MB** (computed for the 6 pages of the full bake). Measured in a Linux build with the 3 pages of the quick bake: 11.8 MB, of it 8.0 MB light probes.
- Repository (LFS): about 30 MB for the full bake (18.5 MB for the quick one).
- Bake: once more the night bake, about 35 minutes. No second scene.
- While playing: no lamp more with shadows than the closed café has (4, 3 of them the switch lamps), Mixed lamps overlapping 2 (limit 4). Twice a second one comparison, up to 12 sight lines
  and only when a change is due. No searches, no garbage (read in the code, not profiled).

## Proven

| What | How | Result |
|---|---|---|
| Both states fit one layout | full night scene, quick bake, renderer by renderer | 690 renderers, 3 pages, 0 differ |
| ... the bake as committed (binary asset, fingerprint) | once more, quick, full texels only round the café | 690 renderers, 0 differ, 0 FAIL; the gate has nothing against it and refuses the older second light put in its place |
| ... also after another assembly | assembled again on the bake, then the build gate | PASS, all baked objects linked (210 of 210, `restore_cafe_ids.py --check`) |
| ... and in a built player | Linux development build, 666 of the 690 renderers batched: pictures at 20:00 and 22:05 in both cafés | light at its place in both |
| 19:30, 21:59, 22:01 inside / across the street / 132 m away; save and load in both states | play mode, `RunLoadBatch`, full scene | 0 FAIL |
| 19:20, 21:59, 22:00 to the minute; pause menu, trip, old saves, console, states kept apart | edit mode, `RunBatch`, 18 checks "FR CN" | all PASS (212 PASS, 1 FAIL that is not from here, see below) |
| Closed café as before | same views in the untouched scene (full bake) and in this one (quick) | across 19.1 / 18.6, side 13.5 / 13.1, floor 12.6 / 11.9; closed content: 0 entries differ |
| Walk mean of the night | 41 frames of both routes, 480x270, quick bake | **closed 12.17, open 12.18** (12.5 +- 0.5). Single routes at this step: 11.57 and 13.01 / 13.04 |

The walk passes the café in one frame only (walk2_000: 8.3 closed, 10.8 open). The closed walk was taken before FR-266, which darkens the frames of route 2 by about 0.1.
Only route 2 was taken in the open state: no frame of route 1 can see the café, its 24 frames count as in the closed one.

## Pictures (quick bake; JPEG 85)

`across_`, `side_`, `floor_before_closed_open.jpg`; `street_a_`, `street_b_`, `counter_closed_open.jpg`; `booths_`, `front_`, `kitchen_open.jpg`; `walk2_016_reflection_fix.jpg` (FR-266);
`player_across_`, `player_counter_`, `player_floor_open_closed.jpg` (built player, one run: loaded at 20:00, closed at 22:05; the open ones still under the fade-in, so darker). Looked at: sign, A-board, window lamps, pavement
and room agree in both states; the closed café is dark, shuttered, chairs up. Chairs on tables are lighter or darker one by one: grain of the quick bake's light probes.

## Found on the way

- **The day bake (`bake_d`) of 22:13 has to be run again.** The kernel killed its light baker at 22:21:38 for lack of memory; a picture run of mine was working beside it and very probably
  tipped the balance. The step list stopped there and nothing has restarted it since.
- `night_street` (package V6), the lamp that throws the street light through the side window of the closed café, hangs 2 m outside the wall and also lights the wall above that window:
  a bright spot with no lamp to it, seen from the side street. It is in the untouched scene too (`side_before_closed_open.jpg`). Left alone: the closed café had to stay as it is.
- **The evening and day scenes must have the fault of FR-266 as well** (same objects, same probe boxes; not photographed): the lit café tints ground cells and backdrop houses. Not changed (they were to stay as they are). Fix: call
  `CafeMirroredOutside` for them too; the evening walk mean then has to be measured again.
- The staff notice (placeholder text) says the café closes at 19:00 from 13 to 16 August; the game starts on 15 August and the manager's message says 22:00. Texts were not to be changed.
- The corridor's motion sensor was thrown away by every assembly after the first since FR-80. Fixed (FR-265): the sensor stays in the scenes. Seen in the assembly of the night scene, not walked through.
- `GameplayTests`, "picker: the slot line ...": 1 FAIL, not from here. It expects `0:00 played`; since merge round 3 the game writes `0 min played`.
- `fill.sh` cannot work on this machine: no `rsync`. Done with `tar` and `cp`.
- The library copy (`lib0`) had 15 look scripts without a class; a forced import of them was needed before the first assembly.

## Not proven, not seen

- The full bake of the open state: brightness and grain can differ a little from the quick one. Look at the café across the street and at the counter after it.
- Windows / Direct3D 11, frame rate, the moment of the change with a real player, sound by ear (the audio zone is the same in both states, checked in code only).
- The evening scene has no hours: who stays in it past 22:00 without a load or a trip still sees the open café, as before.
- No guests and no place beats belong to the café, so none had to be changed. Traffic is untouched.
- `IwWorldValidate` on these scenes: 6 FAIL, all of steps still to come in the integrator's list (occlusion data, `PatchPropsBatch`), none of the café.

## Lines for the files I may not touch

- **HANDOVER.md** (café): "The night scene has two cafés: open until 22:00, then closed (`CafeHours`, FR-260..FR-265). Every bake of the night scene bakes both and takes twice as long. Trap:
  never bake the night scene with `Lightmapping.Bake` by hand, the second light no longer fits then and `GameSceneChecks` refuses the build."
- **HUMAN_TODO.md**: "Look at the café after 19:20 in the night town: from across the street, inside, and after 22:00 from far away and back. Is it bright enough, too bright? One number each:
  `LATE` (lamps), `LATE_BOUNCE` (how light the room is), `LATE_BOUNCE_OUT` (pavement and wall) in `Tools/world/cafe/cafe_place.py`; then the generator, assembly and night bake." And: "Decide the
  staff notice about the Obon week (19:00 or 22:00)."
- **LOOK_LOG.md**: a row for the real bake is the integrator's. From here (quick bake): night walk 12.17 closed / 12.18 open over 41 frames.
- **LEDGER.md**: "CN: built, tested on a quick bake; open: real bake, both pictures on it, owner's look."
