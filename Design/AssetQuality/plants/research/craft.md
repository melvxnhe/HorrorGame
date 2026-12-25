# Craft research: how to make the best plants (families G W F P T M S E)

For builders and the lead of thread B. Read part 3 and 4 before building; part 5 has the bar of each family. Pictures to compare with: `/home/user/pw/ref/games/<game>/` and `index.json` (this machine only, never committed).
State: first version, parts 3 and 4 complete; parts 1, 2 and 5 follow.

## 3. The 25 tells of game plants, ranked by gain per cost

Rule of thumb behind the ranking (1080p, FOV 60: 1 m at 1 m = 935 pixels; filter on): the grain has blocks of 4.5 rows and an amplitude of 4 of 255, the bleed smears about 20-40 pixels to the right.
A leaf-to-leaf contrast of 15 % is 2 of 255 in a place with mean 12 (nobody sees it) and 9 of 255 in a lamp pool with mean 60 (everybody does). So **at dusk and night a plant is judged by (1) its outline against
something lit, (2) the light and shade inside lamp pools, (3) movement**; fine colour texture counts only by day and within about 6 m of a lamp. Vertical fineness survives the filter, horizontal fineness does not: a blade
that leans is seen, a row of upright blades melts.

"Who": S = shader (once, for all), W = wind script, L = lead (scene builder), others = family. Gain 1-5, cost in work 1-5 (5 = days); running cost in words.

| # | Tell | What to do here | Who | Gain | Cost |
|---|---|---|---|---|---|
| 1 | **Every leaf of a plant has the same brightness** at dusk and night: probe light on a bent normal has no contrast from leaf to leaf | One virtual lamp fitted out of the probe (4.2) + the real face of the leaf mixed into the normal (4.3). Check: standard deviation of luma inside a lamp-lit clump over its mean at least 0.35 (filter off) | S | 5 | 1 |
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
belong to `IwFoliage.shader` and its copy in `bench.py`. Costs are ALU instructions per pixel unless said otherwise (a leaf pixel costs about 90-120 today; multiply by an overdraw of 3-6 in crowns).

### 4.1 Read the probe once (a bug of speed, fix it first)
The head of the shader says "from ONE set of coefficients", but for plants with a light volume (all weeds, shrubs, mound trees) `SHEvalLinearL0L1_SampleProbeVolume` is called three times: **nine 3D texture reads per pixel instead of three**.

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
    r.w += unity_SHBr.z / 3; g.w += unity_SHBg.z / 3; b.w += unity_SHBb.z / 3;   // Unity folds -L20 into the constant: give the true mean back
}
```
Gain: 6 texture reads per pixel, which pays for everything below. (When the last line is used, add the L2 part as `SHEvalLinearL2(n) - unity_SHB*.z / 3`, or drop L2, see 4.2.)

### 4.2 The probe is wrong exactly where we look: under lamps
A linear L1 probe cannot show one lamp. Measured here (numpy, 20,000 directions, truth = integral over the hemisphere; error = rms in % of the brightest value; "focus" = |L1| / 2 L0):

| Light at the place | focus | brightest side, L1 linear | directions that come out pure black | error L1 linear | error L1+L2 | error **new**, volumes (L1) | error **new**, kit (L1+L2) |
|---|---|---|---|---|---|---|---|
| post lamp above | 0.70 | 76 % of the truth | 16 % | 12 | 3 | **1** | **1** |
| lamp to the side | 0.83 | 76 % | 22 % | 12 | 3 | **0** | **0** |
| shop window, large | 0.72 | 80 % | 17 % | 9 | 1 | 4 | 4 |
| dusk sky only | 0.37 | 100 % | 0 % | 0 | 0 | **0** | **0** |
| dusk sky + lamp | 0.51 | 84 % | 1 % | 10 | 2 | 5 | 3 |

So weeds (L1 volumes) under a lamp are a quarter too dark on the lamp side and black behind, while a pot beside them (L1 + L2) is right: that is one reason why weeds and shrubs never look as if they stood in the same light. The repair
is one line on top of the linear value. It keeps L0 and L1 of the probe exactly (the mean brightness of the picture does not move) and yields a **virtual lamp** (direction, colour) that relief, gloss, light-through and shade can use like a real one:

```hlsl
struct IwLamp { half3 dir, col, amb; half k, focus; };               // col = light of the virtual lamp on a surface that faces it
IwLamp IwFit (half4 r, half4 g, half4 b)
{
    IwLamp o; const half3 Y = half3(0.30, 0.59, 0.11); half3 L0 = half3(r.w, g.w, b.w);
    float3 v = r.xyz * Y.x + g.xyz * Y.y + b.xyz * Y.z; float m = max(length(v), 1e-5);
    o.dir = v / m; o.focus = saturate(0.5 * m / max(dot(L0, Y), 1e-5)); o.k = smoothstep(0.35, 0.70, o.focus);
    o.col = max(0, 2 * half3(dot(r.xyz, o.dir), dot(g.xyz, o.dir), dot(b.xyz, o.dir)));
    o.amb = L0; return o;
}
// diffuse light on normal n: linear L1 (+ (1-k) L2 where there is one) + correction towards "ambient + one lamp"; blue sky above and a warm lamp beside stay apart
half3 IwLight (IwLamp p, half3 lin, half x, half shade)               // lin = L0 + L1.n, x = dot(n, p.dir), shade = 4.4
{
    half3 lamp = p.col * p.k;
    return max(0, lin - lamp * (0.25 + 0.5 * x)) + lamp * saturate(x) * shade;
}
```
Cost about 30. The idea is known: fit a directional light to the L1 band (Sloan, *Stupid SH Tricks*, 2008), non-linear L1 (Hazel, Geomerics 2015: error 5-6 % in the same test, no direction for gloss), an imaginary lamp for baked gloss in Frostbite (O'Donnell, GDC 2018).
Without the correction a normal map does nothing useful at night: `L1.n` changes by at most a third of what the lamp does.
Then `k` is 0 under the open dusk sky and 1 in a lamp pool: soft plants in the open, modelled plants under lamps, without a switch.

### 4.3 Give each leaf its own face
All corners carry the normal of the plant's body, so a leaf turned to the lamp and one turned away get the same light. By night this is the whole difference between a plant and a green cloud. The true face costs nothing, `ddx/ddy` of the position are there already:

```hlsl
half3 F = normalize(cross(dpy, dpx)); half3 V = normalize(_WorldSpaceCameraPos - IN.worldPos);
F *= dot(F, V) < 0 ? -1 : 1;                                            // always the side one sees: also right for the underside
half near = saturate(1.6 - distance(IN.worldPos, _WorldSpaceCameraPos) * 0.12);   // full to 5 m, gone at 13 m
N = normalize(lerp(N, F, _Facet * near * solid));                       // _Facet 0.55 leaves, 0.35 blades, 0.7 big leaves
```
Cost 14. **Only for real geometry, never for cards** (a card would light up as a plane). To tell them apart without a new channel: the generator writes `u + 1` for real geometry (textures repeat, so the same texel is read) and the shader takes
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
spec  = p.col * p.k * Sheen(n, normalize(p.dir + V), g) * shade * so * saturate(dot(n, p.dir) * 4);
spec += max(0, lin_r) * (1 - 0.7 * p.k) * g * so * fres * 1.5;          // the sky in wax: at dusk the cool top light on camphor, aoki, ivy; lin_r = L0 + L1.r
```
Cost 25. In lamp light a waxy leaf is a dark leaf with a small white mark; put the energy there and take `_Under`, `dust` and age into the gloss (old leaves 0.5 of the young ones). `Sheen` is about 2.8 times the energy of a dielectric at gloss 0.35
(`(e+8)*0.04*gloss` against `(e+8)*0.005`): with a sharp direction this will sparkle; start at 0.4 of it and clamp `spec` at 0.6 before the bloom (threshold 1.0, intensity 3.26).

### 4.6 Light through the leaf
Three faults: the light goes through a whole bush (`Open` is linear), its colour is the surface colour times a constant, and it is added for ambient on every leaf (+35 % brightness for all, no contrast).
```hlsl
half3 tc = s.Albedo * sqrt(s.Albedo / max(max(s.Albedo.r, s.Albedo.g), 0.05)) * _TransTint.rgb;   // light that crossed the leaf is more saturated
half view = pow(saturate(dot(V, -normalize(p.dir + n * 0.3))), 2);      // seen against the lamp
half back = saturate(-dot(n, p.dir));                                   // the side one sees looks away from the lamp
e += tc_ratio * p.col * p.k * _Trans * s.Through * s.Open * s.Open * (0.35 * back + 0.65 * view);
```
(`tc_ratio` = `tc / s.Albedo`, since `e` is multiplied by the albedo later.) Thin and young leaves: brighter and yellower; thick ones (camphor, aoki, camellia) B = 0.15-0.3: nearly dark against the lamp with a yellow vein. Thickness is in the leaf, so
veins and overlaps must be dark in B: where two leaves lie on each other in the atlas, B is the product, not the maximum. That overlap pattern is what people know from looking up into a lit tree. Cost 12.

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
What a video of such an evening shows (light air to light breeze, 1-2.5 m/s in a street; Beaufort 1-2: "leaves rustle" begins at 1.6 m/s): nothing at all for seconds, then a breath that crosses the street in 3-6 s, tips of grass bow and come back slower than they went,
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
Kit pieces take one probe in the middle of their box; two trees of the town have a volume (`SetTreeLights`). A crown of 6 m beside a lamp of 4.5 m is then lit from one direction with one strength: bottom and top alike. For the landmark and street trees within 8 m of a lamp (about 20-25): volume of 4 x 8 x 4 as already written, `TreeLit` rule widened from machines to all lamps.
No pixel cost with 4.1, one 3D texture of about 2 kB each; they leave static batches, so count draw calls. The same for the green curtain and long planters under a porch lamp (2 x 2 x 2).
Later, if the pools still look soft: a map of the town with the nearest lamp per metre (offset x, y; height; colour index; 512 x 256, 0.5 MB, one read in the vertex shader) gives exact directions and the fall-off inside one plant; the probe then only says how much of it arrives.

### 4.13 Smaller points
- `_Dust` mixes towards 0.44 grey after the tint: on a dark leaf at night it lifts the albedo by 30-60 % and turns weeds pale in the pools. Scale it with the leaf's own value: `lerp(col, grey * half3(1.15, 1.07, 0.92), up)`.
- `_Variation` changes only warm/cool. Add value: +-8 % by plant; the eye reads value first under this filter.
- `o.Leaf` for LOD2+ : fade `_Bump` out with distance (`* near2`): relief under one pixel is noise without temporal AA (Toksvig). 1 instruction.
- Gamma project: mips of the colour map average in gamma space, so contrast-rich cells (white petals between dark leaves) get darker far away by up to 15 %. `atlas.py` should average in linear light when it writes the mips, or the F family lifts far levels by tint.
- Order of work in the plan: atlases first, light later. Turn it round: **4.1 to 4.6 before the first judged picture**, because they decide which atlas details can be seen at all. A leaf atlas judged in the old light gets painted contrast, which then doubles with the new.
