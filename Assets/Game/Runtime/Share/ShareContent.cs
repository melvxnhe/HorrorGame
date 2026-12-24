// ShareContent.cs  -  Assets/Game/Content/share.json (Design/Scooter/BUILD_PROMPT.md 6.2, 6.4; DECISIONS SC-1..): the rental operator
// ("のりば", made up, WORLD.md), the e-scooter ride profile, the share ports, the fleet (ids and start battery), the scooter-only
// no-ride zones, the battery and fare numbers, the rules quiz and the prompt lines. Loaded once (JsonUtility); the defaults below are
// the in-force answers of the build prompt, so a missing file still works.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    /// <summary>A share port: centre of the slot row (x, z), the yaw the docked scooters face, slot count and pitch, start stock.
    /// listOnly = shown in the app (the station port), not in the playable core.</summary>
    [Serializable]
    public class SharePortDef
    {
        public string id = "";
        public string label = "";
        public string @short = "";
        public string lot = "";
        public float x, z, yaw;
        public int slots = 3;
        public float pitch = 0.8f;
        public int stock;
        public bool listOnly;
        public string place = "";       // places.json id the app routes to instead of the port's own point (the station, 03-6)

        public Vector3 Right { get { float r = yaw * Mathf.Deg2Rad; return new Vector3(Mathf.Cos(r), 0f, -Mathf.Sin(r)); } }
        public Vector3 Forward { get { float r = yaw * Mathf.Deg2Rad; return new Vector3(Mathf.Sin(r), 0f, Mathf.Cos(r)); } }
        /// <summary>World x/z of slot i (y = 0; the assembler puts it on the ground).</summary>
        public Vector3 SlotPos(int i) { return new Vector3(x, 0f, z) + Right * ((i - (slots - 1) * 0.5f) * pitch); }
    }

    [Serializable] public class ShareFleetDef { public string id = ""; public float battery = 1f; }
    [Serializable] public class ShareQuizQuestion { public string q = ""; public string[] a = new string[0]; public int correct; }

    [Serializable]
    public class ShareContent
    {
        public string operatorName = "のりば", appLabel = "Noriba", appLetter = "N";
        public float[] accent = { 0.49f, 0.36f, 0.86f };
        public RideProfile profile = EScooterDefault();
        public List<SharePortDef> ports = new List<SharePortDef>();
        public List<ShareFleetDef> fleet = new List<ShareFleetDef>();
        public List<RideZone> zones = new List<RideZone>();
        public float drainPerKm = 0.025f, lowBattery = 0.10f, lowCapSpeed = 1.0f, minRentBattery = 0.05f, chargePerMinute = 0.01f;
        public int fareYen = 200, fareBlockMinutes = 15, capYen = 4000, capHours = 12, reserveMinutes = 30, receiptsKept = 5;
        public float portRadius = 6f, slotRadius = 0.45f, snapRadius = 0.9f, slotYawTolerance = 40f;
        public List<ShareQuizQuestion> quiz = new List<ShareQuizQuestion>();
        public string promptRent = "Rent", promptRide = "Ride", promptInUse = "In use", promptEmpty = "Battery empty",
            promptSignUp = "Sign up in Noriba first", promptUnlockFailed = "Couldn't unlock", promptBusy = "You already have a ride",
            promptInSlot = "In a free slot: end the ride in Noriba", promptStopped = "Temporary stop", promptLowBattery = "Battery low",
            promptMeterRuns = "Temporary stop: the meter keeps running",
            promptStranded = "Battery empty: you can end the ride here, in Noriba",
            promptPavementOn = "Pavement mode", promptPavementOff = "Road mode", promptStopFirst = "Stop to switch modes";

        public Color Accent { get { return accent != null && accent.Length >= 3 ? new Color(accent[0], accent[1], accent[2]) : new Color(0.49f, 0.36f, 0.86f); } }

        static ShareContent loaded;
        public static ShareContent Current { get { if (loaded == null) loaded = Default(); return loaded; } }

        public static ShareContent Load(string json)
        {
            ShareContent c = null;
            try { if (!string.IsNullOrEmpty(json)) c = JsonUtility.FromJson<ShareContent>(json); }
            catch (Exception e) { Debug.LogWarning("ShareContent: share.json ignored: " + e.Message); }
            if (c == null || c.ports == null || c.ports.Count == 0) c = Default();
            if (c.profile == null) c.profile = EScooterDefault();
            loaded = c;
            return c;
        }

        /// <summary>The build prompt's numbers (6.2): seated, throttle, eye 1.45, top 5.56, pavement 1.67, accel 1.4, brake 3.0,
        /// wheelbase 0.95, steer 35 -> 10 deg by 5.56 m/s, step 0.16, kerb climbs drop to 1.0 m/s with a 6 mm jolt.</summary>
        public static RideProfile EScooterDefault()
        {
            return new RideProfile
            {
                id = "escooter", label = "Rental e-scooter", stance = "seated", drive = "throttle", eyeHeight = 1.45f,
                cruiseSpeed = 6.5f, hardSpeed = 6.5f, topSpeed = 5.56f, pavementSpeed = 1.67f, accel = 1.4f, brakeDecel = 3.0f,
                walkBackSpeed = 1.0f, hillUp = 0.35f, hillDown = 0.3f, wheelbase = 0.95f, steerMaxLow = 35f, steerMaxHigh = 10f,
                steerLowSpeed = 1.5f, steerHighSpeed = 5.56f, sideAccel = 3.3f, steerRateFast = 60f, steerFastSpeed = 3f, leanCap = 20f, cameraRollCap = 4f, fovGain = 3f,
                radius = 0.3f, stepOffset = 0.16f, slopeLimit = 20f, probeRadius = 0.22f, probeAhead = 0.85f, probeUp = 0.5f, probeBack = 0.47f,
                joltDepth = 0.006f, joltSeconds = 0.12f, seatBack = 0.2f, kerbSpeed = 1.0f
            };
        }

        public static ShareContent Default()
        {
            var c = new ShareContent();
            c.ports.Add(new SharePortDef { id = "port_a", label = "Coin park, Route 122 west", @short = "A", x = 28.79f, z = 11.06f, yaw = 11.23f, slots = 4, pitch = 0.75f, stock = 3 });
            c.ports.Add(new SharePortDef { id = "port_b", label = "Coin park, Route 122 east", @short = "B", x = 182.39f, z = -49.6f, yaw = 191.23f, slots = 3, stock = 2 });
            c.ports.Add(new SharePortDef { id = "port_c", label = "Coin park, Pref. Road 2", @short = "C", x = 286.12f, z = 19.03f, yaw = 325f, slots = 3, stock = 1 });
            string[] ids = { "0412", "0587", "0233", "0761", "0149", "0905", "0318", "0644" };
            float[] bat = { 0.92f, 0.64f, 0.38f, 0.81f, 0.17f, 0.55f, 0.88f, 0.71f };
            for (int i = 0; i < ids.Length; i++) c.fleet.Add(new ShareFleetDef { id = ids[i], battery = bat[i] });
            return c;
        }

        public SharePortDef Port(string id)
        {
            for (int i = 0; i < ports.Count; i++) if (ports[i].id == id) return ports[i];
            return null;
        }

        public int PortIndex(string id)
        {
            for (int i = 0; i < ports.Count; i++) if (ports[i].id == id) return i;
            return -1;
        }
    }
}
