# Package G: Player, prompts, doors, saves, first minutes

Findings: 01-2 / 11-4 (code side), 01-3, 01-6, 01-7 / 14-5 / 05-9 (labels in SaveData and MenuTexts), 01-10, 01-12, 01-14, 01-15, 02-6, 02-15 (GameInput, GamePlayer, CarPassenger, Interactor.RideHold), 04-14 (Interactor), 13-6, 13-10, 13-11,
13-15, 13-17 / 01-8 (option 1: papers do not take a pocket slot), 14-4, 13-2 (loading a save and "New Game" pick the town by the clock).

**Owns:** `Assets/Game/Runtime/`: Core/ except GameSettings.cs, Player/, Interaction/, Save/, Hud and pockets / inspect files wherever they live, SavePoint, doors, drawers, switches; `Assets/Game/Runtime/Menu/MenuSaveBridge.cs`, SavePicker.cs and the date methods in MenuTexts.cs;
`Assets/Game/Runtime/Transit/TransitMenu.cs` (prompt glyphs only); in `Assets/Game/Runtime/Car/CarPassenger.cs` only the look-smoothing lines; `Assets/Game/Content/items.json` except the IC card row; `Assets/Game/Editor/`: GameplayTests, GameplayBuild, GameAssembler.Player/Interaction/Save.cs.

**Seams and notes**

- Clips for doors and pickups come from package K in `Assets/Game/Resources/Audio/Interaction/`: hinge_open, hinge_close, locked_rattle, slide_open, slide_close, auto_open, auto_close, drawer_open, drawer_close, light_switch, pick_up, put_back (.wav, mono, 48 kHz).
  Load them once, not per use; a missing clip fails a test and is silent in the game.
- 13-6: the first minutes. A new player must learn walking, the phone, the pockets, saving and where to go, without a tutorial screen and without story text. Small hints on the HUD's prompt line, once per save, right keys for the device in use, off with the
  existing prompt option.
- Day / night by clock (FR-2): a save made at 19:30 outdoors in the evening town loads into the night town. The café is closed at night and object states differ between the scenes: walk through every case (player inside the café when it becomes night, in a
  vehicle, at a place that is locked at night) and make sure nobody is locked in or out for good.
- 01-14: at least spread the work over frames; measure what you can offline.

DECISIONS numbers: see the FR table head for block G.
