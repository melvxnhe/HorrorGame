// IwBeatFlicker.cs  -  TV light behind a curtain for a TV place beat (Living Iwatsuki M2, BUILD_PROMPT 6.4). A quad just inside the
// window with an unlit colour material; while the beat plays at dusk or night its colour follows a seeded random "programme": a cut
// every 2-8 s to a new shot (mostly blue-white, sometimes a dimmer warm scene) with a small 0.1 s flutter. No light, no re-bake.
// Ticked by IwBeatDirector (no own Update). MaterialPropertyBlock: zero allocations after Awake.
using UnityEngine;

namespace Iwatsuki
{
    public sealed class IwBeatFlicker : MonoBehaviour
    {
        public string beatId = "";
        public Renderer target;
        [Tooltip("Brightness of the brightest shot (colour multiplier).")] public float peak = 1.4f;
        [Tooltip("Off in the day scene: a TV glow is invisible in daylight.")] public bool nightOnly = true;
        public string sceneKey = "evening";
        public int seed = 3;

        public bool On { get; private set; }
        MaterialPropertyBlock mpb;
        System.Random rng;
        float shotLeft, flutterT;
        Color shot, cur;
        static readonly int ColorId = Shader.PropertyToID("_Color");

        void Awake()
        {
            mpb = new MaterialPropertyBlock(); rng = new System.Random(seed);
            if (target == null) target = GetComponent<Renderer>();
            if (target != null) target.enabled = false;
        }

        public void SetOn(bool on)
        {
            if (nightOnly && sceneKey == "day") on = false;
            On = on;
            if (target != null) target.enabled = on;
            if (on) { shotLeft = 0f; cur = Color.black; }
        }

        public void Tick(float dt)
        {
            if (!On || target == null) return;
            shotLeft -= dt;
            if (shotLeft <= 0f)
            {
                shotLeft = 2f + 6f * (float)rng.NextDouble();
                bool warm = rng.NextDouble() < 0.25;
                float b = (warm ? 0.35f : 0.6f) + 0.4f * (float)rng.NextDouble();
                shot = warm ? new Color(1f, 0.78f, 0.55f) * b : new Color(0.72f, 0.82f, 1f) * b;
            }
            flutterT -= dt;
            float flutter = 1f;
            if (flutterT <= 0f) { flutterT = 0.1f; flutter = 0.9f + 0.1f * (float)rng.NextDouble(); }
            cur = Color.Lerp(cur, shot * flutter, 1f - Mathf.Exp(-25f * dt));
            target.GetPropertyBlock(mpb); mpb.SetColor(ColorId, cur * peak); target.SetPropertyBlock(mpb);
        }
    }
}
