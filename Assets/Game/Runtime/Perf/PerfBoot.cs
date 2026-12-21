// PerfBoot.cs  -  creates the perf tools at runtime (Living Iwatsuki M0); they are never part of a scene, so no scene rebuild or re-bake.
//   * PerfOverlay: always present in the Editor, development and GAME_DEV builds (F3 toggles it); in any build with -perfOverlay
//     (shown from the start).
//   * PerfWalk: only with -perfWalk; RenderCensus: only with -renderCensus (see the files for their flags).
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
    }
}
