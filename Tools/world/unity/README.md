# Tools/world/unity: the Iwatsuki world in Unity

Code: `Assets/Iwatsuki/Scripts/` (asmdef `Iwatsuki`: walker, time of day, night emissives, spawn points) and
`Assets/Iwatsuki/Editor/` (asmdef `Iwatsuki.Editor`, namespace `Iwatsuki.EditorTools`: import rules, material builder,
world builder, bake, validator, capture). Neither references `LookLab` (rule 8 analogue); the LookLab side only keeps
other scenes in the build list (`LookLabAssembler.SetBuildSettings`).

**The run order now is `Tools/rebuild_all.sh`** (FR-89). The list below explains the single town steps; the game assembly, the station scenes and the
occlusion data are not in it. Written for phase W, so some numbers are old; the code is right where the two differ.

## The town steps one by one (Unity batch, `Tools/unity/run_method.sh <method>`)

1. Only if the package assets are missing (fresh clone): `FtfLook.EditorTools.FtfLookAssetBuilder.BuildBatch`,
   `FtfLook.EditorTools.FtfRigBuilder.BuildBatch`, `FtfAudio.EditorTools.FtfAudioMixerBuilder.BuildBatch`,
   `FtfAudio.EditorTools.FtfAudioPresetBuilder.BuildBatch`. The world builder fails with a named FTF-CHECK line when one is missing.
2. `/home/user/bpyvenv/bin/python Tools/world/unity/axis_probe.py` (writes `Assets/Iwatsuki/Art/Kit/IW_AxisProbe.fbx`; already run once).
3. `Iwatsuki.EditorTools.IwImportRules.ReimportBatch` (re-applies the import rules to `Assets/Iwatsuki/Art/**`, after FBX deliveries).
4. `Iwatsuki.EditorTools.IwMaterialBuilder.BuildBatch` (`Tools/world/materials/*.json` -> `Assets/Iwatsuki/Materials/`).
5. `Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch` (or `BuildEveningBatch` / `BuildNightBatch`). Writes
   `Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity`, `Iwatsuki_Night.unity` + `.lighting`, `Assets/Iwatsuki/Generated/` (kit prefabs,
   `IwSurfaceMap`; the PhysicsMaterials are FtfAudio's) and adds both scenes to the build list after the existing ones.
   First line to read: `FTF-CHECK world axis mapping: PASS (10, 3, 20)`. On FAIL it prints the wrapper rotation that would pass.
6. `Iwatsuki.EditorTools.IwWorldBuilder.BakeEveningBatch`, then `BakeNightBatch` (Progressive CPU; long on this container).
7. `Iwatsuki.EditorTools.IwWorldValidate.ValidateBatch` (no rendering; FTF-CHECK lines, exit 0 = no FAIL).
8. `Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch` [`-iwScene Evening|Night`, `-iwRes 1920x1080`, `-iwOnly <s>`, `-iwNoWalk`;
   env `IW_WALK_STEP` metres, default 6] -> `Captures/world/unity/<Scene>/spawns/` and `.../walk/` (PNG + sidecar JSON).
9. `python3 Tools/look_check.py Captures/world/unity/Iwatsuki_Evening/spawns` (sidecars skip `luma`: single views have no target);
   `python3 Tools/walk_mean.py Captures/world/unity/Iwatsuki_Evening/walk Captures/world/unity/Iwatsuki_Evening/walk2 --target 23.5 --tol 0.5`, night `--target 12.5`.
   Then a LOOK_LOG / AUDIO_LOG row as the phase rules say.

Offline: `bash Tools/world/unity/compile_check.sh` (about 20 s; since 2026-12-13 it also compiles `Game` and `Game.Editor`; first run downloads Mono.Cecil, and unity3d.sdk if
`/home/user/unityref/sdk/lib` is missing, into `~/.cache/iw_unityref`). Obsolete APIs (CS0618 / CS0612) are errors for the Iwatsuki
assemblies (2021.1 marks + the Unity 6 obsoletions RefPatch.cs adds, e.g. `Lightmapping.giWorkflowMode`, `FindObjectOfType`).

Validator walkability (2026-12-09): for `walk_route` and `walk_route_2` ground every 2 m, steps, boundary crossings and a capsule sweep
(r 0.3, h 1.8, lifted 0.35 m) whose every blocking collider is a FAIL. Captures: `walk/` (walk_route) and `walk2/` (walk_route_2).

## What the scenes contain

- `World/Chunks`: every `Art/World/*.fbx` under a wrapper (yaw 180), static (GI, batching, reflection probe), lightmapped,
  MeshColliders (except names with the no-collider tokens), PhysicsMaterial per surface (Grass / Wood / Carpet / Paving by material name).
- `World/Kit`, `World/Vegetation`: layout props and trees from `Art/Kit/*.fbx` via generated prefabs, probe-lit. Props get ONE BoxCollider
  around their ground-level footprint from `Art/Kit/Prop_Colliders.json` (streets owner: mesh bounds clipped to 2.2 m), so signal arms,
  mirror and sign heads never form invisible walls over the lanes (missing entry = bounds clipped to 2.2 m, WARN). Trees: trunk capsules;
  `World/Vegetation/MoundTrunks`: one capsule per baked mound tree (`baked_trunks` of `nature_baked_ids.json`, at the mound surface).
  Every `Prop_CrossingLights` instance gets `IwCrossingSignal` (lamps `_Off` at start; `SetActive(true)` flashes L / R, 0.5 s per side).
- `World/Boundaries`: box walls along the layout boundaries (>= 1.8 m) and an invisible safety floor at y -0.02 under the whole world.
- `Lighting`: one Directional (Realtime, soft, 0.48, dusk / night colour from CLAUDE.md), lamps from the layout (Spot for poles and walls,
  Point for lanterns), `Probes`: light probes along roads, props and spawns, box reflection probes along the walk route.
- `IwatsukiRuntime`: Player (CharacterController, IwWalker, FtfFootsteps) -> Head -> `FtfRig_Walking`; FtfPostVolume; RigSwitcher;
  TimeOfDay; the one AudioListener with FtfListenerFollower (listeners inside the rig prefab are destroyed, not disabled); Audio
  (FtfAudioRoot, player, ambience with the Evening / Night profile; NO car spawners: `IwWorldConfig.VehicleSpawnersEnabled = false`,
  the spawner drove an invisible car in a straight line through the player and there are no visible moving cars yet); Spawn markers.
- `IwatsukiRuntime/Audio/Town` (phase T, `Design/TownAudio/PLAN.md`, built by `IwWorldBuilder.Town.cs`): one `IwTownSoundscape` with
  `Bell_em_bell` (anchor at the layout `bell` emitter) and `Hotspot_em_cicadas_*` (one per layout `cicadas` emitter, at most 2). At run time
  it adds its own AudioSources: one looping 2D bed per cicada species (Bed2D preset, leaf `Beds`; at most 4 play, loudest win), a 3D
  hotspot loop per anchor (leaf `Positional`, logarithmic roll-off, faded out and stopped beyond max distance), the bell (3D one-shot,
  `Positional`, min distance 60 m) and the evening chime (2D one-shot, `Beds`); at most 7 voices, a source at gain 0 is stopped. Times and
  levels come from `Assets/Iwatsuki/Audio/Town/town_sound.json` (schema in the header of `IwWorldBuilder.Town.cs`) through the generated
  `IwTownSoundProfile.asset` (profile only: `IwWorldBuilder.BuildTownProfileBatch`; a missing clip is a FTF-CHECK FAIL line, the build still
  finishes). The clock is `IwTownClock`: the scene start time (evening 18:40, night 23:30, day 10:00) + real time in a world without the game, or the game clock
  `GameState.Data.clockMinutes`, which `Game.GameRoot.Awake` installs as `IwTownClock.Source` / `Setter` (Iwatsuki never references Game).
  Dev console: `clock [HH:MM]`, `bell`, `chime`, `cicadas on|off`, `town`. Clip import rules: `IwTownAudioImportRules`. Logic tests
  without Unity: `bash Tools/unity/tests/town_audio/run.sh` (clock, curves, scheduler, voice cap, no per-frame allocation).
- Skies: `Iwatsuki/Sky` materials with the town's own pictures in `Assets/Iwatsuki/Art/Skies/` (`Tools/world/sky/make_skies.py`, FR-160).

## Integration rules (2026-12-08; mirrored by `Tools/world/blender/preview.py`)

- Props: `Assets/Iwatsuki/Art/Kit/Prop_Instances.json` (streets owner) per layout prop id: `fbx` = the kit variant to use (falls back to
  `<kit>.fbx` when that kit prefab does not exist), `materials` = `{slot: replacement}` registry swaps on the instance. Missing file or
  entry = default model. FTF-BUILD props line counts the overrides; WARN lines list bad FBX names and swap slots not on the model.
- Vegetation: `Tools/world/materials/nature_baked_ids.json` (nature owner): `baked_ids` are skipped, `kind_to_kit` gives the piece
  (`pieces[variant mod n]`), scale = `height / kit[piece].model_height` (uniform), clamped to `scale_clamp`. Kinds missing there fall
  back to the keyword match. Registry loaders (C# and `wlib.load_material_registry`) skip `*_ids.json` and non-`IW_` keys.
- Ground snap: props (layout y <= 0.5) and vegetation sit on the highest upward chunk collider surface within [y - 0.15, y + 0.25]
  (off-road ground is at -0.08 / -0.06, pavements at the kerb height); otherwise layout y (WARN).
- Lights sit out of the lamp meshes: pole spots 0.12 m under `pos` (the LED head box encloses `pos`), lantern points 0.55 m along
  `facing` and 0.32 m down (under a globe; the post shaft runs through `pos`). Otherwise every baked shadow ray is blocked.
- No MeshCollider on names with `weed` / `trees` (Nature_Weeds tufts, Nature_MoundTrees cards) besides the earlier tokens.

## Night lamps

Evening and night: all 36 lamps active (dusk 18:40 is 10 min after sunset: photocell street lamps are on; the report's evening has its
practical lamps on too), Baked, except the layout's 6 `mixed: true` lamps (4 cool pole, 2 warm lantern), which are Mixed
(Shadowmask) unless the Mixed overlap rule (max 4 overlapping, §10.3 step 10) demotes them. Pole lamps are cool white
(0.86, 0.93, 1.0), lanterns the report's warm (0.91, 0.55, 0.35). Shop and window emissives switch through `IwNightEmissives`
(`<name>` / `<name>_Night` materials). This differs from the Look Lab night (lamps off, §10.3 step 11): see the proposed rows.

## Not verified (history: written before the first Unity run of 2026-12-09)

- Everything listed as SHIMMED / STUBBED in the header of `compile_check.sh`, plus any API removed or made an error after Unity 2021.1.
- The axis mapping (the probe check decides; the wrapper yaw 180 is derived, not observed).
- `materialImportMode = ImportViaMaterialDescription` + `InPrefab` keeps the FBX material names the builder matches on.
- Edit-mode physics raycasts against MeshColliders of non-readable meshes (ground placement, validator, walk captures).
- `FtfViewpointRig.SetDark` in edit mode (wrapped in try/catch, WARN only), `FtfRigSwitcher` with a single rig under a moving player.
- Bake time and lightmap count for a 585 x 267 m world at 1.5 texels/unit with 512 pages; reflection probe count.
- Brightness: no world capture exists yet; the lamp, sun and ambient values are the Look Lab values, not tuned for streets.
- Car spawners use FtfVehicleSpawner on a straight line between Route 122's first and last points.

## Proposed DECISIONS rows (history: taken over as rows W, some changed since)

| Topic | Proposal | Reason |
|---|---|---|
| Lightmap density | 1.5 texels/unit (backdrop chunks x0.35), pages 512 (§10.3: 512, ~10 t/u) | ~10 t/u over a 585 x 267 m world gives hundreds of pages and a CPU bake of days; streets read at 1.5 |
| Lamps per time | evening and night on (6 Mixed + Baked); lamp-head emission not night-only | dusk 18:40 = sun ~2-3 deg down, photocell lamps on; outdoors at night needs street light; the Look Lab night (lamps off) is an interior |
| Lamp colour | pole lamps cool white (0.86, 0.93, 1.0), lanterns warm (0.91, 0.55, 0.35) | W§8: Japanese LED street lamps; the report's warm value stays for lanterns |
| Kit and vegetation lighting | probe-lit (receive GI from light probes), not lightmapped | hundreds of instances would multiply lightmap pages; chunks carry the baked light |
| Input | IwWalker polls `Keyboard.current` / `Mouse.current` (Input System, actions file unused), game code in `Assets/Iwatsuki` | same as the Look Lab viewer; no interaction system in scope |
| Footstep default | unmapped surface = Paving outdoors (own `IwSurfaceMap`), Look Lab keeps Wood | streets are paved; FtfAudio's map is not changed |
| Model import | materials imported via material description, in prefab; builder replaces them by name | `None` drops the names the registry matches on |
| Folder | world code and scenes in `Assets/Iwatsuki/` (Scripts, Editor, Scenes, Generated, Materials) | keeps FtfLook / FtfAudio reusable and LookLab demo-only |
| Car pass-bys off | `VehicleSpawnersEnabled = false` in the world scenes (S§4.4 cars not heard outdoors for now) | the spawner's straight line ran through the player along Route 122; no visible moving cars yet |
| Sky ownership | world-owned `Generated/Sky_*.mat` from the Look Lab's two credited Poly Haven HDRs | the world must not reference Look Lab materials; the HDRs stay where CREDITS.md lists them |
| Prop colliders | one box per kit = mesh bounds below 2.2 m (`Prop_Colliders.json`) | whole-model boxes made invisible walls under overhead parts |
| Look Lab build | `LookLabBuild` packs only `Assets/LookLab/` scenes | the build list now also holds the world scenes |
