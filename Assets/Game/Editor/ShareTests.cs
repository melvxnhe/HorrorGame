// ShareTests.cs  -  checks of the rental e-scooters (Design/Scooter/BUILD_PROMPT.md 6, gate SC1).
//   Game.EditorTools.ShareTests.RunBatch   edit mode: ShareModel (start stock, sign-up and quiz, reserve and expiry, unlock failure,
//                                          renting, battery drain and cap, fare, full port, return and receipts, story setters, save
//                                          round trip), share.json, the Mode / App4 inputs, motor-only zones, and the scooter on the
//                                          ride bench driven by GamePlayer.Tick: prompts, rent and get on, top speed 5.56 holds, pavement
//                                          mode cap and stop-only switch, empty battery = no drive, temporary stop and resume, return
//                                          in a slot, save / load while riding, 0 B per riding tick. Exit 0 = no FAIL.
// Run: Tools/unity/run_method.sh Game.EditorTools.ShareTests.RunBatch
using System;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static class ShareTests
    {
        static int fails, passes;

        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK share " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        static bool Near(float a, float b, float tol) { return Mathf.Abs(a - b) <= tol; }

        [MenuItem("Tools/Game/Share Tests (edit mode)")] static void Menu() { Run(); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK share exception: FAIL " + e); }
            EditorApplication.Exit(code);
        }

        public static bool Run()
        {
            fails = passes = 0;
            bool quiz0 = GameSettings.Current.shareQuiz;
            try
            {
                TestContent();
                TestModel();
                TestInputAndZones();
                var b = RideTests.BuildBench();
                SetStatic(typeof(GameRoot), "I", b.rig.game);
                SetStatic(typeof(SaveSystem), "Instance", b.rig.save);
                GameState.NewGame("evening", 18 * 60 + 40);
                b.rig.game.SetMode(GameMode.Playing);
                var sys = BuildTestShare(b);
                TestRiding(b, sys);
                TestDevCommands(sys);
            }
            finally
            {
                GameSettings.Current.shareQuiz = quiz0; ShareModel.QuizRequired = quiz0; NoRideZone.Motor = false;
                SetStatic(typeof(GameRoot), "I", null); SetStatic(typeof(SaveSystem), "Instance", null);
                SetStatic(typeof(ShareSystem), "I", null);
                GameState.NewGame("evening", 18 * 60 + 40);
            }
            Debug.Log("FTF-CHECK share total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        // ================================================================== dev console (BUILD_PROMPT 9.1)
        static void TestDevCommands(ShareSystem sys)
        {
            SetStatic(typeof(ShareSystem), "I", sys);
            Check("dev: other verbs are not taken", ShareDevCommands.Run("bike", "") == null, "ok");
            var st = ShareDevCommands.Run("share", "");
            Check("dev: 'share' prints the state", st != null && st.Length == 2 && st[0].StartsWith("share: "), st != null ? st[0] : "null");
            var ports = ShareDevCommands.Run("share", "ports");
            Check("dev: 'share ports' lists every port", ports != null && ports.Length == sys.Content.ports.Count, ports != null ? ports.Length : -1);
            string id = sys.Content.fleet[0].id;
            float b0 = sys.Model.Vehicle(id).battery;
            ShareDevCommands.Run("share", "battery " + id + " 0.5");
            Check("dev: 'share battery' sets the battery", Near(sys.Model.Vehicle(id).battery, 0.5f, 1e-4f), sys.Model.Vehicle(id).battery);
            sys.Model.SetBattery(id, b0);
            var bad = ShareDevCommands.Run("share", "stock z 2");
            Check("dev: unknown port gives the usage line", bad != null && bad[0].StartsWith("share stock"), bad != null ? bad[0] : "null");
        }

        static void SetStatic(Type t, string prop, object v)
        {
            var p = t.GetProperty(prop, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
            var set = p != null ? p.GetSetMethod(true) : null;
            if (set != null) set.Invoke(null, new[] { v });
        }

        static ShareContent FileContent()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.ShareJsonPath);
            return ShareContent.Load(ta != null ? ta.text : null);
        }

        // ================================================================== content, model

        static void TestContent()
        {
            var c = FileContent();
            var p = c.profile;
            Check("content: escooter profile (seated, throttle, eye 1.45, top 5.56, pavement 1.67, accel 1.4, brake 3.0, wheelbase 0.95)",
                p.id == "escooter" && p.stance == "seated" && p.Throttle && Near(p.eyeHeight, 1.45f, 1e-4f) && Near(p.topSpeed, 5.56f, 1e-4f) && Near(p.pavementSpeed, 1.67f, 1e-4f)
                && Near(p.accel, 1.4f, 1e-4f) && Near(p.brakeDecel, 3f, 1e-4f) && Near(p.wheelbase, 0.95f, 1e-4f), p.id + " " + p.drive + " " + p.topSpeed);
            Check("content: steer 35 -> 10 deg by 5.56 m/s, step 0.16, kerb speed 1.0, jolt 6 mm", Near(p.steerMaxLow, 35f, 1e-3f) && Near(p.steerMaxHigh, 10f, 1e-3f) && Near(p.steerHighSpeed, 5.56f, 1e-3f)
                && Near(p.stepOffset, 0.16f, 1e-4f) && Near(p.kerbSpeed, 1f, 1e-4f) && Near(p.joltDepth, 0.006f, 1e-5f), p.stepOffset + "/" + p.kerbSpeed);
            Check("content: ports A / B / C with stock 3 / 2 / 1 and the station listed only", c.Port("port_a") != null && c.Port("port_a").stock == 3 && c.Port("port_b").stock == 2 && c.Port("port_c").stock == 1
                && c.Port("port_station") != null && c.Port("port_station").listOnly, c.ports.Count + " ports");
            Check("content: a slot for a return at every core port (stock < slots)", c.Port("port_a").slots > 3 && c.Port("port_b").slots > 2 && c.Port("port_c").slots > 1, "ok");
            Check("content: 6 quiz questions, each answer index valid", c.quiz.Count == 6 && c.quiz.TrueForAll(q => q.correct >= 0 && q.correct < q.a.Length), c.quiz.Count + " questions");
            Check("content: fare 200 yen / 15 min, cap 4000 / 12 h, drain 2.5 %/km, low 10 %", c.fareYen == 200 && c.fareBlockMinutes == 15 && c.capYen == 4000 && c.capHours == 12
                && Near(c.drainPerKm, 0.025f, 1e-5f) && Near(c.lowBattery, 0.1f, 1e-5f), "ok");
            Check("content: two motor-only zones (plaza P8, hall forecourt)", c.zones.Count == 2 && c.zones.TrueForAll(z => z.motorOnly && z.outline != null && z.outline.Length == 8), c.zones.Count);
            Check("content: no real brand in the operator name", c.operatorName == "のりば", c.operatorName);
        }

        static void TestModel()
        {
            var c = FileContent();
            ShareModel.QuizRequired = true;
            var m = new ShareModel(c);
            Check("model: start stock docked 3 / 2 / 1, the rest offline", m.FreeVehicles("port_a", false) == 3 && m.FreeVehicles("port_b", false) == 2 && m.FreeVehicles("port_c", false) == 1
                && m.Data.vehicles.FindAll(v => v.offline).Count == c.fleet.Count - 6, m.FreeVehicles("port_a", false) + "/" + m.FreeVehicles("port_b", false) + "/" + m.FreeVehicles("port_c", false));
            Check("model: free slots 1 / 1 / 2", m.FreeSlots("port_a") == 1 && m.FreeSlots("port_b") == 1 && m.FreeSlots("port_c") == 2, m.FreeSlots("port_a") + "/" + m.FreeSlots("port_b") + "/" + m.FreeSlots("port_c"));
            string a0 = m.Docked("port_a", 0).id, a1 = m.Docked("port_a", 1).id;
            Check("model: not signed up -> NotSignedUp", m.CanRent(a0) == ShareRentResult.NotSignedUp, m.CanRent(a0));
            var wrong = new int[c.quiz.Count]; var right = new int[c.quiz.Count];
            for (int i = 0; i < right.Length; i++) { right[i] = c.quiz[i].correct; wrong[i] = right[i]; }
            wrong[2] = (wrong[2] + 1) % c.quiz[2].a.Length;
            Check("model: quiz needs every answer right", !m.CheckQuiz(wrong) && m.CheckQuiz(right), "ok");
            m.SignUp(false);
            Check("model: signed up without the quiz is not enough while the quiz is on", !m.SignedUp, m.SignedUp);
            ShareModel.QuizRequired = false;
            Check("model: quiz option off: signed up is enough", m.SignedUp, m.SignedUp);
            ShareModel.QuizRequired = true;
            m.SignUp(true);
            Check("model: signed up after the quiz", m.SignedUp && m.CanRent(a0) == ShareRentResult.Ok, m.CanRent(a0));
            // reserve and expiry
            Check("model: reserve a docked scooter", m.Reserve(a1, 100.0) && m.Data.reservedVehicle == a1, m.Data.reservedVehicle);
            m.Tick(100.0 + 29 * 60); bool still = m.Data.reservedVehicle == a1;
            m.Tick(100.0 + 30 * 60 + 1);
            Check("model: reservation runs 30 min, then lapses", still && m.Data.reservedVehicle == "", still + " / " + m.Data.reservedVehicle);
            // battery too low to rent
            string b1 = m.Docked("port_b", 1).id;
            m.SetBattery(b1, 0.02f);
            Check("model: battery under 5 % cannot be rented", m.CanRent(b1) == ShareRentResult.BatteryLow, m.CanRent(b1));
            // unlock failure
            m.SetUnlockFails(a0, true);
            var rf = m.Rent(a0, 200.0, "18:45");
            Check("model: unlock failure keeps it docked, no rental", rf == ShareRentResult.UnlockFailed && !m.HasRental && m.Docked("port_a", 0) != null, rf);
            m.SetUnlockFails(a0, false);
            // rent
            int ev = 0; Action<string> onStart = id => ev++; m.RideStarted += onStart;
            var r = m.Rent(a0, 200.0, "18:45");
            m.RideStarted -= onStart;
            Check("model: rent -> meter runs, scooter undocked, RideStarted", r == ShareRentResult.Ok && m.HasRental && m.Rental.slot < 0 && ev == 1 && m.FreeSlots("port_a") == 2, r + " ev " + ev);
            Check("model: one rental at a time", m.CanRent(a1) == ShareRentResult.Busy, m.CanRent(a1));
            // battery
            float bat0 = m.Rental.battery;
            m.Drive(1000f);
            Check("model: 1 km drains 2.5 %", Near(bat0 - m.Rental.battery, 0.025f, 1e-4f), (bat0 - m.Rental.battery).ToString("0.0000"));
            Check("model: battery cap: none above 10 %, 3.28 m/s at 5 %, 1.0 at 0 %", m.BatteryCap(0.2f, 5.56f) == 0f && Near(m.BatteryCap(0.05f, 5.56f), 3.28f, 0.01f) && Near(m.BatteryCap(0f, 5.56f), 1f, 1e-4f), m.BatteryCap(0.05f, 5.56f));
            Check("model: battery bars 4 / 3 / 1 / 0", ShareModel.Bars(1f) == 4 && ShareModel.Bars(0.6f) == 3 && ShareModel.Bars(0.05f) == 1 && ShareModel.Bars(0f) == 0, "ok");
            // fare
            Check("model: fare 1 min 200, 15 min 200, 16 min 400, 200 min 2800", m.Fare(1f) == 200 && m.Fare(15f) == 200 && m.Fare(16f) == 400 && m.Fare(200f) == 2800, m.Fare(16f) + " / " + m.Fare(200f));
            Check("model: fare cap 4000 for 12 h, 4800 for 13 h", m.Fare(720f) == 4000 && m.Fare(600f) == 4000 && m.Fare(780f) == 4800, m.Fare(600f) + " / " + m.Fare(780f));
            // full port
            m.SetBlockedSlots("port_c", 2);
            Check("model: blocked slots make a full port (no return)", m.FreeSlots("port_c") == 0 && !m.CanReturn("port_c", 1) && !m.CanReturn("port_c", 2), m.FreeSlots("port_c"));
            m.SetBlockedSlots("port_c", 0);
            // return
            ShareReceipt got = null; Action<ShareReceipt> onEnd = x => got = x; m.RideEnded += onEnd;
            var rc = m.Return("port_c", 1, 200.0 + 17 * 60, "19:02", true);
            m.RideEnded -= onEnd;
            Check("model: return in a free slot docks it, receipt 17 min = 400 yen, RideEnded", rc != null && got == rc && rc.yen == 400 && rc.toPort == "port_c" && rc.fromPort == "port_a" && !m.HasRental
                && m.Docked("port_c", 1) != null && m.Docked("port_c", 1).id == a0 && rc.photo, rc != null ? rc.yen + " yen " + rc.minutes.ToString("0.0") + " min" : "null");
            Check("model: no return without a rental", m.Return("port_c", 2, 2000.0, "", false) == null, "null");
            for (int i = 0; i < 6; i++) { m.Rent(a0, 3000.0 + i, ""); m.Return("port_c", 1, 3100.0 + i, "", false); }
            Check("model: last 5 receipts kept, newest first", m.Data.receipts.Count == 5 && m.Data.receipts[0].number > m.Data.receipts[1].number, m.Data.receipts.Count);
            // story setters
            m.SetStock("port_b", 3);
            Check("model: SetStock fills a port from the offline fleet", m.FreeVehicles("port_b", false) == 3, m.FreeVehicles("port_b", false));
            m.SetStock("port_b", 0);
            Check("model: SetStock 0 empties it", m.FreeVehicles("port_b", false) == 0 && m.FreeSlots("port_b") == 3, m.FreeVehicles("port_b", false));
            // save round trip
            m.Rent(a1, 5000.0, "20:00");
            string json = JsonUtility.ToJson(m.Data);
            var m2 = new ShareModel(c, JsonUtility.FromJson<ShareSave>(json));
            Check("model: save round trip keeps rental, receipts, sign-up, dock", m2.HasRental && m2.Data.rentalVehicle == a1 && m2.Data.receipts.Count == 5 && m2.SignedUp
                && m2.Docked("port_c", 1) != null && m2.FreeVehicles("port_b", false) == 0, m2.Data.rentalVehicle);
            // charging and the stranded end (review R1 #2)
            var m4 = new ShareModel(c); m4.SignUp(true);
            string c0 = m4.Docked("port_c", 0).id; float cb = m4.Vehicle(c0).battery;
            m4.Tick(0.0); m4.Tick(600.0);
            Check("model: docked scooters charge 1 %/min (10 min = +10 %)", Near(m4.Vehicle(c0).battery - cb, 0.10f, 0.002f), (m4.Vehicle(c0).battery - cb).ToString("0.000"));
            m4.Rent(c0, 700.0, "19:00"); m4.SetBattery(c0, 0f);
            var st = m4.EndStranded(700.0 + 5 * 60, "19:05", false);
            Check("model: an empty battery ends the ride where it stands (operator pickup, scooter offline)", st != null && st.toPort == "pickup" && !m4.HasRental && m4.Vehicle(c0).offline && st.yen == 200, st != null ? st.toPort : "null");
            var m3 = new ShareModel(c); m3.Adopt(new ShareSave());
            Check("model: an unplaced save (older file) gives the start stock", m3.FreeVehicles("port_a", false) == 3 && !m3.HasRental, m3.FreeVehicles("port_a", false));
        }

        static void TestInputAndZones()
        {
            GameInput.Ensure();
            Check("input: Ride map Mode on M and the pad's d-pad down", GameInput.RideMode != null && Has(GameInput.RideMode, "<Keyboard>/m") && Has(GameInput.RideMode, "<Gamepad>/dpad/down"), GameInput.RideMode != null ? "ok" : "missing");
            Check("input: App4 on the 4 key", GameInput.App4 != null && Has(GameInput.App4, "<Keyboard>/4"), GameInput.App4 != null ? "ok" : "missing");
            var go = new GameObject("MotorZoneTest");
            try
            {
                go.transform.position = new Vector3(500f, -1f, 500f);
                var z = go.AddComponent<NoRideZone>(); z.size = new Vector3(4f, 6f, 4f); z.motorOnly = true;
                bool was = NoRideZone.Motor;
                NoRideZone.Motor = false; bool bike = NoRideZone.NoRideAt(new Vector3(500f, 0.5f, 500f));
                NoRideZone.Motor = true; bool scooter = NoRideZone.NoRideAt(new Vector3(500f, 0.5f, 500f));
                NoRideZone.Motor = was;
                Check("zones: a motor-only zone stops the scooter, not the bike", !bike && scooter, bike + "/" + scooter);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        static bool Has(UnityEngine.InputSystem.InputAction a, string path)
        {
            if (a == null) return false;
            foreach (var b in a.bindings) if (string.Equals(b.path, path, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        // ================================================================== on the bench

        /// <summary>share.json with the core ports moved onto the test ground (z 30, clear of the bike bench).</summary>
        public static ShareSystem BuildTestShare(RideTests.Bench b)
        {
            var c = FileContent();
            var pa = c.Port("port_a"); pa.x = 20f; pa.z = 30f; pa.yaw = 0f;
            var pb = c.Port("port_b"); pb.x = 0f; pb.z = 30f; pb.yaw = 0f;
            var pc = c.Port("port_c"); pc.x = -20f; pc.z = 30f; pc.yaw = 0f;
            c.zones.Clear();
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.ShareJsonPath);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(GameAssembler.ShareModelPath);   // the scenes' materials, not the stand-in's (R1 #13)
            var sys = GameAssembler.BuildShare(b.rig.game.transform, ta, c, model);
            sys.HookSaves(); sys.HookReset();
            Physics.SyncTransforms();
            return sys;
        }

        static void SetSpeed(BikeRider r, float v)
        {
            var f = typeof(BikeRider).GetField("v", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            if (f != null) f.SetValue(r, v);
        }

        static void Drive(GamePlayer p, BikeRider r, float throttle, float brake, float seconds)
        {
            r.useScripted = true; r.scriptedPedal = throttle; r.scriptedBrake = brake; r.scriptedSteer = 0f; r.scriptedHard = false;
            int n = Mathf.RoundToInt(seconds / 0.02f);
            for (int i = 0; i < n; i++) p.Tick(0.02f);
        }

        static void TestRiding(RideTests.Bench b, ShareSystem sys)
        {
            var r = b.rider; var p = b.rig.player; var m = sys.Model; var c = sys.Content;
            Check("bench: 8 scooters, 3 ports, start stock docked at the slot poses", sys.scooters.Length == 8 && sys.ports.Length == 3
                && (sys.Scooter(m.Docked("port_a", 0).id).transform.position - sys.Port("port_a").slots[0].position).magnitude < 0.01f, sys.scooters.Length + " scooters");
            var s = sys.Scooter(m.Docked("port_a", 0).id);
            int hidden = 0; foreach (var x in sys.scooters) if (x.Hidden) hidden++;
            Check("bench: offline scooters hidden and not usable", hidden == 2, hidden);
            Check("prompt: not signed up shows the sign-up line, locked", s.Locked && s.Prompt == c.promptSignUp, s.Prompt);
            m.SignUp(true);
            Check("prompt: signed up shows Rent (hold)", !s.Locked && s.Prompt == c.promptRent && s.holdToUse, s.Prompt);
            // rent and get on
            p.Teleport(s.transform.position - s.transform.right * 0.9f, 0f, 0f);
            s.Interact(b.rig.it);
            Check("rent: unlocked and getting on", m.HasRental && m.Data.rentalVehicle == s.vehicleId && r.State == RideState.Mounting && r.Bike == s, r.State + " " + m.Data.rentalVehicle);
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            var cc = p.Controller;
            Check("rent: riding the scooter, controller 0.30 / 0.16 / 20, eye 1.45", r.State == RideState.Riding && Near(cc.radius, 0.3f, 1e-4f) && Near(cc.stepOffset, 0.16f, 1e-4f) && Near(cc.slopeLimit, 20f, 1e-3f) && Near(p.EyeHeightNow, 1.45f, 0.01f),
                r.State + " " + cc.radius + "/" + cc.stepOffset + "/" + p.EyeHeightNow.ToString("0.000"));
            Check("rent: the bike's ride state does not touch the own bike", b.bike.Rider == null && r.OwnBike == null, "ok");
            // straight lane at z 36, heading +x
            r.ForceDismount(null, true);
            s.Park(new Vector3(-35f, 0.02f, 36f), 90f); Physics.SyncTransforms();
            r.Mount(s, true);
            float maxV = 0f;
            r.useScripted = true; r.scriptedPedal = 1f; r.scriptedBrake = 0f; r.scriptedSteer = 0f;
            for (int i = 0; i < 400; i++) { p.Tick(0.02f); maxV = Mathf.Max(maxV, r.Speed); }
            Check("speed: full throttle reaches and holds 5.56 m/s (20 km/h), never above", r.Speed > 5.45f && maxV <= 5.561f, r.Speed.ToString("0.000") + " max " + maxV.ToString("0.000"));
            Check("speed: the scooter follows the rider", (s.transform.position - r.ParkedOrigin).magnitude < 0.05f, (s.transform.position - r.ParkedOrigin).magnitude);
            // allocation
            long a0 = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 300; i++) p.Tick(0.016f);
            long a1 = GC.GetAllocatedBytesForCurrentThread();
            Check("alloc: 0 B per riding tick on the scooter (300 ticks)", a1 - a0 == 0, (a1 - a0) + " B");
            // pavement mode: refused while moving, then capped at 1.67
            Check("mode: refused while moving", !s.ToggleMode(Mathf.Abs(r.Speed) < 0.05f) && !s.Pavement, s.Pavement);
            r.ForceDismount(null, true);
            s.Park(new Vector3(-35f, 0.02f, 36f), 90f); Physics.SyncTransforms();
            r.Mount(s, true);
            Check("mode: switched on while stopped", s.ToggleMode(true) && s.Pavement, s.Pavement);
            Drive(p, r, 1f, 0f, 5f);
            Check("mode: pavement mode caps at 1.67 m/s (6 km/h)", r.Speed <= 1.671f && r.Speed > 1.5f, r.Speed.ToString("0.000"));
            Drive(p, r, 0f, 1f, 2f);
            s.ToggleMode(true);
            Check("mode: back to road mode", !s.Pavement, s.Pavement);
            // empty battery: no drive
            float batKeep = s.Battery;
            m.SetBattery(s.vehicleId, 0f);
            SetSpeed(r, 0f);
            Drive(p, r, 1f, 0f, 3f);
            Check("battery: 0 % gives no drive", !s.CanDrive && Mathf.Abs(r.Speed) < 0.05f, r.Speed.ToString("0.000"));
            m.SetBattery(s.vehicleId, 0.05f);
            Drive(p, r, 1f, 0f, 6f);
            Check("battery: 5 % caps near 3.28 m/s", r.Speed > 3.0f && r.Speed < 3.3f, r.Speed.ToString("0.00"));
            m.SetBattery(s.vehicleId, batKeep);
            Drive(p, r, 0f, 1f, 3f);
            // temporary stop and resume
            string why = r.TryDismount();
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            Check("stop: getting off away from a port = temporary stop, meter running", why == null && !r.Active && m.Data.temporaryStop && m.HasRental, (why ?? "ok") + " stop " + m.Data.temporaryStop);
            Check("stop: the parked rental offers Ride to the renter", !s.Locked && s.Prompt == c.promptRide && !sys.CanReturnNow, s.Prompt);
            s.Interact(b.rig.it);
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            Check("stop: resume gets on again, temporary stop off", r.State == RideState.Riding && !m.Data.temporaryStop, r.State + " " + m.Data.temporaryStop);
            // return in a free slot of port A (slot 0 is free now: this scooter came from it)
            var port = sys.Port("port_a");
            int free = m.FirstFreeSlot("port_a");
            r.ForceDismount(null, true);
            var slot = port.slots[free];
            s.Park(slot.position - slot.forward * 0.5f + slot.right * 0.3f, slot.eulerAngles.y + 12f); Physics.SyncTransforms();   // off the axis (R1 #1)
            r.Mount(s, true);
            why = r.TryDismount();
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            Check("return: getting off near a free slot (0.58 m off, 12 deg) snaps it in and allows the return", sys.CanReturnNow && sys.ReturnPort == "port_a" && sys.ReturnSlot == free
                && (s.transform.position - slot.position).magnitude < 0.01f, (why ?? "ok") + " " + sys.ReturnPort + " " + sys.ReturnSlot + " " + (s.transform.position - slot.position).magnitude.ToString("0.00"));
            int rcBefore = m.Data.receipts.Count;
            GameState.Data.playSeconds += 20 * 60;
            var rc = sys.Return(true);
            Check("return: receipt (>= 400 yen after 20 min), docked, no rental, Rent again", rc != null && rc.yen >= 400 && !m.HasRental && m.Docked("port_a", free) != null && s.Prompt == c.promptRent
                && m.Data.receipts.Count == rcBefore + 1, rc != null ? rc.yen + " yen" : "null");
            // save while riding a scooter, load
            var s2 = sys.Scooter(m.Docked("port_b", 0).id);
            p.Teleport(s2.transform.position - s2.transform.right * 0.9f, 0f, 0f);
            s2.Interact(b.rig.it);
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            var save = b.rig.save;
            bool wrote = save != null && save.WriteManual(2, "Share test", false);
            r.ForceDismount(null, true);
            if (save != null) save.LoadSlot(SaveKind.Manual, 2);
            Check("save: a save made on a rented scooter loads on it", wrote && r.State == RideState.Riding && r.Bike == s2 && m.HasRental && m.Data.rentalVehicle == s2.vehicleId, wrote + " " + r.State);
            r.ForceDismount(null, true);
            GameState.NewGame("evening", 18 * 60 + 40);
            Check("new game: start stock again, no rental, not signed up", !m.HasRental && !m.Data.signedUp && m.FreeVehicles("port_a", false) == 3, m.FreeVehicles("port_a", false));
            // story setter: the world follows the model (review R1 #3)
            var hiddenBefore = 0; foreach (var x in sys.scooters) if (x.Hidden) hiddenBefore++;
            m.SetStock("port_c", 3);
            int shown = 0; foreach (var x in sys.scooters) { var v = m.Vehicle(x.vehicleId); if (v.port == "port_c" && v.slot >= 0 && x.solid[0].enabled && (x.transform.position - sys.Port("port_c").slots[v.slot].position).magnitude < 0.01f) shown++; }
            Check("story: SetStock puts visible scooters into the slots", shown == 3, shown + " of 3 (hidden before " + hiddenBefore + ")");
            // a refused mount does not start the meter (review R1 #4)
            var s3 = sys.Scooter(m.Docked("port_c", 0).id);
            m.SignUp(true);
            p.Teleport(s3.transform.position - s3.transform.right * 0.9f, 0f, 0f);
            b.rig.game.SetPhone(PhoneState.InHand);
            s3.Interact(b.rig.it);
            b.rig.game.SetPhone(PhoneState.Down);
            Check("rent: refused to get on (phone up) = no rental, the reason on the scooter's prompt", !m.HasRental && !r.Active && s3.Locked, s3.Prompt);
            r.useScripted = false;
        }
    }
}
