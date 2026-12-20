// IwRoutePlanner.cs  -  shortest routes on the lane graph for rides (Design/CarRides/BUILD_PROMPT.md 6.2). Plain C#, no Unity objects.
// Dijkstra over the segments (lanes and connectors): the cost of a segment is its length, plus ConnectorPenalty for every connector
// (so a route with fewer turns wins at equal length); only segments the vehicle type fits (TlBox, IwTrafficSim.Fits). From (seg, s) to
// (seg, s), including a goal on the start lane behind the vehicle (the route goes round the block). O(n^2) with n about 100 segments,
// preallocated arrays, no allocation per call. NearestLanePoint snaps a world point (ride data are world points) to a lane.
using UnityEngine;

namespace Iwatsuki
{
    public sealed class IwRoutePlanner
    {
        public const float ConnectorPenalty = 20f;
        readonly IwLaneGraph G;
        readonly float[] dist;
        readonly int[] prev;
        readonly bool[] done;
        readonly int[] scratch;

        public IwRoutePlanner(IwLaneGraph g)
        {
            G = g;
            int n = g.SegCount;
            dist = new float[n]; prev = new int[n]; done = new bool[n]; scratch = new int[IwTrafficSim.MaxRoute];
        }

        bool Fits(IwTrafficSim.VType t, int k) { return IwTrafficSim.Fits(t, G.segs[k].box); }
        float Cost(int k) { var g = G.segs[k]; return g.length + (g.connector ? ConnectorPenalty : 0f); }

        /// <summary>Plans a route from (fromSeg, fromS) to (toSeg, toS) and writes the segments in driving order into `route` (route[0] =
        /// fromSeg, the last = toSeg). Returns the number of segments, 0 when there is no way (or the route is longer than the buffer).
        /// `metres` = driven distance from fromS to toS.</summary>
        public int Plan(IwTrafficSim.VType t, int fromSeg, float fromS, int toSeg, float toS, int[] route, out float metres)
        {
            metres = 0f;
            int n = G.SegCount;
            if (fromSeg < 0 || fromSeg >= n || toSeg < 0 || toSeg >= n || route == null || route.Length < 1) return 0;
            if (fromSeg == toSeg && toS >= fromS - 0.01f) { route[0] = fromSeg; metres = Mathf.Max(0f, toS - fromS); return 1; }
            for (int i = 0; i < n; i++) { dist[i] = float.MaxValue; prev[i] = -1; done[i] = false; }
            // dist[k] = cost to reach the START of segment k; the start segment itself is reached again only by going round
            var g0 = G.segs[fromSeg];
            float rest = Mathf.Max(0f, g0.length - fromS);
            for (int j = 0; j < g0.next.Length; j++)
            {
                int k = g0.next[j];
                if (!Fits(t, k)) continue;
                float c = rest;
                if (c < dist[k]) { dist[k] = c; prev[k] = -2; }          // -2: comes straight from the start segment
            }
            while (true)
            {
                int u = -1; float best = float.MaxValue;
                for (int i = 0; i < n; i++) if (!done[i] && dist[i] < best) { best = dist[i]; u = i; }
                if (u < 0) return 0;
                if (u == toSeg) break;
                done[u] = true;
                var gu = G.segs[u];
                float du = dist[u] + Cost(u);
                for (int j = 0; j < gu.next.Length; j++)
                {
                    int k = gu.next[j];
                    if (done[k] || !Fits(t, k)) continue;
                    if (du < dist[k]) { dist[k] = du; prev[k] = u; }
                }
            }
            // walk back
            int len = 0;
            for (int k = toSeg; k != -2 && k >= 0; k = prev[k])
            {
                if (len >= scratch.Length) return 0;
                scratch[len++] = k;
                if (prev[k] == -2) break;
            }
            if (len + 1 > route.Length) return 0;
            route[0] = fromSeg;
            for (int i = 0; i < len; i++) route[i + 1] = scratch[len - 1 - i];
            // real metres (no connector penalty)
            metres = rest;
            for (int i = 1; i < len; i++) metres += G.segs[route[i]].length;
            metres += toS;
            return len + 1;
        }

        /// <summary>The nearest point on a lane (not a connector) the type fits. kerbSide: prefer lanes that have the point on their
        /// left (the kerb side, left-hand traffic), so a pick-up on the pavement lands on the lane that drives along it. Returns false
        /// when no lane fits.</summary>
        public bool NearestLanePoint(Vector3 p, IwTrafficSim.VType t, bool kerbSide, out int seg, out float s)
        {
            seg = -1; s = 0f;
            float best = float.MaxValue;
            for (int k = 0; k < G.SegCount; k++)
            {
                var g = G.segs[k];
                if (g.connector || !Fits(t, k) || g.ptCount < 2) continue;
                for (int i = 0; i < g.ptCount - 1; i++)
                {
                    int a = g.ptStart + i;
                    Vector3 A = G.pts[a], B = G.pts[a + 1];
                    float dx = B.x - A.x, dz = B.z - A.z;
                    float L2 = dx * dx + dz * dz;
                    float u = L2 > 1e-6f ? Mathf.Clamp01(((p.x - A.x) * dx + (p.z - A.z) * dz) / L2) : 0f;
                    float qx = A.x + dx * u, qz = A.z + dz * u;
                    float ex = p.x - qx, ez = p.z - qz;
                    float d = Mathf.Sqrt(ex * ex + ez * ez);
                    if (kerbSide && L2 > 1e-6f)
                    {
                        float side = (-dz * ex + dx * ez);                     // > 0: the point is on the lane's left
                        if (side < 0f && d > 0.5f) d += 6f;
                    }
                    if (d < best)
                    {
                        best = d; seg = k;
                        s = G.ptS[a] + (G.ptS[a + 1] - G.ptS[a]) * u;
                    }
                }
            }
            if (seg >= 0) s = Mathf.Clamp(s, 0f, G.segs[seg].length);
            return seg >= 0;
        }
    }
}
