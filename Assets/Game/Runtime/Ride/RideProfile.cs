// RideProfile.cs  -  one ride profile (a row of Assets/Game/Content/bike.json, Design/Bike/PLAN.md "Riding model") and the bike
// content file: profiles, parking spots, no-ride zones, prompt texts. The scooter plan's fields (stance, throttle, hard top speed,
// pavement mode, step offset, joint jolt) are here so the rental-scooter thread can add a row without new code.
// Loaded once (JsonUtility); the defaults below are the mamachari, so a missing file still rides.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [Serializable]
    public class RideProfile
    {
        public string id = "mamachari";
        public string label = "City bike";
        public string stance = "seated";        // seated | standing (kickscooter: eye 1.75)
        public string drive = "pedal";          // pedal | throttle (throttle: no pedal-hard, no crank)
        public float eyeHeight = 1.52f;         // walk 1.60; the rider sits a little lower
        public float cruiseSpeed = 4.5f;        // m/s, NILIM mamachari cruise ~16 km/h
        public float hardSpeed = 5.8f;          // m/s, pedal hard (~21 km/h)
        public float topSpeed;                  // m/s, hard cap (0 = none); rental scooters 5.56 / 8.33
        public float pavementSpeed;             // m/s, pavement mode cap (0 = no pavement mode); scooters 1.67
        public float accel = 1.2f;              // a0, m/s^2
        public float assistAccel;               // e-assist a0 (0 = none; e-assist row 2.0)
        public float assistUntil = 3f;          // m/s
        public float brakeDecel = 3.5f;         // m/s^2
        public float walkBackSpeed = 1.0f;      // m/s
        public float hillUp = 0.6f, hillDown = 0.3f;
        public float wheelbase = 1.08f;         // m (Veh_Bicycle)
        public float steerMaxLow = 35f, steerMaxHigh = 10f, steerLowSpeed = 1.5f, steerHighSpeed = 5.8f;
        public float steerRateOut = 120f, steerRateBack = 180f;
        // calm bends at speed (04-11, FR-31): 0 / the same rate as steerRateOut = the sharper steering of BK-1
        public float sideAccel = 3.3f;          // m/s^2, sideways force limit of full steer (0 = none); a real rider stays at 0.2-0.35 g
        public float steerRateFast = 60f, steerFastSpeed = 3f;   // deg/s: how quickly the bar turns out at steerFastSpeed (m/s) and above
        public float leanCap = 25f, leanTau = 0.25f;
        public float cameraRollShare = 0.3f, cameraRollCap = 5f;
        public float fovGain = 4f;
        public float recentreAfter = 1.5f, recentreSpeed = 2f, recentreRate = 60f;
        public float lookYawLimit = 110f, pitchUp = 60f, pitchDown = 70f;
        public float radius = 0.32f, stepOffset = 0.17f, slopeLimit = 22f;
        public float probeRadius = 0.25f, probeAhead = 0.95f, probeUp = 0.5f;
        public float probeBack = 0.73f;         // m behind the rider's feet: the end of the rear wheel (rolling back stops there, 04-6)
        public float joltDepth = 0.02f, joltSeconds = 0.15f;
        public float mountSeconds = 0.5f, dismountMaxSpeed = 1.5f;
        public float pushSpeed = 1.2f;          // walking the bike (flat tyre, push mode)
        public float flatMaxSpeed = 1.5f;       // riding on a flat tyre (BUILD_PROMPT 9.2)
        public float pushSide = 0.55f, pushAhead = 0.35f;   // push mode: the bike rolls at the player's right, a little ahead
        public float seatBack = 0.15f;          // m: the rider's feet sit this far behind the bike's origin (between the wheels)
        public float kerbSpeed;                 // m/s: climbing a kerb drops the speed to this (0 = no drop; small-wheeled scooters 1.0)

        public bool Throttle { get { return drive == "throttle"; } }
    }

    [Serializable] public class RideSpot { public string id; public float x, z, yaw; public string label; }
    /// <summary>A zone row: kind "noride" or "nopark"; a box (x, z centre, yaw, sizeX, sizeZ) or a polygon (outline = x0, z0, x1, z1, ...).</summary>
    [Serializable] public class RideZone { public string id; public string kind = "noride"; public float x, z, yaw, sizeX = 1f, sizeZ = 1f, height = 8f; public float[] outline; public string reason = ""; public bool motorOnly; }

    [Serializable]
    public class BikeContent
    {
        public string defaultProfile = "mamachari";
        public List<RideProfile> profiles = new List<RideProfile>();
        public List<RideSpot> spots = new List<RideSpot>();
        public List<RideZone> zones = new List<RideZone>();
        public string promptRide = "Ride", promptGetOff = "Get off", promptSlowDown = "Slow down to get off", promptNoRoom = "No room to get off";
        public string promptLock = "Lock", promptUnlock = "Unlock", promptLocked = "Locked", promptFlat = "Flat tyre: push",
            promptChainOff = "Chain is off: push", promptCantPark = "Can't park here", promptNoRide = "No riding here",
            promptPush = "Push", promptLetGo = "Let go", promptNoRoomOn = "No room to get on", promptPhoneUp = "Put the phone away first",
            promptBackOut = "Back out";

        /// <summary>The line for a refused mount (BikeRider.CanMount's reason word), for the bike and the rental scooter (01-5).</summary>
        public string MountLine(string why)
        {
            switch (why)
            {
                case "zone": return promptNoRide;
                case "phone": return promptPhoneUp;
                default: return promptNoRoomOn;      // no room at the saddle, or no room to stand up from a crouch
            }
        }

        static BikeContent loaded;
        public static BikeContent Current { get { if (loaded == null) loaded = Default(); return loaded; } }

        public static BikeContent Load(string json)
        {
            BikeContent c = null;
            try { if (!string.IsNullOrEmpty(json)) c = JsonUtility.FromJson<BikeContent>(json); }
            catch (Exception e) { Debug.LogWarning("BikeContent: bike.json ignored: " + e.Message); }
            if (c == null || c.profiles == null || c.profiles.Count == 0) c = Default();
            loaded = c;
            return c;
        }

        public static BikeContent Default()
        {
            var c = new BikeContent();
            c.profiles.Add(new RideProfile());
            return c;
        }

        public RideProfile Profile(string id)
        {
            for (int i = 0; i < profiles.Count; i++) if (profiles[i].id == id) return profiles[i];
            for (int i = 0; i < profiles.Count; i++) if (profiles[i].id == defaultProfile) return profiles[i];
            return profiles.Count > 0 ? profiles[0] : new RideProfile();
        }

        public RideSpot Spot(string id)
        {
            for (int i = 0; i < spots.Count; i++) if (spots[i].id == id) return spots[i];
            return null;
        }
    }
}
