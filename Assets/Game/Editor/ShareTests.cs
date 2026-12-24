// ShareTests.cs  -  checks of the rental e-scooters (Design/Scooter/BUILD_PROMPT.md 6, gate SC1).
//   Game.EditorTools.ShareTests.RunBatch   edit mode: ShareModel (start stock, sign-up and quiz, reserve and expiry, unlock failure,
//                                          renting, battery drain and cap, fare, full port, return and receipts, story setters, save
//                                          round trip), share.json, the Mode / App4 inputs, motor-only zones, and the scooter on the
//                                          ride bench driven by GamePlayer.Tick: prompts, rent and get on, top speed 5.56 holds, pavement
//                                          mode cap and stop-only switch, empty battery = no drive, temporary stop and resume, return
//                                          in a slot, save / load while riding, 0 B per riding tick, and the full-review block
//                                          TestReview (getting off between docked scooters, the way out of a slot, the lines of a
//                                          rental, skipped time, steering column, view while snapping). Exit 0 = no FAIL.
// Run: Tools/unity/run_method.sh Game.EditorTools.ShareTests.RunBatch
using System;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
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
                TestOtherLanguage();                                             // review round 3
                var b = RideTests.BuildBench();
                SetStatic(typeof(GameRoot), "I", b.rig.game);
                SetStatic(typeof(SaveSystem), "Instance", b.rig.save);
                GameState.NewGame("evening", 18 * 60 + 40);
                b.rig.game.SetMode(GameMode.Playing);
                var sys = BuildTestShare(b);
                TestRiding(b, sys);
                TestDevCommands(sys);
                TestReview(b, sys);
                TestSignsAndParked(sys);
                TestSeams(b, sys);                                               // FR S
                TestArms(b, sys);                                                // R5V-1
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

        /// <summary>R3F-6: Windows set to German writes a decimal comma; the game's English texts keep the point. And no other code of the game writes
        /// or reads a number in the player's language (the tools and overlays of the developers may).</summary>
        static void TestOtherLanguage()
        {
            var was = CultureInfo.CurrentCulture; var sb = new StringBuilder(); string german;
            try
            {
                CultureInfo.CurrentCulture = new CultureInfo("de-DE"); german = 1.2f.ToString("0.0");
                typeof(ShareApp).GetMethod("AppendMetres", BindingFlags.Static | BindingFlags.NonPublic).Invoke(null, new object[] { sb, 1240 });
            }
            finally { CultureInfo.CurrentCulture = was; }
            Check("R3F-6: 1240 m on a German Windows", german == "1,2" && sb.ToString() == "1.2 km", german + " -> " + sb);
            var own = new Regex("\\.ToString\\(\"[^\"]*\\.[0#]+[^\"]*\"\\)|\\.ToString\\(\"[FNRG][0-9]*\"\\)|(float|double)\\.(Try)?Parse\\([^,)]*(, out [^,)]*)?\\)"); string found = ""; int files = 0;
            foreach (var dir in new[] { "Assets/Game/Runtime", "Assets/Iwatsuki/Scripts" })
                foreach (var f in Directory.GetFiles(dir, "*.cs", SearchOption.AllDirectories))
                {
                    string n = Path.GetFileNameWithoutExtension(f); if (n.StartsWith("Perf", StringComparison.Ordinal) || n.Contains("Smoke") || n.Contains("DevCommands")) continue;
                    files++; foreach (Match m in own.Matches(File.ReadAllText(f))) found += n + ": " + m.Value + "; ";
                }
            Check("R3F-6: every decimal number is written and read with a point", files > 100 && found == "", files + " files " + found);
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
            var pc = c.Port("port_c"); var def = ShareContent.Default().Port("port_c");
            Check("content: port C is in the coin park on Pref. Road 2, inside the playable core (03-1); the built-in default says the same", pc.lot == "lot_p2nw_05" && Near(pc.x, 286.12f, 0.01f) && Near(pc.z, 19.03f, 0.01f)
                && def.x == pc.x && def.z == pc.z && def.yaw == pc.yaw && def.label == pc.label, pc.lot + " " + pc.x + ", " + pc.z);
            var graph = new WalkGraph(PhoneContent.Parse<WalkGraphFile>(AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PhoneContentDir + "/walkgraph.json")));
            string far = null;
            foreach (var q in c.ports) if (!q.listOnly) { float d = graph.SnapTo(new Vector2(q.x, q.z)).distance; if (d > 25f) far = q.id + " " + d.ToString("0.0") + " m"; }
            Check("content: every core port is within 25 m of the phone's walk graph, so a route ends there (03-1)", far == null, far ?? "ok");
            Check("content: the station row routes to the map's station place (03-6)", c.Port("port_station").place == "station" && c.Port("port_a").place == "", c.Port("port_station").place);
            var dp = ShareContent.EScooterDefault();
            Check("content: calm bends, rear probe and walking back at 1.0 m/s, the same in the built-in default", p.sideAccel == 3.3f && p.steerRateFast == 60f && p.steerFastSpeed == 3f && p.probeBack == 0.47f && p.walkBackSpeed == 1f
                && dp.sideAccel == p.sideAccel && dp.steerRateFast == p.steerRateFast && dp.steerFastSpeed == p.steerFastSpeed && dp.probeBack == p.probeBack && dp.walkBackSpeed == p.walkBackSpeed, p.sideAccel + "/" + p.probeBack + "/" + p.walkBackSpeed);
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
            Check("model: an empty battery ends the ride where it stands (operator pickup, scooter offline)", st != null && st.toPort == ShareModel.Pickup && !m4.HasRental && m4.Vehicle(c0).offline && st.yen == 200, st != null ? st.toPort : "null");
            // a load is not charging time (04-9)
            var m5 = new ShareModel(c);
            m5.Tick(0.0);
            m5.SetBattery(c0, 0.40f);
            m5.Adopt(JsonUtility.FromJson<ShareSave>(JsonUtility.ToJson(m5.Data)));
            m5.Tick(6000.0); float afterLoad = m5.Vehicle(c0).battery; m5.Tick(6060.0);
            Check("model: the play time of a loaded save does not charge docked scooters (04-9)", Near(afterLoad, 0.40f, 1e-4f) && Near(m5.Vehicle(c0).battery, 0.41f, 1e-4f), afterLoad + " / " + m5.Vehicle(c0).battery);
            // skipped town time (04-15)
            m5.SignUp(true); m5.Rent(a0, 7000.0, "18:10");
            m5.SetBattery(c0, 0.40f); m5.Skip(40f);
            var sk = m5.Return("port_a", 0, 7060.0, "18:51", true);
            Check("model: 1 min of play and 40 skipped min are 41 min and 600 yen on the receipt; docked scooters charged (04-15)", sk != null && Near(sk.minutes, 41f, 0.01f) && sk.yen == 600 && Near(m5.Vehicle(c0).battery, 0.80f, 1e-3f), sk != null ? sk.minutes + " min " + sk.yen + " yen" : "null");
            m5.Reserve(a1, 8000.0); m5.Skip(29f); m5.Tick(8000.0); bool held = m5.Data.reservedVehicle == a1; m5.Skip(2f); m5.Tick(8000.0);
            Check("model: a reservation runs out over skipped time too", held && m5.Data.reservedVehicle == "", held + " / " + m5.Data.reservedVehicle);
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

        // ================================================================== full review, package C (findings 01-5, 04-1..04-15, 11-15)

        static string Off(GamePlayer p, BikeRider r)
        {
            string why = r.TryDismount();
            for (int i = 0; i < 40 && r.Active && why == null; i++) p.Tick(0.02f);
            Physics.SyncTransforms();
            return why;
        }

        static void TestReview(RideTests.Bench b, ShareSystem sys)
        {
            var r = b.rider; var p = b.rig.player; var c = sys.Content;
            GameState.NewGame("evening", 18 * 60 + 40);
            var m = sys.Model;
            var port = sys.Port("port_a");
            var s = sys.Scooter(m.Docked("port_a", 1).id);                       // the middle one: docked neighbours left and right
            Check("prompt: a refusal has no key in front (04-14)", s.Locked && !s.PromptHasKey, s.Prompt);
            m.SignUp(true);
            Check("prompt: Rent has the key", !s.Locked && s.PromptHasKey, s.Prompt);
            Check("mount lines: crouched or no room is not answered with the line for getting off (01-5)", sys.MountLine("crouched") != BikeContent.Current.promptNoRoom && sys.MountLine("no room") != BikeContent.Current.promptNoRoom, sys.MountLine("no room"));

            // rent in the slot while crouched, full throttle at the rail: it stands, the line says how to back out, and that works (04-2, 04-6)
            p.Teleport(s.transform.position - s.transform.forward * 1.4f, 0f, 0f);
            p.SetCrouched(true, true);
            s.Interact(b.rig.it);
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            Check("rent: crouched in the open works, the player stands up", r.State == RideState.Riding && r.Bike == s, r.State);
            Vector3 feet = p.transform.position;
            Drive(p, r, 1f, 0f, 1f);
            Vector3 way = p.transform.position - feet; way.y = 0f;
            Check("slot: throttle for 1 s moves less than 2 cm and the prompt names the brake key", way.magnitude < 0.02f && r.PromptLine != null && r.PromptLine.EndsWith(BikeContent.Current.promptBackOut), (way.magnitude * 100f).ToString("0.0") + " cm, " + (r.PromptLine ?? "no line"));

            // getting off in the slot: neither onto nor into a neighbour (04-1)
            string why = Off(p, r);
            Check("slot: getting off between two docked scooters ends on the ground, free", why == null && !r.Active && p.transform.position.y < 0.2f && RideTests.Free(p, s.transform), (why ?? "ok") + " " + p.transform.position.ToString("0.00"));
            Check("slot: the line sends the player to the app", r.PromptLine == c.promptInSlot, r.PromptLine ?? "none");
            r.Mount(s, true);
            feet = p.transform.position;
            Drive(p, r, 0f, 1f, 2f);
            way = p.transform.position - feet; way.y = 0f;
            Check("slot: holding the brake for 2 s backs out at least 1 m", way.magnitude >= 1f, way.magnitude.ToString("0.00") + " m");
            Drive(p, r, 0f, 0f, 0.5f);

            // off away from a port: the meter runs (04-13)
            r.ForceDismount(null, true);
            s.Park(new Vector3(-35f, 0.02f, 36f), 90f); Physics.SyncTransforms();
            r.Mount(s, true);
            Drive(p, r, 0f, 0f, 5f);                                             // earlier lines are over
            why = Off(p, r);
            Check("stop: off away from a port says that the meter keeps running", why == null && r.PromptLine == c.promptMeterRuns, r.PromptLine ?? "none");
            r.Mount(s, true);
            Check("mount: getting on again within the 4 s takes the line of the stop away", r.PromptLine == null, r.PromptLine ?? "none");
            // a low battery is told once per rental, an empty one once
            Drive(p, r, 0f, 0f, 5f);
            m.SetBattery(s.vehicleId, 0.11f);
            string l0 = r.PromptLine; m.Drive(1000f); string l1 = r.PromptLine;                // 0.11 -> 0.085
            Drive(p, r, 0f, 0f, 4f);
            m.Drive(100f); m.SetBattery(s.vehicleId, 0.07f); string l2 = r.PromptLine;
            m.SetBattery(s.vehicleId, 0f); string l3 = r.PromptLine;
            Check("battery: one line when it gets low, none again, one when it is empty", l0 == null && l1 == c.promptLowBattery && l2 == null && l3 == c.promptEmpty, (l0 ?? "-") + " / " + (l1 ?? "-") + " / " + (l2 ?? "-") + " / " + (l3 ?? "-"));
            // off with an empty battery: the line says that the ride may end here, not that the meter keeps running (R2G-2)
            Drive(p, r, 0f, 0f, 5f);
            why = Off(p, r);
            Check("stop: off with an empty battery says that the ride can end here (R2G-2)", why == null && r.PromptLine == c.promptStranded && sys.CanReturnNow && !sys.InFreeSlot, (why ?? "off") + ", " + (r.PromptLine ?? "none"));
            r.Mount(s, true);
            m.SetBattery(s.vehicleId, 0.8f);
            using (var h = new RideTests.HintBench(b.rig))                       // the keys of the first rental ride, the pavement mode among them (R2P-5)
            {
                h.Run(0.3f); string keys = b.rig.it.hud.prompt.text;
                Check("hint: the first rental ride names its keys with the pavement mode (R2P-5)", h.hints.Showing == (int)FirstHints.Hint.RideScooter && keys.Contains(GameInput.KeyLabel(GameInput.RideMode) + "  " + c.promptPavementOn)
                    && keys.Contains(GameInput.KeyLabel(GameInput.RideBell) + "  Bell") && !keys.Contains("Faster"), keys);
            }

            // the steering column shows the real steering angle (04-10)
            var f = typeof(BikeRider).GetField("steer", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            float a5 = -1f, a20 = -1f;
            if (s.steer != null)
            {
                Quaternion rest = s.steer.localRotation;
                f.SetValue(r, 5f); for (int i = 0; i < 25; i++) s.Follow(s.transform.position, 90f, 0f, 0f, false, 0.02f);
                a5 = Quaternion.Angle(rest, s.steer.localRotation);
                f.SetValue(r, 20f); for (int i = 0; i < 25; i++) s.Follow(s.transform.position, 90f, 0f, 0f, false, 0.02f);
                a20 = Quaternion.Angle(rest, s.steer.localRotation);
                f.SetValue(r, 0f);
            }
            Check("steering column: 5 deg shows as 5, 20 as 20", Near(a5, 5f, 0.5f) && Near(a20, 20f, 0.5f), a5.ToString("0.0") + " / " + a20.ToString("0.0"));

            // getting off 30 deg off the slot: the view keeps its direction while the scooter turns in (04-5)
            r.ForceDismount(null, true);
            var slot = port.slots[m.FirstFreeSlot("port_a")];
            s.Park(slot.position - slot.forward * 0.3f, slot.eulerAngles.y + 30f); Physics.SyncTransforms();
            r.Mount(s, true); Drive(p, r, 0f, 0f, 0.1f);
            float view = p.head.eulerAngles.y, last = s.Yaw, turn = 0f, off = 0f;
            why = r.TryDismount();
            for (int i = 0; i < 40; i++)
            {
                if (r.Active) p.Tick(0.02f);
                turn = Mathf.Max(turn, Mathf.Abs(Mathf.DeltaAngle(last, s.Yaw))); last = s.Yaw;
                off = Mathf.Max(off, Mathf.Abs(Mathf.DeltaAngle(view, p.head.eulerAngles.y)));
            }
            Check("snap: 30 deg off, the view stays within 0.1 deg and the scooter turns in smoothly", why == null && !r.Active && off < 0.1f && turn < 10f && turn > 0.5f && Near(Mathf.DeltaAngle(s.Yaw, slot.eulerAngles.y), 0f, 0.1f),
                (why ?? "ok") + " view " + off.ToString("0.00") + ", scooter " + turn.ToString("0.0") + " deg per tick");

            // skipped town time through GameState (04-15): the live service, then the stored state of a scene without one
            SetStatic(typeof(ShareSystem), "I", sys);
            ShareSystem.HookSkips(); ShareSystem.HookSkips();                    // hooked once, however often it is called
            float before = m.Minutes(GameState.Data.playSeconds);
            GameState.SkipMinutes(40f);
            float after = m.Minutes(GameState.Data.playSeconds);
            SetStatic(typeof(ShareSystem), "I", null);
            GameState.Data.share = JsonUtility.FromJson<ShareSave>(JsonUtility.ToJson(m.Data));
            double start = GameState.Data.share.rentalStart;
            GameState.SkipMinutes(10f);
            Check("skipped time: the meter counts it once, in the town and on the station", Near(after - before, 40f, 0.01f) && Near((float)(start - GameState.Data.share.rentalStart), 600f, 0.1f) && Near(m.Minutes(GameState.Data.playSeconds), after, 0.01f),
                (after - before).ToString("0.0") + " min, " + (start - GameState.Data.share.rentalStart).ToString("0") + " s");
            GameState.Data.share = new ShareSave();

            // a load and a new game take the player off without a line
            r.Mount(s, true); Drive(p, r, 0f, 0f, 5f);
            GameState.NewGame("evening", 18 * 60 + 40);
            Check("new game: off the scooter without a rental line", !r.Active && r.PromptLine == null, r.PromptLine ?? "none");

            string d; bool ok = RideTests.LoopGroupsOk(sys.gameObject, typeof(ShareAudio), out d);
            Check("audio: the scooter's loops are on Positional, one-shots on Props (11-15)", ok, d);
            r.useScripted = false;
        }

        /// <summary>The port signs and number plates (04-4) and the merged scooter for the ones parked further away (12-9).</summary>
        static void TestSignsAndParked(ShareSystem sys)
        {
            Check("signs: no TextMesh (unlit, seen through walls) in the rental service", sys.GetComponentsInChildren<TextMesh>(true).Length == 0, sys.GetComponentsInChildren<TextMesh>(true).Length);
            var seen = new System.Collections.Generic.HashSet<Vector2>();
            foreach (var port in sys.ports)
            {
                Transform f = port.transform.Find("Sign_Front"), k = port.transform.Find("Sign_Back"), plate = port.transform.Find("Sign_Plate"), post = port.transform.Find("Sign_Post");
                bool both = f != null && k != null && plate != null && post != null;
                Check("signs: " + port.portId + " has a picture on both faces", both, both ? "ok" : "missing");
                if (!both) continue;
                // a quad shows its picture the right way round to a viewer who looks along its +Z with its +X to the right
                Check("signs: " + port.portId + " reads the right way round from the slots and from behind", Vector3.Dot(f.forward, port.transform.forward) > 0.999f && Vector3.Dot(f.right, port.transform.right) > 0.999f
                    && Vector3.Dot(k.forward, -port.transform.forward) > 0.999f && Vector3.Dot(k.up, port.transform.up) > 0.999f, f.localEulerAngles + " " + k.localEulerAngles);
                var pb = post.GetComponent<Renderer>().bounds; var sb = plate.GetComponent<Renderer>().bounds;
                Check("signs: " + port.portId + " post ends under the plate, both pictures in front of its faces", pb.max.y <= sb.min.y + 0.001f && f.localPosition.z < plate.localPosition.z - plate.localScale.z * 0.5f && k.localPosition.z > plate.localPosition.z + plate.localScale.z * 0.5f,
                    pb.max.y.ToString("0.000") + " / " + sb.min.y.ToString("0.000"));
                Check("signs: " + port.portId + " material is lit, depth-tested and does not glow", SignMat(f, seen), f.GetComponent<Renderer>().sharedMaterial);
            }
            foreach (var s in sys.scooters)
                Check("number plate: " + s.vehicleId + " has its own picture, read from behind", s.plate != null && SignMat(s.plate.transform, seen) && Vector3.Dot(s.plate.transform.forward, s.transform.forward) > 0.999f, s.plate);

            ShareScooter t = null; foreach (var s in sys.scooters) if (!s.Hidden && !s.Ridden && !s.RentedByPlayer) { t = s; break; }
            if (t == null || t.parked == null) { Debug.Log("FTF-CHECK share parked: SKIP (own model missing)"); return; }
            Vector3 at = t.transform.position; var q0 = t.transform.rotation;
            t.transform.rotation = Quaternion.identity;                          // boxes of turned parts are bigger than the parts
            if (t.wheelF != null) t.wheelF.localRotation = Quaternion.identity;
            if (t.wheelR != null) t.wheelR.localRotation = Quaternion.identity;
            t.ShowFor(at + Vector3.forward * 10f);
            int parts, tris; Bounds pbx; int mats; Census(t, out parts, out tris, out pbx, out mats);
            Check("parked: 10 m away the merged mesh stands in for every part; lock LED, number and the dark patch on the ground stay", t.parked.enabled && parts == 0 && t.lockLed.enabled && t.plate.enabled && t.contact != null && t.contact.enabled, parts + " parts still drawn");
            var mesh = t.parked.GetComponent<MeshFilter>().sharedMesh;
            var uvs = new System.Collections.Generic.HashSet<float>(); foreach (var u in mesh.uv) uvs.Add(u.x);
            Check("parked: the merged mesh has all triangles and one palette entry per material", mesh.GetIndexCount(0) / 3 == tris && mesh.subMeshCount == 1 && uvs.Count == mats, mesh.GetIndexCount(0) / 3 + " of " + tris + " tris, " + uvs.Count + " of " + mats + " materials");
            var mb = t.parked.bounds;
            Check("parked: the merged mesh stands where the parts stand", (mb.center - pbx.center).magnitude < 0.03f && (mb.size - pbx.size).magnitude < 0.05f, mb + " / " + pbx);
            t.ShowFor(at + Vector3.forward * 5f);
            Census(t, out parts, out tris, out pbx, out mats);
            Check("parked: 5 m away the parts are back", !t.parked.enabled && parts > 10, parts);
            t.ShowFor(at + Vector3.forward * 10f); t.SetShown(false);
            Census(t, out parts, out tris, out pbx, out mats);
            Check("parked: a hidden scooter shows nothing", !t.parked.enabled && parts == 0 && !t.lockLed.enabled && !t.plate.enabled, parts);
            t.SetShown(true); t.ShowFor(at);
            t.transform.rotation = q0;
        }

        /// <summary>Lit (Standard), opaque, hardly emissive, and a part of the atlas that no other sign or plate uses.</summary>
        static bool SignMat(Transform quad, System.Collections.Generic.HashSet<Vector2> seen)
        {
            var m = quad.GetComponent<Renderer>().sharedMaterial;
            return m != null && m.shader.name == "Standard" && m.renderQueue <= 2500 && m.mainTexture != null && m.GetColor("_EmissionColor").maxColorComponent <= 0.1f && seen.Add(m.mainTextureOffset);
        }

        /// <summary>The scooter's parts without the rider, the glow, the LED, the number and the merged mesh: how many are drawn, and the
        /// triangles, bounds and materials of all of them.</summary>
        static void Census(ShareScooter s, out int drawn, out int tris, out Bounds bounds, out int mats)
        {
            drawn = tris = 0; bounds = new Bounds(); bool any = false; var set = new System.Collections.Generic.HashSet<string>();
            foreach (var r in s.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (r == s.parked || r == s.lockLed || r == s.plate || r == s.contact || r.gameObject == s.roadGlow || Array.IndexOf(s.riderParts, r) >= 0) continue;
                if (r.enabled) drawn++;
                var mesh = r.GetComponent<MeshFilter>().sharedMesh;
                for (int i = 0; i < mesh.subMeshCount; i++) tris += (int)(mesh.GetIndexCount(i) / 3);
                foreach (var m in r.sharedMaterials) set.Add(Array.IndexOf(s.batteryBars, r) >= 0 ? "bar" : m.name);
                if (any) bounds.Encapsulate(r.bounds); else { bounds = r.bounds; any = true; }
            }
            mats = set.Count;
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

        // ---- R5V-1
        /// <summary>The rider's arms on the scooter, the bar turned by its own Follow; the same measures as on the bike.</summary>
        static void TestArms(RideTests.Bench b, ShareSystem sys)
        {
            var r = b.rider; ShareScooter s = null;
            foreach (var x in sys.scooters) if (!x.Hidden && !x.Ridden && !x.RentedByPlayer) { s = x; break; }
            if (s == null || s.parked == null) { Check("arms: the scooter's own model is there (R5V-1)", false, GameAssembler.ShareModelPath); return; }
            if (r.Active) r.ForceDismount(null, true);
            Vector3 at = s.transform.position; float yaw = s.Yaw;
            var steer = typeof(BikeRider).GetField("steer", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            Func<int> drawn = () => { int n = 0; foreach (var x in s.riderParts) if (x.enabled) n++; return n; };
            try
            {
                s.Park(new Vector3(-35f, 0.02f, 36f), 90f); Physics.SyncTransforms();
                int parked = drawn(); r.Mount(s, true); int ridden = drawn();
                Action<float> turn = deg => { steer.SetValue(r, deg); s.Follow(new Vector3(-35f, 0.02f, 36f), 90f, 14f, 0f, false, 1f); };      // 1 s: the bar follows with 120 deg/s
                string seen, bad = RideTests.ArmsWrong(s.arms, s.steer, -s.Profile.seatBack, turn, out seen);
                Check("arms: scooter, bar from lock to lock: hands on the grips, shoulders still, elbows bend (R5V-1)", bad == "", bad + seen);
                turn(-35f); r.ForceDismount(null, true); int off = drawn();
                bool fresh = s.arms.sides.Length == 2; foreach (var a in s.arms.sides) fresh &= (a.upper.localPosition - a.shoulder).magnitude < 1e-4f;
                Check("arms: drawn only while riding, at the straight bar again once parked (R5V-1)", parked == 0 && ridden == 6 && off == 0 && fresh, parked + " / " + ridden + " / " + off + ", " + fresh);
            }
            finally
            {
                if (r.Active) r.ForceDismount(null, true);
                s.Park(at, yaw); Physics.SyncTransforms();
            }
        }

        // ---- FR S
        /// <summary>13-18, the rental scooter: a load of a save made on foot in every state of the ride ends ride and rental; the timed autosave
        /// on the way; a rental over midnight.</summary>
        static void TestSeams(RideTests.Bench b, ShareSystem sys)
        {
            var r = b.rider; var p = b.rig.player; var m = sys.Model; var save = b.rig.save; var set = GameSettings.Current;
            string dir0 = SaveSystem.DirectoryOverride; int min0 = set.autosaveMinutes;
            string dir = System.IO.Path.GetFullPath("Temp/share_seams"); System.IO.Directory.CreateDirectory(dir);
            try
            {
                SaveSystem.DirectoryOverride = dir; SaveSystem.InvalidateInfoCache();
                if (r.Active) r.ForceDismount(null, true);
                GameState.NewGame("evening", 23 * 60 + 58);
                m.SignUp(true);
                var s = sys.Scooter(m.Docked("port_a", 0).id); Vector3 dock = s.transform.position;
                var before = save.Capture(SaveKind.Manual, 3, "Seam before the rental");
                m.Rent(s.vehicleId, GameState.Data.playSeconds, GameState.ClockText());
                string bad = RideTests.LoadWhileRiding(b.rig, r, s, new Vector3(-35f, 0.02f, 36f), 90f);
                Check("seam: a load while getting on, riding or getting off puts the renter back on foot where he was saved (13-18)", bad == "", bad == "" ? "3 states" : bad);
                Check("seam: ... the rental of that save still runs", m.HasRental && m.Data.rentalVehicle == s.vehicleId && !m.Data.riding, m.Data.rentalVehicle + ", riding " + m.Data.riding);

                s.Park(new Vector3(-35f, 0.02f, 36f), 90f); Physics.SyncTransforms();                // out of the slot the save had it in
                r.Mount(s, true); Drive(p, r, 1f, 0f, 2f);
                set.autosaveMinutes = 5; save.TickAutosaveTimer(5f * 60f + 1f); set.autosaveMinutes = min0;
                var d = SaveSystem.Read(SaveKind.Auto, 0);
                Check("seam: the timed autosave comes due while riding: written with the ride, which goes on (13-18)", d != null && d.share.riding && d.share.rentalVehicle == s.vehicleId && r.State == RideState.Riding && r.Speed > 1f && !save.AutosavePending,
                    (d != null ? d.share.rentalVehicle + " riding " + d.share.riding : "no file") + ", " + r.State + " " + r.Speed.ToString("0.0"));

                // 23:58 -> 00:18: the clock counts on, the meter counts the minutes, the receipt says when
                float min = m.Minutes(GameState.Data.playSeconds);
                SetStatic(typeof(ShareSystem), "I", sys); ShareSystem.HookSkips();
                GameState.SkipMinutes(20f);
                float after = m.Minutes(GameState.Data.playSeconds);
                r.ForceDismount(null, true);
                var rc = m.Return("port_a", m.FirstFreeSlot("port_a"), GameState.Data.playSeconds, GameState.ClockText(), true);
                Check("seam: a rental over midnight costs its minutes and the receipt has both times (13-18)", Near(after - min, 20f, 0.01f) && rc != null && rc.minutes >= 20f && rc.yen == m.Fare(rc.minutes) && rc.startClock == "23:58" && rc.endClock == "00:18",
                    (after - min).ToString("0.0") + " min, " + (rc != null ? rc.startClock + " to " + rc.endClock + ", " + rc.yen + " yen" : "no receipt"));

                // the save from before the rental, loaded on the scooter
                sys.Sync();
                m.Rent(s.vehicleId, GameState.Data.playSeconds, GameState.ClockText());
                s.Park(new Vector3(-35f, 0.02f, 36f), 90f); Physics.SyncTransforms();
                r.Mount(s, true); Drive(p, r, 1f, 0f, 1f);
                save.ApplyInPlace(before);
                Check("seam: a save from before the rental: no rental, the scooter in its slot, the player on foot (13-18)", !m.HasRental && !r.Active && !b.rig.game.Riding && (s.transform.position - dock).magnitude < 0.02f && m.Data.receipts.Count == 0,
                    "rental " + m.HasRental + ", " + r.State + ", " + (s.transform.position - dock).magnitude.ToString("0.00") + " m from the slot, " + m.Data.receipts.Count + " receipts");
            }
            finally
            {
                SaveSystem.DirectoryOverride = dir0; SaveSystem.InvalidateInfoCache(); set.autosaveMinutes = min0;
                if (r.Active) r.ForceDismount(null, true);
                r.useScripted = false;
            }
        }
    }
}
