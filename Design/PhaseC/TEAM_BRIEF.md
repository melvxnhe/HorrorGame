# Phase C team brief (read this first, every worker)

You are one worker of the Phase C team (research done, plan done, now: build, then review). The lead owns git, Unity and the
shared docs. Repo: `/home/user/HorrorGame`, branch `claude/project-thread-9idzfr`.

## Read first

1. `CLAUDE.md` (hard rules, look numbers, audio rules; especially rule 5: nothing taken from Fears to Fathom, our own words
   and art only; rule 8 and the audio assembly rules; "What not to add").
2. `Design/PhaseC/PLAN.md` (decisions table section 1 = the contract), the research file(s) of your area, and for the café
   `Design/PhaseC/CAFE_DESIGN.md`.
3. The foundation in `Assets/Game/Runtime/Core/` (GameRoot, GameInput, GameSettings, GameState, SaveData, GamePersistentId,
   GameClock) and `Assets/Game/Editor/GameAssembler.cs` (how a scene gets its `GameRuntime`; you add ONE partial-method file).
4. `HANDOVER.md` "Player, camera and input as they are now" and `Assets/Iwatsuki/Scripts/IwWalker.cs`,
   `Assets/Iwatsuki/Editor/IwWorldBuilder.Runtime.cs` (how the player and rigs are built today), `WORLD.md` (world pipeline).

## Rules

- Write only in your own folders (your brief lists them). Read anything. Do not edit another worker's files, `Assets/FtfLook`,
  `Assets/FtfAudio`, `Assets/Iwatsuki` (except where your brief allows), `docs/`, DECISIONS/CREDITS/HUMAN_TODO/CLAUDE/HANDOVER.
  Need a change outside your folders? Put it in your report under "Requests to the lead".
- **No git commands, no Unity process** (one Unity at a time; the lead runs it). Compile your C# offline:
  `TMPDIR=/tmp/cc_<yourname> bash Tools/game/compile_check.sh all` (runtime + editor). It compiles every file under
  `Assets/Game/Runtime` and `Assets/Game/Editor`; errors in another worker's folder are not yours (they are working in
  parallel); yours must be zero. Unity specifics the offline check cannot catch: a MonoBehaviour must live in a file of the
  same name; no `Start(...)` with parameters; `[SerializeField]` fields only of serializable types.
- Namespaces: runtime `Game`, editor `Game.EditorTools`. Target C# 9, Unity 6000.3, Built-in pipeline, uGUI + TextMesh Pro,
  Input System only (`GameInput.*` actions; never `UnityEngine.Input`).
- Everything that ends up in a scene is created by generator code in your `GameAssembler.<Step>.cs` partial method (the
  scene is rebuilt from code on every run; no hand edits). UI is built from code (uGUI objects, TMP texts using the font assets
  in `Assets/FtfLook/UI/FontAssets/`: Inter for UI, Libre Baskerville for subtitles, VT323 for title cards).
- Keep it cheap (the game is already slow; a performance thread follows): no per-frame allocations in Update loops, no
  `Find*` in Update, no realtime reflection probes, no extra cameras rendering every frame, canvases split so that a changing
  text does not rebuild a big static canvas.
- Our own wording for every text; placeholders clearly marked as placeholder in data. Japanese text where the world shows
  Japanese (signs, app names, map labels); UI text in English.
- Respect the GameRoot gates: read player input only when `GameRoot.I.LookAllowed / MoveAllowed / InteractAllowed /
  PhoneAllowed` says so; change state through `GameRoot.I.SetMode / SetPhone / SetInspecting / SetPocketsOpen / SetUiModal`.
- Saveable state: scene objects implement `IGameStateful` and carry a `GamePersistentId`; non-scene state goes through
  `GameState` / `SaveData` sections (extend `SaveData` only by asking the lead; the phone section already exists).
- Write a report `Design/PhaseC/reports/<yourname>.md`: what you built (files, classes, public API), how the lead runs and
  tests it in Unity (exact batch method names), proposed DECISIONS rows (text), CREDITS rows (name, URL, licence), known gaps.
  Your final message: 15 lines max, with the report path.

## Interaction contract (fixed names; gameplay implements, café and phone use them)

Namespace `Game`, folder `Assets/Game/Runtime/Interaction/`, each class in its own file:

| Class | Key public fields (serialized) | Behaviour |
|---|---|---|
| `Interactable` (abstract MonoBehaviour) | `string verb = "Use"`, `bool holdToUse`, `bool interactable = true`, `string lockedPrompt = "Locked"` | `virtual bool CanInteract`, `virtual string Prompt`, `abstract void Interact(Interactor who)`; needs a collider on itself or a child |
| `DoorHinged : Interactable, IGameStateful` | `Transform leaf`, `float openAngle = 90`, `float duration = 0.6f`, `bool locked`, `string keyItemId` | toggles open/closed, opens away from the player when `openAngle` sign allows; locked + key in pockets = unlocks |
| `DoorSliding : Interactable, IGameStateful` | `Transform leaf`, `Vector3 openOffset`, `float duration = 0.5f`, `bool locked`, `string keyItemId` | toggles |
| `AutoDoor : MonoBehaviour, IGameStateful` | `Transform[] leaves`, `Vector3[] openOffsets`, `float radius = 1.6f`, `float duration = 0.8f`, `bool locked` | opens while the player is within radius, unless locked |
| `Drawer : Interactable, IGameStateful` | `Transform body`, `Vector3 openOffset`, `float duration = 0.35f` | toggles |
| `LightSwitch : Interactable, IGameStateful` | `Light[] lights`, `Renderer[] emissiveRenderers`, `bool on = true` | toggles lights and emissive (swap `_EmissionColor` via MaterialPropertyBlock) |
| `PickupItem : Interactable, IGameStateful` | `string itemId`, `bool inspectFirst = true` | goes to pockets (max 6); hides itself; state = taken |
| `Inspectable : Interactable` | `string title`, `string transcript` (English, shown on R), `bool canKeep`, `string itemId` | opens the inspect view |
| `SavePoint : Interactable` | `string placeName = "Café staff room"` | opens the save-slot picker (verb "Rest") |

Item definitions: `Assets/Game/Content/items.json` (`{"items":[{"id","name","description","inspectModel"}]}`), owned by
gameplay; others add items through their report.
