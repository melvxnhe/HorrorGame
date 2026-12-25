# Plants: the Unity side

State 2026-12-25. Written and compiled without a signed-in Editor: **no line of this has run in Unity.** How to run it: [UNITY_RUN.md](../UNITY_RUN.md).

**Round 1 (orders/engine.md), state of the tasks:** 1 no twins: done, 2 light bake: done, 3 contact shadows: done, 4 light volumes: done, 5 pictures with 2 samples: done, 6 census: done.
**Round 1b (ROUND1B.md "engine"):** small corners: done, meshes in the census: done, UNITY_RUN.md brought up to date: done, task 7 (hostile review of the shader): done, second reading of the C#: done (sections below).

## What is there

| File | What it does |
|---|---|
| `Assets/Iwatsuki/Editor/IwWorldBuilder.Plants.cs` | light of the plants (as before, now with levels), `BuildPlants`: places of `Assets/Iwatsuki/Layout/plants/<family>.json` under `World/Plants/<family>/<piece>_NNN`, on the ground when y is null (a mound's surface first, then `SnapY`), colliders only by the kit entry (`trunk`: capsule, radius from the optional field `trunk_radius`; `box`: bounds). `Layout/plants/night/<family>.json` (also `evening/`, `day/`) stands in the scene of that time only, under `World/Plants/night_<family>` |
| `Assets/Iwatsuki/Editor/IwWorldBuilder.PlantLods.cs` | levels of kit pieces and of cells of chunks, shadows, instancing; batches `PlantImportBatch`, `PlantPrefabsBatch` |
| `Assets/Iwatsuki/Editor/IwPlantBuildStep.cs` | what only a player (and play mode) gets: soft change between levels, simple casters |
| `Assets/Iwatsuki/Editor/IwPlantMesh.cs` | small corners at import: 24 bytes instead of 28 in the player and 60 in the Editor; plain copies for the light baker |
| `Assets/Iwatsuki/Editor/IwPlantStage.cs` | `IwPlantStage.CaptureBatch`: new plants in the finished town with the old bake, nothing saved |
| `Assets/Iwatsuki/Editor/IwPlantCheck.cs` | `PlantCheckBatch`: files, corners, pictures, materials, prefabs, scenes; `PlantFormatBatch`: a build leaves the small corners as they are |
| `Tools/world/plants/shader_check.py`, `Tools/world/plants/offline_compile.sh` | leaf shader and all C# without a licence |
| commit "Plants: hooks in shared files" | the four agreed hooks. The version number of the import rules stays 2: new and changed files take the new rule by themselves, nobody else's files import again |

## No twins (task 1)

`python3 Tools/world/plants/variants.py` (6 seconds) chooses for every plant of the layout the piece, a turn and a size and writes `Assets/Iwatsuki/Layout/plants/variants.json`; `IwWorldBuilder.Plants.cs` (`VariedPlants`) and `bench_world.py` read it.
`--check` counts twins (same mesh within 6 m, trees 15 m, fronts within 40 degrees) and says whether the file is out of date; `--list hedge` names those that are left.

| Plants with a twin | main | now, with main's pieces | with 8 beds, 4 climbers, 3 sunflowers, 6 hedges (tried with names only) |
|---|---|---|---|
| weeds 687 | 677 | 0 | 0 |
| flower beds 236 | 156 | 97 (two pieces, up to 19 beds within 6 m) | 0 |
| crop rows 153 | 119 | 0 | 0 |
| pots 203, groups 111 | 60 | 0 | 0 |
| tall weeds, grass patches, garden corners | 47 | 0 | 0 |
| sunflowers 40 / hedges 12 / climbers 62 / street trees 20 / pines 16 | 15 / 5 / 2 / 8 / 2 | 15 / 2 / 2 / 0 / 0 | 0 |
| **all 1,772** | **1,091** | **116** | **0** |

- **Run it again after every `build.py --merge` that brings new pieces** (`UNITY_RUN.md` step 1), otherwise the new variants stand nowhere: a place whose piece is unknown keeps the old rule, the scene builder warns.
- Weeds, tall weeds and grass patches have any bearing and 0.92 to 1.08 of their height (never beyond `scale_clamp`). Street trees and crape myrtles turn by 90 degrees (square grate), crop rows by 180. Shrubs and trees change only where a twin stands near: their places were
  checked against houses, lamps and wires. All others keep their bearing, only the piece changes.
- **Families can say more in their `KINDS`** (all optional, head of `variants.py`): `"turn"`, `"symmetric"` (pieces of a hedge that may be turned round), `"sets"` (pieces of one species that may stand for each other: needed for more street trees, garden trees, broadleaf trees and
  junipers, which otherwise keep the piece of the layout), `"by": {"crop": {"taro": [...]}}`, `"weights"` (a dead plant is seldom).
- Checked: the C# code itself, run outside Unity against the layout, gives the same piece, bearing and height as the Python side for all 1,772 plants. `PlantCheckBatch` names plants that show another piece than the file.

## Light bake with simple plants (task 2)

`Assets/Iwatsuki/Editor/IwPlantBake.cs`, called once in `BakeOpenScene`. While a bake runs, every piece of more than 1,500 triangles in level 0 is replaced by its level 1 and every cell of a chunk by its `_mid` mesh; ground, walls and probes get the shade of the same outline.

| Decision | Reason |
|---|---|
| the stand-ins are objects of their own, in no LODGroup | of a group the baker lets only level 0 shade its surroundings ([Unity's manual, "Lightmaps and LOD"](https://docs.unity3d.com/2020.1/Documentation/Manual/LODForBakedGI.html): "Only the most detailed model affects the lighting on the surrounding geometry"; not tried here): a level 1 that merely gets the flag would throw no shade |
| the plants themselves only lose the flag ContributeGI and get it back | nothing else of the scene is touched; the same way as the quick bake does it today |
| removed in a `finally`, then compared with a note taken before (flags, meshes, shadows, number of objects); a difference = error, `false`, scene not saved | an exception, a killed baker or a failed second state (café) must not leave a scene without shade |
| flag for reflection pictures off on the stand-ins | they would stand in the reflection probes beside the real plants |

With the triangle limits of BRIEF.md the 1,772 plants of the layout drop from about 8 to about 2 million triangles in the baker; the log line `FTF-BAKE plants:` gives the real numbers. `-iwBakeWhole` bakes with level 0 as it is, to compare the shade once.
The rail stations are baked by their own code (`StationBuilder`) and keep all levels; they have a handful of plants.

## Contact shadows (task 3)

The contact shadows of the look (Scalable Ambient Obscurance) take their depth from the depth picture, which the shadow pass of the leaf shader draws and which already moves, and their normals from the depth-normals picture, which a shader of Unity draws for everything:
without wind, without the push of the legs, front faces only, and with the normals that are bent outwards from the plant.

| Part | What |
|---|---|
| `Assets/Iwatsuki/Shaders/IwDepthNormals.shader` | copy of Unity's `Internal-DepthNormalsTexture` (6000.3.29f1, read out of the Editor's own resources). 9 of 10 passes are Unity's word for word; the pass of the cutouts has one more branch for leaves: same movement as the colour, both sides, change of level leaf by leaf, cards seen from their edge left out, the face of the leaf as normal. It can also draw instanced (Unity's cannot), so instanced plants cost fewer draws here |
| `ProjectSettings/GraphicsSettings.asset` | "Depth Normals" = this shader |
| `Assets/Iwatsuki/Shaders/IwFoliageMove.cginc` | wind, push, fade of the flutter and the mark for real geometry, once for both shaders |
| `IwPlantCheck.cs` | the setting is checked, and the errors of both shaders are read |

**The tag of the leaves stays `TransparentCutout`; the order proposed one of our own.** `IwMaterialBuilder.CutsOut` reads the tag (it decides about the cut-out of the material), Unity's light baker very probably does too (a leaf it takes for solid would bake
the shade of its whole card), and so do two helpers of the station builder. The shader therefore knows a leaf by a hidden property that only `IW/Foliage` has (`_IwLeaf`). Every other cutout (persons, hidden things, signs) is drawn as before.

- With wind and push at 0 (Editor, capture tool) the only change in pictures is the direction of the leaves' normals and their back faces: crowns and hedges lose false dark spots. Mean luma of views full of leaves can rise a little.
- To go back: Project Settings > Graphics > Depth Normals = built-in.

## Light volumes (task 4)

`Assets/Iwatsuki/Editor/IwWorldBuilder.PlantLight.cs`; the same rule in Python for the bench and for counting: `Tools/world/plants/plant_light.py` (5 seconds, `--list` names the plants).

**The rule is the light itself, not 6 m from a lamp.** Measured on the baked probes of the three scenes (levels of 255 of the probe light, gamma): of the 118 plants over 1.5 m whose light is uneven, 32 stand within 6 m of a street lamp. The others stand at doors, lit windows and
machines: a green curtain 35 m from the next lamp varies from 10 to 75. So once probes are baked:

| Plant | Gets | Evening | Night | Day |
|---|---|---|---|---|
| 1.5 m or more, light varies by 10 levels or more inside it | a volume, all levels of the plant read the same one: 2 to 4 points across, 2, 4 or 8 up (tree 4 x 8 x 4, green curtain 2 x 4 x 2, low planter 2 x 2 x 2); at most 80 in a scene, the most uneven first | 58 | 24 | 19 |
| any other, whose single light value is 6 levels or more beside the mean of the plant | the point where it reads its light moves to another place inside it: no cost | 65 | 44 | 55 |
| street trees beside a phone box or a drinks machine | always a volume, as before | 1 | 1 | 1 |

- **Seen in the bench**, evening, `gr_lane_lot`: the tuft beside the lamp post was black, because the middle of it reads a probe in the shade of the post; now it is lit like its neighbours, and the grass in front has a bright and a dark side.
- **Cost:** a plant with a volume leaves instancing and batches. Over the fixed views the plants with volumes are 5 draws in the middle and at most 36 for each pass (evening), 6 and 19 (night), 4 and 18 (day), hidden ones included; there are three passes (depth, normals, colour).
  About half of these plants would be a draw of their own without a volume too, because no copy of them stands in the same view. A volume is 1 to 4 kB, filled once at load.
- **When:** after every bake, before the scene is saved (`IwPlantBake.cs`), in `PatchPerfBatch`, in the plant stage, and when the probes are placed. In a scene never baked only the trees at machines get theirs. `PlantSceneProblems` says when the scene does not fit its probes.
- Checked: grid, points and height of the box of the C# code run outside Unity for all plants, equal to the Python side to 0.03 mm. The reading of the probes (`LightProbes.GetInterpolatedProbe`) and the volumes themselves have not run.

## Pictures with 2 samples (task 5)

`IwPlantStage.CaptureBatch` draws with 2 samples for each pixel, as the game does; `-iwAA 1` draws like every other capture tool. **Compare with a committed picture only with `-iwAA 1`** (they have one sample), and give a blind vote pairs with the same number.

`IwWorldCapture` makes its picture with one sample and belongs to thread C, so the stage changes that picture from outside: at the log line that `IwCaptureMemory` writes between "picture made" and "first view" it makes it again with 2 samples. Every render is checked: a run whose pictures do not have
the number wanted ends with an error, and the line `FTF-CAPTURE samples:` says with how many the camera drew before the post stack. If this fails, `-iwAA 1` is the old way without a change.

The bench (`bench.py --msaa`) uses 4 samples unless told otherwise: its leaf edges are a little softer than the game's. For a last judgement of edges: `--msaa 2`.

## Census without Unity (task 6)

`/home/user/bpyvenv/bin/python Tools/world/plants/census.py` counts what the plants cost at all 79 fixed views (44 evening, 24 night, 11 day) beside main's: triangles by level at the real distances, copies, draws, plants with a light volume, casters within 40 m by day,
**the memory of the meshes for each chunk and kit, the near triangles of whole chunks against the limits of ROUND1B.md**, and the pictures as BC7 against each family's budget. 10 seconds; with main's files read for the first time about a minute.
`--pieces` lists every piece and chunk with its levels, `--csv` all views, `--views "gr_*"` a part, `--no-views` only meshes and pictures.

- **What it is for:** after each merge, to see which family pays for what. "largest shares" names the pieces that cost most over all views; the table shows the views that grew most.
- **What it is not:** it counts everything in the frustum, also what houses hide, one pass, and copies of one mesh and level as one draw (the best case). People, cars and trains are missing. Real numbers: `IwDrawCount` on the built scene.
- main's numbers beside the count made in Unity in graphics round 1 (`Design/FullReview/graphics/r1/V4_result.md`, same method, the 8 `gr_*` views in common): triangles 4 to 26 % more, draws 17 % fewer to 22 % more. The town has changed since that count, so this shows the right size and no more.
- Repaired on 25 December: census and bench took the distances of a cell by the start of its name (`Nature_WeedsHerbs` got those of `Nature_Weeds`); now by the file it lies in, as the scene builder does. Both know cells without `_mid` or `_away`. Ground decals cast no shadow in the count.

As the tree lay on 25 December, 09:28, with the families still at work (**run it again after the merge**):

| | plants: thousand triangles, draws, copies | main | everything beside main |
|---|---|---|---|
| evening, mean of 44 views | 105, 272, 228 | 222, 1,268, 443 | -0.3 % triangles, -995 draws of 3,308 |
| night, 24 views | 91, 230, 200 | 163, 961, 335 | +2.4 %, -730 of 2,586 |
| day, 11 views | 98, 274, 241 | 189, 1,163, 403 | +1.8 %, -887 of 3,121 |

| Meshes | near / mid / away, thousand triangles | limit of near | MB now | MB as Unity would import them |
|---|---|---|---|---|
| `Nature_Weeds` + `Nature_WeedsVerge` | 810 / 126 / 22 | 800, **over** by 1 % | 38.4 | 43.9 |
| `Nature_WeedsHerbs` | 448 / 206 / 40 | 450 | 30.5 | 34.9 |
| `Nature_WeedsLawn` | 420 / 221 / 35 | 450 | 31.3 | 35.8 |
| `Nature_MoundTrees` | 466 / 160 / 49 | 500 | 28.9 | 36.0 |
| `Nature_LeafLitter` | 192 / 38 / 12 | 250 | 9.0 | 10.3 |
| ground decals | 28 | | 1.0 | 1.0 |
| kits: trees 14.7, shrubs 7.3, pots 3.1, flowers 2.6, herbs 1.4, grass 1.1 | | | 30.2 | 36.3 |
| **all plants that stand** | | | **169** | **198** |

main has 17 MB of plant meshes and 30 MB of copies in the static batches of each town scene; ours have none there. Every mesh has 16-bit indices.
Dearest over all views: `Nature_MoundTrees` 28 % of all plant triangles, ground decals 11 %, `Nature_WeedsHerbs` 10 %. Views that grew most: `li_plaza` at night +62 %, `gr_shrine_gate` +52 %, `gr_plaza_trees` +49 %, `gr_shrine_steps` +46 %. Pictures over their budget: earth 15.0 MB of 8, mound 9.3 of 3.

## Small corners (round 1b)

`Assets/Iwatsuki/Editor/IwPlantMesh.cs`, called by the importer for every kit piece with levels and every `_near`, `_mid`, `_away` of a chunk of plants. Editor, picture runs and player then have the same corners.

| Part of a corner | Unity's import, Editor | same, player | now, everywhere |
|---|---|---|---|
| position | 12 | 12 | 12: full floats, Unity itself reads them (boxes, occlusion, probes) |
| normal | 12 | 8 | 4: signed bytes |
| tangent | 16 | 0 (stripped where unused) | 0; 4 where a material has a normal map (bark: 186 meshes of 4,435) |
| colour | 4 | 4 | 4 |
| picture coordinates | 8 + 8 (lightmap) | 4 | 4: signed 16-bit numbers; 16-bit floats where bark, stone or bamboo repeat their picture (239 meshes) |
| **bytes a corner** | **60** | **28** | **24 (28 with tangents)** |

| All 4,435 plant meshes once, as the tree lay on 25 December, 08:33 | MB |
|---|---|
| Unity's import, in the Editor (computed: 60 bytes a corner and the indices) | 522 |
| Unity's import, in a player (computed: 28 bytes a corner and the indices) | 264 |
| **now, in both** (counted over the output of the code) | **231** |

- **Indices have 16 bits in every mesh**: the largest cell has 48,533 corners. From 65,536 on a mesh takes 32 bits by itself.
- **It is also more exact.** Unity's player rounds picture coordinates to 16-bit floats. Real geometry lies at u = 1 to 2, where such a float has steps of 1/1024 = four texels of a 4096 picture. The importer turns u + 1 into u - 1 (same texel, the pictures repeat); the steps are then an
  eighth of a texel. The mark for real geometry is now "outside of 0 to 1" (`IwSolid`); the generators go on writing u + 1.
- **Never in a static batch** (batching would copy the corners into every scene, and it writes a layout of its own): the cells lose `BatchingStatic`, a piece with small corners counts as instanced, and the build step takes out what an old scene still holds.
- **The light baker gets copies with full floats** (`IwPlantBake.cs`): nobody promises that it reads signed bytes.
- **No lightmap unwrap for the chunks of plants** (`generateSecondaryUV` off): plants have probe light only, and the unwrap of 3 million triangles would take longer than the rest of the import and split corners.
- 675 corners came with a normal of length 0 (grass 284, herbs 383, mound 5, flowers 3; one corner is counted once per triangle). In the shader that is NaN: a black pixel (the look has Stop NaN on), and in a shadow map a corner without a place. The importer gives them the direction of their triangle.
- A cell may leave out `_mid` or `_away`; the level before it then lasts until the next one begins. **For the herbs builder:** many `_mid` meshes are equal to their `_near`; leaving them out saves memory and costs nothing.
- Checked: the code itself, run outside Unity over all 4,435 meshes (6.6 seconds), against a second reading in Python: positions and colours equal, no triangle torn at a seam, the mark right on every triangle, normals within 0.38 degrees, leaf coordinates within 0.0018 (bamboo; other leaves far less).
  Bark high up a trunk is less exact than at its foot. **Not run: Unity's own writing and building of such a mesh**; `PlantFormatBatch` proves it in about a minute (UNITY_RUN step 3).
- To go back: take the line `IwPlantMesh.Import` out of `IwImportRules.OnPostprocessModel` and import the plants again; everything else copes with both kinds.
- Not done: positions in 16 bits (about 30 MB more). They need a scaled object for each mesh, and a forum report says that Unity's boxes break with them.

## The shader read as an enemy (task 7)

**Found: on Direct3D 11 no leaf cast a real-time shadow, and no leaf stood in the depth picture. main has the same fault today.** `AlphaToMask On` stands in the SubShader, so the shadow pass that Unity generates (`addshadow`) inherits it; that pass returns alpha 0, and Direct3D 11 makes "no sample covered" of it.
It is a known fault of Unity, [issue 848959, "AlphaToMask On in a cutout surface shader removes shadow casting using DX11"](https://issuetracker-mig.prd.it.unity3d.com/issues/alphatomask-on-in-a-cutout-surface-shader-removes-shadow-casting-using-dx11), status "Won't Fix"; it names versions 5.3 to 5.6 and says that OpenGL is right.
In 6000.3.29f1 the macro still says `return 0` (`UnityCG.cginc`, `SHADOW_CASTER_FRAGMENT`). **Not seen by us:** this machine draws with OpenGL, so no picture here could show it, and none can show that the repair works. What it means on the owner's machine: by day no sun shadow of trees and hedges, at the lamps with real-time light none of plants,
and contact shadows and sun shadows that read the depth *behind* a leaf.

| Looked at | Result |
|---|---|
| **shadow pass** | own pass at the end of `IwFoliage.shader`: `AlphaToMask Off`, and it returns 1. Same movement, change of level leaf by leaf, instanced. New: in the depth picture a card seen from its edge is missing, as in the colour and the normals. `shader_check.py` refuses a shader with the old fault (it fires on main's) |
| **alpha to coverage with discard** (colour) | right: alpha 0.3 to 1 with 2 samples. A camera without MSAA (phone clips) gets what the graphics card makes of it, Unity's manual calls that unpredictable; as in main |
| **leaves seen from behind** | N and the face F look opposite ways there, and `_Facet` is 0.4 to 0.62: of the blend little is left (shorter than 0.3 on 40 to 100 % of the leaf area seen from its back), the relief was then added at full length, 3 to 10 times too strong. The blend is now made 1 long first.
  Correct, but hardly to be seen: 0 to 0.5 % of the pixels of three views in the bench change by more than 4 levels, brightness the same |
| **NaN from vectors of length 0** | `IwDir` in `IwFoliageMove.cginc` in place of `normalize` wherever two directions can cancel or a corner can lack its normal: normal, face of a pixel, half vector, light through the leaf |
| **VFACE with instancing** | new in our shader, main has none. The way of Unity's own SpeedTree 8 surface shader (`VFACE` in `Input`, instanced). It decides about underside, dust and the sign of the relief, nothing else: if it were wrong on Direct3D 11, undersides would show on top wherever `_Under` is set (0.1 to 0.55, all new sets but the grass), nothing would be missing |
| **half precision of positions** | positions are `float` everywhere; Direct3D 11 on a PC calculates `half` with 32 bits. What is left is the grid of 32-bit numbers 150 m from the middle of the town, 0.015 mm: the face of a leaf is off by about 1 degree at 1 m and 3 at 30 cm |
| **u + 1 at the seam** | a triangle never mixes both kinds (measured on all meshes). On the outermost pixel of an edge, MSAA can read u a little outside: a card may then count as geometry for that pixel (its melting edge is missing), nothing more |
| **added lights: headlights** | **cost nothing: the headlights of the traffic, the bike and the scooter are drawn glow (`nightFx`), not lights.** Real lights are 7 lamps, 3 cafe lights and 1 sensor lamp. Unity draws a plant once more for each, never instanced: 59 more draws in the mean evening view (main 107), at most 220 (`gr_willow`, main 288); triangles 28 thousand (main 115). Night 50 (84).
  Upper bound: hidden plants count, and main's plants may share batches |

## The C# read a second time (round 1b)

All 11 files of the plants, as somebody who wants the first run in Unity to fail. Found and repaired:

| Found | What would have happened |
|---|---|
| `PlantSceneProblems` called a cell with only one level an error | about 85 cells of litter that end after their near mesh: every town scene fails the check. A cell now needs as many levels in its group as it has meshes |
| `PlantChunks` was a fixed list of three names | after a new light the herbs, the lawn and the litter would have kept the old one (`IwWorldRelight` of thread C asks this list). It is now worked out from the kit entries, no change there |
| plants with small corners stayed in static batches in play mode | the build step took them out only for a player |
| copies for the light baker had picture coordinates below 0 (real geometry is stored as u - 1) | nobody promises that the baker repeats a picture downwards; they now lie at 0 to 2, as the generators write them |
| a mesh imported before its materials were in the registry keeps tangents for ever | `PlantCheckBatch` names it: import again |
| `Layout/plants/night/herbs.json` (flowers of karasu-uri that open at night, written by `pl_herbs.py --places`) was read by nobody | the flowers would have stood nowhere, without a word. Scene builder, stage, check, bench, light rule and census now read a folder for each time of day; tried with one plant: it stands in the night count and not in the evening's. The call in `IwWorldBuilder.cs` (our own hook) got one more argument, `ts.name` |

Suspected, read, and right: only `Prop_*` gets a collider from the kit; the day swap touches six groups of names (`DayNoEmissionPrefixes`) and none of our 20 materials; distances are worked out from metres and the size of the group (`HeightAt`), not from the share of the screen a piece happens to fill; after a bake every plant is compared with the note taken before it.

## Rules for the builders of the families

- Kit entry: `"lod_metres": [a, b, c]`, one number per level, rising; the last is where the piece ends, 0 = never. `"collider"`: `"trunk"`, `"box"` or nothing.
- Chunks: meshes `<X>_near`, `<X>_mid`, `<X>_away` beside each other in one FBX, one trio per cell; the entry of the chunk has `"lod_metres": [near, mid, end]` (default 9, 24, 70).
  The distance counts from the edge of the cell, so half the diagonal is added: **cells of 6 to 8 m**. A cell of 30 m keeps its near mesh up to 27 m away.
- The name of the chunk or of the mesh needs one of the words that keep colliders away (`weed`, `leaf`, `leaves`, `foliage`, `trees`, `detail` ... `IwWorldConfig.NoColliderTokens`). The check names the ones without.
- Shadows: level 0 always casts, level 1 from 0.4 m height on, all levels from 1.2 m on. In the player a near mesh over 3,000 triangles does not cast; its level 1 does it.

## Changes in shader and wind (commit 636c16a4)

| Found | Repaired |
|---|---|
| `#pragma target 3.0`: `UNITY_SUPPORT_INSTANCING` needs 3.5 | target 3.5 |
| the shadow pass (now our own, see task 7) switched the flutter off, but the same pass also draws the camera's depth picture: leaves up to 12 mm beside their own depth, wrong shadow edges on them | flutter is off only when the light has a shadow bias (a real shadow map) |
| `LightingIwFoliage_GI` used `data.worldViewDir`, which not every generated pass fills | works it out itself |
| three members of the output structure in one line; the generator's older parser may lose some (a suspicion, cheap to avoid) | one per line |
| `IwWind`: a camera that draws into a picture (phone clips) could use up the push of the legs of that frame | the push takes the first screen camera |

## Decisions (the lead numbers them)

1. **Levels change by time (`animateCrossFading`, half a second), not over a band of distance.** A band stands still as a stipple when the player stands still, and draws both levels all the while. The scene files keep the hard change;
   the build step switches the soft one on, because picture runs jump from view to view and would catch the half second. Bark uses the Standard shader, which has no fade: both trunks are drawn for that half second.
   The fade is Unity's dither pattern. Report section 10.11 excludes ordered dithering as a look; `research/craft.md` 4.9 proposes to dissolve leaf by leaf instead. That works with this code unchanged; the lead decides.
2. **Instancing instead of static batching from 500 corners over all levels.** Batching copies every corner of every instance (28 to 44 bytes). With the layout's 1,772 plants at the limits of BRIEF.md that is 456 to 684 MB a scene;
   instanced 28 to 41 MB; today's plants need about 36 MB. Smaller pieces stay batched. Not instanced by Unity: objects with a light probe volume (trees, chunks) and the extra lights of the forward pass.
3. **One volume per plant or cell.** Near mesh owns it, the others use it, so brightness does not jump at a change of level. Single plants get one by the unevenness of their light (task 4), not by their distance to a lamp as craft.md 4.12 proposes.
4. **Colours are not bled again by the importer** (`alphaIsTransparency` off): the generators did it. Mips keep their coverage at 0.5, which is also the cutoff the check asks for.
5. **Only one level counts in the light bake**: level 0 of light pieces, level 1 or `_mid` of heavy ones (task 2).

## Risks, largest first

- **The light bake.** The baker sees about 2 million triangles of plants instead of 0.5 (8 without task 2), chunks not counted. It takes about 4 GB today, the night 6 to 7. Measure with the coarse bake first (UNITY_RUN step 7); if it is still too much, lower `BakeWhole` in `IwPlantBake.cs`.
- **Unity's own surface shader generator, FXC and HLSLcc have not seen the shader.** The offline check expands it by hand after the known generated code and compiles 374 variants with DXC against Unity's own include files; it cannot
  show what the generator makes of the source. A test with a separate HLSL parser was refused by the permission rules here and left out. First thing to look at after the import.
- **Direct3D 11: leaf shadows (own pass, task 7) and alpha to coverage can only be judged on the owner's machine.** First thing to look at there: by day, does a street tree throw a shadow with holes?
- **The picture limit stops the first run**: item 3 of "For thread C". It must go in before `PlantPrefabsBatch`.
- **Size of the scene files.** 19 MB each today. A cell writes its levels, light volume and flags into the scene, by estimate 12 kB; with 1,974 cells 40 to 50 MB a scene. GitHub warns above 50 MB and refuses above 100.
  **For the earth builder:** 719 cells are litter, and half of them have 40 triangles or fewer in their near mesh (weeds 349, herbs 630). Each costs a group, a light volume, a draw and its lines in three scene files: put small ones together, and leave `_mid` and `_away` out below about 100 triangles.
- **About 2,000 light volumes** (one for each cell; main has 68) with about 83 thousand points (main 90 thousand), about 5 MB, filled once at load. The time of that is not known; the occlusion bake gets about 5,500 more things that can be hidden.
- **Unity's build may round the small corners** although nothing written says so: `PlantFormatBatch` shows it in the first minutes, and one line takes it back.

## For thread C (shared files; not changed by me)

1. **Done by us, agreed (05:15):** `IwWorldBuilder.Far.cs`, `WantsFar`: `&& !IsPlantLevel(renderer)`. Chunks with levels bring their own far mesh; without this the validator wanted a second one as soon as `Nature_MoundTrees` has levels.
2. **Done by us, agreed (05:15):** `StationBuilder.TownKit.cs`: the heights between the first and the last level are spread in even (geometric) steps. Nothing changes for things with two levels. A station that was built before needs a new build once `Tree_StreetTree_*` has more than two.
3. **MUST be in this tree before the first run (UNITY_RUN step 3):** the picture limit, `IwMaterialBuilder.cs` line 158, `TextureLimitMb`. Thread C raises it to 480 MB (agreed, orders/engine.md); on 25 December it is still 290 here, on `origin/main` and in every other branch of this clone.
   The plants need 322 to 334 MB: the town had 281.7, the new pictures are 64.7, old ones for 12 to 24 leave the registry. Above the limit `Build` answers "no": `PlantPrefabsBatch`, `-iwMake` and every world build end with an error.
   Line 274 sets `enableInstancing = false` for all: leave plant materials out, else `BuildBatch` alone switches it off until `PlantPrefabsBatch` or a world build runs.
4. `IwWorldBuilder.SourceFiles()`: `Layout/plants/*.json` and `Layout/plants/*/*.json` belong into the world stamp, so that a changed place asks for a new world.
5. `IwWorldValidate`: one line that calls `IwWorldBuilder.PlantSceneProblems(out counted)`.
6. The dark spots under trees at lamps (LightPools) read the capsules of `World/Vegetation` only: also `World/Plants`.
7. `Tools/rebuild_all.sh`: a step `plants` in stage `meshes`: `$BPY Tools/world/plants/build.py --all`, after `nature`.
8. `IwWorldCapture` draws without MSAA, the game has 2x: leaf edges in pictures are harder than in the game. The plant stage now helps itself (task 5). Cleaner, whenever that file is open anyway: `public static int Samples = 1;` and `antiAliasing = Samples` in the line that makes `IwCaptureRT`;
   then the class `Samples` in `IwPlantStage.cs` shrinks to one assignment.
9. **Quality menu (`MenuSettingsApplier.ApplyQuality`), a proposal, nothing needed now.** Low already halves `lodBias`, so plants change level at half the distance (near mesh to 3 to 6 m, end at 30 to 45 m), and shadows follow the level.
   If Medium is too slow on the owner's machine, 0.75 there is the first thing to try. No own setting for plants.
10. **Done by us, agreed (05:15):** the one line in `BakeOpenScene` (`IwWorldBuilder.Lighting.cs`): `bool ok = BakeWithSimplePlants(scene, () => BakeStates(ts, scene, res));` in place of `bool ok = BakeStates(ts, scene, res);`. Everything else is in `IwPlantBake.cs`.

Read and right without a change: `IwMeshTrim`, `IwShadowMerge`, `IwDrawCount`, `RailCapture`, occlusion, `IwDrawDistance`, `GameSceneChecks`, `CafeHours`, `IwWorldRelight`, the light probes, the material `IW_Nature_WeedAtlas` of the stations.

## Checked how

| Check | Result |
|---|---|
| `Tools/world/plants/offline_compile.sh all`: 12 Editor and 6 player assemblies against the Editor's DLLs and the packages' sources | PASS |
| `shader_check.py`: 374 compiles over the keyword sets of forward, added lights, the own shadow pass, meta, and all passes of the depth-normals shader; its copied passes against the source in the Editor | PASS, 9 of 10 passes equal, the tenth is ours |
| `IwPlantMesh.Shrink` outside Unity over all 4,435 plant meshes, output read again in Python | 0 problems |
| a plant in `Layout/plants/night/` put in for a test (bench, census) | in the night view, not in the evening view; the C# side only compiled |
| the parts without Unity types (names, places files, merging of entries, shadow rule) in a small program | 21 of 21 (not in the repository) |
| `census.py`: main's numbers beside the count made in Unity for graphics round 1 | triangles +4 to +26 %, draws -17 to +22 %, on an older state of the town |
| import, prefabs, stage, checks, build step in Unity | **not run** |
