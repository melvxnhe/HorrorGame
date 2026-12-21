# Tools/world/layout: the Iwatsuki layout (owner: layout)

Single source of truth for positions in the Iwatsuki street world (WORLD.md). Everything else (streets, buildings,
nature, unity) reads `Assets/Iwatsuki/Layout/iwatsuki_layout.json`.

## Run

```
/home/user/bpyvenv/bin/python Tools/world/layout/build_layout.py            # JSON + validation + both maps (~8 s)
/home/user/bpyvenv/bin/python Tools/world/layout/build_layout.py --no-map   # JSON + validation only
/home/user/bpyvenv/bin/python Tools/world/layout/validate_layout.py [json]  # validate an existing file
/home/user/bpyvenv/bin/python Tools/world/layout/draw_map.py [json]         # redraw the maps
```

Outputs: `Assets/Iwatsuki/Layout/iwatsuki_layout.json`, `Captures/world/map_topdown.png` (core, 2400 px),
`Captures/world/map_world.png` (whole world), `Tools/world/layout/NAMES.md` (every invented name).
The run is deterministic: every random choice uses a named sub-seed (`rng("fill:r122n")` and so on), so changing one
section does not reshuffle the others. Pinned places have fixed ids (`b_origin_garage`, `b_p2_clinic`, `b_museum_p10`...);
filler ids are `b_<frontage>_<nn>` and can change when a frontage is re-tuned.

Files: `geom.py` (numpy geometry, no shapely in the venv), `build_layout.py` (generator), `validate_layout.py`,
`draw_map.py`.

After it always run `Tools/world/cafe/cafe_layout.py` (puts the café `b_cafe_yotaka` and its props in): this script writes the layout without it.
`fill_u2.py`, `check_walkable.py` and `cafe_clearance.py` need `scipy` in the venv.

Changes after the seeded steps go into the "Full-game review" part of `build_layout.py` (`fr_names`, `fr_signs`, `fr_spawn`), so that no
other item of the town moves. A renamed shop keeps its old name in `name_was`: the sign atlas holds every old cell where it was.

## What the validator checks (exit 1 on any error)

Duplicate ids; references to missing roads / poles / lamps / buildings; overlapping building footprints; buildings on
non-building lots, on the mound, or on a road surface (polyline buffered by width/2 plus the pavement on that side);
props, poles, lamps and trees inside buildings; more than 4 overlapping Mixed lamp ranges (§10.3 step 6, 1 m grid);
spawns and walk-route points inside buildings; required spawns and points P0-P13; any string containing a denylisted real
name (W§5a: ヨロ研, にぎわい交流館, 東武/Tobu, convenience chains, car and bike makers, parking operators, 表札 ...).
Full-game review (FR-93 to FR-95): the spawn `start` stands on a pavement and off every carriageway; the stop lines of the signal junctions
lie on the half of the arriving traffic; no shop or apartment name stands on two buildings within 100 m.
It prints counts per list and per type and the W§4 frontage shares (metres of street frontage in the core).

## Labels

Every item carries `label`: **V** = seen in the brief's Street View / satellite / official source (the origin row,
P2 clinic, P3 pole sign, wall, shrine, crossing, Pref Rd 2 shops, plaza, museum, hall, bell tower, station...),
**M** = map-measured point (the brief's P-coordinates, ±10 m), **I** = inferred / filler (catalogue houses, lanes'
exact shapes, poles, most props). Filler buildings are all `I`.

## Main geometry decisions (proposed DECISIONS rows for the lead)

- **Railway bearing 47°** instead of the brief's "~40°": a line through (-6, 100) at 47° puts P4 (wall) 14.8 m and P6
  9.4 m south-east of the track centre and runs through the station P12; at 40° P4, P6 and P12 cannot all fit.
  All brief points stay as given (P5 = (0, 100), 4 m from the track).
- **P6** is the junction of the railway road with the cross road; the level crossing itself is 9.5 m NW of it on the
  track (`railway.crossing.pos`).
- **Core bounds** `[-60, -85, 398, 149]` are the bbox of `meta.core_polygon` (L-shaped walkable area). The brief's
  "280 x 200 m" cannot hold both P1 and the plaza P8 (P8 is 95 m east of P7); the walkable area itself is about that size.
- **W§3.2 empty lot**: placed on the corner on the right when looking west from P0 (the NE quadrant of the P1 crossroads,
  i.e. north-west of the origin), as the brief's text says ("On the right (north) corner"). The white pharmacy with the
  red roof-edge sign is across the crossroads on the north-west corner.
- **Route 122** is one road `r122` (P1 to P7, 9.5 m, green strip north, 1.5 m south pavement). The red-brown block paving
  in front of P2 is an extra field `paving_spans` (schema paving stays `concrete` / `redgrey`).
- Back lanes: `lane_a` is a loop with two crank bends south of Route 122 (the convenience store sits on its south side,
  behind its car park, pole sign exactly at P3); `lane_b` is the dead end with a road-closed barrier. The mound lane has a
  crank at its south-west end and meets the P6 cross road at its north-east end.
- Museum (P10) and hall (P9) are aligned with Pref Rd 2 (bearing 55 / 145). The ~68 m canopy from the plaza to the museum
  entrance is a `buildings` item of type `canopy` (exempt from the plaza-lot overlap check).
- Player-house candidate (W§9): lot `lot_hiraya_reserved` (use `vegetable_plot`) on the mound lane between
  `b_mound_boxhouse` and `b_mound_blueroof`, mound behind it. No building placed.
- Mixed lamps: 6 lamps `mixed: true` (origin, P1, mound spawn, P6, two Pref Rd 2 lanterns at the plaza); max overlap 2.
  Pole lamps `cool`, Pref Rd 2 lantern posts `warm` (W§8 recommendation).
- Spawns carry `pos` at street level plus `eye_height` 1.6; an extra spawn `crossing` looks at the level crossing.

## Review fixes 2026-12-09

- `walk_route_2` (new top-level list, cyan on the map): P7, the SE pavement of Pref Rd 2, into the forecourt P8 west of the low wall,
  past the willow, under the canopy between two post pairs, out through the bollard row, on towards the NE road works (~197 m, ~130 s).
  The validator checks both routes (inside buildings, on the mound, crossing a boundary).
- `bnd_r122_west`, `bnd_pref2_sw`, `bnd_pref2_ne`: kind `road_closed` with `works: true` (W§2.3 visibly closed): props with
  `site` r122w / pref2sw / pref2ne (Prop_RoadworksBarrier row on the line, Prop_RoadworksSign 通行止め, two cone tapers on the core side,
  a white Prop_Minivan works van beyond). The collider stays.
- 止まれ markings: centre 11.25 m from the junction (stop line at 7.5 m, 1 m clear), `width` 1.5, `length` 5.0, `stop_line_at`; one
  `Prop_SignStop` per marking on the approaching driver's left, 0.6 m before the stop line.
- Spawn `plaza`: F2(142, 30) facing 292, pitch -2 (canopy, willow, both low walls and the hall in frame, W§10).
- Names: 人形の朧屋 -> 人形のひなた堂, ヒバリパーク -> ひばり駐車場, ルミエール岩槻本町 -> シエルコート槻野; ともしびマート colours
  purple / yellow / white. Denylist gains リパーク.
- New props are added after every other prop (ids of existing props unchanged).

## Simplifications

- Flat world, straight frontages; houses are rectangles, one per lot, front edge parallel to the street. Corner houses
  are just skipped where they would touch the crossing street (gaps at junctions are slightly larger than real).
- Backdrop ring: rows of low-detail catalogue boxes on a rotated grid (zone `backdrop`), plus five backdrop roads;
  no full street network outside the core. Building `zone` = `core` when inside the core polygon and within 30 m of a
  core street, so block interiors behind the frontages are `backdrop`.
- Wires: one record per span with a cable `count` (12 on Route 122, 10 Pref Rd 2, 8 railway road, 5 lanes), diagonal
  `cross` spans over the street, and two-cable `service_drop`s from the nearest pole to every core house front.
- Props are point placements with a `kit` name; sizes live in the kit pieces. Cars use made-up makes, no badges.
- Urakoji (P13) is only a point; nothing is built there (outside the backdrop ring).
- Shop names: all invented (NAMES.md); checked against the denylist only, not against a business register.

## U1 round 2: parked-car clearance (layout v4, 2026-12-09)

`fix_car_clearance()` runs after every prop and plant exists (no rng, ids unchanged): `CAR_RELOCATE` (pr_minivan_006 off the
pinned boxhouse kei car into a coin-parking bay), `CAR_NUDGE` (minivans 007-013 0.3-0.65 m along their own axis, clear of the
house for the 4.7 m minivan and the 3.95 m hatch), then every plant (not weeds / grass) inside a car envelope + 0.3 m (pots
+0.1, trees +0.5 x crown radius) is moved out by the smallest free move. The Pref Rd 2 works vans stand 0.6 m off the kerb
(`build_roadworks`). Check: `Tools/world/upgrade/check_clearance.py` (exit 1 on any car hitting buildings, walls, poles, props,
cars, plants, a kerb or steps); close-ups: `clearance_closeups.py`. Details: `Tools/world/upgrade/layout_U1.md`.
