// IwNightEmissives.cs  -  the renderers whose materials differ between evening and night: materials flagged "night_only_emission" in the
// material registry (Tools/world/materials/*.json, WORLD.md "Materials") exist twice, <Name> without emission and <Name>_Night with it.
// The world builder bakes each scene with its own set already assigned; this list lets run-time code switch them (Apply(night)) without
// a rebuild. Baked lighting does not follow a run-time switch: the lightmaps keep what was baked.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwNightEmissives : MonoBehaviour
    {
        [Serializable]
        public struct Slot
        {
            public Renderer renderer;
            public int index;            // material slot on the renderer
            public Material evening;     // without emission
            public Material night;       // with emission
        }

        public List<Slot> slots = new List<Slot>();

        public int Count { get { return slots.Count; } }

        public void Apply(bool night)
        {
            var byRenderer = new Dictionary<Renderer, Material[]>();
            foreach (var s in slots)
            {
                if (s.renderer == null) continue;
                Material[] mats;
                if (!byRenderer.TryGetValue(s.renderer, out mats)) { mats = s.renderer.sharedMaterials; byRenderer[s.renderer] = mats; }
                if (s.index >= 0 && s.index < mats.Length) mats[s.index] = night ? s.night : s.evening;
            }
            foreach (var kv in byRenderer) kv.Key.sharedMaterials = kv.Value;
        }
    }
}
