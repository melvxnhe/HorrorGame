# c6houses result: light on window frames, sign faces (last repairs before the last bake)

Branch `fr/c6houses`, decisions FR-654 to FR-656 (657 not used). Findings R8-1 and C6B-4, both repaired in the generators.

| Finding | Cause | Change | Proof |
|---|---|---|---|
| R8-1 light on the window frames twice (FR-654, FR-655) | `Rims.flush` laid the five faces of the frame once for every wall in line with the window; a front with two wall pictures one over the other has two | `window_rims.py`: once per window, from the wall that holds its middle. The light on the wall itself is unchanged (1812 pieces before and after) | 245 doubled faces before, 0 now, 490 triangles fewer. New row "twice" in `check_houses.py`: FAIL on the models before (245), PASS now |
| C6B-4 dark rectangle round the shop name (FR-656) | text field 6 mm before the board: two pieces of the light map | `buildings.py`: `board_face()` lays board, text, board beside each other in one plane; the stripes of the store too. **All signs of the houses were built this way** (one function, `text_board`), so all are repaired: 26 of 34 signs had their text on a separate piece | `IwLightmapUv.cs` itself, compiled outside Unity, run on the old and the new models: signs in more than one piece of the light map 26 before, 0 now. New row "signs" in `check_houses.py`: FAIL before, PASS now |

**Other parts that hang on a window.** Searched every face of all houses for a second one in the same place: apart from the light on the frames, no double in the houses near the player. Sills, frames, laundry, air conditioners and the glow under the window are built once. In the backdrop 36 small white faces of the roof parts (0.04 m2, same material) are double; they cannot flicker or add light, left alone. Where two windows stand close together the strip between them has light from both: two lights, right as it is.

**Before and after.** 988 908 -> 988 512 triangles (-490 window light, +94 signs), 374 objects, the same names in the same files. `Tools/world/materials/buildings.json` comes out byte for byte the same: no new material, no new texture, no new draw.

**Seen.** Blender pictures before and after: the store front (view `li_store`) and a lit ground floor window of the mound lane (43.0, 87.6). Name and stripes stand where they stood; the frame of the window is darker, the rest is the same. Not seen in Unity, and the sign repair is not baked: the proof is the layout of the light map, not a picture.

**Side effect.** The lamps before the lit signs take their strength from the mean of the sign's picture, and the hidden part of the board no longer counts: 0.988 to 1.000 of before (worked out with the formula of `EmissionOf`). Not visible.

## What the integrator runs, in this order
1. Merge `fr/c6houses`. `DECISIONS.md`: keep the rows of both sides. The branch holds no FBX.
2. If the layout changes in this round: layout first (`build_layout.py`, `cafe_layout.py`), because the houses read it.
3. `/home/user/bpyvenv/bin/python Tools/world/blender/buildings.py --no-tex` (20 s). Writes the 13 `Bldg_*.fbx`.
4. `/home/user/bpyvenv/bin/python Tools/world/blender/check_houses.py` (10 s; after the street wires are built, it reads them). All five rows PASS.
5. Unity: `Iwatsuki.EditorTools.IwImportRules.ReimportChunksBatch` (new light map layout of the houses; no version step. A changed FBX is imported at the next start of Unity anyway, the batch only makes sure). Materials need no run for this branch.
6. `Iwatsuki.EditorTools.IwWorldBuilder.BuildAllBatch`, then assembly and the full bake as planned. **The bake must come after step 3**: signs moved on the light pages of the houses, a bake from before does not fit them.

## What to look at after the full bake
- `li_store`, night and evening: the band left and right of the name as bright as the field behind it.
- One sign with a board at the roof edge: `b_west_pharmacy3`.
- `st_junction`, `gr_junipers`, mound lane: no bright frame round a lit window.
