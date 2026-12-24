# c7hig: Higashi-Iwatsuki (critics' round 7)

Status: built, proven offline, committed. The look needs the new bake. Branch `fr/c7hig` (local), DECISIONS FR-680 to FR-689. No Unity, no bake here.
Proof tool: the real `StationBuilder*.cs` compiled against a small stand-in for Unity and run in 6 s (`gen.sh`, scratch folder `/home/user/fr_work/scratch/c7hig`). Against the meshes in the main tree it gives the same corners (2e-5 m) for all 104 meshes, 80 of them with the same light UVs, 24 with another order of the charts.

## Findings

### C7E-1, C7E-3: houses, streets and fences that glow at night (FR-680)

- Cause: as the critic says; read again from `LightingData.asset` (night, level 0 of the probes, green): plaza corners 0.029 and 0.039, island 0.016, far track 0.0025.
- Change: `LightFrom` in `StationBuilder.Higashi.Plaza.cs`; fence split into N / S, near / far.
- Proof: 10 anchors in the run, each within 0.1 to 3 m of a probe. Expected at night: houses 1/12 to 1/15 of the light, streets 1/8, far ground 1/6. The evening falls too (houses 0.07 to 0.12 -> 0.010): dark houses with lit windows, as at Iwatsuki.
- Cost: +64 triangles, 3 renderers.

### C7E-5: tiled wedge beside stairs B (FR-681)

- Change: `yMax` in `SlopedDado` / `StairDado` (`StationBuilder.Detail.cs`), used by this stair only; the wall of the well closed up to the deck.
- Proof: highest tile corner 7.48 (deck 7.50), before 8.60. The other stairs of both stations: same corners.

### C7E-4: orange sheet on the blind (FR-682)

- Change: `IwLightmapUv` (`inset`), both calls in `StationBuilder.Kit.cs`, `HCfg.RoomLightmapScale` 1.6.
- Proof: the upper slats read v 0.8120 instead of 0.8182, chart edge 0.8189 (1.6 texels inside). Corners that read past a chart edge: see FR-682. All uv2 in 0..1. The town calls `Apply` without `inset`: same result as before.

### C7E-6: black goods (FR-685); C7E-8: office windows (FR-684); C7E-9 and "worse": entrances (FR-683)

- `Hi_Goods` is a submesh of its own in `Hi_NorthRooms` and `Hi_SouthRooms`; one more draw call per room mesh. The closed shop has none of it.
- The windows: one line in `StationBuilder.Kit.cs` (owner c7iwa), for both stations.
- The entrance fitting: `StationFront` (`StationBuilder.Deck.cs`, owner c7iwa) has two new arguments with the old values as default. One line in `RailTests.Lamps`.

### C7E-7: patch on the back wall of the closed shop

Left as the critic says. The room is now baked with 8 texels per metre, its edge gets softer or goes.

## Beyond the findings (FR-686 to FR-689)

New file `StationBuilder.Higashi.Wear.cs` (called by `BuildHigashi` after the surroundings); hooks in `.Higashi.cs`, `.Higashi.Plaza.cs`, `.Higashi.Lights.cs`.

| What | Proof (offline run, evening and night) |
|---|---|
| Weeds: 7 meshes `Hi_Green_*` | 1,345 clumps, every foot on ground, those where people walk at most 0.23 m; platform ends stay 1.5 m clear of the train |
| Marks, vents, pipes, ivy: `Hi_Marks`, `Hi_WearThings` | uv2 0..1, normals ok, 1.2 cm and more off the wall |
| Dead lamps, half-lit bicycle roofs, dark windows, lamp at the crossing | 204 lamps evening (204), 178 night (180); Mixed overlap 3 as before |
| Telephone box (-15.95, 48.4), dead drinks machine (13.22, 75.58) | collider each, seen in the preview |
| Window pictures `Hi_WinWarm`, `Hi_WinCool` | preview: curtains and blinds read at 10 m, no blazing panes |

Cost: evening 60,825 -> 61,343 triangles (+0.9 %), night 61,155 (+0.5 %); fewer parked bicycles pay for most of the weeds. 104 -> 117 station meshes plus 7 town kits. No new texture file; `Bldg_WinLit` (its light map is 2048, as the town uses it) and `Bldg_WallMarks` are now loaded at Higashi too.
Iwatsuki: same 43,588 triangles, same lamps, same materials; only light UVs of thin pieces moved in 20 meshes (FR-682), and `WindowCool` is darker.

Not proven here: the colours after the bake, and the look of `IW/Foliage` under these probes (preview with Cycles, no Unity). Frame time not measured.

## For the integrator

Lines in files of others: `StationBuilder.Kit.cs` (two `Apply` calls, `WindowCool`), `StationBuilder.Deck.cs` (`StationFront`, two arguments), `StationBuilder.Detail.cs` (`yMax`, `FacadeWindow`, only Higashi uses it), `RailTests.cs` (one line), `IwLightmapUv.cs` (`inset`).

1. Material import of the town first: `IW_Bldg_WallMarks.mat` must exist (it is in the main tree, but not in git). Without it the station has no wall marks and the log says so.
2. `RailScenes.BuildHigashiBatch` and `BuildIwatsukiBatch` (both change), then the bake of the rail scenes.
3. `RailTests.RunBatch`.
4. `Assets/Iwatsuki/Station/Meshes/Station/Station_Hi_LineFences.asset` (+ `.meta`) is not used any more (four meshes instead).

Look at after the bake:

- Night: `railing_bikes` and `taxi_rank` (houses darker than the sky, streets dark, telephone box alone), the north shops (red lamp, one lit room), the east end of the platform (lamp over the crossing).
- Evening: `fence_foot` and `north_plaza` (marks and ivy not too strong), `dark_shop` (no orange on the blind), `shop_windows` (goods visible, posters not glowing).
- If too dark: the weeds and houses follow `LightFrom` / `HFarLight` (one place each), the crossing `Crossing_Lamp` (2.4), the entrances `HCfg.EntranceNight`.
