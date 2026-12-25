# Bar: `cars` (parked cars, driving cars, ride car with cabin)

Written 2026-12-25 against main 963b7cb4. Sizes in mm unless a unit stands there. **s** = station, measured from the front bumper backwards; **z** = height above the road; **y** = half width.
How sure a number is: **[R]** measured in the repository today; **[D]** measured by me on makers' dimensioned three-view drawings or read in their data sheets (for proportion only: no shape is copied);
**[P]** read on a page; **[K]** my trade knowledge or design choice, no page opened. The session's page budget ran out before the end: links marked "unread" were only search hits. Check a [K] once before modelling from it.

**In one sentence:** the bodies have the wrong proportions (the tall wagon, 34 of 75 cars, has its windscreen at 40 degrees instead of 59 and its belt 13 cm too low; the truck's front wheel is 33 cm off), so no texture can save them: **all six bodies, the wheels, the lamps and the ride cabin are
rebuilt from nothing in a new generator file**; the names, slots and formats of section 7 stay.

## 1. What exists

75 parked cars [R]; 34 of them are the same tall wagon. Colours: White 19, PaleGreen 11, Silver 9, PinkBeige 9, Black 8, PaleBlue 8, Cream 7, DarkBlue 4. 9 stand within 6 m of the two walk routes, 13 within 12 m; the player can walk up to
every one (box collider), so 0.3 to 0.5 m from the paint is possible everywhere. The two stations place four of the kits again (`StationBuilder` TownKit).

| Asset (`Assets/Iwatsuki/Art/Streets/Kit/`) | LOD0 / LOD1 triangles, materials [R] | Placed | How near, screen time (guess) |
|---|---|---|---|
| `Prop_KeiCar`, `_T2` (tall wagon) | 12,620 and 12,780 / 2,174; 6 / 5 | 17 + 17 | 0.4 m possible, 3 to 8 m usual; in view on most of every walk |
| `Prop_KeiCar_B`, `_B2` (height wagon) | 12,158 and 12,382 / 2,064; 6 / 5 | 10 + 3 | same |
| `Prop_KeiCar_Van` | 12,420 / 1,980; 6 / 5 | 4 | same, work yards |
| `Prop_KeiCar_Truck` | 8,812 / 1,638; 5 / 5 | 4 | same, the bed is looked into from above |
| `Prop_Minivan`, `_2` | 14,716 and 14,428 / 2,510; 6 / 5 | 6 + 5 | driveways, car parks |
| `Prop_Car_Hatch`, `_Hatch2` | 13,334 and 13,558 / 2,346; 6 / 5 | 3 + 6 | same |

| Driving (`Assets/Iwatsuki/Art/Traffic/`) | Body LOD0 / 1 / 2; one wheel LOD0; driver [R] | Pool | How near |
|---|---|---|---|
| `Veh_KeiTall`, `Veh_KeiHeight` | 10,156 / 1,742 / **20**; 600; 2,800 and 9,758 / 1,632 / 20; 656; 2,797 | 7 + 6 | pass at 1 to 3 m in lanes without pavement, stand at lights and the level crossing |
| `Veh_KeiVan`, `Veh_KeiTruck` | 9,636 / 1,548 / 20; 696; 2,849 and 5,896 / 1,074 / 20; 696; 2,849 | 4 + 3 | same |
| `Veh_Minivan`, `Veh_Hatch` | 12,028 / 2,078 / 20; 656; 2,800 and 10,934 / 1,914 / 20; 600; 2,797 | 7 + 7 | same |
| `Veh_KeiTall_Ride` | body 9,240 / 1,742 / 20; **cabin 6,160, 10 flat colours, no picture**; seated driver 9,036; glass, visor, glove lid, lamps | 1 | **0.3 to 0.8 m from the eye for minutes**: the nearest car surface in the game |

Pictures [R]: `Streets_CarDetail` 1024 + normal 512, `Streets_CarLamps` colour / normal / emission 512, `Streets_CarGrime` 256: about 3 MB. Paint: `Iwatsuki/Paint`, one smoothness (0.82) for the whole body, no mask, occlusion fixed at 1.
LOD switches [R]: parked 0.11 of the screen height (27 m for a kei), cull 0.012; driving 0.22 / 0.06 / 0.012 (13 m, 49 m).

## 2. How the real thing is built

### 2a. Class proportions [D] and what we have [R]
| | Tall wagon real | ours | Kei van real | ours | Kei truck real | ours |
|---|---|---|---|---|---|---|
| Front / rear overhang | 446 / 429 | 530 / 345 | 380 / 565 | 550 / 415 | **828 / 667** | **500 / 990** |
| Windscreen from horizontal, its base s | **59 deg**, 520 | **40 deg**, 620 | 52 deg, 331 | 53 deg, 380 | 54 deg, 122 | 66 deg, 0 |
| Belt (lower edge of side glass) | 1129 front, 1170 rear | 1000 | 1124 to 1184 | 1040 to 1050 | 1079 to 1202 | 985 to 1000 |
| Side glass height | 490 (140 of steel above it) | about 690 | 495 | about 750 | 430 to 550 | about 680 |
| Bow of the windscreen in plan (centre ahead of corner) | 195 at the base, 118 at the top | about 20 | about 130 | about 10 | about 155 | about 10 |

Ours in the other three: height wagon 34 deg, hatch 34 (belt 850 to 965), minivan 39 (belt 1030 to 1060): angles near the class, but no bow, flat glass, flat sides. Side leans in above the belt: tall wagon 7 to 8 deg, van 3, truck 10 to 11, hatch 15, minivan 8 [D, K]. Kei limit 3400 x 1480 x 2000, so every kei uses the full 1475: **sides are upright but never flat**: 10 to 15 mm crown over the door height,
widest at z 600 to 750, one shoulder crease, one lower feature line.

### 2b. The loft: numbers to type in
All six tables were lofted by me in a small software preview (3 views each): each reads at once as its class, nobody's model. Invented designs. Copy the block; change a number only with a picture that shows why.
- `LINE` = 17 points from the front lip over the bonnet and roof to the rear lip, each (s0, z0, s1, z1, r): centre line (s0, z0), start of the body corner (s1, z1), corner radius r. Names in order: F1 lip, F2, F3 bumper face, F4, F5 bonnet edge,
  F6, F7 windscreen base, W1, W2 windscreen top, R1, R2 crest, R3, T1 tailgate top, T2 rear glass base, T3, T4 rear bumper, T5 lip. Interpolate all five along the path length with a monotone cubic; hold a real break (radius 15 to 25) at F7, W2, T1, T2.
- Across: `n` = inward unit normal of the (s1, z1) line, y1 = Y(s1 + n r, z1 + n r) - r. For t = 0 to 1 from the centre: s = s0 + (s1 - s0) t^2.4, z = z0 - (z0 - z1) t^2.2, y = t y1. Then a quarter round of radius r into the side, then down to `SILL` on the side surface.
- `Y` = side surface: half width at the stations `S` (rows) and heights `ZS` (columns), through a smooth (C2) spline, clamped at W / 2 (the spline overshoots by up to 3). Add on top of it: the `SHOULDER` crease, 5 mm step, radius 10; a lower feature line at z 480 to 520 between the wheels, 4 mm deep, radius 30.
- `GLASS` = side windows, `DOOR_*`, `RAIL` = shut lines and sliding-door rail in side view (s, z), projected on the side surface; door tops run 12 outside the glass. `HEAD`, `TAIL` = lamp outline in side view. Round every corner: glass 30 to 50,
  doors 60 to 90 at the bottom, 25 at the top. Windscreen = F7 + 40 to W2 - 30, rear glass = T1 + 70 to T2 - 20 along the path, both to 94 % of y1. Check after lofting (+-1 deg): windscreen 59 tall, 45 height, 39 low, 52 van, 53 truck, 33 hatch, 41 minivan.
- Wheel and arch centres: s = FRONT_OVERHANG and + WB, z = TYRE_D / 2. Truck: `LINE` is the cab alone (T1 to T5 = its back wall at `CAB_END`, window there 919 wide, not the rear glass rule); the bed follows in 2d.
- Low kei hatch (`Prop_KeiCar_B2`, 1525 high): take `kei_height` and lower every z above 900 by 125 x min(1, (z - 900) / 600). `ZS` becomes 200, 350, 550, 700, 850, 990, 1180, 1375.

```python
T["kei_tall"]=dict(L=3395, W=1475, H=1790, WB=2520, FRONT_OVERHANG=450, TRACK=1305, TYRE_D=557, TYRE_W=155, RIM_D=356, ARCH_R=338, SILL=185,
 LINE=[(60,185,150,195,90), (20,270,95,275,110), (0,470,80,470,120), (12,760,105,760,120), (40,960,165,935,90), (230,1050,330,1000,70), (480,1100,650,1075,55), (640,1370,790,1352,45), (815,1655,930,1632,50),
  (960,1725,1060,1690,70), (1700,1768,1700,1722,80), (3130,1760,3130,1715,80), (3290,1712,3262,1680,70), (3345,1150,3300,1145,80), (3360,900,3310,900,80), (3395,560,3335,560,110), (3350,260,3280,270,90)],
 S=[300,860,1800,2700,3200], ZS=[200,350,550,750,950,1130,1400,1640],
 Y=[[668,705,722,726,706,690,660,625], [690,716,730,732,722,700,672,636], [694,720,735,737,730,708,682,646], [690,718,734,736,728,706,680,643], [672,706,724,726,716,694,668,630]],
 GLASS=[[(800,1140), (1035,1140), (1035,1605), (1000,1605)], [(1085,1140), (1730,1150), (1755,1622), (1160,1622)], [(1860,1152), (2610,1165), (2625,1625), (1880,1625)], [(2770,1185), (3040,1190), (3060,1300), (3040,1590),
  (2770,1600)]],
 DOOR_F=[(865,1080), (858,600), (870,300), (900,250), (1780,250), (1808,300), (1812,1100), (1850,1690)], DOOR_R=[(1812,250), (2560,250), (2640,330), (2700,520), (2702,1690)], SHOULDER=[(170,935), (860,985), (2700,1030),
  (3290,1045)], RAIL=[(2702,905), (3290,905)],
 HEAD=[(120,770), (400,800), (330,960), (140,935)], TAIL=[(3240,700), (3330,700), (3310,1330), (3250,1330)])
T["kei_height"]=dict(L=3395, W=1475, H=1650, WB=2460, FRONT_OVERHANG=490, TRACK=1300, TYRE_D=557, TYRE_W=155, RIM_D=356, ARCH_R=332, SILL=180,
 LINE=[(60,180,150,190,90), (18,265,95,270,115), (0,450,85,450,125), (15,700,115,700,130), (50,860,185,835,100), (320,965,420,925,70), (640,1020,800,995,55), (860,1255,1000,1232,45), (1120,1505,1230,1478,50),
  (1290,1590,1370,1552,70), (1800,1632,1800,1590,85), (2950,1612,2950,1570,85), (3150,1560,3115,1530,70), (3290,1060,3240,1055,85), (3335,860,3285,860,85), (3395,540,3335,540,115), (3350,250,3280,260,90)],
 S=[320,1000,1850,2700,3180], ZS=[200,350,550,700,850,1010,1250,1500],
 Y=[[664,702,722,724,706,684,650,610], [688,714,731,731,718,698,662,618], [692,718,737,736,724,704,668,626], [688,715,736,736,722,700,662,618], [668,702,724,724,708,684,644,598]],
 GLASS=[[(1120,1040), (1800,1050), (1815,1480), (1370,1470)], [(1925,1052), (2620,1070), (2610,1480), (1940,1482)], [(2700,1085), (2990,1120), (2900,1440), (2690,1470)]],
 DOOR_F=[(955,980), (950,560), (965,300), (990,250), (1840,250), (1862,300), (1866,1000), (1890,1560)], DOOR_R=[(1868,250), (2380,250), (2470,330), (2590,560), (2650,700), (2660,1540)], SHOULDER=[(190,840), (960,890),
  (2700,960), (3260,975)],
 HEAD=[(140,690), (470,745), (430,850), (170,830)], TAIL=[(3220,620), (3330,620), (3290,1050), (3190,1050)])
T["kei_van"]=dict(L=3395, W=1475, H=1890, WB=2430, FRONT_OVERHANG=390, TRACK=1305, TYRE_D=537, TYRE_W=145, RIM_D=305, ARCH_R=330, SILL=275,
 LINE=[(45,250,120,260,80), (12,330,70,335,95), (0,520,58,520,100), (8,860,75,860,100), (35,1040,130,1020,80), (150,1100,245,1070,60), (320,1150,450,1120,50), (520,1410,630,1388,40), (725,1675,820,1650,45),
  (870,1790,950,1745,80), (1700,1868,1700,1795,100), (3150,1872,3150,1800,100), (3290,1800,3262,1760,90), (3350,1175,3325,1170,60), (3362,700,3335,700,60), (3395,540,3345,540,80), (3385,310,3330,315,70)],
 S=[250,700,1500,2500,3200], ZS=[260,400,600,800,1000,1160,1400,1660],
 Y=[[690,712,724,724,714,700,684,668], [706,724,735,735,728,716,702,684], [708,726,737,737,731,720,708,692], [708,726,737,737,731,720,708,692], [700,720,733,733,727,715,703,687]],
 GLASS=[[(560,1165), (1370,1180), (1395,1610), (790,1610)], [(1530,1172), (2400,1172), (2400,1640), (1530,1640)], [(2520,1172), (3130,1172), (3130,1640), (2520,1640)]],
 DOOR_F=[(500,1130), (505,620), (700,620), (720,340), (1270,340), (1275,520), (1330,600), (1430,600), (1440,1100), (1445,1700)], DOOR_R=[(1455,340), (2380,340), (2445,420), (2450,1700)], RAIL=[(2450,900), (3230,900)],
  SHOULDER=[(210,1030), (520,1095), (2450,1110), (3260,1110)],
 HEAD=[(80,860), (210,880), (200,1050), (110,1030)], TAIL=[(3270,640), (3345,640), (3335,1120), (3270,1120)])
T["kei_truck"]=dict(L=3395, W=1475, H=1765, WB=1905, FRONT_OVERHANG=815, TRACK=1305, TYRE_D=537, TYRE_W=145, RIM_D=305, ARCH_R=350, SILL=300, CAB_END=1384,
 LINE=[(50,300,130,310,80), (10,380,75,385,95), (0,560,65,560,105), (12,860,95,860,105), (45,1035,160,1015,80), (85,1085,200,1052,60), (135,1120,290,1085,50), (330,1380,460,1358,40), (520,1640,620,1612,45),
  (640,1712,720,1675,70), (1000,1752,1000,1708,80), (1300,1758,1300,1714,70), (1368,1735,1362,1690,35), (1380,1350,1376,1350,30), (1384,1000,1380,1000,30), (1384,700,1380,700,30), (1380,420,1376,420,30)],
 S=[200,500,900,1200,1360], ZS=[310,450,650,850,1000,1100,1350,1620],
 Y=[[706,722,732,732,722,704,664,604], [716,731,737,737,730,716,672,608], [716,731,737,737,732,718,676,614], [716,731,737,737,732,718,676,614], [714,729,735,735,730,716,674,612]],
 GLASS=[[(430,1105), (700,1120), (1260,1175), (1275,1605), (650,1605)]],
 DOOR_FRONT_EDGE=[(250,1060), (250,600), (330,560), (500,520)], DOOR_REAR_EDGE=[(1130,520), (1200,480), (1300,470), (1335,560), (1335,1690)], SHOULDER=[(270,1000), (700,1040), (1370,1050)],
 HEAD=[(90,880), (300,905), (270,1010), (120,1000)])
T["hatch"]=dict(L=3950, W=1695, H=1512, WB=2550, FRONT_OVERHANG=800, TRACK=1480, TYRE_D=603, TYRE_W=185, RIM_D=381, ARCH_R=344, SILL=190,
 LINE=[(80,175,205,190,110), (22,250,130,255,150), (0,430,115,430,165), (16,640,170,645,130), (75,790,290,790,100), (470,925,610,890,80), (980,1020,1170,985,60), (1240,1195,1400,1165,50), (1560,1395,1690,1362,55),
  (1790,1472,1880,1428,75), (2250,1512,2250,1460,90), (3050,1478,3050,1424,90), (3520,1405,3470,1370,70), (3745,1080,3670,1070,85), (3850,900,3765,900,100), (3950,600,3845,600,150), (3890,270,3775,285,120)],
 S=[450,1250,2150,3050,3650], ZS=[190,330,480,640,790,950,1160,1390],
 Y=[[770,810,832,838,806,768,716,664], [780,814,829,833,826,794,730,668], [784,817,833,838,832,804,744,680], [784,822,842,847,838,806,740,668], [752,804,836,842,824,784,712,646]],
 GLASS=[[(1570,1010), (2270,1022), (2300,1412), (1900,1402), (1720,1270)], [(2365,1024), (3040,1050), (3070,1110), (2980,1400), (2385,1415)], [(3150,1085), (3400,1130), (3290,1330), (3110,1345)]],
 DOOR_F=[(1240,955), (1235,520), (1255,280), (1285,235), (2275,235), (2305,300), (2310,985), (2345,1450)], DOOR_R=[(2315,235), (2780,235), (2880,330), (2985,600), (3090,770), (3098,1010), (3010,1420)], SHOULDER=[(320,775),
  (1240,840), (2300,880), (3100,915), (3680,945)],
 HEAD=[(200,620), (600,750), (560,805), (300,770)], TAIL=[(3600,790), (3830,790), (3745,1060), (3640,1030)])
T["minivan"]=dict(L=4695, W=1730, H=1895, WB=2850, FRONT_OVERHANG=920, TRACK=1500, TYRE_D=652, TYRE_W=205, RIM_D=406, ARCH_R=375, SILL=190,
 LINE=[(75,180,190,195,100), (20,265,120,270,130), (0,520,105,520,140), (12,820,130,820,140), (45,1010,215,985,110), (420,1085,560,1045,80), (830,1135,1040,1105,60), (1130,1400,1310,1375,50), (1430,1665,1560,1632,55),
  (1680,1780,1770,1730,80), (2300,1866,2300,1808,95), (4200,1862,4200,1800,95), (4440,1805,4405,1765,80), (4560,1190,4505,1185,90), (4600,900,4545,900,90), (4695,590,4615,590,125), (4640,270,4550,285,100)],
 S=[450,1250,2300,3600,4350], ZS=[200,350,550,800,1000,1180,1450,1700],
 Y=[[790,828,850,850,822,800,760,716], [808,838,855,857,848,824,786,742], [812,842,862,864,855,834,798,756], [808,840,863,864,853,830,794,752], [784,824,850,851,838,814,776,732]],
 GLASS=[[(1180,1160), (1480,1172), (1490,1560), (1400,1500)], [(1555,1175), (2330,1188), (2360,1690), (1800,1680), (1590,1500)], [(2460,1190), (3300,1200), (3310,1700), (2480,1700)], [(3420,1202), (4250,1215), (4210,1690),
  (3430,1700)]],
 DOOR_F=[(1330,1100), (1322,600), (1335,300), (1370,245), (2370,245), (2400,300), (2405,1130), (2440,1770)], DOOR_R=[(2412,245), (3130,245), (3230,330), (3345,640), (3360,1780)], SHOULDER=[(230,985), (1330,1015), (3360,1055),
  (4500,1070)], RAIL=[(3360,930), (4480,930)],
 HEAD=[(150,820), (520,870), (480,980), (200,960)], TAIL=[(4430,800), (4570,800), (4540,1420), (4430,1420)])
```

### 2c. Construction common to all bodies
- **Shut lines.** Real gaps [P: published gap sheet, link below]: door to door 5, wing to door 5, bonnet to wing 6, bonnet to lamp 6, grille to lamp 4, lamp to bumper 3, wing to bumper 3, tailgate to side 4 to 5; left and right equal within 1. Model them so: gap 5 (bumper and lamp 3),
  hem radius 3 on both edges (three segments), depth 16, bottom dark with an 8 mm rubber lip. Never wider than 6, never a painted line. Every line ends in another line or in an edge, corners as arcs, no kink.
- **Panels.** Steel edge = folded hem, radius 1.5 to 3. Plastic bumper: radius 4 to 6, joins the wing in a slanted 3 mm line under the lamp; bumper skin lies flush with the body, it does not stand out. Roof: two drip mouldings 9 wide, 2 deep, half width 460 to 495 [D], black rubber,
  with the 4 square covers for a carrier; tall wagon and van: three to five pressed beads 37 wide, 5 high, 166 apart [D].
- **Wheel arches.** Opening radius per table; gap to the tyre 45 to 60 above, 30 in front and behind; lip: over a band of 45 the body turns out to half width W / 2 - 2 at both axles, then a 14 mm flange turned in; liner of dark felt or plastic 35 behind it, seen up to the strut. The tyre wall (TRACK / 2 + TYRE_W / 2) then stands 5 to 13 inside the lip.
  A sliding door and a rear door are cut by the arch line (tables). Sill: plastic cover or stone-chip paint 90 high, jacking notches at 700 and 2350, 3 drain slots.
- **Glass.** One closed curved surface with thickness at every open edge (4), set 3 to 5 behind the paint, never 13. Black ceramic edge 35 to 60 wide with a dot fade of 25 (three rows, dots 4 to 1); shade band at the top of the screen on some; rubber lip 8. Door glass: chrome or
  black strip with a wiper lip at the belt, black B-pillar film between the doors with 4 mm steps. Rear side and rear glass privacy (18 to 25 % light), front ones light green-grey (75 %). Rear glass: 12 to 14 defroster lines 0.8 wide, 30 apart, two side bars, aerial.
- **Lamps** (nearest thing to an eye the car has). Real depth: outer lens 2.5 thick following the body surface to 1 mm, housing 90 to 140 deep behind it, black or grey bezel, bowl or projector (glass ball diameter 60 to 65 with ring), park light, amber bulb in its own cell, aiming ribs, chrome with fine flutes;
  the lens is `IW_Car_Glass`, everything behind it geometry with one lamp slot. Tail lamp: red outer lens with inner optic ribs 4 to 6 apart, light guide or LED cells, amber and white cell, 3 mm bezel; no four-colour stripes. Side repeater in the mirror or wing.
- **Mouth.** Upper grille: real slats or bars 8 to 14 thick, 25 to 40 deep, black hole behind with radiator fins; lower intake 1000 to 1214 wide [D], mesh as alpha or geometry only in front of a dark box; tow-hook cover 45 x 45 in both bumpers; parking sensor caps diameter 18 on newer ones.
- **Plates.** 330 x 165, sheet 1.0, folded rim 5, signs raised 1.2, two bolts 210 apart, on a bracket 12 off the bumper; private kei: yellow with black signs; work kei: black with yellow; private car: white with green, work: green with white. Rear left bolt of a **registered** car (not a kei) carries the
  metal seal cap, diameter 30. Area and kana stay the invented ones of `streets_cars_textures.py`. Rear plate lamp: small white box 40 x 15 above it. No thick black frame.
- **Mirrors.** Housing 214 x 155 x 90 on tall wagon and minivan, 162 x 201 on the van, 207 x 207 on a tube arm on the truck [D]; two-part shell with a 2 mm line, foot on the door or in the quarter glass, mirror face set 8 in with a 3 mm rim, tilt 3 to 5 deg; folded: turned 65 deg about the foot, shell never cuts the glass.
- **Handles.** Grip bar 170 x 28 x 18 with 30 clearance over a dished cup 110 x 60 x 22, end cap with key hole on the driver's door; truck and base van: black flap handle 130 x 60.
- **Wipers.** Arm spindle with cap in the black cowl below the screen, arm (taper 22 to 10) with spring joint, blade with 3 bridges or flat blade 550 / 350 (hatch 650 / 400), rubber touches the glass (gap 0 to 1), parked 20 above the cowl, parallel to the screen's lower edge. Cowl with slots, washer jets. Rear wiper: one arm 300 with its cap
  through the glass or the tailgate.
- **Wheels** (parked and driving the same). Tyre: 48 segments round, section with side bulge (4 outside the rim), shoulder radius 18, four grooves 7 x 6 with sipes in the normal map, raised letters 0.6 with invented name and size, rim protector rib. Parked: ground patch 115 long, axle 12 lower, side bulge 5. Rim lip 12 deep:
  dish seen as depth, 4 nuts 19 on a 100 circle, valve 35, a balance weight, rim drop behind the spokes. Styles: full hubcap (7 to 9 vanes, clip gaps, 5 off the rim, one variant with a cap missing), black-silver steel with 8 holes and small centre cap, 14 to 16 inch alloy with real spokes 12 thick; behind them disc diameter 245, caliper, drum diameter 180 (in the body, section 7).
- **Underside** (seen under every kei at 5 m as a shape against the road): flat dark floor at z 190 to 230 with two rails, front beam, muffler 450 x 200 x 150 with seam and tail pipe diameter 38 ending 20 inside the bumper, tank, rear beam axle or leaf springs, plastic covers, liner edges. Nothing ends in the air; daylight between the wheels.
- **Inside through the glass** (at 1.5 m the eye always looks in): dash with top pad, hood and vents, wheel as a ring of 24 x 10 with airbag boss, seats with foam form (bolsters 40, seams, piping, pull-out headrest on two posts 10 thick; the rests are soft boxes, never hexagons), door cards, belt with buckle, console or walk-through, roof lining, sun visors, mirror with drive recorder.
  Things of use, one set per variant: tissue box, box of masks, parking permit on the dash, child seat, folded umbrella, towel over the seat, cushion, sun shade; van: shelves, cable drums, tool boxes, helmet; truck: clip board, work gloves, tin cans, rope.

### 2d. Per body: what differs
[D] numbers here are class sizes. The drawing of every face, lamp and hand must stay our own: beside photographs of the best-selling cars of the class nobody may name a model.

| | Tall wagon (`_KeiCar`, `_T2`) | Height wagon `_B`, low hatch `_B2` | Kei van | Kei truck | Compact hatch | Minivan |
|---|---|---|---|---|---|---|
| Year of the design, two faces | A 2013, calm: upright rounded-box lamp, one slim body-colour bar; B 2018, "custom": 95 high dark band from lamp to lamp, two projectors each | 2008, tear-shaped lamp, small mouth; `_B2` 2005, round-cornered lamp, chrome line | 2015, work car | 2014, farm truck | `_Hatch` 2011, big swept lamp; `_Hatch2` 2019, narrow LED lamp, larger lower mouth | `_Minivan` 2017, two-storey dark face with three thin bars; `_2` 2006, soft lamp, body-colour nose |
| Headlamp z, half width in to out, depth | 770 to 960, 425 to 700, 120 | 690 to 850, 380 to 690, 130 | 860 to 1050, 400 to 700, wraps 130 back | 880 to 1010, 420 to 705 | 600 to 805, 430 to 790, 160 | 820 to 980, 480 to 810, 150 |
| Lower intake z, width; front plate z | 285 to 470, 1120; 380 to 545 | 270 to 420, 1000; 400 to 565 | slots 464 to 730, 759 wide [D]; plate 259 to 439 [D] | slot 480 to 560, 700; 380 to 545 | 230 to 430, 1100; 300 to 465 | 240 to 440, 1240; 330 to 495 |
| Tail lamp | upright on the corner post z 700 to 1330, 95 wide | upright z 620 to 1050, 110 wide | small, upright z 640 to 1120, 80 wide, hard plastic; round reflectors in the bumper | box 210 x 96, z 502 to 598 under the bed [D] | wedge z 790 to 1060, 230 wide, wraps 190 | upright z 800 to 1420, 150 wide; `_2` low block to 1150 |
| Tailgate, rear plate, glass | cut z 520 to the roof, bumper horns rise to the lamps; plate z 640 to 805 in a 25 deep niche; glass half width 610, z 1170 to 1640 | cut z 600; plate 690 to 855; glass half width 580 | cut z 580, full width; plate 331 to 504 in the bumper [D]; glass half width 672 [D], z 1195 to 1690 | bed gate; plate 410 to 577 [D] | cut z 640; plate 760 to 925 (`_2` in the bumper, 330 to 495); glass half width 560 at the base | cut z 600; plate 700 to 865; glass half width 690 |
| Bonnet: front edge z; half width front, back; back edge s at the centre | 945; 610, 660; 470 | 880; 600, 655; 630 | service lid 1000; 560, 600; 310 | service lid z 890 to 1030, half width 560 | 800; 640, 700; 960 | 1000; 640, 690; 815 |
| Line bumper to wing: from the lamp's lower rear corner to the arch at (s, z); rear bumper: arch at (s, z) to the tail lamp's lower corner | (330, 594); (3090, 594) | (370, 587); (3070, 587) | (270, 575); (2940, 575), then level at 580 | level at z 640 to the door edge; no rear bumper: steel bar 60 high | (660, 615); (3490, 615), top level at 700 | (780, 674); (3910, 674) |
| Bumper paint | body colour, black lower 60 | body colour | **grey-black grained plastic** on the base van, white upper steel | white upper, black lower 110; steel corner step | body colour, black diffuser 90 | body colour, one chrome strip |
| Doors | front 850 to 1808, slide 1812 to 2702, rail z 683 to 716 hidden under a cover; handles side by side at the B line, z 996 [D] | four hinged, handles at 1700 and 2470, z 830 | front 500 to 1450, slide 1455 to 2450, open rail slot z 820 to 910 [D] | two, black sill step | four hinged, z 800 | slide with electric handle; rail under the rear glass z 930 |
| Wheels | A hubcap 14; B black-silver alloy 14 | `_B` hubcap 14; `_B2` 145/80R13 (diameter 562) on steel, one hubcap missing | steel silver 12, small cap | steel 12, mud flaps 250 x 280 | hubcap 15; `_2` alloy 15 | alloy 16; `_2` hubcap 15 |
| Own silhouette parts | fin aerial, no spoiler board: roof edge that ends in a 60 deep lip with the third stop lamp in it | short rod aerial (300, tilted), small lip | two rack bars with ladder and pipe tube (3000) | guard frame, bed, hooks | roof lip, wiper | aerial fin; corner pole on `_2` front left, round helper mirror on `_2` left wing |

**Tyre and rim profile to lathe** [K] (R = TYRE_D / 2, q = RIM_D / 2, h = R - q, W = TYRE_W; pairs of radius and half width): bead (q - 4, 0.40 W), flange contact (q + 14, 0.45 W), (q + 0.35 h, 0.495 W), widest (q + 0.52 h, 0.505 W), (q + 0.80 h, 0.47 W), shoulder (R - 9, 0.42 W), (R - 2, 0.37 W),
crown (R, 0.18 W), (R, 0); protector rib 2 high at q + 22. Rim: lip (q + 16, 0.455 W) with a 3 mm round, inner lip (q + 3, 0.42 W), drop (q - 18, 0.25 W); disc face 22 inside the lip at the hub (steel), 8 (alloy); hub hole diameter 57.
**Lamp interior** [K], from the lens inwards: lens 2.5, air 12 to 25, bezel (satin black, 8 wide), main optic centred at 60 % of the outer part: projector ball diameter 62, 45 deep, in a chrome ring of 78, or a free-form bowl 150 x 110 x 70 with 9 vertical facets and an H4 bulb with cap; park light diameter 12 in a corner; amber cell 70 x 60 with a ball
bulb; floor of the housing dark. A lit lamp must show the optic brighter than the bowl, the bowl brighter than the bezel.

**Truck bed** [D]: inside 1940 x 1410 x 285, floor z 660, s 1425 to 3371, gate top z 943. Gates of double sheet 32 thick with 5 pressed fields, top rail diameter 28 folded, 3 hinges a side, corner latches with lever and hook, rope hooks (rod 10) every 380 below the rail, floor with ribs 30 high 90 apart and wood or rubber mat; flat bed without wheel boxes. Guard
frame 1276 wide to z 1790, two uprights, mesh or bars in front of the cab window (919 x 260, z 1361 to 1621). Below: ladder frame 110 high, tank 40 l on the left, battery, air filter, spare wheel, leaf springs of 4, propeller shaft. The front wheel sits under the seat: the arch cuts the door's front lower corner. Load: rope coil, two crates, folded blue sheet,
hoe and shovel, tied; soil crumbs in the ribs.

### 2e. Cabin of the ride car (`Veh_KeiTall_Ride`), seen at 0.3 to 0.8 m
- **Dash.** From the screen base (s 500) back to s 1180: top pad z 1010 to 1050 with grain and a stitched line, tray in front of the passenger 380 x 180 x 60, glove box 420 x 190 with 3 mm gap and latch, four vents with 5 real blades and thumb wheel, centre screen 9 inch with bezel and dust, climate panel with 3 knobs 38 thick and knurling, hazard key, gear lever in the dash
  with gate letters, cup holders, 12 V socket. Meter: round speed dial and small display behind a clear window, hood 40 deep.
- **Wheel.** Radius 185, tube 32 x 26 oval (keep 16 mm radius where the hands lie), three spokes with keys, boss with an invented mark, stalks both sides (indicator right, wiper left: Japanese car), column shroud with key slot.
- **Seats.** Bench-like front seats: cushion 500 wide, side form 35, two fabrics (weave 1.2 mm in the normal map, 1500 px/m near), welt seams, belt slot, arm rest, headrest posts; sag 8 in the driver's cushion. Belt 47 wide, 1.2 thick, weave, buckle red key, height adjuster with cover on the B-pillar.
- **Doors.** Card in three materials (hard grain, fabric insert, soft arm rest), pull cup, inner handle chrome 90, window keys, speaker grille diameter 160, pocket with a bottle, sill plate; A-pillar trims with grip, tweeter; the A-pillar is double with the quarter glass (GLASS row 1).
- **Glass and roof.** Shade band, dots, mirror 230 x 60 with stalk, drive recorder with cable, inspection sticker at the upper corner on the driver's side (rule since 3 July 2023 [P]); visor 330 x 150 x 14 with label and mirror lid; lining with fine weave, roof lamp 120 x 60 with 3-way switch, grab handles, seams at the pillars.
- **Life.** Dust on the dash top (August sun), finger marks on the screen, tissue box with cloth cover, key ring charm, receipt in the tray, parking stub, scuffs under the glove box, worn shine on the wheel at ten to two, sand in the foot mat. No clean colour field larger than 200 x 200.

### 2f. Ageing [K]; which car gets which age
| Age | Outside | Inside, trims |
|---|---|---|
| 5 years (`_T2`, `_Hatch2`, `_Minivan`) | clean; stone chips 1 to 3 on the bonnet edge and lower doors, fine wash marks, dust below z 350, water spots on the roof, brown brake dust on front rims | dash pad dusty, shiny wheel; black trims still dark |
| 10 to 15 years (`_KeiCar`, `_B`, `_Hatch`, `_Van`) | lamps milky and yellow from the top edge down, black plastic greying in streaks below mirrors and cowl, dark run lines from mouldings, handles and tail lamps, scrape on the left rear corner and left sliding door (gate posts), one dent of diameter 90, touch-up dots, polished cup behind the handle | faded cloth on the sun side, cracked dash pad, sagged seat |
| 20 years (`_B2`, `_Minivan_2`, `_Truck`) | clear coat peels in islands with white rims on roof and bonnet, paint chalky, rust at rear arch lips, sill ends, tailgate hinge and lower door hem; truck: rust under the bed edge, at hinges, hooks, guard frame feet and the bed floor (rubbed bright by loads), gates dented outwards | cap missing, moss in glass rubbers, cobweb at the mirror |
| 40 years | not in use here; no asset |  |
Stuck on: learner's and senior's marks (magnets), permit number in the screen, dealer-free plain sticker, reflective tape on the truck gate; van: invented firm name on the doors, letters 60 high, a ghost of older letters below. North-shaded cars get pollen film and leaves in the cowl.
Sources: [tall wagon data](https://www.honda.co.jp/Nbox/common/pdf/nbox_spec_list.pdf), [its three-view drawing](https://www.honda.co.jp/factbook/auto/nbox/201708/P26.pdf), [kei van drawing](https://www.subaru.jp/sambar-van/specification/docs/specifications.pdf),
[kei truck drawing](https://www.subaru.jp/sambar-truck/specification/docs/specifications.pdf), [truck bed](https://www.suzuki.co.jp/car/carry/capacity/), [gap sheet](https://lrman.ru/en/range_rover/3/carcass/geometry/gap_dimensions_and_profiles), [sticker rule](https://www.watch.impress.co.jp/docs/news/1510795.html),
hatch and minivan data: links in `Tools/world/upgrade/RESEARCH.md` 1.1. **Unread, check once:** [kei size rules](https://cobby.jp/smallcar-size.html), [plate drawings of the ministry](https://www.mlit.go.jp/common/001478829.pdf), [rust of kei trucks](https://motor-fan.jp/article/1458701/), [clear coat peeling](https://car.rakuten.co.jp/magazine/articles/2023/repair40/), [yellow lamps](https://kuruma-news.jp/post/155249).

## 3. The strongest examples and why they are strong
- **Gran Turismo 7** ([about 500,000 polygons a car](https://gtplanet.net/gran-turismo-7s-car-models-use-500000-polygons-each), title read only): the reflection runs over all panels as one line and breaks only at shut lines; lamps have depth. That is surface quality, not triangle count: with 30,000 triangles the flow can be the same if normals are right.
- **A kei-size Japanese hatch for Unity** ([80.lv](https://80.lv/articles/creating-toyota-starlet-in-maya-substance-3d-painter-unity/), read): crease sets, lamp lens as a double shell (one refracts, one reflects), own paint shader with clear coat. Closest to our case; take the lens idea.
- **AAA vehicle practice** ([80.lv](https://80.lv/articles/modeling-vehicles-for-aaa-games/), read): start at the wheel arches, check every view against a true side drawing, model for the camera that exists, LODs by the distance at which they are seen.
- **Ghostwire: Tokyo** ([talk](https://www.unrealengine.com/developer-interviews/ghostwire-taps-into-the-charm-of-tokyo-to-deliver-a-compelling-experience?lang=en-US), unread; judged from memory): white kei vans and trucks read at once by their proportion alone, wet paint carries the street's lamps. [Simplygon's vehicle LOD article](https://developer.microsoft.com/en-us/games/articles/2025/12/level-of-detail-vehicle-models-simplygon/) (unread): silhouette first, then materials.
- Common to all: (1) correct class proportion, (2) curved sides with one controlled crease, (3) three clearly different smoothness levels (paint 0.9, satin plastic 0.45, rubber 0.25), (4) lamps with depth, (5) wheels that fill the arch, (6) a dark, detailed gap between body and road.

## 4. Today against the bar, worst first
Pictures: D = `Captures/world/unity/Iwatsuki_Day/views/Iwatsuki_Day_day_WalkingLit_gr_parked_cars_960x540.png`; S = `.../Iwatsuki_Day/scooter/*sc_port_b_1920x1080.png`; I = `*sc_port_c*`; in `Captures/world/upgrade/` (unfiltered): F = `vehicles_front34_r3.png`, R = `vehicles_rear34_r3.png`, X = `vehicles_details_r3.png` and `vehicles_side_r2.png`. Lines: `streets_cars.py`.
| # | Fault (what a sceptic says) | Picture, place | Comes from |
|---|---|---|---|
| 1 | "That is no Japanese kei car, it is a box with a wedge": tall wagon screen 40 deg instead of 59, belt 13 cm low, side glass 20 cm too high; no bow in plan on any body | F, tall wagon; D 110-340, 170-370 | `TYPES` 229: `top`, `belt`, `ws` |
| 2 | Kei sides are dead flat without a crease (hatch and minivan have one hard ledge), no reflection flow; at night only a matt silhouette | D and the same view evening and night | `ring` 415, `hw` 376; constant smoothness in `IwPaint.shader` |
| 3 | Truck: front wheel 33 cm too far forward, long tail; reads as a toy pick-up | F, X (side) | `TYPES["kei_truck"]` foh |
| 4 | Lamps are pictures: striped 1990s tail lamps, a painted ball as projector, amber block as sticker | D 330-600; S 1465-1695, 680-745 and 1515-1575, 820-845 | `lamp_shape` 1088, `front` 1119, atlas `LAMPS` |
| 5 | Ride cabin: ten flat colours, box dash, no cloth, no door card, at 0.5 m for minutes | no capture exists; code | `ride_body_build.py` 91 to 460 |
| 6 | All six bodies have the same face and hand; 34 of 75 parked cars are one body | F, R | one `front()` for all; `VARIANTS` 1639 |
| 7 | Bumpers are added sausages wider than the body | D, R | `bumper` 1025 (sweep on top of the skin) |
| 8 | Spoilers are planks over the full width | D, R | `spoiler` 1258 |
| 9 | Glass: flat, dull, 13 deep, no black edge, no dots, no defroster lines, no thickness | S; D rear glass | glass inset in `body` 558, `IwPaintGlass` with a flat colour |
| 10 | Shut lines 10 wide and 4 deep, with a kink and a white sliver at the bonnet | S about 1575, 670 | inset gaps in `body` 558; `SHARP` 38 deg |
| 11 | Wheels small and flat, hubcap is a picture, 24 corners, no ground patch, arch without lip | X, F | `wheel` 1387; arch in `body` |
| 12 | Interior: hexagon headrests, slabs, 16-sided wheel, no door cards | I, whole picture | `interior` 1490, `seat` 1541 |
| 13 | Bonnet is a pillow: no crease, no edge, no cowl; wipers two bare bars lying on the glass | S 1395-1920 | `body` 558, `front` 1119 |
| 14 | Everything has the same age: clean paint with one dirt haze, no scrape, peel, milky lamp or rust | all | `IwPaint.shader` dirt term only; no mask |
| 15 | Far driving cars are two boxes of 20 triangles from 49 m, still 65 pixels long from the side | not captured; [R] | `body_lod2`, `vehicles_build.py` 130 |
| 16 | Plate in a thick black frame, flat signs; floating chrome strip; no tailgate handle | D | `plate` 1185, `rear` 1200 |
| 17 | Mirrors are a bevelled cube with a face painted on | I | `sides` 1273 |
| 18 | Track 1268 instead of 1305; contact shadow blobs 31 cm beside the truck's rear wheels | X | `TYPES` track with tyre inset; `LightPools.AddCar` |

## 5. Build list, in order of gain
**Rebuild from nothing: items 1 to 6.** New file `Tools/world/blender/cars_build.py` (parked + driving from the same functions). `streets_cars.py` stays untouched as library: taxi, bus, trains, share and bike import `Car`, `TYPES`, `CarMB`, `wheel`, `uvr`, `rear_plate_uv`, `wheel_winding`.
| # | What | Targets |
|---|---|---|
| 1 | Six body shells from 2b, plus the low hatch: panels, hems, gaps, arches, bumpers in the skin, glass | LOD0 whole parked car: kei and hatch **30,000**, truck 26,000, minivan 34,000 (shell 8,000, gaps 2,500, lamps 4,000, mouth 1,500, wheels 4 x 1,400, inside 4,500, underside 1,200, glass 900, small parts 2,000); grid 45 to 60 mm, denser at radii; bevels per 2c with 2 to 3 segments; weighted normals; **no** auto-smooth angle |
| 2 | Lamps and mouth, two faces per body where the table names two | lens + housing geometry; lamp atlas 1024 (R running, G brake, B indicator in the emission) at 2,000 px/m |
| 3 | Paint: `IwPaint.shader` with vertex colour R = occlusion, G = dust and wash film, B = wear (peel, rust); second, sharper highlight for the clear coat; flake only for silver and pearl; dirt as now | body has no picture of its own, so no memory; store all three so that 1 = clean: a mesh without vertex colour reads as white [K, test it], so taxi and bus do not change |
| 4 | Ride cabin per 2e | 30,000 triangles, 3 materials (trim atlas, cloth, glass) instead of 10; atlas 2048 colour + normal + mask, 1,000 px/m on the dash and door, 1,500 on cloth (tiling) |
| 5 | Wheels: 3 tyres, 7 rim faces | 1,400 each, LOD1 300; tyre side 1,000 px/m |
| 6 | Interiors through glass, two dash types, two seat types, loads per variant | 4,500; part of the shared atlas at 500 px/m |
| 7 | Detail atlas: trims, rubber, grain, cowl, plates, stickers, underside, interior; one glass picture (clear, privacy, ceramic edge with dots, defroster, sticker) | `CarParts` 2048 colour, 1024 normal, 1024 mask (smoothness, metal, occlusion); plates and labels 2,000 px/m; glass 512 with alpha. Whole family about **+13 MB** (7 outside, 6 cabin; colour 4 bit, normal and mask 8 bit per pixel, with mips); the old atlases (3 MB) stay until taxi and bus move |
| 8 | Ages per variant (2f), firm name on the van, loads on the truck, things on the dash | 10 parked variants, each one story, no two with the same dent or cargo |
| 9 | LODs | parked LOD1 **8,000** (gaps as thin dark geometry, lamps flat lens over dark box), LOD2 **1,800** (true silhouette, glass opaque). Driving: body 22,000 / 6,000 / **800**, wheels 1,400 / 300 |
| 10 | Materials per car | parked **3** (paint, parts with lamps, glass), today 6; driving 5 (paint, detail, head, tail, glass). That pays for the triangles |
Triangle balance [K]: today a kei is LOD0 to 27 m (12,600). With switches at 0.29 / 0.11 / 0.012 it is 30,000 only below 10 m, 8,000 to 27 m, 1,800 beyond: two near, six middle, fifteen far cars = 135,000 against 133,000 today.
Geometry: silhouette, gaps, lips, lamps, slats, wipers, handles, mirrors, spokes, seams of the bumper, bed ribs, plate rim. Picture: sipes, letters on tyres, grain, cloth, defroster, dots, stickers, plate signs (normal map 1.2), fins behind the grille.
Order of work: tall wagon A to the bar first (17 of 75 placed, also the ride car and 7 drivers), look, then `_T2`, van, truck, height and low, minivan, hatch, then driving, then cabin.

## 6. Sceptic's checklist
Same cameras old and new; day, evening, night; raw and filtered. A "no" is a fault.
**25 m:** 1. Is the class (tall kei, van, truck, hatch, minivan) named by a stranger from the black silhouette alone? 2. Is the tall wagon's windscreen steeper than 55 deg and its side glass less than a third of the height? 3. Do two neighbours in a car park differ in body, face or load? 4. No pop when LOD changes (outline moves by less than 2 pixels)?
**5 m:** 5. Does one highlight line run unbroken from lamp to tail lamp, bent only at gaps? 6. Is a mirrored horizon or lamp line visible on the side in evening and night? 7. Do tyres fill the arches, with daylight or detail under the sill, not a black box? 8. Do lamps look deep when the camera moves 30 cm? 9. Are shut lines thin, even and closed all round (doors, bonnet, tailgate, fuel lid)?
10. Is glass clearly smoother than paint, and paint than plastic and rubber? 11. Is the far side of the street visible through both side windows, with seats and headrests between? 12. Do dirt and age follow gravity, use and sun? 13. Do left and right differ in at least one mark of use?
**1.5 m:** 14. No corner of a wheel, arch, lamp or steering wheel visible as polygon? 15. Do bumper and wing lie flush with a 3 mm line? 16. Do wiper blades touch the glass and end under the bonnet or in the cowl? 17. Black edge with dots round every fixed glass? 18. Handle with space for fingers? 19. Is the plate raised, right in type and colour for the class, without a real office or a real kana?
20. Tyre flat on the ground, no light under it, no sinking? 21. Does a face turned away from the light still show form (occlusion in gaps, arches, under mirrors)?
**0.5 m:** 22. Has the glass thickness, the lens ribs, the rubber a lip? 23. Is every edge round, none razor sharp, none thicker than 6 mm radius on steel? 24. Text and dots sharp (2,000 px/m)? 25. No picture repeated within one view?
**Ride car, seat eye (-0.34, 1.32, -0.2225), FOV 55:** 26. Can you name the material of dash, cloth, belt and pillar without colour? 27. No flat field over 200 x 200 mm? 28. Do window, visor, glove lid move without cutting anything? 29. Do the driver's hands lie on the rim (miss at most 5 mm)? 30. Is the road framed by a double A-pillar and a dash as deep as in a real tall wagon?
**Measured:** length, width within 5 mm of the block; windscreen angle within 1 deg; gap 3 to 6; gap difference left to right at most 1; front-face share (`wheel_winding`) at least 0.95; no open edge except glass rims; normal turn between neighbouring shell vertices at most 6 deg outside creases; triangles, materials, MB as in section 5; draw calls of the 64 views not above main.

## 7. Contract: what code and other generators look for (must stay)
- **Axes, origin.** Blender front = -Y, car's right = -X, z up; Unity / vehicle space (x, y, z) = (-x, z, -y). Origin = footprint centre on the road. Footprints 1.48 x 3.40, 1.70 x 3.95, 1.73 x 4.70 stay (`TYPES` L and W are read by `car_clashes`, `FIT_HATCH`, layout tools).
- **Parked kit.** File names of section 1; objects `<name>_LOD0`, `_LOD1` (more LODs work). `kit_defs()` returns builders with `.to_objects(name)`, `.to_object(name)`, `.mats`, `.collider` (W + 0.05, at most 2.2 high, written to `Prop_Colliders.json`); `plan_instance(p)` returns (fbx, {`IW_Car_Body`: `IW_Car_Body_<Colour>`}).
  Prefixes `Prop_KeiCar*`, `Prop_Minivan*`, `Prop_Car_*` are read by contact shadows, `nature_ground` `CAR_KITS`, light and layout tools and the "moving" set without baked occlusion; `streets_build.py` line 48 reports car kits over 20,000 triangles.
- **Driving FBX.** Objects `Body_LOD0/1/2`, `WheelL_LOD0/1`, `WheelR_LOD0/1` (origin on the axle; one per side, cloned to both axles; the front left one within 0.05 m of the JSON), `Driver_LOD0`. Wheels spin whole about x and never steer: **disc, drum and caliper belong to Body**, front and rear rim are one object.
- **`Vehicles.json`** (written by the generator): kind, length, width, height, wheelRadius, wheelbase, kei, wheels, lamps headL/R tailL/R, indicators. Lamp points = area centre of the faces with the head / tail slot, split by side (`lamp_centres`): keep these slots only on lamp faces. Length, width and wheelbase feed the traffic sim, collider = width x min(height, 1.9) x length.
  Indicators are amber quads 9 x 6 cm, 2 cm outside and 3 cm before / behind the point: the point must lie on the amber cell.
- **Slot names.** `IW_Car_Body` (exact), `IW_Car_Headlamp`, `IW_Car_TailLamp`, `IW_Car_Detail` (its lit twin lights the rear plate), `IW_Car_Glass`, `IW_Car_GlassPrivacy`, `IW_Car_GlassLOD`. Lit lamps read `Streets_CarLamps_Emission` (R running, G brake). **Rear plate faces lie at u + 1; no other face of a lit slot may have u of 1 or more.** Looks: `Tools/world/materials/looks/vehicles.json`, registry `streets.json`.
- **Body UV** is metric: u = (y + |x|) / 4 m, v = z / 2 m; the dirt pattern in `IwPaint` turns it back into metres. Occlusion and wear therefore go into vertex colour, not into this UV.
- **Ride car** (`Design/CarRides/RIDE_BODY_CONTRACT.md`): also `Cabin_LOD0`, `Driver_Seated`, `Glass_FL` (slides along local -y by windowDrop, found today by slot `IW_Car_Glass`, normal.x over 0.5, z over 0.9), `Visor_FL` (hinge along x), `GloveLid` (hinge at its lower edge), `DashLights` (`IW_Car_DashLight`), `RoofLamp` (`IW_Car_RoofLamp`); JSON `cabin` with 4 seats (eye, yaw, limits, exit, door, phone), pivots, zone
  and the 7 hotspots DoorOutside (x below -(width / 2) - 0.03), DoorInside, Belt, Window, Radio, GloveBox, Visor: 5 to 25 cm large, reach 2.0 m, none overlapping, no Light components. The new glass is 0.48 high: windowDrop becomes 0.47 (now 0.62). Hotspots move with the new dash, always written by the generator.
- **People.** Steering wheel relative to the seat point (dy, dz): drive_m (-0.50, 0.38), drive_f (-0.48, 0.38), drive_o (-0.42, 0.34); ride (-0.48, 0.39), tilt 0.45 rad, rim radius 0.185, tube 0.016; x -0.33. Seat station / z: tall 1.72 / 0.64 (ride hip 1.80), height 1.66 / 0.58, van 1.28 / 0.68, truck 0.98 / 0.80, minivan 2.12 / 0.66, hatch 2.05 / 0.52. By the numbers these fit the new bodies (checked on paper, not with the driver models); the low hatch is parked only: seat z 0.50.
- **Asks to other owners.** Lead: (a) switch heights for cars 0.29 / 0.11 / 0.012 and the 20,000 limit to 36,000; (b) `LightPools.AddCar` takes real axle positions (it assumes length / 2 - 0.68 at both ends: up to 25 cm off under the new bodies); (c) optional C#: steered front wheels, indicators from the B channel; (d) capture `sc_port_c` stands inside a parked tall wagon; (e) captures of passing cars and of the ride cabin are missing.
