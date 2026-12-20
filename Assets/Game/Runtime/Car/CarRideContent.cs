// CarRideContent.cs  -  Assets/Game/Content/rides.json as data (Design/CarRides/BUILD_PROMPT.md 6.5): car lifts with a pick-up, stops,
// beats by route metre (events only, no content) and the seat. Every ride in the file is a placeholder and disabled (story rule).
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [Serializable] public class CarRidePoint { public float x, z; public bool kerb = true; public float dwell; public bool exit; public string id = ""; }
    [Serializable] public class CarRideBeat { public float metres; public string id = ""; }

    [Serializable]
    public class CarRideDef
    {
        public string id = "";
        public bool enabled;
        public string label = "";
        public string type = "KeiTall";
        public string body = "Veh_KeiTall_Ride";
        public string seat = "front_left";
        public CarRidePoint pickup = new CarRidePoint();
        public CarRidePoint[] stops = new CarRidePoint[0];
        public CarRideBeat[] beats = new CarRideBeat[0];
        public bool radio;
        public string note = "";

        public Iwatsuki.IwTrafficSim.VType VType
        {
            get { Iwatsuki.IwTrafficSim.VType t; return Enum.TryParse(type, out t) ? t : Iwatsuki.IwTrafficSim.VType.KeiTall; }
        }
    }

    [Serializable]
    public class CarRideContent
    {
        public int version = 1;
        public bool placeholder = true;
        public List<CarRideDef> rides = new List<CarRideDef>();

        public CarRideDef Ride(string id)
        {
            for (int i = 0; i < rides.Count; i++) if (rides[i].id == id) return rides[i];
            return null;
        }

        public static CarRideContent Load(string json)
        {
            CarRideContent c = null;
            if (!string.IsNullOrEmpty(json)) { try { c = JsonUtility.FromJson<CarRideContent>(json); } catch (Exception e) { Debug.LogWarning("rides.json: " + e.Message); } }
            if (c == null) c = new CarRideContent();
            if (c.rides == null) c.rides = new List<CarRideDef>();
            foreach (var r in c.rides) { if (r.stops == null) r.stops = new CarRidePoint[0]; if (r.beats == null) r.beats = new CarRideBeat[0]; if (r.pickup == null) r.pickup = new CarRidePoint(); }
            return c;
        }
    }
}
