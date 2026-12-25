// IwPlantLight.cs  -  tells the leaves what a lamp is (asset quality update, plants, AQ-B3). At dusk and at night all light is baked; IW/Foliage finds the lamp in the light probe of
// a plant and lights the leaf from there. For that it needs two facts of the bake, measured here on the probes themselves when a scene opens, in the global vector _IwProbe:
//   x, y  how much of the first and the second band the bake left. "Remove Ringing" of a probe group damps them (Look Lab and town: 0.59 and 0.136, Design/AssetQuality/plants/
//         research/craft.md 4.0): then even the probe beside a lamp has |L1| / 2 L0 of about 0.52, without the damping 0.8 and more.
//   z     1 / light of the open sky: half of the middle probe (evening 0.0052, night 0.0010). A lamp is what is 1.5 to 5 times brighter. With a sun: nothing counts as a lamp.
// Runs by itself in every scene; the Editor calls it after a scene is opened or baked (Editor/IwPlantLightHook.cs), so pictures and game agree.
using System;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Iwatsuki
{
    public static class IwPlantLight
    {
        static readonly int Id = Shader.PropertyToID("_IwProbe");
        public static readonly Vector2 Damped = new Vector2(0.59f, 0.136f);
        const float SkyShare = 0.52f, Undamped = 0.62f, LampFrom = 10f;                       // probes brighter than LampFrom times the middle one stand beside a lamp
        const float NoLamps = 0.001f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot() { SceneManager.sceneLoaded -= OnLoaded; SceneManager.sceneLoaded += OnLoaded; }

        static void OnLoaded(Scene scene, LoadSceneMode mode) { Apply(); }

        /// <summary>Measures the probes of the open scenes and sets the global vector. Returns it.</summary>
        public static Vector4 Apply()
        {
            var v = Measure(LightmapSettings.lightProbes, HasSun()); Shader.SetGlobalVector(Id, v); return v;
        }

        static bool HasSun()
        {
            foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (l.type == LightType.Directional && l.isActiveAndEnabled && l.intensity > 0.05f && l.bakingOutput.lightmapBakeType != LightmapBakeType.Baked) return true;
            return false;
        }

        public static Vector4 Measure(LightProbes probes, bool sun)
        {
            var sh = probes != null ? probes.bakedProbes : null; if (sh == null || sh.Length < 8) return new Vector4(Damped.x, Damped.y, NoLamps, 0f);
            var mean = new float[sh.Length]; for (int i = 0; i < mean.Length; i++) mean[i] = Band0(sh[i]);
            var sorted = (float[])mean.Clone(); Array.Sort(sorted); float middle = Mathf.Max(sorted[sorted.Length / 2], 1e-6f);
            int lamps = 0, sharp = 0;
            for (int i = 0; i < mean.Length; i++) if (mean[i] > LampFrom * middle) { lamps++; if (Focus(sh[i], mean[i]) > Undamped) sharp++; }
            var left = lamps > 0 && sharp * 20 > lamps ? Vector2.one : Damped;                 // with the damping none of the 1,600 lamp probes of a town scene is above 0.53
            return new Vector4(left.x, left.y, sun ? NoLamps : 1f / (SkyShare * middle), 0f);
        }

        static float Luma(float r, float g, float b) { return r * 0.30f + g * 0.59f + b * 0.11f; }
        static float Band0(UnityEngine.Rendering.SphericalHarmonicsL2 s) { return Luma(s[0, 0], s[1, 0], s[2, 0]); }

        static float Focus(UnityEngine.Rendering.SphericalHarmonicsL2 s, float mean)
        {
            float x = Luma(s[0, 3], s[1, 3], s[2, 3]), y = Luma(s[0, 1], s[1, 1], s[2, 1]), z = Luma(s[0, 2], s[1, 2], s[2, 2]);
            return Mathf.Sqrt(x * x + y * y + z * z) / (2f * mean);
        }
    }
}
