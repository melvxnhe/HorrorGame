// CarMath.cs  -  the pure maths of a seated passenger (Design/CarRides/BUILD_PROMPT.md 6.5), kept apart so the edit-mode tests can
// check it without a scene: the look cone of a seat, the seated FOV, how much of the car's pitch the camera takes, and the order of the
// places a player is put down after getting out.
using UnityEngine;

namespace Game
{
    public static class CarMath
    {
        /// <summary>§8.1: seated FOV 55.4 deg at the default walking FOV 60.</summary>
        public const float SeatedFov = 55.4f, DefaultFov = 60f;
        /// <summary>Share of the car body's pitch the camera takes (40 %), capped at 1.5 deg (Design/CarRides 6.5).</summary>
        public const float PitchShare = 0.4f, PitchCap = 1.5f;
        public const float SeatedEye = 0.0f;   // the seat anchor is the eye point itself

        /// <summary>Seated FOV for the player's walking FOV setting (55-80): 55.4 scaled by setting / 60.</summary>
        public static float Fov(float settingFov) { return SeatedFov * Mathf.Clamp(settingFov, 30f, 120f) / DefaultFov; }

        /// <summary>The camera's share of the car's pitch (deg): 40 % capped 1.5 deg; head bob Off = 0, Reduced = half (bobScale 1 / 0.5 / 0).</summary>
        public static float CarPitch(float bodyPitch, float bobScale)
        {
            float p = Mathf.Clamp(bodyPitch * PitchShare, -PitchCap, PitchCap);
            return p * Mathf.Clamp01(bobScale);
        }

        /// <summary>Clamps a look (yaw relative to the seat's rest direction, pitch with + = down) to the seat's cone.</summary>
        public static void ClampLook(ref float yaw, ref float pitch, float yawLimit, float pitchUp, float pitchDown)
        {
            yaw = Mathf.Clamp(yaw, -yawLimit, yawLimit);
            pitch = Mathf.Clamp(pitch, -pitchUp, pitchDown);
        }

        /// <summary>Exit candidates in vehicle space (x right, z forward), best first: the seat's own door side, then behind the car,
        /// then the far side (Design/CarRides 6.5).</summary>
        public static int ExitCandidates(Vector3 seatExit, float carLength, Vector3[] into)
        {
            into[0] = seatExit;
            into[1] = new Vector3(seatExit.x * 0.6f, 0f, -carLength * 0.5f - 0.9f);
            into[2] = new Vector3(-seatExit.x, 0f, seatExit.z);
            into[3] = new Vector3(seatExit.x, 0f, carLength * 0.5f + 0.9f);
            return 4;
        }
    }
}
