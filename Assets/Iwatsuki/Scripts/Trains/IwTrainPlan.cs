// IwTrainPlan.cs  -  the train timetable and the level-crossing plan of Living Iwatsuki M4 (Design/TownLife/BUILD_PROMPT.md 8.2, 8.3),
// plain C# (no Unity objects), so tests can run it without a scene. Allocation-free after Build.
//
// Time: seconds of the day (0..86400) of the town clock; trains of the day before and after are added as copies so midnight is seamless.
// Motion is a speed profile over distance, not physics (BUILD_PROMPT 8.2): every train stops at Iwatsuki station (platform centre at
// sPlatform on the world line). d = signed distance of the train's centre from the platform centre along its direction of travel:
//   before arriving   d = -brake(tA - t)    service braking Brake m/s^2 from VMax
//   dwelling          d = 0                 tA..tD (dwell from the timetable file)
//   after leaving     d = +accel(t - tD)    Accel m/s^2 (2.2 km/h/s) up to VMax
// s on the world line = sPlatform + sign * d (sign +1 eastbound, -1 westbound).
// Crossing (national standard numbers, PLAN "Real-world facts"): the bell and lamps start BellLead s before the front reaches the
// crossing; the arms start down LowerStart s after the bell and are down LowerEnd s after it (eased); when the rear has cleared, the
// bell stops and the arms rise over RiseTime s. If the next train's bell would start before the arms are up again, they stay down.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    public class IwTrainPlan
    {
        public const float VMax = 16.7f, Accel = 0.611f, Brake = 0.97f, Emergency = 1.4f;
        public const float BellLead = 35f, LowerStart = 6f, LowerEnd = 15f, RiseTime = 6f, IslandHalf = 4.2f, ExistMargin = 150f;
        public const float CarLength = 20f;
        public const int MaxForced = 4;

        public struct Train
        {
            public int dir;               // 0 east (+s), 1 west (-s)
            public int consist;           // 0 = 6-car (A), 1 = 5-car (B)
            public float tA, tD;          // arrival at / departure from the platform (s of day, may be < 0 or > 86400 for copies)
            public float length;
            public float tEnter, tExit;   // any part of the train within the world line +- ExistMargin
            public float tBell, tHit, tClear;
            public int source;            // index into the day's list (copies share it); -1 forced
            public bool empty;            // forced trains: the story asked for an empty one
        }

        public struct Closure { public float start, end; }

        public float sPlatform, sCrossing, lineLength, dwell = 30f;
        public Train[] trains = new Train[0];          // sorted by tEnter
        public Closure[] closures = new Closure[0];    // merged bell windows, sorted
        int[] byBell = new int[0];                     // train indices sorted by tBell
        readonly List<Train> forced = new List<Train>();

        // ------------------------------------------------------------------------------------------------ profile
        static float AccelDist(float tau) { float ta = VMax / Accel; return tau <= ta ? 0.5f * Accel * tau * tau : 0.5f * VMax * ta + VMax * (tau - ta); }
        static float BrakeDist(float tau) { float tb = VMax / Brake; return tau <= tb ? 0.5f * Brake * tau * tau : 0.5f * VMax * tb + VMax * (tau - tb); }
        static float AccelTime(float d) { float da = VMax * VMax / (2f * Accel); return d <= da ? Mathf.Sqrt(2f * d / Accel) : VMax / Accel + (d - da) / VMax; }
        static float BrakeTime(float d) { float db = VMax * VMax / (2f * Brake); return d <= db ? Mathf.Sqrt(2f * d / Brake) : VMax / Brake + (d - db) / VMax; }

        /// <summary>Signed distance of the centre from the platform along the direction of travel, and the speed (>= 0), at time t.</summary>
        public static float D(ref Train tr, float t, out float v, out float a)
        {
            if (t < tr.tA)
            {
                float tau = tr.tA - t, tb = VMax / Brake;
                v = tau <= tb ? Brake * tau : VMax; a = tau <= tb ? -Brake : 0f;
                return -BrakeDist(tau);
            }
            if (t <= tr.tD) { v = 0f; a = 0f; return 0f; }
            float s = t - tr.tD, ta = VMax / Accel;
            v = s <= ta ? Accel * s : VMax; a = s <= ta ? Accel : 0f;
            return AccelDist(s);
        }

        /// <summary>The time at which the centre is at signed distance d (inverse of D; d = 0 gives the arrival).</summary>
        public static float TimeAt(ref Train tr, float d)
        {
            if (d > 0f) return tr.tD + AccelTime(d);
            if (d < 0f) return tr.tA - BrakeTime(-d);
            return tr.tA;
        }

        public float Sign(int dir) { return dir == 0 ? 1f : -1f; }
        /// <summary>World-line s of a point at signed distance x (along travel, from the platform centre).</summary>
        public float S(int dir, float x) { return sPlatform + Sign(dir) * x; }

        void Fill(ref Train tr)
        {
            float x = Sign(tr.dir) * (sCrossing - sPlatform);      // crossing along travel from the platform
            float half = tr.length * 0.5f;
            tr.tHit = TimeAt(ref tr, x - IslandHalf - half);
            tr.tClear = TimeAt(ref tr, x + IslandHalf + half);
            tr.tBell = tr.tHit - BellLead;
            float lo = tr.dir == 0 ? -ExistMargin - sPlatform : sPlatform - lineLength - ExistMargin;
            float hi = tr.dir == 0 ? lineLength + ExistMargin - sPlatform : sPlatform + ExistMargin;
            tr.tEnter = TimeAt(ref tr, lo - half);
            tr.tExit = TimeAt(ref tr, hi + half);
        }

        /// <summary>Signed distance (along travel) at which the train has left the world line + ExistMargin.</summary>
        public float ExitD(ref Train tr)
        {
            return (tr.dir == 0 ? lineLength + ExistMargin - sPlatform : sPlatform + ExistMargin) + tr.length * 0.5f;
        }

        // ------------------------------------------------------------------------------------------------ build
        /// <summary>day: (dir, consist, event minute of day) per train; event = departure (east) or arrival (west) at the platform.</summary>
        public void Build(IList<Vector3> day)
        {
            var list = new List<Train>(day.Count * 3 + MaxForced);
            for (int copy = -1; copy <= 1; copy++)
                for (int i = 0; i < day.Count; i++)
                {
                    var e = day[i];
                    var tr = new Train { dir = (int)e.x, consist = (int)e.y, source = i, length = CarLength * ((int)e.y == 1 ? 5 : 6) };
                    float ev = e.z * 60f + copy * 86400f;
                    if (tr.dir == 0) { tr.tD = ev; tr.tA = ev - dwell; } else { tr.tA = ev; tr.tD = ev + dwell; }
                    Fill(ref tr);
                    list.Add(tr);
                }
            list.AddRange(forced);
            list.Sort((p, q) => p.tEnter.CompareTo(q.tEnter));
            trains = list.ToArray();
            byBell = new int[trains.Length];
            for (int i = 0; i < byBell.Length; i++) byBell[i] = i;
            Array.Sort(byBell, (p, q) => trains[p].tBell.CompareTo(trains[q].tBell));
            var cl = new List<Closure>();
            foreach (int i in byBell)
            {
                var tr = trains[i];
                if (cl.Count > 0 && tr.tBell <= cl[cl.Count - 1].end + RiseTime)
                {
                    var c = cl[cl.Count - 1]; c.end = Mathf.Max(c.end, tr.tClear); cl[cl.Count - 1] = c;
                }
                else cl.Add(new Closure { start = tr.tBell, end = tr.tClear });
            }
            closures = cl.ToArray();
            lastDay = day;
        }

        IList<Vector3> lastDay;

        /// <summary>Adds a train that reaches the crossing area soon (story API). Rebuilds the plan (allocates once).</summary>
        public void Force(int dir, int consist, bool empty, float now)
        {
            if (forced.Count >= MaxForced) forced.RemoveAt(0);
            var tr = new Train { dir = dir, consist = consist, source = -1, empty = empty, length = CarLength * (consist == 1 ? 5 : 6) };
            // place it so that it enters the world 2 s from now
            if (dir == 0) { tr.tD = 0f; tr.tA = -dwell; } else { tr.tA = 0f; tr.tD = dwell; }
            Fill(ref tr);
            float shift = now + 2f - tr.tEnter;
            tr.tA += shift; tr.tD += shift; Fill(ref tr);
            forced.Add(tr);
            if (lastDay != null) Build(lastDay);
        }

        // ------------------------------------------------------------------------------------------------ queries
        int LastClosureAtOrBefore(float t)
        {
            int lo = 0, hi = closures.Length - 1, r = -1;
            while (lo <= hi) { int m = (lo + hi) >> 1; if (closures[m].start <= t) { r = m; lo = m + 1; } else hi = m - 1; }
            return r;
        }

        /// <summary>The crossing at time t: bell (and lamps) on, and how far down the arms are (0 up .. 1 down).</summary>
        public void Crossing(float t, out bool bell, out float down)
        {
            bell = false; down = 0f;
            int k = LastClosureAtOrBefore(t);
            if (k < 0) return;
            var c = closures[k];
            if (t < c.end)
            {
                bell = true;
                down = Ease(Mathf.InverseLerp(c.start + LowerStart, c.start + LowerEnd, t));
            }
            else down = 1f - Ease(Mathf.Clamp01((t - c.end) / RiseTime));
        }

        public static float Ease(float x) { x = Mathf.Clamp01(x); return x * x * (3f - 2f * x); }

        /// <summary>Direction arrows: a train of that direction is between its bell and its clearing.</summary>
        public void Arrows(float t, out bool east, out bool west)
        {
            east = west = false;
            int lo = 0, hi = byBell.Length - 1, r = -1;
            while (lo <= hi) { int m = (lo + hi) >> 1; if (trains[byBell[m]].tBell <= t) { r = m; lo = m + 1; } else hi = m - 1; }
            for (int k = r; k >= 0 && k > r - 8; k--)
            {
                var tr = trains[byBell[k]];
                if (t < tr.tClear) { if (tr.dir == 0) east = true; else west = true; }
            }
        }

        /// <summary>Index of the train of direction dir that exists at t (the latest to enter), or -1.</summary>
        public int Existing(int dir, float t)
        {
            int lo = 0, hi = trains.Length - 1, r = -1;
            while (lo <= hi) { int m = (lo + hi) >> 1; if (trains[m].tEnter <= t) { r = m; lo = m + 1; } else hi = m - 1; }
            for (int k = r; k >= 0 && k > r - 16; k--) if (trains[k].dir == dir && t < trains[k].tExit) return k;
            return -1;
        }
    }
}
