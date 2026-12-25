# Plants: atlas tool and leaf library

State 2026-12-25. Python only (`/home/user/bpyvenv/bin/python`), no GPU. The pictures were judged in the tool's own preview (the maths of `IwFoliage.shader`), **not in Unity**.

| File | What it is |
|---|---|
| `Tools/world/plants/atlas.py` | scene of meshes -> cell of `Plant_<Set>_Color.png` / `_Surf.png`, cells JSON for the mesh generators, contact sheet with turning light, `check` |
| `Tools/world/plants/leaves.py` | 45 species, blades, twigs, clumps, tufts, rosettes, wall patches, strips, scanned leaves and plants, `tone` |
| `Tools/world/plants/flowers.py` | petals, marigold, ray flowers, morning glory, hibiscus, salvia, crape myrtle, ears and culms, needles, juniper, fronds, litter |
| `Tools/world/plants/atlas_demo.py` | sixteen worked examples in one 2048 set, output outside the repo (`/home/user/pw/work/atlas/demo`) |
| `Tools/world/plants/src/` | 28 scanned leaf sets (ambientCG) and 14 scanned plants (Poly Haven), all CC0, 38 MB, LFS; made by `make_src.py`; sources in `CREDITS_PLANTS.md` |

How to use them: head comments of the three modules, then `atlas_demo.py`.

## Checked

- Demo set 2048 x 2048, 16 cells: 44 s with an empty leaf cache, 39 s with a full one, on the shared machine.
- Same seeds, same bytes (two runs compared). `Atlas(update=True)` leaves the other cells as they are. `mean=` hits the target. `Cell.card()` gives points, UVs and quads.
- Alpha test 0.5: coverage of every cell but the thinnest stays within 0.03 over six mip levels without "preserve coverage" (foxtail tuft 0.15 -> 0.12, ear 0.26 -> 0.23).
- Compared at full size with photographs (iNaturalist, only looked at): zelkova, camphor, dokudami, marigold, foxtail and mugwort were changed after them; kudzu only looked at beside one.

## Decisions

- Light through: what lies behind the front leaf is blurred by about 1 mm, or stems behind leaves look like an X-ray picture.
- Scans are toned to the August colour of the species they stand for; `mean=None` gives the raw, spring green scan.
- The cache key carries `VERSION` in `leaves.py`: raise it when the leaf painter changes. Sets made before version 2 look different when they are made again.

## Weak points

- Coverage under the 45 % of the brief: whole grass tufts (15 %), ferns (21 %), single sprays (37-41 %). Grass should be geometry with `blade_strip` plus ear cells; sprays want trimmed cards (`Cell.card`).
- Only eight or so of the 45 species were held against photographs. The others are plausible leaves with the right proportions, not checked portraits.
- Flowers seen very close: petals of cosmos and vinca are a little stiff, the marigold's outer florets hang apart from the side.
- `pinnate` is cut once; nandina, chinaberry and the like need `pinnate` of `pinnate`.
- Leaf meshes in a cell cast no shadow on each other in the picture; only the mild sky occlusion (30 %) is in the colour, as the brief asks.
