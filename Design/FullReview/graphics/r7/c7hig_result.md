# c7hig: Higashi-Iwatsuki (critics' round 7)

Status: in work. Branch `fr/c7hig` (local), DECISIONS FR-680 to FR-689. No Unity, no bake here.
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
