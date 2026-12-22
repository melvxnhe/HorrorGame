// PerfBoot.cs  -  creates the perf tools at runtime (Living Iwatsuki M0); they are never part of a scene, so no scene rebuild or re-bake.
//   * PerfOverlay: always present in the Editor, development and GAME_DEV builds (F3 toggles it); in any build with -perfOverlay
//     (shown from the start).
//   * PerfWalk: only with -perfWalk; RenderCensus: only with -renderCensus (see the files for their flags).
// Without a graphics device (-nographics: perf_walk, rail_smoke, town_smoke) it also keeps Japanese text from throwing, see below.
using System;
using UnityEngine;

namespace Game
{
    public static class PerfBoot
    {
        static GameObject host;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (host != null) return;
            var args = Environment.GetCommandLineArgs();
            bool overlayFlag = Array.IndexOf(args, "-perfOverlay") >= 0;
            bool walk = PerfWalk.Requested(args), census = RenderCensus.Requested(args);
            bool devBuild = false;
#if GAME_DEV || DEVELOPMENT_BUILD || UNITY_EDITOR
            devBuild = true;
#endif
            if (!overlayFlag && !walk && !census && !devBuild) return;
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) TextWithoutPicture();
            host = new GameObject("PerfTools");
            UnityEngine.Object.DontDestroyOnLoad(host);
            if (overlayFlag || devBuild)
            {
                var o = host.AddComponent<PerfOverlay>();
                o.visible = overlayFlag;
            }
            if (census) host.AddComponent<RenderCensus>().Configure(args);
            else if (walk) host.AddComponent<PerfWalk>().Configure(args);
        }

        /// <summary>Without a graphics device no material gives its texture back, and TextMesh Pro, which copies the label's material for a letter
        /// from another font (GameFonts: every Japanese one), throws. It ended the coroutine of the loading card, so that the load never came to
        /// its end. Nobody sees these letters: no copy then (Material Preset "Match" of the TMP settings, for this run only; no setter).</summary>
        static void TextWithoutPicture()
        {
            var f = typeof(TMPro.TMP_Settings).GetField("m_matchMaterialPreset", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
            if (f != null && TMPro.TMP_Settings.instance != null) f.SetValue(TMPro.TMP_Settings.instance, false);
            else Debug.LogWarning("PerfBoot: TMP_Settings.m_matchMaterialPreset is gone; Japanese text throws without a graphics device");
        }
    }
}
