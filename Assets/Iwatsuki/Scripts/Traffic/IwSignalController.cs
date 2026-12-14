// IwSignalController.cs  -  the traffic signals at P1 and P7 (Living Iwatsuki M3, BUILD_PROMPT.md 7.2). Cycles every signal's phases from
// the lane graph (main road green 35 s, amber 3 s, all red 2 s, side road green 20-25 s, amber 3 s, all red 2 s; P7 offset 17 s) and swaps
// the lens materials of the signal heads (IW_Signal_Green|Amber|Red_On|Off, IW_PedSignal_Red|Green_On|Off, the IwCrossingSignal
// pattern: material swap, no light). Pedestrian heads of a group show green with that group's vehicles, flash for 6 s and turn red
// PedEarlySeconds before the vehicles' amber (Japanese timing: the walkers' red comes first; review M5, TL-23).
// Vehicles read Light(signal, group). Clock: Time.time (game time; a pause stops the cycle). No allocation per frame: the material
// arrays per renderer and state are made once in Awake.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwSignalController : MonoBehaviour
    {
        public const float PedFlashSeconds = 6f, PedFlashHalf = 0.5f, PedEarlySeconds = 4f;

        [Serializable]
        public struct Lens
        {
            public Renderer renderer;
            public int index;          // material slot
            public int signal;         // index into graph.signals
            public int group;          // 0 = A, 1 = B
            public bool ped;
            public int colour;         // 0 green, 1 amber, 2 red
            public Material on, off;
        }

        public IwLaneGraph graph;
        public List<Lens> lenses = new List<Lens>();
        [Tooltip("Seconds added to the clock (tests).")] public float clockOffset;

        // per renderer: the material array for every combination of its lenses' on/off states is too many; instead one working array per
        // renderer, written in place and assigned when anything changed.
        Renderer[] rends;
        Material[][] mats;
        bool[] dirty;
        int[] lensRend;
        int[] shown;                   // per lens: -1 unknown, 0 off, 1 on

        public static IwSignalController Current { get; private set; }

        void Awake()
        {
            Current = this;
            var map = new Dictionary<Renderer, int>();
            var rl = new List<Renderer>();
            lensRend = new int[lenses.Count];
            for (int i = 0; i < lenses.Count; i++)
            {
                var r = lenses[i].renderer;
                if (r == null) { lensRend[i] = -1; continue; }
                int idx;
                if (!map.TryGetValue(r, out idx)) { idx = rl.Count; map[r] = idx; rl.Add(r); }
                lensRend[i] = idx;
            }
            rends = rl.ToArray();
            mats = new Material[rends.Length][];
            for (int i = 0; i < rends.Length; i++) mats[i] = rends[i].sharedMaterials;
            dirty = new bool[rends.Length];
            shown = new int[lenses.Count];
            for (int i = 0; i < shown.Length; i++) shown[i] = -1;
        }

        void OnDestroy() { if (Current == this) Current = null; }

        public float Clock { get { return Time.time + clockOffset; } }

        /// <summary>Phase index and seconds left in it for signal `sig` at time t.</summary>
        public int Phase(int sig, float t, out float left)
        {
            left = 0f;
            if (graph == null || sig < 0 || sig >= graph.signals.Length) return -1;
            var s = graph.signals[sig];
            float cyc = s.Cycle;
            if (cyc <= 0f) return -1;
            float u = (t + s.offset) % cyc; if (u < 0f) u += cyc;
            for (int i = 0; i < s.phases.Length; i++)
            {
                if (u < s.phases[i].seconds) { left = s.phases[i].seconds - u; return i; }
                u -= s.phases[i].seconds;
            }
            return s.phases.Length - 1;
        }

        /// <summary>Vehicle light of `group` at signal `sig` now: 0 green, 1 amber, 2 red.</summary>
        public int Light(int sig, int group) { return LightAt(sig, group, Clock); }

        public int LightAt(int sig, int group, float t)
        {
            float left;
            int p = Phase(sig, t, out left);
            if (p < 0) return 0;
            var ph = graph.signals[sig].phases[p];
            if (ph.group != group) return 2;
            return ph.light == 0 ? 0 : ph.light == 1 ? 1 : 2;
        }

        /// <summary>Pedestrian light of `group`: true = green (incl. the flashing on-half), false = red or the flashing off-half.</summary>
        public bool PedGreen(int sig, int group, float t) { return PedState(sig, group, t) == 1; }

        /// <summary>0 red, 1 green lit, 2 green flashing and dark this half-second (red stays dark while the green flashes).</summary>
        public int PedState(int sig, int group, float t)
        {
            float left;
            int p = Phase(sig, t, out left);
            if (p < 0) return 0;
            var ph = graph.signals[sig].phases[p];
            if (ph.group != group || ph.light != 0) return 0;
            float walk = left - PedEarlySeconds;                       // the walkers' phase ends before the vehicles' green does
            if (walk <= 0f) return 0;
            if (walk > PedFlashSeconds) return 1;
            return Mathf.FloorToInt(walk / PedFlashHalf) % 2 == 1 ? 1 : 2;
        }

        void Update()
        {
            using (IwPerf.Scope(IwPerf.Slot.Traffic)) Tick();       // counted with the traffic (review M5)
        }

        void Tick()
        {
            if (graph == null || rends == null) return;
            float t = Clock;
            for (int i = 0; i < lenses.Count; i++)
            {
                var l = lenses[i];
                int ri = lensRend[i];
                if (ri < 0) continue;
                bool on;
                if (l.ped) { int ps = PedState(l.signal, l.group, t); on = l.colour == 0 ? ps == 1 : ps == 0; }
                else
                {
                    int light = LightAt(l.signal, l.group, t);
                    on = light == l.colour;
                }
                int st = on ? 1 : 0;
                if (st == shown[i]) continue;
                shown[i] = st;
                var arr = mats[ri];
                if (l.index >= 0 && l.index < arr.Length) { arr[l.index] = on ? l.on : l.off; dirty[ri] = true; }
            }
            for (int i = 0; i < rends.Length; i++)
            {
                if (!dirty[i]) continue;
                dirty[i] = false;
                if (rends[i] != null) rends[i].sharedMaterials = mats[i];
            }
        }
    }
}
