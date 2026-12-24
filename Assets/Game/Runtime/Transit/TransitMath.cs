// TransitMath.cs  -  the pure parts of the taxi and bus rides on the game side (Design/Transit/BUILD_PROMPT.md 10, 12;
// RUNTIME_CONTRACT.md "Game side"), kept apart so the edit-mode tests (TransitGameTests) check them without a scene:
//   * the running taxi meter as the game drives it (IwTaxiMeter fed with the ride's route metres, seconds and speed; one beep per step),
//   * the bus fare (IC 178 / cash 180 yen inside the core, from iwatsuki_buses.json "fares"),
//   * where a taxi may stop at the kerb: on a lane (not a connector), clear of both lane ends (junctions) and of every zebra / junction
//     zone by 5 m (BUILD_PROMPT 10.2 "not within 5 m of a junction or zebra"), searched ahead of the taxi (hail, "Stop here") or around a
//     point (a call, a destination),
//   * the receipt text from the saved fare, time, from and to (purely factual, story rule).
// No Unity objects are created; nothing here allocates except the receipt text (built once when the item is inspected).
using System;
using System.Globalization;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    /// <summary>The meter of one taxi ride as the game runs it: IwTaxiMeter plus the route metres seen last frame and the fare shown.
    /// A struct with no references: copy it to snapshot. No allocation.</summary>
    public struct TaxiMeterRun
    {
        public IwTaxiMeter meter;
        public float lastMetres;
        public int shownYen;

        public static TaxiMeterRun Create() { return new TaxiMeterRun { meter = IwTaxiMeter.Create(IwTaxiTariffTable.Saitama2026), shownYen = -1 }; }

        /// <summary>Starts the meter (BUILD_PROMPT 10.4): called = the 500 yen pick-up fee is added (10.3). routeMetres = the ride's metres now.</summary>
        public void Start(bool called, float routeMetres) { meter.Start(called); lastMetres = routeMetres; shownYen = meter.TotalYen; }
        public void Stop() { meter.Stop(); }
        /// <summary>The ride was re-pinned ("Stop here", the destination): its route metres start again from this value.</summary>
        public void Rebase(float routeMetres) { lastMetres = routeMetres; }
        public bool Running { get { return meter.running; } }
        public int TotalYen { get { return meter.TotalYen; } }

        /// <summary>One frame: the ride's route metres now, seconds passed, speed (m/s), town minute of the day. True when the fare
        /// changed (the meter beeps once per step, BUILD_PROMPT 10.4).</summary>
        public bool Step(float routeMetres, float dt, float speed, float minuteOfDay)
        {
            if (!meter.running) return false;
            float d = routeMetres - lastMetres;
            lastMetres = routeMetres;
            if (d < 0f || d > 200f) d = 0f;          // a jump (SkipToStop under a fade, a re-pin) is not driven distance
            meter.Tick(d, dt, speed, minuteOfDay);
            int y = meter.TotalYen;
            if (y == shownYen) return false;
            shownYen = y;
            return true;
        }
    }

    public static class TransitMath
    {
        // ------------------------------------------------------------------------------------------------ the bus engine as heard inside
        /// <summary>Speed (m/s) at which each gear of the bus turns the engine at 1500 rpm, the speed of Bus_Cabin_Engine. Steps of 0.65: a
        /// shift up at BusUp lands at 0.83, above BusDown, so it does not shift straight back.</summary>
        static readonly float[] BusGearV = { 2.4f, 3.7f, 5.7f, 8.8f, 13.5f };
        public const float BusUp = 1.28f, BusDown = 0.76f, BusSlow = 0.5f;
        public static int BusGears { get { return BusGearV.Length; } }

        /// <summary>Engine speed over 1500 rpm at v (m/s): the pitch of the cabin loop. gear is the gear it is in and changes at most by one
        /// per call (one frame), so the shifts are heard.</summary>
        public static float BusRev(float v, ref int gear)
        {
            gear = Mathf.Clamp(gear, 0, BusGearV.Length - 1);
            float r = v / BusGearV[gear];
            if (r > BusUp && gear < BusGearV.Length - 1) gear++;
            else if (r < BusDown && gear > 0) gear--;
            return Mathf.Clamp(v / BusGearV[gear], BusSlow, 1.4f);
        }

        // ------------------------------------------------------------------------------------------------ bus fare (BUILD_PROMPT 12.2)
        public const int BusIcYen = 178, BusCashYen = 180;

        /// <summary>Fare inside the core: IC card if the player tapped in, else cash (iwatsuki_buses.json fares.core_ic / core_cash).</summary>
        public static int BusFare(bool ic, IwBusTimetable tt)
        {
            var f = tt != null && tt.file != null ? tt.file.fares : null;
            if (ic) return f != null && f.core_ic > 0 ? f.core_ic : BusIcYen;
            return f != null && f.core_cash > 0 ? f.core_cash : BusCashYen;
        }

        /// <summary>Takes the fare for a bus ride (FR-44): the IC fare from the card when the player tapped in and it holds that much, else the cash
        /// fare in coins, or whatever coins there are: nobody is kept on a bus over money. ic: paid by card. Returns the yen taken.</summary>
        public static int TakeBusFare(bool tapped, IwBusTimetable tt, out bool ic)
        {
            var r = IcCard.Rail;
            int card = BusFare(true, tt);
            ic = tapped && IcCard.HasCard && r.icBalance >= card;
            if (ic) { r.icBalance -= card; IcCard.Raise(); return card; }
            int coins = Mathf.Min(BusFare(false, tt), Mathf.Max(0, r.cash));
            r.cash -= coins;
            IcCard.Raise();
            return coins;
        }

        /// <summary>What the fare did, for the player: "178 yen from your IC card, 1,062 yen left".</summary>
        public static string FareLine(int taken, bool ic, bool tapped, IwBusTimetable tt)
        {
            if (ic) return IcCard.YenEn(taken) + " from your IC card, " + IcCard.YenEn(IcCard.Balance) + " left";
            string coins = taken <= 0 ? "No money for the fare" : taken < BusFare(false, tt) ? IcCard.YenEn(taken) + " in coins, all you had" : IcCard.YenEn(taken) + " in coins, " + IcCard.YenEn(IcCard.Cash) + " left";
            return tapped ? "Not enough on your IC card. " + coins : coins;
        }

        /// <summary>The timetable on a bus-stop pole in English, for the inspect view (FR-48): stop, direction, times, days, fare. setDownOnly: the
        /// last pole of its direction, where a bus lets nobody on (BusDirector); the other side of the road has the stop to get on at.</summary>
        public static string PlateText(IwBusTimetable tt, string stopId, int dir, bool setDownOnly)
        {
            var row = tt != null ? tt.Stop(stopId) : null;
            if (row == null || row.departures == null || dir < 0 || dir >= row.departures.Length) return "";
            var sb = new System.Text.StringBuilder(256);
            sb.Append(row.romaji).Append(". Community bus towards ").Append(tt.TerminusEn(dir)).Append(":\n");
            foreach (int m in row.departures[dir].minutes) sb.Append(Hm(m)).Append("   ");
            sb.Append("\nWeekdays only. No buses on public holidays or from 29 December to 3 January.");
            sb.Append("\nFare: ").Append(IcCard.YenEn(BusFare(true, tt))).Append(" by IC card, ").Append(IcCard.YenEn(BusFare(false, tt))).Append(" in coins.");
            if (setDownOnly) sb.Append("\nSet-down only. To get on, use the stop across the road.");
            return sb.ToString();
        }

        // ------------------------------------------------------------------------------------------------ kerb spots (BUILD_PROMPT 10.2)
        /// <summary>Clearance of a stopped taxi's footprint from a junction or a zebra (m).</summary>
        public const float ZoneClearance = 5f;
        /// <summary>Search step along a lane (m).</summary>
        public const float SpotStep = 2f;

        /// <summary>The lane s range the traffic system keeps a stop in (IwTrafficSystem.StopSOnLane: half + 0.5 .. L - half - 2), shrunk
        /// by the junction clearance at both lane ends (a lane ends at a junction stop line).</summary>
        public static bool LaneRange(float laneLength, float halfLength, out float lo, out float hi)
        {
            lo = halfLength + Mathf.Max(0.5f, ZoneClearance);
            hi = laneLength - halfLength - Mathf.Max(2f, ZoneClearance);
            return hi >= lo;
        }

        /// <summary>Distance between the 2D segments ab and cd (x, z).</summary>
        public static float SegSegDistance(Vector2 a, Vector2 b, Vector2 c, Vector2 d)
        {
            if (SegmentsCross(a, b, c, d)) return 0f;
            float m = PointSeg(a, c, d);
            m = Mathf.Min(m, PointSeg(b, c, d));
            m = Mathf.Min(m, PointSeg(c, a, b));
            m = Mathf.Min(m, PointSeg(d, a, b));
            return m;
        }

        public static float PointSeg(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a; float l2 = ab.sqrMagnitude;
            float t = l2 > 1e-8f ? Mathf.Clamp01(Vector2.Dot(p - a, ab) / l2) : 0f;
            return (p - (a + ab * t)).magnitude;
        }

        static float Cross(Vector2 o, Vector2 a, Vector2 b) { return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x); }
        static bool SegmentsCross(Vector2 a, Vector2 b, Vector2 c, Vector2 d)
        {
            float d1 = Cross(c, d, a), d2 = Cross(c, d, b), d3 = Cross(a, b, c), d4 = Cross(a, b, d);
            return ((d1 > 0f && d2 < 0f) || (d1 < 0f && d2 > 0f)) && ((d3 > 0f && d4 < 0f) || (d3 < 0f && d4 > 0f));
        }

        /// <summary>Is the footprint segment front..back clear of every no-stop zone by ZoneClearance? zones[i] = (ax, az, bx, bz) (a point
        /// when a == b), radius[i] = the zone's own half size (zebra half width, junction box radius).</summary>
        public static bool FootprintClear(Vector2 back, Vector2 front, Vector4[] zones, float[] radius, int count)
        {
            if (zones == null) return true;
            int n = Mathf.Min(count, zones.Length);
            for (int i = 0; i < n; i++)
            {
                var z = zones[i];
                float r = radius != null && i < radius.Length ? radius[i] : 0f;
                float d = SegSegDistance(back, front, new Vector2(z.x, z.y), new Vector2(z.z, z.w));
                if (d < ZoneClearance + r) return false;
            }
            return true;
        }

        /// <summary>May a taxi of half length `half` stand at lane `seg`, s? A lane (not a connector) the type fits, s inside LaneRange, the
        /// footprint clear of every zone; with the traffic sim given, never on a lane the taxi could not leave (IwTrafficSim.Unleavable: the
        /// eastbound car-trap corridor of TL-31, a dead end to the closure; review R1 #2).</summary>
        public static bool SpotValid(IwLaneGraph g, int seg, float s, float half, Vector4[] zones, float[] radius, int zoneCount, IwTrafficSim sim = null)
        {
            if (g == null || seg < 0 || seg >= g.SegCount) return false;
            var sg = g.segs[seg];
            if (sg.connector || !IwTrafficSim.Fits(IwTrafficSim.VType.Taxi, sg.box) || sg.ptCount < 2) return false;
            if (sim != null && sim.Unleavable(seg, IwTrafficSim.VType.Taxi)) return false;
            float lo, hi;
            if (!LaneRange(sg.length, half, out lo, out hi) || s < lo || s > hi) return false;
            int h = 0; Vector3 pb, pf, d;
            g.Eval(seg, s - half, ref h, out pb, out d);
            g.Eval(seg, s + half, ref h, out pf, out d);
            return FootprintClear(new Vector2(pb.x, pb.z), new Vector2(pf.x, pf.z), zones, radius, zoneCount);
        }

        /// <summary>The world point the ride request gets for a stop at (seg, s): 1 m to the lane's left (the kerb side, left-hand traffic),
        /// so IwRoutePlanner.NearestLanePoint(kerbSide) snaps it back to this lane and not to the one the other way.</summary>
        public static Vector3 StopPoint(IwLaneGraph g, int seg, float s)
        {
            int h = 0; Vector3 p, d;
            g.Eval(seg, s, ref h, out p, out d);
            return p + new Vector3(-d.z, 0f, d.x) * 1f;
        }

        /// <summary>The best kerb spot ahead along a chain of segments (the taxi's lane and the ones it will drive next): between minAhead
        /// and maxAhead metres from (chain[0], s0), on a valid spot (SpotValid), nearest to `prefer` (the player). False when none.</summary>
        public static bool SpotAhead(IwLaneGraph g, int[] chain, int chainLen, float s0, float minAhead, float maxAhead, Vector3 prefer, float half,
                                     Vector4[] zones, float[] radius, int zoneCount, out int seg, out float s, IwTrafficSim sim = null)
        {
            seg = -1; s = 0f;
            if (g == null || chain == null || chainLen <= 0) return false;
            float best = float.MaxValue, acc = -s0;   // route metres at the start of chain[i], relative to the taxi
            for (int i = 0; i < chainLen; i++)
            {
                int k = chain[i];
                if (k < 0 || k >= g.SegCount) break;
                var sg = g.segs[k];
                if (!sg.connector)
                {
                    float from = Mathf.Max(0f, minAhead - acc), to = Mathf.Min(sg.length, maxAhead - acc);
                    if (i == 0) from = Mathf.Max(from, s0 + minAhead);
                    for (float t = Mathf.Ceil(from / SpotStep) * SpotStep; t <= to; t += SpotStep)
                    {
                        if (!SpotValid(g, k, t, half, zones, radius, zoneCount, sim)) continue;
                        int h = 0; Vector3 p, d;
                        g.Eval(k, t, ref h, out p, out d);
                        float sc = Flat(p - prefer);
                        if (sc < best) { best = sc; seg = k; s = t; }
                    }
                }
                acc += sg.length;
                if (acc > maxAhead) break;
            }
            return seg >= 0;
        }

        /// <summary>The best kerb spot within `radius` metres of `target` on any lane: valid (SpotValid), the target preferably on the
        /// lane's left (the pavement the taxi drives along, +6 m penalty otherwise, like the planner's kerb snap), nearest. False when none.</summary>
        public static bool SpotNear(IwLaneGraph g, Vector3 target, float searchRadius, float half, Vector4[] zones, float[] radius, int zoneCount, out int seg, out float s, IwTrafficSim sim = null)
        {
            seg = -1; s = 0f;
            if (g == null) return false;
            float best = float.MaxValue, r2 = searchRadius * searchRadius;
            for (int k = 0; k < g.SegCount; k++)
            {
                var sg = g.segs[k];
                if (sg.connector || sg.ptCount < 2 || !IwTrafficSim.Fits(IwTrafficSim.VType.Taxi, sg.box)) continue;
                if (sim != null && sim.Unleavable(k, IwTrafficSim.VType.Taxi)) continue;      // the car-trap corridor: the nearest legal spot elsewhere (R1 #2)
                float lo, hi;
                if (!LaneRange(sg.length, half, out lo, out hi)) continue;
                int h = 0;
                for (float t = Mathf.Ceil(lo / SpotStep) * SpotStep; t <= hi; t += SpotStep)
                {
                    Vector3 p, d;
                    g.Eval(k, t, ref h, out p, out d);
                    float ex = target.x - p.x, ez = target.z - p.z;
                    float dd = ex * ex + ez * ez;
                    if (dd > r2) continue;
                    float sc = Mathf.Sqrt(dd) + ((-d.z * ex + d.x * ez) < 0f ? 6f : 0f);
                    if (sc >= best) continue;
                    if (!SpotValid(g, k, t, half, zones, radius, zoneCount, sim)) continue;
                    best = sc; seg = k; s = t;
                }
            }
            return seg >= 0;
        }

        /// <summary>SpotNear's candidates, the best spot of each lane (score as SpotNear), best first, at most segs.Length of them; the caller
        /// takes the first one its vehicle can reach (a taxi destination, review R1 #2). Returns the count. No allocation.</summary>
        public static int SpotsNear(IwLaneGraph g, Vector3 target, float searchRadius, float half, Vector4[] zones, float[] radius, int zoneCount,
                                    int[] segs, float[] ss, float[] scores, IwTrafficSim sim = null)
        {
            if (g == null || segs == null || ss == null || scores == null) return 0;
            int max = Mathf.Min(segs.Length, Mathf.Min(ss.Length, scores.Length)), n = 0;
            float r2 = searchRadius * searchRadius;
            for (int k = 0; k < g.SegCount; k++)
            {
                var sg = g.segs[k];
                if (sg.connector || sg.ptCount < 2 || !IwTrafficSim.Fits(IwTrafficSim.VType.Taxi, sg.box)) continue;
                if (sim != null && sim.Unleavable(k, IwTrafficSim.VType.Taxi)) continue;
                float lo, hi;
                if (!LaneRange(sg.length, half, out lo, out hi)) continue;
                int h = 0; float best = float.MaxValue, bestS = 0f;
                for (float t = Mathf.Ceil(lo / SpotStep) * SpotStep; t <= hi; t += SpotStep)
                {
                    Vector3 p, d;
                    g.Eval(k, t, ref h, out p, out d);
                    float ex = target.x - p.x, ez = target.z - p.z;
                    float dd = ex * ex + ez * ez;
                    if (dd > r2) continue;
                    float sc = Mathf.Sqrt(dd) + ((-d.z * ex + d.x * ez) < 0f ? 6f : 0f);
                    if (sc >= best || !SpotValid(g, k, t, half, zones, radius, zoneCount, sim)) continue;
                    best = sc; bestS = t;
                }
                if (best == float.MaxValue) continue;
                int at = n < max ? n : max - 1;                                  // insertion into the sorted list (the worst falls off)
                if (n >= max && best >= scores[max - 1]) continue;
                while (at > 0 && scores[at - 1] > best) { segs[at] = segs[at - 1]; ss[at] = ss[at - 1]; scores[at] = scores[at - 1]; at--; }
                segs[at] = k; ss[at] = bestS; scores[at] = best;
                if (n < max) n++;
            }
            return n;
        }

        /// <summary>Marks every segment a vehicle of type t can drive onto from lane fromSeg (breadth first over next[], the planner's Fits
        /// rule; fromSeg itself counts). Fills reached (cleared first) using queue (both at least g.SegCount long). Returns the count. A taxi
        /// pick-up is chosen where the places can be reached from (review R1 #2: the lane graph is through routes from map sources to sinks
        /// with no U-turns, so a lane beside the corridor may only lead off the map). No allocation.</summary>
        public static int Reach(IwLaneGraph g, IwTrafficSim.VType t, int fromSeg, bool[] reached, int[] queue)
        {
            if (g == null || reached == null || queue == null || fromSeg < 0 || fromSeg >= g.SegCount) return 0;
            int n = Mathf.Min(g.SegCount, Mathf.Min(reached.Length, queue.Length));
            for (int i = 0; i < reached.Length; i++) reached[i] = false;
            int head = 0, tail = 0;
            reached[fromSeg] = true; queue[tail++] = fromSeg;
            while (head < tail)
            {
                var nx = g.segs[queue[head++]].next;
                for (int j = 0; j < nx.Length; j++)
                {
                    int w = nx[j];
                    if (w < 0 || w >= n || reached[w] || !IwTrafficSim.Fits(t, g.segs[w].box)) continue;
                    reached[w] = true; queue[tail++] = w;
                }
            }
            return tail;
        }

        /// <summary>Work buffers of DestSpots / RideTo / PickupSpots (one per caller, so nothing is allocated per call).</summary>
        public sealed class KerbWork
        {
            public readonly int[] seg = new int[8];
            public readonly float[] s = new float[8], score = new float[8];
            public readonly int[] route = new int[IwTrafficSim.MaxRoute];
            /// <summary>The kerb spots of a destination (DestSpots): lane, place on it, metres from the destination.</summary>
            public readonly int[] destSeg = new int[32];
            public readonly float[] destS = new float[32], destWalk = new float[32];
            public int destCount;
        }

        /// <summary>Collects the kerb spots a ride to `dest` may end at, in w: the same ones in the same order as a chosen destination gets
        /// (TaxiDirector.SetDestinationPoint: within `search`, then twice that; lanes the taxi can leave first, then any). Returns the count.</summary>
        public static int DestSpots(IwLaneGraph g, IwTrafficSim sim, Vector3 dest, float search, float half, Vector4[] zones, float[] radius, int zoneCount, KerbWork w)
        {
            w.destCount = 0;
            for (int pass = 0; pass < 4; pass++)
            {
                int n = SpotsNear(g, dest, pass % 2 == 0 ? search : search * 2f, half, zones, radius, zoneCount, w.seg, w.s, w.score, pass < 2 ? sim : null);
                for (int i = 0; i < n; i++)
                {
                    bool have = false;
                    for (int j = 0; j < w.destCount && !have; j++) have = w.destSeg[j] == w.seg[i] && w.destS[j] == w.s[i];
                    if (have) continue;
                    int h = 0; Vector3 p, d;
                    g.Eval(w.seg[i], w.s[i], ref h, out p, out d);
                    w.destSeg[w.destCount] = w.seg[i]; w.destS[w.destCount] = w.s[i]; w.destWalk[w.destCount++] = Flat(p - dest);
                }
            }
            return w.destCount;
        }

        /// <summary>Where a taxi standing at (seg, s) lets the player out for the destination DestSpots left in w: the first of its spots the
        /// route planner finds a way to (a spot behind the taxi on its own lane counts only when a way round leads there). Fills the driven
        /// metres and the walk left; false when it cannot drive there (FR-40).</summary>
        public static bool RideTo(IwRoutePlanner plan, int seg, float s, KerbWork w, out float metres, out float walkLeft)
        {
            metres = walkLeft = 0f;
            if (plan == null || w == null) return false;
            for (int i = 0; i < w.destCount; i++)
                if (plan.Plan(IwTrafficSim.VType.Taxi, seg, s, w.destSeg[i], w.destS[i], w.route, out metres) > 0) { walkLeft = w.destWalk[i]; return true; }
            return false;
        }

        /// <summary>A taxi ride makes sense when it is at least MinRide metres long and the walk to it plus the walk left at its end is at most
        /// WorthShare of the straight way (else the nearest kerb it can reach is a ride past the place, or no ride at all).</summary>
        public const float MinRide = 40f, WorthShare = 0.75f;
        public static bool RideWorth(float metres, float walk, float direct) { return metres >= MinRide && walk <= WorthShare * direct; }

        /// <summary>The kerb spots near the player from which a called taxi can drive to `dest`, least walking (to the taxi and at the end)
        /// first (FR-40; corrects the rule "never on the eastbound corridor" of TX-13). The town's lanes are through routes without U-turns:
        /// the westbound lane only leads to places west of the player, so a taxi to a place in the east has to stop on the eastbound lane,
        /// although a full-size car cannot leave that lane again (TL-31: the taxi is taken away out of view after the ride). Every lane counts
        /// here; the way to `dest` decides. toDoor: the ride ends at the door whatever the kerb (the station, FR-42). Returns the count, 0 =
        /// no ride there from here that is worth it. No allocation.</summary>
        public static int PickupSpots(IwLaneGraph g, IwRoutePlanner plan, IwTrafficSim sim, Vector3 player, float searchRadius, Vector3 dest, bool toDoor, float destSearch,
                                      float half, Vector4[] zones, float[] radius, int zoneCount, int[] segs, float[] ss, float[] scores, KerbWork w)
        {
            if (g == null || w == null || DestSpots(g, sim, dest, destSearch, half, zones, radius, zoneCount, w) == 0) return 0;
            int n = SpotsNear(g, player, searchRadius, half, zones, radius, zoneCount, segs, ss, scores), k = 0;
            float direct = Flat(dest - player);
            for (int i = 0; i < n; i++)
            {
                float metres, left;
                if (!RideTo(plan, segs[i], ss[i], w, out metres, out left)) continue;
                if (toDoor) left = 0f;
                int h = 0; Vector3 p, d;
                g.Eval(segs[i], ss[i], ref h, out p, out d);
                if (!RideWorth(metres, Flat(p - player) + left, direct)) continue;
                int seg = segs[i], at = k++; float s = ss[i], sc = scores[i] + left;     // insertion into the kept ones (k <= i: nothing unread is lost)
                while (at > 0 && scores[at - 1] > sc) { segs[at] = segs[at - 1]; ss[at] = ss[at - 1]; scores[at] = scores[at - 1]; at--; }
                segs[at] = seg; ss[at] = s; scores[at] = sc;
            }
            return k;
        }

        static float Flat(Vector3 v) { return Mathf.Sqrt(v.x * v.x + v.z * v.z); }

        /// <summary>The segment a vehicle drives after `seg` when it has not committed (straight on, else the first way).</summary>
        public static int NextOf(IwLaneGraph g, int seg)
        {
            if (g == null || seg < 0 || seg >= g.SegCount) return -1;
            var n = g.segs[seg].next;
            if (n == null || n.Length == 0) return -1;
            for (int i = 0; i < n.Length; i++) if (n[i] >= 0 && n[i] < g.SegCount && g.segs[n[i]].turn == TlTurn.Straight) return n[i];
            return n[0];
        }

        /// <summary>Fills `chain` with the segments of a free vehicle ahead: its lane, its chosen connector (or straight on), the lane after,
        /// and so on until `count` segments. Returns the number written.</summary>
        public static int ChainAhead(IwLaneGraph g, int seg, int committedNext, int[] chain)
        {
            int n = 0;
            if (g == null || chain == null || seg < 0) return 0;
            chain[n++] = seg;
            int cur = committedNext >= 0 ? committedNext : NextOf(g, seg);
            while (n < chain.Length && cur >= 0) { chain[n++] = cur; cur = NextOf(g, cur); }
            return n;
        }

        // ------------------------------------------------------------------------------------------------ names and the receipt
        /// <summary>Short English names of the taxi destinations (places.json ids; BUILD_PROMPT 10.4). Other places use their Label.</summary>
        public static string PlaceShortName(string id)
        {
            switch (id)
            {
                case "home": return "Home";
                case "cafe": return "Café";
                case "shrine": return "Shrine";
                case "museum": return "Museum";
                case "konbini": return "Konbini";
                case "station": return "Station";
                case "bus_honcho3": return "Honcho 3-chome bus stop";
                case "bus_museum": return "Museum bus stop";
                default: return null;
            }
        }

        public static string Hm(float minuteOfDay)
        {
            int m = Mathf.FloorToInt(minuteOfDay) % 1440; if (m < 0) m += 1440;
            return (m / 60).ToString("00", CultureInfo.InvariantCulture) + ":" + (m % 60).ToString("00", CultureInfo.InvariantCulture);
        }

        public static string DayText(int dayIndex) { return IwCalendar.Date(dayIndex).ToString("ddd d MMM", CultureInfo.InvariantCulture); }

        public const string ReceiptItem = "taxi_receipt";

        /// <summary>The receipt's inspect text: the items.json template with {date} {time} {from} {to} {fare} filled from the save
        /// (TransitSave). Purely factual (story rule).</summary>
        public static string ReceiptText(string template, TransitSave t)
        {
            if (string.IsNullOrEmpty(template) || t == null) return template ?? "";
            return template.Replace("{date}", DayText(t.taxiDay)).Replace("{time}", Hm(t.taxiMinute))
                           .Replace("{from}", string.IsNullOrEmpty(t.taxiFrom) ? "-" : t.taxiFrom)
                           .Replace("{to}", string.IsNullOrEmpty(t.taxiTo) ? "-" : t.taxiTo)
                           .Replace("{fare}", t.taxiFare.ToString("#,0", CultureInfo.InvariantCulture));
        }

        /// <summary>Stores a paid taxi fare in the save and puts the receipt in the pockets (BUILD_PROMPT 10.5). One receipt item: a later
        /// ride replaces what it says. False when the pockets are full (the fare is saved anyway).</summary>
        public static bool RecordTaxiPayment(int fare, string from, string to, int dayIndex, float minuteOfDay)
        {
            var t = GameState.Data.transit ?? (GameState.Data.transit = new TransitSave());
            t.taxiFare = fare; t.taxiFrom = from ?? ""; t.taxiTo = to ?? ""; t.taxiDay = dayIndex; t.taxiMinute = minuteOfDay; t.taxiRides++;
            if (GameState.HasItem(ReceiptItem)) return true;
            return GameState.AddItem(ReceiptItem);
        }

        /// <summary>Stores a paid bus fare in the save (BUILD_PROMPT 12.2; no item: the card or the coins, no wallet).</summary>
        public static void RecordBusPayment(int fare, bool ic, string from, string to, int dayIndex, float minuteOfDay)
        {
            var t = GameState.Data.transit ?? (GameState.Data.transit = new TransitSave());
            t.busFare = fare; t.busIc = ic; t.busFrom = from ?? ""; t.busTo = to ?? ""; t.busDay = dayIndex; t.busMinute = minuteOfDay; t.busRides++;
        }

        /// <summary>Hooks the receipt text into the inspect view (ItemDatabase.TranscriptFill). Idempotent.</summary>
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        public static void RegisterReceipt() { ItemDatabase.TranscriptFill[ReceiptItem] = receiptFill; }
        static readonly Func<string, string> receiptFill = tpl => ReceiptText(tpl, GameState.Data.transit);
    }
}
