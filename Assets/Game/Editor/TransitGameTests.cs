// TransitGameTests.cs  -  edit-mode checks of the taxi and bus rides on the game side (Design/Transit/BUILD_PROMPT.md 10, 12, 14;
// RUNTIME_CONTRACT.md "Game side").
//   Game.EditorTools.TransitGameTests.RunBatch
//     meter      TaxiMeterRun on IwTaxiMeter / IwTaxiTariffTable.Saitama2026: 1027 m -> 500, 1028 -> 600, 1240 -> 600, 1241 -> 700, one beep
//                per step, slow time (100 yen per 80 s at <= 10 km/h), night x1.2 22:00-05:00 (start distance 855.8 m), the 500 yen
//                pick-up fee, jumps (SkipToStop, a re-pin) are not driven distance;
//     receipt    items.json taxi_receipt (facts only), RecordTaxiPayment -> one receipt item, the save fields, the inspect text filled
//                with the fare / time / from / to (ItemDatabase.TranscriptOf);
//     bus        fare 178 IC / 180 cash (iwatsuki_buses.json and the fallback), 0 when the bus never left; RecordBusPayment; seat choice
//                (bus_4..6 first, never a passenger figure's seat);
//     kerb       the no-stop zones of the layout (zebras, junctions); FootprintClear / LaneRange; on the real lane graph every spot
//                SpotValid accepts keeps 5 m from both lane ends and from every zone (brute force), the spots next to a zebra are
//                rejected, SpotAhead stays in 25-60 m, every taxi destination has a kerb spot;
//     reach      from five places, New Game, the station's edge and the bell to the five places and the station: a called taxi can be used (05-12);
//     ui         hotspots on a taxi / bus body made in code (kinds, prompts, nothing usable without a ride), the destination list
//                (map pin first, no Station while no station scene), the destination menu panel (rows, height, choose);
//     ride       a whole called taxi ride in the GameplayTests scene with a real IwTrafficSystem on the real lane graph: call, 迎車,
//                arrival at the kerb pick-up, the door slides open over 2 s (Taxi_Door_Motor), board (seat, Interactor limited, body
//                collider off), destination re-pin on the same vehicle (CarPassenger.Rebind), meter with the pick-up fee and one beep
//                per step, 賃走 / 割増 by the clock, 0 B allocated per TaxiDirector.Tick while riding, "Stop here", arrival, Pay
//                (receipt, save, Taxi_Pay_Beep), get out kerb side, ride ended, 空車 again; then hailing that taxi (FindHailTarget, a
//                valid kerb stop 25-60 m ahead, pinned) and cancelling; the destination list opened and a row chosen by the list's input
//                path in the same frame as a simulated E, the taxi ticking before and after the menu: never also \"Stop here\" (review R1
//                #1); the ride prompt re-sent when another owner took the slot (R1 #5); a call from the eastbound car-trap corridor to the museum (FR-40);
//                what a called taxi says and when it leaves, calling it off, a load, "Stop here" with no place near, a receipt after midnight;
//     carTrap    no kerb spot on a lane a full-size taxi cannot leave (TL-31), a player on the corridor gets a legal one within 80 m;
//     put-down   the ground under a bench is the pavement, a ring search when every candidate is blocked (R1 #12); the real taxi and
//                bus bodies (collider off, as while seated) between walls on a narrow lane: the ring never stands the player inside the
//                body (R2 #1);
//     bus ride   IwBusSystem + IwTrafficSystem on the real lane graph with the real pole prefabs (R1 #4): get on (prompt, doors held past
//                the minute), "Tap card" first, tap / stop button by the prompt path, departed, 0 B per BusDirector.Tick while seated, the
//                last core pole holds the doors until the player gets off, IC 178 / cash 180 in the save, free off at the boarding pole, a
//                load while seated, a stuck bus moved to its next pole (R1 #3), put down on the pavement clear of the pole and the bench;
//                the stuck escape waits under the pause menu and a running fade; a stuck bus that cannot jump puts the player down by the
//                bus, off its body, at no charge (R2 #2, #3);
//                a bus at its last pole takes nobody and says so, the yen leave the card / the wallet (FR-44), the timetable plates (FR-48).
//     sounds     loop group, levels, soft start and stop of a loop (FR-47, FR-49).
//     stuck taxi seated: no escape under the pause menu, mid-fade or in a get-in / get-out transition, then the fade starts; on its
//                way to a player not in it: nothing while in view, a silent jump to the pick-up out of view (R2 #2); hail line of sight:
//                a wall hides the taxi, a post below the roof ray does not (R2 #6).
//   Exit 0 = no FAIL.
// Not covered here (needs the frame loop): the fades themselves (coroutines; the stuck fade's start and its middle are checked), real
// device presses (TransitCommon.SimulatedPressFrame stands in after every guard), the map button (UiStressTest).
// Run: Tools/unity/run_method.sh Game.EditorTools.TransitGameTests.RunBatch
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Game.EditorTools
{
    public static class TransitGameTests
    {
        static int fails, passes;
        const float Dt = 0.02f;

        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK transit " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        [MenuItem("Tools/Game/Transit Tests (edit mode)")] static void Menu() { Run(); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK transit exception: FAIL " + e); }
            EditorApplication.Exit(code);
        }

        public static bool Run()
        {
            fails = passes = 0;
            var savedPlayer = IwTrafficSystem.Player; var savedMode = IwTrafficSystem.PlayerMode;
            var savedClock = IwTownClock.Source;
            try
            {
                SetStatic(typeof(GameRoot), "I", null);
                TestMeter();
                TestReceipt();
                TestBus();
                TestKerb();
                TestReach();
                TestBusStopKerbs();
                TestHotspots();
                TestOptionsAndMenu();
                TestPutDown();
                TestTaxiRide();
                TestBusRide();
                TestSounds();
            }
            finally
            {
                IwTownClock.Source = savedClock;
                IwTrafficSystem.Player = savedPlayer; IwTrafficSystem.PlayerMode = savedMode; IwTrafficSystem.PlayerInSim = true;
                SetStatic(typeof(TaxiDirector), "Current", null); SetStatic(typeof(BusDirector), "Current", null);
                SetStatic(typeof(GameRoot), "I", null); SetStatic(typeof(SaveSystem), "Instance", null);
                GameState.NewGame("evening", 18 * 60 + 40);
            }
            Debug.Log("FTF-CHECK transit total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        static void SetStatic(Type t, string prop, object v)
        {
            var p = t.GetProperty(prop, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
            var set = p != null ? p.GetSetMethod(true) : null;
            if (set != null) set.Invoke(null, new[] { v });
        }

        // ================================================================== meter (BUILD_PROMPT 7.2, 10.4)

        /// <summary>Drives `metres` in 1 m frames at 10 m/s from the meter's last route metres; returns the beeps.</summary>
        static int Drive(ref TaxiMeterRun m, float metres, float minute)
        {
            int beeps = 0; float at = m.lastMetres;
            int n = Mathf.RoundToInt(metres);
            for (int i = 1; i <= n; i++) if (m.Step(at + i, 0.1f, 10f, minute)) beeps++;
            return beeps;
        }

        static int Wait(ref TaxiMeterRun m, float seconds, float minute)
        {
            int beeps = 0; float at = m.lastMetres;
            for (float t = 0f; t < seconds - 1e-4f; t += 1f) if (m.Step(at, 1f, 0f, minute)) beeps++;
            return beeps;
        }

        static void TestMeter()
        {
            const float Day = 14 * 60, Night = 23 * 60;
            var tab = IwTaxiTariffTable.Saitama2026;
            Check("meter: tariff table 500 yen / 1027 m, 100 / 213 m, 100 / 80 s at <= 10 km/h, night x1.2 22:00-05:00, pick-up 500",
                  tab.startYen == 500 && tab.startMetres == 1027f && tab.stepYen == 100 && tab.stepMetres == 213f && tab.slowSeconds == 80f
                  && Mathf.Abs(tab.slowSpeed - 10f / 3.6f) < 1e-4f && tab.nightFactor == 1.2f && tab.nightFromMinute == 1320 && tab.nightToMinute == 300 && tab.pickupYen == 500, "ok");

            var m = TaxiMeterRun.Create();
            Check("meter: not running before Start (Step does nothing)", !m.Running && !m.Step(10f, 1f, 10f, Day), m.Running);
            m.Start(false, 0f);
            Check("meter: hailed taxi starts at 500 yen", m.Running && m.TotalYen == 500, m.TotalYen);
            int b1 = Drive(ref m, 1027f, Day); int y1027 = m.TotalYen;
            int b2 = Drive(ref m, 1f, Day); int y1028 = m.TotalYen;
            int b3 = Drive(ref m, 212f, Day); int y1240 = m.TotalYen;
            int b4 = Drive(ref m, 1f, Day); int y1241 = m.TotalYen;
            Check("meter: 1027 m -> 500, 1028 m -> 600 (jumps when the start distance is passed), 1240 m -> 600, 1241 m -> 700",
                  y1027 == 500 && y1028 == 600 && y1240 == 600 && y1241 == 700, y1027 + " / " + y1028 + " / " + y1240 + " / " + y1241);
            Check("meter: one beep per fare step (0 up to 1027 m, 1 at 1028, 0 up to 1240, 1 at 1241)", b1 == 0 && b2 == 1 && b3 == 0 && b4 == 1, b1 + "," + b2 + "," + b3 + "," + b4);

            m = TaxiMeterRun.Create(); m.Start(false, 0f);
            Drive(ref m, 1027f, Day);
            int w79 = Wait(ref m, 1f, Day); int ySlow1 = m.TotalYen;
            var snap = m;
            Wait(ref m, 78f, Day); int y79 = m.TotalYen;
            Wait(ref m, 2f, Day); int y81 = m.TotalYen;
            Check("meter: slow time counts instead of distance: 1027 m then 1 s standing -> 600 (beep), 79 s -> 600, 81 s -> 700",
                  ySlow1 == 600 && w79 == 1 && y79 == 600 && y81 == 700, ySlow1 + " / " + y79 + " / " + y81);
            snap.Step(snap.lastMetres + 50f, 10f, 2.5f, Day);   // 50 m at 9 km/h for 10 s: time (26.6 m) counts, not the 50 m
            Check("meter: at <= 10 km/h the seconds count, not the metres (50 m in 10 s at 9 km/h = 26.6 day metres)",
                  Math.Abs(snap.meter.dayMetres - (1027 + 1 * 213.0 / 80.0 + 10 * 213.0 / 80.0)) < 0.01, snap.meter.dayMetres.ToString("0.00"));

            m = TaxiMeterRun.Create(); m.Start(false, 0f);
            Drive(ref m, 855f, Night); int yN855 = m.TotalYen;
            Drive(ref m, 2f, Night); int yN857 = m.TotalYen;
            Check("meter: night x1.2 (23:00): the start distance shrinks to 855.8 m: 855 m -> 500, 857 m -> 600", yN855 == 500 && yN857 == 600, yN855 + " / " + yN857);
            var day5 = TaxiMeterRun.Create(); day5.Start(false, 0f); Drive(ref day5, 5000f, Day);
            var night5 = TaxiMeterRun.Create(); night5.Start(false, 0f); Drive(ref night5, 5000f, Night);
            Check("meter: 5000 m by day 2,400 yen, by night 2,900 yen (IwTaxiTariff FareFor of 6000 day metres)",
                  day5.TotalYen == 2400 && night5.TotalYen == 2900 && night5.TotalYen == IwTaxiMeter.FareFor(tab, 6000.0), day5.TotalYen + " / " + night5.TotalYen);
            Check("meter: night window 22:00-05:00 (21:59 no, 22:00 yes, 04:59 yes, 05:00 no)",
                  !IwTaxiMeter.IsNight(tab, 21 * 60 + 59) && IwTaxiMeter.IsNight(tab, 22 * 60) && IwTaxiMeter.IsNight(tab, 4 * 60 + 59) && !IwTaxiMeter.IsNight(tab, 5 * 60), "ok");

            m = TaxiMeterRun.Create(); m.Start(true, 300f);
            int yc0 = m.TotalYen;
            Drive(ref m, 1028f, Day); int yc1 = m.TotalYen;
            Check("meter: a called taxi adds the 500 yen pick-up fee once (1000 at the start, 1100 after 1028 m)", yc0 == 1000 && yc1 == 1100, yc0 + " / " + yc1);

            m = TaxiMeterRun.Create(); m.Start(false, 100f);
            m.Step(100f + 500f, 0.02f, 10f, Day);              // SkipToStop under a fade: 500 m in one frame
            m.Step(20f, 0.02f, 10f, Day);                      // a re-pin without Rebase: metres go back
            m.Rebase(0f); m.Step(10f, 1f, 10f, Day);
            Check("meter: a jump (> 200 m in a frame) and going back are not driven distance; after Rebase the new ride's metres count",
                  Math.Abs(m.meter.dayMetres - 10.0) < 1e-3, m.meter.dayMetres.ToString("0.000"));
            m.Stop();
            Check("meter: stopped, it does not count", !m.Running && !m.Step(5000f, 1f, 10f, Day) && m.TotalYen == 500, m.TotalYen);

            // allocation: the meter and the kerb maths in a loop
            var a = TaxiMeterRun.Create(); a.Start(true, 0f);
            Vector4[] zones = { new Vector4(0f, 0f, 0f, 10f) }; float[] rad = { 2f };
            a.Step(1f, 0.02f, 10f, Day); TransitMath.FootprintClear(Vector2.zero, Vector2.one, zones, rad, 1);
            long g0 = GC.GetAllocatedBytesForCurrentThread();
            bool any = false;
            for (int i = 0; i < 2000; i++)
            {
                any |= a.Step(i * 0.3f, 0.02f, i % 7 == 0 ? 1f : 10f, i % 2 == 0 ? Day : Night);
                any |= TransitMath.FootprintClear(new Vector2(i, 3f), new Vector2(i + 4f, 3f), zones, rad, 1);
            }
            long g1 = GC.GetAllocatedBytesForCurrentThread();
            Check("meter: 0 B allocated by 2000 meter steps and footprint checks", g1 - g0 == 0, (g1 - g0) + " B" + (any ? "" : ""));
        }

        // ================================================================== receipt and save (BUILD_PROMPT 10.5)

        static void TestReceipt()
        {
            var items = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.ItemsJsonPath);
            Check("receipt: items.json present", items != null, GameAssembler.ItemsJsonPath);
            if (items == null) return;
            ItemDatabase.Load(items.text);
            TransitMath.RegisterReceipt();
            var d = ItemDatabase.Get(TransitMath.ReceiptItem);
            Check("receipt: taxi_receipt in items.json, named \"Taxi receipt\", not a placeholder, template with {date} {time} {from} {to} {fare}",
                  d != null && d.name == "Taxi receipt" && !d.placeholder && d.transcript.Contains("{date}") && d.transcript.Contains("{time}") && d.transcript.Contains("{from}")
                  && d.transcript.Contains("{to}") && d.transcript.Contains("{fare}"), d != null ? d.transcript.Replace("\n", " | ") : "missing");
            bool facts = d != null && d.transcript.IndexOf("placeholder", StringComparison.OrdinalIgnoreCase) < 0 && d.transcript.IndexOf('?') < 0 && d.description.IndexOf('?') < 0;
            Check("receipt: the text is factual only (no placeholder note, no question; story rule)", facts, d != null ? d.description : "-");

            GameState.NewGame("evening", 18 * 60 + 40);
            var t0 = GameState.Data.transit;
            Check("receipt: a new game has no fare saved and no receipt", t0 != null && t0.taxiFare == 0 && t0.taxiRides == 0 && !GameState.HasItem(TransitMath.ReceiptItem), t0 != null);
            bool added = TransitMath.RecordTaxiPayment(1300, "Café", "Museum", GameState.Data.dayIndex, 20 * 60 + 5.7f);
            var t = GameState.Data.transit;
            string text = ItemDatabase.TranscriptOf(TransitMath.ReceiptItem);
            Check("receipt: paying adds the receipt item and saves fare 1300, from Café, to Museum, 20:05, one ride",
                  added && GameState.HasItem(TransitMath.ReceiptItem) && t.taxiFare == 1300 && t.taxiFrom == "Café" && t.taxiTo == "Museum" && Mathf.FloorToInt(t.taxiMinute) == 20 * 60 + 5 && t.taxiRides == 1,
                  t.taxiFare + " " + t.taxiFrom + " -> " + t.taxiTo);
            Check("receipt: the inspect text is filled: Fare: 1,300 yen, 20:05, From: Café, To: Museum, the date, no {placeholders} left",
                  text.Contains("Fare: 1,300 yen") && text.Contains("20:05") && text.Contains("From: Café") && text.Contains("To: Museum") && text.Contains(TransitMath.DayText(GameState.Data.dayIndex)) && text.IndexOf('{') < 0,
                  text.Replace("\n", " | "));
            int pocketsBefore = GameState.Data.pockets.Count;
            TransitMath.RecordTaxiPayment(600, "Home", "", GameState.Data.dayIndex, 23 * 60 + 59f);
            text = ItemDatabase.TranscriptOf(TransitMath.ReceiptItem);
            Check("receipt: a second ride keeps one receipt item and it shows the last ride (600 yen, 23:59, To: -)",
                  GameState.Data.pockets.Count == pocketsBefore && t.taxiRides == 2 && text.Contains("Fare: 600 yen") && text.Contains("23:59") && text.Contains("To: -"), text.Replace("\n", " | "));
            Check("receipt: Hm wraps and pads (0 -> 00:00, 1439.9 -> 23:59, 1500 -> 01:00, -1 -> 23:59)",
                  TransitMath.Hm(0f) == "00:00" && TransitMath.Hm(1439.9f) == "23:59" && TransitMath.Hm(1500f) == "01:00" && TransitMath.Hm(-1f) == "23:59", TransitMath.Hm(1500f));
        }

        // ================================================================== bus (BUILD_PROMPT 12)

        static void TestBus()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.BusTimetableJsonPath);
            var tt = ta != null ? IwBusTimetable.FromJson(ta.text) : null;
            Check("bus: iwatsuki_buses.json fares inside the core: IC 178, cash 180", tt != null && TransitMath.BusFare(true, tt) == 178 && TransitMath.BusFare(false, tt) == 180,
                  tt != null ? TransitMath.BusFare(true, tt) + " / " + TransitMath.BusFare(false, tt) : "missing");
            Check("bus: without the timetable the fallback is IC 178, cash 180", TransitMath.BusFare(true, null) == 178 && TransitMath.BusFare(false, null) == 180, "ok");
            // the fare is real money (FR-44): card, coins, an empty card, too few coins, nothing: always a way off
            {
                string got = "", lines = "";
                foreach (var c in new[] { new[] { 1, 1240, 3000 }, new[] { 0, 1240, 3000 }, new[] { 1, 100, 3000 }, new[] { 0, 0, 50 }, new[] { 1, 0, 0 } })
                {
                    GameState.NewGame("day", 10 * 60);
                    IcCard.Rail.icBalance = c[1]; IcCard.Rail.cash = c[2];
                    bool ic; int yen = TransitMath.TakeBusFare(c[0] == 1, tt, out ic);
                    got += yen + (ic ? " ic " : " coins ") + IcCard.Balance + "/" + IcCard.Cash + "; ";
                    lines += TransitMath.FareLine(yen, ic, c[0] == 1, tt) + "; ";
                }
                Check("bus: the fare comes off the IC card (1,240 -> 1,062) or out of the coins; an empty card pays in coins, too few coins are all taken, none is free (FR-44)",
                      got == "178 ic 1062/3000; 180 coins 1240/2820; 180 coins 100/2820; 50 coins 0/0; 0 coins 0/0; ", got);
                Check("bus: the player is told what the ride cost and what is left", lines == "178 yen from your IC card, 1,062 yen left; 180 yen in coins, 2,820 yen left; Not enough on your IC card. 180 yen in coins, 2,820 yen left; "
                      + "50 yen in coins, all you had; Not enough on your IC card. No money for the fare; ", lines);
            }
            GameState.NewGame("day", 10 * 60);
            TransitMath.RecordBusPayment(178, true, "Honcho 3-chome", "Iwatsuki Ningyo Hakubutsukan", GameState.Data.dayIndex, 10 * 60 + 12f);
            var t = GameState.Data.transit;
            Check("bus: the save keeps the last bus fare, IC, from, to, time, rides", t.busFare == 178 && t.busIc && t.busFrom == "Honcho 3-chome" && t.busRides == 1 && Mathf.FloorToInt(t.busMinute) == 612 && !GameState.HasItem(TransitMath.ReceiptItem),
                  t.busFare + " " + t.busFrom + " -> " + t.busTo);

            var go = new GameObject("BusSeatTest");
            try
            {
                var rig = go.AddComponent<IwBusRig>();
                var seats = new IwSeatAnchor[6];
                for (int i = 0; i < 6; i++)
                {
                    var s = new GameObject("Seat_bus_" + (i + 1)); s.transform.SetParent(go.transform, false);
                    seats[i] = s.AddComponent<IwSeatAnchor>(); seats[i].id = "bus_" + (i + 1);
                }
                rig.seats = seats;
                rig.passengerSeat = new[] { 3, 4, 5, 0 };
                rig.SetPassengers(0); int p0 = BusDirector.PickSeat(rig);
                rig.SetPassengers(1); int p1 = BusDirector.PickSeat(rig);
                rig.SetPassengers(3); int p3 = BusDirector.PickSeat(rig);
                rig.SetPassengers(4); int p4 = BusDirector.PickSeat(rig);
                rig.passengerSeat = new[] { 0, 1, 2, 3, 4, 5 }; rig.SetPassengers(6); int pFull = BusDirector.PickSeat(rig);
                Check("bus: seat choice: bus_4..6 first (12.1), never a seat a shown passenger figure uses, -1 when all are taken",
                      p0 == 3 && p1 == 4 && p3 == 0 && p4 == 1 && pFull == -1, p0 + "," + p1 + "," + p3 + "," + p4 + "," + pFull);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // ================================================================== kerb spots (BUILD_PROMPT 10.2)

        static float FootprintToZone(Vector2 b, Vector2 f, Vector4 z)
        {
            // brute force (independent of TransitMath.SegSegDistance): closest pair of 21 points on each segment; it can only
            // overestimate, so "accepted -> >= 5 m" and "< 4.5 m -> rejected" stay sound. Far zones are skipped.
            Vector2 mid = (b + f) * 0.5f, zm = new Vector2((z.x + z.z) * 0.5f, (z.y + z.w) * 0.5f);
            if ((mid - zm).sqrMagnitude > 40f * 40f) return 1000f;
            float best = float.MaxValue;
            for (int i = 0; i <= 20; i++)
            {
                Vector2 p = Vector2.Lerp(b, f, i / 20f);
                for (int j = 0; j <= 20; j++)
                {
                    Vector2 q = Vector2.Lerp(new Vector2(z.x, z.y), new Vector2(z.z, z.w), j / 20f);
                    best = Mathf.Min(best, (p - q).magnitude);
                }
            }
            return best;
        }

        static void TestKerb()
        {
            float lo, hi;
            bool r1 = TransitMath.LaneRange(30f, 2.2f, out lo, out hi);
            bool r2 = TransitMath.LaneRange(14f, 2.2f, out float lo2, out float hi2);
            Check("kerb: a stop keeps 5 m (plus half the taxi) from both lane ends: 30 m lane -> s 7.2..22.8; a 14 m lane has none",
                  r1 && Mathf.Abs(lo - 7.2f) < 1e-4f && Mathf.Abs(hi - 22.8f) < 1e-4f && !r2, lo + ".." + hi + ", " + lo2 + ".." + hi2);
            Vector4[] zebra = { new Vector4(10f, -3f, 10f, 3f) }; float[] half = { 2f };
            Vector2 y0 = new Vector2(0f, 0f);
            bool across = TransitMath.FootprintClear(new Vector2(8f, 0f), new Vector2(12f, 0f), zebra, half, 1);
            bool close = TransitMath.FootprintClear(new Vector2(0f, 0f), new Vector2(3.5f, 0f), zebra, half, 1);      // 6.5 m < 5 + 2
            bool clear = TransitMath.FootprintClear(new Vector2(0f, 0f), new Vector2(3.5f, 0f), zebra, new[] { 1.0f }, 1);   // 6.5 m > 5 + 1
            bool far = TransitMath.FootprintClear(y0, new Vector2(2.5f, 0f), zebra, half, 1);
            bool none = TransitMath.FootprintClear(y0, new Vector2(10f, 0f), null, null, 0);
            Check("kerb: a footprint across a zebra or within 5 m + its half width is rejected, farther is accepted, no zones = clear",
                  !across && !close && clear && far && none, across + "," + close + "," + clear + "," + far + "," + none);

            List<Vector4> zl; List<float> rl;
            int zebras = GameAssembler.ReadNoStopZones(GameAssembler.LayoutJsonPath, out zl, out rl);
            Check("kerb: no-stop zones from the layout (zebras listed first, then every junction centre)", zebras > 0 && zl.Count > zebras && zl.Count == rl.Count, zebras + " zebras, " + (zl.Count - zebras) + " junctions");
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            Check("kerb: lane graph asset", g != null, IwWorldBuilder.LaneGraphPath);
            if (g == null || zl.Count == 0) return;
            var zones = zl.ToArray(); var rad = rl.ToArray();
            float tHalf = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f;

            int valid = 0, bad = 0, nearZebraRejected = 0, nearZebraTotal = 0; string why = "";
            for (int k = 0; k < g.SegCount; k++)
            {
                var sg = g.segs[k];
                for (float s = 0f; s <= sg.length; s += 2f)
                {
                    bool ok = TransitMath.SpotValid(g, k, s, tHalf, zones, rad, zones.Length);
                    int h = 0; Vector3 pb, pf, d;
                    g.Eval(k, s - tHalf, ref h, out pb, out d); g.Eval(k, s + tHalf, ref h, out pf, out d);
                    Vector2 b2 = new Vector2(pb.x, pb.z), f2 = new Vector2(pf.x, pf.z);
                    float minZebra = float.MaxValue, minAny = float.MaxValue;
                    for (int z = 0; z < zones.Length; z++)
                    {
                        float dz = FootprintToZone(b2, f2, zones[z]) - rad[z];
                        if (z < zebras) minZebra = Mathf.Min(minZebra, dz);
                        minAny = Mathf.Min(minAny, dz);
                    }
                    if (!sg.connector && minZebra < 4.5f) { nearZebraTotal++; if (!ok) nearZebraRejected++; }
                    if (!ok) continue;
                    valid++;
                    bool endsOk = s - tHalf >= 5f - 1e-3f && s + tHalf <= sg.length - 5f + 1e-3f;
                    if (sg.connector || !endsOk || minAny < 5f - 0.05f) { bad++; if (why.Length < 200) why += " seg " + k + " s " + s.ToString("0") + " zone " + minAny.ToString("0.0"); }
                }
            }
            Check("kerb: on the real lane graph every accepted spot is on a lane, 5 m clear of both lane ends and of every zebra / junction zone",
                  valid > 20 && bad == 0, valid + " valid spots, " + bad + " bad" + why);
            Check("kerb: every lane spot whose footprint comes within 4.5 m of a zebra is rejected", nearZebraTotal > 0 && nearZebraRejected == nearZebraTotal, nearZebraRejected + " of " + nearZebraTotal);

            int k0, k1, k2;
            if (IwTrafficTests.FindChain(g, out k0, out k1, out k2))
            {
                var chain = new int[8];
                int n = TransitMath.ChainAhead(g, k0, -1, chain);
                int seg; float sAt;
                int h = 0; Vector3 p0, dd; g.Eval(k0, 2f, ref h, out p0, out dd);
                bool found = TransitMath.SpotAhead(g, chain, n, 2f, 25f, 60f, p0 + dd * 40f, tHalf, zones, rad, zones.Length, out seg, out sAt);
                float ahead = -1f; h = 0;
                if (found) { ahead = -2f; for (int i = 0; i < n; i++) { if (chain[i] == seg) { ahead += sAt; break; } ahead += g.segs[chain[i]].length; } }
                Check("kerb: SpotAhead on a lane chain finds a valid spot 25-60 m ahead of the taxi (hail)",
                      found && TransitMath.SpotValid(g, seg, sAt, tHalf, zones, rad, zones.Length) && ahead >= 25f - 1e-3f && ahead <= 60f + 1e-3f && n >= 3,
                      found ? "seg " + seg + " s " + sAt + ", " + ahead.ToString("0.0") + " m ahead, chain " + n : "none");
                Vector3 sp = found ? TransitMath.StopPoint(g, seg, sAt) : Vector3.zero;
                h = 0;
                g.Eval(seg >= 0 ? seg : k0, sAt, ref h, out p0, out dd);
                float side = found ? (-dd.z * (sp.x - p0.x) + dd.x * (sp.z - p0.z)) : 0f;
                Check("kerb: the stop point handed to the ride is 1 m to the lane's left (the kerb side, left-hand traffic)", found && Mathf.Abs(side - 1f) < 0.05f, side.ToString("0.00"));
            }
            else Check("kerb: three lanes in a row for SpotAhead", false, "none found");

            var places = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath);
            var pf2 = places != null ? JsonUtility.FromJson<PlacesFile>(places.text) : null;
            string miss = ""; int got = 0;
            string[] want = { "home", "cafe", "shrine", "museum", "konbini" };
            if (pf2 != null)
                foreach (var w in want)
                    foreach (var p in pf2.places)
                    {
                        if (p == null || p.id != w) continue;
                        int seg; float sAt;
                        Vector3 tgt = new Vector3(p.routeX, 0f, p.routeZ);
                        if (TransitMath.SpotNear(g, tgt, 60f, tHalf, zones, rad, zones.Length, out seg, out sAt) || TransitMath.SpotNear(g, tgt, 120f, tHalf, zones, rad, zones.Length, out seg, out sAt)) got++;
                        else miss += " " + w;
                    }
            Check("kerb: every taxi destination (home, cafe, shrine, museum, konbini) has a legal kerb spot within 120 m (60 m first)", got == want.Length, got + " of " + want.Length + (miss.Length > 0 ? ", none for" + miss : ""));
            TestCarTrapKerb(g, zones, rad, tHalf, pf2);
        }

        /// <summary>The longest taxi lane a full-size taxi could not leave (TL-31 car trap), -1 when none.</summary>
        static int LongestTrapLane(IwLaneGraph g, IwTrafficSim sim)
        {
            int best = -1;
            for (int k = 0; k < g.SegCount; k++)
            {
                var sg = g.segs[k];
                if (sg.connector || !sim.CarTrap(k) || !IwTrafficSim.Fits(IwTrafficSim.VType.Taxi, sg.box)) continue;
                if (best < 0 || sg.length > g.segs[best].length) best = k;
            }
            return best;
        }

        // review R1 #2: no taxi kerb spot on a lane a full-size taxi cannot leave (the eastbound corridor to the kei-only bd_east)
        static void TestCarTrapKerb(IwLaneGraph g, Vector4[] zones, float[] rad, float tHalf, PlacesFile places)
        {
            var sim = new IwTrafficSim(g);
            int traps = 0, trapSpotsNoSim = 0, trapSpotsSim = 0, unleavable = 0;
            for (int k = 0; k < g.SegCount; k++)
            {
                var sg = g.segs[k];
                if (sg.connector || !IwTrafficSim.Fits(IwTrafficSim.VType.Taxi, sg.box)) continue;
                if (sim.CarTrap(k)) traps++;
                if (!sim.Unleavable(k, IwTrafficSim.VType.Taxi)) continue;
                unleavable++;
                for (float s = 0f; s <= sg.length; s += 2f)
                {
                    if (TransitMath.SpotValid(g, k, s, tHalf, zones, rad, zones.Length)) trapSpotsNoSim++;
                    if (TransitMath.SpotValid(g, k, s, tHalf, zones, rad, zones.Length, sim)) trapSpotsSim++;
                }
            }
            Check("kerb: the lane graph has car-trap lanes (TL-31) and kerb spots on them that only the sim check rejects (R1 #2)",
                  traps > 0 && trapSpotsNoSim > 0 && trapSpotsSim == 0, traps + " trap lanes, " + unleavable + " unleavable, " + trapSpotsNoSim + " spots there without the sim, " + trapSpotsSim + " with it");
            int trap = LongestTrapLane(g, sim);
            if (trap < 0) { Check("kerb: a car-trap lane to stand on", false, "none"); return; }
            int h = 0; Vector3 p, d;
            g.Eval(trap, 0.5f * g.segs[trap].length, ref h, out p, out d);
            Vector3 player = p + new Vector3(-d.z, 0f, d.x) * 4f;             // on the pavement of the corridor
            int seg0, seg1; float s0, s1;
            bool raw = TransitMath.SpotNear(g, player, 40f, tHalf, zones, rad, zones.Length, out seg0, out s0) || TransitMath.SpotNear(g, player, 80f, tHalf, zones, rad, zones.Length, out seg0, out s0);
            bool ok = TransitMath.SpotNear(g, player, 40f, tHalf, zones, rad, zones.Length, out seg1, out s1, sim) || TransitMath.SpotNear(g, player, 80f, tHalf, zones, rad, zones.Length, out seg1, out s1, sim);
            float dist = 0f;
            if (ok) { h = 0; Vector3 q, dq; g.Eval(seg1, s1, ref h, out q, out dq); dist = new Vector2(q.x - player.x, q.z - player.z).magnitude; }
            Check("kerb: a player on the car-trap corridor gets a kerb spot on a lane the taxi can leave, within 80 m",
                  ok && !sim.Unleavable(seg1, IwTrafficSim.VType.Taxi) && dist <= 80f,
                  "trap " + g.segs[trap].id + "; without the sim " + (raw ? g.segs[seg0].id + (sim.Unleavable(seg0, IwTrafficSim.VType.Taxi) ? " (a trap)" : "") : "none") + ", with it " + (ok ? g.segs[seg1].id + " at " + dist.ToString("0.0") + " m" : "none"));
            // every destination's kerb spot (with the check) is on a lane a taxi can leave
            string bad = ""; int n = 0;
            if (places != null)
                foreach (var w in new[] { "home", "cafe", "shrine", "museum", "konbini" })
                    foreach (var pl in places.places)
                    {
                        if (pl == null || pl.id != w) continue;
                        int seg; float sAt; Vector3 tgt = new Vector3(pl.routeX, 0f, pl.routeZ);
                        if (TransitMath.SpotNear(g, tgt, 60f, tHalf, zones, rad, zones.Length, out seg, out sAt, sim) || TransitMath.SpotNear(g, tgt, 120f, tHalf, zones, rad, zones.Length, out seg, out sAt, sim)) n++;
                        else bad += " " + w;
                    }
            Check("kerb: every taxi destination still has a legal kerb spot with the car-trap check", n == 5, n + " of 5" + bad);
        }

        // ================================================================== reach (05-12): can a taxi be used at all, place by place

        /// <summary>From the five places, the New Game start, the station's edge and the bell tower to the five places and the station, on the committed
        /// lane graph: a called taxi finds a kerb within 95 m from which it drives there, closer by a ride worth taking, with a place to start
        /// from 25 m off or farther; or the place is close enough to walk (05-2, 05-3, 05-5; the rule before FR-40 failed 17 of 43).</summary>
        static void TestReach()
        {
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            var pa = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath);
            List<Vector4> zl; List<float> rl;
            GameAssembler.ReadNoStopZones(GameAssembler.LayoutJsonPath, out zl, out rl);
            if (g == null || pa == null || zl.Count == 0) { Check("reach: lane graph, places, zones", false, "missing"); return; }
            var zones = zl.ToArray(); var rad = rl.ToArray();
            var sim = new IwTrafficSim(g); var plan = new IwRoutePlanner(g);
            const IwTrafficSim.VType Taxi = IwTrafficSim.VType.Taxi;
            float half = IwTrafficSim.DefaultSpec(Taxi).length * 0.5f;
            var to = new List<KeyValuePair<string, Vector3>>();
            var pf = JsonUtility.FromJson<PlacesFile>(pa.text);
            foreach (var w in new[] { "home", "cafe", "shrine", "museum", "konbini" }) foreach (var p in pf.places) if (p != null && p.id == w) to.Add(new KeyValuePair<string, Vector3>(w, new Vector3(p.routeX, 0f, p.routeZ)));
            var from = new List<KeyValuePair<string, Vector3>>(to);
            from.Add(new KeyValuePair<string, Vector3>("new game", Vector3.zero));
            from.Add(new KeyValuePair<string, Vector3>("station edge", new Vector3(-51.6f, 0f, -62.4f)));
            from.Add(new KeyValuePair<string, Vector3>("bell", new Vector3(366.89f, 0f, 53.66f)));
            to.Add(new KeyValuePair<string, Vector3>("station", new Vector3(-56.5f, 0f, -63.5f)));
            var seg = new int[8]; var ss = new float[8]; var sc = new float[8]; var route = new int[IwTrafficSim.MaxRoute]; var work = new TransitMath.KerbWork();
            int pairs = 0, close = 0; string bad = ""; float far = 0f;
            foreach (var f in from)
                foreach (var t in to)
                {
                    float direct = Flat(f.Value - t.Value);
                    if (direct < 60f) continue;
                    pairs++;
                    int n = TransitMath.PickupSpots(g, plan, sim, f.Value, 160f, t.Value, t.Key == "station", 60f, half, zones, rad, zones.Length, seg, ss, sc, work);
                    if (n == 0 && direct < 75f) { close++; continue; }                                          // answered "It's close enough to walk"
                    bool ok = false; float walk = 0f;
                    for (int i = 0; i < n && !ok; i++)
                    {
                        int h = 0; Vector3 p, d; g.Eval(seg[i], ss[i], ref h, out p, out d);
                        walk = Flat(p - f.Value);
                        float metres, left;
                        if (walk > 95f || !TransitMath.RideTo(plan, seg[i], ss[i], work, out metres, out left) || metres < TransitMath.MinRide) continue;
                        for (int k = 0; k < g.SegCount && !ok; k++)                                             // IwTrafficSystem.RequestRide's places, without the view
                        {
                            var sg = g.segs[k];
                            if (sg.connector || !IwTrafficSim.Fits(Taxi, sg.box) || sim.BadRideStart(k, Taxi, true)) continue;
                            for (float s = 4f; s < sg.length - 4f && !ok; s += 5f)
                            {
                                h = 0; g.Eval(k, s, ref h, out p, out d);
                                float ds = Flat(p - f.Value), m;
                                ok = ds >= TaxiDirector.CallSpawnMin && ds <= IwTrafficSystem.RideSpawnMax && plan.Plan(Taxi, k, s, seg[i], ss[i], route, out m) > 0 && m >= 30f;
                            }
                        }
                    }
                    if (ok) far = Mathf.Max(far, walk); else bad += " " + f.Key + "->" + t.Key;
                }
            Check("reach: every place pair farther than 60 m can be done by a called taxi (kerb within 95 m, a ride of 40 m or more that ends nearer, a place to start from), or is close enough to walk",
                  pairs >= 35 && close <= 3 && bad.Length == 0, pairs + " pairs, " + close + " to walk, longest way to the kerb " + far.ToString("0") + " m" + (bad.Length > 0 ? ", no taxi:" + bad : ""));
        }

        /// <summary>FR-133: no taxi waits where it would hold the bus up. Behind the place where the bus stops it needs the length to come back to the kerb
        /// after passing it, ahead of it the room to swing out; the opposite lane keeps its kerb.</summary>
        static void TestBusStopKerbs()
        {
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            List<Vector4> zl; List<float> rl;
            GameAssembler.ReadNoStopZones(GameAssembler.LayoutJsonPath, out zl, out rl);
            if (g == null || zl.Count == 0) { Check("kerb: bus stops: lane graph, zones", false, "missing"); return; }
            var zones = zl.ToArray(); var rad = rl.ToArray(); var plan = new IwRoutePlanner(g);
            float half = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f, busHalf = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Bus).length * 0.5f;
            int poles = 0, bad = 0, free = 0; string why = "";
            foreach (var o in J.A(J.O(J.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath))), "poles"))
            {
                var d = J.O(o); int k, opposite; float at, there;
                if (!plan.NearestLanePoint(J.V3(J.Get(d, "stopPoint")).Value, IwTrafficSim.VType.Bus, true, out k, out at)) { bad++; continue; }
                poles++;
                string id = g.segs[k].id; opposite = g.IndexOf(id.EndsWith("_fc") ? id.Replace("_fc", "_bc") : id.Replace("_bc", "_fc")); there = opposite >= 0 ? g.segs[opposite].length - at : 0f;
                for (float s = 0f; s <= g.segs[k].length; s += 0.5f)
                {
                    if (!TransitMath.SpotValid(g, k, s, half, zones, rad, zones.Length)) continue;
                    // `at` is where the bus front stops: it must be back at the kerb over the last KerbApproach m, or reach the pole's place without passing
                    bool behind = s + half <= at - busHalf - 2f - IwTrafficSim.KerbApproach, ahead = s - half >= at + IwTrafficSim.StandRoom + 0.5f;
                    if (behind || ahead) continue;
                    bad++; if (why.Length < 200) why += ", " + J.S(d, "id") + " taxi at " + (s - at).ToString("0.0") + " m";
                }
                for (float s = Mathf.Max(0f, there - 25f); opposite >= 0 && s <= there + 25f; s += 0.5f) if (TransitMath.SpotValid(g, opposite, s, half, zones, rad, zones.Length)) { free++; break; }
            }
            Check("kerb: no taxi may wait at a bus stop or so near before or behind it that the bus could not get in or out; the other side of the road stays open", poles == 4 && bad == 0 && free >= 2,
                  poles + " poles, " + bad + " places too near" + why + ", other side open at " + free);
        }

        // ================================================================== hotspots, destination list, menu

        static GameObject Box(string name, Transform parent, Vector3 local)
        {
            var h = new GameObject(name); h.transform.SetParent(parent, false); h.transform.localPosition = local;
            var bc = h.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = Vector3.one * 0.3f;
            return h;
        }

        static void TestHotspots()
        {
            SetStatic(typeof(TaxiDirector), "Current", null); SetStatic(typeof(BusDirector), "Current", null);
            var tgo = new GameObject("TaxiHotspotTest"); var bgo = new GameObject("BusHotspotTest");
            try
            {
                var tr = tgo.AddComponent<IwTaxiRig>();
                Box("Hotspot_TaxiDoor", tgo.transform, new Vector3(-1.1f, 1f, -1f));
                tr.payHotspot = Box("Hotspot_TaxiPay", tgo.transform, new Vector3(0f, 0.9f, 0.2f)).GetComponent<Collider>();
                int n = TransitHotspot.AddTaxi(tr); int n2 = TransitHotspot.AddTaxi(tr);
                var hs = tgo.GetComponentsInChildren<TransitHotspot>(true);
                TransitHotspot door = null, pay = null;
                foreach (var h in hs) { if (h.kind == TransitHotspotKind.TaxiDoor) door = h; else if (h.kind == TransitHotspotKind.TaxiPay) pay = h; }
                Check("hotspots: taxi body: Hotspot_TaxiDoor (by name) and the pay screen (rig field) get one TransitHotspot each; twice = no duplicates",
                      n == 2 && n2 == 2 && hs.Length == 2 && door != null && pay != null && door.taxi == tr && pay.taxi == tr, n + " / " + n2 + ", " + hs.Length + " components");
                Check("hotspots: taxi prompts Get in / Pay; nothing usable without a director", door != null && pay != null && door.Prompt == "Get in" && pay.Prompt == "Pay" && !door.CanInteract && !pay.CanInteract,
                      door != null ? door.Prompt + " / " + pay.Prompt : "-");

                var br = bgo.AddComponent<IwBusRig>();
                br.boardHotspot = Box("Hotspot_BusBoard", bgo.transform, new Vector3(-1.2f, 1f, 0f)).GetComponent<Collider>();
                Box("Hotspot_BusIC", bgo.transform, new Vector3(-0.8f, 1f, 2.6f));
                Box("Hotspot_BusExit", bgo.transform, new Vector3(-0.5f, 1f, 2.8f));
                Box("Hotspot_BusButton_1", bgo.transform, new Vector3(0.9f, 1.4f, 0f));
                Box("Hotspot_BusButton_2", bgo.transform, new Vector3(-0.9f, 1.4f, -1f));
                int nb = TransitHotspot.AddBus(br);
                var bh = bgo.GetComponentsInChildren<TransitHotspot>(true);
                int buttons = 0; string prompts = "";
                bool kindsOk = true;
                foreach (var h in bh)
                {
                    if (h.kind == TransitHotspotKind.BusButton) buttons++;
                    prompts += h.Prompt + "|";
                    if (h.bus != br) kindsOk = false;
                    if (h.CanInteract) kindsOk = false;
                }
                Check("hotspots: bus body: board, IC reader, exit and both stop buttons (names), prompts Get on / Tap card / Get off / Press stop button (one string with the fallback, R1 #15), nothing usable without a director",
                      nb == 5 && bh.Length == 5 && buttons == 2 && kindsOk && prompts.Contains("Get on|") && prompts.Contains("Tap card|") && prompts.Contains("Get off|") && prompts.Contains(BusDirector.PPress + "|"), nb + ": " + prompts);
            }
            finally { UnityEngine.Object.DestroyImmediate(tgo); UnityEngine.Object.DestroyImmediate(bgo); }
        }

        static void TestOptionsAndMenu()
        {
            GameState.NewGame("evening", 18 * 60 + 40);
            var go = new GameObject("TaxiOptionsTest");
            try
            {
                var dir = go.AddComponent<TaxiDirector>();
                dir.placesJson = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath);
                dir.EnsureInit();
                var ids = new string[TransitMenu.MaxRows]; var texts = new string[TransitMenu.MaxRows];
                GameState.Data.phone.destinationId = "";
                int n0 = dir.BuildOptions(ids, texts);
                Check("options: no map pin: Home, Café, Shrine, Museum, Konbini, Get out here (no Station while no station scene, answer 11)",
                      n0 == 6 && ids[0] == "home" && ids[1] == "cafe" && ids[2] == "shrine" && ids[3] == "museum" && ids[4] == "konbini" && ids[5] == "" && texts[5] == "Get out here" && Array.IndexOf(ids, "station", 0, n0) < 0,
                      n0 + ": " + string.Join(" | ", texts, 0, n0));
                GameState.Data.phone.destinationId = "bus_museum";
                int n1 = dir.BuildOptions(ids, texts);
                Check("options: the map pin (another place) comes first, marked \"Map pin\"", n1 == 7 && ids[0] == "bus_museum" && texts[0].StartsWith("Map pin: "), n1 + ": " + texts[0]);
                GameState.Data.phone.destinationId = "cafe";
                int n2 = dir.BuildOptions(ids, texts);
                Check("options: a pin on one of the five is marked in its row, not repeated", n2 == 6 && texts[1].EndsWith("(map pin)") && ids[0] == "home", n2 + ": " + texts[1]);
                dir.stationEnabled = true; GameState.Data.phone.destinationId = "station";
                int n3 = dir.BuildOptions(ids, texts);
                Check("options: with a station scene the Station row is offered (once), the pin on the station is not repeated", n3 == 7 && Array.IndexOf(ids, "station", 0, n3) == 5 && texts[5].StartsWith("Station") && texts[5].EndsWith("(map pin)"), n3 + ": " + string.Join(" | ", texts, 0, n3));
                // the map's button and this list follow one rule (FR-42): what the button offers is in the list, and nothing without a rule
                {
                    string wrong = ""; int offered = 0;
                    var pf = JsonUtility.FromJson<PlacesFile>(dir.placesJson.text);
                    for (int on = 0; on < 2; on++)
                    {
                        dir.stationEnabled = on == 1;
                        foreach (var p in pf.places)
                        {
                            GameState.Data.phone.destinationId = p.id;
                            int n = dir.BuildOptions(ids, texts);
                            bool listed = Array.IndexOf(ids, p.id, 0, n) >= 0;
                            if (dir.Offers(p.id)) offered++;
                            if (dir.Offers(p.id) != listed) wrong += " " + p.id;
                        }
                        if (dir.Offers("station") != (on == 1)) wrong += " station switch";
                    }
                    Check("options: every place the map offers a taxi for is in the taxi's list, and only those (station by its switch; not the bell, a map point or nothing)",
                          wrong.Length == 0 && offered >= 10 && !dir.Offers("bell") && !dir.Offers("") && !dir.Offers(null), offered + " offered" + wrong);
                }
                Check("options: the station scene the switch looks for exists, by day, evening and night (FR-42)", File.Exists(GameAssembler.StationScenePath) && File.Exists(GameScenes.PathOf(TaxiDirector.StationScene(10 * 60)))
                      && File.Exists(GameScenes.PathOf(TaxiDirector.StationScene(18 * 60))) && File.Exists(GameScenes.PathOf(TaxiDirector.StationScene(23 * 60))), GameAssembler.StationScenePath);
                dir.stationEnabled = false;
                bool english = true;
                for (int i = 0; i < n0; i++) foreach (char ch in texts[i]) if (ch > 0x2E7F) english = false;
                Check("options: English UI (no CJK in the rows)", english, string.Join(" | ", texts, 0, n2));
                Check("options: place names: name_en when set, else the short name (Café), gloss, label",
                      TaxiDirector.NameOf(new PlaceDef { id = "cafe" }) == "Café" && TaxiDirector.NameOf(new PlaceDef { id = "x", name_en = "Atago Shrine", name_ja = "愛宕神社" }) == "Atago Shrine"
                      && TaxiDirector.NameOf(new PlaceDef { id = "x", gloss = "Work" }) == "Work", TaxiDirector.NameOf(new PlaceDef { id = "cafe" }));
                Check("options: SetDestination / StopHere / Pay are refused when not seated", dir.SetDestination("museum") != null && dir.StopHere() != null && !dir.Pay(), "refused");
            }
            finally { UnityEngine.Object.DestroyImmediate(go); SetStatic(typeof(TaxiDirector), "Current", null); }

            var mgo = new GameObject("TransitMenuTest");
            try
            {
                var menu = GameAssembler.BuildTransitMenu(mgo.transform);
                Check("menu: built with " + TransitMenu.MaxRows + " rows, a title, a footer, hidden", menu != null && menu.rows.Length == TransitMenu.MaxRows && menu.labels.Length == TransitMenu.MaxRows && menu.title != null && menu.footer != null && !menu.IsOpen,
                      menu != null ? menu.rows.Length : 0);
                if (menu == null) return;
                string[] texts = { "Home", "Café", "Shrine", "Museum", "Konbini", "Get out here" };
                int picked = -99;
                menu.Open("Where to?", texts, texts.Length, i => picked = i);
                int active = 0; for (int i = 0; i < menu.rows.Length; i++) if (menu.rows[i].gameObject.activeSelf) active++;
                float hWant = menu.headHeight + texts.Length * menu.rowHeight + menu.footHeight;
                Check("menu: Open shows 6 rows with their texts and fits the panel to them", menu.IsOpen && menu.Count == 6 && active == 6 && menu.labels[1].text == "Café" && Mathf.Abs(menu.panel.sizeDelta.y - hWant) < 0.01f,
                      active + " rows, height " + menu.panel.sizeDelta.y);
                menu.Choose(3);
                Check("menu: Choose(3) closes the menu and reports row 3", !menu.IsOpen && picked == 3, picked);
                menu.Open("Where to?", texts, 20, i => picked = i);
                CallHidden(menu, "OnEnable"); string foot = menu.footer.text; string bound;                       // edit mode does not call it
                try { GameplayTests.BindKeys("Back", "<Keyboard>/backspace"); bound = menu.footer.text; } finally { GameplayTests.OwnKeys(); }
                Check("menu: the footer follows a key bound in the pause menu over the open list (R5U-2)", bound == "Backspace  Close" && foot != bound && menu.footer.text == foot, foot + " -> " + bound + " -> " + menu.footer.text);
                Check("menu: a row count beyond the texts given is cut to the texts (no index error)", menu.Count == texts.Length, menu.Count);
                CallHidden(menu, "OnDisable");
                Check("menu: a list that is switched off closes", !menu.IsOpen, menu.IsOpen);
            }
            catch (Exception e) { Check("menu: built and used without an exception", false, e.Message); }
            finally { UnityEngine.Object.DestroyImmediate(mgo); }
        }

        // ================================================================== a whole called taxi ride, then a hail

        /// <summary>A taxi body made in code like Veh_Taxi: IwVehicleRig (type Taxi) + IwTaxiRig + IwCabin with the rear_left seat (exit on
        /// the kerb side), the door, Hotspot_TaxiDoor / Hotspot_TaxiPay triggers and a solid body box.</summary>
        static GameObject MakeTaxiTemplate(string name)
        {
            var go = new GameObject(name);
            go.SetActive(false);
            var rig = go.AddComponent<IwVehicleRig>();
            rig.type = (int)IwTrafficSim.VType.Taxi; rig.length = 4.4f; rig.width = 1.7f; rig.wheelbase = 2.75f;
            var tr = go.AddComponent<IwTaxiRig>();
            var cab = go.AddComponent<IwCabin>();
            var sg = new GameObject("Seat_rear_left"); sg.transform.SetParent(go.transform, false); sg.transform.localPosition = new Vector3(-0.38f, 1.2f, -0.6f);
            var seat = sg.AddComponent<IwSeatAnchor>(); seat.id = "rear_left"; seat.yawLimit = 110f; seat.phoneAllowed = true; seat.exitLocal = new Vector3(-1.35f, 0f, -1.1f);
            cab.seats = new[] { seat };
            var door = new GameObject("Door_RL"); door.transform.SetParent(go.transform, false); door.transform.localPosition = new Vector3(-0.85f, 0.9f, -0.7f);
            tr.door = door.transform; tr.rearSeat = seat; tr.cabin = cab;
            tr.doorHotspot = Box("Hotspot_TaxiDoor", go.transform, new Vector3(-1.2f, 1f, -0.7f)).GetComponent<Collider>();
            tr.payHotspot = Box("Hotspot_TaxiPay", go.transform, new Vector3(-0.38f, 1.0f, 0.1f)).GetComponent<Collider>();
            var body = new GameObject("BodyBox"); body.transform.SetParent(go.transform, false); body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            var bc = body.AddComponent<BoxCollider>(); bc.size = new Vector3(1.7f, 1.75f, 4.4f);
            tr.bodyCollider = bc;
            rig.taxi = tr;
            return go;
        }

        static void TestTaxiRide()
        {
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            if (g == null) { Check("ride: lane graph asset", false, IwWorldBuilder.LaneGraphPath); return; }
            int k0, k1, k2;
            if (!IwTrafficTests.FindChain(g, out k0, out k1, out k2)) { Check("ride: three lanes in a row", false, "none found"); return; }

            var rig = GameplayTests.BuildScene();
            g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);   // the new scene unloads assets loaded before it
            SetStatic(typeof(GameRoot), "I", rig.game);
            SetStatic(typeof(SaveSystem), "Instance", rig.save);
            GameState.NewGame("evening", 18 * 60 + 40);
            rig.game.SetMode(GameMode.Playing);
            var gp = rig.player;
            var pas = GameAssembler.AddCarPassenger(gp.gameObject, gp);
            var items = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.ItemsJsonPath);
            if (items != null) ItemDatabase.Load(items.text);
            float clock = 18 * 60 + 40;
            IwTownClock.Source = () => clock;

            var kei = IwTrafficTests.MakeRigTemplate("TransitTestKei");
            var taxiT = MakeTaxiTemplate("TransitTestTaxi");
            var dummy = new GameObject("TransitTestTrafficPlayer"); dummy.transform.position = new Vector3(-5000f, 0f, -5000f);
            GameObject trafficRoot = null, dirGo = null;
            var said = new List<string>();
            Action<string> onChanged = w => said.Add(w);
            TaxiDirector.Changed += onChanged;
            try
            {
                IwTrafficSystem.Player = dummy.transform; IwTrafficSystem.PlayerMode = TlPlayerMode.Walking; IwTrafficSystem.PlayerInSim = true;
                trafficRoot = new GameObject("TransitTestTraffic");
                var sys = trafficRoot.AddComponent<IwTrafficSystem>();
                sys.graph = g; sys.manualSpawn = true; sys.seed = 4343;
                sys.types = new IwTrafficSystem.TypeEntry[IwTrafficSim.TypeCount];
                sys.types[(int)IwTrafficSim.VType.KeiTall] = new IwTrafficSystem.TypeEntry { name = "kei_tall_test", prefab = kei, pool = 2 };
                sys.types[(int)IwTrafficSim.VType.Taxi] = new IwTrafficSystem.TypeEntry { name = "taxi_test", prefab = taxiT, pool = 2 };
                sys.rideBodyPrefabs = new GameObject[0];
                sys.Setup();
                if (sys.Sim == null) { Check("ride: traffic system set up", false, "no sim"); return; }

                dirGo = new GameObject("Transit");
                var au = dirGo.AddComponent<TransitAudio>();
                var dir = dirGo.AddComponent<TaxiDirector>();
                dir.sound = au;
                dir.menu = GameAssembler.BuildTransitMenu(dirGo.transform);
                GameInput.Ensure();
                dir.placesJson = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath);
                List<Vector4> zl; List<float> rl;
                GameAssembler.ReadNoStopZones(GameAssembler.LayoutJsonPath, out zl, out rl);
                dir.noStopZones = zl.ToArray(); dir.noStopRadius = rl.ToArray();
                dir.EnsureInit();
                Check("ride: TaxiDirector.Current is the director; idle", TaxiDirector.Current == dir && dir.Phase == TaxiPhase.Idle, dir.Phase);

                // the player stands on the pavement beside lane k1
                int h = 0; Vector3 p1, d1;
                g.Eval(k1, 0.5f * g.segs[k1].length, ref h, out p1, out d1);
                Vector3 stand = p1 + new Vector3(-d1.z, 0f, d1.x) * 4f;
                gp.transform.position = stand; Physics.SyncTransforms();

                sys.StepForTests(0f);                                              // the view (camera, frustum) as every game frame has it: strict spawns need it
                string why = dir.Call(null);
                Check("ride: Call(null) is accepted: phase Called, 1-2 game minutes to wait (FR-41)", why == null && dir.Phase == TaxiPhase.Called && dir.CallMinutesLeft >= 1f && dir.CallMinutesLeft <= 2f,
                      why ?? dir.CallMinutesLeft.ToString("0.0") + " min");
                Check("ride: a second call while one runs is refused", dir.Call(null) != null, "refused");
                clock += 0.5f; dir.Tick(Dt);
                Check("ride: half a game minute later it is still waiting (no ride yet)", dir.Phase == TaxiPhase.Called && dir.Ride == null && sys.RideCount == 0, dir.Phase);
                clock += 2f; dir.Tick(Dt);
                var ride0 = dir.Ride;
                Check("ride: after the wait a taxi is requested (RequestRide Taxi, pooled body with IwTaxiRig, sign 迎車, meter blank), phase Approaching",
                      dir.Phase == TaxiPhase.Approaching && ride0 != null && ride0.Veh.type == IwTrafficSim.VType.Taxi && dir.Rig != null && dir.Rig.Sign == IwTaxiSign.PickUp && dir.Rig.Fare == -1 && said.Contains("requested"),
                      dir.Phase + (dir.Rig != null ? ", sign " + dir.Rig.Sign : ", no rig"));
                if (ride0 == null || dir.Rig == null) return;
                var taxi = dir.Rig; var veh = ride0.Veh;
                Check("ride: the called taxi is not offered for hailing (pinned)", veh.pinned && dir.Allows(taxi.doorHotspot.GetComponent<TransitHotspot>()) == false, veh.pinned);

                float t = 0f;
                for (; t < 300f && dir.Phase != TaxiPhase.AtPickup; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
                Check("ride: the taxi reaches the kerb pick-up near the player (phase AtPickup, at_pickup)", dir.Phase == TaxiPhase.AtPickup && ride0.AtStop && said.Contains("at_pickup"),
                      "after " + t.ToString("0.0") + " s: " + dir.Phase);
                if (dir.Phase != TaxiPhase.AtPickup) return;
                float dPick = new Vector2(veh.pos.x - stand.x, veh.pos.z - stand.z).magnitude;
                Check("ride: the pick-up is within 80 m of the player", dPick <= 80f, dPick.ToString("0.0") + " m");
                var doorHs = taxi.doorHotspot.GetComponent<TransitHotspot>();
                int shots0 = au.ShotCount;
                bool soonDoor = doorHs != null && dir.Allows(doorHs);
                for (int i = 0; i < 1f / Dt; i++) { sys.StepForTests(Dt); dir.Tick(Dt); }
                float half = dir.Door01;
                for (int i = 0; i < 1.2f / Dt; i++) { sys.StepForTests(Dt); dir.Tick(Dt); }
                Check("ride: the rear-left door slides open over 2 s (half after 1 s, open after 2.2 s; the rig follows) with Taxi_Door_Motor",
                      !soonDoor && Mathf.Abs(half - 0.5f) < 0.05f && dir.Door01 >= 0.999f && taxi.Door01 >= 0.999f && au.LastShot == TransitSound.TaxiDoorMotor && shots0 >= 1,
                      "half " + half.ToString("0.00") + ", open " + dir.Door01.ToString("0.00") + ", last shot " + au.LastShot);
                Check("ride: \"Get in\" can be used now (and the taxi keeps waiting)", doorHs != null && dir.Allows(doorHs) && doorHs.CanInteract && doorHs.Prompt == "Get in" && ride0.AtStop, doorHs != null);

                bool boarded = dir.BoardNow();
                var seat = pas.Seat;
                Check("ride: boarding seats the player in the rear seat (CarPassenger, InCar, Interactor limited to the taxi, body box off, door shut), phase Choosing",
                      boarded && pas.Active && seat != null && seat.id == "rear_left" && rig.game.InCar && rig.it.restrictTo == taxi.transform && !taxi.bodyCollider.enabled
                      && taxi.Door01 == 0f && dir.Phase == TaxiPhase.Choosing && dir.Seated && !string.IsNullOrEmpty(dir.FromName),
                      "boarded " + boarded + ", phase " + dir.Phase + ", from " + dir.FromName);
                if (!pas.Active) return;
                Check("ride: seated: the phone follows the seat (allowed), no saving (InCar)", rig.game.CarPhoneAllowed && rig.game.InCar, rig.game.CarPhoneAllowed);
                Check("ride: no fare before a destination is chosen; the door can no longer be used", !dir.MeterRunning && !dir.Allows(doorHs), dir.MeterRunning);

                // review R1 #1: the press that picks a destination is not also \"Stop here\" in the same frame, whichever script runs first
                GameRoot.UiConsumedFrame = -1;
                TransitCommon.SimulatedPressFrame = Time.frameCount;
                dir.Tick(Dt);                                                      // "Where to?" + E: the list opens
                bool listOpen = dir.menu != null && dir.menu.IsOpen && rig.game.UiModal;
                dir.Tick(Dt);                                                      // order 1: the taxi runs before the menu in the frame of the pick
                bool stillChoosing = dir.Phase == TaxiPhase.Choosing && dir.menu.IsOpen;
                var ids = new string[TransitMenu.MaxRows]; var texts = new string[TransitMenu.MaxRows];
                int nOpt = dir.BuildOptions(ids, texts), cafeRow = Array.IndexOf(ids, "cafe", 0, nOpt);
                if (listOpen && cafeRow >= 0) dir.menu.PickFromInput(cafeRow);     // the list's input path: E / pad A on the Café row
                var picked = dir.Ride;
                bool riding = dir.Phase == TaxiPhase.Riding && dir.DestinationId == "cafe";
                dir.Tick(Dt);                                                      // order 2: the taxi runs after the menu, same frame, same press
                Check("ride: E on \"Where to?\" opens the list; choosing Café by the list's press drives there and that press is not also \"Stop here\" (taxi before or after the menu in the frame; R1 #1)",
                      listOpen && stillChoosing && riding && dir.Phase == TaxiPhase.Riding && dir.DestinationId == "cafe" && dir.Ride == picked && !said.Contains("stop_here") && !dir.menu.IsOpen && !rig.game.UiModal,
                      "open " + listOpen + ", choosing " + stillChoosing + ", riding " + riding + ", dest " + dir.DestinationId + ", phase " + dir.Phase + ", said " + string.Join(",", said.ToArray()));
                TransitCommon.SimulatedPressFrame = -1; GameRoot.UiConsumedFrame = -1;   // the next frame
                dir.Tick(Dt);
                bool stopOffered = dir.PromptNow == TaxiDirector.PStop && rig.it.RidePrompt == TaxiDirector.PStop;
                rig.it.SetRidePrompt("Other", true);                               // another owner takes the slot (the bike, the bus)
                dir.Tick(Dt);
                Check("ride: next frame \"Stop here\" is offered; the prompt is sent again every frame, so a slot taken by another owner comes back (R1 #5)",
                      (stopOffered || dir.Ride.RouteLength - dir.Ride.RouteMetres <= dir.stopHereMin + 10f) && rig.it.RidePrompt == dir.PromptNow, dir.PromptNow + " / " + rig.it.RidePrompt);

                // destination: a kerb spot on the third lane ahead of where the taxi stands (re-pin on the same vehicle). Not k2: the chain
                // FindChain gives is the eastbound car-trap corridor, and since R1 #2 the pick-up is on the westbound lane beside it
                var ahead = new int[8];
                int nAhead = TransitMath.ChainAhead(g, veh.seg, -1, ahead), lanes = 0, destLane = -1;
                for (int i = 1; i < nAhead && lanes < 3; i++)
                {
                    var sg = g.segs[ahead[i]];
                    if (sg.connector || sys.Sim.Unleavable(ahead[i], IwTrafficSim.VType.Taxi)) continue;
                    lanes++;
                    if (sg.length > 30f) destLane = ahead[i];
                }
                if (destLane < 0) destLane = k2;
                Vector3 p2, d2; h = 0;
                g.Eval(destLane, 0.6f * g.segs[destLane].length, ref h, out p2, out d2);
                why = dir.SetDestinationPoint(p2 + new Vector3(-d2.z, 0f, d2.x) * 4f, "test_dest", "Test place");
                var ride1 = dir.Ride;
                Check("ride: a destination re-pins the same taxi (new ride, CarPassenger rebound, old ride ended), phase Riding",
                      why == null && ride1 != null && ride1 != ride0 && ride1.Veh == veh && pas.Ride == ride1 && pas.Active && ride0.State == IwRideState.Ended && dir.Phase == TaxiPhase.Riding && ride1.CabinListener,
                      (why ?? dir.Phase.ToString()) + "; chain " + g.segs[k0].id + (sys.Sim.CarTrap(k0) ? "(trap)" : "") + " " + g.segs[k1].id + (sys.Sim.CarTrap(k1) ? "(trap)" : "") + " " + g.segs[k2].id + (sys.Sim.CarTrap(k2) ? "(trap)" : "")
                      + ", pick-up lane " + (dir.PickupSeg >= 0 ? g.segs[dir.PickupSeg].id : "-") + ", taxi on " + g.segs[veh.seg].id + ", destination lane " + g.segs[destLane].id);
                if (why != null || ride1 == null) return;
                Check("ride: the meter starts with the pick-up fee (1,000 yen shown), sign 賃走 by day", dir.MeterRunning && dir.Fare == 1000 && taxi.Fare == 1000 && taxi.Sign == IwTaxiSign.Hired,
                      dir.Fare + " yen, sign " + taxi.Sign);
                clock = 23 * 60; dir.Tick(Dt);
                bool nightSign = taxi.Sign == IwTaxiSign.Night;
                clock = 18 * 60 + 41; dir.Tick(Dt);
                Check("ride: the sign shows 割増 from 22:00 and 賃走 again by day", nightSign && taxi.Sign == IwTaxiSign.Hired, nightSign + " / " + taxi.Sign);

                // review R2 #2: the stuck escape of the seated player only in free play, never under the pause menu or a running fade
                {
                    var tfd = dirGo.GetComponent<FtfScreenFade>();
                    SetStuck(ride1, true);
                    rig.game.SetMode(GameMode.Paused); dir.Tick(Dt);
                    bool pausedNo = !dir.Busy && !rig.game.CarTransition;
                    rig.game.SetMode(GameMode.Playing);
                    if (tfd != null) tfd.Alpha = 0.5f;
                    dir.Tick(Dt);
                    bool midFadeNo = !dir.Busy;
                    if (tfd != null) tfd.Alpha = 0f;
                    rig.game.CarTransition = true; dir.Tick(Dt);
                    bool transNo = !dir.Busy;
                    rig.game.CarTransition = false;
                    dir.Tick(Dt);
                    bool started = dir.Busy && rig.game.CarTransition && rig.game.Mode == GameMode.Scripted;
                    EndFadeByHand(dir);
                    SetStuck(ride1, false);
                    Check("ride: a stuck taxi with the player seated: no escape under the pause menu, mid-fade or in a get-in / get-out transition; in free play the fade starts (R2 #2)",
                          pausedNo && midFadeNo && transNo && started && dir.Phase == TaxiPhase.Riding && pas.Active,
                          "paused " + pausedNo + ", mid-fade " + midFadeNo + ", transition " + transNo + ", started " + started);
                }

                // ride on (no Release: the re-pin cleared the pick-up hold, IwTrafficSim.Pin -> ClearRide); count beeps, measure allocation
                int beeps0 = CountBeeps(au), startFare = dir.Fare;
                long alloc = 0; int measured = 0;
                for (t = 0f; t < 400f && dir.Phase == TaxiPhase.Riding; t += Dt)
                {
                    sys.StepForTests(Dt);
                    if (t > 1f && measured < 2000)
                    {
                        long a0 = GC.GetAllocatedBytesForCurrentThread();
                        dir.Tick(Dt);
                        alloc += GC.GetAllocatedBytesForCurrentThread() - a0; measured++;
                    }
                    else dir.Tick(Dt);
                    if (dir.Phase == TaxiPhase.Riding && measured == 300 && !said.Contains("stop_here_tried"))
                    {
                        said.Add("stop_here_tried");
                        int fBefore = dir.Fare;
                        string sh = dir.StopHere();
                        Check("ride: \"Stop here\" re-pins to the next legal kerb spot ahead (or says why not), the meter keeps counting",
                              (sh == null && dir.Ride != ride1 && dir.Ride.Veh == veh && pas.Ride == dir.Ride && dir.MeterRunning && dir.Fare >= fBefore) || sh == "almost there" || sh == "no place to stop ahead",
                              sh ?? "re-pinned");
                    }
                }
                Check("ride: 0 B allocated per TaxiDirector.Tick while riding", measured > 50 && alloc == 0, alloc + " B in " + measured + " frames");
                Check("ride: the taxi arrives (phase Arrived, meter stopped, fare on the meter)", dir.Phase == TaxiPhase.Arrived && !dir.MeterRunning && dir.Ride.AtStop && taxi.Fare == dir.Fare,
                      "after " + t.ToString("0.0") + " s: " + dir.Phase + ", " + dir.Fare + " yen");
                if (dir.Phase != TaxiPhase.Arrived) return;
                int beeps = CountBeeps(au) - beeps0;
                Check("ride: one Taxi_Meter_Beep per 100 yen step (fare - start = 100 x beeps)", dir.Fare - startFare == 100 * beeps && dir.Fare >= 1000, startFare + " -> " + dir.Fare + ", " + beeps + " beeps");

                var payHs = taxi.payHotspot.GetComponent<TransitHotspot>();
                Check("ride: at the kerb \"Pay\" can be used (seat-back screen), \"Get in\" cannot", payHs != null && dir.Allows(payHs) && !dir.Allows(doorHs), payHs != null);
                int fare = dir.Fare, payBeeps0 = au.PayBeeps;
                bool paid = dir.Pay();
                var ts = GameState.Data.transit;
                Check("ride: Pay saves the fare, time, from and to, adds taxi_receipt, Taxi_Pay_Beep, opens the door, phase Paid",
                      paid && GameState.HasItem(TransitMath.ReceiptItem) && ts.taxiFare == fare && ts.taxiFrom == dir.FromName && !string.IsNullOrEmpty(ts.taxiTo) && Mathf.FloorToInt(ts.taxiMinute) == Mathf.FloorToInt(clock)
                      && au.PayBeeps == payBeeps0 + 1 && dir.Phase == TaxiPhase.Paid && said.Contains("paid"),
                      ts.taxiFare + " yen (meter " + fare + "), " + ts.taxiFrom + " -> " + ts.taxiTo + ", " + dir.Phase + ", paid " + paid + ", item " + GameState.HasItem(TransitMath.ReceiptItem) + ", minute " + ts.taxiMinute.ToString("0.0") + " / " + clock.ToString("0.0") + ", shot " + au.LastShot);
                Check("ride: paying twice is refused", !dir.Pay(), "refused");
                string rt = ItemDatabase.TranscriptOf(TransitMath.ReceiptItem);
                Check("ride: the receipt shows this fare", rt.Contains("Fare: " + fare.ToString("#,0", System.Globalization.CultureInfo.InvariantCulture) + " yen"), rt.Replace("\n", " | "));

                var car = ride1.Rig != null ? dir.Ride.Rig.transform : taxi.transform;
                var lastRide = dir.Ride;
                dir.AlightNow();
                Vector3 local = car.InverseTransformPoint(gp.transform.position);
                Check("ride: getting out puts the player down on the kerb side (left of the taxi), seated state over, Interactor free, body box on",
                      !pas.Active && !rig.game.InCar && rig.it.restrictTo == null && local.x < -0.8f && taxi.bodyCollider.enabled, "local x " + local.x.ToString("0.00"));
                Check("ride: the ride ends: the taxi drives on as traffic (not pinned), 空車, meter blank, director idle",
                      lastRide.State == IwRideState.Ended && veh.active && !veh.pinned && taxi.Sign == IwTaxiSign.Vacant && taxi.Fare == -1 && dir.Phase == TaxiPhase.Idle && dir.Ride == null && sys.RideCount == 0,
                      lastRide.State + ", pinned " + veh.pinned + ", sign " + taxi.Sign + ", " + dir.Phase);
                string seq = string.Join(",", said.ToArray());
                Check("ride: state changes in order: called, requested, at_pickup, boarded, destination, paid", InOrder(said, "called", "requested", "at_pickup", "boarded", "destination", "paid") && !said.Contains("failed"), seq);

                // hail that taxi (no sim step in between: the far stand-in player would despawn free traffic)
                Vector3 eye = veh.pos - veh.fwd * 12f + Vector3.up * 1.6f;
                Vector3 fwd = (veh.pos + Vector3.up * 0.9f - eye).normalized;
                IwTaxiRig hailRig;
                var target = dir.FindHailTarget(eye, fwd, out hailRig);
                var far = dir.FindHailTarget(veh.pos - veh.fwd * 30f + Vector3.up * 1.6f, veh.fwd, out IwTaxiRig r2);
                var away = dir.FindHailTarget(eye, -fwd, out IwTaxiRig r3);
                Check("ride: hail: the free 空車 taxi in view within 25 m is found; not at 30 m, not behind", target == veh && hailRig == taxi && far == null && away == null,
                      (target != null) + " / " + (far != null) + " / " + (away != null));
                // review R2 #6: a wall between hides the taxi; a post that cuts only the centre ray (top below the roof ray) does not
                {
                    Vector3 c0 = veh.pos + Vector3.up * 0.9f, mid = Vector3.Lerp(eye, c0, 0.5f);
                    Vector3 flat = new Vector3(fwd.x, 0f, fwd.z).normalized;
                    var wallGo = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    wallGo.transform.SetPositionAndRotation(new Vector3(mid.x, veh.pos.y + 2f, mid.z), Quaternion.LookRotation(flat)); wallGo.transform.localScale = new Vector3(4f, 4f, 0.3f);
                    Physics.SyncTransforms();
                    var hidden = dir.FindHailTarget(eye, fwd, out IwTaxiRig r4);
                    UnityEngine.Object.DestroyImmediate(wallGo);
                    float centreAtMid = (eye.y + c0.y) * 0.5f - veh.pos.y, roofAtMid = (eye.y + veh.pos.y + TaxiDirector.RoofRay) * 0.5f - veh.pos.y;
                    float postH = (centreAtMid + roofAtMid) * 0.5f;
                    var postGo = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    postGo.transform.SetPositionAndRotation(new Vector3(mid.x, veh.pos.y + postH * 0.5f, mid.z), Quaternion.LookRotation(flat)); postGo.transform.localScale = new Vector3(0.15f, postH, 0.15f);
                    Physics.SyncTransforms();
                    var past = dir.FindHailTarget(eye, fwd, out IwTaxiRig r5);
                    UnityEngine.Object.DestroyImmediate(postGo);
                    Physics.SyncTransforms();
                    Check("ride: hail line of sight: a wall between hides the taxi; a post cutting only the centre ray does not (two rays, R2 #6)", hidden == null && past == veh,
                          (hidden != null) + " / " + (past != null) + ", post " + postH.ToString("0.00") + " m");
                }
                said.Clear();
                gp.transform.position = eye - Vector3.up * 1.6f; Physics.SyncTransforms();
                why = dir.Hail(veh, gp.transform.position);
                if (why == null)
                {
                    var hr = dir.Ride;
                    Check("ride: hail pins that taxi (PinVehicle) with one held kerb stop; it stays 空車 until hired; phase Approaching",
                          hr != null && hr.Veh == veh && veh.pinned && hr.Request.stops.Length == 1 && hr.Request.stops[0].kerb && hr.Request.stops[0].hold && taxi.Sign == IwTaxiSign.Vacant && dir.Phase == TaxiPhase.Approaching && said.Contains("hailed"),
                          dir.Phase);
                    float m0 = hr.RouteMetres;
                    // review R2 #2: stuck on its way to a player who is not in it: nothing while the taxi is in view (no fade, no
                    // scripted state); with the taxi and the pick-up out of view a silent jump to the pick-up
                    {
                        Vector3 look = veh.pos - gp.transform.position; look.y = 0f; look.Normalize();
                        SetStuck(hr, true);
                        gp.transform.rotation = Quaternion.LookRotation(look); Physics.SyncTransforms(); sys.StepForTests(0f);
                        bool seen = sys.Visible(veh.pos, 5f);
                        dir.Tick(Dt);
                        bool inViewNo = !dir.Busy && !rig.game.CarTransition && rig.game.Mode == GameMode.Playing && dir.Phase == TaxiPhase.Approaching && !said.Contains("unstuck") && hr.Stuck;
                        gp.transform.rotation = Quaternion.LookRotation(-look); Physics.SyncTransforms(); sys.StepForTests(0f);
                        Vector3 pick = hr.Request.stops[0].point;
                        bool unseen = !sys.Visible(veh.pos, 5f) && !sys.Visible(pick, 5f);
                        dir.Tick(Dt);
                        var tfd = dirGo.GetComponent<FtfScreenFade>();
                        bool silent = !dir.Busy && !rig.game.CarTransition && rig.game.Mode == GameMode.Playing && said.Contains("unstuck") && !hr.Stuck && (tfd == null || tfd.Alpha == 0f);
                        sys.StepForTests(Dt); dir.Tick(Dt);
                        Check("ride: a stuck hailed taxi on its way (the player not in it): nothing while it is in view; out of view it jumps to the pick-up silently, no fade (R2 #2)",
                              seen && inViewNo && unseen && silent && (dir.Phase == TaxiPhase.AtPickup || dir.Phase == TaxiPhase.Approaching),
                              "seen " + seen + ", in view: nothing " + inViewNo + ", unseen " + unseen + ", silent " + silent + ", " + dir.Phase);
                        gp.transform.rotation = Quaternion.LookRotation(look); Physics.SyncTransforms();
                    }
                    for (t = 0f; t < 120f && dir.Phase != TaxiPhase.AtPickup; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
                    float driven = hr.RouteLength - m0;
                    Check("ride: the hailed taxi stops at the kerb 25-100 m on (phase AtPickup)", dir.Phase == TaxiPhase.AtPickup && driven >= 20f && driven <= 110f, dir.Phase + ", " + driven.ToString("0.0") + " m");
                    dir.Cancel();
                    Check("ride: Cancel gives the taxi back to traffic (not pinned, 空車), director idle", !veh.pinned && taxi.Sign == IwTaxiSign.Vacant && dir.Phase == TaxiPhase.Idle && sys.RideCount == 0, dir.Phase);
                }
                else Check("ride: hail found no legal kerb stop ahead (allowed only as \"no place to stop ahead\")", why == "no place to stop ahead", why);
                Check("ride: hailing a pinned or missing vehicle is refused", dir.Hail(null, Vector3.zero) != null, "refused");
                CorridorCall(sys, dir, g, gp, pas, said);
                TaxiManners(sys, dir, rig.game, gp, pas, said, stand, v => clock = v);
                TaxiSeams(sys, dir, rig, pas, said, stand, v => clock = v);      // FR S
            }
            finally
            {
                TransitCommon.SimulatedPressFrame = -1; GameRoot.UiConsumedFrame = -1;
                TaxiDirector.Changed -= onChanged;
                IwTrafficSystem.PlayerInSim = true;
                if (pas != null && pas.Active) pas.Alight(gp.transform.position, gp.Yaw);
                if (dirGo != null) UnityEngine.Object.DestroyImmediate(dirGo);
                if (trafficRoot != null) UnityEngine.Object.DestroyImmediate(trafficRoot);
                UnityEngine.Object.DestroyImmediate(kei); UnityEngine.Object.DestroyImmediate(taxiT); UnityEngine.Object.DestroyImmediate(dummy);
            }
        }

        /// <summary>A taxi called by a player on the eastbound car-trap corridor to the museum, which only that corridor leads to: it stops on a lane
        /// it can drive there from (FR-40; before, on a lane it could leave, from where the museum was "No route there"), spawns out of view
        /// 25 m off or farther, drives there, and is taken away afterwards.</summary>
        static void CorridorCall(IwTrafficSystem sys, TaxiDirector dir, IwLaneGraph g, GamePlayer gp, CarPassenger pas, List<string> said)
        {
            if (dir.Phase != TaxiPhase.Idle) dir.Cancel();
            var sim = sys.Sim;
            // every taxi destination has a kerb spot a taxi reaches from somewhere in town: the planner from every lane a taxi can leave
            {
                var placesF = JsonUtility.FromJson<PlacesFile>(AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath).text);
                float halfT = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f;
                var buf = new int[IwTrafficSim.MaxRoute]; var cs = new int[8]; var css = new float[8]; var csc = new float[8];
                string res = ""; int reachable = 0;
                foreach (var w in new[] { "home", "cafe", "shrine", "museum", "konbini" })
                {
                    var pl = placesF.places.FirstOrDefault(x => x != null && x.id == w);
                    if (pl == null) { res += " " + w + ":missing"; continue; }
                    var tgt = new Vector3(pl.routeX, 0f, pl.routeZ);
                    string hit = null;
                    int n = TransitMath.SpotsNear(g, tgt, dir.destSearch * 2f, halfT, dir.noStopZones, dir.noStopRadius, dir.noStopZones.Length, cs, css, csc);
                    for (int kk = 0; kk < g.SegCount && hit == null; kk++)
                    {
                        if (g.segs[kk].connector || !IwTrafficSim.Fits(IwTrafficSim.VType.Taxi, g.segs[kk].box) || sim.Unleavable(kk, IwTrafficSim.VType.Taxi)) continue;
                        for (int i = 0; i < n && hit == null; i++) { float m; if (sys.Planner.Plan(IwTrafficSim.VType.Taxi, kk, 1f, cs[i], css[i], buf, out m) > 0) hit = g.segs[cs[i]].id + (sim.Unleavable(cs[i], IwTrafficSim.VType.Taxi) ? " (corridor)" : ""); }
                    }
                    if (hit != null) reachable++;
                    res += " " + w + ":" + (hit ?? "none");
                }
                Check("ride: every taxi destination has a kerb spot a taxi from somewhere in town can drive to (lanes it can leave)", reachable == 5, res);
            }
            int trap = LongestTrapLane(g, sim);
            if (trap < 0) { Check("ride: corridor call: a car-trap lane", false, "none"); return; }
            int h = 0; Vector3 p, d;
            g.Eval(trap, 0.5f * g.segs[trap].length, ref h, out p, out d);
            Vector3 stand = p + new Vector3(-d.z, 0f, d.x) * 4f;
            gp.transform.position = stand; Physics.SyncTransforms();
            said.Clear();
            string why = dir.Call("museum");
            SendCalled(sys, dir, gp);
            var r = dir.Ride;
            int stopSeg = r != null && r.Veh != null && r.Veh.stopCount > 0 ? r.Veh.route[r.Veh.stops[0].routeIdx] : -1;
            float spawnD = r != null && r.Veh != null ? Flat(r.Veh.pos - gp.transform.position) : 0f;
            Check("ride: corridor call: a taxi to the museum called from the car-trap corridor (" + g.segs[trap].id + ") comes, spawned out of view 25 m off or farther (strict)",
                  why == null && r != null && stopSeg >= 0 && r.Request.strictSpawn && r.Request.spawnMin == TaxiDirector.CallSpawnMin && spawnD >= 24f,
                  (why ?? "called") + ", " + dir.Phase + (stopSeg >= 0 ? ", stop on " + g.segs[stopSeg].id : "") + ", spawned " + spawnD.ToString("0") + " m away" + PickupDiag(sys, dir, g, stand));
            if (r == null) { dir.Cancel(); return; }
            float t = 0f;
            for (; t < 300f && dir.Phase != TaxiPhase.AtPickup; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            if (dir.Phase != TaxiPhase.AtPickup) { Check("ride: corridor call: the taxi reaches the pick-up", false, "after " + t.ToString("0") + " s: " + dir.Phase); dir.Cancel(); return; }
            bool boarded = dir.BoardNow();
            var ids = new string[TransitMenu.MaxRows]; var texts = new string[TransitMenu.MaxRows];
            int nOpt = boarded ? dir.BuildOptions(ids, texts) : 0;
            string dest = boarded ? dir.SetDestination("museum") : "not boarded", destName = "museum";
            Check("ride: corridor call: the place asked for is in the list", Array.IndexOf(ids, "museum", 0, nOpt) >= 0, string.Join(" | ", texts, 0, nOpt));
            var mr = dir.Ride;
            Check("ride: corridor call: after boarding, the taxi has a route there (re-pinned, riding)",
                  boarded && dest == null && dir.Phase == TaxiPhase.Riding && pas.Ride == dir.Ride, dest ?? destName);
            if (dest != null) { dir.Cancel(); return; }
            for (t = 0f; t < 400f && dir.Phase == TaxiPhase.Riding; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            bool arrived = dir.Phase == TaxiPhase.Arrived && dir.Pay();
            var veh = mr.Veh; var body = sys.RigOf(veh);
            if (arrived) dir.AlightNow(); else dir.Cancel();
            bool trapped = veh.active && sim.Unleavable(veh.seg, IwTrafficSim.VType.Taxi);
            Check("ride: corridor call: at " + destName + ", paid and out; a taxi left on the corridor (only) is marked to be taken away out of view (it cannot drive on)",
                  arrived && !pas.Active && dir.Phase == TaxiPhase.Idle && sys.RideCount == 0 && dir.RemovesTaxiLater == trapped, "arrived " + arrived + ", on " + g.segs[veh.seg].id + ", trapped " + trapped + ", marked " + dir.RemovesTaxiLater);
            if (trapped)
            {
                Vector3 awayDir = (gp.transform.position - veh.pos); awayDir.y = 0f; awayDir = awayDir.sqrMagnitude > 0.01f ? awayDir.normalized : Vector3.forward;
                gp.transform.SetPositionAndRotation(veh.pos + awayDir * 150f, Quaternion.LookRotation(awayDir)); Physics.SyncTransforms();   // the player walks away, back to the taxi
                for (t = 0f; t < 30f && veh.active && sys.RigOf(veh) == body; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
                Check("ride: corridor call: out of view and more than 60 m away, the stranded taxi is removed (not left queuing at the kei-only exit)", !veh.active || sys.RigOf(veh) != body, "after " + t.ToString("0.0") + " s");
            }
        }

        /// <summary>What a called taxi says and when it leaves (FR-41), "Stop here" where no place is near (FR-43), a receipt after midnight
        /// (05-9), whose Scripted mode a fade gives back (FR-45). stand: beside the westbound museum lane, whose taxis reach the konbini.</summary>
        static void TaxiManners(IwTrafficSystem sys, TaxiDirector dir, GameRoot root, GamePlayer gp, CarPassenger pas, List<string> said, Vector3 stand, Action<float> setClock)
        {
            Action<string> line = v => SetStatic(typeof(TransitCommon), "LastLine", v);
            Action fresh = () => { if (dir.Phase != TaxiPhase.Idle) dir.Cancel(); IwTrafficTests.ClearTraffic(sys); dir.Tick(Dt); gp.transform.position = stand; Physics.SyncTransforms(); sys.StepForTests(0f); said.Clear(); line(null); };
            Vector3 at;

            fresh();
            var places = JsonUtility.FromJson<PlacesFile>(dir.placesJson.text);
            var kon = places.places.First(p => p.id == "konbini");
            gp.transform.position = new Vector3(kon.routeX, 0f, kon.routeZ) + new Vector3(8f, 0f, 0f);
            string near = dir.Call("konbini");
            Check("ride: a place next door: said at once (\"" + TaxiDirector.TClose + "\"), no taxi on its way", near != null && dir.Phase == TaxiPhase.Idle && TransitCommon.LastLine == TaxiDirector.TClose, near + ", " + TransitCommon.LastLine);

            fresh();
            bool called = dir.Call("konbini") == null, hidden = !dir.PickupAt(out at), off = dir.CancelCall();
            Check("ride: a call can be called off while the taxi is awaited (\"" + TaxiDirector.TCancelled + "\"), once; no pick-up on the map before the taxi is on its way",
                  called && hidden && off && dir.Phase == TaxiPhase.Idle && TransitCommon.LastLine == TaxiDirector.TCancelled && !dir.CancelCall(), TransitCommon.LastLine);

            fresh();
            dir.Call("konbini"); bool sent = SendCalled(sys, dir, gp);
            string coming = TransitCommon.LastLine; bool known = dir.PickupAt(out at);
            Check("ride: on its way: the player is told where to look and the map knows the pick-up, within 95 m", sent && coming == TaxiDirector.TComing && known && Flat(at - stand) <= 95f, sent + ", " + coming + ", " + Flat(at - stand).ToString("0") + " m");
            if (!sent) { dir.Cancel(); return; }
            for (float t = 0f; t < 300f && dir.Phase != TaxiPhase.AtPickup; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            Check("ride: \"" + TaxiDirector.THere + "\" when it stands at the pick-up", dir.Phase == TaxiPhase.AtPickup && TransitCommon.LastLine == TaxiDirector.THere, dir.Phase + ", " + TransitCommon.LastLine);
            if (dir.Phase != TaxiPhase.AtPickup) { dir.Cancel(); return; }
            line(null);
            Vector3 door = dir.Rig.door != null ? dir.Rig.door.position : dir.Rig.transform.position, kerb = (stand - at).normalized;
            gp.transform.position = new Vector3(door.x, 0f, door.z) + kerb * 1.5f;
            for (int i = 0; i < 150; i++) dir.Tick(1f);
            bool waits = dir.Phase == TaxiPhase.AtPickup;
            gp.transform.position = new Vector3(door.x, 0f, door.z) + kerb * 10f;
            for (int i = 0; i < 80; i++) dir.Tick(1f);
            bool still = dir.Phase == TaxiPhase.AtPickup && TransitCommon.LastLine == null;
            for (int i = 0; i < 20; i++) dir.Tick(1f);
            Check("ride: it waits as long as the player is by its door, and leaves 90 s after they went (10 m off is not \"by the door\"), saying so (FR-41)",
                  waits && still && dir.Phase == TaxiPhase.Idle && TransitCommon.LastLine == TaxiDirector.TLeft, "by the door " + waits + ", 80 s " + still + ", then " + dir.Phase + ", " + TransitCommon.LastLine);

            // somebody who stands by the door and never gets in (FR-133; before it, the taxi stood there for good)
            fresh();
            dir.Call("konbini"); sent = SendCalled(sys, dir, gp);
            for (float t = 0f; t < 300f && dir.Phase == TaxiPhase.Approaching; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            line(null); door = dir.Rig != null && dir.Rig.door != null ? dir.Rig.door.position : stand;
            gp.transform.position = new Vector3(door.x, 0f, door.z) + kerb * 1.5f;
            for (int i = 0; i < 280; i++) dir.Tick(1f);
            waits = dir.Phase == TaxiPhase.AtPickup;
            for (int i = 0; i < 40; i++) dir.Tick(1f);
            Check("ride: a player who only stands by its door keeps it for " + TaxiDirector.PickupMost + " s, not for good", sent && waits && dir.Phase == TaxiPhase.Idle && TransitCommon.LastLine == TaxiDirector.TLeft, "after 280 s waiting " + waits + ", after 320 s " + dir.Phase + ", " + TransitCommon.LastLine);

            fresh();
            dir.Call("konbini"); sent = SendCalled(sys, dir, gp); line(null);
            gp.transform.position = stand + new Vector3(300f, 0f, 0f); dir.Tick(Dt);
            bool walked = dir.Phase == TaxiPhase.Idle && TransitCommon.LastLine == TaxiDirector.TLeft;
            fresh();
            dir.Call("konbini"); bool sent2 = SendCalled(sys, dir, gp); line(null);
            CallHidden(dir, "OnReset");
            Check("ride: walking 300 m away gives it up with the same line; a load ends it without a word", sent && walked && sent2 && dir.Phase == TaxiPhase.Idle && TransitCommon.LastLine == null, walked + ", " + sent2 + ", " + TransitCommon.LastLine);

            // ---- a ride with "Stop here" pressed where nothing legal is near, paid half an hour past midnight
            fresh();
            dir.Call("konbini"); sent = SendCalled(sys, dir, gp);
            for (float t = 0f; t < 300f && dir.Phase == TaxiPhase.Approaching; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            var ids = new string[TransitMenu.MaxRows]; var texts = new string[TransitMenu.MaxRows];
            bool on = sent && dir.BoardNow(); int n = on ? dir.BuildOptions(ids, texts) : 0;
            string dead = "";
            for (int i = 0; i < n; i++) if (ids[i].Length > 0 && dir.SetDestination(ids[i]) != null) dead += " " + ids[i];
            Check("ride: every row of the list has a route from where the taxi stands (FR-40: no \"No route there\"), the place asked for is one", on && dead.Length == 0 && Array.IndexOf(ids, "konbini", 0, n) >= 0, string.Join(" | ", texts, 0, n) + dead);
            string go = on ? dir.SetDestination("konbini") : "not boarded";
            if (go != null) { Check("ride: to the konbini", false, go); dir.Cancel(); return; }
            for (float t = 0f; t < 3f; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            float maxA = dir.stopHereMax; dir.stopHereMax = 1f; line(null);                 // no legal place near
            CallHidden(dir, "AskStop"); for (int i = 0; i < 60; i++) { sys.StepForTests(Dt); dir.Tick(Dt); }
            bool wish = dir.WantsStop && TransitCommon.LastLine == TaxiDirector.TNextSpot && !said.Contains("stop_here") && dir.Phase == TaxiPhase.Riding;
            dir.stopHereMax = maxA;
            float w = 0f; for (; w < 60f && !said.Contains("stop_here"); w += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            Check("ride: \"Stop here\" where no legal place is near answers \"" + TaxiDirector.TNextSpot + "\" and stops at the first one that comes (FR-43)", wish && said.Contains("stop_here") && !dir.WantsStop, "wish " + wish + ", re-pinned after " + w.ToString("0.0") + " s");
            for (float t = 0f; t < 300f && dir.Phase == TaxiPhase.Riding; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            setClock(1440f + 30f);
            bool paid = dir.Pay(); var ts = GameState.Data.transit; string rt = ItemDatabase.TranscriptOf(TransitMath.ReceiptItem);
            Check("ride: paid at 00:30 the receipt has the new day's date (05-9)", paid && ts.taxiDay == GameState.Data.dayIndex + 1 && rt.Contains(TransitMath.DayText(GameState.Data.dayIndex + 1)) && rt.Contains("00:30"), rt.Replace("\n", " | "));
            setClock(18f * 60f + 40f);
            if (paid) dir.AlightNow(); else dir.Cancel();

            root.SetMode(GameMode.Scripted);
            TransitCommon.BeginScripted(true); TransitCommon.BeginScripted(false);
            bool kept = root.Mode == GameMode.Scripted;
            root.SetMode(GameMode.Playing);
            TransitCommon.BeginScripted(true); bool took = root.Mode == GameMode.Scripted; TransitCommon.BeginScripted(false);
            bool gave = root.Mode == GameMode.Playing;
            TransitCommon.BeginScripted(true); TransitCommon.ForgetScripted(); TransitCommon.BeginScripted(false);
            Check("ride: a get-in fade gives back the Scripted mode it took, never someone else's or one a load has set (01-13, FR-45)", kept && took && gave && root.Mode == GameMode.Scripted && !root.CarTransition, kept + ", " + took + ", " + gave + ", " + root.Mode);
            root.SetMode(GameMode.Playing);
        }

        // ================================================================== put-down (review R1 #12)

        static void TestPutDown()
        {
            var root = new GameObject("PutDownTest");
            try
            {
                Vector3 o = new Vector3(5000f, 0f, 5000f);                            // far from anything else in the scene
                var ground = GameObject.CreatePrimitive(PrimitiveType.Cube); ground.transform.SetParent(root.transform, false);
                ground.transform.position = o + new Vector3(0f, -0.5f, 0f); ground.transform.localScale = new Vector3(20f, 1f, 20f);
                var bench = GameObject.CreatePrimitive(PrimitiveType.Cube); bench.transform.SetParent(root.transform, false);
                bench.transform.position = o + new Vector3(0f, 0.23f, 0f); bench.transform.localScale = new Vector3(1.2f, 0.46f, 0.38f);
                var wall = GameObject.CreatePrimitive(PrimitiveType.Cube); wall.transform.SetParent(root.transform, false);
                wall.transform.position = o + new Vector3(3f, 1.5f, 0f); wall.transform.localScale = new Vector3(0.3f, 3f, 3f);
                Physics.SyncTransforms();
                Vector3 onBench = TransitCommon.Ground(o);
                var cand = new[] { o, o + new Vector3(3f, 0f, 0f) };                   // on the bench, inside the wall
                bool free;
                Vector3 at = TransitCommon.FreeSpot(cand, 2, null, null, out free);
                Check("put-down: the ground under a bench is the pavement, not the bench top (hits > 0.4 m above are props)", Mathf.Abs(onBench.y) < 0.01f, onBench.y.ToString("0.00"));
                Check("put-down: with every candidate blocked (bench, wall) a free spot is found on a ring around them, on the ground, clear of both",
                      free && TransitCommon.Free(at, null, null) && Mathf.Abs(at.y) < 0.01f && (at - o).magnitude <= 1.5f, at - o);
            }
            finally { UnityEngine.Object.DestroyImmediate(root); }
            PutDownByBody(IwTrafficSim.VType.Taxi);
            PutDownByBody(IwTrafficSim.VType.Bus);
        }

        /// <summary>Review R2 #1: the real taxi / bus body (IwWorldBuilder's prefab) with its collider off, as while the player sits in it,
        /// on a narrow lane between two walls, with something on every candidate: the taxi's four CarMath.ExitCandidates (a car behind,
        /// a post at the front one) and the bus's single stuck forced-out candidate (its exit point). The ring must not stand the player
        /// inside the body (the old ring started at +z and took the first point the off collider let through, about 3 of 8 inside it).</summary>
        static void PutDownByBody(IwTrafficSim.VType type)
        {
            string label = type == IwTrafficSim.VType.Taxi ? "taxi" : "bus";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldBuilder.TrafficGenDir + "/" + IwWorldBuilder.VehicleFbx[(int)type] + ".prefab");
            if (prefab == null) { Check("put-down: the real " + label + " prefab", false, IwWorldBuilder.VehicleFbx[(int)type]); return; }
            var root = new GameObject("PutDownBodyTest_" + label);
            GameObject veh = null;
            try
            {
                Vector3 o = new Vector3(6000f, 0f, type == IwTrafficSim.VType.Taxi ? 6000f : 6100f);
                var pose = Quaternion.Euler(0f, 30f, 0f);                            // not axis-aligned: the box is tested in vehicle axes
                root.transform.SetPositionAndRotation(o, pose);
                veh = (GameObject)UnityEngine.Object.Instantiate(prefab, o, pose);
                var vr = veh.GetComponent<IwVehicleRig>();
                Collider body = vr != null && vr.taxi != null ? vr.taxi.bodyCollider : vr != null && vr.bus != null ? vr.bus.bodyCollider : null;
                if (vr == null || body == null) { Check("put-down: " + label + " prefab has IwVehicleRig and its body collider", false, (vr != null) + " / " + (body != null)); return; }
                body.enabled = false;                                                 // SetBodySolid(false): the player sits inside
                float hw = vr.width * 0.5f, hl = vr.length * 0.5f;
                Action<Vector3, Vector3> box = (c, size) =>
                {
                    var b = GameObject.CreatePrimitive(PrimitiveType.Cube); b.transform.SetParent(root.transform, false);
                    b.transform.localPosition = c; b.transform.localRotation = Quaternion.identity; b.transform.localScale = size;
                };
                box(new Vector3(0f, -0.5f, 0f), new Vector3(30f, 1f, 30f));          // the road
                Vector3[] local; int n;
                if (type == IwTrafficSim.VType.Taxi)
                {
                    // walls 0.4 m from the body on both sides (along the body and 0.4 m past its front), a car behind, a post at the front exit
                    float face = hw + 0.4f, z0 = -hl - 1.4f, z1 = hl + 0.4f;
                    box(new Vector3(-face - 0.5f, 1.5f, (z0 + z1) * 0.5f), new Vector3(1f, 3f, z1 - z0));
                    box(new Vector3(face + 0.5f, 1.5f, (z0 + z1) * 0.5f), new Vector3(1f, 3f, z1 - z0));
                    box(new Vector3(0f, 0.75f, -hl - 2.1f), new Vector3(face * 2f, 1.5f, 2f));
                    var seat = vr.taxi.RearSeat;
                    Vector3 exitL = seat != null ? seat.exitLocal : new Vector3(-1.35f, 0f, -1.1f);
                    local = new Vector3[4]; n = CarMath.ExitCandidates(exitL, vr.length, local);
                    box(local[3] + new Vector3(0f, 1f, 0f), new Vector3(0.3f, 2f, 0.3f));
                }
                else
                {
                    // the kerb-side wall 0.46 m from the body (the exit point inside it), along the body and 0.1 m past the exit point
                    Vector3 exitP = vr.bus.exitPoint != null ? veh.transform.InverseTransformPoint(vr.bus.exitPoint.position) : new Vector3(-1.79f, 0f, 2.885f);
                    float face = hw + 0.46f, z0 = -hl - 0.5f, z1 = exitP.z + 0.7f;
                    box(new Vector3(-face - 0.5f, 1.5f, (z0 + z1) * 0.5f), new Vector3(1f, 3f, z1 - z0));
                    local = new[] { exitP }; n = 1;
                }
                Physics.SyncTransforms();
                var cand = new Vector3[n];
                for (int i = 0; i < n; i++) cand[i] = veh.transform.TransformPoint(local[i]);
                int blocked = 0;
                for (int i = 0; i < n; i++) if (!TransitCommon.Free(TransitCommon.Ground(cand[i]), veh.transform, null)) blocked++;
                bool free;
                Vector3 at = TransitCommon.FreeSpot(cand, n, veh.transform, null, out free);
                bool inside = TransitCommon.InsideBody(at, veh.transform);
                Vector3 lr = veh.transform.InverseTransformPoint(at);
                // on the lane side of the walls, not through one (the taxi's lane lies between them, the bus's kerb wall is on its left)
                bool laneSide = type == IwTrafficSim.VType.Taxi ? Mathf.Abs(lr.x) < hw + 0.4f : (lr.x > -hw - 0.46f || lr.z > hl + 0.2f);
                body.enabled = true; Physics.SyncTransforms();                        // SetBodySolid(true) after the put-down
                bool clear = TransitCommon.Free(at, null, null);
                Vector3 l = veh.transform.InverseTransformPoint(at);
                Check("put-down: " + label + " on a narrow lane, every candidate blocked, body collider off: the ring finds a spot outside the body (clear of it once it is solid again), not through a wall, on the ground (R2 #1)",
                      blocked == n && free && !inside && clear && laneSide && Mathf.Abs(at.y - o.y) < 0.01f,
                      blocked + "/" + n + " blocked, free " + free + ", local " + l.ToString("0.00") + ", inside " + inside + ", clear " + clear + ", lane side " + laneSide);
            }
            finally { if (veh != null) UnityEngine.Object.DestroyImmediate(veh); UnityEngine.Object.DestroyImmediate(root); }
        }

        // ================================================================== a whole bus ride (review R1 #4)

        static Vector3 Away(IwBusStop pole)
        {
            Vector3 h = pole.HeadingVector, a = pole.transform.position - pole.stopPoint; a.y = 0f;
            a -= h * Vector3.Dot(a, h);
            if (a.sqrMagnitude < 0.01f) a = new Vector3(-h.z, 0f, h.x);
            return a.normalized;
        }

        static void CallHidden(object o, string method)
        {
            var mi = o.GetType().GetMethod(method, System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);
            if (mi != null) mi.Invoke(o, null);
        }

        /// <summary>Edit mode runs no coroutine past its first yield: stops a director's fade and clears its busy flag and the scripted state.</summary>
        static void EndFadeByHand(MonoBehaviour dir)
        {
            dir.StopAllCoroutines();
            var bf = dir.GetType().GetField("busy", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
            if (bf != null) bf.SetValue(dir, false);
            TransitCommon.BeginScripted(false);
            var fd = dir.GetComponent<FtfScreenFade>(); if (fd != null) fd.Alpha = 0f;
        }

        static void SetStuck(IwRide r, bool v)
        {
            var pi = typeof(IwRide).GetProperty("Stuck");
            var set = pi != null ? pi.GetSetMethod(true) : null;
            if (set != null) set.Invoke(r, new object[] { v });
        }

        static IwBusSystem.Bus BusOfDir(IwBusSystem s, int dir)
        {
            for (int i = 0; i < s.ActiveCount; i++) { var b = s.ActiveBus(i); if (b != null && b.Dir == dir) return b; }
            return null;
        }

        /// <summary>Steps the bus system (and the director) until cond or maxSeconds; returns the seconds stepped.</summary>
        static float StepBus(IwBusSystem bs, BusDirector dir, Func<bool> cond, float maxSeconds, ref float clock)
        {
            float t = 0f;
            for (; t < maxSeconds && !cond(); t += Dt) { bs.StepForTests(Dt); clock = bs.MinuteOfDay; dir.Tick(Dt); }
            return t;
        }

        static void CheckPutDown(string name, IwBusStop pole, GamePlayer gp)
        {
            Vector3 feet = gp.transform.position;
            float side = Vector3.Dot(feet - pole.stopPoint, Away(pole));
            float toPole = new Vector2(feet.x - pole.transform.position.x, feet.z - pole.transform.position.z).magnitude;
            bool free = TransitCommon.Free(feet, null, gp.transform);
            Check(name + ": put down at " + pole.name + " on the pavement (more than 2 m from the lane on the pole's side, within 3 m of the pole), clear of the pole, the bench and the bus, on the ground (not on the bench)",
                  side > 2f && toPole < 3f && free && feet.y < pole.transform.position.y + 0.3f, "side " + side.ToString("0.00") + " m, pole " + toPole.ToString("0.00") + " m, free " + free + ", y " + feet.y.ToString("0.00"));
        }

        static void TestBusRide()
        {
            var rig = GameplayTests.BuildScene();
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            var tta = AssetDatabase.LoadAssetAtPath<TextAsset>(IwWorldBuilder.BusTimetablePath);
            if (g == null || tta == null || !File.Exists(IwWorldBuilder.TransitLayoutPath)) { Check("bus ride: lane graph, timetable, transit layout", false, (g != null) + " / " + (tta != null)); return; }
            SetStatic(typeof(GameRoot), "I", rig.game);
            SetStatic(typeof(SaveSystem), "Instance", rig.save);
            GameState.NewGame("day", 9 * 60);
            rig.game.SetMode(GameMode.Playing);
            GameInput.Ensure();
            var gp = rig.player;
            var pas = GameAssembler.AddCarPassenger(gp.gameObject, gp);
            float clock = 9 * 60;
            IwTownClock.Source = () => clock;
            int savedDay = IwCalendar.ForcedDayIndex;
            IwCalendar.ForcedDayIndex = 0;                                      // Friday 15 Aug 2025: service
            var dummy = new GameObject("TransitBusTestTrafficPlayer"); dummy.transform.position = new Vector3(-5000f, 0f, -5000f);
            GameObject trafficRoot = null, busGo = null, dirGo = null;
            var poleGos = new List<GameObject>();
            var said = new List<string>();
            Action<string> onChanged = w => said.Add(w);
            BusDirector.Changed += onChanged;
            BusDirector dir = null;
            try
            {
                IwTrafficSystem.Player = dummy.transform; IwTrafficSystem.PlayerMode = TlPlayerMode.Walking; IwTrafficSystem.PlayerInSim = true;
                trafficRoot = new GameObject("TransitBusTestTraffic");
                var sys = trafficRoot.AddComponent<IwTrafficSystem>();
                sys.graph = g; sys.manualSpawn = true; sys.seed = 515;
                sys.types = new IwTrafficSystem.TypeEntry[IwTrafficSim.TypeCount];
                for (int t = 0; t < IwTrafficSim.TypeCount; t++)
                    sys.types[t] = new IwTrafficSystem.TypeEntry { name = IwWorldBuilder.VehicleFbx[t], prefab = AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldBuilder.TrafficGenDir + "/" + IwWorldBuilder.VehicleFbx[t] + ".prefab"), pool = t == (int)IwTrafficSim.VType.Bus ? 2 : 1 };
                if (sys.types.Any(e => e.prefab == null)) { Check("bus ride: the 10 vehicle prefabs", false, sys.types.Count(e => e.prefab != null) + " of 10"); return; }
                sys.rideBodyPrefabs = new GameObject[0];
                sys.Setup();

                // the poles as IwWorldBuilder.Transit places them: the real prefabs with their colliders (pole, bench)
                var tl = J.O(J.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath)));
                var poles = new List<IwBusStop>();
                int colliders = 0;
                foreach (var p in J.A(tl, "poles").Select(J.O))
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldBuilder.TransitGenDir + "/" + J.S(p, "kit") + ".prefab");
                    var go = prefab != null ? (GameObject)PrefabUtility.InstantiatePrefab(prefab) : new GameObject();
                    go.name = J.S(p, "id"); poleGos.Add(go);
                    var pos = J.V3(J.Get(p, "pos")).Value;
                    go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, IwWorldConfig.KitRootYaw(J.F(p, "facing")), 0f));
                    var bs = go.AddComponent<IwBusStop>();
                    bs.stopId = J.S(p, "stop"); bs.dir = (int)J.F(p, "dir"); bs.busHeading = J.F(p, "busHeading");
                    var sp = J.V3(J.Get(p, "stopPoint")).Value; sp.y = pos.y; bs.stopPoint = sp;
                    bs.bench = J.B(p, "bench");
                    colliders += go.GetComponents<Collider>().Length;
                    poles.Add(bs);
                }
                Physics.SyncTransforms();
                Check("bus ride: the 4 pole prefabs with their colliders (4 poles + the bench at 本町三丁目)", poles.Count == 4 && colliders >= 5, poles.Count + " poles, " + colliders + " colliders");

                // the timetable plates can be read (05-13, FR-48): a look at the plate from the pavement finds it, the times are the pole's own
                dirGo = new GameObject("TransitBusTest");
                {
                    int plates = GameAssembler.BuildBusTimetables(dirGo.transform, poles.ToArray(), tta);
                    Physics.SyncTransforms();
                    string wrong = "";
                    foreach (var pole in poles)
                    {
                        RaycastHit hit; Inspectable ins = null;
                        if (Physics.Raycast(pole.transform.TransformPoint(new Vector3(0f, 1.6f, -1.3f)), pole.transform.forward, out hit, 2f, ~(1 << 2), QueryTriggerInteraction.Collide)) ins = hit.collider.GetComponent<Inspectable>();
                        string last = pole.stopId == "museum" ? (pole.dir == 0 ? "18:17" : "17:46") : (pole.dir == 0 ? "18:18" : "17:45");
                        bool setDown = pole.stopId == "museum" ? pole.dir == 1 : pole.dir == 0;
                        var sheet = ins != null ? ins.GetComponentInChildren<MeshRenderer>(true) : null;
                        if (ins == null || ins.Prompt != "Read" || !ins.CanInteract || !ins.transcript.Contains(last) || ins.transcript.Contains("Set-down only") != setDown || ins.CaptureState() != null
                            || sheet == null || sheet.enabled || sheet.sharedMaterial == null || !sheet.sharedMaterial.name.EndsWith(pole.stopId + "_" + pole.dir)) wrong += " " + pole.name;
                    }
                    Check("bus ride: each of the 4 poles has a readable timetable at its plate (prompt Read, its own sheet and last bus, 18:17 at the museum; the two last poles say set-down only)", plates == 4 && wrong.Length == 0, plates + " plates" + wrong);
                }

                busGo = new GameObject("TransitBusTestSystem");
                var bsys = busGo.AddComponent<IwBusSystem>();
                bsys.timetable = tta; bsys.poles = poles.ToArray(); bsys.traffic = sys; bsys.autoSchedule = false;
                var au = GameAssembler.WireTransitAudio(dirGo); CallHidden(au, "Awake");
                bsys.idleLoop = au.busIdle;
                bsys.Setup();
                dir = dirGo.AddComponent<BusDirector>();
                dir.sound = au; dir.busTimetable = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.BusTimetableJsonPath);
                dir.EnsureInit();
                CallHidden(dir, "OnEnable");                                     // edit mode runs no OnEnable: the bus events
                dir.AddHotspots();

                // ---- ride A: dir 0 from the first core pole to the last, IC card, stop button
                var pA = bsys.CorePole(0, 0); var pAEnd = bsys.CorePole(0, 1);
                Vector3 away = Away(pA);
                gp.transform.position = pA.transform.position + away * 0.6f; Physics.SyncTransforms();
                sys.StepForTests(0f);                                              // the view (camera, frustum) as every game frame has it
                float mA = bsys.Timetable.Stop(pA.stopId).departures[0].minutes[0];
                bool startedA = bsys.ForceRunForTests(0, mA - bsys.leadSeconds / 60f);
                var b = BusOfDir(bsys, 0);
                Check("bus ride: a dir 0 run starts (strict spawn: out of view, more than 60 m away; R1 #9)", startedA && b != null && b.Ride != null && b.Ride.Request.strictSpawn, startedA);
                if (b == null) return;
                float tw = StepBus(bsys, dir, () => b.AtPole == pA && b.DoorsOpen, 180f, ref clock);
                Check("bus ride: the bus stands at " + pA.name + " with its doors open", b.AtPole == pA && b.DoorsOpen, "after " + tw.ToString("0.0") + " s");
                if (b.AtPole != pA) return;
                Vector3 door = b.Rig.boardHotspot != null ? b.Rig.boardHotspot.transform.position : b.Rig.transform.position;
                gp.transform.position = new Vector3(door.x, pA.transform.position.y, door.z) + away * 1.5f; Physics.SyncTransforms();
                dir.Tick(Dt);
                Check("bus ride: standing by the middle door, \"Get on\" is offered (prompt fallback)", dir.PromptNow == BusDirector.PGetOn && rig.it.RidePrompt == BusDirector.PGetOn, dir.PromptNow ?? "none");
                bsys.HoldDoors(b, true);                                          // as BoardRoutine: the doors are held through the fade
                bool boarded = dir.BoardNow(b);
                var seat = pas.Seat;
                Check("bus ride: get on: seated on bus_4..6 (CarPassenger, InCar, Interactor limited to the bus, body box off), boarding pole recorded",
                      boarded && dir.Seated && pas.Active && seat != null && (seat.id == "bus_4" || seat.id == "bus_5" || seat.id == "bus_6") && rig.game.InCar
                      && rig.it.restrictTo == b.Ride.Rig.transform && (b.Rig.bodyCollider == null || !b.Rig.bodyCollider.enabled) && dir.BoardPole == pA && said.Contains("boarded"),
                      "boarded " + boarded + ", seat " + (seat != null ? seat.id : "-"));
                if (!dir.Seated) return;
                BusCabin(bsys, au, false);
                dir.Tick(Dt);
                Check("bus ride: just on, at the boarding pole, the prompt is \"Tap card\" first, not \"Get off\" (R1 #13)", dir.PromptNow == BusDirector.PTap, dir.PromptNow ?? "none");
                float leaveAt = b.PoleMinute(0) + 0.5f;
                StepBus(bsys, dir, () => bsys.MinuteOfDay >= leaveAt && b.StoodSeconds >= bsys.minDwell + 5f, 150f, ref clock);
                Check("bus ride: with the doors held (the boarding fade) the bus waits past its minute and the 20 s dwell", b.AtPole == pA && b.DoorsOpen && b.StoodSeconds >= bsys.minDwell, "stood " + b.StoodSeconds.ToString("0.0") + " s");
                TransitCommon.SimulatedPressFrame = Time.frameCount; dir.Tick(Dt); TransitCommon.SimulatedPressFrame = -1;
                bool tapped = dir.Tapped && au.LastShot == TransitSound.BusIcBeep;
                dir.Tick(Dt);
                Check("bus ride: E on \"Tap card\" taps the card (Bus_IC_Beep); then \"Get off\" is offered at the pole", tapped && dir.PromptNow == BusDirector.PGetOff, tapped + ", " + dir.PromptNow);
                bsys.HoldDoors(b, false);
                tw = StepBus(bsys, dir, () => b.AtPole == null && b.Ride.Speed > 2f, 60f, ref clock);
                Check("bus ride: the doors released, it leaves (Departing: the ride counts as departed)", b.AtPole == null && dir.Departed && dir.Seated, "after " + tw.ToString("0.0") + " s, departed " + dir.Departed);
                BusCabin(bsys, au, true);
                SeatGates("bus ride", rig, () => dir.Tick(Dt), () => dir.Phase + (dir.Seated ? ", seated" : ", up") + (dir.Tapped ? ", tapped" : "") + (b.StopRequested ? ", stop asked for" : ""));      // FR S
                rig.game.SetPhone(PhoneState.InHand); dir.Tick(Dt);                    // R2P-1: also with the phone in the hand, which the press puts away
                bool pressOffered = dir.PromptNow == BusDirector.PPress && rig.it.RidePrompt == BusDirector.PPress;
                TransitCommon.SimulatedPressFrame = Time.frameCount; dir.Tick(Dt); TransitCommon.SimulatedPressFrame = -1;
                bool pocketed = rig.game.PhoneMode == PhoneState.Down; rig.game.SetPhone(PhoneState.Down);
                Check("bus ride: driving, the phone in the hand: \"" + BusDirector.PPress + "\" is offered; E puts the phone away and requests the stop (lamps on)", pressOffered && pocketed && b.StopRequested && b.Rig.StopLamps && said.Contains("stop_requested"), pressOffered + ", away " + pocketed + ", " + b.StopRequested);
                long alloc = 0; int measured = 0; float t2 = 0f;
                for (; t2 < 300f && !(b.AtPole == pAEnd && b.DoorsOpen); t2 += Dt)
                {
                    bsys.StepForTests(Dt); clock = bsys.MinuteOfDay;
                    long a0 = GC.GetAllocatedBytesForCurrentThread();
                    dir.Tick(Dt);
                    alloc += GC.GetAllocatedBytesForCurrentThread() - a0; measured++;
                }
                Check("bus ride: 0 B allocated per BusDirector.Tick while seated", measured > 100 && alloc == 0, alloc + " B in " + measured + " frames");
                Check("bus ride: at the last core pole " + pAEnd.name + " the player must get off (must_get_off)", b.AtPole == pAEnd && dir.MustGetOff && said.Contains("must_get_off"), "after " + t2.ToString("0.0") + " s, at " + (b.AtPole != null ? b.AtPole.name : "-"));
                if (b.AtPole != pAEnd) return;
                StepBus(bsys, dir, () => false, 90f, ref clock);
                dir.Tick(Dt);
                Check("bus ride: there the doors stay open until the player gets off (90 s later), \"Get off\" offered", b.AtPole == pAEnd && b.DoorsOpen && dir.Seated && dir.PromptNow == BusDirector.PGetOff, b.AtPole != null ? b.AtPole.name : "left");
                string fromA = dir.StopName(pA), toA = dir.StopName(pAEnd);
                int fareA = dir.AlightNowForTests();
                var tsave = GameState.Data.transit;
                Check("bus ride: get off: 178 yen IC (Bus_IC_Beep), the save keeps fare, IC, from, to",
                      fareA == 178 && dir.LastPaidIc && tsave.busFare == 178 && tsave.busIc && tsave.busFrom == fromA && tsave.busTo == toA && !pas.Active && !rig.game.InCar && dir.Phase == BusPhase.Idle,
                      fareA + " yen, " + tsave.busFrom + " -> " + tsave.busTo);
                Check("bus ride: the 178 yen are off the card and the player is told (FR-44)", IcCard.Balance == RailSave.StartBalance - 178 && IcCard.Cash == RailSave.StartCash && TransitCommon.LastLine == "178 yen from your IC card, 1,062 yen left", IcCard.Balance + " / " + IcCard.Cash + ", " + TransitCommon.LastLine);
                CheckPutDown("bus ride A", pAEnd, gp);
                {
                    Vector3 feet = gp.transform.position, md = b.Rig.boardHotspot != null ? b.Rig.boardHotspot.transform.position : b.Rig.transform.position;
                    gp.transform.position = new Vector3(md.x, pAEnd.transform.position.y, md.z) + Away(pAEnd) * 1.5f; Physics.SyncTransforms();
                    dir.Tick(Dt); string ends = dir.PromptNow;
                    TransitCommon.SimulatedPressFrame = Time.frameCount; dir.Tick(Dt); TransitCommon.SimulatedPressFrame = -1;
                    Check("bus ride: at its last pole a bus with open doors says \"" + BusDirector.PEnds + "\" and takes nobody (13-8, FR-44)",
                          b.AtPole == pAEnd && b.DoorsOpen && ends == BusDirector.PEnds && rig.it.RidePrompt == BusDirector.PEnds && dir.Phase == BusPhase.Idle && !dir.Busy && !pas.Active, (ends ?? "none") + ", " + dir.Phase);
                    gp.transform.position = feet; Physics.SyncTransforms();
                }
                StepBus(bsys, dir, () => b.AtPole == null, 40f, ref clock);
                Check("bus ride: with the player off, the bus closes its doors and leaves the last pole", b.AtPole == null, b.AtPole != null ? "still at " + b.AtPole.name : "left");
                bsys.ClearForTests();

                // ---- ride B: dir 1: free off at the boarding pole, a load while seated, cash, a stuck bus
                var pB = bsys.CorePole(1, 0); var pBEnd = bsys.CorePole(1, 1);
                gp.transform.position = pB.transform.position + Away(pB) * 0.6f; Physics.SyncTransforms();
                sys.StepForTests(0f);
                float mB = bsys.Timetable.Stop(pB.stopId).departures[1].minutes[1];
                bool startedB = bsys.ForceRunForTests(1, mB - bsys.leadSeconds / 60f);
                b = BusOfDir(bsys, 1);
                if (!startedB || b == null) { Check("bus ride: a dir 1 run starts", false, startedB); return; }
                away = Away(pB);
                gp.transform.position = pB.transform.position + away * 0.6f; Physics.SyncTransforms();
                tw = StepBus(bsys, dir, () => b.AtPole == pB && b.DoorsOpen, 180f, ref clock);
                if (b.AtPole != pB) { Check("bus ride: the dir 1 bus stands at " + pB.name, false, "after " + tw.ToString("0.0") + " s"); return; }
                bool on1 = dir.BoardNow(b);
                int free0 = dir.AlightNowForTests();
                Check("bus ride: getting off where one got on, before the bus left, costs nothing", on1 && free0 == 0 && !pas.Active, on1 + ", " + free0 + " yen");
                bool on2 = b.AtPole == pB && dir.BoardNow(b);
                pas.OnTeleported();                                               // a save loaded while seated (CarPassenger.ForcedOut)
                Check("bus ride: a load while seated (CarPassenger.ForcedOut) clears the bus ride: director idle, doors no longer held", on2 && !pas.Active && dir.Phase == BusPhase.Idle && !dir.Seated, on2 + ", " + dir.Phase);
                bool on3 = b.AtPole == pB && dir.BoardNow(b);
                tw = StepBus(bsys, dir, () => b.AtPole == null && b.Ride.Speed > 3f, 90f, ref clock);
                StepBus(bsys, dir, () => false, 2f, ref clock);
                bool driving = on3 && dir.Seated && b.AtPole == null && b.PoleIndex == 1;
                SetStuck(b.Ride, true);                                           // no progress (IwRide.Stuck, CR-9): the Iwatsuki side skips only unseen buses
                var fd = dirGo.GetComponent<FtfScreenFade>();
                rig.game.SetMode(GameMode.Paused); dir.Tick(Dt);                  // R2 #2: never under the pause menu
                bool pausedNo = !dir.Busy && !rig.game.CarTransition;
                rig.game.SetMode(GameMode.Playing);
                if (fd != null) fd.Alpha = 0.5f;                                  // nor while a fade is still on the screen
                dir.Tick(Dt);
                bool midFadeNo = !dir.Busy;
                if (fd != null) fd.Alpha = 0f;
                Check("bus ride: a stuck bus with the player on board: no escape under the pause menu or while a fade is on the screen (R2 #2)", pausedNo && midFadeNo && dir.Seated,
                      "paused " + pausedNo + ", mid-fade " + midFadeNo);
                dir.Tick(Dt);
                bool fadeStarted = dir.Busy && rig.game.CarTransition;
                EndFadeByHand(dir);                                               // edit mode: do the fade's middle by hand
                bool jumped = dir.SkipNow();
                tw = StepBus(bsys, dir, () => b.AtPole == pBEnd && b.DoorsOpen, 60f, ref clock);
                Check("bus ride: a stuck bus with the player on board: the fade starts, the bus jumps to its next pole and opens there; the player is not trapped (R1 #3)",
                      driving && fadeStarted && jumped && b.AtPole == pBEnd && b.DoorsOpen && dir.Seated && dir.MustGetOff,
                      "driving " + driving + ", fade " + fadeStarted + ", jumped " + jumped + ", at " + (b.AtPole != null ? b.AtPole.name : "-") + " after " + tw.ToString("0.0") + " s");
                if (b.AtPole != pBEnd || !dir.Seated) return;
                int fareB = dir.AlightNowForTests();
                Check("bus ride: no card: 180 yen cash (Bus_Coins); the save keeps it", fareB == 180 && !dir.LastPaidIc && GameState.Data.transit.busFare == 180 && !GameState.Data.transit.busIc && au.LastShot == TransitSound.BusCoins, fareB + " yen, last shot " + au.LastShot);
                Check("bus ride: the 180 yen are out of the wallet, the card is untouched", IcCard.Cash == RailSave.StartCash - 180 && IcCard.Balance == RailSave.StartBalance - 178, IcCard.Balance + " / " + IcCard.Cash);
                CheckPutDown("bus ride B", pBEnd, gp);
                Check("bus ride: state changes in order (boarded, tapped, stop_requested, must_get_off, paid), no failure", InOrder(said, "boarded", "tapped", "stop_requested", "must_get_off", "paid") && !said.Contains("failed"), string.Join(",", said.ToArray()));

                // review R2 #3: a stuck bus that cannot jump on (past its last core pole): the player is put down by the bus, off its body,
                // at no charge, the director idle (StuckRoutine's middle by hand: SkipNow, then the doors released and Clear as it does)
                if (b.AtPole == pBEnd)
                {
                    bool on4 = dir.BoardNow(b);
                    var poleIdxF = typeof(IwBusSystem.Bus).GetField("poleIdx", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                    int savedIdx = b.PoleIndex;
                    if (poleIdxF != null) poleIdxF.SetValue(b, b.PoleCount);
                    int paid0 = said.Count(w => w == "paid"), fare0 = GameState.Data.transit.busFare;
                    SetStuck(b.Ride, true);
                    dir.Tick(Dt);
                    bool started4 = dir.Busy && rig.game.CarTransition;
                    EndFadeByHand(dir);
                    bool jumped4 = dir.SkipNow();
                    bsys.HoldDoors(b, false); CallHidden(dir, "Clear");
                    Physics.SyncTransforms();
                    Vector3 feet = gp.transform.position;
                    bool offBody = !TransitCommon.InsideBody(feet, b.Rig.transform);
                    bool clear = TransitCommon.Free(feet, null, gp.transform);          // the body is solid again (Clear)
                    Vector3 lf = b.Rig.transform.InverseTransformPoint(feet);
                    Check("bus ride: a stuck bus that cannot jump on: the fade starts, the player is put down by the bus (off its body, clear once it is solid), nothing charged, director idle (R2 #3)",
                          on4 && started4 && !jumped4 && !pas.Active && !rig.game.InCar && dir.Phase == BusPhase.Idle && !dir.Seated && offBody && clear
                          && said.Count(w => w == "paid") == paid0 && GameState.Data.transit.busFare == fare0 && lf.magnitude < 6f,
                          "on " + on4 + ", fade " + started4 + ", jumped " + jumped4 + ", local " + lf.ToString("0.00") + ", off body " + offBody + ", clear " + clear + ", " + dir.Phase);
                    SetStuck(b.Ride, false);
                    if (poleIdxF != null) poleIdxF.SetValue(b, savedIdx);
                }
                else Check("bus ride: forced-out case: the bus still at " + pBEnd.name, false, b.AtPole != null ? b.AtPole.name : "left");
                bsys.ClearForTests();
            }
            catch (Exception e) { Check("bus ride: no exception", false, e.ToString()); }
            finally
            {
                TransitCommon.SimulatedPressFrame = -1;
                BusDirector.Changed -= onChanged;
                IwCalendar.ForcedDayIndex = savedDay;
                IwTrafficSystem.PlayerInSim = true;
                if (pas != null && pas.Active) pas.Alight(gp.transform.position, gp.Yaw);
                if (dir != null) CallHidden(dir, "OnDisable");
                if (dirGo != null) UnityEngine.Object.DestroyImmediate(dirGo);
                if (busGo != null) UnityEngine.Object.DestroyImmediate(busGo);
                if (trafficRoot != null) UnityEngine.Object.DestroyImmediate(trafficRoot);
                foreach (var go in poleGos) if (go != null) UnityEngine.Object.DestroyImmediate(go);
                UnityEngine.Object.DestroyImmediate(dummy);
            }
        }

        static float Flat(Vector3 v) { return new Vector2(v.x, v.z).magnitude; }

        /// <summary>The wait of a call is over: asks for the taxi, turning the player round between the tries (it starts only out of view).</summary>
        static bool SendCalled(IwTrafficSystem sys, TaxiDirector dir, GamePlayer gp)
        {
            dir.SkipCallWaitForTests();
            for (int i = 0; i < 12 && dir.Phase == TaxiPhase.Called; i++)
            {
                gp.transform.rotation = Quaternion.Euler(0f, 90f * i, 0f); Physics.SyncTransforms();
                sys.StepForTests(0f); dir.Tick(3.1f);
            }
            return dir.Phase == TaxiPhase.Approaching;
        }

        /// <summary>FR-410 (R3A-1): boarding mutes the bus's own voices, so the cabin must play instead. The old code played nothing until the next stop. The street is
        /// quieter in the cabin (FR-411), the doors and brakes of this bus are not.</summary>
        static void BusCabin(IwBusSystem bsys, TransitAudio au, bool driving)
        {
            var outside = typeof(IwTownSoundscape).GetProperty("OutsideGain"); float was = IwTownSoundscape.OutsideGain;
            try
            {
                outside.SetValue(null, 0.3f);
                for (int i = 0; i < 40; i++) { bsys.StepForTests(Dt); au.Step(Dt); }                         // the outside idle takes 0.7 s to fade
                var s = au.BusSources; float idle = s[0].volume, engine = s[1].volume, road = s[2].volume, vent = s[4].volume;
                float own = 0f, fx = 1f; foreach (var a in bsys.GetComponentsInChildren<AudioSource>(true)) if (a.name.StartsWith("BusIdle")) own = Mathf.Max(own, a.volume); else if (a.name == "BusFx0") fx = a.volume;
                string now = "idle " + idle.ToString("0.00") + ", engine " + engine.ToString("0.00") + " at pitch " + s[1].pitch.ToString("0.00") + ", road " + road.ToString("0.00") + ", air " + vent.ToString("0.00") + ", outside idle " + own.ToString("0.00") + ", doors " + fx.ToString("0.00");
                if (driving) Check("bus ride: seated and moving: the engine at the back and the road are heard in the cabin", engine > 0.05f && road > 0.02f && vent > 0f && own == 0f && s[1].pitch >= TransitMath.BusSlow, now);
                else Check("bus ride: seated at the pole: the engine idles in the cabin, not a second time outside; the doors of this bus are not behind its own wall", idle > 0.05f && engine == 0f && vent > 0f && own == 0f && fx == 1f && s[0].spatialBlend == 0f, now);
            }
            finally { outside.SetValue(null, was); }
        }

        // ================================================================== sounds of the rides (11-10, 11-11, 11-15)

        static void TestSounds()
        {
            var mix = AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>("Assets/FtfAudio/Mixer/FtfAudioMixer.mixer");
            var lg = mix != null ? mix.FindMatchingGroups(TransitAudio.LoopGroup) : null;
            Check("sound: the ride loops go to Ambience > Positional, which the scare and death snapshots silence (FR-49)", TransitAudio.LoopGroup == "Positional" && lg != null && lg.Length == 1, lg != null ? lg.Length + " group(s)" : "no mixer");
            var go = new GameObject("TransitSoundTest");
            try
            {
                var au = go.AddComponent<TransitAudio>();
                Check("sound: taxi door 0 dB, relay -8 dB, fan -14 dB (11-10, FR-47); one-shots on Props", au.doorCloseDb == 0f && au.indicatorDb == -8f && au.acDb == -14f && au.group == "Props", au.doorCloseDb + " / " + au.indicatorDb + " / " + au.acDb);
                // FR-410: the gearbox of the bus cabin: four shifts up to 13 m/s, four down, the engine between 0.5 and 1.3 x 1500 rpm, no hunting at a steady speed
                int gear = 0, ups = 0, downs = 0, hunt = 0; float lo = 9f, hi = 0f, afterUp = 9f;
                for (float v = 0f; v <= 13f; v += 0.02f) { int g0 = gear; float r = TransitMath.BusRev(v, ref gear); if (gear > g0) { ups++; afterUp = Mathf.Min(afterUp, r); } if (gear < g0) hunt++; lo = Mathf.Min(lo, r); hi = Mathf.Max(hi, r); }
                for (float v = 13f; v >= 0f; v -= 0.02f) { int g0 = gear; float r = TransitMath.BusRev(v, ref gear); if (gear < g0) downs++; if (gear > g0) hunt++; hi = Mathf.Max(hi, r); }
                Check("sound: the bus engine follows the speed through its gears", ups == TransitMath.BusGears - 1 && downs == ups && hunt == 0 && lo >= TransitMath.BusSlow && hi <= TransitMath.BusUp + 0.02f && afterUp > TransitMath.BusDown + 0.03f && gear == 0,
                      ups + " up, " + downs + " down, " + hunt + " back, pitch " + lo.ToString("0.00") + " to " + hi.ToString("0.00") + ", after a shift up " + afterUp.ToString("0.00"));
                var s = go.AddComponent<AudioSource>(); s.playOnAwake = false; s.loop = true; s.clip = AudioClip.Create("TransitSoundTest", 48000, 1, 48000, false);
                // X-C1: at the levels the rides really play (not at 1): no loop starts or stops in one frame, and none hangs on
                var bike = go.AddComponent<BikeAudio>(); var share = go.AddComponent<ShareAudio>(); var car = go.AddComponent<CarCabinAudio>();
                string cut = ""; int longest = 0;
                foreach (float db in new[] { bike.tyreDb, bike.chainDb, bike.freewheelDb, bike.windDb, bike.squealDb, bike.rubDb, bike.flapDb, bike.rattleDb, share.motorDb, share.tyreDb, share.windDb, share.brakeDb,
                                             car.engineDb, car.roadDb, car.radioDb, car.motorDb, au.idleDb, au.driveDb, au.engineDb, au.acDb,
                                             au.busIdleDb, au.busEngineDb, au.busRoadDb, au.busRattleDb, au.busVentDb })
                    foreach (int fps in new[] { 10, 30, 60, 144 })
                    {
                        float full = BikeAudio.Db(db), dt = 1f / fps, up = TransitAudio.Fade(0f, full, dt), v = TransitAudio.Fade(full, 0f, dt);
                        int n = 1; for (; v > 0f && n < 1000; n++) v = TransitAudio.Fade(v, 0f, dt);
                        if (n < 2 || up <= 0f || up > full * 0.95f || (fps >= 30 && n * dt > 0.15f)) cut += " " + db + " dB at " + fps + " fps: " + n + " frames";
                        if (fps == 60) longest = Mathf.Max(longest, n);
                    }
                Check("sound: every ride loop fades over more than one frame at its own level, within 0.15 s (11-11, X-C1)", cut == "" && longest > 3, cut == "" ? "up to " + longest + " frames at 60 fps" : cut);
                float level = BikeAudio.Db(bike.chainDb);                                  // the quietest loop of the rides
                TransitAudio.Run(s, level, 1f, 1f / 60f); float v1 = s.volume; bool plays = s.isPlaying;
                s.volume = level; TransitAudio.Run(s, 0f, 1f, 1f / 60f); float v2 = s.volume; bool fading = s.isPlaying;
                for (int i = 0; i < 8; i++) TransitAudio.Run(s, 0f, 1f, 1f / 60f);
                Check("sound: a loop starts from silence and is stopped only once it is silent (11-11)" + (plays ? "" : " (start only: no playback in this editor)"),
                      v1 > 0f && v1 < level * 0.95f && (!plays || (v2 > 0f && v2 < level && fading)) && !s.isPlaying && s.volume == 0f, v1.ToString("0.000") + ", " + v2.ToString("0.000") + ", playing " + plays);
                UnityEngine.Object.DestroyImmediate(s.clip);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        static string PickupDiag(IwTrafficSystem sys, TaxiDirector dir, IwLaneGraph g, Vector3 at)
        {
            var cs = new int[8]; var css = new float[8]; var csc = new float[8];
            float halfT = IwTrafficSim.DefaultSpec(IwTrafficSim.VType.Taxi).length * 0.5f;
            int n = TransitMath.SpotsNear(g, at, 400f, halfT, dir.noStopZones, dir.noStopRadius, dir.noStopZones.Length, cs, css, csc, sys.Sim);
            string d = " | candidates:";
            for (int i = 0; i < n; i++) { int of, got = dir.PlacesReachable(g, cs[i], out of); d += " " + g.segs[cs[i]].id + " " + csc[i].ToString("0") + "m " + got + "/" + of; }
            return d;
        }

        /// <summary>Meter beeps played so far (TransitAudio counts every shot; the meter beeps are the shots whose LastShot was TaxiMeterBeep).</summary>
        static int CountBeeps(TransitAudio au) { return au.MeterBeeps; }

        static bool InOrder(List<string> list, params string[] want)
        {
            int j = 0;
            for (int i = 0; i < list.Count && j < want.Length; i++) if (list[i] == want[j]) j++;
            return j == want.Length;
        }

        // ---- FR S
        /// <summary>13-18, one seat: a press of E while the phone (close up; in the hand it works, FR-240), the pockets, a thing in the hand, a menu page or the pause menu owns the
        /// player does nothing to the ride, and a timed autosave that comes due waits for the end of the ride. tick: one frame of the director.</summary>
        static void SeatGates(string who, GameplayTests.Rig rig, Action tick, Func<string> state)
        {
            var root = rig.game; string s0 = state(), bad = "";
            var on = new Func<bool>[]
            {
                () => { root.SetPhone(PhoneState.Use); return root.PhoneMode == PhoneState.Use; },
                () => { root.SetPocketsOpen(true); return root.PocketsOpen; }, () => { root.SetInspecting(true); return root.Inspecting; },
                () => { root.SetUiModal(true); return root.UiModal; }, () => { root.SetMode(GameMode.Paused); return root.Mode == GameMode.Paused; },
            };
            var names = new[] { "phone close up", "pockets", "a thing in the hand", "a menu page", "pause" };
            for (int i = 0; i < on.Length; i++)
            {
                bool set = on[i]();
                TransitCommon.SimulatedPressFrame = Time.frameCount; tick(); TransitCommon.SimulatedPressFrame = -1;
                string s1 = state();
                root.SetMode(GameMode.Playing); root.SetPhone(PhoneState.Down); root.SetPocketsOpen(false); root.SetInspecting(false); root.SetUiModal(false);
                if (!set) bad += names[i] + " not set up; "; else if (s1 != s0) bad += names[i] + ": " + s1 + "; ";
            }
            Check(who + ": seated, E in the phone close up, the pockets, a thing in the hand, a menu page or the pause does nothing to the ride (13-18)", bad == "" && root.InteractAllowed, bad == "" ? s0 : s0 + " -> " + bad);

            var save = rig.save; var set0 = GameSettings.Current; int min0 = set0.autosaveMinutes; string dir0 = SaveSystem.DirectoryOverride, dir = Path.GetFullPath("Temp/transit_seams");
            try
            {
                if (Directory.Exists(dir)) Directory.Delete(dir, true);
                Directory.CreateDirectory(dir);
                SaveSystem.DirectoryOverride = dir; SaveSystem.InvalidateInfoCache();
                set0.autosaveMinutes = 5; save.TickAutosaveTimer(5f * 60f + 1f); save.FlushPendingAutosave();
                Check(who + ": seated, the timed autosave that comes due waits (13-18)", save.AutosavePending && !SaveSystem.Info(SaveKind.Auto, 0).exists, "pending " + save.AutosavePending);
            }
            finally { SaveSystem.DirectoryOverride = dir0; SaveSystem.InvalidateInfoCache(); set0.autosaveMinutes = min0; }
        }

        /// <summary>13-18, the taxi: the gates of the seat, midnight on the way, and a save made on foot loaded in the middle of the ride.</summary>
        static void TaxiSeams(IwTrafficSystem sys, TaxiDirector dir, GameplayTests.Rig rig, CarPassenger pas, List<string> said, Vector3 stand, Action<float> setClock)
        {
            var gp = rig.player; var root = rig.game;
            if (dir.Phase != TaxiPhase.Idle) dir.Cancel();
            IwTrafficTests.ClearTraffic(sys); dir.Tick(Dt);
            gp.transform.position = stand; Physics.SyncTransforms(); sys.StepForTests(0f);
            var before = rig.save.Capture(SaveKind.Manual, 3, "Seam"); int rides = GameState.Data.transit.taxiRides;
            dir.Call("konbini"); bool sent = SendCalled(sys, dir, gp);
            for (float t = 0f; t < 300f && dir.Phase == TaxiPhase.Approaching; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            bool on = sent && dir.Phase == TaxiPhase.AtPickup && dir.BoardNow() && dir.SetDestination("konbini") == null;
            for (float t = 0f; t < 4f; t += Dt) { sys.StepForTests(Dt); dir.Tick(Dt); }
            if (!on || dir.Phase != TaxiPhase.Riding || !dir.Seated) { Check("ride: a ride to try the seams of the seat in", false, "sent " + sent + ", boarded " + on + ", " + dir.Phase); dir.Cancel(); return; }

            SeatGates("ride", rig, () => dir.Tick(Dt), () => dir.Phase + (dir.Seated ? ", seated" : ", up") + (dir.WantsStop ? ", wants to stop" : "") + ", to " + dir.DestinationId);

            setClock(1439.9f); sys.StepForTests(Dt); dir.Tick(Dt);
            int f0 = dir.Fare; bool runs = dir.MeterRunning;
            for (int i = 0; i < 100; i++) { setClock(1439.9f + i * 0.002f + (i >= 50 ? 0.1f : 0f)); sys.StepForTests(Dt); dir.Tick(Dt); }
            Check("ride: 23:59 -> 00:00 on the way: the ride and the meter go on, no jump of the fare (13-18)", runs && dir.MeterRunning && dir.Phase == TaxiPhase.Riding && dir.Fare >= f0 && dir.Fare <= f0 + 200, f0 + " -> " + dir.Fare + " yen, " + dir.Phase);
            setClock(18f * 60f + 40f);
            // the other side of the gates: the same press works, and does what the prompt says, also with the phone in the hand (R2P-1)
            root.SetPhone(PhoneState.InHand);
            said.Clear(); GameRoot.UiConsumedFrame = -1; dir.Tick(Dt); string shown = rig.it.RidePrompt;
            TransitCommon.SimulatedPressFrame = Time.frameCount; dir.Tick(Dt); TransitCommon.SimulatedPressFrame = -1;
            bool away = root.PhoneMode == PhoneState.Down; root.SetPhone(PhoneState.Down);
            Check("ride: the phone in the hand: the prompt is \"" + TaxiDirector.PStop + "\", E puts the phone away and does that", shown == TaxiDirector.PStop && away && (dir.WantsStop || said.Contains("stop_here")), (shown ?? "none") + ", away " + away + ", wish " + dir.WantsStop + ", " + string.Join(",", said.ToArray()));

            CallHidden(dir, "OnEnable");                                         // edit mode runs no OnEnable: the events of a load
            try { rig.save.ApplyInPlace(before); }
            finally { CallHidden(dir, "OnDisable"); }
            for (int i = 0; i < 5; i++) { sys.StepForTests(Dt); dir.Tick(Dt); gp.Tick(Dt); }
            Check("ride: a save made on foot, loaded in the back seat: on foot where it was saved, the taxi gone back to traffic, nothing charged (13-18)",
                  !pas.Active && !root.InCar && !root.CarTransition && !root.CarPhoneAllowed && rig.it.restrictTo == null && root.InteractAllowed && gp.Controller.enabled && dir.Phase == TaxiPhase.Idle && !dir.Seated && sys.RideCount == 0
                  && Flat(gp.transform.position - stand) < 2.2f && GameState.Data.transit.taxiRides == rides && !rig.save.AutosavePending,
                  "seated " + pas.Active + ", in car " + root.InCar + ", " + dir.Phase + ", rides on the road " + sys.RideCount + ", " + Flat(gp.transform.position - stand).ToString("0.0") + " m off, pending " + rig.save.AutosavePending);
            string again = dir.Call(null);
            Check("ride: ... and the next taxi can be called", again == null && dir.Phase == TaxiPhase.Called, again ?? dir.Phase.ToString());
            dir.Cancel();
        }
    }
}
