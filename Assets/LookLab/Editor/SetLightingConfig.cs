// SetLightingConfig.cs  -  every lighting value of the demo set in one place (report §7, §10.3), so that tuning = changing numbers and
// re-running SetBuilder.BuildEveningBatch + BakeEveningBatch. Values are the report's; tuning deviations get a DECISIONS.md row.
//   Evening and night share geometry and layout; they differ only in a TimeSet (lamps, sun colour, sky): §10.3 step 11.
using UnityEngine;

namespace LookLab.EditorTools
{
    /// <summary>Time-of-day specific values (§10.3 step 7 and 11).</summary>
    public class TimeSet
    {
        public string name;               // "Evening" / "Night"
        public string sceneName;          // LookLab_Evening / LookLab_Night
        public bool lampsOn;              // Mixed lamps enabled and lamp shades emissive (night: inactive, so no shadowmask is written)
        public Color sunColor;            // dusk (0.49, 0.18, 0.16), night (0.14, 0.25, 0.34)
        public float sunIntensity = 0.48f;
        public Vector3 sunForward;        // direction the light travels
        public string skyMaterial;        // Assets path of the Skybox/Cubemap material
        public float reflectionIntensity = 1f;   // the three interior reflection probes (G27/G32; the report states no value, §7, §10.3 step 9)
        public float indirectIntensity = 1f;     // Lighting Settings "Indirect Intensity" (G32 lever 5; Unity default 1; §10.3 step 8: the original lightmapper is unknown)
        public float gain;                // final gain of the look preset for this scene (x1.3 evening, x2.0 night): informational, the preset owns it
    }

    public static class SetLightingConfig
    {
        // ---- environment (§10.3 step 4, §10.2 step 7)
        public static Color Ambient = new Color(0.158f, 0.162f, 0.165f);     // Environment Lighting Source = Color; product of (0.096, 0.098, 0.100) x 1.65
        public static bool Fog = false;                                      // §10.3 step 13

        // ---- baked fill (§10.3 step 5): white Area lights, Baked only
        public static Color FillColor = Color.white;
        public static float FillIntensity = 0.2f;
        public static float NightFillIntensity = 0.2f;                       // night scene fill intensity: the §10.3 step 5 value (G20 removed in the walk-mean pass, G31)
        public static float FillWidth = 1.2f;                                // sizes 1.2 x 0.75..1.72 m; heights are given per light in SetBuilder

        // ---- practical lamps (§10.3 step 6): Point, Mixed, soft shadows. Ranges per lamp are in SetBuilder (3.2..4.6 m).
        public static Color LampColor = new Color(0.91f, 0.55f, 0.35f);
        public static float LampIntensity = 1f;
        public const int MaxMixedOverlap = 4;                                // Shadowmask limit

        // ---- sun / moon (§10.3 step 7): Directional, Realtime, soft shadows
        public static float SunIntensity = 0.48f;

        public static TimeSet Evening = new TimeSet
        {
            name = "Evening", sceneName = "LookLab_Evening", lampsOn = true,
            sunColor = new Color(0.49f, 0.18f, 0.16f), sunIntensity = 0.48f,
            // low sun from the west-south-west, travelling east and slightly north, 12 degrees above the horizon: it comes in through the west window
            sunForward = new Vector3(0.94f, -0.21f, 0.27f),
            skyMaterial = "Assets/LookLab/Art/Generated/Materials/Sky_Dusk.mat", gain = 1.3f,
            reflectionIntensity = 0.0f, indirectIntensity = 0.5f,     // G32: evening only (blacks, walk mean), LIGHTING.md section 13
        };

        public static TimeSet Night = new TimeSet
        {
            name = "Night", sceneName = "LookLab_Night", lampsOn = false,
            sunColor = new Color(0.14f, 0.25f, 0.34f), sunIntensity = 0.48f,
            // G30 (reviewer A5): moon high in the north-north-east (44 degrees up), travelling south-south-west. Every window faces south or west,
            // so no direct moonlight enters the rooms (§7: "interiors receive almost no directional light; blue appears in windows and exteriors
            // only"); the yard, street and the house fronts across the street seen through the windows stay moonlit. Was the dusk direction.
            sunForward = new Vector3(-0.35f, -0.70f, -0.62f),
            skyMaterial = "Assets/LookLab/Art/Generated/Materials/Sky_Night.mat", gain = 2.0f,
            reflectionIntensity = 1.0f, indirectIntensity = 1.0f,     // night: Unity defaults; blacks and 12.5 met without them (G32)
        };

        // ---- lightmapping (§10.3 step 8) -> LightingSettings asset next to the scene
        public static int LightmapMaxSize = 512;
        public static float LightmapResolution = 10f;                        // texels per unit
        public static bool CompressLightmaps = true;
        public static int DirectSamples = 128, IndirectSamples = 1024, EnvironmentSamples = 256;   // Progressive CPU (§10.3 step 8: original not recoverable)
        public static int Bounces = 2;
        public static LightingSettings.FilterMode Filtering = LightingSettings.FilterMode.Auto;     // Auto / None / Advanced
        public static float LightmapPadding = 2f;                            // texels; the lightmapper default

        // ---- probes (§10.3 step 9)
        public static float ProbeSpacing = 1.0f;                             // light probe grid, two heights
        public static float[] ProbeHeights = { 0.5f, 1.6f };
        public static int InteriorReflectionResolution = 128;
        // interior reflection intensity and lightmapper indirect intensity: per time of day in the TimeSets above (G32)
        public static int ExteriorReflectionResolution = 128;

        // ---- emissives (§10.3 step 10)
        public static float InteriorShadeEmission = 1.2f;                    // the only emitter above the bloom threshold (§7)
        public static float OtherEmission = 1.0f;                            // garden lamps, lit windows, ceiling fixtures
        public static Color ShadeTint = new Color(1.0f, 0.80f, 0.55f);
        public static Color WindowLitTint = new Color(1.0f, 0.85f, 0.55f);
    }
}
