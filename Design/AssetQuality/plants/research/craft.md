# Craft research: how to make the best plants (families G W F P T M S E)

For builders and the lead of thread B. **In a hurry: part 3 (tells), your family in part 5, and 1.4.** Lead: part 4 (light, wind, edges).
State: complete (third version). **New and most important: 4.0, the bake takes away almost half of the direction of every lamp.** Changed against the first version: 4.1 (no speed bug, the compiler already merges the reads), 4.2 (formula that knows the damping), costs and effect measured, all snippets compiled together, counts from the layout.

## 1. What the best games do, and where they are weak

Numbers only where a source gives them; "seen" = read off the pictures in `/home/user/pw/ref/games/`. No technical source on plants was found for Kena, Black Myth: Wukong, Death Stranding, Yakuza / Like a Dragon,
Shenmue III, Ghostwire: Tokyo, Silent Hill f and the found-footage games: for those there are only pictures.

### 1.1 Grass and undergrowth

| Game | How | Numbers | What the eye takes away, and the weak spot |
|---|---|---|---|
| **Ghost of Tsushima** [1][2][3][4] | Cards were tried and dropped: overdraw, and the field looked thin. Every blade is a cubic Bezier strip made on the GPU. A Voronoi clump gives its blades height, colour, direction and an offset out of its middle. Normals are tilted outwards so that a flat blade shades round. A blade seen edge-on is turned a little towards the eye. Far away the blade normal goes over to the ground's normal and gloss goes down (no glitter), the farthest grass is a texture on the ground. Shadow: a deformed ground mesh with a dither + short screen-space shadows. Pampas and flowers are artist's meshes | 1 million blades considered, 83,000 drawn, 2.5 ms (PS4). 15 vertices near, 7 far; the vertices slide together before the level changes. Two gust layers: a wide noise for trees and grass, a fine texture for grass only. The push of the player springs back as a damped wave | Order at three sizes: field, clump, blade. The dark gaps, the one bright edge per blade. **Weak:** every blade is the same width, length and gloss, no straw, clean ground line (seen, picture 07) |
| **Ghost of Yotei** [5][6] | Same, twice the amount; plants can be cut (a "cut buffer"); one wind for everything. Art rule: take noise out of materials, one flower colour in a field, not many | over 1 million trees, rocks and bushes culled to about 60,000 drawn | Calm. A field with one white flower reads better than a mix |
| **Horizon Zero Dawn / Forbidden West** [7][8][9] | Grass as geometry with as few triangles as possible, in patches; blades lean away from the camera so that they do not vanish when one looks down; patches sink into the ground and shrink at the far end instead of popping. Alpha test only in the depth pass. Vertex colours: leaf motion, phase, distance to the trunk, occlusion. On cards the normal is bent and its view depth forced positive: never a card that faces away. Mips scaled to keep the coverage. Forbidden West: foliage through a deferred texturing pass | patch footprint about 1.5 m; three plant classes for wind; large and small procedural motion are about 80 % of the movement of the grass, the rest is the simulated wind field | The best variety of leaf forms. **Weak:** louder than nature, hard line to the sand (seen, 06) |
| **Red Dead Redemption 2** [10] | Clumps cast real shadows onto each other; distance of the grass is the most expensive setting | tree tessellation 3-5 %, tree quality 2-3 % of the frame "for a minor boost" | Dry and green patches at 10-50 m, trees that are mostly holes. The setting guide says the same as we do: shadows inside the grass matter, tessellated bark does not |
| **The Last of Us Part II, Uncharted 4** [11][12] | Library of plants judged side by side in one neutral wind scene. Pivots in vertex colours, rotation about them, extra quick motion only on leaf tips, one gust texture from above for all; leaves the player touches turn away. Grass density: dozens of rounds between "hides the player" and speed. Rule of the artists: ask why it grows here (water, light, dirt) | two main knobs per plant (bend, speed) + variation | Best shrub at night of all pictures (tlou2/07): it is made of black holes with lit leaves before them. **Weak:** Uncharted repeats one rosette all over the ground (18) |
| **Kingdom Come: Deliverance 2** (seen) | - | - | Best verge: trodden earth, litter, short grass, tall grass, shrub in five steps over two metres |
| **Stalker 2** (seen) | - | - | Best dead grass: seed heads and stalks as light lines in warm lamp light (05), straw lying in all directions (08) |
| **Avatar: Frontiers of Pandora** [13] | Placing by parent and child: a tree brings its undergrowth, a stream its pebbles and flowers | - | Plants stand in company, not in a sowing pattern |
| **Unrecord** (seen; body camera) | - | - | Nobody asks for leaf veins: the colour is grey olive, nearly without saturation, dry, burnt out in the sky. **The nearest thing to our filter: colour and exposure make it real** |
| Blade as a mesh shader, AMD [14] | open code for a Bezier blade | 8 vertices, 6 triangles a blade, 32 blades a patch | - |

### 1.2 Trees and shrubs

| Game | How | Numbers | Weak spot, or what we take |
|---|---|---|---|
| **UE5 Nanite foliage, Witcher 4 demo** [15][16] | No alpha cards at all: needles and leaves are triangles in parts that are repeated inside the tree; far away voxels of pixel size that keep the spread of the leaf normals; wind through bones | example tree 41 million triangles from 12 parts in 2,160 instances, 850 bones; largest demo tree 3.5 GB as a plain mesh, 29 MB with parts | Not possible here. The idea is: **a crown is 10-15 good twigs, placed 50-2,000 times**, and the far level must keep the *spread* of normals, not their mean |
| **Alan Wake 2** [17][18] | Character bones in every plant, computed on the GPU; mesh pieces culled by what is hidden; boxes of wind indoors and outdoors | almost 300,000 bones a frame | No free picture found; from memory: its forest by lamp light at night is the bar for light and black, nothing glows without a source |
| **Indiana Jones** [19][20] | Alpha-tested plants drawn last and coarsely sorted; wind left out in light bounces; small draws dropped | almost all of 500 plant models were rebuilt with fewer triangles in the last two months | Light through near leaves with the shadow of the next leaf in it (02). Lesson: budget from the first day, not at the end |
| **SpeedTree** [21][22] | 3-5 models of a species, turned and scaled; leaves near the trunk trimmed; branch joints blended; wind effects switched off by distance; one atlas | - | Most trees one knows from games: right branching, leaves too evenly spread, all of one age |
| **Hellblade II** [23] | The real place scanned | over 370 scanned pieces (first game: one) | Fewer plants, all real; the irregular thing comes from nature, not from noise |
| **Forza Horizon 6** (seen) | - | - | Best Japanese road by day (07): single leaves near the eye, bare twigs out of the crown, petals thicker at the kerb |
| **Crysis** (GPU Gems 3) [24] | The recipe nearly all engines still use: main bend + leaf edge + leaf phase in vertex colours, sums of smoothed triangle waves | R edge stiffness, G phase, B leaf stiffness, A occlusion | Its everlasting sine is also why "game wind" looks like seaweed |

### 1.3 Small Japanese towns

Seen in all store pictures of Yakuza / Like a Dragon (4 titles), Shenmue III, Ghostwire: Tokyo, Silent Hill f, Fatal Frame (3), Forza Horizon 6, JDM Japanese Drift Master, Tokyo Xtreme Racer, Shadow Corridor, Exit 8 and three games of
Chilla's Art: **a Japanese street in a game has hardly any plants.** Not one of these pictures shows weeds in the joint between road and wall, a green curtain, a styrofoam box with leeks or a climber on a gutter. One shows mixed pots (jdm_drift/07: leaves like
pale paper). Shrines get shrubs (ghostwire_tokyo/07: the same shrub several times, thin). Trees at night are black blots (jdm_drift/10), grey cut-outs (shinobi_village/04) or glow yellow (ghostwire_tokyo/06).
Real towns are full of exactly these things. So the field is open: **pots, joint weeds, climbers and the lamp-lit shrub are where this game can be the best without beating anyone's engine**; open grass is where Tsushima and Horizon had years.
(Read from contact sheets of store pictures, which show what a studio wants to show: a strong hint, not a count of the whole games.)

### 1.4 What follows for us
1. Nobody combines all of: right species for the place, dead parts, mixed ages, and light that has a side. The first three cost work, not milliseconds.
2. The best night pictures (tlou2/07, stalker2/05, lushfoil/14) have **few lit leaves before black**. Ours have many half-lit leaves before half-lit leaves: 4.2 to 4.4.
3. All large productions put the variety into the clump or the twig, not into the leaf.
4. Three of the most expensive features of others (tessellation, blades without end to the horizon, simulated wind) buy nothing under our filter.

## 2. Pictures to compare with

39 official store pictures (Steam) in `/home/user/pw/ref/games/<game>/NN.jpg`; `index.json` there has address, light, families, strong and weak points; `best30` marks the thirty best, the other nine show what is weak or missing. The store pictures of 54 titles (750) were looked through as contact sheets, 68 of them at full size.
The rest lies in `_steam/`. Ghost of Yotei and Alan Wake 2 have no store page with pictures there.

| Family | Look at first | Then |
|---|---|---|
| G | ghost_of_tsushima/07, kcd2/01, stalker2/05, black_myth_wukong/03 | kcd2/09, unrecord/07, plague_tale_requiem/07 |
| W | tlou2/07, tlou2/13 | uncharted4/18, uncharted4/20, tlou2/11 |
| F | death_stranding/23, rapture/02 | horizon_forbidden_west/06 |
| P | death_stranding2/15 | jdm_drift/07 (beat this one in every point) |
| T | ghostwire_tokyo/06, forza_horizon6/07 | ghost_of_tsushima/00, rapture/03, rdr2/04 |
| M | rise_of_ronin/07, lushfoil/14 | indiana_jones/02 |
| S | tlou2/07, ghostwire_tokyo/07 | rapture/03, rapture/00 (weak hedge) |
| E | stalker2/08, black_myth_wukong/00 | kcd2/09, forza_horizon6/07 |

## 3. The 25 tells of game plants, ranked by gain per cost

Rule of thumb behind the ranking (1080p, FOV 60: 1 m at 1 m = 935 pixels; filter on): the grain has blocks of 4.5 rows and an amplitude of 4 of 255, the bleed smears about 20-40 pixels to the right.
A leaf-to-leaf contrast of 15 % is 2 of 255 in a place with mean 12 (nobody sees it) and 9 of 255 in a lamp pool with mean 60 (everybody does). So **at dusk and night a plant is judged by (1) its outline against
something lit, (2) the light and shade inside lamp pools, (3) movement**; fine colour texture counts only by day and within about 6 m of a lamp. Vertical fineness survives the filter, horizontal fineness does not: a blade
that leans is seen, a row of upright blades melts.

"Who": S = shader (once, for all), W = wind script, L = lead (scene builder), others = family. Gain 1-5, cost in work 1-5 (5 = days); running cost in words.

| # | Tell | What to do here | Who | Gain | Cost |
|---|---|---|---|---|---|
| 1 | **Every leaf of a plant has the same brightness** at dusk and night: the bake damps the lamps, probe light on a bent normal has no contrast from leaf to leaf | Undo the damping (4.0), one virtual lamp fitted out of the probe (4.2) + the real face of the leaf mixed into the normal (4.3). Check: standard deviation of luma inside a lamp-lit clump over its mean at least 0.35 (filter off) | S | 5 | 1 |
| 2 | **The lamp shines through the whole plant**: far side and inside as bright as the lamp side | Directional shade from openness and body normal (4.4), only on the lamp's share, not on the ambient | S | 5 | 1 |
| 3 | **Blades thinner than a pixel** flicker, thin out, vanish (2x MSAA only, no temporal AA) | Width rule: at the distance where a level ENDS its blades and stems are at least 1 pixel = distance / 935: 6.5 mm at 6 m, 17 mm at 16 m, 64 mm at 60 m. Blades get wider and fewer per level at equal covered area; thin stems at the outline 1.5 pixels | all | 5 | 1 |
| 4 | **Hard line where the plant meets the ground**: the plant floats | Three layers at every foot: root third darkened (R 0.35-0.6) and tinted towards the soil, a skirt of dead thatch, leaves or crumbs lying flat and crossing the border, two or three runner stems outwards. Never a level cut at one height: roots sunk 1-4 cm by noise | G W F E | 5 | 2 |
| 5 | **Comb**: blades and stems equally high, equally spaced, all upright | Clumps, not blades, are placed: blade height, lean and colour follow the clump (as in Ghost of Tsushima); tallest : shortest at least 3 : 1 in one square metre, lean 5-60 degrees, 10-25 % of the ground bare or thatch | G W | 5 | 2 |
| 6 | **No dead parts.** Mid-August plants are tired: brown tips, eaten holes, yellow lowest leaves, dry flower heads, last year's straw | Share of straw or brown area: lawn 15-25 %, verge 20-35 %, shrubs 3-8 %, pots 5-15 % (lowest leaves first). 5-10 % of large leaves with holes or a torn edge. In the atlas as cells of their own, not only as tint | all | 5 | 2 |
| 7 | **Repeats**: the same silhouette twice in one view | At least 4 variants of every common piece, plus mirror (negative x in the generator, not in the scene), yaw free, scale 0.8-1.25, tilt 0-6 degrees. Check by script: no two equal variants within 6 m whose yaw differs by less than 40 degrees | all, L | 4 | 2 |
| 8 | **Card seen from the edge or from above**: a line, a cross, a star | LOD0: no card larger than a hand near the outline, some cards lie flat (30-60 degrees to the ground) for the view from 1.56 m down. LOD1+: a card fades when the eye looks along it (4.8) | S, all | 4 | 2 |
| 9 | **Seaweed**: all leaves move all the time in the same slow sine | Still most of the time; single leaves twitch 1-2 s at 3-6 Hz when a breath passes; branch 0.4-1 Hz; neighbours differ (4.10) | S W | 4 | 1 |
| 10 | **LOD pop** (today: LODGroups without a fade, `SetKitLods`) | Leaf-by-leaf exchange instead of a dither pattern, by time (0.5 s), hidden in the grain (4.9) | S L | 4 | 2 |
| 11 | **Glowing plants**: light through the leaf without asking what stands behind | Light-through only at the outline and top (openness squared) and only the lamp's share (4.6) | S | 4 | 1 |
| 12 | **Paper leaves**: flat, straight, no fold, no thickness | Leaf over 4 cm in LOD0: at least 2 x 3 faces, V-fold 15-35 degrees along the midrib, droop at the tip 20-60 degrees, twist 5-20 degrees, petiole as its own thin strip. Below 4 cm: 2 faces with a fold | F P T S W | 4 | 2 |
| 13 | **Leaves without a stem**: they hang in the air beside the twig | Every spray in the atlas contains its twig; every geometry leaf starts on a stem (gap under 3 mm). Right phyllotaxis: opposite (dogwood, crape myrtle nearly, hydrangea, aoki), alternate two-ranked (zelkova, camphor alternate), whorls of the oleander | all | 4 | 2 |
| 14 | **One gloss for all**: either plastic or chalk | Gloss by species: camphor, aoki, camellia, photinia, ivy 0.6-0.9 with dust and spots; grass 0.3; mugwort, hydrangea, sunflower 0.1-0.2. Highlight from the virtual lamp, hidden inside the plant (4.5). The new leaf at the tip glossier than the old | S, all | 4 | 1 |
| 15 | **Wrong contrast of values**: all greens equally light | Three value groups in each plant: lit outside, middle, true dark holes (at least 10 % of the outline area under 25 % of the mean). Real crowns are read through their holes | all | 4 | 1 |
| 16 | **Lollipop growth**: round, balanced, same density everywhere | Growth has a reason: leans to the light or away from the wall, one side cut flat at the fence, one dead branch, gaps to the sky 15-30 % of the crown area (street trees pruned: knobs and long new shoots) | T S M | 4 | 3 |
| 17 | **Blurred or uneven texel density**: sharp pot, soft leaf | 1 pixel per texel at the nearest reachable distance: 1870 per metre at 0.5 m, 780 at 1.2 m; neighbours in one picture within a factor of 1.5; no cell scaled over 1.2 | all | 3 | 1 |
| 18 | **Pots like turned cylinders**, soil a flat disc to the rim | Rim 8-12 mm thick with a rolled edge, soil 2-4 cm under it and higher at the stem, white lime line and algae at the foot, saucer, 1-3 degrees tilt, mixed pots (plastic, terracotta, styrofoam box, paint bucket), hose, trowel, sticks with twist ties | P | 4 | 2 |
| 19 | **Trunk like a pole in the ground** | Flare 1.4-1.8 times the trunk over the lowest 0.4 m with 4-6 ribs, one root over the pavement edge, bark by species (zelkova flakes orange, cherry rings, crape myrtle smooth and spotted), collar at each fork | T M | 4 | 3 |
| 20 | **Flowers all open, all the same age, all looking at the camera** | Buds : open : wilting about 3 : 5 : 2, fallen petals below, heads towards the light with +-30 degrees, petals of 2 x 3 faces, centre as geometry. State by hour (morning glory closed in the evening, four-o'clock open from dusk) | F P | 4 | 2 |
| 21 | **Lawn is a photograph** with a straight edge | Blades over a ground texture of the same mean colour (within 5 %), so that the end of the blades at 16-60 m is invisible; ragged border that hangs 3-8 cm over the kerb; worn path, clover patches | G E | 4 | 3 |
| 22 | **Plants stand where nothing could grow** and are missing where they always are | Water and light make the place: joints, gutter outlets, foot of poles, behind vending machines (warm, wet), north side moss, nothing on trodden lines | G W E | 3 | 2 |
| 23 | **Colour too green, too clean** | Mean hue of August leaves 70-95 degrees (HSV), saturation 0.35-0.55, spread of hue in one plant at least 8 degrees; dust on the lowest 0.5 m; never more green than 1.45 times red (the old aoki at 1.77 read as a green lamp, FR-558) | all | 3 | 1 |
| 24 | **Nothing answers the player** | `_Give` works; add a slow rise (0.8-1.5 s) and let the AO know it (4.11) | S W | 3 | 1 |
| 25 | **Plants go through walls, fences, lids; or keep a gap to them** | Hedge and climber are cut by the wall plane in the generator and spread along it; check by ray. A climber has its leaves 1-6 cm before the wall, overlapping like roof tiles, tips hanging down | W S P | 3 | 2 |

**If there is time for five things only: 1, 2, 3, 4, 6.** The first two are one shader change that lifts all families at once.

## 4. Critique of the shader and the plan

What is right and stays: bent body normals, Surf map with light-through, coverage kept in the mips, alpha sharpened to one pixel, one draw for both sides, no fog, no point filtering. What follows is ordered by gain. All snippets
belong to `IwFoliage.shader` and its copy in `bench.py`. **All of it is put together in a test copy, `/home/user/pw/work/craft/v3/IwFoliage_v3.shader`** (made by `make.py` beside it from the shader of commit 636c16a4): 348 of 348 variants compile with `shader_check.py`; its one complaint is the missing `dithercrossfade`, left out on purpose (4.9).
The same light runs in the bench: `bench_v3.py` in that folder takes all arguments of `bench.py` (its picture `cmp.png` shows today beside the changes). Not run in Unity.

| Base pass, one pixel (DXC, scalar arithmetic) | today | test copy |
|---|---|---|
| kit piece | 353 arithmetic, 2 reads | 625, 2 reads |
| plant with a light volume | 449, 6 reads | 692, 6 reads |

About +240 to +270, no texture read more. If plants fill the whole picture four times over (1080p, 2.2 billion more operations), that is 0.3-0.4 ms at full use of a card with 6 T/s (RTX 3060 class), in practice perhaps 0.6 ms.

### 4.0 First of all: the bake damps every lamp ("Remove Ringing")
The probe group of all three town scenes has `m_Dering: 1` (the default of `AddComponent<LightProbeGroup>()`, `IwWorldBuilder.Probes.cs`; also in both Look Lab scenes). Unity then weakens the directional bands of a probe until its dark side does not overshoot.
Measured on the raw probes of the committed bakes (1,660 of the evening and 1,581 of the night brighter than 10 times the middle one, `v3/dering2.py`): the second band has exactly the form one lamp gives (correlation 0.99-1.00 in the middle) but **only 22-23 % of its strength** against the first band,
and |L1| / 2 L0 stops at 0.50-0.53, where one lamp with its bounce should give 0.8-0.9. With the usual window 1 / (1 + c l^2 (l+1)^2) (Sloan; that Unity uses this one is my assumption) band 1 keeps **59 %** and band 2 **14 %**.
Result, if that window is right: the lamp side of a plant gets **57-59 % of its true light** (78 % on the screen), the far side too much. One bake of a small test scene with and without the tick proves it. That is why everything lit by probes stands in a lamp pool like a cut-out: plants, but also people, cars and small things of the café.

Two ways, they can follow each other:
- **A, the right one: `lpg.dering = false;` and a new bake** (lead with thread A and C, because everything with probe light changes). Kit pieces then carry an error of 3 % instead of 40 % on the lamp side; the dark side clamps to black in a few directions, which the shader of 4.2 repairs for plants.
  Try it in the evening scene first: the walk mean will rise a little in lamp pools.
- **B, only in the leaf shader, without a new bake:** divide the damping out where a lamp rules (4.2). A lamp is what is at least 1.5-5 times brighter than the sky of the scene (middle probe light at plants: evening 0.0052, night 0.0011; under lamps 5-30 times that). One global vector for each scene, set by the scene builder or `IwWind.cs`:
  `_IwProbe = (0.59, 0.136, 1 / middle light, 0)`; after a bake without ringing removal `(1, 1, 1 / middle light, 0)`; day `(1, 1, 1, 0)` = no lamp, nothing changes.

Seen and measured in the bench (present pieces, 1.8 m, no filter):

| Tree_Shrub | mean luma | std / mean | lamp-side quarter : far quarter | darkest / brightest 5 % |
|---|---|---|---|---|
| lantern, today | 38.6 | 0.30 | 1.16 | 23 / 60 |
| lantern, A alone (shader of today) | 42.9 | 0.33 | 1.37 | 23 / 69 |
| lantern, B | 48.7 | 0.34 | **1.49** | **20 / 77** |
| lane lamp, today | 23.8 | 0.31 | 1.14 | 14 / 37 |
| lane lamp, B | 31.2 | 0.31 | 1.31 | 16 / 48 |

The shrub becomes a body with a lit and a black side. **But look at the second piece: `Tree_VineWall` gets brighter and nothing else (std / mean 0.20 before and after)**, because all its normals point out of the wall, it has no relief and its openness is nearly the same everywhere. The shader can only show what the mesh carries:
honest openness (4.4), full tilt in the Surf map, real faces (4.3). In a simulation of a round bush with openness from 0 to 1 and leaves turned freely (`v3/sim.py`) the same light brings std / mean from 0.27-0.30 to 0.46-0.56. That is the target for new pieces; the check of 0.35 in part 3 is met only by both together.

### 4.1 Read the probe once
**Correction of the first version of this file:** three calls of `SHEvalLinearL0L1_SampleProbeVolume` look like nine 3D reads, but they read the same place and the compiler merges them (measured with DXC: 6 reads in all, before and after). No speed is lost today and none is won. Reading the
coefficients once by hand is still needed, because the lamp fit wants them as numbers:

```hlsl
void IwProbe (float3 wp, out half4 r, out half4 g, out half4 b)      // same maths as UnityCG.cginc 390-425
{
    r = unity_SHAr; g = unity_SHAg; b = unity_SHAb;
#if UNITY_LIGHT_PROBE_PROXY_VOLUME
    if (unity_ProbeVolumeParams.x == 1.0)
    {
        float3 p = unity_ProbeVolumeParams.y == 1.0 ? mul(unity_ProbeVolumeWorldToObject, float4(wp, 1)).xyz : wp;
        float3 c = (p - unity_ProbeVolumeMin.xyz) * unity_ProbeVolumeSizeInv.xyz;
        float h = 0.5 * unity_ProbeVolumeParams.z; c.x = clamp(c.x * 0.25, h, 0.25 - h);
        r = UNITY_SAMPLE_TEX3D_SAMPLER(unity_ProbeVolumeSH, unity_ProbeVolumeSH, c); c.x += 0.25;
        g = UNITY_SAMPLE_TEX3D_SAMPLER(unity_ProbeVolumeSH, unity_ProbeVolumeSH, c); c.x += 0.25;
        b = UNITY_SAMPLE_TEX3D_SAMPLER(unity_ProbeVolumeSH, unity_ProbeVolumeSH, c); return;
    }
#endif
}
```
Unity folds a part of the second band into the constant: the true mean of a kit piece is `r.w + unity_SHBr.z / 3` (same for g, b); use it for `focus` and ambient colour only.

### 4.2 One virtual lamp out of the probe
Even without the damping of 4.0 a linear L1 probe cannot show one lamp. Measured here for undamped probes (numpy, 20,000 directions, truth = integral over the hemisphere; error = rms in % of the brightest value; "focus" = |L1| / 2 L0):

| Light at the place | focus | brightest side, L1 linear | directions that come out pure black | error L1 linear | error L1+L2 | error **new**, volumes (L1) | error **new**, kit (L1+L2) |
|---|---|---|---|---|---|---|---|
| post lamp above | 0.70 | 76 % of the truth | 16 % | 12 | 3 | **1.5** | **0.7** |
| lamp to the side | 0.83 | 76 % | 22 % | 12 | 3 | **0.3** | **0.3** |
| shop window, large | 0.72 | 80 % | 17 % | 9 | 1 | 4.5 | 3 |
| dusk sky only | 0.37 | 100 % | 0 % | 0 | 0 | **0** | **0** |
| dusk sky + lamp | 0.51 | 84 % | 1 % | 10 | 2 | 5 | 2 |
| two lamps from two sides | 0.55 | - | - | 10 | 4 | 10 | 5 |

So weeds and shrubs (light volumes: L1 only) under a lamp are a quarter too dark on the lamp side and black behind, on top of 4.0. The repair keeps the mean of the probe exactly and yields a **virtual lamp** (direction, colour) that relief, gloss, light-through and shade can use like a real one:

```hlsl
float4 _IwProbe;                                                     // see 4.0
struct IwLamp { half3 dir, col, amb; half k, focus; };               // col = light of the virtual lamp on a surface that faces it (k is in it)
IwLamp IwFit (half4 r, half4 g, half4 b, half l2)                    // l2 = 1 kit piece, 0 light volume
{
    IwLamp o; const half3 Y = half3(0.30, 0.59, 0.11);
    o.amb = half3(r.w, g.w, b.w) + half3(unity_SHBr.z, unity_SHBg.z, unity_SHBb.z) * (l2 / 3);
    float3 v = r.xyz * Y.x + g.xyz * Y.y + b.xyz * Y.z; float m = max(length(v), 1e-5), mean = max(dot(o.amb, Y), 1e-5);
    o.dir = v / m; o.focus = min(0.5 * m / (_IwProbe.x * mean), 0.92);                                  // 1 = one lamp and nothing else, 0.5 = open sky
    o.k = smoothstep(0.35, 0.60, o.focus) * smoothstep(1.5, 5, mean * _IwProbe.z);
    o.col = max(0, half3(dot(r.xyz, o.dir), dot(g.xyz, o.dir), dot(b.xyz, o.dir))) * (4 * o.focus * mean / m * o.k);
    return o;
}
// Diffuse light: the probe's own value stays; the blurred (and damped) share of the lamp is taken out and put back as light from one side. Blue sky above and a warm lamp beside stay apart.
// lin = L0 + L1.n (+ data.ambient of a kit piece = L2 and vertex lights at the bent normal N), x = dot(n, p.dir), X = dot(N, p.dir), shade = 4.4
half3 IwLight (IwLamp p, half3 lin, half x, half X, half l2, half shade)
{
    return max(0, lin - p.col * (0.25 + 0.5 * _IwProbe.x * x + l2 * _IwProbe.y * 0.15625 * (3 * X * X - 1))) + p.col * saturate(x) * shade;
}
```
The idea is known: fit a directional light to the L1 band (Sloan, *Stupid SH Tricks*, 2008), non-linear L1 (Hazel; error 2-6 % in the same test, but no direction for gloss), an imaginary lamp for baked gloss in Frostbite (O'Donnell, GDC 2018); addresses in part 6. Its limit: two lamps from opposite sides become one weak lamp between them (last row); it is then no worse than today.
Without the correction a normal map does nothing useful at night: `L1.n` changes by at most a third of what the lamp does.
Then `k` is 0 under the open dusk sky and 1 in a lamp pool: soft plants in the open, modelled plants under lamps, without a switch. In the snippets below `p.col` already contains `k`; write `p.col`, not `p.col * p.k`.

### 4.3 Give each leaf its own face
All corners carry the normal of the plant's body, so a leaf turned to the lamp and one turned away get the same light. By night this is the whole difference between a plant and a green cloud. The true face costs nothing, `ddx/ddy` of the position are there already:

```hlsl
half3 F = normalize(cross(dpy, dpx)); half3 V = normalize(_WorldSpaceCameraPos - IN.worldPos);
F *= dot(F, V) < 0 ? -1 : 1;                                            // always the side one sees: also right for the underside
half near = saturate(1.6 - distance(IN.worldPos, _WorldSpaceCameraPos) * 0.12);   // full to 5 m, gone at 13 m
N = normalize(lerp(N, F, _Facet * near * solid));                       // _Facet 0.55 leaves, 0.35 blades, 0.7 big leaves
```
**Only for real geometry, never for cards** (a card would light up as a plane; tried in the bench on the present card shrub: lit side : far side falls from 1.5 back to 1.1). To tell them apart without a new channel: the generator writes `u + 1` for real geometry (textures repeat, so the same texel is read) and the shader takes
`solid = step(1, IN.uv_MainTex.x)`. Cards get the same effect from the Surf map, provided the atlas is baked with the full tilt of each leaf (do not flatten it: a leaf that stands 60 degrees off the card must have |xy| of 0.87) and `_Bump` is 1.
Two-sided rule: relief flips with the side (it does already), body normal does not, face normal always looks at the eye.

### 4.4 Shade that knows where the lamp is
`_Inside` darkens the inside evenly. A real bush under a lamp is bright towards the lamp and black behind. With openness (R) and the body normal N this is two instructions:

```hlsl
half shade = saturate(lerp(0.45 + 0.9 * dot(N, p.dir), 1, s.Open * s.Open));      // 1 at the outline, 0 deep inside on the far side
```
Multiply only the lamp's part with it (4.2), the ambient keeps `ao`. The builders must therefore fill R honestly: R = 1 only in the outermost 10-15 % of the plant's depth, 0.5 at a third, 0-0.15 at stems; for low plants also by height
(R = 0.35-0.5 at the root). Compute it with 32 rays through the plant's own cards rather than by distance from the centre: gaps then let light in where they are.
Calibrate once so that the mean of a lit bush stays (about x 1.2 on `col`).
Also: interreflection makes the dark inside greener: `ao = ao / (1 - albedo * (1 - ao))` per channel, 4 instructions, gain small.

### 4.5 Gloss: a point, not a veil
Today the baked sheen is `L1.r` with a rim factor: a broad pale veil on all glossy leaves. With the virtual lamp the highlight has a place and breaks up on relief and faces:

```hlsl
half g = s.Gloss * lerp(0.6, 1, sqrt(p.focus));                         // a wide source gives a wide highlight (Frostbite: smoothness * sqrt(|L1|))
half3 r = reflect(-V, n);
half so = saturate(lerp(0.55 + dot(r, N), 1, s.Open));                  // a mirror ray that goes into the plant sees no lamp
half fres = 0.04 + 0.5 * pow(1 - saturate(dot(n, V)), 5) * g;
spec  = p.col * Sheen(n, normalize(p.dir + V), g) * shade * so * saturate(dot(n, p.dir) * 4);
spec += max(0, lin_r) * (1 - 0.7 * p.k) * g * so * fres * 1.5;          // the sky in wax: at dusk the cool top light on camphor, aoki, ivy; lin_r = L0 + L1.r
```
In lamp light a waxy leaf is a dark leaf with a small white mark; put the energy there and take `_Under`, `dust` and age into the gloss (old leaves 0.5 of the young ones). `Sheen` is about 2.8 times the energy of a dielectric at gloss 0.35
(`(e+8)*0.04*gloss` against `(e+8)*0.005`): with a sharp direction this will sparkle; start at 0.4 of it and clamp `spec` at 0.6 before the bloom (threshold 1.0, intensity 3.26).

### 4.6 Light through the leaf
Three faults: the light goes through a whole bush (`Open` is linear), its colour is the surface colour times a constant, and it is added for ambient on every leaf (+35 % brightness for all, no contrast).
```hlsl
half3 tc = s.Albedo * sqrt(s.Albedo / max(max(s.Albedo.r, s.Albedo.g), 0.05)) * _TransTint.rgb;   // light that crossed the leaf is more saturated
half view = pow(saturate(dot(V, -normalize(p.dir + n * 0.3))), 2);      // seen against the lamp
half back = saturate(-dot(n, p.dir));                                   // the side one sees looks away from the lamp
e += tc_ratio * p.col * _Trans * s.Through * s.Open * s.Open * (0.35 * back + 0.65 * view);
```
(`tc_ratio` = `tc / s.Albedo`, since `e` is multiplied by the albedo later.) Thin and young leaves: brighter and yellower; thick ones (camphor, aoki, camellia) B = 0.15-0.3: nearly dark against the lamp with a yellow vein. Thickness is in the leaf, so
veins and overlaps must be dark in B: where two leaves lie on each other in the atlas, B is the product, not the maximum. That overlap pattern is what people know from looking up into a lit tree.

### 4.7 Coverage and edges
- The formula `(a - cutoff) / fwidth(a) + 0.5` is the right one (Golus). Two things around it are not:
- **The pictures by which families pass are taken without MSAA** (`IwWorldCapture.cs`: `antiAliasing = 1`), the game runs with 2x. Without MSAA, alpha to coverage is undefined ("results can be unpredictable", Unity manual); in the pictures only `clip(a - 0.3)` works, so
  they show harder and slightly fatter edges than the game. Lead: take the plant pictures with `antiAliasing = 2` (or both), otherwise builders repair faults the player never sees. The bench should resolve 2 samples as well.
- 2x MSAA has three coverage steps (0, 1/2, 1). A little noise that changes every frame hides in the grain and turns three steps into many: `a += (IwHash(pos.xy + frame) - 0.5) * 0.4 * (a > 0.05) * (a < 0.95);` 6 instructions, only at edges. Test it under the filter, keep it off in captures if it disturbs comparisons.
- Atlas alpha: render coverage 4 x 4 supersampled and store it as a **ramp of 3-4 texels** across the edge (distance, not blur; 0.5 on the outline). A magnified leaf at 0.5 m then keeps a round edge, and `fwidth` stays stable. Hard 0/1 alpha gives stair steps close up, a soft photo alpha gives a halo.
- Mips: `mipMapsPreserveCoverage` works per texture, not per cell. A cell of thin grass still loses area while a dense cell gains. Keep cells of similar density in one set, or write the mips yourself in `atlas.py` with one alpha scale per cell. Check: covered area of each cell at mip 3 and 4 within 10 % of mip 0.
- 4096 atlas with 16 texels of bleed: safe to mip 4 (one texel). Cells separated by 32 texels, otherwise far crowns pick up the neighbour's flowers.

### 4.8 Cards that look at you from the edge
`a *= saturate((abs(dot(F, V)) - 0.06) * 6);` for cards only (`1 - solid`), before the sharpening. 4 instructions. A card within 4-13 degrees of the line of sight melts away instead of drawing a line. Needs enough other cards behind it: true for crowns and beds, not for a tuft of two crossed cards.

### 4.9 Change of LOD
There is no fade today: `SetKitLods` sets heights only, so `dithercrossfade` in the pragma just doubles the variants. Unity's own fade is a 4 x 4 ordered pattern that stands still on the screen; §10.11 of the look forbids ordered dithering, and in a lamp pool one would see it.
Better: **whole leaves change, one after another**. The random number of the leaf (4.10) is the threshold, equal in both levels because the seed is the same:
```hlsl
#pragma multi_compile _ LOD_FADE_CROSSFADE        // and no "dithercrossfade"
#ifdef LOD_FADE_CROSSFADE
    half rnd = frac(IN.phase * 15.94);            // per leaf in LOD0, per card in LOD1
    clip(unity_LODFade.x > 0 ? unity_LODFade.x - rnd : unity_LODFade.x + rnd);
#endif
```
with `lodGroup.fadeMode = CrossFade; lodGroup.animateCrossFading = true;` (0.5 s by time: nobody stands inside a half exchange). Both levels are drawn for half a second. The change should happen where the coarser level is already good: compare the two at the switching distance with the filter, not without.
For trees one level up, trunk and big limbs must be the same mesh in LOD0-LOD2: the eye forgives leaves, not a branch that jumps.

### 4.10 Wind of a calm August evening
What a video of such an evening shows (light air to light breeze; Beaufort 2 = 1.7-3.1 m/s at 10 m height, half to 70 % of that at 2 m: "leaves rustle"; leaves and small twigs in *constant* motion are Beaufort 3, the evening of our game is not): nothing at all for seconds, then a breath that crosses the street in 3-6 s, tips of grass bow and come back slower than they went,
single leaves twitch while their neighbours stand still, the willow strands swing out of step, trunks never move. Ours: one flutter of 1.37 Hz on every leaf all the time with a wave length of 1.3 m, so whole boughs wobble like jelly, and the lowest strength is 0.4, never 0.
```hlsl
half leaf = frac(v.color.a * 15.94);                                   // see the contract below
float s = t * 0.23 + leaf * 13.0 - along * 0.06, id = floor(s), q = frac(s);          // slots of 4.3 s, shifted per leaf and along the wind
half on = step(frac(sin(id * 12.99 + leaf * 78.2) * 43758.5), 0.10 + 0.65 * gust);    // in still air 1 leaf in 10, in a breath 3 of 4
half env = on * q * 32.6 * exp2(-17.3 * q);                             // full after 0.4 s, 17 % after 1.5 s, gone before the slot ends
float f = sin(t * (19.0 + 16.0 * leaf)) * env;                          // 3.0-5.6 Hz
...
v.normal = normalize(v.normal + mul((float3x3)unity_WorldToObject, float3(f, 0, -f)) * 0.35);   // the leaf turns: under a lamp it blinks
```
Gust: replace the pure sine square by an attack of 1.5 s and a decay of 4 s (`g = saturate(1.4 * g) * ...` or a one-row noise texture), and let 0.2 fall to 0.05. Branch 0.4-1 Hz in the breath only; amplitude at the tip: grass 2-6 cm, garden shrub 1 cm, crown twigs 2-4 cm, willow strand 10-20 cm at 0.25-0.35 Hz.
Cost: about 20 vertex instructions, none per pixel.
**Contract (works with what is there):** vertex colour A = (branch 0..15 x 16 + leaf 0..15) / 255. As "phase of the branch" it stays valid (leaves of one branch differ by 0.06), and `frac(A * 15.94)` is the number of the leaf. Builders give one number to all corners of a leaf or card.

### 4.11 The contact shadows do not know that plants move
AO of the look (PPv2 Scalable Ambient Obscurance) asks for `Depth | DepthNormals` (`ScalableAO.cs` line 41). In Forward the depth-normals picture is drawn with Unity's replacement shader `Internal-DepthNormalsTexture`: no wind, no push, bent normals, own alpha test.
So while the grass gives way to the player its dark outline stays standing, and body normals that do not fit the surface give false dark spots. Captures never show it (wind 0). Repair: a copy of that shader in Graphics Settings ("Depth Normals: custom shader") with one more SubShader for a RenderType `IwFoliage` that uses the same vertex offset and writes the face normal.
Consequence for budgets: **every plant triangle is drawn three times** (depth, depth-normals, colour), by day a fourth and more for the sun's cascades. Low tufts beyond 25 m gain nothing from AO of 0.25 m radius.

### 4.12 One light for a whole tree
Kit pieces take one probe in the middle of their box; two trees of the town have a volume (`SetTreeLights`). A crown of 6 m beside a lamp of 4.5 m is then lit from one direction with one strength: bottom and top alike. Counted in the layout (lamps only, without shop windows): 9 trees within 4 m of a lamp, 16 within 6 m, 29 within 8 m. For the 16 within 6 m: volume of 4 x 8 x 4 as already written, `TreeLit` rule widened from machines to all lamps.
No pixel cost with 4.1, one 3D texture of about 2 kB each; they leave static batches, so count draw calls. The same for the green curtain and long planters under a porch lamp (2 x 2 x 2).
Later, if the pools still look soft: a map of the town with the nearest lamp per metre (offset x, y; height; colour index; 512 x 256, 0.5 MB, one read in the vertex shader) gives exact directions and the fall-off inside one plant; the probe then only says how much of it arrives.

### 4.13 Smaller points
- `_Dust` mixes towards 0.44 grey after the tint: on a dark leaf (albedo 0.15-0.2) it lifts the value by 10-18 % at `_Dust` 0.35 and by up to 78 % at 1, so weeds turn pale in the pools. Scale it with the leaf's own value: `lerp(col, grey * half3(1.15, 1.07, 0.92) + 0.02, up)`.
- `_Variation` changes only warm/cool. Add value: +-8 % by plant; the eye reads value first under this filter.
- `o.Leaf` for LOD2+ : fade `_Bump` out with distance (`* near2`): relief under one pixel is noise without temporal AA (Toksvig). 1 instruction.
- Gamma project: mips of the colour map average in gamma space, so contrast-rich cells (white petals between dark leaves) get darker far away than the same thing seen near (one quarter petals of 0.85 between leaves of 0.2: 0.36 instead of 0.48; for leaves alone it hardly matters). Average flower cells in linear light in `atlas.py`, or lift the far levels of family F by tint.
- Order of work in the plan: atlases first, light later. Turn it round: **4.0 to 4.6 before the first judged picture**, because they decide which atlas details can be seen at all. A leaf atlas judged in the old light gets painted contrast, which then doubles with the new.

## 5. The bar of each family

"Checks" are meant for the bench or a script, filter off unless it says otherwise. Common to all: the numbers of part 3; contrast std / mean of luma inside a lamp-lit clump >= 0.35; covered area of a cell at mips 3 and 4 within 10 % of mip 0; neighbouring levels at
their switching distance: mean luma within 4 %, outline area within 6 %; mean albedo within 8 % of the old one; green / red <= 1.45; no two equal variants within 6 m with yaw closer than 40 degrees.
(Today by that rule in the layout: 322 of 687 weeds, 107 of 236 flower beds, 119 of 153 crop rows, 37 of 203 pots have such a twin.)

**G, grass. Best: Ghost of Tsushima near, Kingdom Come 2 as a verge, Black Myth in joints.**
Beat them with: straw and seed heads (they have none or one kind), three widths of blade in a clump, thatch and soil at the foot, runners that cross the kerb, species that grow in Saitama's joints. Do not try to win by number.
Checks: 15-40 clumps per m2 with 5-25 blades; blade width 2-7 mm by species in LOD0, never under distance / 935 at the end of a level; tallest : shortest >= 3 : 1 in each m2; lean 5-60 degrees; straw 15-35 % of the area; bare or thatch 10-25 % seen from 1.56 m;
at most 2,500 triangles per m2 (190 blades of 13 triangles to 400 of 6); end of the blades against the ground texture: step in mean luma under 5 %.

**W, wild herbs and climbers. Best: The Last of Us Part II (07, 13).**
Beat it with: leaves of three sizes on one shoot (theirs are one size), tips that hang free 5-40 cm, the hour of the day (snake gourd in bloom only at night), old brown leaves behind the green ones, a bare wall between shoots.
Checks: largest : smallest leaf on one shoot >= 3 : 1; leaf 1-6 cm before the wall, no leaf inside it (rays); at least 20 % of the outline are free tips; 3 depths; holes or brown in 5-10 % of leaves; every herb recognised by name by a fresh reader in the bench picture at 1 m, 4 of 5 species.

**F, flowers. Best: Death Stranding 23 (petals), Rapture 02 (bed).**
Beat them with: age. Buds, open, wilting, seed in one bed; petals on the soil; heads that nod. One or two colours a bed, not a mixture (the rule of Yotei's art director).
Checks: buds : open : wilting about 3 : 5 : 2 (none over 60 % open); heads within +-30 degrees of the light, none two the same way within 30 cm; colour of the flowers <= 25 % of the bed's area in a small garden; soil seen through 10-20 %; petals of LOD0 2 x 3 faces; fallen petals 5-20 per m2 where the species drops them.

**P, pots, green curtains, vegetables. Best: Death Stranding 2 (15) for one pot; for a group nobody.**
This is the family where the title "best in the world" is really free. Beat them with: the group as a person's work: old and new pots mixed, a styrofoam box, a paint bucket, one dead plant, one empty pot stacked in another, supports with string, hose, watering can, saucers, dry leaves behind.
Checks: at least 3 kinds of pot in a group of 5; rim 8-12 mm thick, soil 2-4 cm below it and not level; tilt 1-3 degrees; lime or algae line in the lowest 20 %; at least one plant leans over the rim beyond the pot by a quarter of its height; no more than 2 of 5 plants in best health; pot touches the ground (gap 0, dark line, dirt ring on the paving).

**T, trees. Best: Forza Horizon 6 (07) by day, Ghostwire (06) for a willow at night, Tsushima (00) for a crown.**
Beat them with: a crown that is lit from the lamp's side and black behind (nobody does it with baked light), sky holes, the marks of the yearly pruning on street trees (knobs, long new shoots), bark of the species at eye height, where we stand next to it.
Checks: sky through the crown 15-30 % (zelkova, cherry), 5-12 % (camphor); under a lamp lit side : far side >= 4 : 1 in linear light, by day lit : shade <= 6 : 1; flare 1.4-1.8 x the trunk in the lowest 0.4 m; bark 1 texel per pixel at 0.6 m (1,560 per m) or a detail map; trunk and limbs the same mesh in LOD0-LOD2; at least 5 twig cells per species;
bare twig ends at the outline 3-6 per m2 of crown.

**M, wood on the mound. Best: Rise of Ronin (07) for bamboo, Lushfoil (14) for black.**
Beat them with: canes of three ages (powdery green, yellow green, grey), 5-10 % dead or leaning, sheaths at the foot, culm leaves on the ground, light only from the town's side at night.
Checks: cane diameter 3-11 cm in one stand; hue of canes spread over >= 25 degrees; node distance grows from 12 to 35 cm up to the middle; ground: 100 % covered with leaves under bamboo, no green carpet; at night mean luma of the inside < 6 of 255 with an outline against the sky.

**S, shrubs, hedges, conifers. Best: The Last of Us Part II (07) for the free shrub, Rapture (03) for the street.**
Beat them with: the clipped face: cut leaves and twig ends in one plane, brown inside behind 5-10 cm of green, holes at the foot, new shoots 3-15 cm above the last cut (August, seven weeks after the June cut), spider webs with dust.
Checks: hedge face even within +-3 cm but its outline rough by 3-15 cm at the top; see-through holes 2-5 % in the lowest 40 cm; leaves with gloss (aoki, photinia, camellia): 1-3 % of the pixels are highlights under a lamp, 0 inside the plant; pad pine: stems visible between pads, pad underside flat and dark.

**E, earth, moss, litter. Best: Stalker 2 (08) for straw, Black Myth (00) for moss, Forza Horizon 6 (07) for a kerb.**
Beat them with: litter that knows the wind and the broom: thick in corners, behind pots and on the lee side of kerbs, none on the trodden line; edges that never run parallel to the kerb.
Checks: 80 % of the litter in 20 % of the area; leaves have 1-3 cm of height and throw a contact shadow; species of the litter = the tree above; the border of moss or soil has a fractal edge (length over 10 cm steps at least 1.6 x the straight line); no visible repeat of the ground texture in a 12 x 12 m view from above; mean albedo of dry soil 0.35-0.45 in gamma, wet 0.2-0.28.

### Order of attack
P, then S and W in the lamp pools, then G in joints and verges, then T. F, M and E carry these. 104 of the 1,842 plants of the layout stand within 5 m of a lamp (31 flower beds, 29 pots and groups, 17 weeds): **these are the plants one really sees at dusk and night; judge every family there first.**

## 6. Sources

[1] gdcvault.com/play/1027214 (Wohllaib, talk) · [2] threadreaderapp.com/scrolly/1688939411575119872 (summary of the talk) · [3] projet.liris.cnrs.fr/origami/topics/gdl/gdl_talk_49/GDL26.03_2025.pdf (slides about it: 1M / 83k / 2.5 ms, vertices, shadow) ·
[4] blog.playstation.com/?p=345372 (effects: gust layers, damped push, leaves) and cainrademan.github.io/Unity-Grass (a rebuild in Unity) · [5] blog.playstation.com/?p=411201 (Yotei, technique) · [6] automaton-media.com/en/?p=52244 (Yotei, art) ·
[7] gdcvault.com/play/1025530 (Horizon vegetation) · [8] cnblogs.com/cainiao001/p/10635721.html (machine transcript of it, partly garbled) · [9] guerrilla-games.com/read/adventures-with-deferred-texturing-in-horizon-forbidden-west ·
[10] shacknews.com/article/115067/red-dead-redemption-2-pc-graphics-settings-guide · [11] advances.realtimerendering.com/other/2016/naughty_dog/NaughtyDog_TechArt_Final.pdf · [12] 80.lv/articles/how-naughty-dog-created-the-immersive-world-of-the-last-of-us-part-ii ·
[13] massive.se/?p=18290 · [14] gpuopen.com/learn/mesh_shaders/mesh_shaders-procedural_grass_rendering · [15] dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage · [16] pcgamer.com and creativebloq.com on the Witcher 4 demo ·
[17] remedygames.com/article/how-northlight-makes-alan-wake-2-shine · [18] enginearchitecture.org/downloads/REAC_2024_Remedy.pdf · [19] enginearchitecture.org/downloads/REAC_2025_Indy.pdf · [20] developer.nvidia.com/blog/path-tracing-optimizations-in-indiana-jones-opacity-micromaps-and-compaction-of-dynamic-blass ·
[21] docs.unity.com/en-us/speedtree-runtime-sdk/10/gpu-performance · [22] docs.unity.com/en-us/speedtree-modeler/10/games-export-options · [23] news.xbox.com/en-us/?p=201803 · [24] developer.nvidia.com/gpugems/GPUGems3/gpugems3_ch16.html ·
Light: ppsloan.org/publications/StupidSH36.pdf (Sloan 2008) · grahamhazel.com/blog/2017/12/22/converting-sh-radiance-to-irradiance (Hazel) · media.contentapi.ea.com/content/dam/eacom/frostbite/files/gdc2018-precomputedgiobalilluminationinfrostbite.pdf (O'Donnell) ·
wind scale: rmets.org/metmatters/beaufort-wind-scale · alpha to coverage: Golus, "Anti-aliased Alpha Test: The Esoteric Alpha To Coverage", bgolus.medium.com.
Numbers in part 5 without a source are targets set here from the research of the families, from the pictures and from arithmetic; correct them when a photograph of the real plant says otherwise.
