// IwSky.cs  -  hands the sky of the open scene to the shaders that mirror it (Assets/Iwatsuki/Shaders/IwSkyMirror.cginc: windows, car paint, car glass) and
// turns the sky with the scene's sun or moon. Everything comes from the scene's sky material (shader Iwatsuki/Sky): no component, no scene data. A scene with
// another sky (Look Lab) mirrors nothing. The sun of the rail scenes is turned with the station (RailScenes.AddSun); the sky was painted for a bearing
// (_LightAzimuth), the difference to the real light is the turn. Runs when the active scene changes; editor tools call Apply (IwSkyEditor). No per-frame work.
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Iwatsuki
{
    public static class IwSky
    {
        public const string ShaderName = "Iwatsuki/Sky";
        static readonly int Refl = Shader.PropertyToID("_ReflTex"), Strength = Shader.PropertyToID("_ReflStrength"), FullAt = Shader.PropertyToID("_ReflFullAt"),
            Azimuth = Shader.PropertyToID("_LightAzimuth"), Cube = Shader.PropertyToID("_IwSkyCube"), Mirror = Shader.PropertyToID("_IwSkyMirror"), Turn = Shader.PropertyToID("_IwSkyTurn"), Night = Shader.PropertyToID("_Night");

        /// <summary>Degrees the sky is turned in the open scene (clockwise seen from above).</summary>
        public static float TurnDegrees { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            SceneManager.sceneLoaded -= OnLoaded; SceneManager.sceneLoaded += OnLoaded;
            SceneManager.activeSceneChanged -= OnActive; SceneManager.activeSceneChanged += OnActive;
        }

        static void OnLoaded(Scene s, LoadSceneMode m) { Apply(); }
        static void OnActive(Scene a, Scene b) { Apply(); }

        public static void Apply()
        {
            var sky = RenderSettings.skybox; float turn = 0f; var mirror = Vector4.zero; Texture cube = null;
            if (sky != null && sky.HasProperty(Refl))
            {
                cube = sky.GetTexture(Refl);
                if (cube != null) mirror = new Vector4(sky.GetFloat(Strength), sky.GetFloat(FullAt), Mathf.Max(0, cube.mipmapCount - 2), sky.HasProperty(Night) ? sky.GetFloat(Night) : 0f);   // the last two mips (2 and 1 texel) have no direction left
                var sun = RenderSettings.sun;
                if (sun != null) turn = TurnFor(sun.transform.forward, sky.GetFloat(Azimuth));
            }
            TurnDegrees = turn;
            Shader.SetGlobalVector(Mirror, mirror);
            Shader.SetGlobalVector(Turn, new Vector4(Mathf.Sin(turn * Mathf.Deg2Rad), Mathf.Cos(turn * Mathf.Deg2Rad), 0f, 0f));
            if (cube != null) Shader.SetGlobalTexture(Cube, cube);
        }

        /// <summary>Turn of the sky for a light that shines along `forward`, painted for a light from bearing `azimuth`.</summary>
        public static float TurnFor(Vector3 forward, float azimuth)
        {
            if (forward.x * forward.x + forward.z * forward.z < 1e-4f) return 0f;               // straight down: no bearing
            float from = Mathf.Atan2(-forward.x, -forward.z) * Mathf.Rad2Deg;
            float d = Mathf.DeltaAngle(azimuth, from);
            return Mathf.Abs(d) < 0.05f ? 0f : d;
        }
    }
}
