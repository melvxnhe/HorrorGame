// RailStation.cs  -  the one per-scene description of the station the player is in (Design/Train/BUILD_PROMPT.md R3/R4). Put on the
// "Station" root by RailWiring. Everything station-specific the runtime needs (track positions, platform side, gate direction, the
// timetable) is read through here, so the same gate / board / train code serves Iwatsuki (RailLayout) and Higashi-Iwatsuki
// (RailLayout.Higashi). Story-neutral.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class RailStation : MonoBehaviour
    {
        public static RailStation Current { get; private set; }

        [Tooltip("RailNames id: iwatsuki | higashi_iwatsuki")] public string stationId = RailNames.Iwatsuki;
        [Tooltip("Assets/Iwatsuki/Layout/iwatsuki_trains.json")] public TextAsset timetableJson;
        public bool night;

        void Awake() { Current = this; }

        float nextRescue;
        /// <summary>Safety net (review R1 flow #12): a player who ends up on the track bed beside a platform (an old save, a door push) is put
        /// back on the nearest platform. Not while riding or during a scene change.</summary>
        void Update()
        {
            if (Time.time < nextRescue) return;
            nextRescue = Time.time + 0.5f;
            if (RideController.Riding || RailTravel.Busy) return;
            var g = GameRoot.I; if (g == null || g.Mode != GameMode.Playing) return;
            var p = InteractionUtil.Player(); if (p == null || !p.Controller.enabled) return;
            Vector3 q = p.transform.position;
            if (q.y > RailLayout.PlatformTopY - 0.4f || q.x < PlatformX0 - 30f || q.x > PlatformX1 + 30f) return;
            // anywhere in the track band below platform height (between and beside the tracks; review R2 #5); the plazas lie outside it
            float z0 = IsHigashi ? RailLayout.Higashi.Track1Z : RailLayout.Track1Z, z1 = IsHigashi ? RailLayout.Higashi.Track2Z : RailLayout.Track3Z;
            if (q.z < z0 - RailLayout.PlatformEdgeGap - 1.5f || q.z > z1 + RailLayout.PlatformEdgeGap + 1.5f) return;
            string id = !IsHigashi && q.z < (RailLayout.Track1Z + RailLayout.Track2Z) * 0.5f ? "p1" : "island";
            var s = RailSpawn.Find(id); if (s == null) return;
            p.Teleport(s.transform.position, s.transform.eulerAngles.y, 0f);
            if (GameHud.I != null) GameHud.I.Toast("You climb back up onto the platform.");
            Debug.Log("RailStation: player rescued from the track bed at " + q + " -> " + id);
        }
        void OnEnable() { Current = this; }
        void OnDestroy() { if (Current == this) Current = null; }

        RailTimetable tt;
        public RailTimetable Timetable { get { if (tt == null) tt = RailTimetable.From(timetableJson); return tt; } }
        public bool IsHigashi { get { return stationId == RailNames.Higashi; } }

        /// <summary>Platform tracks of this station.</summary>
        public int[] Tracks { get { return TracksOf(stationId); } }
        public static int[] TracksOf(string station) { return station == RailNames.Higashi ? new[] { 1, 2 } : new[] { 1, 2, 3 }; }

        public float TrackZ(int track) { return TrackZOf(stationId, track); }
        public static float TrackZOf(string station, int track) { return station == RailNames.Higashi ? RailLayout.Higashi.TrackZ(track) : RailLayout.TrackZ(track); }
        /// <summary>+1 = the platform is on the +z side of the track (car side L), -1 = -z side (car side R).</summary>
        public int PlatformSide(int track) { return PlatformSideOf(stationId, track); }
        public static int PlatformSideOf(string station, int track) { return station == RailNames.Higashi ? RailLayout.Higashi.PlatformSide(track) : RailLayout.PlatformSide(track); }
        public float PlatformX0 { get { return IsHigashi ? RailLayout.Higashi.PlatformX0 : RailLayout.PlatformX0; } }
        public float PlatformX1 { get { return IsHigashi ? RailLayout.Higashi.PlatformX1 : RailLayout.PlatformX1; } }
        /// <summary>Direction of walking through the gates from the free side into the paid area: +1 = +x (Iwatsuki), -1 = -x (Higashi).</summary>
        public int EnterSign { get { return IsHigashi ? -1 : +1; } }
        public float GateLineX { get { return IsHigashi ? RailLayout.Higashi.GateLineX : RailLayout.GateLineX; } }

        /// <summary>Platform track a timetable run uses at this station (Iwatsuki: the run's own track field; Higashi: by direction).</summary>
        public int TrackOfRun(RailTimetable.Entry e) { return TrackOfRunAt(stationId, e); }
        public static int TrackOfRunAt(string station, RailTimetable.Entry e)
        {
            if (station == RailNames.Iwatsuki) return e.track > 0 ? e.track : RailTimetable.TrackOf(station, e.dir);
            return RailTimetable.TrackOf(station, e.dir);
        }

        /// <summary>The tracks served by the platform at layout depth z: tracks within 7 m with no other track between (P1 -> 1, the
        /// Iwatsuki island -> 2, 3; the Higashi island -> 1, 2). Used by the bench wait (review R1 flow #4).</summary>
        public static int[] PlatformTracksAt(string station, float z)
        {
            var all = TracksOf(station);
            var res = new System.Collections.Generic.List<int>(2);
            foreach (int t in all)
            {
                float tz = TrackZOf(station, t);
                if (Mathf.Abs(tz - z) > 7f) continue;
                bool blocked = false;
                foreach (int o in all) { if (o == t) continue; float oz = TrackZOf(station, o); if ((oz - z) * (tz - z) > 0f && Mathf.Abs(oz - z) < Mathf.Abs(tz - z)) blocked = true; }
                if (!blocked) res.Add(t);
            }
            return res.ToArray();
        }

        /// <summary>The game clock in service seconds (04:00 day start).</summary>
        public static double Now { get { return RailTimetable.ServiceSeconds(GameState.Data.clockMinutes); } }
    }
}
