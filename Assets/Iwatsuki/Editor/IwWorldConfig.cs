// IwWorldConfig.cs  -  every path, axis and lighting number of the Iwatsuki world builder in one place (WORLD.md, brief W§8, report §7 / §10.3).
// Tuning = change a number here and re-run IwWorldBuilder.BuildAllBatch + the two bakes. Look numbers (post stack, gains, presets) are NOT here:
// they belong to Assets/FtfLook and stay unchanged (CLAUDE.md hard rules). Deviations from the report get a DECISIONS.md row (proposed rows:
// Tools/world/unity/README.md).
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    /// <summary>Time-of-day values of one world scene (§10.3 steps 7, 11; W§8).</summary>
    public class IwTimeSet
    {
        public string name;               // "Evening" / "Night" / "Day"
        public string sceneName;          // Iwatsuki_Evening / Iwatsuki_Night / Iwatsuki_Day
        public bool night;
        public bool day;                  // W33: daytime variant (lamps off, day-off emissives swapped, no night emissives at run time)
        public Color ambient = IwWorldConfig.Ambient;   // §10.3 step 4 value for evening / night; brighter for the day (W33)
        public bool lampsOn;              // street lamp and lantern lights (and their Mixed shadowmask channels)
        public Color sunColor;
        public float sunIntensity = 0.48f;
        public float sunAzimuth;          // compass bearing the light COMES FROM (0 = N, 90 = E)
        public float sunElevation;        // degrees above the horizon
        // Dusk and night (graphics loop r2, P1; FR-290): the sun is below the horizon and the moon stands behind haze, so both are Baked and wide: no
        // knife-sharp red patches, no pole shadows like skid marks, and no shadow map to draw. By day (skyAngle 0) the sun is drawn at run time, with hard shadows.
        // A second Baked light is the bright side of the sky itself (the afterglow, the city behind the houses): it gives the walls between the lamps a
        // light and a dark side where the flat ambient gave one grey. Both reach cars and people through the light probes.
        public float skyAngle;            // width of the sun's or moon's light in degrees; 0 = Realtime with hard shadows
        // FR-593: how much light the sunlit ground throws back into the shade (1 = as in nature, 0 = none, the sun is Realtime). Above 0 the sun is Mixed and the
        // scene bakes with "Baked Indirect": sun and shadows stay as they are, the bake gets the light that has bounced, no shadowmask is written.
        public float sunBounce;
        public float skyElevation;        // its height in the bake (a wide light at 6 degrees would lie half under the ground)
        public float skyIntensity;
        public Color glowColor; public float glowIntensity, glowAzimuth, glowElevation, glowAngle;      // glowIntensity 0 = none
        public string skyMaterial;
        public float reflectionIntensity = 1f;
        public float indirectIntensity = 1f;
        public string preset;             // FtfLook preset state of the walking rig (informational: the rig picks lit / dark itself)
        // ==== THE LIGHT BALANCE of the town (graphics loops r1 and r2). Turn these, and nothing else, to bring the walk means back to
        // evening 23.5 and night 12.5; what each one does to the mean is written in Design/FullReview/graphics/r2/P1_result.md.
        // Order (measured): evening SkyDuskExposure (no bake), then glowIntensity to get brighter or all lamp scales together to get darker; night the lamp
        // scales together. The road under the strongest lamps is at 65-75 of 255 in the evening and 45-50 at night: not more than +10 % on the lamps.
        // The size of a pool is its cone's outer angle (PoleSpotAngle ...; its soft rim is LampInner): the shape of the light, not a lever for the mean.
        // Units: factors on the layout / light source intensity. Gamma project: the lightmapper converts intensity to linear (I^2.2), bakes, and
        // stores the lightmap gamma-encoded again: the baked value scales LINEARLY with the factor but falls off only as ~1/d^0.9. The edge of a
        // pool therefore has to come from the cone, not from the distance (W10 tuning; LIGHTING.md section 14).
        public float poleLampScale = 1f;      // road lamps on poles, 7.2 m (core cone)
        public float laneLampScale = 1f;      // the same lamps hung at 4.8 m in the lanes
        public float securityLampScale = 1f;  // small security lamps, 4.5 m
        public float lanternLampScale = 1f;   // castle-town lanterns
        public float portLampScale = 1f;      // post light of the scooter ports
        public float lampFillScale = 0.25f;   // soft fill round every lamp head: wall, pole, eaves (x the lamp's core)
        public float smallLampScale = 1f;     // the small lamps with a weak bulb: wooden lanterns, enamel shades, canopy (FR-292)
        public float parkLampScale = 1f;      // posts on the plaza, lamp of the relay cabinet (3.4 m)
        public float shopLight = 1f;          // lit shop windows, convenience store, hall
        public float signLight = 1f;          // lit sign bands and the store's sign
        public float vendingLight = 1f;       // vending machines
        public float boothLight = 1f;         // phone box
        public float porchLight = 1f;         // small lamps at doors and gates
        public float breathStrength = 1f;     // coloured light of signals and crossing lamps on the road (run time)

        public Vector3 SunForward
        {
            get
            {
                // light travels from the azimuth towards the opposite bearing, downwards
                float az = (sunAzimuth + 180f) * Mathf.Deg2Rad, el = sunElevation * Mathf.Deg2Rad;
                return new Vector3(Mathf.Sin(az) * Mathf.Cos(el), -Mathf.Sin(el), Mathf.Cos(az) * Mathf.Cos(el)).normalized;
            }
        }
    }

    public static class IwWorldConfig
    {
        // ---------------------------------------------------------------- paths (WORLD.md "Pipeline" and "Folders and owners")
        public const string Root = "Assets/Iwatsuki";
        public const string LayoutPath = Root + "/Layout/iwatsuki_layout.json";
        public const string WorldArtDir = Root + "/Art/World";
        public const string KitArtDir = Root + "/Art/Kit";
        public const string ArtDir = Root + "/Art";
        public const string MaterialsDir = Root + "/Materials";
        public const string GeneratedDir = Root + "/Generated";                    // builder output (kit prefabs, surface map); rebuilt on every run
        public const string KitPrefabDir = GeneratedDir + "/Kit";
        public const string SurfaceMapPath = GeneratedDir + "/IwSurfaceMap.asset";
        public const string SceneDir = Root + "/Scenes";
        public const string RegistryDir = "Tools/world/materials";                 // relative to the project root (Unity's working directory)
        public const string NatureBakedIdsPath = RegistryDir + "/nature_baked_ids.json";   // nature owner: baked_ids, kind_to_kit, kit model heights
        public const string PropInstancesPath = KitArtDir + "/Prop_Instances.json";        // streets owner: per prop id FBX variant + material swaps (optional)
        public const string PropCollidersPath = KitArtDir + "/Prop_Colliders.json";        // streets owner: per Prop_ FBX the ground-level collider box (or none)
        // Skies (graphics loop round 1, FR-160 / FR-161): dusk and night are painted by Tools/world/sky/make_skies.py for this town (a flat plain, the
        // glow where the August sun went down, the city's light in the south). Before: the Look Lab's two photographs, which showed a glasshouse and
        // forested hills outdoors. The pictures hold what the camera should see before the look's gain, laid out to the north: tint 0.5 (none),
        // exposure 1, rotation 0. SkyExposure is the lever of the walk mean for the sky alone.
        public const string SkyDir = Root + "/Art/Skies";
        public const string SkyHdrDusk = SkyDir + "/iw_dusk_sky.exr", SkyHdrNight = SkyDir + "/iw_night_sky.exr";
        public const string SkyDuskMat = GeneratedDir + "/Sky_Dusk.mat", SkyNightMat = GeneratedDir + "/Sky_Night.mat";
        // Day sky (W33): Poly Haven "Kloofendal 48d Partly Cloudy (Pure Sky)", CC0 (CREDITS.md; Tools/world/sky/src), turned by the same script until its sun
        // stands at the bearing of the day sun, with the edge of the town along the horizon as in the other two (FR-591, FR-595).
        public const string SkyHdrDay = SkyDir + "/iw_day_sky.exr";
        public const string SkyDayMat = GeneratedDir + "/Sky_Day.mat";
        public static readonly Color SkyTint = new Color(0.5f, 0.5f, 0.5f, 0.5f);        // neutral (0.5 = no tint)
        public static float SkyDuskExposure = 0.65f, SkyNightExposure = 0.55f, SkyDayExposure = 0.8f;   // FR-231, FR-592 (day: make_skies.py DAY_EXPOSURE is the same number)
        // What windows, car paint and car glass mirror (IwSkyMirror.cginc): small cubes of the same skies with a dark row of houses along the horizon, from
        // the same script. Strength; and the baked light (Gamma luma) at which a surface mirrors fully: below it the place itself is dark.
        // By day the baked reflection probes do the work, the cube only adds the flat angles.
        public const string SkyReflDusk = SkyDir + "/iw_dusk_refl.exr", SkyReflNight = SkyDir + "/iw_night_refl.exr", SkyReflDay = SkyDir + "/iw_day_refl.exr";
        public const float ReflDusk = 2.05f, ReflNight = 2f, ReflDay = 0.5f;           // dusk 3.15 x SkyDuskExposure, as when it was set (2.4 at 0.76): the mirror goes with the sky one sees (C5E-1, FR-618)
        public const float ReflFullAtDusk = 0.06f, ReflFullAtNight = 0.03f, ReflFullAtDay = 0.25f;
        public const string AxisProbePath = KitArtDir + "/IW_AxisProbe.fbx";
        public const string CaptureDir = "Captures/world/unity";
        public static string ScenePath(IwTimeSet ts) { return SceneDir + "/" + ts.sceneName + ".unity"; }
        public static string EveningScenePath { get { return ScenePath(Evening); } }
        public static string NightScenePath { get { return ScenePath(Night); } }
        public static string DayScenePath { get { return ScenePath(Day); } }
        /// <summary>Every world scene, in build order (evening first = the player's start scene).</summary>
        public static IwTimeSet[] All { get { return new[] { Evening, Night, Day }; } }

        // ---------------------------------------------------------------- axis rule (WORLD.md "Coordinates") - THE one constant
        // Blender exports with -Z forward / Y up; Unity imports with bakeAxisConversion = false, i.e. Blender (x, y, z) -> Unity (-x, z, -y).
        // Every imported model sits under a wrapper with this local rotation, giving Blender (x, y, z) -> Unity (x, z, y).
        // IwWorldBuilder checks it on IW_AxisProbe.fbx (tip vertex at Blender (10, 20, 3) must land at Unity (10, 3, 20)) and, on FAIL,
        // prints the rotation that would pass. Change only this line.
        public static readonly Vector3 AxisWrapperEuler = new Vector3(0f, 180f, 0f);
        public static readonly Vector3 AxisProbeBlenderTip = new Vector3(10f, 20f, 3f);
        public static readonly Vector3 AxisProbeExpectedUnity = new Vector3(10f, 3f, 20f);
        /// <summary>Kit pieces face Blender -Y = Unity -Z (bearing 180) after the wrapper; a kit instance root therefore gets yaw = facing - 180,
        /// so the total yaw on the model is `facing` (WORLD.md: "Kit pieces: total yaw = facing").</summary>
        public static float KitRootYaw(float facing) { return facing - 180f; }

        // ---------------------------------------------------------------- environment (§10.3 step 4, §10.2 step 7, §10.3 step 13)
        public static readonly Color Ambient = new Color(0.158f, 0.162f, 0.165f);    // Source Color, (0.096, 0.098, 0.100) x 1.65
        public const bool Fog = false;

        // ---------------------------------------------------------------- lamps (§10.3 step 6, W§8)
        public static readonly Color WarmLamp = new Color(0.91f, 0.55f, 0.35f);       // the look's practical lamp colour: lanterns (W§8)
        public static readonly Color CoolLamp = new Color(0.86f, 0.93f, 1.00f);       // "slightly cool white" for ordinary pole lamps (W§8 recommendation)
        public const int MaxMixedOverlap = 4;                                          // shadowmask channels (§10.3 step 6)
        // Core cones (graphics loop r1, LI-7 / ST-5; was one 120 degree spot for every head, which lit the road evenly): full angle and tilt from
        // straight down towards the lamp's facing. The cone's own falloff is the pool's edge.
        public static float PoleSpotAngle = 74f, PoleSpotTilt = 10f;                    // 7.2 m: the pool ends 5.4 m from its middle
        public static float LaneSpotAngle = 96f, LaneSpotTilt = 10f;                    // 4.8 m: 5.3 m
        public static float SecuritySpotAngle = 100f, SecuritySpotTilt = 8f;            // 4.5 m, tight
        public static float PortSpotAngle = 100f, PortSpotTilt = 12f;                   // 3.1 m
        public const float LaneLampMaxY = 6f;                                          // a pole_arm head below this is a lane lamp
        public static float LanternSpotAngle = 86f;                                     // lanterns: one cone straight down from the post's middle (4.2 m on the ground) in the wide glow of the fill
        public const float LampFillRange = 7.5f;                                       // road poles (7.2 m: ends at the road); the smaller lamps in LampKind (IwWorldBuilder.Lighting.cs)
        // The Mixed lamps the player stands under light at run time with the legacy falloff in gamma space (0.1 at 7 m of 12), so the same number
        // is far dimmer than in a bake: their realtime core gets this factor, their bounce its inverse.
        public const float MixedCoreBoost = 1.8f;
        public static float LampInner = 0.3f;                                           // FR-291: share of a street lamp's cone in full light, then a smooth fall to its rim
        // The small lamps of FR-292: a bulb behind paper, a bulb under an enamel shade (both redder than the lantern posts), the plaza's neutral white.
        public static readonly Color PaperLamp = new Color(1.00f, 0.60f, 0.30f), BulbLamp = new Color(1.00f, 0.66f, 0.38f), CanopyLamp = new Color(0.95f, 0.96f, 0.92f);
        public static readonly Color SecurityLamp = new Color(0.86f, 0.95f, 0.92f), SecurityLampGreen = new Color(0.80f, 1.00f, 0.82f);
        public const float LampShadowRadius = 0.15f;                                   // baked soft shadow radius (m), informational
        // Light position vs the lamp geometry (integration 2026-12-08): Streets_Lamps builds the LED head box around layout.lamps.pos (LED face
        // 2.6 cm below it) and the lantern post's shaft through it, so a light AT pos is enclosed and every baked shadow ray is blocked.
        public const float PoleLightDrop = 0.12f;                                      // spot kinds: light 12 cm below pos (under the LED face)
        public const float LanternLightOut = 0.55f, LanternLightDrop = 0.32f;          // lantern3: under the globe that points along `facing`

        // ---------------------------------------------------------------- lightmapping (§10.3 step 8, scaled to a ~460 x 230 m core)
        public const int LightmapMaxSize = 1024;                                       // graphics loop r1 (FR-182; 512 before, §10.3 step 8): 3x the texels in fewer pages = fewer draw calls
        public const float LightmapResolution = 1.5f;                                  // texels per unit of what the density table does not name (IwWorldBuilder.LightmapScale.cs)
        public const float UnwrapMinTexels = 0.5f;                                     // density Unity's unwrap leaves chart gaps for (buildings, walls and flat ground bring their own UVs)
        public const bool BakedAO = true;                                              // FR-183
        public const float MaxChunkPageFill = 0.85f;                                   // a chunk may use at most this share of one 512 page
        public const bool CompressLightmaps = true;
        public const int DirectSamples = 64, IndirectSamples = 512, EnvironmentSamples = 256, Bounces = 2;   // lower than the rooms: 100x the area
        public const int LightmapPadding = 2;

        // ---------------------------------------------------------------- probes (§10.3 step 9)
        public const float ProbeRoadSpacing = 8f;                                      // light probes along every road polyline
        public static readonly float[] ProbeHeights = { 0.1f, 0.5f, 2.5f, 6.0f };    // GR-1: + one at the ground (wheels, planters, feet)
        public const float ProbeDedupCell = 2f;
        public const float ReflectionProbeSpacing = 60f;                               // along the walk route (+ one per spawn)
        public static readonly Vector3 ReflectionProbeSize = new Vector3(80f, 40f, 80f);
        public const int ReflectionProbeResolution = 128;

        // ---------------------------------------------------------------- time sets
        public static IwTimeSet Evening = new IwTimeSet
        {
            name = "Evening", sceneName = "Iwatsuki_Evening", night = false,
            // Dusk 18:40 mid-August, sunset ~18:30 (WORLD.md): the sun is ~2-3 deg below the horizon, street illuminance falls through the tens
            // of lux where Japanese photocell switches (JIS C 8369 type) turn street lamps on, so lamps are on; same as the report's evening
            // (practical lamps on, §10.3 step 6). Streets' lamp-head emission is evening + night to match (proposed DECISIONS row).
            lampsOn = true,
            sunColor = new Color(0.49f, 0.18f, 0.16f), sunIntensity = 0.48f,                  // §10.3 step 7
            sunAzimuth = 287f, sunElevation = 6f,                                               // LI-3: mid-August sunset over the plain (bearing 287); 6 deg: the roofs opposite cut the red light half way up a wall (tested 4, 6, 7.5, 10)
            skyAngle = 32f, skyElevation = 13f, skyIntensity = 0.48f,
            glowColor = new Color(0.40f, 0.30f, 0.42f), glowIntensity = 0.3f, glowAzimuth = 300f, glowElevation = 38f, glowAngle = 80f,
            skyMaterial = SkyDuskMat,                                                           // built by IwWorldBuilder.EnsureSkies (fix 11)
            reflectionIntensity = 0.0f, indirectIntensity = 0.55f,                              // U2 (DECISIONS U2-5): 0.5 -> 0.7; graphics loop r1: dark between the pools
            poleLampScale = 2.3f, laneLampScale = 2.5f, securityLampScale = 2.2f, lanternLampScale = 1.7f, portLampScale = 1.35f, lampFillScale = 0.5f, smallLampScale = 1.1f, parkLampScale = 1.9f,
            shopLight = 0.85f, signLight = 0.85f, vendingLight = 1f, boothLight = 1f, porchLight = 1f, breathStrength = 1f,
            preset = "WalkingLit",
        };

        public static IwTimeSet Night = new IwTimeSet
        {
            name = "Night", sceneName = "Iwatsuki_Night", night = true,
            lampsOn = true,                                                                     // WORLD.md: night = same world, lamps on, cold moon
            sunColor = new Color(0.14f, 0.25f, 0.34f), sunIntensity = 0.25f,                  // colour §10.3 step 7; 0.48 there, lower here so that the lamps lead on the fronts of Route 122 (FR-231)
            sunAzimuth = 120f, sunElevation = 25f,                                              // LI-3: the moon rises in the ESE, so the walls along the walk lie in shade and the lamps lead (was WNW 15)
            skyAngle = 7f, skyElevation = 25f, skyIntensity = 0.20f,
            glowColor = new Color(0.36f, 0.33f, 0.36f), glowIntensity = 0.12f, glowAzimuth = 200f, glowElevation = 24f, glowAngle = 75f,
            skyMaterial = SkyNightMat,
            // Look Lab night values (1 / 1) read a walk mean of 47 outdoors (open sky ambient, no room occlusion; reflections = specular lift,
            // G27 / G32): reflections 0 and indirect 0.3 from tuning round 1 (the G32 lever, now also at night). Proposed DECISIONS row.
            reflectionIntensity = 0.0f, indirectIntensity = 0.1f,
            poleLampScale = 1.0f, laneLampScale = 1.0f, securityLampScale = 1.15f, lanternLampScale = 1.05f, portLampScale = 0.55f, lampFillScale = 0.55f, smallLampScale = 0.6f, parkLampScale = 0.95f,
            shopLight = 0.45f, signLight = 0.45f, vendingLight = 0.7f, boothLight = 0.55f, porchLight = 0.42f, breathStrength = 1.2f,
            preset = "WalkingDark",
        };

        public static IwTimeSet Day = new IwTimeSet
        {
            // W33 (the human asked for a daytime version, 2026-12-09): mid-August ~15:30, sun from the WSW, lamps off. The report has no day
            // (it covers evening and night): every number here is our own, tuned on the walk captures (LOOK_LOG). Look stack unchanged: WalkingLit x1.3.
            name = "Day", sceneName = "Iwatsuki_Day", night = false, day = true,
            lampsOn = false,
            sunColor = new Color(1.00f, 0.95f, 0.86f), sunIntensity = 0.85f,
            sunAzimuth = 245f, sunElevation = 42f, sunBounce = 1f,
            skyMaterial = SkyDayMat,
            ambient = new Color(0.41f, 0.45f, 0.50f),                                           // FR-593: x1.15 with the brighter sky (0.36, 0.39, 0.43 before)
            reflectionIntensity = 0.5f, indirectIntensity = 1.0f,
            preset = "WalkingLit",
        };

        /// <summary>Day scene (W33): materials whose emission is switched off by day (lamp heads, lit windows, window glow in the facade atlases),
        /// matched on the material's clean name prefix. Shop fronts, signs, vending machines and signals keep glowing (they do by day too).</summary>
        public static readonly string[] DayNoEmissionPrefixes = { "IW_Lamp_LED", "IW_Lamp_Lantern", "IW_Light_", "IW_Window_Lit", "IW_Bldg_Facade", "IW_Bldg_SignSpot", "IW_Bldg_SignBandLit", "IW_Bldg_SignVertLit", "IW_Bldg_ShopGlassLit" };
        /// <summary>Lit house windows whose colour picture has the lamp light painted in (orange curtains, lamp discs, a blue television): by day they become the
        /// unlit window, which lies on the same UVs (FR-594). The doors and rims have no light in their colours.</summary>
        public static readonly string[] DayDarkWindows = { "IW_Window_LitWarm", "IW_Window_LitWarmEve", "IW_Window_LitCool", "IW_Window_LitCoolEve", "IW_Window_LitNight" };
        public const string DayDarkWindow = "IW_Window_Dark";
        public const string DayMaterialsDir = GeneratedDir + "/Day";

        // ---------------------------------------------------------------- traffic (fix 2026-12-09)
        /// <summary>FtfVehicleSpawner (car pass-bys along Route 122) in the world scenes. OFF: the spawner moves an invisible sound source along a
        /// straight line between Route 122's end points, i.e. through the player standing on the road, and there are no visible moving cars yet.
        /// Turn on again only together with visible cars on lane paths (proposed DECISIONS row).</summary>
        public const bool VehicleSpawnersEnabled = false;

        // ---------------------------------------------------------------- colliders and surfaces (S§5.2)
        /// <summary>Kit props: one BoxCollider around the ground-level footprint only (pole, base, body), from Prop_Colliders.json (streets owner,
        /// mesh vertices below PropColliderMaxHeight). Overhead parts (signal arms, mirror heads, sign heads, raised barrier arms) get none, so
        /// they never form invisible walls over the lanes. A kit missing from that file falls back to its bounds clipped to this height (WARN).</summary>
        public const float PropColliderMaxHeight = 2.2f;
        /// <summary>Validator walk sweep (IwWorldValidate): CharacterController-sized capsule along walk_route and walk_route_2.</summary>
        public const float SweepRadius = 0.3f, SweepHeight = 1.8f, SweepLift = 0.35f;
        /// <summary>Renderer / object names containing one of these get no MeshCollider (overhead wires, leaves).</summary>
        // "weed" / "trees" (integration 2026-12-08): Nature_Weeds (crossed grass cards along every core road) and Nature_MoundTrees would otherwise
        // get MeshColliders, i.e. invisible knee-high walls along the gutters.
        public static readonly string[] NoColliderTokens = { "wire", "cable", "leaves", "leaf", "foliage", "canopy", "decal", "marking", "weed", "trees", "detail" };
        /// <summary>U1: kit LODGroup switch heights (fraction of screen height): LOD0 above this, LOD1 below; culled below KitLodCullScreenHeight.
        /// The distances hold at Quality LOD bias 1 (FtfProjectSetup, FR-82): a parked kei car keeps LOD0 up to about 27 m.</summary>
        public const float KitLod0ScreenHeight = 0.11f;
        public const float KitLodCullScreenHeight = 0.012f;
        /// <summary>Chunk renderers that lie flat on the ground (road paint, decals, the far road strips, drain gratings): no shadow caster, they
        /// only cost a shadow pass (FR-84); and the knee-high weed belt at the railway fence (FR-199, cost only). The ground itself (Streets_Ground_Lots, Streets_GroundBase) stays on: it closes the scene from below in the bake.</summary>
        public static readonly string[] FlatTokens = { "markings", "_decal", "streets_backdrop", "weedslow" };
        public const string FlatRoadPrefix = "Streets_Roads_", FlatRoadToken = "_detail";
        /// <summary>Kit pieces without LODs and with bounds under this size go on the layer IwDrawDistance.SmallPropLayer (FR-83).</summary>
        public const float SmallPropMaxSize = 2f;
        /// <summary>Wide but low (FR-271): plants under SmallPropMaxSize high count as small up to this width (a weed patch of 0.4 x 2.1 m was drawn and
        /// cast shadows to the horizon); every piece under LowPropHeight goes on IwDrawDistance.LowPropLayer.</summary>
        public const float SmallPropMaxWidth = 4f, LowPropHeight = 0.65f;
        /// <summary>Static occlusion (FR-85): chunks that may hide things, when every material of the renderer is opaque.</summary>
        public static readonly string[] OccluderPrefixes = { "Bldg_", "Streets_Walls" };
        /// <summary>Of these chunks the opaque part of a mixed mesh hides things too (FR-270): houses with a pane or a chain-link fence in the same mesh, the café, the mound.
        /// Not Nature_MoundTrees: trunks hide nothing.</summary>
        public static readonly string[] SolidPrefixes = { "Bldg_", "Streets_Walls", "Cafe_" };
        public static readonly string[] SolidChunks = { "Nature_Mound" };
        public const float SmallestOccluder = 3f, SmallestHole = 0.25f;
        /// <summary>Material name keyword -> footstep surface (FtfAudio sets Wood, Carpet, Grass, Paving). First match wins; else DefaultSurface.
        /// A registry entry may name its surface directly with an optional "surface" field (unknown fields are allowed, WORLD.md).</summary>
        public static readonly string[][] SurfaceKeywords =
        {
            new[] { "Grass", "grass", "soil", "dirt", "earth", "weed", "moss", "lawn", "field", "plot", "gravel" },
            new[] { "Wood", "wood", "timber", "plank", "deck", "board" },
            new[] { "Carpet", "carpet", "tatami" },
            new[] { "Paving", "asphalt", "paving", "concrete", "kerb", "curb", "stone", "tile", "brick", "block", "road", "sidewalk", "manhole", "gutter", "metal", "steel" },
        };
        public const string DefaultSurface = "Paving";                                 // outdoors; the Look Lab default is Wood (proposed DECISIONS row)
        public const float SafetyGroundTop = -0.10f;                                   // invisible catch floor under the lowest ground (Streets_GroundBase -0.08; lanes -0.03, lots -0.055 lay below the old -0.02 top: first Unity run 2026-12-09)
        /// <summary>Ground snap of kit props and vegetation (integration 2026-12-08): the layout puts them at y 0, but off-road ground lies a few cm
        /// below street level (Streets_GroundBase -0.08, lots -0.06, Nature_Ground +0.02) and pavements at the kerb height (0.12-0.15). The
        /// highest upward-facing chunk surface within [y - SnapDown, y + SnapUp] under the footprint centre wins; outside that window the
        /// layout y stays (a WARN lists those). Props above SnapMaxLayoutY (wall plates) are never snapped. Mirrored in preview.py.</summary>
        public const float SnapUp = 0.25f, SnapDown = 0.15f, SnapMaxLayoutY = 0.5f;

        // ---------------------------------------------------------------- vegetation kind -> kit name keywords (nature owner names Tree_*)
        public static readonly string[][] VegetationKeywords =
        {
            new[] { "juniper_column", "junipercolumn", "juniper", "column" },
            new[] { "pine_niwaki", "pineniwaki", "niwaki", "pine" },
            new[] { "weeping_willow", "weepingwillow", "willow" },
            new[] { "ginkgo", "ginkgo", "icho" },
            new[] { "cherry", "cherry", "sakura" },
            new[] { "broadleaf", "broadleaf", "broad", "deciduous" },
            new[] { "bamboo", "bamboo" },
            new[] { "shrub", "shrub", "bush" },
            new[] { "weeds", "weeds", "weed" },
            new[] { "grass_patch", "grasspatch", "grass" },
            new[] { "hedge", "hedge" },
            new[] { "potted", "potted", "pot", "planter" },
        };
        /// <summary>Fallback only (a kind missing from nature_baked_ids.json kind_to_kit): kinds scaled in x/z by 2 x radius (and in y by height);
        /// every other kind is scaled uniformly by height. Kinds in kind_to_kit follow the nature contract: uniform height / model_height, clamped.</summary>
        public static readonly string[] SpreadKinds = { "shrub", "weeds", "grass_patch", "hedge", "bamboo" };
        /// <summary>Kinds without a collider (walk through).</summary>
        public static readonly string[] NoColliderKinds = { "weeds", "grass_patch", "tall_weeds", "vine_wall", "sunflower" };   // U2: walk-through summer weeds, wall vines, sunflowers
        /// <summary>Kinds with a trunk capsule instead of a bounds box.</summary>
        public static readonly string[] TrunkKinds = { "juniper_column", "pine_niwaki", "weeping_willow", "ginkgo", "cherry", "broadleaf", "street_tree", "crape_myrtle", "garden_tree" };   // U2: plaza street trees; FR-343: yard trees
    }
}
