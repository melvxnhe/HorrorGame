// SceneryStrip.cs  -  scrolls one window-scenery strip of the cruise scene (Design/Train/CONTRACT.md "Helper 2"; built by
// CarriageBuilder.BuildCruiseSet, textures from Tools/world/station/scenery.py).
// The car stands still at the origin; the world slides past it. Each strip quad carries u = x / metresPerTile in its mesh (mirrored strips
// u = -x / metresPerTile, so the picture reads left-to-right from inside), and this component moves the texture offset by
// speed * parallax / metresPerTile per second through a MaterialPropertyBlock (_MainTex_ST; the Standard shader samples albedo, alpha and
// emission with it). Quads stand at their real distance, so parallax = 1 is physically right; the far skyline uses < 1 to read further away.
// Optional "flickers": transforms moved along x and wrapped every flickerWrap metres: the catenary masts close to the window, and the
// tiles of the near and mid layers (6 x 128 m and 3 x 204.8 m, one quad and texture each, finding 06-3: one tile came back every 6 s).
// One tile may flash between two pictures (the lamps of the level crossing).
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
        [Tooltip("An object on one of the flickers (e.g. the level crossing on its tile), or none: see MarkerX.")]
        public Transform marker;
        [Tooltip("The renderer that flashes between blinkMaterials (the level crossing's tile), or none.")]
        public Renderer blinkRenderer;
        public Material[] blinkMaterials = new Material[0];
        [Tooltip("Seconds per picture (Japanese crossing lamps change about every half second).")]
        public float blinkSeconds = 0.5f;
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
        int _blink = -1;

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

        /// <summary>Local x (metres along the car) where the marker is now; NaN without a marker. Crosses 0 when it passes the car's middle.</summary>
        public float MarkerX { get { return marker != null ? transform.InverseTransformPoint(marker.position).x : float.NaN; } }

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
            if (blinkRenderer != null && blinkMaterials.Length > 1 && blinkSeconds > 0f)
            {
                int k = (int)(Time.timeSinceLevelLoad / blinkSeconds) % blinkMaterials.Length;
                if (k != _blink) { _blink = k; blinkRenderer.sharedMaterial = blinkMaterials[k]; }
            }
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
