// SceneryStrip.cs  -  scrolls one window-scenery strip of the cruise scene (Design/Train/CONTRACT.md "Helper 2"; built by
// CarriageBuilder.BuildCruiseSet, textures from Tools/world/station/scenery.py).
// The car stands still at the origin; the world slides past it. Each strip quad carries u = x / metresPerTile in its mesh (mirrored strips
// u = -x / metresPerTile, so the picture reads left-to-right from inside), and this component moves the texture offset by
// speed * parallax / metresPerTile per second through a MaterialPropertyBlock (_MainTex_ST; the Standard shader samples albedo, alpha and
// emission with it). Quads stand at their real distance, so parallax = 1 is physically right; the far skyline uses < 1 to read further away.
// Optional "flickers": transforms (catenary masts close to the window) moved along x and wrapped every flickerWrap metres.
// No allocation per frame. The ride sets `speed` (or SetSpeedAll); `night` swaps the evening / night texture (SetNightAll).
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class SceneryStrip : MonoBehaviour
    {
        [Tooltip("Train speed in m/s (the ride sets it; 0 = stopped). Positive = the car moves towards its +x, the scenery slides to -x.")]
        public float speed;
        [Tooltip("Layer factor: 1 = the quad's real distance; < 1 = reads further away (far skyline).")]
        public float parallax = 1f;
        [Tooltip("World metres covered by one repeat of the texture along the quad (scenery.json metresPerTile).")]
        public float metresPerTile = 128f;
        [Tooltip("The quad's u runs along -x (the strip on the car's -z side, seen from inside).")]
        public bool mirrored;
        [Tooltip("Initial texture offset (0..1), so the two sides do not start in step.")]
        public float phase;
        public Renderer target;
        public Texture eveningTexture, nightTexture;
        public Color eveningEmission = Color.white, nightEmission = Color.white;
        public bool night;
        [Tooltip("u (0..1) of a marker in the texture (e.g. the level crossing), or < 0 for none: see MarkerX.")]
        public float markerU = -1f;
        public string markerName = "";
        [Tooltip("Transforms moved along local x with the scenery and wrapped into [-flickerWrap/2, flickerWrap/2).")]
        public Transform[] flickers;
        public float flickerWrap = 100f;

        static readonly int MainTexST = Shader.PropertyToID("_MainTex_ST");
        static readonly int MainTexId = Shader.PropertyToID("_MainTex");
        static readonly int EmissionMapId = Shader.PropertyToID("_EmissionMap");
        static readonly int EmissionColorId = Shader.PropertyToID("_EmissionColor");
        static readonly List<SceneryStrip> s_all = new List<SceneryStrip>(16);

        MaterialPropertyBlock _mpb;
        float _u, _shift;
        float[] _baseX;
        bool _dirty = true, _appliedNight;

        /// <summary>Sets the speed of every active strip (m/s).</summary>
        public static void SetSpeedAll(float metresPerSecond)
        {
            for (int i = 0; i < s_all.Count; i++) s_all[i].speed = metresPerSecond;
        }

        /// <summary>Evening or night textures on every active strip.</summary>
        public static void SetNightAll(bool isNight)
        {
            for (int i = 0; i < s_all.Count; i++) s_all[i].night = isNight;
        }

        public static int ActiveCount { get { return s_all.Count; } }
        public static SceneryStrip Active(int i) { return s_all[i]; }

        /// <summary>Texture offset now (0..1).</summary>
        public float Offset { get { return _u; } }

        /// <summary>Local x (metres along the car) where the marker is now, the copy nearest to x = 0, in [-T/2, T/2); NaN without a marker.
        /// Crosses 0 when the marker passes the car's middle (e.g. play the crossing bell by distance).</summary>
        public float MarkerX
        {
            get
            {
                if (markerU < 0f || metresPerTile <= 0f) return float.NaN;
                float d = mirrored ? _u - markerU : markerU - _u;
                return (Mathf.Repeat(d + 0.5f, 1f) - 0.5f) * metresPerTile;
            }
        }

        void Awake()
        {
            _mpb = new MaterialPropertyBlock();
            if (target == null) target = GetComponent<Renderer>();
            _u = Mathf.Repeat(phase, 1f);
            if (flickers != null)
            {
                _baseX = new float[flickers.Length];
                for (int i = 0; i < flickers.Length; i++) _baseX[i] = flickers[i] != null ? flickers[i].localPosition.x : 0f;
            }
            _appliedNight = !night;
            Apply();
        }

        void OnEnable() { if (!s_all.Contains(this)) s_all.Add(this); }
        void OnDisable() { s_all.Remove(this); }

        void Update()
        {
            float d = speed * parallax * Time.deltaTime;
            if (d != 0f)
            {
                if (metresPerTile > 0f)
                {
                    _u += (mirrored ? -d : d) / metresPerTile;
                    _u -= Mathf.Floor(_u);
                }
                if (flickerWrap > 0f) _shift = Mathf.Repeat(_shift + d, flickerWrap);
                _dirty = true;
                MoveFlickers();
            }
            if (night != _appliedNight) _dirty = true;
            if (_dirty) Apply();
        }

        void MoveFlickers()
        {
            if (flickers == null || _baseX == null) return;
            float w = flickerWrap, half = w * 0.5f;
            for (int i = 0; i < flickers.Length; i++)
            {
                var t = flickers[i];
                if (t == null) continue;
                Vector3 p = t.localPosition;
                p.x = Mathf.Repeat(_baseX[i] - _shift + half, w) - half;
                t.localPosition = p;
            }
        }

        void Apply()
        {
            _dirty = false;
            if (target == null) return;
            _mpb.SetVector(MainTexST, new Vector4(1f, 1f, _u, 0f));
            if (night != _appliedNight)
            {
                _appliedNight = night;
                var tex = night ? nightTexture : eveningTexture;
                if (tex != null) { _mpb.SetTexture(MainTexId, tex); _mpb.SetTexture(EmissionMapId, tex); }
                _mpb.SetColor(EmissionColorId, night ? nightEmission : eveningEmission);
            }
            target.SetPropertyBlock(_mpb);
        }
    }
}
