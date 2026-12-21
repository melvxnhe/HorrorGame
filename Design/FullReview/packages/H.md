# Package H: Build, assembly, performance, test tools

Findings: 15-1 (parts A and B and C), 12-2, 12-3 (code), 12-4, 12-6, 12-7, 12-10, 12-11, 14-12, 15-3, 15-4, 15-5, 15-6, 15-11, 15-12, 15-13, 15-15, 02-2 (a build must refuse scenes that were assembled with older code), 14-1 (Licences folder next to the game), and a new one from the
baseline: `IwWorldValidate.ValidateBatch` ends with "build settings: Look Lab scenes first: FAIL last Look Lab index 11, first world index 0" because GameBuild wrote the list for the game: make the check say what is true for the game build.

**Owns:** `Assets/Game/Editor/`: GameBuild.cs, GameAssembler.cs, GameAssembler.Cafe.cs except `CafeIndoorZone`; `Assets/Iwatsuki/Editor/`: IwWorldBuilder.cs, IwWorldBuilder.Kit/Axis/Runtime/Lighting.cs, IwWorldConfig, IwWorldValidate, IwWorldBuild, IwWorldCapture, IwEditorUtil, IwMaterialBuilder;
`Assets/FtfLook/Editor/` (FtfProjectSetup only); `ProjectSettings/`; `Assets/Game/Runtime/Perf/`; new `Assets/Iwatsuki/Scripts/IwDrawDistance.cs`; `Tools/unity/`, `Tools/game/perf_walk.*`, `compile_check.sh`, new `Tools/rebuild_all.sh`; `Tools/world/cafe/cafe_build.py` (the check call only); `Assets/TextMesh Pro/`.

**Seams and notes**

- 15-1 is the most important one: after your change two assemblies in a row must keep every baked café light, probe and shutter. Part A (restore the IDs without a re-bake) as script Tools/world/restore_cafe_ids.py: the scenes themselves are generated files, so
  the integrator runs it.
- A town re-bake follows in this phase (12-1, 07-6), so bake code must be ready: write `Tools/rebuild_all.sh` with stages that can be run alone (layout, meshes, world build, assembly, bakes, occlusion, tests, captures, build), each stage idempotent, with the
  exact order and a check after each one. Bakes take 10-15 minutes each; one Unity process at a time.
- 12-6: the render census must work in this container (software GL, xvfb) and on Melvin's Windows PC. Its first run is the "before" number for everything else.
- 12-4: do not rerun BuildKitPrefabs in the existing project (prefab IDs); patch batches keep IDs.
- `Tools/unity/zip_split.py` is on the open PR #20, not here: do not write a second one.
- `/home/user/fr_work/wcompile.sh` is a working all-assemblies compile check: turn it into the one repo tool (15-15) if you like it.
- Low / Medium / High values are package F's (12-8); give it static setters on IwDrawDistance (`SetDistances(float shadow, float draw)`).

DECISIONS numbers: see the FR table head for block H.
