// WalkGraph.cs  -  walking routes of the map app みちしるべ (PLAN C3, RP R4): the graph of Assets/Game/Content/walkgraph.json
// (written by Tools/game/map/build_map.py from the world layout: sidewalk lines x1.0, road edges and lanes without a sidewalk
// x1.5, zebras x1.0, junction crossings x1.5), A* with a Euclidean heuristic, both ends snapped to the nearest edge.
// Pure C#, no UnityEngine objects: tested by Game.EditorTools.PhoneTests; the same algorithm in Python is build_map.astar.
// A route search allocates nothing after the first call (buffers kept); it runs only when the route changes.
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public sealed class WalkGraph
    {
        public struct Snap { public int edge; public float t; public Vector2 point; public float distance; }

        public readonly MapTransform map;
        /// <summary>The railway line of the picture, west to east (MapLocation).</summary>
        public Vector2[] Railway { get; private set; }
        readonly Vector2[] pos;
        readonly int[] ea, eb;
        readonly float[] elen, ecost;
        readonly string[] ekind, eroad;
        readonly List<int>[] adj;           // edge indices per node
        readonly Dictionary<string, RoadInfo> roads = new Dictionary<string, RoadInfo>();

        // A* buffers (node count + 2 virtual nodes: start S = n, target T = n + 1)
        readonly float[] g;
        readonly int[] prev, prevEdge;
        readonly bool[] closed;
        readonly List<int> heap = new List<int>(64);
        readonly List<int> pathNodes = new List<int>(64);

        public int NodeCount { get { return pos.Length; } }
        public int EdgeCount { get { return ea.Length; } }
        public Vector2 Node(int i) { return pos[i]; }
        public string EdgeKind(int e) { return ekind[e]; }
        public string EdgeRoad(int e) { return eroad[e]; }
        public RoadInfo Road(string id) { RoadInfo r; return id != null && roads.TryGetValue(id, out r) ? r : null; }

        public WalkGraph(WalkGraphFile f)
        {
            f = f ?? new WalkGraphFile();
            map = MapTransform.From(f.map ?? new MapInfo());
            int n = f.nodes.Length, m = f.edges.Length;
            pos = new Vector2[n];
            for (int i = 0; i < n; i++) pos[i] = new Vector2(f.nodes[i].x, f.nodes[i].z);
            ea = new int[m]; eb = new int[m]; elen = new float[m]; ecost = new float[m]; ekind = new string[m]; eroad = new string[m];
            adj = new List<int>[n];
            for (int i = 0; i < n; i++) adj[i] = new List<int>(4);
            for (int e = 0; e < m; e++)
            {
                var E = f.edges[e];
                ea[e] = E.a; eb[e] = E.b; ecost[e] = E.cost > 0f ? E.cost : 1f; ekind[e] = E.kind; eroad[e] = E.road;
                elen[e] = (E.a >= 0 && E.a < n && E.b >= 0 && E.b < n) ? Vector2.Distance(pos[E.a], pos[E.b]) : 0f;
                if (E.a >= 0 && E.a < n && E.b >= 0 && E.b < n) { adj[E.a].Add(e); adj[E.b].Add(e); }
            }
            Railway = new Vector2[f.railway != null ? f.railway.Length : 0];
            for (int i = 0; i < Railway.Length; i++) Railway[i] = new Vector2(f.railway[i].x, f.railway[i].z);
            if (f.roads != null) foreach (var r in f.roads) if (r != null && !string.IsNullOrEmpty(r.id)) roads[r.id] = r;
            g = new float[n + 2]; prev = new int[n + 2]; prevEdge = new int[n + 2]; closed = new bool[n + 2];
        }

        /// <summary>Nearest point on any edge (RP R4: the player and the destination are snapped to the nearest edge).</summary>
        public Snap SnapTo(Vector2 p)
        {
            var best = new Snap { edge = -1, distance = float.MaxValue };
            for (int e = 0; e < ea.Length; e++)
            {
                Vector2 a = pos[ea[e]], b = pos[eb[e]], ab = b - a;
                float L2 = ab.sqrMagnitude;
                float t = L2 > 1e-8f ? Mathf.Clamp01(Vector2.Dot(p - a, ab) / L2) : 0f;
                var q = a + ab * t;
                float d = (p - q).magnitude;
                if (d < best.distance) best = new Snap { edge = e, t = t, point = q, distance = d };
            }
            return best;
        }

        /// <summary>A* from `from` to `to` (world x, z). Fills `path` with the polyline (snapped start ... snapped end) and returns the
        /// walked length in metres, or -1 when there is no route. `kinds` (optional) gets the edge kind of each path segment.</summary>
        public float FindRoute(Vector2 from, Vector2 to, List<Vector2> path, List<string> kinds = null)
        {
            path.Clear(); if (kinds != null) kinds.Clear();
            int n = pos.Length;
            if (n == 0 || ea.Length == 0) return -1f;
            var s = SnapTo(from); var t = SnapTo(to);
            int S = n, T = n + 1;
            for (int i = 0; i < n + 2; i++) { g[i] = float.MaxValue; prev[i] = -1; prevEdge[i] = -1; closed[i] = false; }
            heap.Clear();
            g[S] = 0f; Push(S, t.point);
            while (heap.Count > 0)
            {
                int v = Pop(t.point);
                if (closed[v]) continue;
                closed[v] = true;
                if (v == T) break;
                if (v == S)
                {
                    int e = s.edge;
                    Relax(S, ea[e], elen[e] * s.t * ecost[e], e, t.point);
                    Relax(S, eb[e], elen[e] * (1f - s.t) * ecost[e], e, t.point);
                    if (s.edge == t.edge) Relax(S, T, elen[e] * Mathf.Abs(s.t - t.t) * ecost[e], e, t.point);
                    continue;
                }
                var list = adj[v];
                for (int k = 0; k < list.Count; k++)
                {
                    int e = list[k]; int w = ea[e] == v ? eb[e] : ea[e];
                    Relax(v, w, elen[e] * ecost[e], e, t.point);
                }
                if (v == ea[t.edge]) Relax(v, T, elen[t.edge] * t.t * ecost[t.edge], t.edge, t.point);
                if (v == eb[t.edge]) Relax(v, T, elen[t.edge] * (1f - t.t) * ecost[t.edge], t.edge, t.point);
            }
            if (prev[T] < 0) return -1f;
            pathNodes.Clear();
            for (int v = T; v >= 0; v = prev[v]) { pathNodes.Add(v); if (v == S) break; }
            float length = 0f;
            for (int i = pathNodes.Count - 1; i >= 0; i--)
            {
                int v = pathNodes[i];
                var p = v == S ? s.point : v == T ? t.point : pos[v];
                if (path.Count > 0)
                {
                    if ((p - path[path.Count - 1]).sqrMagnitude < 1e-6f) continue;
                    length += Vector2.Distance(path[path.Count - 1], p);
                    if (kinds != null) kinds.Add(ekind[prevEdge[v]]);
                }
                path.Add(p);
            }
            return length;
        }

        void Relax(int v, int w, float c, int edge, Vector2 target)
        {
            if (closed[w]) return;
            float ng = g[v] + c;
            if (ng < g[w] - 1e-6f) { g[w] = ng; prev[w] = v; prevEdge[w] = edge; Push(w, target); }
        }

        Vector2 P(int v, Vector2 target) { return v < pos.Length ? pos[v] : v == pos.Length + 1 ? target : Vector2.zero; }
        float F(int v, Vector2 target) { return g[v] + (v == pos.Length ? 0f : Vector2.Distance(P(v, target), target)); }

        // binary heap on f = g + Euclidean distance (lazy deletion: a node may be pushed again with a better g)
        void Push(int v, Vector2 target)
        {
            heap.Add(v);
            int i = heap.Count - 1; float fv = F(v, target);
            while (i > 0)
            {
                int pi = (i - 1) / 2;
                if (F(heap[pi], target) <= fv) break;
                heap[i] = heap[pi]; i = pi;
            }
            heap[i] = v;
        }

        int Pop(Vector2 target)
        {
            int top = heap[0];
            int last = heap[heap.Count - 1];
            heap.RemoveAt(heap.Count - 1);
            if (heap.Count > 0)
            {
                int i = 0; float fl = F(last, target);
                while (true)
                {
                    int l = 2 * i + 1, r = l + 1, m = i; float fm = fl;
                    if (l < heap.Count && F(heap[l], target) < fm) { m = l; fm = F(heap[l], target); }
                    if (r < heap.Count && F(heap[r], target) < fm) { m = r; }
                    if (m == i) break;
                    heap[i] = heap[m]; i = m;
                }
                heap[i] = last;
            }
            return top;
        }
    }

    /// <summary>Turn-by-turn reading of a route polyline (RP R4): remaining metres from the player's projection onto the route,
    /// walking minutes at 80 m per minute (the Japanese 1-minute walk = 80 m), the next turn in English, the distance off the route.</summary>
    public static class RouteGuide
    {
        public const float MetresPerMinute = 80f;

        /// <summary>Projects p on the polyline; returns the distance from p to it and sets the arc position (metres from the start).</summary>
        public static float Project(List<Vector2> path, Vector2 p, out float along, out int segment)
        {
            along = 0f; segment = 0;
            float best = float.MaxValue, acc = 0f;
            for (int i = 0; i + 1 < path.Count; i++)
            {
                Vector2 a = path[i], b = path[i + 1], ab = b - a;
                float L = ab.magnitude;
                float t = L > 1e-5f ? Mathf.Clamp01(Vector2.Dot(p - a, ab) / (L * L)) : 0f;
                float d = (p - (a + ab * t)).magnitude;
                if (d < best) { best = d; along = acc + L * t; segment = i; }
                acc += L;
            }
            return path.Count > 0 ? (path.Count == 1 ? (p - path[0]).magnitude : best) : float.MaxValue;
        }

        public static float Length(List<Vector2> path)
        {
            float L = 0f; for (int i = 0; i + 1 < path.Count; i++) L += Vector2.Distance(path[i], path[i + 1]); return L;
        }

        public static int WalkMinutes(float metres) { return Mathf.Max(1, Mathf.CeilToInt(metres / MetresPerMinute)); }

        /// <summary>"240 m · 3 min walk" (RP R4; English per C-52).</summary>
        public static string RemainingText(float metres)
        {
            int m = Mathf.Max(0, Mathf.RoundToInt(metres / 10f) * 10);
            return m + " m · " + WalkMinutes(metres) + " min walk";
        }

        /// <summary>Next instruction after the player's position: a turn sharper than 35 degrees, a crossing, or the arrival.</summary>
        public static string NextTurn(List<Vector2> path, List<string> kinds, float along, string destination)
        {
            if (path.Count < 2) return "";
            float acc = 0f;
            for (int i = 0; i + 1 < path.Count; i++)
            {
                float L = Vector2.Distance(path[i], path[i + 1]);
                float end = acc + L;
                if (end > along + 0.5f)
                {
                    float dist = end - along;
                    // crossing on the next segment
                    if (kinds != null && i + 1 < kinds.Count && (kinds[i + 1] == "zebra" || kinds[i + 1] == "crossing"))
                        return "In " + Metres(dist) + ", cross the road" + (kinds[i + 1] == "zebra" ? " at the crossing" : "");
                    if (kinds != null && i < kinds.Count && (kinds[i] == "zebra" || kinds[i] == "crossing") && dist < L)
                        return "Cross the road now";
                    if (i + 2 < path.Count)
                    {
                        Vector2 d1 = (path[i + 1] - path[i]).normalized, d2 = (path[i + 2] - path[i + 1]).normalized;
                        float ang = Vector2.SignedAngle(d1, d2);        // + = left (counter-clockwise in x/z with z north)
                        if (Mathf.Abs(ang) > 35f) return "In " + Metres(dist) + ", turn " + (ang > 0f ? "left" : "right");
                    }
                    else return Metres(dist) + " to " + (string.IsNullOrEmpty(destination) ? "the destination" : destination);
                }
                acc = end;
            }
            return "You have arrived";
        }

        static string Metres(float m) { return Mathf.Max(5, Mathf.RoundToInt(m / 5f) * 5) + " m"; }
    }
}
