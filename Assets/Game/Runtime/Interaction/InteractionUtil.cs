// InteractionUtil.cs  -  shared helpers of the interaction kit (Phase C, PLAN C2): player lookup, "would this move push the player"
// test for doors and drawers (RP R5.4: doors never trap or push the player through geometry; a blocked leaf stops), renderer
// hiding for taken items, easing.
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public static class InteractionUtil
    {
        static readonly Collider[] buf = new Collider[64];

        /// <summary>The scene's player (GameRoot service), or null.</summary>
        public static GamePlayer Player(Interactor who = null)
        {
            if (who != null && who.player != null) return who.player;
            var r = GameRoot.I;
            return r != null ? r.Player as GamePlayer : null;
        }

        /// <summary>True when one of `cols` (non-trigger) overlaps the player's capsule (inflated by 2 cm). Syncs transforms first,
        /// so call it right after moving a leaf. Cheap early-out on bounds.</summary>
        public static bool OverlapsPlayer(GamePlayer p, Collider[] cols)
        {
            if (p == null || cols == null || cols.Length == 0) return false;
            Physics.SyncTransforms();
            Vector3 a, b; float r;
            p.GetCapsule(out a, out b, out r);
            r += 0.02f;
            var box = new Bounds((a + b) * 0.5f, new Vector3(2f * r, Mathf.Abs(b.y - a.y) + 2f * r, 2f * r));
            bool any = false;
            foreach (var c in cols) if (c != null && c.enabled && !c.isTrigger && c.bounds.Intersects(box)) { any = true; break; }
            if (!any) return false;
            int n = Physics.OverlapCapsuleNonAlloc(a, b, r, buf, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
                for (int k = 0; k < cols.Length; k++)
                    if (buf[i] == cols[k]) return true;
            return false;
        }

        /// <summary>Non-trigger colliders under t (the moving part).</summary>
        public static Collider[] SolidColliders(Transform t)
        {
            if (t == null) return new Collider[0];
            var l = new List<Collider>();
            foreach (var c in t.GetComponentsInChildren<Collider>(true)) if (!c.isTrigger) l.Add(c);
            return l.ToArray();
        }

        public static float EaseOut(float u) { u = Mathf.Clamp01(u); return 1f - (1f - u) * (1f - u); }

        /// <summary>Shows or hides every renderer and collider under root (a taken pickup stays in the scene, hidden, so its
        /// IGameStateful state can still be captured and restored).</summary>
        public static void SetVisible(GameObject root, bool visible)
        {
            if (root == null) return;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true)) r.enabled = visible;
            foreach (var c in root.GetComponentsInChildren<Collider>(true)) c.enabled = visible;
        }

        public static void SetRenderersVisible(GameObject root, bool visible)
        {
            if (root == null) return;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true)) r.enabled = visible;
        }

        /// <summary>Tiny "k=v;k=v" state strings for IGameStateful (no JSON for three numbers).</summary>
        public static string Get(string state, string key, string fallback = "")
        {
            if (string.IsNullOrEmpty(state)) return fallback;
            foreach (var part in state.Split(';'))
            {
                int i = part.IndexOf('=');
                if (i > 0 && part.Substring(0, i) == key) return part.Substring(i + 1);
            }
            return fallback;
        }
        public static bool GetBool(string state, string key, bool fallback) { var v = Get(state, key, null); return v == null ? fallback : v == "1"; }
        public static float GetFloat(string state, string key, float fallback)
        {
            var v = Get(state, key, null); float f;
            return v != null && float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out f) ? f : fallback;
        }
        public static string B(bool v) { return v ? "1" : "0"; }
        public static string F(float v) { return v.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture); }
    }
}
