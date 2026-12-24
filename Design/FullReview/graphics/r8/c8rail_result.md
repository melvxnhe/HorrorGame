# c8rail: stations, trains and tree bark (rows FR-740 to FR-749)

Base `d93bfb21` with the packages c8light, c8street, c8cafe, c8day. No Unity, no bake. The station numbers come from the real builder run outside Unity (all four station scenes, before and after),
from the light probes of the present bake (read only) and from the pictures; the train numbers are calculated from the critic's measurements.

| Fault | Cause | Change | Proof | Row |
|---|---|---|---|---|
| C8I-1 black drinks machine in the hall | two light probes stand in its body and bake black | `ClearOfSolids`: no probe in or 3 cm beside a solid box of the station; test in RailTests | light at the middle of the things, evening (night): hall machine 3 -> 62 (1 -> 34), island machines 68 -> 114 and at Higashi 39 -> 103, Higashi poster case 1 -> 66, bins 2 -> 57, van 6 -> 25, both kiosks 11 -> 30 / 34 | FR-740 |
| C8I-2 yellow rectangle that moves | hanging sign in the picture of the hall's reflection probe | the exit, gate and stair signs of both halls are not in these pictures | flags set on their renderers only | FR-741 |
| C8I-3 ceiling at the stair foot, both stations | lamp 15 cm under a beam, shadow near plane 0.2 m | near plane 0.05 m, a tube fitting over the lamp | four lamps: beam at 0.150 m, fitting at 0.053 m, nothing else in its place | FR-742 |
| C8I-4 map brighter than the name, letters run together | same light for all cases; 40 px between the letters | map at 0.55; 84 px | free space between letter 2 and 3: 47 -> 91 px, median of the picture 160 -> 161; the other 40 signs unchanged | FR-743 |
| C8I-5, C8J-2, C8J-5 weeds | one light point for a whole mesh; dry picture on low cards | three tufts out; the row before the shops at the wall and only before closed shops; dry ones from 0.55 m on | Iwatsuki -24 triangles, Higashi -56, the other tufts keep their places | FR-744 |
| C8I-6 pale strip, C8T-4 ring with corners | slot narrower than a light texel; 10 x 4 | machines 1 cm apart (platform 1 and plaza); ring 13 x 3 | 78 triangles a ring instead of 80 (14 x 4 as proposed: +32 a ring, up to 1,700 a car; `n_front` with 99,000 triangles sees six cars) | FR-745 |
| C8J-1 dead machine a white sheet; telephone box | pane of 0.92 smoothness before black | goods and buttons without light behind a dull pane; the box has its lit header in the evening | materials only | FR-746 |
| C8T-1 standing train far brighter than the ride | glow of the room | 0.45, not the lamps, not the floor | evening, before -> after (ride): ceiling 231 -> 118 (77), wall 177 -> 99 (91), door 115 -> 67 (68), seat 53 -> 35 (32) | FR-747 |
| C8T-3 walls as orange sheets; head lamps hardly on the track | even light on three far walls; strength | three rows in `PALE`; white lamps x 2 at night | walls 44 / 36 / 39 -> 19 / 16 / 21, lamps the same; track 3 to 6 m and 15 to 30 m ahead x 1.3 (about 17 -> 22) | FR-748 |
| trunks like smooth tubes (critic's first "better") | bark picture with a spread of 3 of 255, no relief | new picture and relief, same mean colour | spread 3 -> 20; trunk in lamp light, night and sun over all its sides: +0.4 to +0.5 % | FR-749 |

## Left as it is

- C8J-3 (a light line of 2 texels over one dark window at Higashi, severity 4): the cause is not proven (bleeding or real light), the place of the chart comes from the packer of `IwLightmapUv` that all station meshes share. Not worth it.
- C8J-4 (slats of a blind): the critic says leave it; nobody was in this mesh.
- C8T-2 stays, as told. A weak glow of the telephone box's glass (critic's "better"): not done, the lit header should be enough; look first.
- 18 probes of Iwatsuki that are black in the evening bake stay: those looked at stand under the stairs, where it is dark, one at (-19.5, 3.9, 3.25) under the canopy where no box is. No prop of the table above takes its light from them.

## Cost and walk means

Iwatsuki 43,914 -> 43,926 triangles, Higashi 61,097 -> 61,077 (evening); two small renderers more per station; the same number of lamps, Mixed overlap 2 and 3 as before. No other light UV moves: apart from the weeds
no light chart changed. One new texture, `Nature_Bark_Normal.png` (512 px, about 0.35 MB); the colour picture keeps its size. In a town player the trees keep their tangents now (8 bytes a corner, `IwMeshTrim`).
Walk means of the town: only the bark reaches them, less than 0.01 evening and night.

## For the integrator

Lines in files of others: `nature_textures.py` (`bark`), `nature_lib.py` and `nature.json` (one line each), `RailTests.cs` (one test).

All pictures are made and committed; `station_art`, `nature` and `lamp_fittings` need not run. Order as in `Tools/rebuild_all.sh`:

1. `reimport`, `materials` (relief of the bark; it must be done before the rail scenes). The town needs nothing else for this package: no new bake, the mean colour of the bark is the same.
2. `rail_iwatsuki_evening`, `rail_iwatsuki_night`, `rail_higashi_evening`, `rail_higashi_night`, `rail_train` (all six scenes, full bake; they also write the atlas and the meshes of the trains).
3. `tests` (RailTests: new line "no light probe inside a solid thing").
4. `rail_pictures`.

Needs the bake: FR-740, FR-741 (reflection probes), FR-742, FR-745 (machines). The others are materials and pictures and would show without it.

Look at after the bake:

- `passage_enter`: the machine in the hall is white, no yellow on the floor. `n_vending`, Higashi `vending`: the machines on the islands are clearly brighter than before; if too bright, that is their true light, not a fault of the lamps.
- the ceiling over the stair foot at both stations: soft shadow of the beam to both sides, no hard front edge, no white spot.
- `n_aboard` against `bench`: the standing train should be close to the ride, only the ceiling half as bright again. If its windows look too weak from the platform (`n_train_side`, `n_front`): `RoomGlow` 0.55.
- `n_front` night: a lit piece of track before the train. If still too weak: `HeadAtNight` 3.
- `dark_shop`: goods faintly behind dull glass; colour `Hi_VendOff` 0.6 is the one number to turn.
- plaza trees and, in the town, `spawn_mound` and `gr_willow`: ridges visible within about 5 m, no glitter farther away.
