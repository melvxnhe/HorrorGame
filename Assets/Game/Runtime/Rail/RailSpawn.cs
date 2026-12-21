// RailSpawn.cs  -  a named arrival point in a scene (town edge, station plaza, platforms, the carriage). After a scene switch
// (RailTravel) the save carries rail.arriveAt; when SaveSystem has applied it, the matching RailSpawn moves the player here and clears
// the id, so a later load of a real save never jumps. Placed by GameAssembler.Rail (generator code only).
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public sealed class RailSpawn : MonoBehaviour
    {
        public string id = "";
        static readonly List<RailSpawn> all = new List<RailSpawn>();
        SaveSystem hooked;

        void OnEnable() { all.Add(this); }
        void OnDisable() { all.Remove(this); if (hooked != null) hooked.Restored -= Apply; hooked = null; }

        void Start()
        {
            hooked = SaveSystem.Instance;
            if (hooked != null) hooked.Restored += Apply;
            // the scene's SaveSystem may have applied the save before this Start (order of Starts is not fixed): apply now
            Apply(GameState.Data);
        }

        public static RailSpawn Find(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            foreach (var s in all) if (s != null && s.id == id) return s;
            return null;
        }

        static void Apply(SaveData d)
        {
            if (d == null || d.rail == null || string.IsNullOrEmpty(d.rail.arriveAt)) return;
            var s = Find(d.rail.arriveAt);
            if (s == null) return;
            var live = GameState.Data;
            var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
            if (p == null) return;
            p.Teleport(s.transform.position, s.transform.eulerAngles.y, 0f);
            d.rail.arriveAt = "";
            if (live != null && live.rail != null) live.rail.arriveAt = "";
            string note = live != null && live.rail != null ? live.rail.arriveNote : d.rail.arriveNote;
            if (!string.IsNullOrEmpty(note))
            {
                if (live != null && live.rail != null) live.rail.arriveNote = "";
                d.rail.arriveNote = "";
                if (note == TaxiStand.Note) s.StartCoroutine(ToastInView(TaxiStand.ArrivalLine));
            }
        }

        /// <summary>The save is applied while the screen still is black: the line waits for the picture, or half of its time is gone (13-10).</summary>
        static IEnumerator ToastInView(string text)
        {
            var fade = GameSession.Instance.GetComponent<FtfScreenFade>();
            while (GameSession.IsLoading || (fade != null && fade.Alpha > 0.1f)) yield return null;
            if (GameHud.I != null) GameHud.I.Toast(text);
        }

        void OnDrawGizmos() { Gizmos.color = Color.cyan; Gizmos.DrawWireSphere(transform.position + Vector3.up * 0.9f, 0.4f); Gizmos.DrawRay(transform.position + Vector3.up * 0.9f, transform.forward); }
    }
}
