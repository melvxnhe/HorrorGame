# World design prompt: an old castle-town street by Iwatsuki station (Saitama, Japan)

Paste everything below the line into a new Claude session that has the HorrorGame repo. It is written as instructions to that Claude.

Research by Claude for Melvin, 2026-12-08. Sources: Google Street View panoramas from May 2024 and April 2022, Google satellite and map views, Saitama City pages and Wikipedia (links at the end).

**Labels used throughout:**
- **[V]** verified: seen in Street View or satellite imagery, or stated by an official source.
- **[M]** measured on the map: positions and distances are about ±10 m.
- **[I]** inferred: typical for Japanese suburbs of this kind or a design choice, not checked on this street. Change these freely.

---

## 0. Your task

Build an outdoor game world for the HorrorGame Unity project that recreates the area around one real Street View spot in Iwatsuki-ku, Saitama City, Japan. **The game is openly set here, in Iwatsuki (decided by the human, 2026-12-08).** It is not a fictional stand-in town. The world must read as this specific place: a 1960s–2020s Japanese commuter-suburb street laid over an Edo-period castle town and post town, close to a small commuter railway station. Build the layout, the building types, the street furniture and the night mood described below.

Before you build anything:

1. Read `CLAUDE.md`, `HANDOVER.md` and the DECISIONS.md rows for any area you touch. The hard rules apply: Built-in render pipeline, Gamma, Forward, the existing FtfLook post stack, no fog, no flashlight, free assets only, every external asset in `CREDITS.md`, nothing taken from Fears to Fathom.
2. Read the design brief draft (Claude Doc "Horror Game: design brief (draft 1)"). Its Episode 1 premise, "Recycled Number", is **not confirmed** and may change. Build the world so that it does not depend on that story. Section 9 says where the story could use the world.
3. **Naming rules (section 5a has the details).** Use the real names of public places and infrastructure: Iwatsuki, 岩槻駅 (Iwatsuki Station), the Tōbu Urban Park Line, 国道122号, 県道2号, 本町 (Honchō), the bell tower 時の鐘, Atago Shrine, the doll museum, Urakōji. Do **not** use real business names or logos (the café, the convenience-store chain, the clinic, the motorcycle shop, car makers), house nameplates (表札), house numbers, or anything that points at a real private home or person. Give every private shop a made-up name in the same style. This is a real residential neighbourhood.

---

## 1. Where this is

| Item | Value | Label |
|---|---|---|
| Street View spot (the "origin") | 35.9512255 N, 139.6956013 E, looking at heading 49° (north-east) | [V] |
| Road at the origin | National Route 122 (国道122号), here a two-lane local street, not a highway | [V] |
| Ward | Iwatsuki-ku, Saitama City, Saitama Prefecture, on the flat Kantō Plain | [V] |
| Nearest station | Iwatsuki Station, Tōbu Urban Park Line (Tōbu Noda Line), about 250 m west-south-west | [V] station, [M] distance |
| The café in the link | Yoroken Caffè (ヨロ研カフェ), ground floor of the community hall "Nigiwai Kōryūkan Iwatsuki", 6-1-2 Honchō, about 320 m east of the origin | [V], [M] distance |
| Character of the area | Old castle town and post town on the Nikkō Onari Kaidō road (Edo period). Known as the "town of dolls": doll making since the 17th century, doll shops along the main roads, a public doll museum opened in 2020 | [V] |
| Terrain | Flat. No visible slopes on the streets. The only relief is a wooded earth mound about 4–6 m high next to the railway (section 3.5) | [V] mound, [I] height |
| Street View dates | Route 122 and the railway road: May 2024. Prefectural Road 2 and the museum plaza: April 2022 | [V] |

---

## 2. Layout and coordinates

Use a local metric grid: **origin (0, 0) = the Street View spot, +X = east, +Z = north, 1 unit = 1 m.** Bearings are compass degrees (0 = north, 90 = east).

### 2.1 Key points

| # | Place | X, Z (m) | Label |
|---|---|---|---|
| P0 | Origin: Street View spot on Route 122, south lane | 0, 0 | [V] |
| P1 | Signal-controlled crossroads of Route 122 and the north–south road to the railway | −38, +10 | [V] seen 40 m ahead looking west, [M] |
| P2 | Red-brick medical building with a white curved upper floor (south side) | +5…+25, −10…−25 | [V], [M] |
| P3 | Convenience store with tall pole sign, set back behind its car park (south-east) | +15, −35 | [V] pole sign, [M] |
| P4 | Concrete retaining wall of the wooded mound (Atago Shrine on the castle earthwork) | +5, +90 | [V] |
| P5 | Railway line, running south-west to north-east | passes about +0, +100 at bearing ~40° | [V], [M] |
| P6 | Level crossing on the railway road, north-east of P4 | about +40, +130 | [V] seen ahead, [M] |
| P7 | T-junction where Route 122 meets Prefectural Road 2 | +229, −43 | [V] |
| P8 | Museum forecourt on Prefectural Road 2 | +323, +19 | [V] |
| P9 | Café / community hall (Yoroken Caffè) | +320, −16 | [V] |
| P10 | Doll museum, single-storey, about 45 × 45 m, flat roof with solar panels | centre about +395, −47 | [V] building, [M] size |
| P11 | Edo-period bell tower "Toki no Kane" (time bell) | +539, +42 | [V] official coordinates |
| P12 | Iwatsuki Station, east exit | about −240, −110 | [M] |
| P13 | Old samurai lane "Urakōji" and Urakōji Park, south-east of the museum | about +350…+500, −150…−250 | [V] exists, [M] rough |

### 2.2 Street network

- **Route 122 (the origin street)** [V]: runs straight from P1 (west) to P7 (east), bearing about 100° / 280°, about 270 m long. Two traffic lanes, an orange centre line (no overtaking), white edge lines, and a **green-painted strip along the north edge** (a pedestrian/school-route strip, no kerb). Total width kerb to kerb about 9–10 m [I]. No raised pavement on the north side at the origin [V]; the south side has a narrow pavement in front of the brick building with red-brown paving blocks [V].
- **North–south road at P1** [V]: two lanes, leaves the crossroads northwards and then runs alongside the railway towards the north-east. On its east side stands the tall retaining wall of the mound (P4); on its west side, behind a low wooden board fence and weeds, the tracks.
- **Prefectural Road 2** [V]: the main road of the old town. Runs south-west to north-east, bearing about 55°, past the café and the museum. Two lanes, orange centre line, blue bicycle-lane arrows painted on the road edge, the characters 県道2号 painted on the asphalt. **Wide pavements, 3.5–4.5 m [I], paved in a pattern of terracotta-red and grey-beige concrete blocks** [V], with stone or concrete bollards and planters [V].
- **Back lanes** [V]: 3.5–5 m wide, no pavement, no centre line, painted white edge lines or a green strip, houses directly on the lane behind block walls. Dead ends and crank-shaped bends are common [I], a leftover of the castle-town street plan, which kept bends on purpose so attackers could not see far [I].
- **The block grid is rotated**: most streets run about 40–60° off north (south-west to north-east) or at right angles to that [V on the map]. Route 122 is the exception and cuts across at about 100°.

### 2.3 Suggested playable area

The real area is too large to build in full at the repo's lighting budget (Episode 1 of the reference game baked one house plus yard; its exterior reflection probe was 200 × 30 × 200 m). Suggest:

- **Playable core, about 280 m × 200 m** [I]: Route 122 from P1 to P7, the railway road from P1 to the level crossing P6, the mound and its lane, two back lanes south of Route 122, and the Prefectural Road 2 frontage from P7 to the museum forecourt P8/P9.
- **Backdrop ring, 100–200 m deep** [I]: low-detail building blocks, the 14-storey condominium tower near the station (section 3.7), the museum, the bell tower roof, the station building. Not walkable.
- **Natural boundaries** [I]: the railway fence (north-west), the museum's car park fences and low walls (east), construction hoarding, parked cars, a closed level-crossing barrier, a dead-end lane with a road-closed barrier.

---

## 3. What each place looks like

### 3.1 The origin view (heading 49°, north side of Route 122) [V]

From left to right:
- A **two-storey house with a ground-floor garage**: grey-white corrugated metal siding upstairs, a wide grey roll-up **steel shutter** (about 3.5 m wide) at street level, flat roof edge.
- A **row of five clipped column-shaped conifers** (Kaizuka juniper, kaizuka-ibuki), each about 2.5–3 m tall, behind a **low concrete-block wall** (about 1 m) topped with a **black steel bar fence** (about 0.6 m).
- A **black steel sliding gate** to a narrow drive, between concrete gate posts.
- A **white two-storey house** used for a coin car park and a small office: blue-and-white square **"P" sign** on a pole, a white lockable parking sign, a **bicycle rack** with several bicycles, a ticket machine.
- Further east, a cream three-storey building with a vertical shop sign, a silver kei-car (small boxy car) parked, more two-storey houses.
- Overhead: **dense black power and telephone lines**, at least 10 cables crossing above the road, sagging between **grey concrete utility poles**.

### 3.2 Looking west from the origin (heading ~300°) [V]

- About 40 m ahead: a **signal-controlled crossroads** with a white zebra crossing and stop line, horizontal three-lamp traffic signals on arms, a **street lamp with a curved arm** on a concrete pole.
- Across the crossroads: a **white three-storey building** with a red logo sign on the roof edge (a pharmacy or shop), several **utility poles** with pole-top transformers (grey cylinders), crossarms and insulators.
- On the right (north) corner: an **empty lot behind a chain-link fence** with a rusty block wall.
- On the left: a **brown tile-clad four-storey building** (apartments or offices) with small barred windows, a gas meter cabinet, rain pipes, a concrete kerb.

### 3.3 Looking south and south-east from the origin [V]

- Directly south: the **red-brick medical building** (P2). Ground floor of brick-red tiles, a **pilotis car park** under the building with a yellow-and-black chain across the entrance, painted bay numbers ("25"), white arrows on red paving, round drain covers. The upper floor is **white panels with a curved corner** and a red medical sign with a white cross.
- Behind it the **convenience store pole sign** (P3) about 8 m high, a flat white warehouse-like building, orange-and-white traffic cones and orange posts at a car park edge.
- Route 122 continues east, flat and straight, lined with two- to three-storey houses and shops, poles on both sides, the road vanishing at P7.

### 3.4 Route 122 east to Prefectural Road 2 [V]

- Mixed frontage: small offices, a **builder's office** in a two-storey building clad in **white mosaic tiles** with old raised characters on the façade, houses with tiled roofs, a cherry tree, car parks.
- At P7 the street meets Prefectural Road 2 at a signal-controlled junction.

### 3.5 The mound and the railway road (P4–P6) [V]

- A **sheer grey concrete retaining wall, about 3.5–4 m high**, with stained vertical streaks and a small bronze plaque, holds up a **wooded mound**. Above it: large broadleaf trees (Japanese zelkova and similar [I]) and bamboo or shrubs, dark and dense. On the mound stand **Atago Shrine** and a **memorial stone of the 1894–95 Sino-Japanese War** [V on the map]. The mound is a surviving piece of the **Ōgamae**, the earth rampart built around the whole castle town in the late 1580s [V].
- Along the wall foot: a narrow pavement behind a **black steel guardrail**, blue round signs for pedestrians and bicycles, a tall vertical blue sign.
- The road opposite: two lanes, orange centre line, with the **tracks on the far side** behind a **low weathered wooden board fence**, gravel ballast, rust-brown rails and weeds.
- North-east along the road: a **level crossing** with black-and-yellow barriers and red flashing lights [V seen; details I].
- South-west towards the station: a **1980s three-storey white concrete apartment block** with external balconies, at the time wrapped in **steel scaffolding**, with a small café at ground level; behind it a **tall 14-storey condominium tower** near the station.
- The lane along the south-east side of the mound: 4 m wide, an **ochre-green painted strip**, a modern **dark-grey box-shaped house** in metal siding, a pale-green and a cream kei-car on a concrete forecourt, an old house with a **blue glazed-tile roof**.

### 3.6 Prefectural Road 2 and the museum forecourt (P7–P10) [V]

- At the south-west end: a **traditional two-storey wooden shop house** with a heavy dark-grey **clay-tile roof**, deep eaves over the ground floor, wooden framing and wide glass shop windows (a doll shop showroom style). Next to it a shop with a **yellow sign board**.
- **Decorative street lamps**: dark-green painted steel posts, about 5–6 m, each with **two or three lantern-shaped glass globes** on curved arms, every 25–30 m along both pavements. These are the "castle town" lamps and the strongest visual signature of this road.
- Clipped pine trees (niwaki) in front gardens, a flower planter on the pavement.
- Further north-east: a **motorcycle shop with grey roll-up shutters** and a red-white sign band, a **four-storey apartment block in brown brick tiles** with balconies, **vending machines** (one red, one blue-white) in a recess, plain grey street lamps.
- **The museum forecourt** (opposite the motorcycle shop): a large open, flat area of **grey stone paving and asphalt**, edged with **low dark-grey walls** carrying the museum name plates, **low black steel fences**, **stone bollards**, a **young weeping willow** in a square planting bed, information boards on posts. A **long flat steel canopy on thin black posts** (a covered walkway, about 3 m high) leads from the road to the museum entrance.
- The museum and the community hall are long, low buildings with **dark timber-look louvres**, large glass walls and shallow **Japanese-style roofs in dark grey metal**. The design aim was a "Japanese feel" with the inside visible from outside [V]. Between the hall and the museum: a car park for about 40 cars [V satellite].
- A **red post box** (Japanese style, square-topped) at the corner of the plaza [V].
- On the satellite view the pavements of Prefectural Road 2 show a **pink dotted pattern** [V], consistent with the red-grey block paving.

### 3.7 The bell tower, Toki no Kane (P11) [V, official]

- A **two-storey wooden bell tower** with a **hipped clay-tile roof**, open underneath so the timber frame shows, on **four square posts of about 25 cm** standing on stone footings. It sits on an **earth platform about 2.1 m high**; **total height about 10.5 m**.
- The bronze bell was recast in 1720. A **ginkgo tree planted in 1896** stands beside it, and a 1936 stone monument. A small plaza with an information board lies on its east side.
- **It still rings three times a day, at 6:00, 12:00 and 18:00** (automated) [V]. This is a real, recurring sound in the world (section 7).

### 3.8 The Urakōji samurai lane (P13) [V official guidelines]

- An Edo-period lane that keeps its old alignment. Remaining **wooden arm-beam gates (udegi-mon)** and **board fences**.
- The city's 2018 rules for new building here: **board fences, earth-wall-style fences or open bamboo fences (yotsume-gaki)**; **pitched roofs in Japanese clay tile**; walls that look like **boards or white plaster**; colours **white, grey, black or browns only**, no primary colours; no plastic awnings; air conditioners hidden.
- In 2022 the pole lights here were replaced with **Japanese-style lanterns**, some with **frosted glass** to keep light off the houses [V].
- Heavy commuter traffic uses the lane [V].

---

## 4. Building catalogue

Use these as modular kits. Sizes are typical for Japanese suburbs [I] unless marked.

| Type | Share of frontage | Description |
|---|---|---|
| A. Two-storey detached house, 1970s–1990s | ~40 % [I] | 7–9 m wide, 8–10 m deep, eaves at about 5.8 m, ridge at 7.5–8.5 m. Hipped or gabled roof in **grey or dark-grey cement/clay tile**, some **blue glazed tile** [V]. Walls in **beige or grey mortar** or **ribbed metal siding** [V]. Aluminium sash windows with **roll-down rain shutters (amado)** in grey or brown, small balconies with aluminium rails for laundry poles [I]. Front: concrete-block wall 1.0–1.5 m, or block wall plus steel fence, a sliding gate, a 2.5 m concrete parking pad for one kei car [V]. |
| B. New box house, 2010s–2020s | ~15 % [I] | Flat or shed roof, **dark-grey or black galvalume siding** mixed with white panels, small high windows, a car park in front instead of a wall [V]. |
| C. Shop house with shutter | ~15 % | Two to three storeys, shop or garage on the ground floor closed by **grey steel roll-up shutters** [V], living space above, signboard band over the shutter. |
| D. Traditional wooden shop house (machiya / doll shop) | a few, on Prefectural Road 2 | Heavy **clay-tile roof**, deep ground-floor eave, dark timber, wide glass shop windows [V]. |
| E. Small apartment block (apāto / mansion), 1980s–2000s | ~10 % | Three to four storeys, **brown or red-brown brick tiles** or white concrete, external balconies, external steel stairs, rows of identical doors, **gas meters and water meters in cabinets** by each door [I], a bicycle shelter, a noticeboard and **resident garbage point** [I]. |
| F. Small office / clinic / builder | ~10 % | Two to four storeys, **mosaic tile or brick-tile cladding**, ground-floor pilotis parking [V]. |
| G. Civic buildings (museum, hall) | east edge | Long and low, dark timber-look louvres, glass, dark metal roofs, stone-paved forecourt [V]. |
| H. Condominium tower | backdrop | 14 storeys, beige, horizontal balcony bands, near the station [V]. |
| I. Gaps | everywhere | **Coin car parks** (asphalt, yellow lock plates in each bay, a pay machine, a yellow-and-black sign), **empty lots** behind chain-link fences with weeds, **small vegetable plots** [V on satellite for parks/lots, I for plots]. |

Gaps between buildings are narrow: 0.5–1 m between neighbouring houses, often filled with air-conditioner units, gas cylinders or water heaters, potted plants and rain pipes [I].

---

## 5. Street furniture and details

Everything here is common in this area. [V] where seen in the panoramas.

- **Utility poles** [V]: grey concrete, about 12–14 m [I], on both sides of every street, about 30–40 m apart [I]. Each carries crossarms, insulators, **pole-top transformers** (grey cylinders), service drops fanning out to every house, a **yellow-and-black striped guard sleeve** at the bottom [I], **small metal number plates** and **address plates** (blue with white text) [I], and often a **street lamp on a curved arm** [V].
- **Overhead wires** [V]: the defining silhouette. 8–15 black cables over every street, crossing diagonally to houses, plus thinner telecom lines. At night they are black lines against the sky glow.
- **Street lamps**: on Route 122 and back lanes, **pole-mounted lamps on short curved arms** [V]; on Prefectural Road 2, **green triple-lantern posts** [V]; on Urakōji, **Japanese-style lantern heads** [V]. Japanese street LEDs are usually **cool white** [I].
- **Traffic signals** [V]: horizontal three-lamp heads (green-blue, amber, red), mounted on arms over the road, plus pedestrian signals with walking figures.
- **Road markings** [V]: orange centre lines, white edge lines, green pedestrian strips, white zebra crossings, the characters **止まれ** (stop) at minor junctions [I], blue bicycle arrows on Prefectural Road 2, painted route numbers. Asphalt is dark grey with patched rectangles and crack-seal lines [I].
- **Drains** [I]: open **concrete U-gutters** along lane edges with **grey concrete cover slabs** or **steel grates**, round cast-iron **manhole covers** with a city emblem pattern [V covers exist].
- **Curve mirrors** [I]: round convex mirrors on **orange poles** at every blind lane corner.
- **Vending machines** [V]: two or three in a row in recesses and in front of houses, each lit inside, humming.
- **Garbage collection points** [I]: a fold-out mesh cage or a **green or blue net** over bags, with a printed schedule board.
- **Bicycles** [V]: city bicycles (mamachari) with front baskets, in racks and leaning on walls.
- **Cars** [V]: mostly **kei cars** (tall, boxy, 3.4 m long, pastel colours) and minivans; dark Toyota-style minivans on the main road. Use made-up makes and no real badges.
- **Fences and walls** [V]: concrete-block walls (390 × 190 mm blocks, grey, often with a decorative pierced row [I]), black steel fences, chain-link fences around lots, wooden board fences along the railway.
- **Signs** [V]: blue round regulatory signs, blue rectangular direction signs (white text, Japanese and Roman letters) on Prefectural Road 2, a vertical blue sign at the mound, red-white shop sign bands. Shop signs in kanji and katakana. Public signs keep their real text (place names, route numbers, station name); private shop names are made up (section 5a).
- **Railway** [V/I]: double-track line on ballast [I], concrete sleepers [I], overhead catenary on steel masts [I], wooden board fence on the road side [V]. Trains: modern **five-car commuter EMUs** (the line is being changed from six to five cars, 2025) [V], white-silver bodies with blue and green bands [I]. Station: steel-frame bridge-type station building, about 17 m high, with a 9 m wide, 45 m long east–west free passage over the tracks, finished in 2017 [V].

---

## 5a. Signs, text and language (the game is set in Iwatsuki)

- **In-world signs are Japanese, as in reality** [V]: kanji, kana and some Roman letters. Road and direction signs show the real names: 岩槻駅 / Iwatsuki Sta., 国道122号, 県道2号, 本町, 岩槻人形博物館. Station signs follow the real Tōbu style (white panels, station name in kanji with hiragana and Roman letters underneath) but with no operator logo [I].
- **Address plates** on poles and walls use real district and block names (さいたま市岩槻区本町 6丁目), but no real house numbers on a specific house [I].
- **Private shops** get made-up names that sound local: a doll shop called something like 「人形の○○」, a builder 「○○工務店」, a coffee shop, a clinic 「○○内科」. The convenience store is a made-up chain with its own colours. The café at P9 can stay a café in the community hall, under a made-up name.
- **Readable text the player must understand** (objective lines, phone texts, narration, title cards) is in the game's UI language with subtitles, per the repo's UI rules (§10.6). **In-world signs are never translated on screen** (decided by the human, 2026-12-08).
- **Dialogue and names** [I, recommendation]: the characters live in Iwatsuki, so names, phone contacts and places they mention should be Japanese ("Rae" in the brief could become a Japanese name such as Rei). **Spoken lines are in English** (decided by the human, 2026-12-08), with Japanese names and real place names. Phone texts mention real places ("I'm by the crossing at Iwatsuki station", "the bell just rang").
- **Time and dates** in Japanese format where they appear in the world (24-hour clocks on station boards, 2026年8月 on posters) [I].

---

## 6. Vegetation

| Plant | Where | Label |
|---|---|---|
| Clipped columnar Kaizuka juniper | front gardens, in rows (origin view) | [V] |
| Clipped pine (niwaki) | front gardens on Prefectural Road 2 | [V] |
| Weeping willow | museum forecourt | [V] |
| Ginkgo | beside the bell tower (planted 1896) | [V] |
| Cherry trees | along Route 122 and in the castle park further east | [V] |
| Large broadleaf trees and shrubs, dense | on the mound by the railway | [V] |
| Weeds and tall grass | railway edge, empty lots, gutters | [V] |
| Potted plants, morning glory on strings, plastic planters | house fronts | [I] |

Street trees are rare on Route 122 and the back lanes: greenery comes from gardens and the mound, not from avenue trees [V].

---

## 7. Sound sources in the world (for the audio package)

The repo's audio rules (`Assets/FtfAudio/`, CLAUDE.md "Audio") stay in force; this list only names what exists here.

- **The bell tower at 18:00** (and 6:00, 12:00) [V]. One deep bronze strike pattern, carrying across the whole area.
- **Trains** every few minutes in the evening [I]: rail clatter, the motor whine of a modern EMU, the **level-crossing bell** (a fast "kan-kan-kan") and the barrier motor [I].
- **Traffic** on Route 122 and Prefectural Road 2: kei cars, a delivery scooter, a bus [I].
- **Vending machine hum**, transformer hum on poles, air-conditioner outdoor units [I].
- **Cicadas** in late summer from the mound and gardens; **crows** at dusk [I].
- A **municipal chime** from loudspeakers on poles at 16:30 or 17:00 (common in Saitama City wards, the time differs by season) [I: check before using].

---

## 8. Light, time and the lo-fi look

The look package is fixed by the repo (`Assets/FtfLook/`, CLAUDE.md "Key numbers"): grain on a 240-row grid, one-sided colour bleed to the right, bloom 3.26, AO 0.47, gain ×1.3 evening and ×2.0 night, baked lighting, mean luma about 23–24 of 255 in the evening and about 12.5 at night, true blacks, no fog, no flashlight. Do not change any of these. Every deviation needs one line in `DECISIONS.md`.

How this area fits that look [I]:

- **Evening (dusk)**: dull-red directional light (0.49, 0.18, 0.16) low in the west-north-west, roughly along Route 122, so the street is lit end-on and the north-side houses are in shadow. Sky with the black web of power lines in front of it. Lit windows (warm), lit vending machines, the convenience store and its pole sign, signal heads.
- **Night**: cold-blue directional light (0.14, 0.25, 0.34). Most of the light comes from **sparse pole lamps** with large dark gaps between them (30–40 m), vending machines, a few lit windows, the convenience store, the traffic signals, and the **red flashing level-crossing lights** when a train comes. The mound by the railway is the darkest area: a black mass of trees over a pale wall.
- **Lamp colour**: the look uses warm practical lamps (0.91, 0.55, 0.35). Real Japanese street LEDs are mostly cool white; the lantern posts on Prefectural Road 2 and Urakōji are warmer. Recommendation: keep warm for windows and lanterns, use a slightly cool white for ordinary pole lamps, and log that choice in DECISIONS.md. Let the human judge it in captures.
- **Mixed-light limit**: at most four Mixed lights overlapping at any point (§10.3 step 6). Street lamps should be Baked except the few the player stands under.
- **Emissives** that will bloom (above about 0.5): vending machine fronts, the convenience store sign, signal lenses, crossing lights, lit windows.
- **Season** [I]: mid-August puts sunset in Saitama at about 18:30, so an evening at 18:40 is dusk and the bell at 18:00 is still daylight. Cicadas and open windows fit. This is a suggestion only.

---

## 9. Where the story can use this world (proposal, not decided)

The game is set in Iwatsuki. The design brief's Episode 1 is set in a small single-storey rental house in the Look Lab set; here is how it can sit in this area:

- **Player's house** [I]: a small **single-storey wooden rental house (hiraya)** on the lane along the south-east side of the mound (section 3.5), between the dark grey box house and the old blue-roofed house. The Look Lab rooms (living room, hall, bedroom) fit inside it. The mound with its trees is behind the yard; trains and the crossing bell are 60–80 m away.
- **Landmarks for beats** [I]: the convenience store as the only bright place at night; the bell at 18:00 as the opening sound; the level crossing (barriers down, red lights, nobody on the train) for a "car parked outside" or "someone at the crossing" beat; the empty museum plaza with the willow at night; a vending machine as a light source on a walk.
- The doll-town theme fits horror but is a strong motif; use it only if the human wants it.

---

## 10. Build order and checks

1. **Grey box** the playable core from the coordinates in section 2 with the real widths. Walk it at 1.5 m/s and check distances (origin to P7 about 270 m, about 3 minutes of walking).
2. **Ground and roads**: asphalt, markings, gutters, kerbs, the red-grey paving on Prefectural Road 2.
3. **Buildings** from the catalogue in section 4, modular, simple geometry, Standard material, 1024² or 2048² bilinear textures (§10.3). Mark static, generate lightmap UVs.
4. **Poles and wires**: place poles first, then wires as thin sagging meshes (catenary curves), black.
5. **Furniture and vegetation**.
6. **Lighting** per section 8 and LIGHTING.md, bake, capture, run `python3 Tools/look_check.py` and `python3 Tools/walk_mean.py` on a walk set, append to LOOK_LOG.md (or AUDIO_LOG.md where the A95 rule applies).
7. **Compare** captures with the Street View views listed under Sources (open them in a browser; do not copy Google imagery into the repo).

Acceptance for the world itself [I]:
- From the origin at heading 49°, the frame shows: shutter garage left, row of columnar junipers behind a low wall, black sliding gate, white building with a blue "P" sign and bicycles, dense wires above, two-lane road with an orange centre line and a green strip.
- From P4, the frame shows: a tall pale retaining wall with black trees above on the right, the road, and the tracks behind a wooden fence on the left.
- At P8, the plaza is wide and empty, with a willow, low dark walls and a long flat canopy.
- Public names (station, routes, Honchō, the bell tower, the museum) are real; no real business name, logo, house nameplate or house number appears anywhere.

---

## 11. Open points for the human

- Decided 2026-12-08: the game is openly set in Iwatsuki, Japan.
- Decided 2026-12-08: spoken lines in English; in-world signs stay Japanese with no translation.
- Which season and which year?
- Should the doll-town history play a part?

---

## Sources

- Street View, origin, May 2024: https://www.google.com/maps/@35.9512255,139.6956013,3a,75y,49.04h,87.62t/data=!3m6!1e1!3m4!1s-rCfQq8zzzPq2yBLUZXqzw!2e0!7i16384!8i8192
- Street View, Prefectural Road 2 by Route 122, April 2022: https://www.google.com/maps/@35.9508334,139.6981461,3a,90y,45h,88t/data=!3m6!1e1!3m4!1szuq-CM6Lav1_rb4r8m0NCQ!2e0!7i16384!8i8192
- Street View, museum forecourt, April 2022: https://www.google.com/maps/@35.9514009,139.6991912,3a,75y,118h,88t/data=!3m6!1e1!3m4!1s7aZlTq6co5pksQjGhMLj-A!2e0!7i16384!8i8192
- Street View, railway road and mound, May 2024: https://www.google.com/maps/@35.9520379,139.6956541,3a,75y,39h,90t/data=!3m6!1e1!3m4!1sYU9sfTN0RwIMHZafFEinpQ!2e0!7i16384!8i8192
- Café address and opening hours: https://gurunavi.com/en/g161508/rst
- Community hall: https://iko-yo.net/facilities/159761
- Doll museum building (single storey, RC, 2,029 m², former ward office site, opened 2020-02-22): https://www.museum.or.jp/news/4458
- Iwatsuki sightseeing map notes: https://www.city.saitama.lg.jp/iwatsuki/001/001/001/p071294_d/fil/kankomap-setsumei.pdf
- Bell tower Toki no Kane: https://www.city.saitama.lg.jp/004/005/006/013/002/tokinokanetosonoshuuhen.html
- Castle-town earthwork Ōgamae: https://www.city.saitama.lg.jp/004/005/006/013/002/p078002.html
- Historic road project and lantern lights: https://www.city.saitama.lg.jp/001/010/015/011/p046000.html
- Urakōji townscape guidelines (2018): https://www.city.saitama.lg.jp/001/010/015/011/p058504_d/fil/urakouji_shishin.pdf
- Iwatsuki Station building and free passage (2017): https://www.city.saitama.lg.jp/001/010/015/011/p019608.html
- Tōbu Noda Line rolling stock, five-car change (2025): https://trafficnews.jp/post/615136/2
- Iwatsuki-ku overview: https://en.wikipedia.org/wiki/Iwatsuki-ku,_Saitama
