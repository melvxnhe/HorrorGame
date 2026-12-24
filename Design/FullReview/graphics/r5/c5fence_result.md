# c5fence: board fence, drinks machine, pale strip, black wedge (FR-612 to FR-616)

| Finding | Cause | Change | Proof |
|---|---|---|---|
| C5B-1 = C5C-1 = C5D-1: the board fence is black | **Not lost light.** The fence is lit like every wall that faces that way; its boards were near-black brown (mean 87/80/71) | Silver-grey weathered cedar, 145/141/131 (`streets_textures.py`, picture committed) | Game camera, 960 x 540, light data of the last full bake: st_curve 5.6/4.5/3.6 -> 8.5/7.0/6.0 of 255 (road and pavement the same, 19.33 both times), gr_rail_verge 6.7/6.2/5.0 -> 8.5/8.1/6.9. **Still under the 12 you wished for** |
| C5C-2: pale back of the drinks machine | The back had the white paint of the front | Bare grey sheet from the machine's own picture (`streets_vending.py`) | gr_willow, back 71/72/63 -> 9/8/7. The side wall stays white (113/116/100), as on real machines: from this place half of the pale box is still there |
| C5A-4: pale strip in walk_017 | Light leaks between two charts: on garage b_u2_j_035 a lit chart lies 1.3 texels above the tip of the dark gable's chart, and the row between them holds 79 to 221 thousandths beside 7 in the wall | Gap 2.5 texels from the density of each file, before a fixed 0.5 m = 0.75 to 1.5 texels (`IwLightmapUv.GapFor`, `NearDensity`) | New test `Tools/unity/tests/lightmap_uv`: 7 of 7 pass, on the old source 7 of 7 fail. **Not seen in a picture: it needs the full bake** |
| C5A-2: black wedge in walk_022 | The strip that closes a crack 0.2 m wide lies mostly under its neighbours; its light texel holds 0.0 | Washed-in soil over such cracks within 12 m of a route, two pieces per stretch (`streets_edges.slits`) | Measured with the holes of the picture: 90 % of the wedge is covered (before 0), 69 % of all such cracks (before 5 %). **Not seen in a picture in this form.** A first version with one piece of grass, moss or gravel was in a Unity picture, and the wedge was still there: gravel is half holes. Old light maps do not fit the new pieces, so only the bake shows their brightness |
| Found on the way: the light lab damages the real scene | `MakeLab` cut the copy down while it still held the light data of the real scene, and Unity wrote the rest into `Iwatsuki_Evening/LightingData.asset`. Pictures after that have no light maps, and nothing says so | It lets go of the light data first (`IwWorldLab.cs`, two lines; not my file) | After my first lab the file differed from the base; with the change it has the same checksum as the base |

## The fence: what was checked

- Second UV set: front and back have charts of their own, 2.98 texels per metre, 3.5 texels high, 1.5 texels apart; no overlap, no mirroring, no place shared with others. Our own unwrapping is not the cause.
- Full bake at st_curve, thousandths, foot / middle / top: road side 1.9 / 2.9 / 3.8, track side 6 to 9. Others facing like the road side: chain link 1.8, house panels 2.6, retaining wall 0.9, backdrop 3 to 5.
- **The twin-face guess is disproved.** Two quick lab bakes, as it is and with front and back 2 cm apart: middle of the boards 2.68/2.33/2.33 and 2.70/2.36/2.34.
- Two-sided sheets in one plane, whole town: 2,395 m2 (aluminium bars 654, chain link 576, this fence 273, house parts 207, pierced block 187, others less). None needs a repair for this reason.
- **Open: why round 1 showed 18 to 22.** With plain ambient light, no light map and no probes, the old boards give 13.6/12.8/11.0, so round 1 was brighter than an open sky makes them. A fence without its light map in the older rounds is a guess, not proven.
- 12 of 255 would take boards about 1.7 times as pale again, near white paint, which looks wrong by day. A lamp near the curve is the other way; the lamps are c5lamps' field.

## Cost

- Fence, machines: no triangles, draws or texture memory more (all seven machine files have the same triangles, submeshes and materials as before).
- Light map gap: houses 400k -> 552k texels, walls 114k -> 136k, about +190k in all (offline layout; walls were counted at 0.7 m, it is 0.83 m now, so a little more). Perhaps one more page of 512 (about 1 MB, estimate).
- Cracks: `Streets_Edges` 28,856 -> 45,496 triangles over the whole town, at most +3,500 in one 60 m cell (c09_11, c10_11, round walk_022); objects, material and texture the same. Not compared with the triangles per view. The 31 % left open are corners and places refused by the rules for kerbs and paint.
- Walk mean: the fence adds +0.08 to the mean of st_curve and +0.15 to that of gr_rail_verge. The walk itself was not measured.

## For the integrator, in this order

1. Merge. `streets_edges.py` belongs to c5plants, who works in it too: mine is the function `slits()` before `drape()` and one call after `plaza_front(...)` in `build()`. `ground_uv2.py` is untouched by me.
2. Meshes: `streets_kit.py` for the drinks machines (seven `Prop_VendingMachine*.fbx`), then `streets_edges.py` last, then `streets_edges.py --check` (on my file: 0.00 m2, 0 places). Textures: nothing to run, the board picture is committed.
3. Unity: `IwImportRules.Version` is 2, so the first start imports all Iwatsuki models again. **From then on the old light maps no longer fit the houses and walls**: take pictures only after the bake.
4. Full bake of all scenes.

Look at after the bake: st_curve and gr_rail_verge (fence), walk_017 (strip gone), walk_022 (the wedge at about 72 % of the width, 62 % of the height; the second dark slot below it, at 76 / 69 %, is a steel drain grate and right), gr_willow, the shop fronts of Route 122 (b_r122s_03 had the most leaked light, 26 m2), the number of light map pages, the mean of both evening walks.

**Warning for everybody who used the light lab before this change**: compare `Iwatsuki_Evening/LightingData.asset` of that tree with the base before believing its evening pictures. My lab reported "not clean" with 5 FAIL lines; I read only part of them, those were door lamps outside the lab area.

Files of others touched: `IwWorldLab.cs` (two lines), `streets_edges.py` (one function, one call), `IwImportRules.cs` (the version number), `verify_all.sh` (a comment).
