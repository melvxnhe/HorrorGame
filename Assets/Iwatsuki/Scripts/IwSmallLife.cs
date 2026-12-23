// IwSmallLife.cs  -  the small life of the town that means nothing: insects round lamps, a gecko on a lit pane, laundry in the wind, bats, a dripping
// hose, steam, a television behind a curtain, an old tube that stutters (graphics loop r2, P10; DECISIONS FR-380..FR-389). Placed by
// IwWorldBuilder.SmallLife.cs from Assets/Iwatsuki/Layout/iwatsuki_smalllife.json. Nearly all of it moves in vertex shaders on the clock of IwWind.cs
// (nothing per frame here, and it stands still while the game is paused). This component does the two things a shader cannot:
//   * the menu picture stays quiet: everything under `live` is off while the menu rig is the active one;
//   * the old tubes: a short stutter every half minute or so, only while somebody is near, at most three dark moments a second, none at all with
//     the option "Reduce screen effects" (photosensitivity, C-4).
// It also tells the shaders how far the quality level lets small things reach (_IwLifeReach), so that they fade out before their LODGroup ends them on Low.
// No light, no allocation after Awake.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public sealed class IwSmallLife : MonoBehaviour
    {
        public const string MenuRigName = "MenuRig";

        [Serializable]
        public sealed class Tube
        {
            [Tooltip("Box with the shader Iwatsuki/LampDip round the lamp.")] public MeshRenderer box;
            [Tooltip("The insects round this lamp: they lose its light with it.")] public MeshRenderer swarm;
            public int seed = 1;
            [Tooltip("Seconds between two stutters.")] public float minPause = 22f, maxPause = 70f;
            [NonSerialized] public System.Random rng;
            [NonSerialized] public float until, dip;            // the present state holds until this time
            [NonSerialized] public int left;                    // dark moments still to come in this stutter
            [NonSerialized] public bool dark;
        }

        [Tooltip("Parent of everything that is hidden in the menu.")] public GameObject live;
        public FtfRigSwitcher switcher;
        public List<Tube> tubes = new List<Tube>();
        [Tooltip("Tubes farther from the eye than this do not stutter (m).")] public float tubeReach = 60f;

        static readonly int DipId = Shader.PropertyToID("_Dip"), ReachId = Shader.PropertyToID("_IwLifeReach");
        MaterialPropertyBlock mpb;
        float reach;

        void Awake()
        {
            mpb = new MaterialPropertyBlock();
            for (int i = 0; i < tubes.Count; i++) Reset(tubes[i], Time.time);
        }

        void OnEnable()
        {
            reach = 0f;
            if (switcher == null) return;
            switcher.RigChanged += OnRig;
            OnRig(null, switcher.Active);
        }

        void OnDisable() { if (switcher != null) switcher.RigChanged -= OnRig; }

        void OnRig(FtfViewpointRig from, FtfViewpointRig to) { if (live != null) live.SetActive(to == null || to.name != MenuRigName); }

        void Update()
        {
            float far = Mathf.Min(1f, QualitySettings.lodBias); if (far != reach) { reach = far; Shader.SetGlobalFloat(ReachId, far); }      // 0.5 on Low (MenuSettingsApplier)
            if (tubes.Count == 0 || live == null || !live.activeSelf) return;
            var rig = switcher != null ? switcher.Active : null; if (rig == null) return;
            float t = Time.time; bool calm = FtfRecipeLook.ReduceScreenEffects || (rig.Cam.depthTextureMode & DepthTextureMode.Depth) == 0; Vector3 eye = rig.transform.position;      // the box reads the depth picture; AO asks for it
            for (int i = 0; i < tubes.Count; i++)
            {
                var u = tubes[i]; if (u.box == null || t < u.until && !(calm && u.dip > 0f)) continue;
                Step(u, t, !calm && (u.box.transform.position - eye).sqrMagnitude < tubeReach * tubeReach);
                u.box.enabled = u.dip > 0f; mpb.SetFloat(DipId, u.dip);
                if (u.dip > 0f) u.box.SetPropertyBlock(mpb);
                if (u.swarm != null) u.swarm.SetPropertyBlock(mpb);
            }
        }

#if UNITY_EDITOR
        /// <summary>The capture tool: the open scene as it is at a moment of game time (wind, insects, tubes). 0 = the still moment of every other picture.</summary>
        public static void Pose(float at)
        {
            Shader.SetGlobalVector("_IwWind", at > 0f ? IwWind.At(at, 1f) : Vector4.zero);
            foreach (var c in FindObjectsByType<IwSmallLife>(FindObjectsSortMode.None))
                foreach (var u in c.tubes)
                {
                    Reset(u, 0f); if (at > 0f) while (u.until <= at) Step(u, u.until, true);
                    if (u.box == null) continue;
                    var b = new MaterialPropertyBlock(); b.SetFloat(DipId, u.dip); u.box.SetPropertyBlock(at > 0f ? b : null); if (u.swarm != null) u.swarm.SetPropertyBlock(at > 0f ? b : null); u.box.enabled = at > 0f && u.dip > 0f;
                }
        }
#endif

        // ------------------------------------------------------------------ the tube (pure, so the tests can run it)

        public static void Reset(Tube u, float t)
        {
            u.rng = new System.Random(u.seed); u.left = 0; u.dark = false; u.dip = 0f; u.until = t + 6f + 14f * (float)u.rng.NextDouble();
            if (u.box != null) u.box.enabled = false;
        }

        /// <summary>Next state of a tube whose time is up. Dark moments are 0.05-0.14 s long and start at least 0.36 s after each other; now and then the last one
        /// lasts a second before the tube catches again.</summary>
        public static void Step(Tube u, float t, bool may)
        {
            var r = u.rng;
            if (u.dark)
            {
                u.dark = false; u.left = may ? u.left - 1 : 0;
                u.dip = u.left > 0 ? 0.12f * (float)r.NextDouble() : 0f;                                     // between two dark moments it burns a little weak
                u.until = t + (u.left > 0 ? 0.32f + 0.55f * (float)(r.NextDouble() * r.NextDouble()) : u.minPause + (u.maxPause - u.minPause) * (float)r.NextDouble());
                return;
            }
            if (!may) { u.left = 0; u.dip = 0f; u.until = t + 2f; return; }
            if (u.left <= 0) u.left = 2 + r.Next(4);
            bool longOne = u.left == 1 && r.NextDouble() < 0.4;
            u.dark = true; u.dip = 0.7f + 0.3f * (float)r.NextDouble();
            u.until = t + (longOne ? 0.7f + 0.9f * (float)r.NextDouble() : 0.05f + 0.09f * (float)r.NextDouble());
        }
    }
}
