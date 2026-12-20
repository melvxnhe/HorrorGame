// CarPassenger.cs  -  the player seated in a car (Design/CarRides/BUILD_PROMPT.md 6.5; DECISIONS CR-3, CR-4). Lives on the player next to
// GamePlayer, like BikeRider. While Active, GamePlayer.Tick hands its frame to Tick(): the look turns the head inside the seat's cone
// (IwSeatAnchor yaw / pitch limits, relative to the car), the head bob is held at speed 0 so no footsteps play (audio rule 4), the FOV
// is the seated 55.4 deg (§8.1) scaled by the player's FOV setting / 60. In LateUpdate, after the traffic system has drawn the car,
// the player is put at the seat: feet below the seat's eye point, body yaw = the car's yaw plus the seat's rest yaw, and the camera
// takes 40 % of the car body's pitch (capped 1.5 deg; off with head bob Off, half at Reduced). The player is out of the traffic sim
// (IwTrafficSystem.PlayerInSim false), so the ride car does not brake for its own passenger; GameRoot.InCar turns saves off, limits
// the Interactor to the cabin and lets the seat decide about the phone. Getting in and out happens in a fade the director runs; this
// component only switches the state. No per-frame allocation.
using Iwatsuki;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(GamePlayer))]
    [DefaultExecutionOrder(100)]
    public sealed class CarPassenger : MonoBehaviour
    {
        [Header("Wiring (found when empty)")]
        public GamePlayer player;
        public Interactor interactor;

        IwRide ride;
        IwSeatAnchor seat;
        float lookYaw, pitch;
        Vector2 lookPending;

        public bool Active { get { return ride != null && seat != null; } }
        public IwRide Ride { get { return ride; } }
        public IwSeatAnchor Seat { get { return seat; } }
        public float LookYaw { get { return lookYaw; } }
        public float LookPitch { get { return pitch; } }
        /// <summary>The player was moved out of the car by something else (a load, a teleport): the director ends the ride state.</summary>
        public static event System.Action<CarPassenger> ForcedOut;

        void Awake() { Init(); }
        void Init()
        {
            if (player == null) player = GetComponent<GamePlayer>();
            if (interactor == null) interactor = GetComponent<Interactor>();
        }

        void OnDisable()
        {
            if (!Active) return;
            Clear();
            var h = ForcedOut; if (h != null) h(this);     // the director ends the ride (fork review)
        }

        /// <summary>Sits the player in the seat now (call it inside the fade). False when the player cannot (on the bike, no seat).</summary>
        public bool Board(IwRide r, IwSeatAnchor s)
        {
            Init();
            if (r == null || s == null || player == null || player.OnBike || Active) return false;
            ride = r; seat = s;
            lookYaw = 0f; pitch = 0f; lookPending = Vector2.zero;
            var root = GameRoot.I;
            if (root != null) { root.InCar = true; root.CarPhoneAllowed = s.phoneAllowed; }
            IwTrafficSystem.SetPlayerMotion(transform.position, Vector3.zero, TlPlayerMode.Walking);
            IwTrafficSystem.PlayerInSim = false;
            r.CabinListener = true;
            if (r.Cabin != null) r.Cabin.SetOccupied(true);
            if (interactor != null) interactor.restrictTo = r.Rig != null ? r.Rig.transform : null;
            Follow();
            return true;
        }

        /// <summary>The seated player's ride was re-pinned (Design/Transit RUNTIME_CONTRACT: a taxi's destination and "Stop here" go through
        /// ride.End() + PinVehicle on the same vehicle): the seat, look and body stay, the ride handle becomes the new one (cabin listener on).
        /// False when not seated or the new ride has another body.</summary>
        public bool Rebind(IwRide r)
        {
            if (!Active || r == null || r.Rig != ride.Rig) return false;
            ride = r;
            r.CabinListener = true;
            if (r.Cabin != null) r.Cabin.SetOccupied(true);
            return true;
        }

        /// <summary>Stands the player at feet (world) facing yaw and ends the seated state (inside the fade).</summary>
        public void Alight(Vector3 feet, float yaw)
        {
            if (!Active) return;
            Clear();
            player.EndSeat(feet, yaw);
        }

        void Clear()
        {
            var r = ride;
            ride = null; seat = null;
            var root = GameRoot.I;
            if (root != null) { root.InCar = false; root.CarPhoneAllowed = false; }
            IwTrafficSystem.PlayerInSim = true;
            if (r != null) { r.CabinListener = false; if (r.Cabin != null) r.Cabin.SetOccupied(false); }
            if (interactor != null) interactor.restrictTo = null;
            if (player != null) player.ApplySettings();
        }

        /// <summary>GamePlayer.Teleport while seated (a load): the seated state ends where the player now stands.</summary>
        public void OnTeleported()
        {
            if (!Active) return;
            Clear();
            if (player != null && !player.Controller.enabled) player.Controller.enabled = true;
            var h = ForcedOut; if (h != null) h(this);
        }

        /// <summary>GamePlayer.Tick hands the frame over while seated.</summary>
        public void Tick(float dt, bool lookOk)
        {
            if (!Active) return;
            var s = GameSettings.Current;
            if (lookOk && GameInput.Look != null)
            {
                Vector2 d = GameInput.LookDegrees();
                if (s.mouseSmoothing > 0)
                {
                    lookPending += d;
                    float tau = s.mouseSmoothing == 1 ? 0.03f : 0.07f;
                    float k = 1f - Mathf.Exp(-dt / tau);
                    Vector2 step = lookPending * k; lookPending -= step; d = step;
                }
                lookYaw += d.x; pitch -= d.y;
                CarMath.ClampLook(ref lookYaw, ref pitch, seat.yawLimit, seat.pitchUp, seat.pitchDown);
            }
            else lookPending = Vector2.zero;
            if (player.walkingRig != null) player.walkingRig.fieldOfView = CarMath.Fov(s.fov);
            Follow();
        }

        void LateUpdate() { if (Active) Follow(); }

        /// <summary>Puts the player at the seat (after the traffic system moved the car this frame).</summary>
        void Follow()
        {
            if (ride == null || seat == null) return;
            if (ride.Rig == null || !ride.Rig.gameObject.activeInHierarchy) return;
            var car = ride.Rig.transform;
            float carYaw = car.eulerAngles.y;
            float restYaw = Mathf.DeltaAngle(0f, (Quaternion.Inverse(car.rotation) * seat.transform.rotation).eulerAngles.y);
            float bodyPitch = ride.Rig.pitch;
            float scale = GameSettings.Current.HeadBobScale;
            float p = pitch + CarMath.CarPitch(bodyPitch, scale);
            float eyeH = player.eyeHeight;
            Vector3 feet = seat.Eye - Vector3.up * eyeH;
            player.SeatPose(feet, carYaw + restYaw, lookYaw, p, eyeH);
        }
    }
}
