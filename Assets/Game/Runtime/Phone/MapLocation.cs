// MapLocation.cs  -  where the player is on the town map (map app みちしるべ, DECISIONS FR-102). The map shows the town only, but the
// phone also works in the rail scenes, whose coordinates are their own:
//   town scenes       the player's world position is the map position;
//   Iwatsuki station  the scene's origin is the station's pin, +x runs east along the railway, +z is its north side
//                     (RailLayout), 1 : 1, so the dot walks over the platforms of the picture;
//   carriage          a point on the railway line, by the timetable and the speed profile of RideController.Cruise;
//   Higashi-Iwatsuki  not on the map.
// The railway line comes from walkgraph.json ("railway", written by build_map.py from the layout). Pure C#, no scene objects
// (tested by Game.EditorTools.PhoneTests); allocates nothing after the constructor.
using UnityEngine;

namespace Game
{
    public enum MapSpot { Unknown, Town, Station, Away, Train }

    public sealed class MapLocation
    {
        readonly MapTransform map;
        readonly Vector2 station, east, north;      // station pin; unit vectors of the station scene's +x and +z on the map
        readonly float bearing;                     // compass bearing of the line's east direction

        public bool Valid { get; private set; }
        public Vector2 Station { get { return station; } }

        public MapLocation(WalkGraph graph, PlacesFile places)
        {
            if (graph == null || graph.Railway.Length < 2 || places == null) return;
            PlaceDef st = null;
            foreach (var p in places.places) if (p != null && p.id == "station") st = p;
            if (st == null) return;
            map = graph.map; station = st.Pos;
            east = (graph.Railway[graph.Railway.Length - 1] - graph.Railway[0]).normalized;
            north = new Vector2(-east.y, east.x);
            bearing = Mathf.Atan2(east.x, east.y) * Mathf.Rad2Deg;
            Valid = map.Valid && east.sqrMagnitude > 0.5f;
        }

        /// <summary>A point of the Iwatsuki station scene (scene x, z) on the map.</summary>
        public Vector2 FromStationScene(Vector2 p) { return station + east * p.x + north * p.y; }
        /// <summary>A yaw of a rail scene (90 = +x = east along the line) as a compass yaw.</summary>
        public float FromRailYaw(float sceneYaw) { return Mathf.Repeat(sceneYaw + bearing - 90f, 360f); }
        /// <summary>The point of the line so many metres east of Iwatsuki station (negative = west).</summary>
        public Vector2 OnLine(float metresEast) { return station + east * metresEast; }
        public bool OnPicture(Vector2 p) { return p.x >= map.x0 && p.x <= map.x1 && p.y >= map.z0 && p.y <= map.z1; }

        /// <summary>The last point of the line on the picture towards `metresEast`: the map stays there while the train is beyond it.</summary>
        public Vector2 ClampToPicture(float metresEast)
        {
            var p = OnLine(metresEast);
            if (OnPicture(p)) return p;
            Vector2 d = p - station; float t = 1f;
            if (d.x > 0f) t = Mathf.Min(t, (map.x1 - station.x) / d.x); else if (d.x < 0f) t = Mathf.Min(t, (map.x0 - station.x) / d.x);
            if (d.y > 0f) t = Mathf.Min(t, (map.z1 - station.y) / d.y); else if (d.y < 0f) t = Mathf.Min(t, (map.z0 - station.y) / d.y);
            return station + d * Mathf.Clamp01(t);
        }

        /// <summary>Metres run `t` seconds after the departure on a leg of `metres` that takes `total` seconds: Accel, the running speed that
        /// covers the leg in its time (at most VMax), Brake (the integral of RideController.Cruise's v = min(Accel t, top, Brake t_left)).</summary>
        public static float Travelled(float t, float total, float metres)
        {
            if (total <= 0f) return 0f;
            t = Mathf.Clamp(t, 0f, total);
            const float A = RailLayout.Accel, B = RailLayout.Brake, K = 0.5f / A + 0.5f / B;       // total top - K top^2 = metres
            float disc = total * total - 4f * K * metres;
            float top = disc <= 0f ? RailLayout.VMax : Mathf.Clamp((total - Mathf.Sqrt(disc)) / (2f * K), 3f, RailLayout.VMax);
            float v = Mathf.Min(top, A * B * total / (A + B)), ta = v / A, tb = v / B;
            if (t <= ta) return 0.5f * A * t * t;
            float s = 0.5f * v * ta + v * (Mathf.Min(t, total - tb) - ta);
            if (t > total - tb) { float l = total - t; s += 0.5f * v * tb - 0.5f * B * l * l; }
            return s;
        }

        /// <summary>Metres east of Iwatsuki station on a ride. Near Iwatsuki the metres are the real ones of the speed profile (the map
        /// shows about 400 m of the line there); between two other stations they are shared out over the line's kilometres.</summary>
        public static float MetresEast(string from, string to, float t, float total)
        {
            float home = RailNames.Get(RailNames.Iwatsuki).km, a = RailNames.Get(from).km, b = RailNames.Get(to).km;
            float km = Mathf.Abs(b - a) * 1000f;
            float run = Travelled(t, total, km), all = Mathf.Max(1f, Travelled(total, total, km));
            if (from == RailNames.Iwatsuki) return Mathf.Sign(b - a) * Mathf.Min(run, km);
            if (to == RailNames.Iwatsuki) return Mathf.Sign(a - b) * Mathf.Min(all - run, km);
            return (Mathf.Lerp(a, b, run / all) - home) * 1000f;
        }

        /// <summary>Kilometres still to go on a ride.</summary>
        public static float KmLeft(string from, string to, float t, float total)
        {
            float km = RailNames.Km(from, to), all = Mathf.Max(1f, Travelled(total, total, km * 1000f));
            return km * (1f - Travelled(t, total, km * 1000f) / all);
        }
    }
}
