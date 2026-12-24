# Package C: Bike and scooter

Findings: 01-5, 03-1, 03-6, 04-1 to 04-10, 04-11 (build option 1, all numbers in the JSON profiles so that it can be switched back), 04-12, 04-13, 04-14 (ShareScooter part), 04-15 (option 1, through `GameState.Skipped`),
04-16, 04-17 (shot files only), 04-V1, 11-11 and 11-15 (BikeAudio, ShareAudio parts), 12-9.

**Owns:** `Assets/Game/Runtime/Ride/`, `Assets/Game/Runtime/Share/`, `Assets/Game/Content/bike.json`, `share.json`, `Assets/Game/Editor/`: GameAssembler.Bike.cs, GameAssembler.Share.cs, RideTests, ShareTests, ShareImportRules, BikeImportRules;
`Tools/world/share/`, `Tools/world/bike/`.

**Seams and notes**

- 03-1: port C moves to the coin park lot_p2nw_05 at (286.12, 19.03), yaw 325 (verify entry). Update share.json, the shots, places it is named in, and the DECISIONS row.
- 04-14: `Interactable.PromptHasKey` (already there) is the seam: ShareScooter overrides it; package G draws the prompt without a key when it is false.
- 02-15 (options that do nothing while riding) belongs to package G, but its lines in BikeRider are yours: use `GameInput.SmoothedLook(ref Vector2 pending, float dt)` if it exists when you
  merge; until then keep your smoothing in one private method `LookStep(dt)` so that the integrator can swap one line. The sprint toggle (`hardLatched`) is yours.
- 11-11: the shared fade helper is `BikeAudio.Run(AudioSource, float volume, float pitch, float dt)`, `internal static`; packages D uses its own copy until the merge.
- 04-4 needs Blender/texture work: bpy is in `/home/user/bpyvenv/bin/python`; meshes in your tree are pointers, regenerate with the generator into your worktree.

DECISIONS numbers: see the FR table head for block C.
