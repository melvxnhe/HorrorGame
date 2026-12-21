// RideParking.cs  -  where the bike may stand (Design/Bike/PLAN.md "A parking spot is valid when", BUILD_PROMPT 6.7, DECISIONS BK-7).
// Valid: ground slope under 8 deg between the wheel contact points, the 0.9 x 2.0 m footprint free of solid colliders (the player and
// the bike itself excepted), outside every traffic lane of the lane graph (a parked bike on a lane would be a stopped leader forever),
// outside every NoRideZone (NoRide and NoPark) and every indoor zone. When the spot under the bike is not valid, the nearest valid spot
// within 3 m (rings of 0.5 m, 12 bearings) is used. Runs only when the player gets off (a few dozen probes), never per frame.
// The top of a low wall, a planter or a parked scooter is not ground: Ground can ignore everything more than maxUp above the point, and
// a spot more than MaxRise above the start is refused (findings 04-1, 04-3).
using UnityEngine;

namespace Game
{
    public static class RideParking
    {
        public const float MaxSlopeDeg = 8f, SearchRadius = 3f, RingStep = 0.5f;
        /// <summary>A spot may lie this much above the start (m): 8 deg of slope over the search radius is 0.42.</summary>
        public const float MaxRise = 0.45f;
        public const int Bearings = 12;
        public static readonly Vector3 FootprintHalf = new Vector3(0.45f, 0.5f, 1.0f);    // 0.9 x 2.0 m, from 0.15 m to 1.15 m above the ground

        static readonly Collider[] overlap = new Collider[16];
        static readonly RaycastHit[] hits = new RaycastHit[8];

        /// <summary>Why the spot is not valid ("slope", "blocked", "lane", "zone", "no ground"), or null when it is.</summary>
        public static string Check(Vector3 origin, float yaw, Transform ignoreA, Transform ignoreB)
        {
            var rot = Quaternion.Euler(0f, yaw, 0f);
            Vector3 fwd = rot * Vector3.forward;
            float yF, yR;
            if (!Ground(origin + fwd * 0.54f, ignoreA, ignoreB, out yF) || !Ground(origin - fwd * 0.54f, ignoreA, ignoreB, out yR)) return "no ground";
            if (Mathf.Max(yF, yR) > origin.y + MaxRise) return "blocked";                       // on top of a wall or a planter (04-3)
            float slope = Mathf.Atan2(Mathf.Abs(yF - yR), 1.08f) * Mathf.Rad2Deg;
            if (slope >= MaxSlopeDeg) return "slope";
            if (Iwatsuki.IwIndoorZone.Inside(origin + Vector3.up * 0.5f) || NoRideZone.At(origin, RideZoneKind.NoPark) != null) return "zone";
            if (OnLane(origin)) return "lane";
            float y = Mathf.Max(yF, yR);
            Vector3 c = new Vector3(origin.x, y + 0.15f + FootprintHalf.y, origin.z);
            int n = Physics.OverlapBoxNonAlloc(c, FootprintHalf, overlap, rot, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var col = overlap[i];
                if (col == null || Ignored(col.transform, ignoreA, ignoreB) || col is CharacterController) continue;
                return "blocked";
            }
            return null;
        }

        /// <summary>The spot itself when valid, else the nearest valid spot within 3 m (same yaw). False when there is none.</summary>
        public static bool Find(ref Vector3 origin, float yaw, Transform ignoreA, Transform ignoreB)
        {
            if (Check(origin, yaw, ignoreA, ignoreB) == null) { origin = Grounded(origin, ignoreA, ignoreB); return true; }
            for (float r = RingStep; r <= SearchRadius + 1e-3f; r += RingStep)
                for (int k = 0; k < Bearings; k++)
                {
                    float a = (yaw + 90f + k * (360f / Bearings)) * Mathf.Deg2Rad;     // start on the right (the kerb side in left-hand traffic)
                    Vector3 p = origin + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * r;
                    if (!Clear(origin, p, ignoreA, ignoreB)) continue;                  // never through a wall or a fence (review R1 #5)
                    if (Check(p, yaw, ignoreA, ignoreB) == null) { origin = Grounded(p, ignoreA, ignoreB); return true; }
                }
            return false;
        }

        /// <summary>True when the point is within a lane's half width (+ the bike's half width) of a lane centre line.</summary>
        public static bool OnLane(Vector3 p)
        {
            var sys = Iwatsuki.IwTrafficSystem.Current;
            var g = sys != null ? sys.graph : null;
            if (g == null || g.segs == null || g.pts == null) return false;
            Vector2 q = new Vector2(p.x, p.z);
            for (int k = 0; k < g.segs.Length; k++)
            {
                var s = g.segs[k];
                if (s == null || s.ptCount < 2) continue;
                float half = s.box == Iwatsuki.TlBox.Car ? 1.6f : s.box == Iwatsuki.TlBox.Kei ? 1.4f : 1.0f;
                for (int i = s.ptStart; i < s.ptStart + s.ptCount - 1 && i + 1 < g.pts.Length; i++)
                {
                    Vector2 a = new Vector2(g.pts[i].x, g.pts[i].z), b = new Vector2(g.pts[i + 1].x, g.pts[i + 1].z);
                    Vector2 ab = b - a; float l = ab.sqrMagnitude;
                    float t = l < 1e-8f ? 0f : Mathf.Clamp01(Vector2.Dot(q - a, ab) / l);
                    if ((a + ab * t - q).sqrMagnitude < half * half && Mathf.Abs(p.y - g.pts[i].y) < 3f) return true;
                }
            }
            return false;
        }

        /// <summary>Ground height under p: the first solid top below p + 1.5 m that is no more than maxUp above p. False = none within 2.5 m.</summary>
        public static bool Ground(Vector3 p, Transform ignoreA, Transform ignoreB, out float y, float maxUp = 1.5f)
        {
            int n = Physics.RaycastNonAlloc(p + Vector3.up * 1.5f, Vector3.down, hits, 4f, ~0, QueryTriggerInteraction.Ignore);
            float best = float.MaxValue; y = p.y;
            for (int i = 0; i < n; i++)
            {
                var c = hits[i].collider;
                if (c == null || c is CharacterController || Ignored(c.transform, ignoreA, ignoreB) || hits[i].point.y > p.y + maxUp) continue;
                if (hits[i].distance < best) { best = hits[i].distance; y = hits[i].point.y; }
            }
            return best < float.MaxValue;
        }

        static Vector3 Grounded(Vector3 p, Transform a, Transform b) { float y; if (Ground(p, a, b, out y)) p.y = y; return p; }

        /// <summary>True when nothing solid stands between a and b at 0.5 m above the ground (the player and the bike ignored).</summary>
        public static bool Clear(Vector3 a, Vector3 b, Transform ignoreA, Transform ignoreB)
        {
            Vector3 from = a + Vector3.up * 0.5f, d = (b + Vector3.up * 0.5f) - from;
            float len = d.magnitude;
            if (len < 1e-3f) return true;
            int n = Physics.RaycastNonAlloc(from, d / len, hits, len, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++) if (!Ignored(hits[i].transform, ignoreA, ignoreB)) return false;
            return true;
        }

        static bool Ignored(Transform t, Transform a, Transform b)
        {
            return (a != null && (t == a || t.IsChildOf(a))) || (b != null && (t == b || t.IsChildOf(b)));
        }
    }
}
