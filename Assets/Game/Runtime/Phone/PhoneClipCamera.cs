// PhoneClipCamera.cs  -  offline tool for the スキマ feed (PLAN C7): films a short "phone clip" in the world scenes, i.e. a
// hand-held 9:16 camera moving along a few points, and writes numbered PNG frames. Tools/game/clips/encode_clips.sh then gives
// the frames the phone look and encodes 540x960 30 fps WebM (VP8) for Assets/Game/Art/Phone/Feed/. Driven by the editor batch
// Game.EditorTools.PhoneClipRender (fixed time steps, so the result does not depend on the frame rate); never active in play.
// Hand-held: Perlin wobble on position (cm) and rotation (deg) plus a slow breathing bob; values are our own, not measured.
using System.IO;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class PhoneClipCamera : MonoBehaviour
    {
        [Header("Path (world positions and look targets, in order)")]
        public Vector3[] points = new Vector3[0];
        public Vector3[] lookAt = new Vector3[0];
        [Tooltip("Clip length in seconds.")] public float seconds = 6f;
        public int fps = 30;
        [Header("Phone camera")]
        public int width = 540, height = 960;
        [Tooltip("Vertical field of view of a phone main camera held upright (about 70 deg).")] public float fov = 70f;
        [Header("Hand-held")]
        public float wobbleCm = 1.6f, wobbleDeg = 0.9f, wobbleHz = 0.55f, breathCm = 0.8f, breathHz = 0.28f;
        public int seed = 1;

        Camera cam;
        RenderTexture rt;
        Texture2D readback;

        public int FrameCount { get { return Mathf.Max(1, Mathf.RoundToInt(seconds * fps)); } }

        /// <summary>Pose at time t (seconds): Catmull-Rom along the points, looking at the interpolated target, plus the wobble.</summary>
        public void Pose(float t, out Vector3 pos, out Quaternion rot)
        {
            float u = seconds > 0f ? Mathf.Clamp01(t / seconds) : 0f;
            pos = Spline(points, u);
            Vector3 target = lookAt != null && lookAt.Length > 0 ? Spline(lookAt, u) : pos + transform.forward;
            float s = seed * 17.3f;
            pos += new Vector3(Noise(t * wobbleHz, s) * wobbleCm, Noise(t * wobbleHz, s + 3f) * wobbleCm + Mathf.Sin(t * breathHz * 6.2831853f) * breathCm, 0f) * 0.01f;
            var fwd = target - pos; if (fwd.sqrMagnitude < 1e-6f) fwd = Vector3.forward;
            rot = Quaternion.LookRotation(fwd, Vector3.up)
                * Quaternion.Euler(Noise(t * wobbleHz, s + 7f) * wobbleDeg, Noise(t * wobbleHz, s + 11f) * wobbleDeg, Noise(t * wobbleHz * 0.7f, s + 13f) * wobbleDeg);
        }

        static float Noise(float x, float y) { return (Mathf.PerlinNoise(x, y) - 0.5f) * 2f; }

        static Vector3 Spline(Vector3[] p, float u)
        {
            if (p == null || p.Length == 0) return Vector3.zero;
            if (p.Length == 1) return p[0];
            float f = u * (p.Length - 1); int i = Mathf.Min(p.Length - 2, Mathf.FloorToInt(f)); float t = f - i;
            Vector3 a = p[Mathf.Max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Mathf.Min(p.Length - 1, i + 2)];
            float t2 = t * t, t3 = t2 * t;
            return 0.5f * (2f * b + (c - a) * t + (2f * a - 5f * b + 4f * c - d) * t2 + (3f * b - a - 3f * c + d) * t3);
        }

        /// <summary>Renders every frame into folder/frame_00000.png. Returns the number of frames written.</summary>
        public int RenderAll(string folder)
        {
            Directory.CreateDirectory(folder);
            Setup();
            int n = FrameCount;
            for (int i = 0; i < n; i++) { RenderFrame(i / (float)fps); File.WriteAllBytes(Path.Combine(folder, "frame_" + i.ToString("00000") + ".png"), readback.EncodeToPNG()); }
            Cleanup();
            return n;
        }

        void Setup()
        {
            cam = GetComponent<Camera>();
            if (cam == null) cam = gameObject.AddComponent<Camera>();
            cam.enabled = false;
            cam.fieldOfView = fov; cam.nearClipPlane = 0.05f; cam.farClipPlane = 600f;
            rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32) { name = "PhoneClipRT" };
            readback = new Texture2D(width, height, TextureFormat.RGB24, false);
            cam.targetTexture = rt;
        }

        void RenderFrame(float t)
        {
            Vector3 p; Quaternion r; Pose(t, out p, out r);
            transform.SetPositionAndRotation(p, r);
            cam.Render();
            var prev = RenderTexture.active; RenderTexture.active = rt;
            readback.ReadPixels(new Rect(0, 0, width, height), 0, 0); readback.Apply(false);
            RenderTexture.active = prev;
        }

        void Cleanup()
        {
            if (cam != null) cam.targetTexture = null;
            if (rt != null) { rt.Release(); DestroyImmediate(rt); rt = null; }
            if (readback != null) { DestroyImmediate(readback); readback = null; }
        }

        void OnDisable() { Cleanup(); }
    }
}
