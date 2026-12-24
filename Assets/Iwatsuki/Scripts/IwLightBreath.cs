// IwLightBreath.cs  -  the faint coloured light of traffic signals and level-crossing lamps on the road (graphics loop r1, LI-15). The pools are
// meshes with the additive shader Iwatsuki/LightPool, made by IwWorldBuilder.LightPools.cs; this component only follows the lamps: a signal's
// pool wears the colour of the lit lens, a crossing lamp's pool is on while that lamp is on (IwCrossingSignal, 0.5 s per side). No light.
// Writes a renderer only when something changed; no allocation.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent, DefaultExecutionOrder(50)]                 // after IwSignalController and IwCrossingSignal
    public sealed class IwLightBreath : MonoBehaviour
    {
        [Serializable] public struct Head { public Renderer pool; public int signal, group; }
        [Serializable] public struct Lamp { public Renderer pool; public IwCrossingSignal signal; public bool left; }

        public Material green, amber, red;
        public List<Head> heads = new List<Head>();
        public List<Lamp> lamps = new List<Lamp>();

        int[] shown;

        void OnEnable() { shown = null; }

        void LateUpdate() { Refresh(); }

        /// <summary>Brings every pool to the state of its lamp now.</summary>
        public void Refresh()
        {
            if (shown == null || shown.Length != heads.Count) { shown = new int[heads.Count]; for (int i = 0; i < shown.Length; i++) shown[i] = -1; }
            var sig = IwSignalController.Current;
            if (sig != null)
                for (int i = 0; i < heads.Count; i++)
                {
                    var h = heads[i];
                    int c = sig.Light(h.signal, h.group);
                    if (c == shown[i] || h.pool == null) continue;
                    shown[i] = c;
                    h.pool.sharedMaterial = c == 0 ? green : c == 1 ? amber : red;
                }
            for (int i = 0; i < lamps.Count; i++)
            {
                var l = lamps[i];
                if (l.pool == null) continue;
                bool on = l.signal != null && l.signal.IsLit(l.left);
                if (l.pool.enabled != on) l.pool.enabled = on;
            }
        }
    }
}
