// LightSwitch.cs  -  wall switch (Phase C, PLAN C2; RP R5.6). Toggles Light components and the emission of lamp renderers
// (_EmissionColor through a MaterialPropertyBlock, so shared materials are never edited). Lighting constraint (RP R5.6,
// CLAUDE.md lighting table): only Mixed or Realtime lights planned for switching react; a Baked light cannot be turned off at run
// time, its emissive fake still can.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class LightSwitch : Interactable, IGameStateful
    {
        public Light[] lights = new Light[0];
        public Renderer[] emissiveRenderers = new Renderer[0];
        public bool on = true;
        [Tooltip("Optional moving toggle (rotates about its local X by +/- 12 degrees).")] public Transform toggle;

        static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");
        MaterialPropertyBlock mpb;
        Color[] onEmission;
        bool inited;
        Quaternion toggleRest;

        public bool IsOn { get { return on; } }
        public override string Prompt { get { return verb != "Use" && !string.IsNullOrEmpty(verb) ? verb : (on ? "Switch off" : "Switch on"); } }

        void Awake() { Init(); Apply(); }

        public void Init()
        {
            if (inited) return; inited = true;
            if (lights == null) lights = new Light[0];
            if (emissiveRenderers == null) emissiveRenderers = new Renderer[0];
            ReadEmission();
            if (toggle != null) toggleRest = toggle.localRotation;
        }

        void ReadEmission()
        {
            if (onEmission == null) onEmission = new Color[emissiveRenderers.Length];
            for (int i = 0; i < emissiveRenderers.Length; i++)
            {
                var r = emissiveRenderers[i];
                var m = r != null ? r.sharedMaterial : null;
                onEmission[i] = m != null && m.HasProperty(EmissionId) ? m.GetColor(EmissionId) : Color.black;
            }
        }

        /// <summary>The fixtures have other materials now (the café opens or closes in the night town, FR-261): their glow is read again.</summary>
        public void Rebind() { Init(); ReadEmission(); Apply(); }

        public override void Interact(Interactor who) { Set(!on); }

        /// <summary>Applies the current state without raising an event (edit-mode captures, review C2-B M1).</summary>
        public void ApplyNow() { Init(); Apply(); }

        public void Set(bool value)
        {
            Init();
            on = value; Apply(); Raise(on ? "on" : "off");
        }

        void Apply()
        {
            foreach (var l in lights) if (l != null) l.enabled = on;
            if (mpb == null) mpb = new MaterialPropertyBlock();
            for (int i = 0; i < emissiveRenderers.Length; i++)
            {
                var r = emissiveRenderers[i]; if (r == null) continue;
                r.GetPropertyBlock(mpb);
                mpb.SetColor(EmissionId, on ? onEmission[i] : Color.black);
                r.SetPropertyBlock(mpb);
            }
            if (toggle != null) toggle.localRotation = toggleRest * Quaternion.Euler(on ? -12f : 12f, 0f, 0f);
        }

        public string CaptureState() { return "on=" + InteractionUtil.B(on); }
        public void RestoreState(string state) { Init(); on = InteractionUtil.GetBool(state, "on", on); Apply(); }
    }
}
