# Nature (owner: nature): mound, retaining wall, trees, weeds, soft ground

Brief: W§3.5 (mound, wall, shrine), W§3.1 / W§3.6 / W§3.7 (junipers, niwaki pines, willow, ginkgo), W§6 (vegetation), W§8 (night
read: "a black mass of trees over a pale wall"). Contract: WORLD.md. Everything is procedural and our own (no external assets) except
`IW_Nature_Grass`, which references the Look Lab texture Grass004 (ambientCG CC0, already in CREDITS.md). The plaque font is Noto
Serif CJK JP (SIL OFL 1.1, the lead's single CREDITS.md row for baked sign text).

## Rebuild

```
/home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py            # ~7 s: textures, nature.json, kit, chunks, baked ids
/home/user/bpyvenv/bin/python Tools/world/blender/nature_build.py --preview  # + Captures/world/nature_mound_night.png, nature_kit.png (~45 s)
```

Deterministic (string seeds; textures and JSON are byte-identical on a re-run; FBX differ only in the exporter's time stamp).
The build asserts every kit piece <= 8 k, every chunk < 300 k and all nature chunks < 600 k triangles (U1 budgets, PLAN.md).
Fill pass U2 (2026-12-09): `Tools/world/fill/nature_U2.md` (new kinds flower_bed .. potted_cluster in `nature_fill.py`, yard / garden decals and tilled ridges in `nature_ground.py`, partial rebuild `nature_build.py --u2`).
Asset upgrade U1 (2026-12-09): see `Tools/world/upgrade/nature_U1.md` (what changed, before/after tris, albedo means, renders; sections "Round 2" and "Round 3").
The weeds build reads the world chunks of the streets and buildings owners (ground snap, walls) and the layout props (parked cars): re-run
nature_build.py after they change.
The build stops by itself when a weed stands in the air (`Site.floating`, more than 12 cm over the ground; bars, posts and signs are no ground:
`BARS`, FR-555) or a leaf card hangs across the shrine steps (`way_blocked`, FR-557).

| Script | Does |
|---|---|
| `Tools/world/textures/nature_textures.py` | all `Nature_*` textures (numpy + Pillow) |
| `nature_lib.py` | mesh builder, material table (writes `Tools/world/materials/nature.json`), plant generators, mound height field, kind -> kit mapping |
| `nature_kit.py` | `Assets/Iwatsuki/Art/Kit/Tree_*.fbx` |
| `nature_mound.py` | `Nature_Mound.fbx`, `Nature_MoundTrees.fbx` |
| `nature_ground.py` | `Nature_Ground.fbx`, `Nature_Weeds.fbx` (both in 60 m cells `_cXX_ZZ`, FR-91; the mound trees in 30 m cells) |
| `nature_u1_preview.py` | U1 before/after close-ups: `kit|world|ground <tag> [views]` -> `Captures/world/upgrade/nature_<view>_<tag>.png`; round 2 adds kit views `juniper` (+`juniperlit`), `ginkgo` (+`ginkgotrunk`), `bamboo` and world views `carweeds`, `carweeds2`, `kerb`; round 3 adds kit view `willow` (+`willowlit`, `willowunder`) and world view `willowplaza` (+`plazaspawn`); world views load the streets chunks and place props / vegetation snapped to them when the streets FBX are real |
| `nature_preview.py` | Cycles previews: `mound [--night]`, `kit`, `top`, `shrine [--notrees]` (writes `/tmp/nature_preview/` unless a path is given) |
| `nature_build.py` | runs all of the above in order |

## World chunks (`Assets/Iwatsuki/Art/World/`, true world position, wrapper yaw 180 like every chunk)

| Chunk | Triangles | Content |
|---|---|---|
| Nature_Mound | 5 319 | earth mound on `layout.mound.outline` (CDT, 1 m grid, `top_height` 5.0), retaining wall on `retaining_wall.polyline` (3.8 m + 0.12 m coping, 0.35 m thick, foot at -0.3 m), bronze plaque at `retaining_wall.plaque` (0.45 x 0.34 m at 1.38 m), ground variety (gravel forecourt r 3 m with edging stones, bare earth by the steps and memorial, moss on north slopes, leaf litter) |
| Nature_Shrine | 8 459 | graphics round 2 (FR-340, `nature_shrine.py`): 25 worn steps (0.20 m rise) from `shrine.stairs_from` to the platform, cheek and dry stone walls, hand rail, torii with rope, hall, offertory box, two stone lanterns, memorial, koshin stone, two jizo, field stones; `Nature_Shrine_detail` = rope, paper, lattice, lanterns (probe light, no collider, not in the bake) |
| Nature_MoundTrees | 158 998 | the 70 `on_mound` vegetation items (35 broadleaf, 21 bamboo, 14 shrub) at the mound surface height, plus understorey (1.7 m jittered grid) and a band of shrubs along the wall edge |
| Nature_Ground | 7 636 | soft ground 2 cm above street level on lots `garden` (Grass004), `empty_lot` (DirtGrass), `vegetable_plot` (Soil with 0.9 m furrows, 0.2 m ridges, leafy crop rows on 3 of 4 ridges); `lot_hiraya_reserved` (W§9 player-house candidate) is flat DirtGrass, no furrows |
| Nature_Weeds | 80 568 | August weed clumps (WeedAtlas species, crossed + splayed cards, rosette / moss ground cards): both sides of the railway board fences, railway lot edges and ballast shoulders, empty-lot margins and floors; U1: layout wall feet, front-yard block walls, lane edges, back of the pavement, kerb foot (tufts + moss strips), pole bases (1 group per 1-3 m); U1 round 2: every weed stands on the real ground of the street / building / nature chunks (ray cast at build time), none inside walls, poles or buildings, none in parked-car footprints + 0.2 m (+ 0.5 x clump height) or solid props (layout `props` positions read at build time, box from `Prop_Colliders.json` via `Prop_Instances.json`); kerb tufts on the L-gutter apron at the kerb face, kerb-less edges beyond the covered U-gutter; U1 round 3: ground tests in world space (building meshes too), flat ground cards 14 mm above the highest surface under each corner (lids, grates, decals, apron slopes) |
| **total** | **251 397** | budget 600 k |

Soft-ground scope: the streets owner does asphalt, paving and kerbs; nobody else lays these lot surfaces. If a base ground plane
exists at y = 0, our lots sit 2 cm above it. The mound mesh meets street level (0.0) on its outline, no skirt.

## Review fixes 2026-12-09

- `nature_baked_ids.json` gains `baked_trunks`: one record per baked mound tree (`id`, `kind`, `pos` [x, z] after `clear_spot`,
  `ground_y` = mound surface, `height`, `trunk_radius` (broadleaf 1.25 x (0.022 H + 0.08), bamboo clump 0.25 R, shrub 0.6 R), and
  `collider_height`); the Unity builder adds a capsule for each under `World/Vegetation/MoundTrunks`.
- Weeds along the railway board fences (both sides) and on the ballast shoulders are 0.15-0.45 m (were up to 1.0 m) so the fence and
  the rails read in the mound view.
- `Nature_Plaque_Color.png` is 512 x 512 (power of two): drawn at the plate's 4:3 and stretched; the plate's 0-1 UVs undo it.

## Baked vegetation ids (do not instance these)

`Tools/world/materials/nature_baked_ids.json` -> `baked_ids`: the 70 layout ids with `on_mound: true` (all `broadleaf`, all
`bamboo`, all `shrub` of layout v3). Reason: the layout gives 2D positions; these stand on the 5 m mound, so the Unity builder
would bury them at y = 0. Two of them were moved off the steps / memorial (deviation, see below); their new positions are in
`chunks.Nature_MoundTrees.moved`.

That file also carries `kind_to_kit`, `kit` (model heights, radii, triangle counts) and `chunks` (triangle counts).
**Note for the lead:** `wlib.load_material_registry()` merges every `*.json` in `Tools/world/materials/`, so this file's
non-`IW_` keys (`_comment`, `baked_ids`, `kind_to_kit`, `kit`, `chunks`, `chunk_tris_total`) end up in the merged dict. The Unity
builder should skip keys that do not start with `IW_` (or the lead moves the file; the name was given in the task).

## Kit (`Assets/Iwatsuki/Art/Kit/`), origin = trunk base / footprint centre at ground, front = Blender -Y

Placement: `piece = kind_to_kit[kind].pieces[variant % len(pieces)]`, yaw = `facing`, **uniform scale = item.height /
model_height**, clamped to `scale_clamp` where given (pots: 0.75-1.3, so pots never shrink to toys or grow into barrels).

| Piece | layout kind | model height (m) | radius (m) | tris | notes |
|---|---|---|---|---|---|
| Tree_JuniperColumn | juniper_column | 2.869 | 0.72 | 4 538 | Kaizuka column: dark 5-lobe twisting core + about 150 volumetric flame tufts on 9 spirals (3 bent, crossed cards + a dark inner card each; two flame tongues in the atlas) |
| Tree_PineNiwaki | pine_niwaki | 3.171 | 1.51 | 1 968 | leaning S-trunk, 7 limbs forking under cloud pads (dark underside, needle brushes on top and rim) + head pad |
| Tree_WeepingWillow | weeping_willow | 5.760 | 3.64 | 7 670 | old shidare-yanagi (U1 r3): leaning gnarled 0.5 m bole with buttresses and a knuckle, 4 arching scaffolds + leader on bezier curves, 3-4 secondaries each arching over, tertiary hangers; 120 streams of 2-4 bent strand cards (to-scale willow columns, own length and sway each), 100+ arching dome shoots, epicormic sprouts; no core |
| Tree_Ginkgo | ginkgo | 18.946 | 7.87 | 7 792 | 1896 giant: 1.7 m burled, fluted trunk with root buttresses, chichi under the limbs and on the trunk, 3 heavy low limbs at 3-5 m, about 25 golden-angle laterals with spur clumps along their whole length, inner shade clumps; green (August) |
| Tree_Cherry | cherry | 7.983 | 5.08 | 4 840 | low fork, wide gnarled limbs (smooth, tapered; U1 r3), forks rising into the crown, clumps on every limb end, flat umbrella of leaf clumps, summer leaf |
| Tree_Broadleaf_0 | broadleaf (even variant) | 13.288 | 7.58 | 6 536 | zelkova: 6-7 steep scaffolds, vase of leaf clumps |
| Tree_Broadleaf_1 | broadleaf (odd variant) | 13.629 | 7.08 | 6 184 | camphor / oak: spreading dome of leaf clumps |
| Tree_Bamboo | bamboo | 7.342 | 3.55 | 5 616 | 14 culms arching out of a tight clump, branch pairs at the nodes from 45 % of the height with hanging leaf sprays, sprays on the whip tips, dead stubs at the foot |
| Tree_Shrub | shrub | 1.680 | 1.48 | 740 | 7-11 leaf clumps on a dome, bare stems |
| Tree_Hedge | hedge | 1.145 | 0.75 | 578 | 1 m segment along local X (0.6 m deep), leafy card faces over a set-back dark mass, uneven top, shoots; tiles; no hedge items in layout v3 |
| Tree_Weeds | weeds | 0.651 | 1.18 | 340 | 24 species clumps, radius about 1 m |
| Tree_GrassPatch | grass_patch | 0.437 | 1.06 | 328 | 26 grass tufts + rosettes, radius about 1 m |
| Tree_Potted_0 | potted (variant % 4 = 0) | 0.556 | 0.48 | 240 | three terracotta pots with leafy plants |
| Tree_Potted_1 | potted (1) | 0.443 | 0.40 | 44 | long plastic planter with flowering annuals |
| Tree_Potted_2 | potted (2) | 0.905 | 0.22 | 326 | morning glory on an andon trellis (3 sticks, 3 rings) |
| Tree_Potted_3 | potted (3) | 1.000 | 0.33 | 88 | planter, 5 strings to a bar on two sticks, morning glory climbing |

Model heights are measured from the mesh (top of the highest card), radii are the largest horizontal extent.

## Materials (`Tools/world/materials/nature.json`, 23 entries)

Cutout (`"cutout": true`, Standard Cutout, cutoff 0.5): `IW_Tree_LeafAtlas`, `IW_Tree_PlantAtlas`, `IW_Tree_MorningGlory`, `IW_Nature_WeedAtlas` (U1).
U1 opaque additions: `IW_Nature_Gravel`, `IW_Nature_MossGround`.
Opaque: `IW_Tree_FoliageCore` (dark dense-leaf texture on the inner crown cores), `IW_Tree_Bark`, `IW_Tree_BambooCulm`,
`IW_Tree_PotTerracotta`, `IW_Tree_PotPlastic`, `IW_Tree_String`, `IW_Tree_Stick`, `IW_Nature_LeafLitter`, `IW_Nature_Soil`,
`IW_Nature_DirtGrass`, `IW_Nature_Grass`, `IW_Nature_RetainingWall`, `IW_Nature_Plaque` (metallic 0.6), `IW_Nature_Stone`,
`IW_Nature_Shrine` (one atlas for everything of the shrine), `IW_Lamp_LanternShrine` (paper lantern and lattice paper, dark by day); cutout with wind: `IW_Nature_ShrineCloth`.
Atlas layout (2 x 2 quadrants, 2048 px since U1): LeafAtlas = broadleaf | juniper / pine | ginkgo; PlantAtlas = grass | weeds / bamboo | willow.
WeedAtlas (2048 x 1024, 4 x 2): crabgrass | foxtail | fleabane | mugwort / dokudami | rosette (top) | moss (top) | dry grass (`nature_lib.WEED`).
Each atlas cell's mean albedo is calibrated to the pre-U1 value (`nature_textures.calibrate`, brightness safety).
UVs are metric (1 UV = 1 m) on tiling surfaces; `tiling` in the registry sets the texture repeat (e.g. wall 0.25 = one texture per
4 m; the wall's UV v = z + 0.2 so the streaked top of the texture sits at the 3.8 m wall top).

Hints for the unity owner (not decided here): cutout textures want `alphaIsTransparency` and `mipMapsPreserveCoverage` (else
distant crowns thin out); foliage meshes carry custom normals (cards lit like their crown, grass lit like the ground), so import
normals as "Import"; cards are double-sided by duplicated faces (back face 1 mm behind), so the Standard shader's culling is fine.
Suggest Nature_MoundTrees and Nature_Weeds as non-lightmapped (light probes) and Nature_Mound / Nature_Ground lightmap-static.

## Simplifications

- Mound height: 0 on the outline rising over 6 m (smoothstep) to 5.0; at the wall edge the earth starts at the wall height and rises
  to 5.0 within 2.5 m; small noise fading out at the edges; flat platforms around the shrine (3 m) and memorial (1.6 m); a ramp
  corridor under the steps. The wall top follows the earth behind it, so it drops below 3.8 m at its two ends where the mound slopes.
- Trees (U1): trunk, scaffold limbs with second-order forks, one bowed branch per leaf clump; crowns = spaced clumps of spray
  cards with small dark cores (sky gaps, branch silhouettes). Baked mound trees use 80 % of the clumps with 15 cards (kit 22)
  and start their crowns lower (16 % of height).
- The hall of the shrine cannot be looked into (a weak light behind the lattice). No readable inscription on the memorial.
- Layout `weeds` / `grass_patch` items stay kit instances; Nature_Weeds only adds tufts the layout does not list.
- The railway weeds are limited to the core (x -75..85, z 30..175).

## Deviations / inferred choices (proposed DECISIONS rows for the lead)

1. Previews are Cycles CPU, not Workbench: the container has no `libEGL`, so Workbench / EEVEE cannot render (bpy prints "Couldn't
   open libEGL.so.1"). The preview shader emulates Unity's backface culling and alpha test.
2. Moved baked trees: `v_broadleaf_033` stood on the steps (to (20.80, 83.87), 2.6 m beside the stair line) and `v_broadleaf_015` on
   the memorial (to (4.35, 70.84), 2.4 m away). Ids unchanged; positions in `nature_baked_ids.json`.
3. Steps: the layout's `stairs_from` is 8.5 m from the shrine, so 25 steps rise 5.0 m over 4.9 m (about 45°, steep shrine stairs
   "otokozaka"); torii at the stair top, shrine 2.9 m behind it. [I]
4. Torii faded vermilion with a black kasagi, shrine wood grey-brown, roof of green-brown copper: [I] (the brief gives no
   colours).
5. Plaque text: 愛宕神社 (allowed real name, W§5a) plus illegible raised bars instead of an inscription.
6. Kit names: "Tree_Broadleaf (2 variants)" is `Tree_Broadleaf_0` / `_1`; "Tree_Potted" is `Tree_Potted_0`..`_3` (variant % n).
7. Lot `lot_hiraya_reserved` (use vegetable_plot) gets no furrows, so a house can be placed later (W§9).
8. Integration fix 2026-12-08: the retaining wall faces are oriented explicitly (outer face towards the road, top up, inner face to the mound); before, the shell was inside out for this polyline direction, so Unity's back-face culling hid the road side.

## Gaps

- No normal maps of our own (only Grass004's); the wall streaks are albedo only.
- Not checked in Unity (no Editor here): import scale/axes follow WORLD.md (the re-imported FBX in the preview have identity
  transforms), cutout import settings and lightmap choices are for the unity owner.
- Foliage is not wind-animated. Seasonal colour is fixed to mid-August green.
