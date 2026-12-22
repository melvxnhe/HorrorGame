// RideMath.cs  -  the bike's numbers as pure functions (Design/Bike/PLAN.md "Riding model", BUILD_PROMPT 6.1). No state, no Unity
// objects, no allocation: BikeRider calls them every frame, GameplayTests (RideTests) call them with a fixed dt.
// Model: kinematic bicycle on the player's CharacterController (no wheel physics). Speed v along the bike's heading:
//   pedal   a = a0 * p * max(0, 1 - (v / vTarget)^2) + p * drag(v) below vTarget  (a0 1.2 m/s^2, e-assist 2.0 up to 3 m/s; full
//           pedal settles at vTarget: cruise 4.5, pedal hard 5.8)
//   drag    0.15 + 0.004 v^2 (rolling + air, m/s^2)            coasting from 4.5 m/s takes about 25 s to stop on the flat
//   brake   3.5 m/s^2 * b                                       (good rim / band brakes on dry asphalt, NILIM cyclist data)
//   hill    -k * g * sin(slope): k 0.6 uphill (the rider pushes harder, the rest is felt), 0.3 downhill (rider brakes a little)
//   back    holding brake at a standstill walks the bike back at up to 1.0 m/s
// Steering: angle limit 35 deg below 1.5 m/s down to 10 deg at 5.8 m/s (linear), and never more than sideAccel (3.3 m/s^2) of sideways
//   force, so 10 deg at 4.5 m/s and 6 deg at 5.8 (04-11, FR-31); steer rate 120 deg/s out (60 from 3 m/s on), 180 deg/s back;
//   yaw rate = v * tan(delta) / L, wheelbase L 1.08 m (the Veh_Bicycle model). Lean (visual) = atan(v^2 / (g R)) = atan(v * yawRate / g),
//   smoothed 0.25 s, cap 25 deg; camera roll = 0.3 * lean, cap 5 deg (comfort, PLAN "Camera"). FOV offset 4 * clamp01(v / 5.8).
using UnityEngine;

namespace Game
{
    public static class RideMath
    {
        public const float G = 9.81f;

        /// <summary>Forward acceleration (m/s^2) for speed v (m/s, may be negative when walking back). pedal / brake 0..1, hard = pedal-hard
        /// key, slopeSin = sin of the slope along the heading (positive = uphill).</summary>
        public static float Accel(RideProfile p, float v, float pedal, bool hard, float brake, float slopeSin, bool chainOn = true)
        {
            float a = 0f;
            if (v >= -0.01f)
            {
                if (chainOn && pedal > 0f)
                {
                    float vt = hard ? p.hardSpeed : p.cruiseSpeed;
                    float a0 = p.accel;
                    if (p.assistAccel > 0f && v < p.assistUntil) a0 = Mathf.Max(a0, p.assistAccel);
                    float f = 1f - (v / Mathf.Max(0.1f, vt)) * (v / Mathf.Max(0.1f, vt));
                    a += a0 * pedal * Mathf.Max(0f, f);
                    if (v < vt) a += pedal * Drag(v);              // the legs also carry the drag, so full pedal settles at vTarget
                }
                if (v > 0f) a -= Drag(v) + p.brakeDecel * brake;
            }
            a -= Hill(p, slopeSin);
            return a;
        }

        public static float Drag(float v) { v = Mathf.Abs(v); return v < 1e-4f ? 0f : 0.15f + 0.004f * v * v; }

        /// <summary>Hill term (m/s^2, positive = slows a forward rider): k_up * g * sin uphill, k_down * g * sin downhill.</summary>
        public static float Hill(RideProfile p, float slopeSin)
        {
            float k = slopeSin >= 0f ? p.hillUp : p.hillDown;
            return k * G * slopeSin;
        }

        /// <summary>One speed step with the stop rules: drag and brakes never reverse the bike; brake held at a standstill walks it back
        /// (target -walkBack, 1 m/s^2); releasing the brake while rolling back stops it at once (feet down).</summary>
        public static float StepSpeed(RideProfile p, float v, float pedal, bool hard, float brake, float slopeSin, float dt, bool chainOn = true)
        {
            if (v < -0.01f || (v <= 0.01f && brake > 0.5f && pedal <= 0f))
            {
                // walking the bike back (both feet on the ground): no hill, no drag
                float target = brake > 0.5f && pedal <= 0f ? -p.walkBackSpeed : 0f;
                return Mathf.MoveTowards(v, target, 1.0f * dt);
            }
            float a = Accel(p, v, pedal, hard, brake, slopeSin, chainOn);
            float nv = v + a * dt;
            if (nv < 0f) nv = 0f;                                   // brakes, drag or a hill stop the bike; the rider puts a foot down
            float cap = Mathf.Max(p.hardSpeed, p.topSpeed);
            if (p.topSpeed > 0f && nv > p.topSpeed) nv = p.topSpeed;                                           // hard top (scooters)
            if (nv > cap + 4f) nv = cap + 4f;                                                                  // steep hills: keep it sane
            return nv;
        }

        /// <summary>Steering angle limit (degrees) at speed v: 35 deg up to 1.5 m/s, linear to 10 deg at 5.8 m/s, 10 deg above; with
        /// sideAccel &gt; 0 also no more than atan(L * sideAccel / v^2), the angle that gives that sideways acceleration (04-11).</summary>
        public static float SteerLimit(RideProfile p, float v)
        {
            float u = Mathf.InverseLerp(p.steerLowSpeed, p.steerHighSpeed, Mathf.Abs(v));
            float limit = Mathf.Lerp(p.steerMaxLow, p.steerMaxHigh, u);
            if (p.sideAccel > 0f) limit = Mathf.Min(limit, Mathf.Atan(p.wheelbase * p.sideAccel / Mathf.Max(0.01f, v * v)) * Mathf.Rad2Deg);
            return limit;
        }

        /// <summary>Moves the steering angle toward input * limit: 120 deg/s away from centre (falling to steerRateFast at steerFastSpeed),
        /// 180 deg/s toward it.</summary>
        public static float StepSteer(RideProfile p, float delta, float input, float v, float dt)
        {
            float target = Mathf.Clamp(input, -1f, 1f) * SteerLimit(p, v);
            bool back = Mathf.Abs(target) < Mathf.Abs(delta) || (target * delta < 0f);
            float rate = back ? p.steerRateBack : Mathf.Lerp(p.steerRateOut, p.steerRateFast, Mathf.InverseLerp(p.steerLowSpeed, p.steerFastSpeed, Mathf.Abs(v)));
            return Mathf.MoveTowards(delta, target, rate * dt);
        }

        /// <summary>Mouse steering (option): the mouse holds a steering share -1..1, 0.03 per degree of movement, whatever the frame rate; it
        /// centres in 0.6 s once the mouse has rested for 0.1 s. idle = seconds without mouse movement (04-7).</summary>
        public static float MouseSteer(float share, float dxDeg, ref float idle, float dt)
        {
            if (Mathf.Abs(dxDeg) > 0.01f) { idle = 0f; return Mathf.Clamp(share + dxDeg * 0.03f, -1f, 1f); }
            idle += dt;
            return idle > 0.1f ? Mathf.MoveTowards(share, 0f, dt / 0.6f) : share;
        }

        /// <summary>The pad's left stick along its way up (pedal; pass -y for the brake): nothing below half way, so steering does not pedal
        /// or brake, all of it from 0.95 (R2P-5).</summary>
        public static float StickShare(float y) { return Mathf.InverseLerp(0.5f, 0.95f, y); }

        /// <summary>Pedal hard with the "toggle sprint" option: a press switches it, letting go of the pedal or braking ends it (02-15).</summary>
        public static bool HardLatch(bool latched, bool pressed, float pedal, float brake)
        {
            if (pedal < 0.05f || brake > 0.05f) return false;
            return pressed ? !latched : latched;
        }

        /// <summary>Yaw rate (degrees per second) of the kinematic bicycle: v * tan(delta) / L.</summary>
        public static float YawRate(RideProfile p, float v, float deltaDeg)
        {
            return v * Mathf.Tan(deltaDeg * Mathf.Deg2Rad) / Mathf.Max(0.3f, p.wheelbase) * Mathf.Rad2Deg;
        }

        /// <summary>Target lean (degrees, + = into a right turn) for speed v and yaw rate (deg/s): atan(v * omega / g), capped.</summary>
        public static float LeanTarget(RideProfile p, float v, float yawRateDeg)
        {
            float lean = Mathf.Atan(v * yawRateDeg * Mathf.Deg2Rad / G) * Mathf.Rad2Deg;
            return Mathf.Clamp(lean, -p.leanCap, p.leanCap);
        }

        /// <summary>First-order smoothing with time constant tau (s): exact for any dt.</summary>
        public static float Smooth(float current, float target, float tau, float dt)
        {
            if (tau <= 1e-4f) return target;
            return target + (current - target) * Mathf.Exp(-dt / tau);
        }

        /// <summary>Camera roll (degrees) from the bike's lean: 0.3 * lean, capped at 5 deg; 0 when the option is off.</summary>
        public static float CameraRoll(RideProfile p, float leanDeg, bool on)
        {
            if (!on) return 0f;
            return Mathf.Clamp(p.cameraRollShare * leanDeg, -p.cameraRollCap, p.cameraRollCap);
        }

        /// <summary>FOV offset (degrees): +4 at the pedal-hard speed, linear from 0, never negative; 0 when the option is off.</summary>
        public static float FovOffset(RideProfile p, float v, bool on)
        {
            if (!on) return 0f;
            return p.fovGain * Mathf.Clamp01(v / Mathf.Max(0.1f, p.hardSpeed));
        }

        /// <summary>Look recentring: after `idle` seconds without look input above 2 m/s the look yaw returns toward the heading at up
        /// to 60 deg/s. Returns the new look yaw (degrees, relative to the bike).</summary>
        public static float Recentre(RideProfile p, float lookYaw, float idle, float v, float dt, bool on)
        {
            if (!on || idle < p.recentreAfter || Mathf.Abs(v) < p.recentreSpeed) return lookYaw;
            return Mathf.MoveTowards(lookYaw, 0f, p.recentreRate * dt);
        }

        /// <summary>Kerb jolt (camera drop, metres) t seconds after the bike climbed a step: a half sine of 2 cm over 0.15 s.</summary>
        public static float Jolt(RideProfile p, float t)
        {
            if (t < 0f || t >= p.joltSeconds) return 0f;
            return -p.joltDepth * Mathf.Sin(Mathf.PI * t / p.joltSeconds);
        }
    }
}
