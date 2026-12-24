// IwWind.cs  -  the wind of an August evening for the leaves (graphics loop GR-4). Writes one global shader vector per frame, _IwWind: xy = direction,
// z = strength 0..1, w = seconds; IW/Foliage does the rest in the vertex shader. Long lulls, a slow breath every 10-25 s: felt more than seen.
// Runs by itself in every scene, no component needed. In the editor outside Play mode and in the capture tool the vector stays 0 = no wind, so
// pictures are the same on every run. No per-frame garbage.
using UnityEngine;

namespace Iwatsuki
{
    public static class IwWind
    {
        static readonly int Id = Shader.PropertyToID("_IwWind");
        static int frame = -1;

        /// <summary>0 = still air, 1 = the normal evening breeze (default).</summary>
        public static float Strength = 1f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            frame = -1; Strength = 1f;
            Shader.SetGlobalVector(Id, Vector4.zero);
            Camera.onPreCull -= OnPreCull; Camera.onPreCull += OnPreCull;
        }

        static void OnPreCull(Camera c)
        {
            if (Time.frameCount == frame) return;                         // once per frame, whatever the number of cameras
            frame = Time.frameCount;
            Shader.SetGlobalVector(Id, At(Time.time, Strength));
        }

        /// <summary>The wind at a time (seconds of game time, so a paused game stands still).</summary>
        public static Vector4 At(float t, float strength)
        {
            float breath = 0.5f + 0.32f * Mathf.Sin(t * 0.27f) + 0.18f * Mathf.Sin(t * 0.61f + 1.7f);      // 0..1, periods 23 s and 10 s
            float a = 0.6f + 0.35f * Mathf.Sin(t * 0.05f);                                                  // from the south-east, turning slowly
            return new Vector4(-Mathf.Cos(a), Mathf.Sin(a), strength * (0.25f + 0.75f * breath * breath), t);
        }
    }
}
