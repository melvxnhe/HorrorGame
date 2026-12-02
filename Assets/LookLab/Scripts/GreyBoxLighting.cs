// GreyBoxLighting.cs  -  demo only. Switches the grey-box between its two realtime lighting variants (§10.3 step 11):
//   "evening": the warm practical lamps on, emissive shades, warm window glow, ambient colour (§10.3 steps 4, 6, 10)
//   "night"  : the same room with the lamps switched off (lights and shade emission), a dim cold window and a dim cool
//              fill; shown with the dark presets (x2.0 gain, §4.2, §10.5)
// The grey-box is realtime-lit (DECISIONS L15), so a switch is immediate. Nothing here is saved by the switch itself.
using System;
using UnityEngine;

namespace LookLab
{
    public class GreyBoxLighting : MonoBehaviour
    {
        [Serializable]
        public class MaterialSwap
        {
            public Renderer renderer;
            public Material evening, night;
        }

        public Light[] eveningLights = new Light[0];
        public Light[] nightLights = new Light[0];
        public MaterialSwap[] swaps = new MaterialSwap[0];
        public Color eveningAmbient = new Color(0.158f, 0.162f, 0.165f);
        public Color nightAmbient = new Color(0.158f, 0.162f, 0.165f);

        public string Current { get; private set; } = "evening";

        /// <summary>"night" selects the night variant; anything else (evening, menu) the evening one.</summary>
        public void Apply(string variant)
        {
            bool night = string.Equals(variant, "night", StringComparison.OrdinalIgnoreCase);
            foreach (var l in eveningLights) if (l != null) l.enabled = !night;
            foreach (var l in nightLights) if (l != null) l.enabled = night;
            foreach (var s in swaps) if (s != null && s.renderer != null) s.renderer.sharedMaterial = night ? s.night : s.evening;
            RenderSettings.ambientLight = night ? nightAmbient : eveningAmbient;
            Current = night ? "night" : "evening";
        }
    }
}
