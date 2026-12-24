// StationEdge.cs  -  the walk-in portal between the town and a station scene (Design/Train/BUILD_PROMPT.md default "edge fade").
// A trigger box; when the player walks in, RailTravel loads the target scene at the target RailSpawn. target: "town" or a station id
// (RailNames); the time of day of the target scene follows the game clock (FR-2). Placed by GameAssembler.Rail: in the town on the
// station road at the core's west edge (bd_station x = -60), in the Iwatsuki station on the plaza's far side and at the bottom of the
// west stairs (DECISIONS R-7).
// "Is the player in the box" is asked every frame instead of waiting for a trigger event: an event that came too early (the first 1.5 s
// after the arrival, a menu, a scripted moment) was lost for good, and the way back looked blocked (finding 06-14).
using UnityEngine;

namespace Game
{
    [RequireComponent(typeof(BoxCollider))]
    public sealed class StationEdge : MonoBehaviour
    {
        public string target = "town";       // "town" or a RailNames station id
        public string spawnId = "";          // RailSpawn id in the target scene
        public const float ArmSeconds = 1.5f;   // not on the arrival frame
        float armedAt;
        BoxCollider box;

        void Start() { armedAt = Time.time + ArmSeconds; box = GetComponent<BoxCollider>(); box.isTrigger = true; }

        void Update()
        {
            if (Time.time < armedAt || RailTravel.Busy) return;
            var r = GameRoot.I;
            if (r == null || r.Mode != GameMode.Playing) return;
            var p = r.Player as GamePlayer;
            if (p == null || !p.Controller.enabled || !Touches(box, p.transform.position, p.Controller.radius, p.Controller.height)) return;   // controller off: seated in a car, bus or train
            RailTravel.Go(target == "town" ? GameScenes.Town(RailTravel.TimeIn()) : GameScenes.Station(target, RailTravel.TimeIn()), spawnId);
        }

        /// <summary>Does a standing capsule (feet, radius, height) reach into the box? The box is grown by the radius (the generator never
        /// scales it), as the trigger event would see it.</summary>
        public static bool Touches(BoxCollider box, Vector3 feet, float radius, float height)
        {
            if (box == null) return false;
            Vector3 q = box.transform.InverseTransformPoint(feet) - box.center, half = box.size * 0.5f;
            return Mathf.Abs(q.x) <= half.x + radius && Mathf.Abs(q.z) <= half.z + radius && q.y <= half.y && q.y + height >= -half.y;
        }
    }
}
