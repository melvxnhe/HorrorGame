// BikeViewmodel.cs  -  the moving parts of the player's mamachari that the rider sees (Design/Bike/BUILD_PROMPT.md 8.2 and 8.3;
// DECISIONS BK-8, BK-4). Everything here is the world bike itself, not a separate first-person copy: from the eye (1.52 m, 0.15 m
// behind the bike origin) the nearest first-person vertex is 0.44 m away with the bar turned 35 deg (Tools/world/bike/bike_build.py
// checks it on every build), so the camera's near plane (0.1 m) never cuts the bar, the arms or the basket.
//   steer     the bar, fork, front wheel, basket, lamp and the hands turn about the head-tube axis by the rider's steer angle
//   arms      forearms and upper arms follow the hands from shoulders that stay with the bike (RideArms, FR-520)
//   levers    both brake levers pull toward the grips with the brake input (smoothed, 0.08 s)
//   bell      the thumb lever flicks on BikeRider.BellRung
//   stand     the centre stand folds up while ridden, down when parked (0.25 s)
//   lamp      hub-dynamo auto light: lit only while the wheel turns (> 0.5 m/s) and it is dark (town clock 18:20 - 05:00, the traffic
//             headlight window); lit = the lens material swaps to the emissive one and an additive road-glow patch shows ahead.
//             No Light component (report §10.3 step 13: no flashlight; BK-4).
// No allocation per frame; wired by GameAssembler.Bike (generator code only).
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public sealed class BikeViewmodel : MonoBehaviour
    {
        public PlayerBike bike;
        public Transform steer;
        [Tooltip("Head-tube axis in the steer pivot's local space (vehicle space).")] public Vector3 steerAxis = Vector3.up;
        public RideArms arms = new RideArms();
        public Transform leverL, leverR, bellLever, stand;
        public float leverPullDeg = 14f, bellFlickDeg = 28f, standUpDeg = 100f;
        public Renderer lens;
        public Material lensOff, lensOn;
        public GameObject roadGlow;
        [Tooltip("Lamp on from this minute of the day (18:20, the traffic headlight start) until lampOffMinute (05:00).")]
        public float lampOnMinute = 18 * 60 + 20, lampOffMinute = 5 * 60;
        public float lampMinSpeed = 0.5f;

        float pull, bellT = 99f, standUp, lastSteer;
        bool lampLit, lampInit;

        public bool LampLit { get { return lampLit; } }

        void OnEnable() { BikeRider.BellRung += OnBell; }
        void OnDisable() { BikeRider.BellRung -= OnBell; }
        void OnBell(Vector3 at) { if (bike != null && bike.Ridden) bellT = 0f; }

        public static bool Dark(float minuteOfDay, float on, float off) { return minuteOfDay >= on || minuteOfDay < off; }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            var r = bike != null ? bike.Rider : null;
            bool ridden = r != null && r.Active;
            float sAng = ridden ? r.Steer : lastSteer;
            lastSteer = sAng;
            if (steer != null) steer.localRotation = Quaternion.AngleAxis(sAng, steerAxis);
            if (ridden) arms.Set(steer);                                             // not drawn on a parked bike

            float brake = ridden ? Mathf.Clamp01(r.BrakeInput) : 0f;
            pull = Mathf.MoveTowards(pull, brake, dt / 0.08f);
            if (leverL != null) leverL.localRotation = Quaternion.AngleAxis(-leverPullDeg * pull, Vector3.up);
            if (leverR != null) leverR.localRotation = Quaternion.AngleAxis(leverPullDeg * pull, Vector3.up);

            if (bellLever != null)
            {
                bellT += dt;
                float k = bellT < 0.12f ? Mathf.Sin(bellT / 0.12f * Mathf.PI) : 0f;
                bellLever.localRotation = Quaternion.AngleAxis(-bellFlickDeg * k, Vector3.up);
            }

            standUp = Mathf.MoveTowards(standUp, ridden ? 1f : 0f, dt / 0.25f);
            if (stand != null) stand.localRotation = Quaternion.AngleAxis(standUpDeg * standUp, Vector3.right);

            bool lit = ridden && Mathf.Abs(r.Speed) > lampMinSpeed && Dark(IwTownClock.MinuteOfDay, lampOnMinute, lampOffMinute);
            if (lit != lampLit || !lampInit)
            {
                lampInit = true; lampLit = lit;
                if (lens != null) lens.sharedMaterial = lit ? lensOn : lensOff;
                if (roadGlow != null) roadGlow.SetActive(lit);
            }
        }
    }
}
