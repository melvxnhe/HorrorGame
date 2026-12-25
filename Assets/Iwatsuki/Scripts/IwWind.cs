// IwWind.cs  -  the wind of an August evening for the leaves (graphics loop GR-4). Writes one global shader vector per frame, _IwWind: xy = direction,
// z = strength 0..1, w = seconds, and one for the feet of the player, _IwPush; IW/Foliage does the rest in the vertex shader. Long lulls, a slow breath every 10-25 s: felt more than seen.
// Runs by itself in every scene, no component needed. In the editor outside Play mode and in the capture tool the vector stays 0 = no wind, so
// pictures are the same on every run. No per-frame garbage.
using UnityEngine;

namespace Iwatsuki
{
    public static class IwWind
    {
        static readonly int Id = Shader.PropertyToID("_IwWind"), PushId = Shader.PropertyToID("_IwPush");
        const float EyeHeight = 1.56f;                                    // the feet are this far under the camera of a walking player
        const float RunSpeed = 4.5f, RideSpeed = 7f;                      // m/s: from RunSpeed on the camera sits in a vehicle, plants stay where they are
        static int frame = -1, pushFrame = -1;
        static Vector3 feet;
        static float push;

        /// <summary>0 = still air, 1 = the normal evening breeze (default).</summary>
        public static float Strength = 1f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            frame = -1; pushFrame = -1; Strength = 1f; push = 0f; feet = Vector3.zero;
            Shader.SetGlobalVector(Id, Vector4.zero); Shader.SetGlobalVector(PushId, Vector4.zero);
            Camera.onPreCull -= OnPreCull; Camera.onPreCull += OnPreCull;
        }

        static void OnPreCull(Camera c)
        {
            if (Time.frameCount != frame) { frame = Time.frameCount; Shader.SetGlobalVector(Id, At(Time.time, Strength)); }      // once per frame, whatever the number of cameras
            if (Time.frameCount != pushFrame && c.cameraType == CameraType.Game && c.targetTexture == null) { pushFrame = Time.frameCount; Push(c); }      // the first camera of the screen: a camera that draws a picture for the phone may come before it
        }

        /// <summary>Low plants give way to the legs of the player (IW/Foliage, _Give): the place follows the feet with a short lag, so a stem swings back behind them.</summary>
        static void Push(Camera c)
        {
            if (Time.deltaTime <= 0f) return;                             // paused
            var now = c.transform.position - new Vector3(0f, EyeHeight, 0f);
            float speed = (now - feet).magnitude / Time.deltaTime;
            float want = 1f - Mathf.InverseLerp(RunSpeed, RideSpeed, speed);
            push = Mathf.MoveTowards(push, want, Time.deltaTime * (want < push ? 8f : 1.5f));
            feet = speed > 40f ? now : Vector3.Lerp(feet, now, 1f - Mathf.Exp(-9f * Time.deltaTime));
            Shader.SetGlobalVector(PushId, new Vector4(feet.x, feet.y, feet.z, push));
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
