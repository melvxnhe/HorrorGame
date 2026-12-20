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
        void OnEnable() { Current = this; }
        void OnDestroy() { if (Current == this) Current = null; }

        public RailTimetable Timetable { get { return RailTimetable.From(timetableJson); } }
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
        public int TrackOfRun(RailTimetable.Entry e)
        {
            if (stationId == RailNames.Iwatsuki) return e.track > 0 ? e.track : RailTimetable.TrackOf(stationId, e.dir);
            return RailTimetable.TrackOf(stationId, e.dir);
        }

        /// <summary>The game clock in service seconds (04:00 day start).</summary>
        public static double Now { get { return RailTimetable.ServiceSeconds(GameState.Data.clockMinutes); } }
    }
}
