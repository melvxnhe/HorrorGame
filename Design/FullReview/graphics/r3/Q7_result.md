# Q7 result: the café, graphics round 3

Branch `fr/q7`, base ca9f8d26. DECISIONS FR-490 to FR-497. Pictures: `/home/user/fr_work/graphics/r3/Q7/` (`pv_*` = Blender, form only; `u_*` = Unity lab, see "Proof in Unity").

| Point | State | Cause | Change | Cost |
|---|---|---|---|---|
| R4L-1 body of the corridor's sensor lamp | done (FR-490) | `MotionLight` switched the light only; the dark `_Night` material has no emission a property block could raise | `MotionLight` swaps the material of one slot (`body`, `bodySlot`, `bodyLit`, `bodyDark`) with its light; `CafeSensorBodies` in the assembler wires it through `"fixture"` in `cafe.json`; assembler check; two rows in `GameplayTests` (café hours) | none |
| R4L-2 yard lamps glow by day | done (FR-491) | the day scene wears the evening's materials | `CafeDayLamps`: back door, meters and office window wear their dark state by day; assembler check (3 slots) | none |
| Black back yard of the closed café | done (FR-492) | P1 and P7 each left the lamp to the other | the lamp over the back door burns on at 0.26 (open 0.52, evening 0.8), body `IW_Cafe_LightBack`, bounce 2.0. The lamp table (40 of 40) is not touched, the lamp has no mirror image; Baked light: both night states keep one lightmap layout, no cost while playing. The back door is in the bake now, shut (`inBake`), or the lamp would have shone through the open doorway into the dark corridor (protected `in_corridor`) | one more bake light in the closed state |
| R4 light, unsure 1 | done (FR-497) | the switched lamps had the evening's intensity under the night's gain | closed night 0.52 / 0.81 / 0.715 instead of 0.8 / 1.25 / 1.1 | none |
| R4 light, unsure 2 (`_LAMPS`) | for the integrator | needs the merged material build | see "Integrator" | - |
| Critic 4: closed front | done (FR-493) | one sheet of 11.6 m; slats from 0.50 to 0.72 of white, 3.6 pixels high in `in_street` | three curtains of 3.80 m, four posts, each a prop with its own collider (`shutter_front_1..3`, `shutter_post_1..4`); 75 mm slats with a joint a fifth as bright; dents, dirt (corner colours), two bars that hang askew, lock plates, letter slot, closing notice, painted name | 1 000 triangles (was 68) in the closed state, 0 MB |
| Critic 4: upper floor | done (FR-494) | one tiled plane with two equal windows | `cafe_facade.py`: two downpipes, air-conditioner with bracket, duct and hose, cable bracket where the service wire ends, window rails, two vents, curtain, blind and cartons behind the panes, rain and rust runs (atlas `Bldg_WallMarks`, object `Ext_Decals`); 4 instead of 1 texel per metre of light on it | 1 350 triangles, 1 transparent draw, 0 MB |
| Critic 11: siphons, cups | done (FR-495) | 18 corners, one even emission; cups of 10 sides | glass balls with 22 to 24 sides, bright middle, brown rim (second ball seen from within), window reflection, coffee level; cups and glasses 16 to 20 sides where the player sits or works, 12 elsewhere | 6 750 triangles in the room (lamps 1 900, the rest `Small_*`, which end at 5.6 m) |
| Critic 20: paper cups | done | five stacks 28 cm apart | two stacks together, one far off, one single cup | fewer triangles |
| Critic 20: pavement before the café | done (FR-496) | red stones 28 % darker than the grey ones, rows of 1 to 2 pixels from 8 m on | `town_road.py blocks()`: difference in hue, not in brightness. Standard deviation of the luma: mip 3 20.8 -> 15.4, mip 4 18.2 -> 12.2, mip 5 15.2 -> 9.2; mean colour equal (138.6 / 120.7 / 109.7) | 0 MB |

**Shutter states.** Code knows two states (`CafeHours.Dress`: closed / open), no half one. Every part is its own object of the closed state, so any curtain can be up while others are down; posts stand only when the shop is closed (they are lifted out
when it opens). They stand in line with the mullions at x 4.05 and 7.90, the door is at 10.5 to 11.5: no post near it. A post reaches 9.5 cm out of the glass line, the pavement begins at 95 cm. From inside one sees the slats behind the glass
(`pv_closed_in_after.png`). The paper takes the place of the slats behind it, in their plane: a sheet in front of a wall came out of P7's bake with a black slab behind it.

## Not done
- Light under the bar "when somebody is inside": nobody is inside a closed café, no light belongs to it.
- Slats as geometry: they would shimmer (no anti-aliasing in the look, §10.5).
