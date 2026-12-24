# V6 result: the café and the pocket items (graphics loop, round 1)

Branch `fr/v6` (on top of `fr/v2`). Pictures (before | after, JPEG 85): `/home/user/fr_work/graphics/r1/V6/`. They come from a lab scene: the town cut down to 62 m around the café, the café built by the real `GameAssembler.StepCafe`,
baked at half samples with BakedAO and 1024 pages (the settings of `fr/g1`). I expect a full bake to be cleaner, not different; nobody has seen one yet.

## What is built

| Change | State | What it is |
|---|---|---|
| IN-4 lightmap | built | The cause of the smooth, floating look: Unity's unwrap left 0.1 to 1 texel per metre on walls and counters instead of 10. `cafe_lightmap.py` lays out the charts itself (to scale, walls and floors kept whole), the FBX brings the second UV set, `cafe.json` "lightmap" the page size of every object, `IwCafeImport.cs` keeps Unity's unwrap off, `CafePage()` sets the scale. All lamps cast soft shadows (radius 0.03 to 0.05). Check: no café object shares a texel with another object (`GameSceneChecks.SharedPages`, texel level) |
| IN-2 lantern of the street | built | 87 lamps instead of 42: islands over tables, queue and booths; LED line and four spots on the counter slats; a wash down the oak wall behind the bar; pendants over the window tables; menu boards light the ledge; showcase; three lamps in the window head onto the pavement; by day three baked sky panels behind the big windows; glass alpha 0.18 to 0.08 |
| IN-3 (café), highlights | built | New shader `IW/Interior` (Standard plus: highlight of baked lamps from the directional lightmap, the room's own reflection probe as a turned box, velvet sheen, vertex colours). Brass, steel, glaze, stone and varnish differ now. Metals 0.3 to 0.35 metallic on a brushed albedo |
| IN-5 night | built | Pipe grille on the side window with the street light through it, pastry case on standby, camera monitor, insect lamp in the kitchen, exit signs. Everything else is dark. Wet strips are in the bake |
| IN-9 service side | built | wall paint with a fine relief, dado 1.1 m with line and scuffs, steel corner guards; yard: bulkhead lamp, drain stain, beer crates, mop bucket. **Dropped:** hand marks at switches |
| IN-10, IN-11, IN-12 | built | siphons (stand, bulb, funnel, coffee, burner), opal globes, cup wall, stained-glass shades, channelled velvet booths with walnut ends and brass number plates, sofa corner; two-group espresso machine, grinders, pastry case with fourteen things in it, till tablet, coin changer, brewer, syrups |
| IN-14 traces of people | built | evening and day only (`Small_Open`, `chunkObjectScenes`): used tables, newspaper, tray, jacket, umbrella, one chair pulled out 25 cm; a bentwood chair of bent rods. Night: all cleared. No names, nothing broken, no hint of the story |
| IN-15 pocket items | built | seven models (220 to 798 triangles, one 1024 atlas), shown upright and facing the reader; words as in `items.json`; the IC card is an invented one. `InspectView` now prefers the item's `inspectModel` to the scene object |

## Numbers

**Light** (960x540 lab shots with the full filter, day and night from the last round; evening from round 3, before the last trim of 2,734 triangles, the weaker exit lamp in the corridor and the probes at the back door):

| View | evening | night | day |
|---|---|---|---|
| tables | 47.2 | 12.7 | 59.6 |
| queue | 52.2 | 8.1 | 63.1 |
| behind the bar | 52.5 | 8.6 | - |
| siphon counter | 58.9 | 4.6 | 63.0 |
| booths | 48.7 | 6.0 | 56.7 |
| kitchen | 51.8 | 6.5 | 63.6 |
| staff room | 31.3 | 11.1 | 39.2 |
| corridor | 37.2 (exit lamp halved since) | 15.2 | - |
| shop front from the street | 38.9 | 11.0 | 88.2 |

- Night before: 2.8 to 4.2 (critic). Target 8 to 12 with half of the pixels at true black: behind the bar, staff room and queue are inside it, tables just above (12.7), booths, kitchen and siphon counter below (4.6 to 6.5), the corridor above (15.2, the exit sign). **The true blacks fall short:** in the rooms 11 to 41 % of the pixels are under 3 of 255 (corridor 1 %), not half.
- Shop window in the street view, evening: median of the glass 30 before, **47 now, target 60: not reached**. More light would have cost the dark between the islands.
- Lamps: 87 entries (42 before): 79 in the evening, 11 at night, 81 by day. All new ones are Baked; still three Mixed switch lamps, so the limit of four overlapping Mixed lamps is not touched. No new runtime light or shadow caster.

**Cost** (lab scene, frustum only, no occlusion culling, town cut at 62 m; the real scene has occlusion data and will differ):

| View | triangles before | now | | draw slots before | now |
|---|---|---|---|---|---|
| tables | 241,925 | 260,123 | +7.5 % | 1028 | 1066 |
| siphon | 221,631 | 239,939 | +8.3 % | 866 | 906 |
| booths | 244,517 | 262,787 | +7.5 % | 1026 | 1066 |
| kitchen | 280,375 | 298,683 | +6.5 % | 1175 | 1215 |
| queue | 158,951 | 177,241 | **+11.5 %, over the limit of 10 %** | 702 | 742 |
| street, 10 m from the front | 286,085 | 304,273 | **+6.4 %, should be 0** | 1267 | 1305 |

Behind the bar and booth table: about +9.3 % (calculated from the last trim, not counted). The café chunks have 42,958 triangles (24,650 before); 17,930 of them (`Small_*`) are not drawn beyond 30 m, so a street view from farther away has 25,028, about as before. The 30 m were not photographed: the lab counts by frustum only.

**Checks:** `wcompile` 12 x ok; `GameplayTests` 179 PASS, 0 FAIL (seven new item checks; run before the item material got its faint glow, the only C# change since); café step in the lab 0 FAIL, 1 WARN (sensor zone, a lab artefact); shared lightmap texels 0 in evening, day and night; `cafe_clearance` and `cafe_faces` 0 failing, walkway widths as before; `check_secrets` OK.

## What the integrator must run (in this order)

1. `python3 Tools/world/textures/cafe.py` is **not** needed: the textures are committed.
2. `/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_build.py --skip-textures` (chunks and kit FBX, `cafe.json`, material registry; 40 s) and `/home/user/bpyvenv/bin/python Tools/world/cafe/cafe_items.py` (`Items.fbx`).
3. First start of Unity: `IwCafeImport` is a new model rule, so **all models are imported again once** (10 to 20 minutes on the shared machine).
4. `IwMaterialBuilder.BuildBatch`, `Game.EditorTools.ItemModelBuilder.BuildBatch` (material and seven prefabs in `Assets/Game/Resources/Items/`; commit them with their `.meta`: no scene refers to them, but the game loads them).
5. `IwWorldBuilder.BuildAllBatch` (or the café chunks), `GameAssembler`, then the full bakes; the café needs a new bake: its lightmap layout, lamps and materials changed.
6. `GameplayTests` (new: seven item checks), `GameSceneChecks` (new: shared texels), the walk means of the street.
7. A worktree that was copied: when scripts of `FtfLook` are "missing", delete `FtfLook*.dll` in `Library/Bee/artifacts` and `Library/ScriptAssemblies` (they were compiled with the other tree's paths).

Merging: `GameAssembler.Cafe.cs`, `InspectView.cs`, `PickupItem.cs`, `GameplayTests.cs`, `GameSceneChecks.cs`, `items.json`, `Tools/world/textures/cafe.py`. `IwCafeImport` runs after `IwImportRules` (order 100), so `fr/g1`'s rule for café chunks may stay.

Not run: a full-quality bake, a player build, the street walks (walk mean), frame rate.

Not happy with:

- the shop window is 47 of 60, and the queue view and the near street view are over their triangle budget (above);
- the polished stone and the counter show a soft sheen, but no crisp reflection of a lamp: the probe is too small for it;
- the kitchen is right but plain, the hand marks at the switches are dropped;
- the evening was not photographed again after the last small changes (see the note over the first table);
- everything was judged on half-quality bakes in a cut-down town. **Not seen by anyone yet: a full bake.**

The kitchen has no "before" picture (the old view stood elsewhere); corridor, staff room and yard are the same place from a slightly different spot.

## Asks

- **V2 / integrator**: the shop front now gives light to the street (three lamps in the window head, glass alpha 0.08). `cafe_ext_front` rises by about 6 of 255 as a whole picture; measure the evening walk mean after the bake. If it is over 24, lower `head_1..3` (2.2) in `cafe_place.py` first.
- **V2**: the café probes are no longer black at night (six small lamps with bounce); your check may count them again.
- **V5**: nothing in `IW_Cafe_*` changed its name; new names are `Dado`, `GlassSmall`, `GlassRim`, `GlassDark`, `SiphonCoffee`, `Water`, `IcedCoffee`, `LedLine`, `InsectLamp`, `FabricNavy`, `Crust`, `Small`, `ExtStain`, `Grille`, `Glaze`, `Food`, `Cloth`.
- **Text owner**: the prints in Japanese (order slip, notice, receipts) say what `items.json` says in English; change both together.

## Lines for the tracking files

CREDITS.md: none (no external file; fonts Noto CJK and Klee One are credited already).

LIGHTING.md, new section:

### 15. The café (graphics loop r1, package V6; DECISIONS FR-210..FR-218)

**Lightmap.** The café chunks bring their own second UV set (`Tools/world/cafe/cafe_lightmap.py`): charts to scale, two texels apart, a page per object. `density()` in `cafe_build.py` is the place for texels per metre: floor 20, table tops 24, counter 20, small things 20, walls 10, back of house 9, outside 1 to 6. In all about 0.67 million texels (two thirds of a 1024 page). An underside has its own chart: in one strip with the top it blacks out a saucer.
**Lamps** (`cafe_place.py`, all Baked except the three switch lamps, which stay Mixed, and the corridor sensor). Evening and day: cans over tables and queue, track over the work top, LED line with spots on the counter slats, a wash down the oak wall, pendants (window tables, booths, siphon bar) each with a weak lamp upwards, sconces, floor lamp, shelves, pastry case, menu glow (area), window head onto the pavement. Night: street light through the grille, pastry standby, monitor, insect lamp, a spot close behind the pass window (its light on the siphon bar; farther back its cone paints the kitchen wall violet), two exit signs. Light probes stand on both sides of the back door. World indirect at night is 0.1, so these carry `bounceIntensity` 2.5 to 5.
**Shader `IW/Interior`**: Standard plus the highlight of baked lamps (directional lightmap), the room's probe as a turned box, velvet sheen, vertex colours. `_BakedSpec`, `_Mirror` (1 = as in Standard; above 2 a haze covers the stone), `_Sheen`; all 0 = Standard.

DECISIONS.md:

| FR-210 | 2026-12-22 | The café chunks bring their own lightmap UVs (`cafe_lightmap.py`); Unity's unwrap is off for them (`IwCafeImport`) | §10.3 step 7 asks for about 10 texels per unit; the unwrap left 0.1 to 1 on walls and counters because every small facet got a chart with a wide gap |
| FR-211 | 2026-12-22 | Interior materials use our shader `IW/Interior` instead of Standard; `GameSceneChecks` fails when a café object shares lightmap texels with another | §10.3 uses Standard; with baked lamps only, Standard shows no highlight, so brass, glaze, stone and velvet all looked like card. No light, grade or post effect of its own |
| FR-212 | 2026-12-22 | Café light plan: islands with dark between, all lamps with soft shadows (radius 0.03 to 0.05) | critic IN-2, IN-4; C2-B M5 had taken the shadows off because of blotches, which came from the lightmap layout |
| FR-213 | 2026-12-22 | The closed café has six small lamps of its own at night; the side shutter is a pipe grille, the front shutter stays solid | critic IN-5: means of 2.8 to 4.2 of 255 showed nothing; silhouettes need a source |
| FR-214 | 2026-12-22 | Pocket items have close-up models (`Resources/Items`); `InspectView` prefers them to the scene object and turns them upright; import options live in `.meta`, not in a postprocessor | critic IN-15; a new AssetPostprocessor for textures makes Unity import the whole project again |
| FR-215 | 2026-12-22 | Things in use are one chunk object, `Small_Open`, active in the open scenes only (`chunkObjectScenes`) | critic IN-14; at night the shop is cleared |
| FR-216 | 2026-12-22 | Glazes, food and cloth share one material each, the colour is in the vertices (`MB.recolour`) | 22 draw calls fewer per café view |
| FR-218 | 2026-12-22 | `Small_*` café objects end 30 m from their middle (one-level `LODGroup`, FOV 60) | the detail pass must not make street views dearer; cups are 2 to 3 pixels there, behind glass |
| FR-217 | 2026-12-22 | Metals 0.3 to 0.35 metallic on a brushed albedo; black powder coat is a dielectric | critic IN-3; fully metallic surfaces go black where the probe is dark |

