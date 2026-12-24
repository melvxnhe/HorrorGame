// IwDrawDistance.cs  -  how far small street props are drawn and cast sun shadows (FR-83). The world builder puts every kit piece without
// LODs and under 2 m on the layer SmallProp (its renderers only; colliders stay on Default). Unity's per-layer distances end the sun shadow
// of that layer at ShadowDistance and the prop itself at DrawDistance; what is lower than a knee (weeds, pots, kerb stones) is on LowProp and
// ends at LowShare of that (FR-271), but never nearer than LowLeast (FR-422). Everything else keeps the camera's far plane and the quality level's shadow distance. The graphics quality setting calls SetDistances. Runs by itself in every scene, no component needed; the capture
// tool calls Apply. No per-frame garbage: a camera is written once per change.
// The moon (25 degrees high) stops casting shadows of everything beyond MoonShadow: a 15 m roof reaches 32 m there, what stands farther behind the viewer
// never comes into the picture, but Unity would draw it into the shadow map (FR-167). The sun at 6 degrees keeps the full distance.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Iwatsuki
{
    public static class IwDrawDistance
    {
        public const int SmallPropLayer = 9, LowPropLayer = 10;
        public const string SmallPropLayerName = "SmallProp", LowPropLayerName = "LowProp";
        public const float LowShare = 0.5f;                               // 100 m at the best quality: 0.65 m are 7 of 1080 rows there, a grain line and a half
        public const float LowLeast = 60f;                                // on Low and Medium too: at 30 m a bench is 20 rows high and would pop up in front of the player (CL-5)
        public const float DefaultShadow = 40f, DefaultDraw = 200f, MoonShadow = 100f;
        public const string MoonName = "Moon";                            // the world, rail and carriage builders name the night light so

        public static float ShadowDistance { get; private set; } = DefaultShadow;
        public static float DrawDistance { get; private set; } = DefaultDraw;

        /// <summary>How far the layer LowProp is drawn when SmallProp is drawn `draw` metres far (0 = no limit).</summary>
        public static float LowDistance(float draw) { return Mathf.Min(draw, Mathf.Max(draw * LowShare, LowLeast)); }

        static readonly List<Camera> done = new List<Camera>();           // cameras that have the current distances
        static readonly float[] camera = new float[32], sun = new float[32];

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            done.Clear();
            Camera.onPreCull -= OnPreCull; Camera.onPreCull += OnPreCull;
            SceneManager.sceneLoaded -= OnSceneLoaded; SceneManager.sceneLoaded += OnSceneLoaded;
        }

        /// <summary>Metres up to which small props cast a sun shadow and are drawn at all; 0 = no limit of their own.</summary>
        public static void SetDistances(float shadow, float draw)
        {
            shadow = Mathf.Max(0f, shadow); draw = Mathf.Max(0f, draw);
            if (shadow == ShadowDistance && draw == DrawDistance) return;
            ShadowDistance = shadow; DrawDistance = draw;
            done.Clear();
            Apply(RenderSettings.sun);
        }

        public static void Apply(Light directional)
        {
            if (directional == null || directional.type != LightType.Directional) return;
            float far = ShadowDistance > 0f && directional.name == MoonName ? MoonShadow : 0f;      // 0 = the quality level's distance
            for (int i = 0; i < sun.Length; i++) sun[i] = far;
            sun[SmallPropLayer] = sun[LowPropLayer] = far > 0f ? Mathf.Min(far, ShadowDistance) : ShadowDistance;
            directional.layerShadowCullDistances = sun;
        }

        public static void Apply(Camera c)
        {
            if (c == null) return;
            camera[SmallPropLayer] = DrawDistance; camera[LowPropLayer] = LowDistance(DrawDistance);
            c.layerCullDistances = camera;
            c.layerCullSpherical = true;                                  // turning the head must not make a prop appear or vanish
        }

        static void OnSceneLoaded(Scene s, LoadSceneMode m)
        {
            for (int i = done.Count - 1; i >= 0; i--) if (done[i] == null) done.RemoveAt(i);
            Apply(RenderSettings.sun);
        }

        static void OnPreCull(Camera c)
        {
            for (int i = 0; i < done.Count; i++) if (ReferenceEquals(done[i], c)) return;
            Apply(c);
            done.Add(c);
        }
    }
}
