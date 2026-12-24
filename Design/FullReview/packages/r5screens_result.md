# Repair package r5screens: result (review round 5: R5U-1..4, R5C-2, R5G-2, R5G-3, R5H-2, R5H-3)

Branch `fr/r5screens`, base 194a6c4e, local. **No Unity test, assembly, player or bake was run** (build brief): the new test rows are compiled only. Done here:
compile check 12 x ok, `check_secrets.py` OK, `check_credits.py` and its selftest OK, `phone_box.py` run. DECISIONS FR-530 to FR-535.

| Finding | Cause | Change | Proof / row that fails on the old state |
|---|---|---|---|
| R5U-1 digits under the app icons | painted once in `PhoneUiBuilder` | `PhoneController.WriteDockKeys`: `KeyLabel(App1..4)`, empty with a pad; after every rebind and change of device. Box 102 units, down to 14.5 | PhoneTests, 2 rows "(R5U-1)"; UiStressTest `phone_longkeys` |
| R5U-2 inspect view, taxi list | listened to `DeviceChanged` only | both also hear `GameSettings.Changed` | GameplayTests and TransitGameTests, 1 row each "(R5U-2)" |
| R5U-3 prompt box | 320 units, no wrap | 480, 350 beside the phone in the hand; a longer line breaks at its last gap of three spaces into a second row (`GameHud.WritePrompt`) | measured with the font assets: default keys at most 318; taxi line with Numpad Enter 386; bench line with arrow keys 600. GameplayTests, 3 rows "R5U-3"; 7 UiStressTest pages `*_longkeys*` |
| R5U-4 spelling | - | "section express" on board as on the platform (`RideController.AboardEn`); "iced café latte" | RailTests and GameplayTests, 1 row each |
| R5C-2 lamps turned on in the closed café | `_Late` was worn by the open slot only; `IwRoomLamps` used `openLook` for the open café only | the closed slot of a body on a wall switch wears `_Late`; a mirrored lamp with `follow` takes `openLook`. The sensor lamp's body wore `_Late` already, its mirrored picture did not. Exit signs, insect lamp and standby keep their value | assembly check "(R5C-2)", GameplayTests row "R5C-2" (reads `_IwLampColor`) |
| R5G-2 plate in the phone box | fixed text | 人形博物館前 第 4 号; atlas drawn again. The generator stops when the plate does not name the nearest place of `places.json` (19 m) | the generator reproduced the old atlas bit for bit; the new one differs only inside the plate (about 208 x 30 px). With the old text it exits with 1 |
| R5G-3 edges in the glass hall | metres per texture out of `ddx` / `ddy` times up to 22 m | rounded to half a metre. **Not to 5 cm as proposed** | see below; no row possible without a GPU |
| R5H-2 machine path, first name | - | `python3 -I Tools/...` in five CREDITS rows, "the owner" in `rides.json` and in one tooltip of `GamePlayer` (tooltips are in the player's assembly) | `check_credits.py`: 5 FAIL on the old CREDITS.md; selftest case |
| R5H-3 credits page | written for the Look Lab | MakeHuman and its authors, "Evening Road 01 (Pure Sky)"; without the two skies and the furniture. The built-in short text, too | `check_credits.py` new block `works`: 20 FAIL on the old page; 4 selftest cases; MenuTests row "R5H-3" |

R5G-3 in numbers (float32 simulation of the derivatives, wall up to 22.5 m, 0.2 to 60 m away, 1080 and 2160 rows): scale off by up to 0.05 at 0.3 m (1080) and 0.14 at
0.2 m (2160), so a step of 0.05 jumps to a wrong scale: 5 % of the pixels at 0.3 m sit 0.35 m sideways, 1.4 % at 0.5 m; at 2160 rows up to 43 %. A step of 0.5 is exact in
every case. All users of the material (`b_condo_tower`, `b_station_p12`, `b_hall_p9`, `b_museum_p10`) have 3.0 m per texture, measured on the FBX. The direction of the ray
is off by about 1 cm at most at 3.5 m depth and stays as it is. Simulated, not seen in Unity.

Look Lab art in the game, by a guid search: only Grass004 and PaintedPlaster017 (Metal009, which the finding lists, too, has no user outside the Look Lab). Both are covered by
the ambientCG line.

## For the integrator, in this order

1. Merge. Unity imports the two pictures `Streets_Fill_PhoneHeader_Color / _Emission.png` (LFS) and the shader by itself. No material and no bake is needed; `streets_fill.py` need not
   run (same cells).
2. `GameAssembler.AssembleAllBatch`. **Needed for R5C-2** (materials in the night scene). It also writes the wider prompt box and dock keys into the scenes; these work without it, at run time.
3. Each in an Editor of its own: PhoneTests, GameplayTests, TransitGameTests, RailTests, MenuTests, UiStressTest (look at the seven `*_longkeys*` pages).
4. `python3 Tools/check_credits.py` and `--selftest` (part of `verify_all.sh`).
5. By eye: glass hall of the museum from 0.5 to 1.5 m near an end of the wall; the plate in the phone box; night, café closed, kitchen light on.

## Left as it is

- The bench's toast "Next: 18:20 Local for Kashiwa" keeps the capital: it is the timetable's notation, not a sentence.
- The bicycle's "Back out" line stands for 2 s and is written with the keys of that moment; a rebind in those 2 s would not change it.
- German key names longer than "Numpad Enter" end in "..." under the dock icons.
