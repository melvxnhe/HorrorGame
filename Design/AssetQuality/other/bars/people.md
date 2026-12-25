# The bar: `people` (seven figures in thirteen poses, the player's own hands, arms and legs)

Written 2026-12-25. Scope: people who SIT in vehicles or RIDE, and the player's own body. Walking characters are not part of the project; nothing here is story, a role or an event.
**How sure a number is.** [R] = measured today in the repository. [P] = read on the page named in section 2f. [K] = trade knowledge, **no page opened**: the session's web-page budget was used up by
all researchers together, only a few calls got through. Check a [K] number once before you model from it.
**Pictures.** No committed engine picture shows one figure. `Captures/world/transit/*_sheet.png` show the old capsule dolls (before FR-330); all bike and scooter pictures are of parked vehicles, without arms.
So the present figures were drawn from `src/*.npz` + atlas with a small numpy rasteriser that copies the terms of `IwPerson.shader` (no Blender, no Unity): `/tmp/people/` `fronts heads8k heads3k fp hands2 hands3 bodies crops captop sec window .png` (temporary folder: copy it to `rounds/people/` if wanted),
script `ras.py`. They show shape and picture truly, light only roughly. **First job of the builder: the same views from the engine.**

## 1. What exists [R]

Generators: `Tools/world/people/people_prepare.py` (morph, clothes, pose, folds, atlas), `drape.py`, `body_cut.py`, `people.py` (puts them into vehicles). One mesh, one material `IW_People_<figure>` (shader `Iwatsuki/Person`, smoothness 0.22 for everything).

| Figure: pose | Used in | Triangles (skin / cloth / hair) | Atlas, px per m face / hand / cloth | How near the player gets |
|---|---|---|---|---|
| man: `drive_m` | KeiTall, Minivan | 2,804 (1,295 / 1,177 / 187) | 1024; 793 / 428 / 288 | 1 m through a side window |
| man: `ride` | ride car, driver | 8,994 | same atlas; 825 / 438 / 273 | **0.68 m**, for minutes |
| woman: `drive_f` | KeiHeight, Hatch | 2,797 (1,371 / 865 / 380) | 1024; 676 / 624 / 409 | 1 m |
| woman: `bus_f` | bus seat 7 | 7,994 | 700 / 742 / 388 | 0.76 m |
| youth: `bus_phone` | bus seat 5 | 8,035 | 1024; 773 / 1,076 / 346 | 0.78 m |
| youth: `cycle` | cyclist | 4,244 | same | passes at 1 to 3 m |
| youth: `fp_bike`, `fp_share` | the player | 2,997 / 2,998, both arms; hands 425 to 775 each | 1,100 hand | **0.54 / 0.56 m** eye to wrist |
| elder: `bus_bag` | bus seat 2 | 7,991 | 1024; 841 / 778 / 460 | **0.48 m** (the seat beside her) |
| taxi: `taxi` | taxi driver | 8,038 | 1024; 773 / 450 / 435 | about 1.2 m from the back seat |
| busman: `busman` | bus driver | 8,038 | 1024; 728 / 426 / 407 | 0.72 m from seat 0 |
| worker: `drive_o`, `scoot` | KeiVan, KeiTruck; moped | 2,849; 3,845 | **512**; 337 / 312 / 208 | 1 m; passes at 1 to 3 m |

- **How often.** By the spawn table (22 % bicycles, 8 % scooters by day, 6 % of cars are taxis): of all people met in traffic about 36 % are the man, 28 % the woman, 22 % the youth, 14 % the worker. Every second car driver on the wide roads is the same man.
- **Detail steps.** `Driver_LOD0` only. Unity measures the longest side of the vehicle, so a car loses its driver at 13 to 17 m, the bus its four people at 27 m; from there on the glass is black. Two-wheelers have one step, gone at about 105 m.
- **Texture memory** about 6.8 MB. Only 35 to 51 % of each atlas is used by a triangle; the inside of the mouth and bare skin under clothes take large boxes.
- **Nothing moves** except the riders' legs: no breath, no blink, no turn of the head.
- **Own body.** With the bar straight the hands come into the picture from 37 deg down (bike) and 24 deg (scooter): short looks, but always at 0.55 m. Legs of the bike rider: 3.7 k triangles.
- **Phone "in the hand"**: an overlay picture, 63 % of the picture's height, 10 to 25 % of play time (`bars/items.md`). **No hand.** The largest screen time of the family is missing. **Trains:** no figure sits in any train (`IwTrainSystem.cs`: "the cars have no passengers yet"). See "For the lead".

## 2. How the real thing is built

### 2a. Head and face (adult Japanese, mm)
- **Skull [K].** Head length 185 to 190 (m) / 177 to 180 (f), breadth 160 / 152, chin to crown 230 to 235 / 217 to 222. Eye distance 63 / 61. Broad cheekbones, nose bridge low at eye height, face flat between the outer eye corners, brow ridge weak in women. The left and right half differ by 1 to 3 mm; nobody's nose is quite straight.
- **Planes that must catch light separately:** forehead, brow ridge, upper lid, lid crease, tear bag, cheekbone, side of nose, wing of nose, philtrum, upper lip (dark), lower lip (light), chin ball, jaw edge, the string from ear to collarbone (sternomastoid), throat.
- **Eye [K].** Ball D 24, iris D 11.5 to 12, pupil 3 by day, 5 to 6 at night; cornea stands 2.5 out of the ball. Opening 27 to 30 x 8 to 10; the upper lid covers 1 to 2 of the iris and throws a shadow 2 to 3 high. White is not white: (185 to 205, 170 to 188, 155 to 172), redder in the corners.
  Lids have an **edge 2 thick** with a wet line. Fold over the inner corner, single or low double lid, lashes 7 to 9 long pointing down. A sharp glint of 1 to 2 px at 1 m is what makes a person alive.
- **Brow [K].** 45 to 55 long, 8 to 12 high, hairs 6 to 10 long lying outward. Old men: longer, wiry. **Mouth:** closed at rest, 48 to 52 wide, corners soft, lip line a dark crease under 1 mm, never a slit.
- **Ear:** rim, fold, bowl, lobe; 62 to 66 long, 70 to 75 in old men; red against the light. **Age.** 25: smooth, one light on cheek and forehead. 45 to 55: fold nose to mouth 1 to 2 deep, bags, first jowl, receding temples. 65: brown spots on temple and back of hand, neck strings, thin hair over a visible scalp, brows grey. 80: lids hang over the outer corner, lips thin, cheeks hollow, hair white and short or permed, spine round, neck forward 60 to 90.
- **Skin.** Water-and-oil layer: reflection at right angles 0.028 [K], so the light on it is weak but broad and changes by place. Unity smoothness: forehead, nose 0.48 to 0.55, cheek 0.38 to 0.45, lips 0.55 to 0.62, lid edge 0.75, neck 0.35, eyeball 0.95. In August add 0.08 on forehead, upper lip and neck. Colour by zone: forehead yellower, nose, cheeks and ears redder, beard area of men 5 to 8 % darker and cooler.
### 2b. Hair [K]
Straight, black to dark brown, hair D 0.08 to 0.1, lies in strands 3 to 10 wide. Never a cap: hairline is a **fade over 8 to 15** with single hairs, scalp shows at parting and crown, sideburns end in front of the ear, neck hair tapers, 20 to 40 loose hairs break the outline. One broad light band across the strands, none in the shade. Grey comes at the temples first. Hair stands 10 to 25 off the skull.
### 2c. Hands (AIST, 327 men / 203 women [P]; mm)
| | men | women | | men | women |
|---|---|---|---|---|---|
| Hand length (wrist crease to tip) | 183.4 | 169.3 | Nail, thumb / index / middle: width | 14.7 / 10.9 / 11.5 | 12.5 / 9.3 / 9.8 |
| Breadth at the knuckles | 83.3 | 74.0 | Nail root to finger tip, thumb / index | 15.7 / 14.2 | 14.4 / 12.7 |
| Thickness at the middle knuckle | 32.1 | 27.8 | Index joint, near: breadth x depth | 18.0 x 16.8 | 15.9 x 14.8 |
| Wrist breadth x thickness | 58.1 x 40.6 | 51.3 x 35.7 | Index joint, far: breadth x depth | 15.6 x 13.0 | 13.8 x 11.5 |
| Fingers thumb, 2, 3, 4, 5 | 61, 71, 80, 75, 59 | 56, 67, 74, 69, 55 | Finger joints 2 to 5 near, breadth | 18.0, 18.1, 17.0, 15.0 | 15.9, 16.0, 15.0, 13.2 |

- **What makes a hand true [K]:** four tendons fan out from the wrist and stand 1 to 2 proud when the hand grips; knuckles become pale and sharp; valleys between them 3 to 5 deep; 3 to 4 creases over each near joint when straight, gone when bent; web of skin between the fingers; veins 0.5 to 1.5 high, bluish; ball of the thumb bulges where it presses.
  Nail: plate 0.4 thick, curved across (radius 7 to 9), cuticle fold, pale half moon on the thumb, free edge 0.5 to 1.5, smoothness 0.6 to 0.7. Fingers are never parallel; each bends differently.
- **Grip.** On a rim or bar the palm and four fingers touch 250 to 300 deg of the tube, skin flattens there; the index finger bends less than the little one; the thumb lies over the front of the rim or closes the ring. Soft parts bulge 1 to 2 beside the bar. Rim of a car wheel 28 x 32, wheel D 360 to 380; bus D 440 to 470 [K].
- **August.** Forearm and back of hand 8 to 15 % darker than the skin under the sleeve, with a soft edge 20 to 40 above the sleeve's end; paler inside of the arm; a watch leaves a pale band.
- **White gloves (some drivers):** thin cotton knit, three raised lines on the back, side seams, loose tips 2 to 4 past the finger, wrinkles across the palm, hem 10, greyish finger tips.
### 2d. Clothes for mid-August in a small Saitama town [K]
- **Cloth has a thickness.** Tee 0.6, polo pique 0.8, work shirt 0.5, jeans 0.9. Every free edge is folded: sleeve hem 20 to 25 high with two stitch lines, tail hem 15 to 20, collar stand 30, points 65 to 75, fold 3 to 4 thick, placket 30 with 2 or 3 buttons D 10 to 11. Sleeve opening D 115 to 130 round an arm of D 85 to 95: a dark gap of 10 to 20 on one side.
- **Folds when seated:** 5 to 8 star folds from the crotch, 2 to 3 hard ones behind the knee, belly fold over the belt, shirt pulled from the armpit to the wheel, cloth flat where back and seat press. Trouser legs ride up 40 to 70 and show the sock. The belt strap presses a groove and wrinkles the shirt beside it: webbing 46 to 48 wide, 1.2 thick, over the collarbone.
- **Who sits there.** Women 40 to 65: black or grey UV arm sleeves to the knuckles, sun visor or bucket hat. Van drivers: short-sleeved work shirt, towel round the neck, fan vest. Old man in the kei truck: cap, white undershirt under an open shirt. Taxi driver 60+: white or pale blue **short-sleeved** shirt, vest at most, often no cap. Bus driver: short sleeves; caps became optional at several operators (titles only: trafficnews.jp/post/131569, kanaloco.jp article-1261853).
  Students on shopping bikes: white school shirt, bag in the basket. Masks still on some older faces. Helmets: a duty to try since April 2023, most riders have none. Moped: half helmet with chin strap and cup, or open-face helmet.
### 2e. Life while sitting [K]
Breath 12 to 18 per minute: breastbone 3 to 5 forward, shoulders 1 to 2 up, belly 4 to 8. Blink 15 to 20 per minute, 0.15 to 0.25 s. Driver: head 1 to 3 deg with the road, a look to a mirror (15 to 35 deg) every 5 to 10 s, hands move 5 to 15 on the rim. Passenger with phone: thumb. Nobody is symmetric: weight on one seat bone, one shoulder 10 to 20 lower.
### 2f. Legal free sources
| Source | What for | Licence, state of the check |
|---|---|---|
| MakeHuman base mesh and system assets (already in CREDITS.md) | body, weights, base skins | CC0 [P] |
| MakeHuman packs: Cheek 01, Nose 01, Ears 01, Hands 01, Arms 01, Skins 01 / 02, Eyebrows 01, Eyelashes 01, Bodyparts 04 (nails), 05 (beards), Glasses 01, Gloves 01, Hats 01 / 02, Masks 01, Shirts 01, Pants 01, Shoes 01, Hair 01 | different faces, brows, nails, clothes | listed under CC0 on static.makehumancommunity.org/assets/assetpacks.html [P]. Read the licence line inside each asset file too |
| the same page: Hair 02 / 03, Shirts 02 / 03, Pants 02, Hats 03 / 04, Glasses 02, Equipment 03 | high-poly hair, clothes | **CC BY** [P]: usable, needs author and link in CREDITS.md |
| Microsoft Rocketbox, 115 rigged people (github.com/microsoft/Microsoft-Rocketbox) | second base for faces and clothes | **MIT** [P], notice must be kept. The page gives neither polygon count nor "Asian": look first |
| Blender "Human Base Meshes" bundle, 17 meshes: photorealistic man and woman, hands, heads, jaws, eyeballs | **best free base for the player's hand and for clean heads** | CC0 according to cgchannel.com/2023/06/download-blender-studios-free-human-base-meshes [P]; read the note in the download itself too |
| AIST hand and body tables (airc.aist.go.jp/dhrt/hand/data/all.pdf) | sizes only | facts, nothing copied [P] |
| ambientCG fabrics (already used, Fabric036, 040) | weave detail | CC0 (CREDITS.md) |
| **Not usable:** MANO / SMPL-X (research only), free samples of scan shops (no passing on, and our repository passes on), photographs of strangers | | [K] |
| MetaHuman | would be the best faces | its licence allows other engines since June 2025 (title, cgchannel.com 2025-06); not CC, needs Unreal to make, own terms. Only the owner can decide; the plan does without it |
| The owner's own hands, 40 photographs in open shade | real skin picture | no licence question; needs the human; optional |

## 3. The strongest examples and why [K, from memory; links from search, not opened]
- **The Last of Us Part II** (magazine.artstation.com 2020-06 art blast; gamesradar.com on its eyes): eyes with real cornea depth, wet lid edge and lid shadow; skin that changes gloss over 2 cm; faces asymmetric and tired. Hands grip with pressure.
- **Half-Life: Alyx, hands:** every finger closes until it touches; nothing floats. The proof that contact beats polygons.
- **Resident Evil 7 / Village, first-person hands:** tendons, nails, sweat, dirt under the nails, sleeve with a thick hem; the hand carries the scene.
- **The Exit 8** (automaton-media.com interview): one ordinary Japanese man, plain light, closed mouth, correct shirt, bag and phone. Believable because clothes and posture are right, not because of pores.
- **Red Dead Redemption 2, passers-by; Like a Dragon, crowds:** no two neighbours share face, build and shirt; hats, glasses, towels do half of the work.
- **Gran Turismo 7 / Forza, drivers behind glass:** hands follow the wheel, head leans before the bend; through glass it is movement and outline that convince.

**Bar in one sentence:** a stranger who breathes, blinks and holds the wheel, whom you would not recognise in the next car; and a hand you take for your own.

### What one sees at 1 m through a window at night
Simulated today: raster of `drive_m` and `ride`, side glass, `Tools/ftf_reference.py` state WalkingDark (`window.png`, upper row).
- 1 mm = 0.94 px at 1 m, 1.4 at 0.68, 1.95 at 0.48, 1.7 at 0.55 (own hands), 4.9 for a hand that holds the phone. One grain cell is 4.5 px high = 4.8 mm at 1 m.
- **Survives, in this order:** outline of hair, ear, nose, chin, shoulder; sleeve edge against the arm; bright shirt; hand on the rim; strap over the shoulder; glint in the eye and on glasses; the shadow under brow and cap. **Lost:** pores, weave, small folds, iris colour. So geometry of the outline, lids, ears, hems and contact comes before skin pictures.
- By day and in the lit bus (lower row) all of the face can be read at 0.5 to 1 m. That is where the figures fail today.

## 4. Today against the bar, worst first
File = picture in `/tmp/people/`; PP = `people_prepare.py`.

| # | Fault | Picture, place | What a sceptic says | Where it comes from |
|---|---|---|---|---|
| 1 | **No eyebrows** on five of seven figures; crumbs on the other two. No lashes | `fronts` all | "Burn victims" | PP `atlas`: brows get 64 to 213 px, their cut-out averages 0.09 to 0.34 against the limit 0.45: 0 to 1 % is drawn on man, youth, worker, taxi, busman |
| 2 | **One man four times.** Faces of man, youth, taxi, busman (25 to 64 years) differ by 0.6 to 1.2 mm on average (fitted, front of the face); woman and elder by 1.5; man against woman 2.8 | `fronts` 1 to 4, 8 | "Clones" | `mhdata.human`: only age, fat, height; `extra` targets never used |
| 3 | **Eyes are black holes.** Brightest eye white (106, 102, 96); no lid edge, no glint, no shadow | `fronts` | "Dolls", "demons" | PP `eyes.op` x 0.62, then AO x 0.75; smoothness 0.22; 25 to 94 triangles for both eyes |
| 4 | **Mouth is an open black slit** with torn corners, worst in `cycle`, `drive_f`, `drive_m`, `scoot` | `fronts` 4, 7; `heads3k` | "He is gasping" | probably `reduce_part`: it collapses the lip loop while the mouth cavity stays in the mesh |
| 5 | **Phone without a hand** | `Captures/ui_stress/tx2/1920x1080/phone_inhand.png` | "A menu" | never built |
| 6 | **Own hands are mittens:** edges 10 to 11 mm in the middle, up to 60; knuckles are corners, no tendon, no nail plate; straight thumb sticks out over the grip on the scooter | `fp` right, `hands2` top | "PlayStation 2" | budget 3,000 for both arms; one curl for all fingers (`rig.hand`) |
| 7 | **Hair is a helmet.** Hard edge on the forehead, no fade, 14-sided outline; on the woman and the elder it covers one eye; an 82-year-old wears a boy's fringe | `fronts` 5 to 7 | "Wig" | one shell from `short01..04, bob01`, reduced to 187 to 1,060 triangles |
| 8 | **Torn hems:** the shirt tail of `bus_bag`, `bus_phone`, `ride`, `taxi` ends in shreds and holes over the lap; hole in the elder's elbow | `crops` 4, 5; `bodies` | "Broken mesh" | `drape.py` + collapse without protected borders; cloth has no thickness |
| 9 | **Hands pass through the wheel:** the palm lies up to 15.8 mm deep in a rim of 16 mm radius, the ring of the fingers hangs open below; the thumb sticks out into the air | `sec`; `heads3k` 1 to 3 | "He does not hold it" | `wheel_hands`: offset, fixed curl, no contact test |
| 10 | **Seams at the wrists:** visible line and step in `ride`, dark hole in the cuff of `bus_bag`, stepped edge in `bus_f` | `hands3` 1, 5, 6; `crops` 1 | "Glued on hands" | hands cut out and reduced apart (repaired for `fp_*` only) |
| 11 | **Skin like clay:** one gloss for skin, lips, cloth, hair, shoes; colour brick red (taxi face mean 141, 73, 53) | `heads8k` 2 | "Rubber mask" | shader `_Glossiness` 0.22; `tone` multiplies each figure |
| 12 | **Facets:** outline of cheek, jaw, shoulder, cap and helmet made of straight pieces 20 to 40 mm long | `heads3k` | "Low poly" | 2,800 triangles, spread by area, not by outline |
| 13 | **Dead still** | all | "Mannequins" | static mesh, no vertex motion |
| 14 | **Traffic drivers wear no seat belt** (ride car, taxi and bus do) | `heads3k` 1 to 3 | "Not in Japan" | `vehicles_build.driver()` never calls `people.belt` |
| 15 | **Wrong season:** taxi driver in a black winter suit, tie, cap and gloves; bus driver, both women and worker with long sleeves in mid-August | `bodies` 2, 3 | "35 degrees outside" | `CHARS` |
| 16 | **Hats:** slit with skin between cap and visor, the skull pokes through the crown of the taxi cap; helmet is a bowl without strap, lining, rim | `fronts` 2, 3; `captop`; `crops` 6 | "A salad bowl" | PP `hat()` |
| 17 | **Collars lie like paper:** no fold thickness, corners torn, neck stands free | `heads8k` 1, 3 | "Cut from card" | collar pinned, then collapsed |
| 18 | **Knees and cheeks painted red**, knees like bruises (`bus_f`); print lines smeared on her sleeve | `bodies` 4; `hands3` 6 | "She fell" | source skin with painted light |
| 19 | **Phone screen does not light his face or hand** | `bus_build.py` 855 | "Sticker" | no second light in the vertex colour |
| 20 | **People vanish** at 13 to 17 m and 27 m | rule in `IwWorldBuilder.Traffic.cs` 622 | "Empty cars" | no LOD1 figure |

## 5. Build list, in order of gain
**Rebuild from nothing:** the player's hands, all heads (face, eyes, mouth, brows, hair), all hats, collars and hems, the atlas layout. **Keep:** the morph and weight reader `mhdata.py`, seat points and poses of `POSES`, FP_SEAT and the arm joints, `RideArms.cs`, `body_cut.py` for the joints, `_TopColor`, vertex colour meaning (r open, g tint, b cabin light), object names in the vehicles.

**B1. Stop the horror of the wrong kind (one day, all 13 poses).** Brows as own strip geometry with their own 256 px cells; eye whites to (190, 176, 162) before AO, AO on the eye only under the lid; lips closed and the cavity deleted; borders of cloth, lips and lids protected in the reduction; hair off the eyes; skin tones repaired; belts on `drive_*`. Faults 1, 3, 4, 8, 10, 14, 18 go here without a new budget.

**B2. The player's hands** (one right, one left, not mirrored in the details).
- Base: CC0 hand mesh with clean loops, scaled to the AIST means of men (183 / 83), subdivided and sculpted by code: tendons 1.5, knuckle valleys 4, veins 0.8, creases 0.4, nail as a plate (0.4 thick, own smoothness 0.65, cuticle groove).
- Hand to wrist **5,000** triangles, forearm 1,500, upper arm with sleeve 1,500: 8,000 per arm; the phone hand with forearm **8,000** (as `bars/items.md` asks: 7,000 to 9,000). No edge over 3.5 mm on fingers and knuckles, at least 14 sides per finger (20 for the phone hand), chord error 0.25 mm.
- Own sheet 2048 x 2048 for both: colour, and one map with normal x, y, gloss, cavity. Back of each hand 7 to 8 px per mm, palm 4.5 and forearm 2, both shared left and right. At 0.19 m the screen shows 4.9 px per mm, so this is enough (`items.md` asks 10: that would need a second sheet, +8 MB). Tan line, moles, two scratches, never the same left and right.
- Poses with a contact solver: each joint closes until skin meets the surface. Penetration at most 1.5 mm, gap at most 0.5 where it should touch, flat contact strip 6 to 10 wide per finger. Index finger one third more open, thumb over the front. Bars and grips: hand points of `bars/cycles.md` 5a (grip D 34).
- Poses: `fp_bike`, `fp_share`, one with two fingers on the brake lever (lever pull 14 deg exists in the code), `phone_hold`, `phone_scroll` (2), `phone_tap`, `phone_two_hands`. As separate meshes or 20 bones for the thumb only.
- Sleeve: hem folded, 0.8 thick, dark gap of 12, double stitch line as geometry groove 0.4.

**B3. Heads: twelve people, not seven** (6 men, 6 women; 20, 30, 40, 50, 60, 70+). Each = age + fat + at least eight face targets (cheek, nose, ears, jaw, lids, lips) + 1 to 3 mm asymmetry. Rule: mean distance between any two faces after fitting **at least 2 mm**, checked by a script (men today 0.6 to 1.2; man against woman 2.8). A general type, nobody's likeness.
- Close figure (ride car, taxi, bus: seen at 0.5 to 1.2 m): **14,000** = head, ears, neck 4,500; eyes and lid edges 500; brows and lashes 400; hair 2,600; hands 2,000; top 2,200; trousers 1,200; shoes 400; belt, glasses, watch 200.
- Traffic driver: **5,000** = head 1,700, eyes 150, brows 100, hair 900, hands 900, top 900, belt 100, legs 250 (nothing where dash and door hide it). Cyclist 7,000, moped rider 6,500 with helmet 900.
- LOD1 (own step at 4 m for drivers, 7 m for riders): 1,800. LOD2: 200, head, shoulders and arms as a dark shape in `Body_LOD1`; glass at 13 to 27 m must not turn black at the change.
- Eyes: ball with cornea bulge, iris picture 128 px (8 px per mm), pupil by scene, lid shadow as vertex colour, wet strip 0.7 high at smoothness 0.85. Every eye looks at something: road, mirror, phone, window; both eyes meet at that point.

**B4. Hair as cards.** Under-shell close to the skull with the scalp picture fading in, then 60 to 110 cards (close), 25 to 40 (traffic): cards 8 to 25 wide, three rows of depth, loose ones at hairline, neck and crown. One strand sheet 1024 for all: alpha, depth, strand direction, random value per strand; colour by property (black, dark brown, dyed brown, grey mix, white). Cut-out with coverage kept in the mip levels; light band shifted along the strand (two lobes, second one in hair colour). Cuts: short with side parting, short grey receding, clipped, bob behind one ear, tied back, short perm (70+), student cut. No hair over an eye.

**B5. Clothes with thickness, for August.** Garment as a pattern piece with a fold rim: inner side 15 to 25 deep at every opening, borders welded. `drape.py` at 4 to 6 mm cloth spacing with self-collision, borders pinned as loops; then reduction that keeps outline and folds (angle limit 12 deg). Tops: polo, tee, short-sleeved shirt (white, pale blue, work grey), blouse, school shirt; UV sleeves, towel, visor, bucket hat, cap with a real visor joint, half helmet with rim, strap and buckle. Drivers of taxi and bus in short sleeves; one of the two without cap and gloves.

**B6. Life in the vertex shader** (no script, no skinning): one more vertex channel (breath, lid, head, hand weight), phase and rate from the instance. Breath 3 to 5 mm at 0.25 Hz, blink 0.2 s every 2 to 6 s at random, head 1 to 3 deg with slow noise about the neck joint, driver's look to the mirror. Shadow pass moves too. Off beyond LOD0.

**B7. Shader `Iwatsuki/Person`:** gloss and cavity map; skin term (light wrapped by 0.25 to 0.35, red kept longest at the shadow line; the ear lets light through); F0 0.028 on skin, 0.04 else; cloth with a soft edge light; hair lobes; eye at 0.95. One extra texture read, still Forward, one pass per light, instancing and `_TopColor` stay. A second vertex light (cool, phone screen) on face, thumb and shirt of `bus_phone` and on the player's thumb.

**B8. Variation at run time.** Shirt colour (8 August colours), hair colour, skin tone +-6 %, glasses, mask, cap by property block or mesh choice when a pooled car is bound. Goal: among 26 vehicles no two equal (person, shirt) pairs within 60 m; the same person at most twice in 10 minutes of walk.

**Budgets**
| | Size, maps | MB with mips | Now |
|---|---|---|---|
| All figures, one sheet: 6 close faces 1024 x 512 (2 px per mm), 6 traffic faces 512 x 512, shared clothes, shoes, hats | 4096 x 2048 colour (DXT1) + 2048 x 1024 normal x, y, gloss, cavity (BC7) | 5.6 + 2.8 | 6.8 (seven atlases) |
| Weave detail (pique, twill, denim), 3,000 px per m, tiled | 512, three in one | 0.3 | 0 |
| Hair and brow strands | 1024 BC7 | 1.4 | in the atlas |
| Player's hands and arms | 2048 colour + 2048 map (BC7) | 2.8 + 5.6 | in the atlas |
| **Sum** | | **18.5 (+11.7)** | 6.8 |

At least 70 % of every sheet is used. One material for all figures (+1 for hair where cards need it): bus with four people 5 to 6 draws, today 9. Triangles: bus with figures +24 k while it is in LOD0; a street view with four near cars and one cyclist about +12 k.
Geometry: outline, lids, lips, ears, nostrils, nails, tendons, fingers, hems, collars, buttons over 8 mm, straps, glasses, hair cards. Picture: pores, creases under 0.4 mm, stubble, spots, weave, stitches, small folds.

## 6. Sceptic's checklist (D day, E evening, N night)
**Player's hands, 0.55 m (bike, scooter: bar straight, 35 left, 35 right) and 0.2 m (phone)**
1. Is there no corner in the outline of any finger, knuckle or wrist? (D)
2. Can one count four tendons or knuckles, and see nails with an edge and their own light? (D, E)
3. Do all four fingers and the thumb touch the grip, with no gap and no finger inside the rubber, at all three bar positions?
4. Does each finger bend differently? Do left and right hand differ in at least three marks?
5. Is the sleeve's end a folded hem with a dark gap and a thickness, from every look down to 80 degrees?
6. Is there no line, step or colour change at wrist and elbow?
7. Does a hand hold the phone, and do its colour and brightness change from lamp to dark? (N)

**Close people, 0.5 m and 0.7 to 1.2 m (ride car, taxi back seat, bus seats 1, 4, 6), D and lit bus**
8. Has every face two brows, a closed mouth, eyelids with an edge, an iris and an eye white?
9. Is there a glint in both eyes in evening light, and do both eyes look at the same point?
10. Does the face show at least three different glosses (forehead, cheek, lips)?
11. Would you guess each person's age within ten years? Is the 82-year-old clearly old?
12. Is the hairline soft, does scalp show at the parting, do single hairs break the outline?
13. Is any hole, shred, open edge or see-through spot visible in cloth, at cuffs, collar, lap, hat?
14. Do collar, hem and strap have a thickness? Does the strap press into the shirt?
15. Are there folds at crotch, elbow, armpit and belly that run the way the body pulls?
16. Does the chest move, does somebody blink within 10 seconds, without any jump?
17. Are the clothes right for 35 degrees and for the job?
18. Is any left half the mirror image of the right half?

**1.5 m, through the window of a car that stands or passes, D, E, N**
19. Do both hands lie round the rim, is there a belt over the shoulder?
20. At night at 1 m: can one tell hair, ear, nose, shoulder and sleeve apart, and is it a person in half shadow, not a black card and not a glowing face?
21. Do two neighbouring cars have different people (face, hair, build and shirt)?

**5 m and 25 m, D, E, N**
22. Is every moving car driven by someone at 5, 15 and 25 m, without a visible change at a detail step?
23. At 5 m, can one tell man, woman, old, young by outline and posture alone?
24. At 25 m, does the cyclist's outline show neck, elbow and bag, no doll?
25. Do ten people in a row on the walk look like ten people?

**Measured limits**
| Limit | Value | Today |
|---|---|---|
| Brow area that passes the cut-out | at least 60 % | 0 to 31 % |
| Mean distance between any two faces, fitted | at least 2 mm | 0.6 |
| Brightest eye white in the picture file | 180 to 210 | 106 |
| Rim or grip inside a hand | at most 1.5 mm | 15.8 |
| Longest edge on fingers of the player / chord error | 3.5 mm / 0.25 mm | 60 / about 2 |
| Open borders of a figure outside sleeve, leg and neck openings that are turned in | 0 | many |
| Texture density: player's hand / face at 0.5 to 0.7 m / traffic driver's face / clothes close | 7,500 / 2,000 / 1,000 / 450 px per m plus weave | 1,100 / 730 to 840 / 340 to 790 / 270 to 460 |
| Used share of each sheet | at least 70 % | 35 to 51 % |
| Vertex motion: jump between two frames at 60 fps | under 0.5 mm except lids | none |
| `check_figures.py` | ALL PASS, own body never nearer than 0.4 m (phone hand excepted) | |
| Faces in evening light: skin mean, 1.5 m from a lamp | 60 to 130 of 255, never the brightest thing in the car | not measured |

## For the lead
1. **Phone hand** (with `items`): build it, and decide world or overlay from two test pictures. Largest screen time of this family.
2. **People in trains:** none exist. A passing lit train without passengers may be wanted in this game. Do not add any without the owner's word.
3. **C# to change:** mesh choice per pooled car and its property block (`IwVehicleRig`, `Bind`), LOD1 figure (`IwWorldBuilder.Traffic.cs`), 4096 limit for one sheet (`IwImportRules.cs`), one material name instead of seven.
4. **Bus budget:** `bars/bus.md` counts 103 k with the present 32 k of figures; four people at 14,000 make it about 127 k. Fallback: 10,000 each.
5. **MetaHuman** only if the owner asks (licence not CC, hard rule 3).
6. **Studio:** needs seat-eye and window views of every pose, with vehicle, wheel and glass. Without them nobody can judge this family.
