// RideVehicle.cs  -  what BikeRider needs from anything the player rides (Design/Scooter/BUILD_PROMPT.md 6.1, DECISIONS SC-1): the
// player's own bike (PlayerBike) and the rental e-scooters (ShareScooter) derive from it, so one riding state (BikeRider, RideMath)
// drives both. A vehicle gives its ride profile, where the rider's feet go, its parked pose, and follows the rider every frame; it
// may cap the speed (battery, pavement mode), switch a mode while stopped (the scooter's pavement mode) and refuse to drive
// (empty battery). Pushing stays a bike thing (BK-16). No per-frame allocation.
using UnityEngine;

namespace Game
{
    public abstract class RideVehicle : Interactable
    {
        protected BikeRider rider;

        public bool Ridden { get { return rider != null; } }
        public BikeRider Rider { get { return rider; } }
        /// <summary>Ground speed from the last moves (m/s; riding or pushing), smoothed.</summary>
        public float RollSpeed { get; protected set; }
        public abstract RideProfile Profile { get; }
        /// <summary>Not in the world right now (missing, removed): cannot be mounted.</summary>
        public virtual bool Hidden { get { return false; } }
        /// <summary>The bike's condition (flat, chain off ...); vehicles without one are always Ok.</summary>
        public virtual BikeCondition RideCondition { get { return BikeCondition.Ok; } }
        /// <summary>Speed cap in m/s for this frame (battery, pavement mode); 0 = no cap beyond the profile.</summary>
        public virtual float SpeedCap { get { return 0f; } }
        /// <summary>False = the motor gives no drive (an empty battery); the rider can still roll and brake.</summary>
        public virtual bool CanDrive { get { return true; } }
        /// <summary>The Ride map's Mode key: switch a mode (scooter pavement mode). stopped = the rider stands still. Returns true when
        /// something changed.</summary>
        public virtual bool ToggleMode(bool stopped) { return false; }
        /// <summary>Getting off: a vehicle may claim its own parking pose (the rental scooter snaps into a free port slot). True = use
        /// origin / heading as they are now and skip the general parking search.</summary>
        public virtual bool SnapParking(ref Vector3 origin, ref float heading) { return false; }
        /// <summary>The horn / bell key while this vehicle is ridden (sound is the vehicle's own audio).</summary>
        public virtual bool HasBell { get { return true; } }

        /// <summary>Where the rider's feet go when mounted (the seat is behind the vehicle's origin, which sits between the wheels).</summary>
        public Vector3 SeatFeet { get { return transform.position - Forward * Profile.seatBack; } }
        public Vector3 Forward { get { var f = transform.forward; f.y = 0f; return f.sqrMagnitude > 1e-6f ? f.normalized : Vector3.forward; } }
        public float Yaw { get { return transform.eulerAngles.y; } }

        /// <summary>Called by BikeRider when the player gets on (by) or off (null).</summary>
        public abstract void SetRidden(BikeRider by);
        /// <summary>Legs and forearms on / off (hidden at the start of getting off).</summary>
        public abstract void SetRiderPartsVisible(bool on);
        /// <summary>Places the parked vehicle (upright).</summary>
        public abstract void Park(Vector3 pos, float yaw);
        /// <summary>Every frame while ridden: origin between the wheels, heading, lean (deg, + = right), distance moved, driving.</summary>
        public abstract void Follow(Vector3 origin, float yaw, float lean, float ds, bool driving, float dt);

        /// <summary>Ground height under a point (ray from 3 m above, solid colliders only, not a ride vehicle or the player).</summary>
        public static Vector3 GroundAt(Vector3 p)
        {
            var hits = groundHits;
            int n = Physics.RaycastNonAlloc(p + Vector3.up * 3f, Vector3.down, hits, 8f, ~0, QueryTriggerInteraction.Ignore);
            float best = float.MaxValue; float y = p.y;
            for (int i = 0; i < n; i++)
            {
                var c = hits[i].collider;
                if (c == null || c is CharacterController || c.GetComponentInParent<RideVehicle>() != null) continue;
                if (hits[i].distance < best) { best = hits[i].distance; y = hits[i].point.y; }
            }
            p.y = y; return p;
        }
        static readonly RaycastHit[] groundHits = new RaycastHit[8];
    }
}
