# r1c: the player's eye while walking (F1, F2, F3, F4, F7, F8)

Pictures: `/home/user/bq/out/r1c/` (folder = series, file = `<road>_<metres along it>_<m/p head turned left/right in degrees>_<time>[_f].png`; `_f` = with the game's filter; `proof/` = collages for the points), cameras in the `.json` beside each folder and in each `shots.json`. Eye 1.6 m, field of view 60, 1920x1080, all taken 2026-12-25 after 18:27 UTC.
Walked by day, evening and night: lane_mound, lane_a, lane_b, p6_cross, r122, p1_south, pref2, the museum plaza (series w2), and one view of rail_road: 89 cameras by day, 34 of them in the evening, 34 at night; by day also square into gaps and back over the shoulder on the lanes and p1_south (series `gb`, 20 of 29 cameras drawn when time was up).
**Limits.** Everything is seen in the house lab, not in the engine. Night in the lab is only roughly right, so no point rests on absolute brightness at night, and F4-1 should be looked at once in the engine before somebody repairs it. Nothing moves in the lab: flicker is only suspected, never seen. I looked up no photographs and no other games; the proof is the picture itself, a measure, or a better house of the same town.
The folder of the earlier agent held cameras but no pictures; all pictures are new.

## F1 forms

**F1-1. Where the playable streets end, the player stands before far-town boxes instead of houses. high.** On p1_south the step happens in the middle of a row: b_p1sr_00 is finely made, its neighbours b_p1sr_01, _02, _03 (11 to 12 m from the road axis, inside the ring `bnd_core`, before the hoarding) have smeared "bricks", doors like painted boards, flat grey windows without rooms, no gate, no yard, no meter.
The same at rail_road north-east (b_rrd_05: a brown box whose upper floor has not one window to the street, next to the good b_rrd_04), lane_b south (b_bd_s_023, _024, _025), p6_cross east (b_bd_int_001, _009) and on the east side of the museum plaza (b_eastr_01 to _04: set down on bare earth without garden wall, hedge or path, the roof of _02 burnt out to white; beside them the core house b_eastr_00 shows what is missing).
Pictures, all day: `wd/p1_south_024_p040_day_f.png` (camera -38.7, 1.6, -14.0, yaw 221.6), `wd/rail_road_165_p040_day_f.png` (47.3, 1.6, 139.4, yaw 87), `wd/lane_b_044_p038_day_f.png`, `wd/lane_b_044_m038_day_f.png` (110.9, 1.6, -61.9), `wd/p6_cross_096_p038_day_f.png` (78.6, 1.6, 88.6, yaw 175), `proof/A_plaza_houses.png` (351.6, 1.6, 9.5, yaw 95).
Proof: their layout zone is `backdrop`; each picture shows a core house and a far one side by side. (Far town is F9, but the player meets these as houses of his street.) Repair: the `backdrop` houses named here (about 15) get the core generator, or at least its walls, windows, entrance and yard edge.

**F1-2. Two houses are twins. middle.** b_mlse_06 (lane_mound 92 m) and b_lar_05 (lane_a 90 m): same green tiled gable, one window at the same place in it, the same green lean-to over the whole front, under it the same three barred windows (small, small, wide) and the same dark recessed entrance on the left. Only the colour of the plaster differs. `proof/F1_twins.png`; cameras in `wn2/shots.json` (mlse06_92, lar05_90), on the
normal walk lane_mound_086_p038 and lane_a_084_p038, day. From one to the other it is 190 m along the streets, about two minutes; a player in a horror game finds his way by houses. Repair: another roof colour and form, or another window plan, for one of them.

**F1-3. One can look through the corner of a house. middle** (small, but a plain hole). b_lar_05: front wall and right side wall of the upper floor do not meet; through a slit over the full height one sees blue sky and the next house. From lane_a it is a bright broken line that comes and goes while walking. `proof/F1_open_corner.png`, `wn2/lar05_corner_z_day.png` (46.86, 1.6, -37.94, yaw 134.9, pitch -12.7, fov 14: 3 to 4 pixels,
that is just under 1 cm at 11 m; the pixels have the colour of the sky, 112/132/175); at normal view `wd/lane_a_084_p038_day.png` x 890, y 320 to 460. Repair: close the corner in the wall builder; a test over all houses for gaps at outer corners.

## F2 walls

**F2-1. The front wall of b_lar_05 looks like a sheet of plastic. low to middle.** Some 25 square metres of one even grey-violet: no grain, no stain under the window, no dirt under the eaves, no crack. The neighbour in the same shade (brick panels) and its twin b_mlse_06 (sprayed plaster) keep their structure. `wn2/lar05_90_day.png`, `wn2/lar05_98_day.png`, day. Measure in `wn2/lar05_corner_z_day.png`: spread of brightness 1.5 of 255 on the front (mean 76),
3.0 on its own side wall in deeper shade (mean 54). Repair: the relief and wear of the side wall on the front too; runs of dirt below sill and bracket.

**F2-2. Curved moire on finely ribbed sheet metal. low.** Side wall of b_lar_00 seen from lane_a: faint arcs in the clean picture, hardly to be seen with the filter, but a candidate for crawling while walking. `proof/F2_moire.png`, camera lane_a_012_p038, day. Repair: fade the rib relief one mip level earlier.

## F3 roofs

No point that disturbs from the pavement: tiles, ridge ends, gutters and soffits held up in the day pictures. (Only the white roof of b_eastr_02, far town, see F1-1.)

## F4 windows

**F4-1. At night a hard-edged orange patch with saw-tooth sides hangs in a dark living-room window. high.** b_p6l_04, the big corner window under the street lamp, eye height, 5 m away. By the shader it is probably the mirror picture of a lit window opposite (read in the code, not tested), but it is one flat colour, cut off straight, about 180 of the 400 pixels of the window wide, its sides are frayed pixel by pixel. It says "broken texture", or the player takes it for a signal.
`proof/F4_night_patch.png`, `wn3/p6_cross_074_m038_night_f.png` (63.6, 1.6, 104.7, yaw 99), night. Weaker in b_lbl_01: two hard grey squares and a pale streak (`wn3/lane_b_044_m038_night.png`). Repair: soft edge (2 to 4 mip levels lower for the lamps in `FacingRow`, IwWindowRooms.cginc), a third of the brightness, no fine waves on it; or only the street lamp's reflection at night.

**F4-2. One lace curtain hangs in the whole town. high to middle.** The same vine with big leaves, nearly white, high in contrast, in the front windows of at least six houses in four streets: b_lbl_01, b_p6l_04, b_mlse_01, b_mlse_02 (neighbours), b_lal_01, b_lar_05. `proof/F4_same_lace.png`; day; in the evening the same leaves dark on light (`proof/F4_same_painting.png`). The eye catches the leaves across the street;
to my knowledge (no photograph looked up) plain voile or a fine pattern is the usual thing. Repair: 5 or 6 patterns with half the contrast, plain voile the most frequent, never the same in neighbours.

**F4-3. Every window mirrors the same white-and-red-brick house. middle.** Four houses in three streets, one mirror picture: b_mound_blueroof (in truth a grey block of flats stands opposite), b_p6r_02, b_lar_01, and bent by the waves of the glass b_mlse_00: `proof/F4_same_mirror.png`; cameras lane_mound_108_m038, p6_cross_096_p038, lane_mound_004_p038, lane_a_012_p038, day. Large and light in the big panes at eye height.
Cause: `_StreetTex` is one row of five houses, 40 m long, tiled over the town. Repair: 4 to 6 rows chosen per street side, without a red eye-catcher; or a row painted from the wall colours of the layout.

**F4-4. The same things stand in the windows of different families. middle.** The same brown teddy bear with toy bricks (b_mlse_06, b_eastr_00, b_rrd_04, b_lar_05; the last two also have the same white rabbit), the same blue vase with two pink and two cream flowers, the same three books with a bowl on top, the same fern pots (b_mlse_01, b_eastr_00, b_lal_01). `proof/F4_same_sill.png`, `wn2/lar05_98_day.png`, day. In a horror game a bear in a
window is read as a clue; the third one says "generator". Repair: 16 more things, bear and vase at most once in the town, a colour shift per window.

**F4-5. The same painting and the same clock in different living rooms. low to middle.** Green and violet stripes in b_p6l_04 and b_r122s_04, the round clock in b_p6l_04, b_lbl_01 and b_southl_00. In the evening, when lit rooms are what one looks at. `proof/F4_same_painting.png`; cameras p6_cross_074_m038, r122_095_p040, lane_b_044_m038, lane_a_108_p038. Repair: 6 to 8 pictures, other clocks, or none.

## F7 younger houses and sheds

**F7-1. A drainpipe begins in the middle of a window. middle.** b_bd_int_001 (three storeys, 19 m from the player, in full view at the closed end of p6_cross): the pipe on the side wall ends with a cut end in front of the grille of the top window and covers half of it. `proof/F7_pipe_window.png` (from `wd/p6_cross_096_p038_day.png`, x 1030, y 160 to 230), day.
It is a `backdrop` house (see F1-1). Repair: pipes reach the eaves and keep 0.2 m from openings; a test for all houses.

## F8 small parts

**F8-1. Second cables on the walls stop with a free end. low to middle.** Two cables run side by side along the wall; one turns down into a box, as it should, the other shoots on for 0.6 m and stops with a cut end in the middle of the wall: b_origin_white_office (side wall, a big sunlit wall on the way from the start point; measured 0.58 m) and b_u2_c_034 (corner p6_cross / lane_mound; 0.60 m).
On b_lar_05 the run overshoots by about 0.1 m, and the piece down to the bracket does not touch it (`wn2/lar05_corner_z_day.png`). On b_mlse_00 the clamps are several times thicker than the wire and look like a curtain rail over the living-room window. `proof/F8_conduits.png`; cameras r122_060_m040, p6_cross_074_p038, lane_a_084_p038, lane_mound_004_p038, day.
b_p2nw_08 shows it right (bracket, up, under the eaves, down the corner: `wd/pref2_210_m040_day.png`). Repair: the second cable ends at the same box or goes into the soffit; run and branch share their corner point; thinner clamps.

## What is honestly good, and the verdicts

| | good, do not spoil | verdict from my angle |
|---|---|---|
| F1 | Core houses have believable volumes: lean-tos, porches, bay windows, set-back upper floors; entrance, gate, step and parking place belong together. Views into gaps and back over the shoulder show real side walls with windows and pipes, no dead faces. | **beaten**, by its own core houses: far-town boxes stand beside them in the playable street (F1-1), one pair of twins, one open corner |
| F2 | Sprayed plaster, brick panels and ribbed metal are told apart at once, also with the filter; stains sit under sills and brackets; wire shadows on the walls. | **not disproved** (one smooth front, F2-1) |
| F3 | Tiles, ridge ends, gutters with brackets, downpipes with elbows and soffits hold up from the pavement and looking up. | **not disproved** |
| F4 | Rooms with depth, kitchen, blinds, paper screens; lit windows differ in colour, height and curtain from house to house, evening differs from night. This is what makes the dark streets live. | **beaten**, by any real street: the same lace, bear, vase, painting and mirrored house come back within a few minutes (F4-2 to F4-5), and one broken patch at night (F4-1) |
| F7 | b_rrd_04, b_mlnw_00, b_r122n_09, b_southl_00: clean modern fronts with recessed doors and balconies, clearly another age than the A houses; the sheds are the best-worn buildings of the lanes. | **not disproved** for core houses; F7-1 is far town |
| F8 | Lit porches with door, lamp and step are the best thing at night; hoods, meters, coolers, washing and aerials stand where they belong. | **not disproved** (cable ends, F8-1) |

Worst first: F1-1, F4-1, F4-2, F4-3, F4-4.
