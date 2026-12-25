# The competition and the craft: what "best Japanese buildings in a game" means and how it is made

Research for thread A, 25 December 2026. For builders (sections 2, 3, 4) and disprovers (sections 1, 5).

**How to read it.** `[seen]` = I looked at the picture myself at full size. `[text]` = an article or talk says so. `[measured]` = computed here. `[own]` = my proposal, no source.
Reference pictures: `/home/user/bq/ref/games/<folder>/NN.jpg` (looking only, never into the repository, never as a texture). Our pictures: `Captures/world/unity/Iwatsuki_<Day|Evening|Night>/<set>/`,
written short as `Day/st_junction`. The two round-0 sceptic lists (`rounds/r0_sceptic_*.md`) were written independently of this file; where they measured something I use, it says so.

**What I could not check.** Only store and press stills, no video. Very few on-foot pictures of the suburbs of Forza Horizon 6 and of the residential lanes of Ghostwire exist in what I found. Gran Turismo's city tracks and
Persona were judged from texts only. The Fatal Frame II remake shows almost no exteriors in its store pictures. So "nobody does X better" can only mean "in what I saw".

---

## 0. The short version

1. **The best released horror street is Silent Hill f** (every front different, real sheet edges and rafters in the silhouette). **The densest real-looking town is the Like a Dragon series** (signs), **the widest is Forza Horizon 6**, the best
   craft per metre is not a game at all: the photo-matched alley of Colobito and the townscape of Mesh Monde.
2. **No released game I saw shows an ordinary residential lane of a small Japanese town at walking speed, in daylight, at the level of a photo.** Silent Hill f hides in fog and is a 1960s mountain town; Like a Dragon and Ghostwire are big-city entertainment and
   office districts; Forza is seen from a car. That is the gap in which these buildings can be the best.
3. All of them are weak at the same four things: **windows** (black, white or teal panes; the same room twice), **repeats** (same shutter, same lit pane), **clean smooth walls**, **empty roofs**. Beat them there first.
4. Our worst three today: the same render house again and again (44 % of the bigger buildings wear one mortar look), large blank side walls, windows that are flat cards by day and equal yellow stamps at night.
5. The filter removes fine texture and rewards **silhouette, shadow lines of 2 px and more, differences in brightness (not in hue), and big soft stains**. Money spent on detail finer than 2 mm at 2 m or 9 mm at 8 m is lost.

---

## 1. The competition

### 1.1 Released games

| Game (release) | What its buildings do better than ours `[seen]` | Where it is weak: attack here `[seen]` |
|---|---|---|
| **Silent Hill f** (24 Sep 2025) `silenthillf/01,04,05` | No two fronts alike. Vertical-batten boards, a sign leaning on a pent roof, tile ends and rafter ends in the outline. Corrugated sheets are single patched sheets, each with its own rust, with a **real scalloped lower edge**. Boards sag and gap. Extensions are stacked on extensions; upper floors overhang the path; pipes cross it. | Glass is black, no rooms. Fog and dark hide everything past about 40 m. One brown-grey tone for the town. |
| **Like a Dragon: Yakuza Kiwami 3** (11 Feb 2026) `kiwami3/02`, **Lost Judgment** `lostjudgment/03`, Judgment | Sign density with steel frames behind the roof signs; dirt line on awning folds; rust runs from single bolts; stacks of AC units with their pipes. | Facades between the signs are smooth and clean. Upper windows are opaque pictures. Textures near the camera are soft. |
| **Ghostwire: Tokyo** (2022) `ghostwire/07,09,11,13,14` | Streaked concrete with conduits, junction boxes, parapet drips; tile fronts; alleys with pent roofs; very dense signs; a city without visible holes to the horizon. | Same blank teal pane in every opening, no curtains. Regular strip windows. Roofs are empty boxes. |
| **Forza Horizon 6** (18 May 2026) `fh6/01,06` | Gas meters with conduits, mixed tile fronts, awning folds, scaffolding in the street, storehouse walls under tile roofs. | Built for a car: streets too wide and empty `[text: The Drive, Notebookcheck, GamingBolt]`. Detail thins out above the ground floor. |
| **Hollow Cocoon** (Dec 2023) `hollowcocoon/00` | A shop house with hopper and swan-neck downpipe, a gutter that sags, shutter boxes, streaked block wall. | Windows are white paper; a heavy colour grade covers the materials. |
| **The Exit 8** `exit8/` | One corridor of tiles that is perfect: relief, gloss, baked light, real posters. | One corridor. It shows that a small thing finished to the end beats a big thing at 80 %. |
| **Chilla's Art** `bathhouse/00`, `closingshift/02`, `nightwayhome/` | A lit lattice pane with a **brightness gradient** and its light on the road; mansion tiles with relief and proper corner tiles. | Rows of the same lit office window; blank blocks in fog. |
| **Fears to Fathom: Scratch Creek** (10 Jun 2026) `ftf_scratch/00` | Simple geometry and plain siding, but raking sun, a tree's shadow on the wall and a warm room inside. Light does the work. | Little detail, not Japan. |
| **OKUGAFUCHI Shopping Arcade** (7 Aug 2026) `okugafuchi/04` | A layered arcade, a peeled sign. | The same shutter and red box repeated. |
| **At Night: The Student** (19 Mar 2026) `atnightstudent/00,06` | Awning, bay windows, brick tile. | One texture over the whole wall; fog. |
| **Midnight Yakiniku** (26 Nov 2026) `yakiniku/01` | A real room behind the glass. | Brick wraps wrongly round the corner, relief too strong. |
| **Neverness to Everness** (7 Jul 2026) `nte/09` | Perforated block walls, gutters on all houses. | Stylised, wide road, sheet-like siding, black panes. |
| **JDM: Japanese Drift Master** `jdm/07` | - | White blank boxes, roofs without gutter or soffit: the typical "Japan guessed from outside". |
| **Japan Stigmatized Property 3** (6 Aug 2026) `stigma3/00` | Uses a **real photo** of a house: two sidings on one house, two balconies with a grille insert, shutter boxes, rust runs under the balcony. The bar for "real". | A photo, not a model. |
| Kyoto Anomaly `kyotoanomaly/07`, Kinki Spiritual Affairs Bureau `kinki/07` | Townhouse lattices; strong night silhouettes. | All windows dark; only outlines. |
| Fatal Frame II remake (Mar 2026) `ff2remake/` | Timber gate in lantern light. | Hardly any exterior shown, very dark. |
| Shenmue III `shenmue3/`, Stray `stray/` | Shops you can look into; layered alleys. | Set in China and in an invented city: craft only, no example for proportions. |

Also looked at, nothing to learn for buildings: Tokyo Xtreme Racer (24 Sep 2025), Promise Mascot Agency (Apr 2025), Shadow Corridor 2, Dread Flats, Dread Neighbor (7 May 2026), Den-Den Tokyo Horror (12 Oct 2026), about 35 smaller indie games (contact sheets).

### 1.2 Announced, not yet out (the bar for next year)
- **Stranger Than Heaven** (14 Jan 2027) `stranger/06` `[seen]`: rain streaks start under each cornice and sill, curtains can be told apart, parapets have a metal cap.
- **Gang of Dragon** `gangofdragon/00` `[seen]`: near-photo sign street. **ANANTA** (14 Jan 2027), **Persona 4 Revival** (17 Feb 2027, a small town, stylised), **Shenmue III Enhanced** (no date), **Lost Cat Showa Town** (demo, `lostcatshowa/00` `[seen]`: asset-pack modules, stretched wood, the same house five times), **Street-Spec** `streetspec/02` `[seen]` (good balconies, blank render).

### 1.3 Not games, but better than all games above
- **Colobito, alley scene** (2025) `web/colobito.jpg` `[seen]`: the clay view shows that pipes, stacked shutters, tile roofs and AC racks are all geometry. Ghost marks and cut boards on render, stones at the plinth. Best single alley I found. (80.lv article "ultra-realistic Japanese alley")
- **Mesh Monde, townscape** `web/mesh_*header.jpg` `[seen]`: real tile waves at the eave, lattices, plain overcast light: it looks like a photo because nothing is dramatic.
- **Etchu-Daimon station** `web/etchu1.jpg` `[seen]`: each painted plank has its own tone and peels at its joints.

### 1.4 What the makers and reviewers say `[text]`
- Ghostwire: built from walks and photos, no public 3D data, objects placed by hand (Automaton 2023). A "building actor" = floor shape + wall parts + roof objects + ground-floor tenant, combined by rule, so the same actor looks different elsewhere; landmarks by hand (4Gamer, GAME Watch 2022).
- Ghostwire, praise in a review: weathered walls, small signs you can read, old house beside alley beside new block (Automaton 2022). Game Informer: "different mixed pieces" stuck together, e.g. an upstairs door blocked by an AC fan.
- Like a Dragon: signs are the most laborious part, and there is deliberately **no common sign style**; every street lamp of the district was measured in lux (Automaton 2024). Reference photos are taken with a person in them for scale.
- Silent Hill f: alleys after a real town, stairs with their pipes and stone copied closely (Epic, Game*Spark); a film studio's knowledge of the period (Famitsu).
- Forza Horizon 6: praised by Japanese players for retaining walls and chamfered corner shops more than for Tokyo (Automaton 2026); criticised for width and emptiness.
- **What reviewers notice is the same everywhere: old next to new, odd pieces added later, small readable text, weathering. What they complain about: width, emptiness, repeats.**

---

## 2. How such buildings are made

### 2.1 Making many fronts from few parts
| Technique | Source | Use here |
|---|---|---|
| Building = base shape + material + wall parts + roof parts + tenant, picked by rule **and by the neighbours** | Ghostwire talk `[text]` | Already our principle. Missing is the neighbour rule: next door and opposite never the same wall look, roof form, window set or balcony. `[own]` |
| 80 % by rule, 20 % by hand | 1,000 Japanese rooms, CGWORLD `[text]` | A list of 25 to 30 "hero" fronts on the walking route with hand-written overrides per house; everything else by rule. `[own]` |
| "Find the differences" between photo and render, until none is left | Ankara street, 80.lv `[text]` | Same framing, same size, one list per round. |
| A real street does not follow a grid | Ankara street `[text]` | Vary floor heights by 0 to 0.3 m, sill heights by 0 to 0.25 m, plinth 0.25 to 0.6 m, fronts by 0 to 0.6 m inside the plot. `[own]` |
| Photo-matched camera before modelling | Etchu-Daimon `[text]` | The house lab can render a house with the lens and place of a reference photo. |
| Irregularity as **events**, not as noise | what makes Silent Hill f and Colobito strong `[seen]` | Each house gets 3 to 6 events of its own: added room with other siding, one patched sheet, one replaced window, a boarded shutter box, a filled hole, ghost mark of a removed sign or awning, a cut-off pipe, a newer AC. `[own]` |

### 2.2 Textures, trims, decals
- **Texel density.** Published values: 512 px/m (trim-sheet article), 1024 px/m (Ankara; Japanese street 80.lv) `[text]`. Our screen shows 935/d px per metre (d in m): 468 at 2 m, 234 at 4 m, 117 at 8 m `[measured]`.
  So **512 px/m is enough from 1.8 m**, 1024 only for doors, name plates, notices, shop counters. Our render, panel and concrete walls have **256: soft at every distance below 3.7 m**, and people walk past walls at 1 to 2 m.
  Far fronts have 64 to 88 px/m: enough beyond 11 to 15 m, but there they have no relief.
- **Cheapest way to 512+ on render** `[own]`: keep the 4 m tile, add one shared detail albedo and normal (1 m tile, 1024 px, about 3 MB for the pair) in the wall variant of `IW/Town`. That shader is shared, so ask thread C. Without a shader change: three 2048 sets for render and concrete, about +18 MB of the 45.
- **One trim sheet instead of flat colours.** 75 % of the core triangles wear a 64x64 picture of plain colour cells (measured in `r0_sceptic_craft.md`): no frame, gutter, pipe or casing has a texture. One 2048 trim sheet (strips for sash, gutter, pipe, flashing, fascia, casing louvres, rail, rust, plus albedo, normal, mask: about 16 MB)
  costs **no extra draw call** and lifts every part at once. This is the biggest gain per megabyte in this file. `[own]`, after the Sunset Overdrive method (GDC, Polycount `[text]`): every strip carries a painted 45 degree bevel in its normal map, so that a hard 90 degree edge looks rounded; strips need padding for all mips.
- **Joints belong to the generator, not to the picture.** Boards start at a corner and end at a corner trim; brick and tile need real corner pieces (`yakiniku/01` shows how wrong it looks without `[seen]`).
- **Stains have a cause.** Streaks start under a sill, a bolt, a cap joint, a vent, a balcony slab (`stranger/06`, `lostjudgment/03`, `stigma3/00` `[seen]`), 0.3 to 2 m long, 2 to 8 cm wide, never evenly spaced. Published method: vertex colours for dirt and cracks, three groups of decals (Japanese street, Suburbs, San Xia street `[text]`).
  For us: vertex colour on a wall grid of 0.5 m or a low mask (32 to 64 px/m), written by the generator, which knows every sill and pipe. Decals only for the few special marks. Never the same mark twice in one view: the round brown blob of `st_lane_corner` reads as a stamp.
- **Large scale matters most.** After the filter a wall lives from 1 to 4 m tone changes: base 5 to 10 % darker and warmer, below the eave cleaner, north and shaded sides greener. `[own]`
- **Single pieces differ.** Each plank, sheet, panel or replaced tile ±5 to 8 % in brightness (Etchu-Daimon `[seen]`), one in fifteen clearly different. By vertex colour: no texture, no draw call. `[own]`

### 2.3 Edges, bevels, normals
- A bevel must cover at least 1 px to show: 2 mm at 2 m, 9 mm at 8 m, 16 mm at 15 m `[measured]`. A bright edge survives the filter as a vertical line only from about 2 px (48 % kept) `[measured]`.
- **Values** `[own]`: wall corner on render 12 to 20 mm; rounded concrete, kerbs, parapet caps 20 to 30 mm; sills, sign frames, step edges 5 to 8 mm; everything finer in the trim sheet's normal map. One segment is enough.
- **Weighted normals on every bevelled part** (big faces stay flat, the bevel carries the whole curve). Today there are none, so the bevels shade as three facets. bpy: the Weighted Normal modifier, then export custom normals.
- Small mesh bevels at distance only flicker (trim-sheet article `[text]`): drop them in the far version.
- Lap siding, tile rolls, board edges: where the eye meets the **end** of a profile (corner, eave, lower edge), model the notch, because a normal map leaves the outline straight (Suburbs article `[text]`; scalloped edges in `silenthillf/05` `[seen]`).

### 2.4 Windows
- Best published build (Forza Horizon 4 `[text]`): three layers: (1) frame and glass, with a small tilt that differs from pane to pane and a strong mirror at shallow angles; (2) curtains and blinds that let light through at night; (3) a room by parallax, atlas of up to 8 rooms per style, two depths (room, shallow shop display), dark floor. In the distance one flat picture.
- Known mistake even in Ghostwire and Spider-Man 2 `[text]`: a corner room shows the same room through both windows. Give rooms an id per real room, not per pane.
- **Values for us** `[own]`: reveal 60 to 100 mm, sash face 35 to 50 mm (4 px at 8 m), two sliding panes in **two planes 30 mm apart**, insect screen on one half only, curtain plane 80 to 150 mm behind the glass, room 1.8 to 3.6 m deep.
  Pane tilt ±0.3 to 0.8 degrees, so that neighbouring panes mirror different sky. By day the glass must be the **darkest and the brightest** thing on the front: dark room, bright sky strip.
- **Variety** `[own]`: open 10 to 90 %, two layers (lace and heavy), one half drawn, blind crooked, paper screen, things on the sill, one pane taped or frosted; per house one curtain taste, not one per window. No picture twice within one view.
- **Light at night** `[seen]` `bathhouse/00`: gradient from the lamp height downwards (top brighter, about 1.5 to 2 times the bottom), colour differs by house (2700 to 5000 K), light on sill, reveal, soffit and ground. Lit houses: 1 to 3 rooms that belong together (living room, stairs, bath), not random panes.
  The baked light on walls has only 2.5 texels per metre (`r0_sceptic_craft.md`), so the bake cannot draw light on a reveal or sill: give these faces a glow by vertex colour or a strip of the window atlas.

### 2.5 Roofs
From the eye of a walker (1.56 m) `[measured]`, pitch 5/10, eave 5.5 m: the tile plane is **not visible from 4 m**, a course is 0.1 px high at 8 m, 2.5 px at 12 m, 2.9 px at 15 to 20 m, 2.4 px at 30 m, 1.6 px at 50 m.
**So horizontal tile courses on upper roofs are always in the flicker band and can never be read**, whereas the vertical rolls (265 mm) are 28 px at 8 m, 16 at 15 m, 8 at 30 m. Pent roofs over the ground floor (eave 2.8 m, 3/10) show courses of 3.7 px at 8 m.
- Build: rolls in the normal map at real strength (a real roll has 30 degrees and more, ours about 5: `r0_sceptic_craft.md`), **no light painted into the tile picture**, courses only as faint tone (contrast below 5 %), faded by the mips.
- Geometry only where it is outline: the **first row at the eave** (each end tile as a curve of 5 to 6 segments, about 12 to 16 triangles per tile; an 8 m eave has 30 tiles = about 450 triangles), the verge row, the ridge (3 to 5 stacked courses, 0.2 to 0.35 m high) with end tile.
- Under it: fascia, **gutter as a half round with brackets every 0.6 m**, hopper, downpipe with elbows and clips, soffit with joints and vents. The walker sees this from below all day.
- Ghostwire's empty roofs are weak `[seen]`: aerial, solar heater, snow stops, cables down the wall, tank or rail on flat roofs, each differing by house.

### 2.6 Far versions and cost
Published distances: Assassin's Creed II swaps from 40 to 50 m; AC Shadows tiers 0-96, 96-128, 128-384 m, then flat cards `[text]`. **No source gave triangles per house.** The table is `[own]`, from the size on screen (a front of 8 x 7 m, 1080 rows, 60 degrees) and about 30 px per visible triangle.

| Distance | Front on screen `[measured]` | Triangles per house | What it holds |
|---|---|---|---|
| 0-15 m | 499 x 436 px at 15 m | 8-14 k (today: median 5.8 k by my count of 155 houses, maximum 16.8 k) | everything |
| 15-35 m | 214 x 187 px at 35 m | 3-5 k | no `_detail`, no brackets, clips, bevels; railings still bars up to 15 m, then a plane |
| 35-80 m | 94 x 82 px at 80 m | 0.8-1.5 k | walls, reveals, roof with gutter and ridge, balcony slabs, AC boxes |
| 80-300 m | 37 x 33 px at 200 m | 80-300 | one mesh and one material per block, **own window layout per house** |

- Today no house has a far version: `IwWorldBuilder.Far.cs` has rules only for the mound trees and shop rooms. A rule for the `_detail` objects at 35 to 45 m pays for the richer near houses, inside the +8 % limit.
- Ghostwire `[text]`: smallest unit is the block, merged to **one mesh with one material** (albedo and glow, 2048x1024); a building may never vanish at any distance. At night glow alone makes a far town "look like a power cut": **far walls are lit again from below as if by street lamps.** We can bake that into the far picture (a warm gradient over the lowest 3 to 4 m).
- Draw calls: a building uses 13 materials (median, maximum 25) `[measured]`. The trim sheet and one atlas for doors, vents and meters should bring that to 7 to 9, which leaves room for a second wall material on each house. `[own]`

---

## 3. What the filter does to a building

Measured with the reference renderer (`Tools/ftf_reference.py`, state WalkingLit) on synthetic stripes of contrast 0.10 on 0.35, 1920x1080, drift 0.37 px per frame. Point samples, **no mip filtering**, so textures do better than the "no AA" column and geometry behaves like it. Grain on a flat tone: standard deviation 1.7 of 255.

**Judge only at 1920x1080.** The smear is fixed in pixels (§10.7), so a 960x540 picture has twice the smear and half the detail of the game, a 640x360 one three times and a third. The views and spawns are 960x540.
**The captures have no edge smoothing at all** (`IwWorldCapture.cs` line 112: `antiAliasing = 1`), the game sets 2x MSAA (`QualitySettings`, look camera `allowMSAA`). So pictures overstate the flicker of thin geometry. Not proven in a running player; ask for one capture with `antiAliasing = 2` before spending work on rails.

### 3.1 Size on screen
| | 2 m | 4 m | 8 m | 15 m | 30 m | 50 m |
|---|---|---|---|---|---|---|
| 1 px is | 2.1 mm | 4.3 mm | 8.6 mm | 16 mm | 32 mm | 54 mm |
| 4 px (a vertical line that is still 83 % there) | 9 mm | 17 mm | 34 mm | 64 mm | 128 mm | 214 mm |
| 30 px (a colour of its own can be read) | 65 mm | 130 mm | 260 mm | 480 mm | 1 m | 1.6 m |

### 3.2 What survives
| Detail | Contrast kept | Flicker against grain: no AA / 2x MSAA |
|---|---|---|
| Horizontal courses, period 2 / 3 / 4 px | 0 / 35 / 50 % | 5.1 / 3.6 / 2.1 against 0.3 / 2.1 / 1.1, slow moiré waves up to 64 times the grain |
| 6 / 8 / 12 / 16 px | 68 / 78 / 88 / 91 % | 2.5 / 2.0 / 1.65 / 1.4 against 1.0 / 1.0 / 0.8 / 0.7 |
| Vertical grooves, period 3 / 4 / 8 / 10 px | 12 / 27 / 26 / 37 % | 3.0 / 2.2 / - / 1.3 against 1.7 / 1.1 / - / 0.5 |
| 12 / 16 / 24 px | 55 / 82 / 97 % | 1.0 or less |
| One horizontal line 0.5 / 1 / 2 / 3 px | 27 / 52 / 87+ / 100 % | below 1 px it breaks into dashes (88 % variation along the line without AA, 11 % with 2x at 0.5 px) |
| One vertical line 0.5 / 1 / 2 / 3 / 4 / 6 px | 15 / 31 / 48 / 67 / 83 / 100 % | below 1 px it breaks up as well |
| Vertical edge | moves 3 px right, soft over 4 px, with a ghost line of 18 % at +9 px | - |
| Colour edge | half there at +15 px, 90 % at +31 px | - |

### 3.3 Where our patterns die
Distance up to which a pattern has 16 px (clean), 8 px (last good) and 4 px (must be gone):

| Pattern | 16 px | 8 px | 4 px |
|---|---|---|---|
| Siding board 455 mm | 27 m | 53 m | 106 m |
| Tile course 235 mm, seen straight on | 14 m | 27 m | 55 m |
| Lap siding, slate course 180 mm | 10.5 m | 21 m | 42 m |
| Balcony bars 110 mm (vertical) | 6.4 m | 12.9 m | 25.7 m |
| Shutter slats 85 mm | 5 m | 9.9 m | 19.9 m |
| Corrugated sheet 76 mm | 4.4 m | 8.9 m | 17.8 m |
| Brick tile 70 mm | 4.1 m | 8.2 m | 16.4 m |
| Window grille 45 mm | 2.6 m | 5.3 m | 10.5 m |
| Ribbed metal 32 mm | 1.9 m | 3.7 m | 7.5 m |

### 3.4 Rules
1. **Flicker band: 1.5 to 6 px.** Horizontal patterns need 8 px or more, vertical ones 12 to 16 px. Between 8 and 4 px fade them to their mean tone (mips with a contrast fade, normal strength to 0), never let them end by aliasing.
2. **Nothing thinner than 1 px as geometry.** Rails, grilles, wires on walls: swap to a plane with averaged alpha where a bar falls under 1.5 px (a 15 mm bar at about 9 m, a 22 mm bar at about 14 m).
3. **Horizontal shadow lines are the strongest tool:** eave, sill, slab, pent roof, siding joint. They stay sharp. 2 px or more: 17 mm at 8 m, 64 mm at 30 m. Vertical lines need double.
4. **Differences in brightness, not in hue,** for everything under 30 px: vents, pipes, meters, stains.
5. **2 m:** grain of render (2 to 5 mm), cracks from 2 mm, screws no. **8 m:** frames, vents, pipes from 34 mm, streaks from 30 mm, single tiles no. **30 m:** outline, eave shadow, balcony slabs, dark or bright panes, tone of the house; nothing below 6 cm.
6. **Left edges of dark things stay crisp, right edges smear.** A thin pipe beside a corner disappears: 0.15 m distance at 8 m, or put it on the other side.
7. The grain (cells of 4.5 px) hides a flat wall up to a point, but a tone step of 5 of 255 along a straight line is still visible (point 6 of the gap list).

---

## 4. The gap list: ours against the best

Ranked by how much a walking player notices. `*` = picture of 20 December, older than the last fixes: check again. "Better" names a picture above. Families from PLAN.md.

| # | Gap and where to see it | Better | What closes it |
|---|---|---|---|
| 1 | **The same house again.** Left row of `Day/st_lane_corner`: same cream render, balcony, eave line down the lane. Mortar beige and grey are the main wall of 72 of 163 bigger buildings (44 %) `[measured]`. F1, F2 | `silenthillf/01`, `stigma3/00` (two sidings on one house) | Neighbour rule (2.1); two wall looks on 60 % of the houses (split at the storey, on a bay, on the added room); at most 20 % per look; 8 more render tones apart in **brightness** |
| 2 | **Plain boxes.** `Day*/sc_port_a`, `Day/gr_lane_lot`, `Day/spawn_mound`: one block, one roof, front and back in one plane. F1 | `silenthillf/04`, `hollowcocoon/00` | Set-back upper floor, lower roof over the ground floor, bay, porch, lean-to: at least two steps of 0.45 m or more in each outline |
| 3 | **Windows by day are flat grey cards.** `Day/st_junction` (as bright as the wall), `Day/st_start`, `Day/st_backdrop_row`. F4 | `yakiniku/01`, `stranger/06`; build: Forza Horizon 4 `[text]` | Three layers with real depth, pane tilt, sky mirrored, dark room (2.4) |
| 4 | **Large blank side walls.** `Day/st_junction` right (two tiny windows on a whole block), `Day/st_lane_corner` right, `Day/st_railroad` left edge (8 m of nothing), `Evening*/busstop_museum_1` pink wall. F2, F6, F8 | `ghostwire/11`, `lostjudgment/03` | Side walls get what they have in life: stairs window, bath and kitchen vents with stains, meters, conduits, downpipe, AC with its pipe, expansion joint, ghost line of a demolished neighbour, patched area |
| 5 | **Lit windows are stamps.** `Evening/st_origin_fronts`, `Evening*/busstop_honcho3_0` (four identical), `Evening/st_r122_long` (row of five), `Evening/st_curve`, `Night/li_gap` (equal dots). F4, F9 | `bathhouse/00` | Gradient, house-wise colour and level, rooms that belong together, light on reveal and ground (2.4) |
| 6 | **Bands of light across walls**, straight, exactly at sill, head and storey height. `Day*/bike_saddle_ahead` (155 to 160 of 255 at the sill line `[measured]`), `Day*/sc_port_a` big gable. Likely cause (not proven): each wall is cut into strips with their own light-map patches. F2 with thread C | any photo | Keep a wall as one patch in the light map (openings cut in, coplanar strips joined in `uv2`), or weld strips before unwrapping. The gap between patches was raised on 24 Dec (FR-613): **check a new 1080p day picture first** |
| 7 | **The far town is painted cardboard.** `Day/st_backdrop_row` (four coloured boxes at 30 to 50 m), `Day*/sc_port_c` behind the arcade, `Day/spawn_mound`. No reveal, frame, balcony, eave shadow. F9 | `ghostwire/13`; Mesh Monde | The first row (under 60 m) becomes real low houses (0.8 to 1.5 k); behind it 80 to 300 triangles with slabs and reveals in the outline, own window layout each, light from below baked in |
| 8 | **Nothing on the walls.** Visible gables without downpipe, vent cap, meter, cable (`Day*/sc_port_a`, `Day/st_start`, `Night/li_home`). F8 | `fh6/01`, `kiwami3/02`, Colobito | A fittings rule per room behind the wall: kitchen = hood + gas pipe, bath = vent + heater, each AC = cover pipe + drain + rust; power entry with cable, meter and conduit on every house; 8 to 15 parts of 60 mm or more per house |
| 9 | **Wall surface at 1 to 3 m is empty or striped.** `Day*/sc_port_a` (white wall at 1 m), `Night/st_lane_corner` (lamp on bare wall). 256 px/m, evenly spaced vertical streaks. F2 | `etchu1.jpg`, `silenthillf/05` | Detail map or 512 px/m; streaks only with a cause; trowel waves 0.3 to 1 m, which lamps make visible at night |
| 10 | **Hard line where house meets ground.** `Day*/sc_port_b`, `Evening*/busstop_museum_1`, `Day/st_start`. F2 (ground: thread C) | Colobito (stones, soil, dirt line) | Plinth of varying height with a drip edge, splash dirt 0.2 to 0.5 m with a wavy upper edge, soil and moss in the corner, gravel strip or concrete apron |
| 11 | **Roofs: stripes and thin edges.** `Day*/sc_port_a` hip roof at 25 m (moiré), `Day/st_lane_corner`, `Day/li_pref2`. F3 | `silenthillf/01`, Mesh Monde | 2.5: rolls, not courses; modelled eave row, ridge and verge; gutter and soffit |
| 12 | **Ribbed sheds without events, moiré in the ribs.** `Day/spawn_west` (15 m, one blind, one door), `Day*/sc_port_b`. F7 | `silenthillf/04` | Sheets of 0.9 to 1.0 m with own tone, overlaps, screw rows with rust, one patched sheet, base flashing, gutter; ribs fade from 4 m |
| 13 | **Signs are one template**, tiny words on long empty boards, burnt-out white. `Evening*/busstop_honcho3_0`, `Evening*/busstop_museum_1` (text crammed to one end), `Night/li_store` (empty fascia). F5 | `kiwami3/02`, `ghostwire/14`; "no common style" `[text]` | 12 or more layouts: painted, cut letters, enamel, box, cloth, blade signs with steel frames; name fills 50 to 80 % of the height; phone and trade line small; tubes visible behind the acrylic, brightness below white |
| 14 | **Shop glass as a grid of tan squares**, repeated shelves. `Evening*/busstop_honcho3_0` opposite, `Night/li_store` (three equal shelves). F5 | our own `Evening/li_shopfront`; Forza "shallow display" `[text]` | Rooms by depth for all shops within 25 m; posters, film stripes, stickers on the glass; no shelf picture twice in one front |
| 15 | **Shutters are perfect planes.** `Night/st_shop_doll`, `Day/spawn_origin`. F5 | `okugafuchi/04` | Side rails and box as geometry, bottom bar with handle and lock, dents (normal map, 0.2 to 0.5 m), rust at the lowest 0.2 m, a notice, tone per slat group; slats as geometry only under 5 m |
| 16 | **Panel walls without a mark**, joints as black and white lines. `Day*/sc_port_b` (8 m). F2, F6 | `ghostwire/11` | Joint 10 to 20 mm in grey, not black; panels ±3 to 5 %; runs from joints and caps; fixings; one replaced panel |
| 17 | **Dark box houses are one black mass.** `Day/gr_lane_lot`, `Day/li_pref2` right. F7 | `stigma3/00` (dark blue, everything readable) | Albedo of dark walls not under about 0.10, vertical boards with 5 to 8 % spread, a wooden or white inset at the entrance, gloss on metal so the sky draws the profile |
| 18 | **Flats show no life.** Brick blocks in `Day/spawn_west`, `Day/st_start`, `Day*/bike_saddle_ahead`: each balcony the same. F6, F8 | `gangofdragon/00`, `streetspec/02` | Per flat: laundry, poles, AC, screen, plants, bicycle, cloth on the rail, dark or lit; partition panels; stains under the slab drains |
| 19 | **Same shutter box on every window.** `Day*/sc_port_a`, `Evening/st_lane_tomare`. F4 | `stigma3/00` | Four closings (roller box, sliding-shutter box, grille, none), one per house and storey as in life, one box damaged or painted over |
| 20 | **The skyline is a row of flat lids.** `Day/spawn_mound`, `Evening/st_curve`. F9, F3 | `ghostwire/09` is no better: easy win | Half of the first row with pitched roofs; stair heads, tanks, rails, aerials, sign frames; heights in steps of a real street |
| 21 | **Brick and tile without corner pieces and spread**, same brick red left and right. `Day/st_backdrop_row`, `Day/st_junction`. F2, F6 | `closingshift/02` | Corner tiles, tile tone ±6 %, own mortar tone, pale beige and white tiles as the common case |
| 22 | **Bare pillars and undersides.** `Evening*/busstop_honcho3_0`, `Evening/st_r122_long`. F6 | `exit8/` | Tile or paint to 1.2 m, corner guard, scrapes, downpipe, ceiling joints, lamp with a halo of dirt, pipe runs |
| 23 | **Upper floors are asleep.** Behind the scaffold `Day/st_scaffold_cafe`, over the shops `Evening/li_shopwalk`. F4, F5, F10 | `kiwami3/02` | One lit or curtained room in three, a sign to the upper floor, a stair door with letter boxes |

**What already stands up to the released games** `[seen]`: the doll shop at evening (`Evening/li_shopfront`, `li_shopwalk`: a real room with goods and spot lights, better than the shop windows of most games above); the café front (`Day/st_scaffold_cafe`); porch light under the eave (`Evening/st_origin_fronts`);
the hip-roof shop (`Day/li_pref2`). Do not lose them. They show the way: a front works where it has **depth, one cause of light and things that belong to somebody.**

**Order of work by gain per cost** `[own]`: (a) trim sheet for all parts; (b) window with depth and variety; (c) neighbour rule, second wall look and steps in the outline; (d) causes for stains and fittings on side walls; (e) eave, gutter, ridge; (f) first backdrop row; (g) far rule for `_detail`, which pays for (b) to (e).

---

## 5. For the disprovers: ten attacks

General: 1920x1080 only, same camera, both `main` and candidate, day **and** evening **and** night, and at least half of the places chosen by you and not from the fixed views. Say for every picture whether it had edge smoothing.

| # | Attack | How to test from pictures | The claim fails if |
|---|---|---|---|
| 1 | **"I have seen this house."** | Walk picture every 5 m, 200 m. For every building note wall look, roof form, window set, balcony type, closing, base. Compare neighbours, opposite sides and all pairs in one picture. | two neighbours share four of the six; any stain, curtain or lit room is found twice in one view |
| 2 | **"Only the pretty bit is good."** | Take a picture, cover the best fifth (the shop, the lamp), show the rest. Also cut ten random squares of 400 x 400 px from walls. | more than two of ten squares could be from any game or hold nothing but one tone |
| 3 | **"A photo looks different."** | Send a street photo of the same framing through `Tools/ftf_reference.py` (outside the repository), lay it beside ours at the same size, list differences for 5 minutes. Compare also: histogram of the wall area, number of edges per 100 x 100 px. | somebody names the picture that is the game within 3 seconds, and for a reason that lies in the building |
| 4 | **"The windows are stickers."** | Two pictures 0.5 m apart, sideways: frame, curtain and room must shift by different amounts. Count different curtains, rooms and colours of light. Look at a corner room through both windows. By day: is any pane both darker and brighter than its wall? | no shift; fewer than 8 different windows among 10; the same room twice |
| 5 | **"Come closer."** | Camera at 1.5 to 2 m before ten walls, a door, a shutter, a base, a downpipe. | blurred texture, sharp untreated edge, a part that ends in the air or cuts through another, a joint that runs through a window |
| 6 | **"It flickers."** | Two frames with the camera moved 3 cm forward (one frame at 1.4 m/s is 2.3 cm at 60 fps), filter with frozen grain; difference picture. Compare with the grain (1.7 of 255). Look at rails, ribs, tile courses, grilles, siding at 8 to 40 m. Repeat with 2x MSAA. | any area above 2 times the grain with MSAA on, or wide moiré waves on a roof or a shed |
| 7 | **"Squint: it is a row of boxes."** | Make the sky white and everything else black, or blur by 20 px. Count different outlines and steps in them. | fewer than 7 of 10 houses can be told apart by outline, or most outlines have only one step |
| 8 | **"Look past the first row."** | Cut 30 to 80 m out of `st_backdrop_row`, `sc_port_c`, `spawn_mound`, `st_curve` and enlarge it; the same by night. | flat fronts without shadow, windows as equal dots, black walls between lit windows ("power cut") |
| 9 | **"A Japanese carpenter would laugh."** | Check against photos and the realism notes: storey heights, sash 1.65 to 1.8 m wide and in two planes, shutter side, eave depth 0.45 to 0.75 m, gutter falls to a pipe, downpipe reaches a drain, AC has power and drain, gas and electricity meters reachable, window where a stair or bath would be, sign text makes sense, tile and siding end at a trim. | one impossible thing in a front-row house; three in any 50 m |
| 10 | **"Turn on the lamp."** | Evening and night: wall beside each lamp, at a grazing angle. Is there relief? Straight bands of light? Do lit windows light their reveal and the ground? Same warm orange everywhere? | a lamp shows a plane without surface; a straight step of light of 4 of 255 or more; lit window without any effect around it |

**The vote.** Mixed set, all sent through the same filter and cut to the same size, names removed: ours against `silenthillf/01`, `silenthillf/04`, `kiwami3/02`, `fh6/01`, `ghostwire/13`, `hollowcocoon/00`, the real photo `stigma3/00`, Colobito and Mesh Monde. Question one: "which is a photograph?"
Question two: "which street would you believe in?" We should beat all games in daylight and lane pictures, and may lose to the photo by a little. Honest expectation today: ours win only with the doll shop and the café, and lose in every lane and backdrop picture.

---

## 6. Sources

**Ghostwire:** https://www.4gamer.net/games/514/G051472/20220607065/ · https://game.watch.impress.co.jp/docs/news/1413180.html (talk with slides) · https://automaton-media.com/en/news/20230823-20986/ · https://automaton-media.com/articles/newsjp/20230821-260822/ · https://automaton-media.com/articles/impressionjp/20220330-197106/ · https://gameinformer.com/feature/2022/12/16/back-alleys-and-side-streets
**Forza Horizon:** https://news.xbox.com/en-us/2026/01/22/forza-horizon-6-developer-direct-breakdown-interview/ · https://www.thedrive.com/news/forza-horizon-6s-take-on-tokyo-looks-beautiful-but-barren · https://notebookcheck.net/Forza-Horizon-6-Just-how-authentic-is-its-Japanese-world.1327918.0.html · https://automaton-media.com/en/news/forza-horizon-6s-japanese-setting-is-so-lifelike-local-players-say-going-outside-feels-like-wow-they-made-japan-from-forza-horizon-6-in-real-life/ · window shader: https://www.gamedeveloper.com/design/game-tech-deep-dive-a-window-into-playground-games-latest-shader-development
**Rooms behind windows, Spider-Man 2:** https://jtuason.artstation.com/projects/XgVxQL · https://automaton-media.com/en/news/20231201-23558/
**Like a Dragon:** https://automaton-media.com/articles/interviewsjp/20240801-303942/ · https://automaton-media.com/articles/interviewsjp/ryuugagotoku-20240805-304216/
**Silent Hill f:** https://store.epicgames.com/news/inside-silent-hill-f-s-daring-fusion-of-new-and-old-beauty-and-horror · https://www.gamespark.jp/article/2025/10/20/158574.html · https://www.famitsu.com/article/202510/54423
**Streets and houses, breakdowns:** https://80.lv/articles/how-to-create-a-japanese-street-view-using-unreal-engine-5-zbrush · https://80.lv/articles/breakdown-creating-a-realistic-3d-environment-of-an-ankara-street · https://80.lv/articles/the-suburbs-ue4-environment-breakdown · https://80.lv/articles/005cg-001agt-sanxia-street-1940-modular-approach-trim-sheets-decals · https://80.lv/articles/check-out-this-ultra-realistic-japanese-alley-3d-environment · https://automaton-media.com/en/news/20220813-14908/ · https://gamesartist.co.uk/etchu-daimon-station/ · https://cgworld.jp/feature/201904-cgw248-pe1000.html
**Trims, bevels, far versions:** https://gdcvault.com/play/1022323/The-Ultimate-Trim-Texturing-Techniques · https://forums.polycount.com/t/the-ultimate-trim-technique-from-sunset-overdrive/113401 · https://www.patreon.com/posts/lets-talk-about-94999921 · https://www.blog.radiator.debacle.us/2017/07/bevels-in-video-games.html · https://www.mapcore.org/articles/development/technical-breakdown-assassins-creed-ii-r24/ · https://www.4gamer.net/games/656/G065622/20250626052/ · https://www.gtplanet.net/polyphony-digital-procedural-landscape-generation-cedec/ (method only, no numbers)
**Pictures of the games:** their Steam, Xbox and PlayStation store pages and press stills. **Measurements:** scripts `filt.py`, `filt2.py`, `count.py` in `/home/user/bq/out/competition/` (not in the repository).
