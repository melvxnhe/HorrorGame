// IwLaneGraph.cs  -  the lane graph of Living Iwatsuki traffic as a Unity asset (Design/TownLife/BUILD_PROMPT.md 7.2).
// Made by IwWorldBuilder.Traffic (editor) from Assets/Iwatsuki/Layout/iwatsuki_lanes.json (Tools/world/traffic/build_lanes.py), with the
// road height of every point sampled from the world chunks. Lanes and connectors are one list of "segments": a lane's `next` are the
// connectors leaving its end, a connector's `next` is the one lane it joins. Points are flat arrays (no per-frame parsing or allocation).
// Left-hand traffic (Japan). Coordinates: x east, y up, z north (m), the world grid.
using System;
using UnityEngine;

namespace Iwatsuki
{
    public enum TlStopKind { Signal = 0, Stop = 1, Yield = 2, Rail = 3 }
    public enum TlPortalKind { Source = 0, Sink = 1, Lot = 2 }
    public enum TlBox { Car = 0, Kei = 1, Bike = 2 }
    public enum TlTurn { Straight = 0, Left = 1, Right = 2, Round = 3 }   // Round: back down the same road (FR-50)

    [Serializable] public struct TlStop { public float s; public TlStopKind kind; public int signal; public int group; }

    [Serializable]
    public class TlSeg
    {
        public string id;
        public bool connector;
        public TlBox box;
        public float speed;            // m/s
        public int priority;           // connectors: higher goes first at an unsignalled node
        public float length;
        public int shared = -1;        // single carriageway shared by both directions (index into IwLaneGraph.sharedIds), -1 none
        public int dir;                // 0 forward (f), 1 backward (b) on its edge; used with `shared`
        public int node = -1;          // connectors: node index
        public TlTurn turn;
        public int ptStart, ptCount;
        public int[] next = new int[0];
        public int[] conflicts = new int[0];   // connectors that cross or merge with this connector at the same node
        public TlStop[] stops = new TlStop[0]; // sorted by s
    }

    [Serializable] public struct TlPortal { public int seg; public TlPortalKind kind; public float s; public string lot; }

    [Serializable] public struct TlPhase { public int group; public int light; public float seconds; }   // light 0 green, 1 amber, 2 all red (group -1)

    [Serializable] public struct TlHead { public string prop; public bool ped; public int group; }

    [Serializable]
    public class TlSignal
    {
        public string junction;
        public int node;
        public float offset;
        public TlPhase[] phases = new TlPhase[0];
        public TlHead[] heads = new TlHead[0];
        public float Cycle { get { float t = 0f; for (int i = 0; i < phases.Length; i++) t += phases[i].seconds; return t; } }
    }

    public class IwLaneGraph : ScriptableObject
    {
        public string source = "Assets/Iwatsuki/Layout/iwatsuki_lanes.json";
        public string closureMode = "full";
        public TlSeg[] segs = new TlSeg[0];
        public Vector3[] pts = new Vector3[0];
        public float[] ptS = new float[0];          // arc length of each point along its segment
        public TlPortal[] portals = new TlPortal[0];
        public TlSignal[] signals = new TlSignal[0];
        public string[] sharedIds = new string[0];
        public Vector2[] nodes = new Vector2[0];

        public int SegCount { get { return segs.Length; } }

        public int IndexOf(string id)
        {
            for (int i = 0; i < segs.Length; i++) if (segs[i].id == id) return i;
            return -1;
        }

        /// <summary>Position and unit direction at arc length s on segment k (clamped to the ends). `hint` is a point index cursor that
        /// speeds up repeated calls with growing s (pass the same int back); any value works.</summary>
        public void Eval(int k, float s, ref int hint, out Vector3 pos, out Vector3 dir)
        {
            var g = segs[k];
            int a = g.ptStart, n = g.ptCount;
            if (s <= 0f) { hint = 0; pos = pts[a]; dir = Dir(a, a + 1); return; }
            if (s >= g.length) { hint = n - 2; pos = pts[a + n - 1]; dir = Dir(a + n - 2, a + n - 1); return; }
            int i = Mathf.Clamp(hint, 0, n - 2);
            if (ptS[a + i] > s) i = 0;
            while (i < n - 2 && ptS[a + i + 1] < s) i++;
            hint = i;
            float s0 = ptS[a + i], s1 = ptS[a + i + 1];
            float t = s1 > s0 ? (s - s0) / (s1 - s0) : 0f;
            pos = Vector3.LerpUnclamped(pts[a + i], pts[a + i + 1], t);
            dir = Dir(a + i, a + i + 1);
        }

        Vector3 Dir(int i, int j)
        {
            var d = pts[j] - pts[i]; d.y = 0f;
            float m = d.magnitude;
            return m > 1e-5f ? d / m : Vector3.forward;
        }
    }
}
