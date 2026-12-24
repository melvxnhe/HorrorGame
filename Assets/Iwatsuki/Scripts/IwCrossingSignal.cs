// IwCrossingSignal.cs  -  the two red lamps of a level-crossing light set (Prop_CrossingLights): off at start; SetActive(true) flashes
// them alternately left / right, `halfPeriod` seconds per side (Japanese crossings flash about 50 times a minute, i.e. ~0.6 s per side;
// 0.5 s here). Material swap only (IW_Crossing_Lamp{L|R}_On <-> _Off, Tools/world/blender/streets_README.md "Animated lights"); no
// sound, no barrier movement, no trigger of its own: story-neutral, a later system decides when a train comes. The slots are filled by
// IwWorldBuilder (AddCrossingSignal). Baked lighting does not follow the lamps (they are emissive materials, not lights).
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwCrossingSignal : MonoBehaviour
    {
        [Serializable]
        public struct Slot
        {
            public Renderer renderer;
            public int index;            // material slot on the renderer
            public bool left;            // lamp side: the two sides alternate
            public Material on, off;
        }

        public List<Slot> slots = new List<Slot>();
        [Tooltip("Seconds each side stays lit while active.")]
        public float halfPeriod = 0.5f;
        [Tooltip("Flashing at start. Off by default (the scenes have no trains).")]
        public bool activeAtStart = false;

        bool active;
        float clock;
        int shownPhase = -1;             // -1 all off, 0 left lit, 1 right lit

        public bool IsActive { get { return active; } }
        /// <summary>Is the left (or right) lamp lit at this moment? (IwLightBreath: its light on the road)</summary>
        public bool IsLit(bool left) { return shownPhase >= 0 && left == (shownPhase == 0); }

        void Start() { SetActive(activeAtStart); }

        /// <summary>Starts (true) or stops (false) the alternate flashing; stopping turns both sides off.</summary>
        public void SetActive(bool on)
        {
            active = on;
            clock = 0f;
            Show(on ? 0 : -1);
        }

        void Update()
        {
            if (!active || halfPeriod <= 0f) return;
            clock += Time.deltaTime;
            int phase = (int)Mathf.Floor(clock / halfPeriod) % 2;
            if (phase != shownPhase) Show(phase);
        }

        void Show(int phase)
        {
            shownPhase = phase;
            if (cache == null) BuildCache();
            for (int i = 0; i < slots.Count; i++)
            {
                var s = slots[i];
                if (s.renderer == null) continue;
                var mats = cache[slotRenderer[i]];
                bool lit = phase >= 0 && (s.left == (phase == 0));
                if (s.index >= 0 && s.index < mats.Length) mats[s.index] = lit ? s.on : s.off;
            }
            for (int r = 0; r < cache.Length; r++) renderers[r].sharedMaterials = cache[r];   // Living Iwatsuki M4: no allocation per flash
        }

        Material[][] cache; Renderer[] renderers; int[] slotRenderer;
        void BuildCache()
        {
            var rs = new List<Renderer>(); slotRenderer = new int[slots.Count];
            for (int i = 0; i < slots.Count; i++)
            {
                var r = slots[i].renderer;
                if (r == null) { slotRenderer[i] = -1; continue; }
                int k = rs.IndexOf(r); if (k < 0) { k = rs.Count; rs.Add(r); }
                slotRenderer[i] = k;
            }
            renderers = rs.ToArray(); cache = new Material[renderers.Length][];
            for (int r = 0; r < renderers.Length; r++) cache[r] = renderers[r].sharedMaterials;
        }
    }
}
