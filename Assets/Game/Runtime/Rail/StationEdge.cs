// StationEdge.cs  -  the walk-in portal between the town and a station scene (Design/Train/BUILD_PROMPT.md default "edge fade").
// A trigger box; when the player walks in, RailTravel loads the target scene at the target RailSpawn. target: "town" (the town scene
// of the current time) or a station id (RailNames). Placed by GameAssembler.Rail: in the town on the station road at the core's west
// edge (bd_station x = -60), in the Iwatsuki station on the plaza's far side and at the bottom of the west stairs (DECISIONS R-7).
using UnityEngine;

namespace Game
{
    [RequireComponent(typeof(BoxCollider))]
    public sealed class StationEdge : MonoBehaviour
    {
        public string target = "town";       // "town" or a RailNames station id
        public string spawnId = "";          // RailSpawn id in the target scene
        float armedAt;

        void Start() { armedAt = Time.time + 1.5f; GetComponent<BoxCollider>().isTrigger = true; }   // not on the arrival frame

        void OnTriggerEnter(Collider other)
        {
            if (Time.time < armedAt || RailTravel.Busy) return;
            var r = GameRoot.I;
            if (r == null || r.Mode != GameMode.Playing) return;
            if (other.GetComponentInParent<GamePlayer>() == null) return;
            string time = RailTravel.CurrentTime;
            if (target == "town")
            {
                var rs = IcCard.Rail;
                string back = string.IsNullOrEmpty(rs.townTime) ? time : rs.townTime;     // the day town has no day station (R-6): go back to day
                RailTravel.Go(GameScenes.Town(back), spawnId, d => d.rail.townTime = "");
            }
            else RailTravel.Go(GameScenes.Station(target, time), spawnId, d => { if (GameScenes.IsTown(r.sceneKey)) d.rail.townTime = time; });
        }
    }
}
