// CarRideTests.cs  -  edit-mode checks of the car rides on the game side (Design/CarRides/BUILD_PROMPT.md 6.5, 8 R1).
//   Game.EditorTools.CarRideTests.RunBatch   CarMath (seated FOV, car pitch share, look cone, exit order), rides.json, the done flag,
//                                            the cabin controls (AddControls on a cabin made in code, kinds, prompts), and a whole lift
//                                            in the GameplayTests scene with a real IwTrafficSystem on the real lane graph: request,
//                                            pick-up, board (CarPassenger: seat pose, follow, FOV, pitch share, phone, traffic sim out),
//                                            stops, get out with the exit placement fallback (door side blocked -> behind the car).
//                                            Exit 0 = no FAIL.
// Not covered here (needs the frame loop): the director's 1 s departure timer after the belt, beats, the navi chime and the key of the
// hold-to-skip (all in CarRideDirector.Update, which reads Time.deltaTime and the input), the fades. The tests stand in for the timer with Release().
// Run: Tools/unity/run_method.sh Game.EditorTools.CarRideTests.RunBatch
using System;
using System.Collections.Generic;
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static class CarRideTests
    {
        static int fails, passes;
        const float Dt = 0.02f;

        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK car " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        static bool Near(float a, float b, float tol) { return Mathf.Abs(a - b) <= tol; }

        [MenuItem("Tools/Game/Car Ride Tests (edit mode)")] static void Menu() { Run(); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK car exception: FAIL " + e); }
            EditorApplication.Exit(code);
        }

        public static bool Run()
        {
            fails = passes = 0;
            var s = GameSettings.Current;
            float fov0 = s.fov; var bob0 = s.headBob;
            var savedPlayer = IwTrafficSystem.Player; var savedMode = IwTrafficSystem.PlayerMode;
            try
            {
                TestMath();
                TestContent();
                TestDoneFlag();
                TestControls();
                TestLift();
            }
            finally
            {
                s.fov = fov0; s.headBob = bob0;
                IwTrafficSystem.Player = savedPlayer; IwTrafficSystem.PlayerMode = savedMode; IwTrafficSystem.PlayerInSim = true;
                SetStatic(typeof(CarRideDirector), "Current", null);
                SetStatic(typeof(GameRoot), "I", null); SetStatic(typeof(SaveSystem), "Instance", null);
                GameState.NewGame("evening", 18 * 60 + 40);
            }
            Debug.Log("FTF-CHECK car total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        static void SetStatic(Type t, string prop, object v)
        {
            var p = t.GetProperty(prop, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
            var set = p != null ? p.GetSetMethod(true) : null;
            if (set != null) set.Invoke(null, new[] { v });
        }

        // ================================================================== pure maths

        static void TestMath()
        {
            Check("math: seated FOV 55.4 at the walking FOV 60 (§8.1)", Near(CarMath.Fov(60f), 55.4f, 1e-4f), CarMath.Fov(60f));
            Check("math: seated FOV scales with the FOV setting (80 -> 73.9)", Near(CarMath.Fov(80f), 73.9f, 0.05f) && Near(CarMath.Fov(55f), 55.4f * 55f / 60f, 1e-3f), CarMath.Fov(80f));
            Check("math: car pitch share 40 % (2 deg -> 0.8)", Near(CarMath.CarPitch(2f, 1f), 0.8f, 1e-5f), CarMath.CarPitch(2f, 1f));
            Check("math: car pitch capped at 1.5 deg both ways", Near(CarMath.CarPitch(10f, 1f), 1.5f, 1e-5f) && Near(CarMath.CarPitch(-10f, 1f), -1.5f, 1e-5f), CarMath.CarPitch(10f, 1f) + " / " + CarMath.CarPitch(-10f, 1f));
            Check("math: car pitch half at head bob Reduced, none at Off", Near(CarMath.CarPitch(2f, 0.5f), 0.4f, 1e-5f) && CarMath.CarPitch(2f, 0f) == 0f && Near(CarMath.CarPitch(10f, 0.5f), 0.75f, 1e-5f),
                  CarMath.CarPitch(2f, 0.5f) + " / " + CarMath.CarPitch(2f, 0f));
            float y = 150f, p = -60f;
            CarMath.ClampLook(ref y, ref p, 110f, 40f, 50f);
            float y2 = -200f, p2 = 70f;
            CarMath.ClampLook(ref y2, ref p2, 110f, 40f, 50f);
            float y3 = 30f, p3 = -10f;
            CarMath.ClampLook(ref y3, ref p3, 110f, 40f, 50f);
            Check("math: look clamped to the seat cone (yaw +-110, pitch 40 up / 50 down); inside the cone unchanged",
                  y == 110f && p == -40f && y2 == -110f && p2 == 50f && y3 == 30f && p3 == -10f, y + "/" + p + ", " + y2 + "/" + p2 + ", " + y3 + "/" + p3);
            var into = new Vector3[4];
            var seatExit = new Vector3(-1.35f, 0f, 0.1f);
            int n = CarMath.ExitCandidates(seatExit, 3.4f, into);
            Check("math: exit candidates in order: door side, behind the car, far side, in front",
                  n == 4 && into[0] == seatExit && into[1].z < -1.7f && Near(into[1].x, -0.81f, 1e-4f) && Near(into[2].x, 1.35f, 1e-4f) && Near(into[2].z, 0.1f, 1e-4f) && into[3].z > 1.7f,
                  n + ": " + into[0] + " " + into[1] + " " + into[2] + " " + into[3]);
        }

        // ================================================================== rides.json

        static void TestContent()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.RidesJsonPath);
            Check("content: rides.json present", ta != null, GameAssembler.RidesJsonPath);
            var c = CarRideContent.Load(ta != null ? ta.text : null);
            bool anyEnabled = false, stopsOk = true, kei = true, seat = true, ids = true;
            foreach (var r in c.rides)
            {
                if (r.enabled) anyEnabled = true;
                if (r.stops == null || r.stops.Length == 0 || r.pickup == null) stopsOk = false;
                if (r.VType != IwTrafficSim.VType.KeiTall) kei = false;
                if (r.seat != "front_left") seat = false;
                if (string.IsNullOrEmpty(r.id)) ids = false;
            }
            Check("content: rides.json has 2 placeholder rides, both disabled (story rule)", c.placeholder && c.rides.Count == 2 && !anyEnabled, c.rides.Count + " rides, enabled " + anyEnabled);
            Check("content: every ride has an id, a pick-up and stops, type KeiTall, seat front_left", stopsOk && kei && seat && ids, stopsOk + " / " + kei + " / " + seat + " / " + ids);
            var r2 = c.Ride("lift_placeholder_cafe_museum");
            Check("content: the second ride has a stop on the way with a 4 s dwell, then the drop-off", r2 != null && r2.stops.Length == 2 && r2.stops[0].dwell == 4f && r2.stops[0].kerb && !r2.stops[1].exit,
                  r2 != null ? r2.stops.Length + " stops" : "missing");
            Check("content: unknown id gives null; an unknown type falls back to KeiTall", c.Ride("nope") == null && new CarRideDef { type = "Tram" }.VType == IwTrafficSim.VType.KeiTall && new CarRideDef { type = "Hatch" }.VType == IwTrafficSim.VType.Hatch, "ok");
            var empty = CarRideContent.Load(null);
            var junk = CarRideContent.Load("{\"rides\":[{\"id\":\"x\"}]}");
            Check("content: no file gives an empty list; missing arrays are filled", empty.rides != null && empty.rides.Count == 0 && junk.rides.Count == 1 && junk.rides[0].stops != null && junk.rides[0].beats != null && junk.rides[0].pickup != null,
                  empty.rides.Count + " / " + junk.rides.Count);
        }

        static void TestDoneFlag()
        {
            GameState.NewGame("evening", 18 * 60 + 40);
            string f = CarRideDirector.DoneFlag("lift_test");
            bool before = GameState.Flag(f) == 0;
            GameState.SetFlag(f, 1);
            bool after = GameState.Flag(f) == 1;
            GameState.SetFlag(f, 0);
            Check("director: the done flag is ride_done_<id>, unset in a new game, settable (CR-7 skip uses it)", f == "ride_done_lift_test" && before && after, f);
        }

        // ================================================================== cabin controls

        static void TestControls()
        {
            var go = new GameObject("CabinTest");
            try
            {
                var cab = go.AddComponent<IwCabin>();
                var nested = new GameObject("Door"); nested.transform.SetParent(go.transform, false);
                var made = new List<GameObject>();
                for (int i = 0; i < CarCabinControl.HotspotNames.Length; i++)
                {
                    var h = new GameObject(CarCabinControl.HotspotNames[i]);
                    h.transform.SetParent(i == 0 ? nested.transform : go.transform, false);     // the outside handle one level deeper
                    var bc = h.AddComponent<BoxCollider>(); bc.isTrigger = true;
                    if (i == 5) h.SetActive(false);                                              // an inactive one counts too
                    made.Add(h);
                }
                new GameObject("Hotspot_Unknown").transform.SetParent(go.transform, false);
                bool namesMatch = CarCabinControl.HotspotNames.Length == 7;
                for (int k = 0; k < CarCabinControl.HotspotNames.Length; k++) namesMatch &= CarCabinControl.HotspotNames[k] == "Hotspot_" + ((CarControlKind)k).ToString();
                Check("controls: seven hotspot names, Hotspot_<kind> in the order of CarControlKind", namesMatch, string.Join(",", CarCabinControl.HotspotNames));
                int n = CarRideDirector.AddControls(cab);
                bool kinds = true;
                for (int i = 0; i < made.Count; i++)
                {
                    var c = made[i].GetComponent<CarCabinControl>();
                    if (c == null || c.kind != (CarControlKind)i || c.cabin != cab) kinds = false;
                }
                int n2 = CarRideDirector.AddControls(cab);
                int comps = go.GetComponentsInChildren<CarCabinControl>(true).Length;
                Check("controls: AddControls puts a CarCabinControl with the right kind and cabin on each of the 7 hotspots (nested, inactive too), none elsewhere; twice = no duplicates",
                      n == 7 && kinds && n2 == 7 && comps == 7, n + " / " + n2 + " hotspots, " + comps + " components, kinds " + kinds);
                SetStatic(typeof(CarRideDirector), "Current", null);
                string[] want = { "Get in", "Get out", "Buckle up", "Open window", "Radio", "Glove box", "Sun visor" };
                bool prompts = true; string got = "";
                for (int i = 0; i < made.Count; i++) { var c = made[i].GetComponent<CarCabinControl>(); string pr = c != null ? c.Prompt : "-"; got += pr + "|"; if (pr != want[i]) prompts = false; }
                Check("controls: prompts are the short English lines (Get in, Get out, Buckle up, Open window, Radio, Glove box, Sun visor)", prompts, got);
                bool none = true;
                for (int i = 0; i < made.Count; i++) { var c = made[i].GetComponent<CarCabinControl>(); if (c != null && c.CanInteract) none = false; }
                Check("controls: nothing can be used without a director (and a ride)", none, none);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // ================================================================== a whole lift

        static void TestLift()
        {
            var g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            Check("lift: lane graph asset", g != null, IwWorldBuilder.LaneGraphPath);
            if (g == null) return;
            int k0, k1, k2;
            if (!IwTrafficTests.FindChain(g, out k0, out k1, out k2)) { Check("lift: three lanes in a row for a route", false, "none found"); return; }

            var rig = GameplayTests.BuildScene();
            // the new scene unloads assets nothing references: load the lane graph again (it was "no sim": graph fake-null)
            g = AssetDatabase.LoadAssetAtPath<IwLaneGraph>(IwWorldBuilder.LaneGraphPath);
            SetStatic(typeof(GameRoot), "I", rig.game);
            SetStatic(typeof(SaveSystem), "Instance", rig.save);
            GameState.NewGame("evening", 18 * 60 + 40);
            rig.game.SetMode(GameMode.Playing);
            var gp = rig.player;
            var pas = GameAssembler.AddCarPassenger(gp.gameObject, gp);
            Check("lift: CarPassenger next to GamePlayer (GamePlayer.passenger wired), not active", pas != null && gp.passenger == pas && !pas.Active && !gp.InCar, pas != null);

            var kei = IwTrafficTests.MakeRigTemplate("CarTestKeiTall");
            var body = IwTrafficTests.MakeRideBodyTemplate("CarTestKeiTall_Ride");
            var dummy = new GameObject("CarTestTrafficPlayer"); dummy.transform.position = new Vector3(-5000f, 0f, -5000f);
            GameObject trafficRoot = null, dirGo = null, block = null;
            var said = new List<string>();
            Action<string, string> onChanged = (id, what) => said.Add(what);
            CarRideDirector.Changed += onChanged;
            try
            {
                // the traffic system pushes the player in through statics; a far stand-in keeps the walking player out of the ride car's way
                IwTrafficSystem.Player = dummy.transform; IwTrafficSystem.PlayerMode = TlPlayerMode.Walking; IwTrafficSystem.PlayerInSim = true;
                var sys = IwTrafficTests.MakeSystem(g, kei, body, out trafficRoot);
                if (sys.Sim == null) { Check("lift: traffic system set up", false, "no sim"); return; }
                dirGo = new GameObject("Car");
                var dir = dirGo.AddComponent<CarRideDirector>();
                SetStatic(typeof(CarRideDirector), "Current", dir);
                typeof(CarRideDirector).GetMethod("Awake", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).Invoke(dir, null);   // edit mode runs none: the fade

                int h = 0; Vector3 pp, pd, p1, p2;
                g.Eval(k0, 0.4f * g.segs[k0].length, ref h, out pp, out pd); h = 0;
                g.Eval(k1, 0.6f * g.segs[k1].length, ref h, out p1, out pd); h = 0;
                g.Eval(k2, 0.5f * g.segs[k2].length, ref h, out p2, out pd);
                var def = new CarRideDef
                {
                    id = "lift_test", enabled = false, type = "KeiTall", body = body.name, seat = "front_left",
                    pickup = new CarRidePoint { x = pp.x, z = pp.z, id = "pickup" },
                    stops = new[] { new CarRidePoint { x = p1.x, z = p1.z, kerb = true, dwell = 2f, id = "mid" }, new CarRidePoint { x = p2.x, z = p2.z, kerb = true, id = "drop" } },
                };
                // review CR-R1 #4-#6: rides the runtime cannot serve are refused up front, nothing is requested
                var badBody = new CarRideDef { id = "bad_body", type = "KeiTall", body = "NoSuchBody", pickup = def.pickup, stops = def.stops };
                var exitLast = new CarRideDef { id = "exit_last", type = "KeiTall", body = body.name, pickup = def.pickup,
                    stops = new[] { def.stops[0], new CarRidePoint { x = p2.x, z = p2.z, exit = true, id = "x" } } };
                var many = new CarRidePoint[IwTrafficSim.MaxStops]; for (int i = 0; i < many.Length; i++) many[i] = def.stops[1];
                var tooMany = new CarRideDef { id = "too_many", type = "KeiTall", body = body.name, pickup = def.pickup, stops = many };
                string rb1 = dir.StartRide(badBody), rb2 = dir.StartRide(exitLast), rb3 = dir.StartRide(tooMany);
                Check("lift: StartRide refuses an unknown ride body, a last stop that is an exit mark and more than MaxStops - 1 stops",
                      rb1 != null && rb2 != null && rb3 != null && dir.Ride == null && sys.RideCount == 0, rb1 + " | " + rb2 + " | " + rb3);
                string why = dir.StartRide(def);
                var ride = dir.Ride;
                Check("lift: StartRide requests a ride with the ride body (cabin, front_left seat), phase Approaching",
                      why == null && ride != null && ride.Cabin != null && ride.Cabin.Seat("front_left") != null && dir.Phase == CarRidePhase.Approaching, why ?? (ride != null ? "ok" : "no ride"));
                if (ride == null) return;
                Check("lift: a second StartRide while one runs is refused", dir.StartRide(def) != null, "refused");
                CarCabinControl door = null, inside = null, belt = null, window = null, radio = null;
                foreach (var c in ride.Cabin.GetComponentsInChildren<CarCabinControl>(true))
                {
                    if (c.kind == CarControlKind.DoorOutside) door = c; else if (c.kind == CarControlKind.DoorInside) inside = c;
                    else if (c.kind == CarControlKind.Belt) belt = c; else if (c.kind == CarControlKind.Window) window = c; else if (c.kind == CarControlKind.Radio) radio = c;
                }
                Check("lift: the director put the cabin controls on the ride body's hotspots", door != null && inside != null && belt != null && window != null && radio != null && door.cabin == ride.Cabin, door != null);
                if (door == null || inside == null || belt == null || window == null || radio == null) return;
                Check("lift: nothing to use while the car is still approaching", !dir.Allows(door) && !dir.Allows(belt) && !door.CanInteract, dir.Phase);

                float t = 0f;
                for (; t < 180f && dir.Phase != CarRidePhase.WaitingAtPickup; t += Dt) sys.StepForTests(Dt);
                Check("lift: the car reaches the pick-up and waits there (phase WaitingAtPickup, at_pickup)", dir.Phase == CarRidePhase.WaitingAtPickup && ride.AtStop && said.Contains("at_pickup"),
                      "after " + t.ToString("0.0") + " s: " + dir.Phase);
                for (int i = 0; i < 2f / Dt; i++) sys.StepForTests(Dt);
                Check("lift: at the pick-up only \"Get in\" can be used; the car keeps waiting", dir.Allows(door) && door.CanInteract && !dir.Allows(belt) && !dir.Allows(inside) && ride.AtStop,
                      "door " + dir.Allows(door) + ", belt " + dir.Allows(belt));

                bool phoneBefore = rig.game.PhoneAllowed;
                bool boarded = dir.BoardNowForTests();
                var seat = pas.Seat;
                Check("lift: boarding seats the player (CarPassenger active, InCar, out of the traffic sim, cabin listener, Interactor limited to the car)",
                      boarded && pas.Active && gp.InCar && rig.game.InCar && !IwTrafficSystem.PlayerInSim && ride.CabinListener && rig.it.restrictTo == ride.Rig.transform && seat != null && seat.id == "front_left",
                      "boarded " + boarded + ", active " + pas.Active + ", in sim " + IwTrafficSystem.PlayerInSim);
                if (!pas.Active) return;
                Check("lift: phase Buckling: only the belt (and the cabin things) can be used, not the doors", dir.Phase == CarRidePhase.Buckling && dir.Allows(belt) && !dir.Allows(door) && !dir.Allows(inside) && dir.Allows(window),
                      dir.Phase);
                bool phoneSeated = rig.game.PhoneAllowed, carPhone = rig.game.CarPhoneAllowed;
                rig.game.CarPhoneAllowed = false; bool phoneDenied = rig.game.PhoneAllowed; rig.game.CarPhoneAllowed = carPhone;
                Check("lift: the phone follows the seat (passenger seat: as before boarding; a seat without the phone: never)",
                      carPhone && phoneSeated == phoneBefore && !phoneDenied, "before " + phoneBefore + ", seated " + phoneSeated + ", seat without phone " + phoneDenied);

                // seat pose and following the car
                var car = ride.Rig.transform;
                Vector3 wantFeet = seat.Eye - Vector3.up * gp.eyeHeight;
                Check("lift: the player sits at the seat (feet below the eye point), facing the car's way; controller off",
                      (gp.transform.position - wantFeet).magnitude < 0.01f && Near(Mathf.DeltaAngle(gp.Yaw, car.eulerAngles.y), 0f, 0.1f) && !gp.Controller.enabled,
                      "off by " + (gp.transform.position - wantFeet).magnitude.ToString("0.000") + " m, yaw " + gp.Yaw.ToString("0.0") + " / car " + car.eulerAngles.y.ToString("0.0"));
                var s = GameSettings.Current;
                s.fov = 60f; s.headBob = HeadBobSetting.Full; ride.Rig.pitch = 0f;
                car.SetPositionAndRotation(car.position + car.right * 1.5f, Quaternion.Euler(0f, car.eulerAngles.y + 25f, 0f));
                gp.Tick(Dt);
                wantFeet = seat.Eye - Vector3.up * gp.eyeHeight;
                Check("lift: GamePlayer.Tick hands over: the player follows the moving car (position and yaw), no walking speed",
                      (gp.transform.position - wantFeet).magnitude < 0.01f && Near(Mathf.DeltaAngle(gp.Yaw, car.eulerAngles.y), 0f, 0.1f) && gp.HorizontalSpeed == 0f && !gp.Controller.enabled,
                      "off by " + (gp.transform.position - wantFeet).magnitude.ToString("0.000") + " m, yaw " + gp.Yaw.ToString("0.0") + " / " + car.eulerAngles.y.ToString("0.0") + ", speed " + gp.HorizontalSpeed);
                pas.Tick(Dt, false);
                float fov60 = gp.walkingRig != null ? gp.walkingRig.fieldOfView : -1f;
                s.fov = 80f; pas.Tick(Dt, false);
                float fov80 = gp.walkingRig != null ? gp.walkingRig.fieldOfView : -1f;
                s.fov = 60f;
                Check("lift: seated FOV 55.4 at setting 60, 73.9 at 80", Near(fov60, 55.4f, 1e-3f) && Near(fov80, 73.9f, 0.05f), fov60 + " / " + fov80);
                ride.Rig.pitch = 3f;
                s.headBob = HeadBobSetting.Full; pas.Tick(Dt, false); float pFull = gp.Pitch;
                s.headBob = HeadBobSetting.Reduced; pas.Tick(Dt, false); float pRed = gp.Pitch;
                s.headBob = HeadBobSetting.Off; pas.Tick(Dt, false); float pOff = gp.Pitch;
                s.headBob = HeadBobSetting.Full; ride.Rig.pitch = 0f;
                Check("lift: the camera takes 40 % of the car's pitch (3 deg -> 1.2), half at head bob Reduced, none at Off",
                      Near(pFull, 1.2f, 1e-3f) && Near(pRed, 0.6f, 1e-3f) && Near(pOff, 0f, 1e-3f), pFull + " / " + pRed + " / " + pOff);

                // cabin things while seated
                bool w0 = dir.WindowOpen; string pw0 = window.Prompt;
                dir.Use(window); bool w1 = dir.WindowOpen; string pw1 = window.Prompt;
                dir.Use(window);
                bool radio0 = dir.RadioOn; dir.Use(radio); bool radio1 = dir.RadioOn; dir.Use(radio);
                Check("lift: the window switch toggles (prompt Open window / Close window), the radio knob toggles", !w0 && w1 && !dir.WindowOpen && pw0 == "Open window" && pw1 == "Close window" && radio1 != radio0 && dir.RadioOn == radio0,
                      pw0 + " -> " + pw1 + ", radio " + radio0 + " -> " + radio1);

                // belt, departure (the 1 s timer lives in Update: Release stands in for it), stops
                dir.BuckleForTests();
                Check("lift: buckled -> phase Departing, the car still waits", dir.Phase == CarRidePhase.Departing && ride.AtStop, dir.Phase);
                ride.Release();
                for (t = 0f; t < 10f && !said.Contains("departed"); t += Dt) sys.StepForTests(Dt);
                Check("lift: released, the car leaves the pick-up (departed, phase Riding)", said.Contains("departed") && dir.Phase == CarRidePhase.Riding && !ride.AtStop, dir.Phase);
                Check("lift: while riding the doors cannot be used", !dir.Allows(inside) && !dir.Allows(door) && !dir.Allows(belt), "ok");
                // FR-45: the stuck car's fade starts only in free play, and is asked for again until then (a menu open when it got stuck)
                {
                    var set = typeof(IwRide).GetProperty("Stuck").GetSetMethod(true);
                    set.Invoke(ride, new object[] { true });
                    rig.game.SetMode(GameMode.Paused); bool pausedNo = !dir.TryUnstick() && !dir.Busy && !rig.game.CarTransition;
                    rig.game.SetMode(GameMode.Scripted); bool scriptedNo = !dir.TryUnstick() && rig.game.Mode == GameMode.Scripted;
                    rig.game.SetMode(GameMode.Playing); bool started = dir.TryUnstick() && dir.Busy && rig.game.CarTransition && rig.game.Mode == GameMode.Scripted;
                    dir.StopAllCoroutines();                                       // edit mode runs no coroutine past its first yield
                    typeof(CarRideDirector).GetField("busy", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).SetValue(dir, false);
                    TransitCommon.BeginScripted(false);
                    var fd = dirGo.GetComponent<FtfScreenFade>(); if (fd != null) fd.Alpha = 0f;
                    set.Invoke(ride, new object[] { false });
                    Check("lift: a stuck car with the player in it: nothing under the pause menu or in someone else's scripted scene, the fade starts in free play and gives the mode back (05-10, FR-45)",
                          pausedNo && scriptedNo && started && rig.game.Mode == GameMode.Playing && !rig.game.CarTransition && pas.Active, "paused " + pausedNo + ", scripted " + scriptedNo + ", started " + started + ", " + rig.game.Mode);
                }
                // 02-15: the ring of the prompt follows "Hold to skip": fills with the hold, empty when it is let go and when the skip starts
                {
                    var tick = typeof(CarRideDirector).GetMethod("TickSkip", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                    Action<bool, float> hold = (on, dt) => tick.Invoke(dir, new object[] { rig.it, on, dt });
                    hold(true, dir.skipHoldSeconds * 0.5f); float half = rig.it.RideHold;
                    hold(false, Dt); float let = rig.it.RideHold;
                    hold(true, dir.skipHoldSeconds * 0.9f); hold(true, dir.skipHoldSeconds * 0.2f); float end = rig.it.RideHold; bool skipping = dir.Busy;
                    dir.StopAllCoroutines();
                    typeof(CarRideDirector).GetField("busy", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).SetValue(dir, false);
                    TransitCommon.BeginScripted(false);
                    var fd = dirGo.GetComponent<FtfScreenFade>(); if (fd != null) fd.Alpha = 0f;
                    Check("lift: the ring of \"Hold to skip\": half way at half the time, empty when let go and when the skip starts (02-15)",
                          Near(half, 0.5f, 0.01f) && let == 0f && end == 0f && skipping && rig.game.Mode == GameMode.Playing, half + " / " + let + " / " + end + ", skip started " + skipping);
                    // X-C2: with "Long actions: Single press" one press skips, and the prompt says so; with "Hold the key" a press alone does nothing
                    var bf = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic;
                    var before = typeof(CarRideDirector).GetField("finishedBefore", bf); bool was = (bool)before.GetValue(dir), hold0 = s.holdToPress;
                    var update = typeof(CarRideDirector).GetMethod("Update", bf);
                    before.SetValue(dir, true);
                    s.holdToPress = false; TransitCommon.SimulatedPressFrame = Time.frameCount; update.Invoke(dir, null); string holdLine = rig.it.RidePrompt; bool early = dir.Busy;
                    TransitCommon.SimulatedPressFrame = -1;
                    s.holdToPress = true; update.Invoke(dir, null); string pressLine = rig.it.RidePrompt; bool alone = dir.Busy;
                    rig.game.SetPhone(PhoneState.InHand);                                  // R2P-1: the press works from the phone in the hand
                    TransitCommon.SimulatedPressFrame = Time.frameCount; update.Invoke(dir, null); bool pressed = dir.Busy && rig.game.PhoneMode == PhoneState.Down; float ring = rig.it.RideHold;
                    TransitCommon.SimulatedPressFrame = -1; s.holdToPress = hold0; before.SetValue(dir, was);
                    dir.StopAllCoroutines();
                    typeof(CarRideDirector).GetField("busy", bf).SetValue(dir, false);
                    TransitCommon.BeginScripted(false); if (fd != null) fd.Alpha = 0f;
                    rig.it.SetRidePrompt(null, false);
                    Check("lift: \"Long actions: Single press\": one press skips the ride and the prompt has no \"Hold\"; with \"Hold the key\" a press does not (02-15, X-C2)",
                          holdLine == "Hold to skip the ride" && !early && pressLine == "Skip the ride" && !alone && pressed && ring == 0f && rig.game.Mode == GameMode.Playing,
                          "'" + holdLine + "' " + early + ", '" + pressLine + "' " + alone + " -> " + pressed + ", ring " + ring);
                }
                for (t = 0f; t < 300f && !said.Contains("stop:mid"); t += Dt) sys.StepForTests(Dt);
                Check("lift: the car stops at the stop on the way (stop:mid, phase AtStop) and \"Get out\" can be used", said.Contains("stop:mid") && dir.Phase == CarRidePhase.AtStop && dir.Allows(inside),
                      "after " + t.ToString("0.0") + " s: " + dir.Phase);
                for (t = 0f; t < 10f && dir.Phase == CarRidePhase.AtStop; t += Dt) sys.StepForTests(Dt);
                Check("lift: a 2 s dwell is raised to minStopDwell (4 s), then the car drives on (phase Riding, no Get out)", dir.Phase == CarRidePhase.Riding && !dir.Allows(inside) && t >= dir.minStopDwell - 0.1f && t <= dir.minStopDwell + 0.2f, "after " + t.ToString("0.00") + " s: " + dir.Phase);
                for (t = 0f; t < 300f && !said.Contains("stop:drop"); t += Dt) sys.StepForTests(Dt);
                Check("lift: the car stops at the drop-off (stop:drop) and \"Get out\" can be used", said.Contains("stop:drop") && dir.Phase == CarRidePhase.AtStop && dir.Allows(inside) && ride.AtStop,
                      "after " + t.ToString("0.0") + " s: " + dir.Phase);
                if (!said.Contains("stop:drop")) return;

                // get out: the door side is blocked by a tall box, so the player is put down behind the car (CarMath.ExitCandidates order)
                car = ride.Rig.transform;
                var cand = new Vector3[4];
                CarMath.ExitCandidates(seat.exitLocal, ride.Rig.length, cand);
                Vector3 doorSide = car.TransformPoint(cand[0]), behind = car.TransformPoint(cand[1]);
                block = GameObject.CreatePrimitive(PrimitiveType.Cube); block.name = "CarTestBlock";
                block.transform.position = doorSide + Vector3.up * 2f; block.transform.localScale = new Vector3(1.0f, 4f, 1.0f);
                Physics.SyncTransforms();
                var veh = ride.Veh;
                rig.it.RideHold = 0.5f;                                            // the ride ends while the key is still held
                dir.AlightNowForTests();
                Check("lift: no ring is left when the ride is over (02-15)", rig.it.RideHold == 0f, rig.it.RideHold);
                Vector3 at = gp.transform.position;
                float offBehind = new Vector2(at.x - behind.x, at.z - behind.z).magnitude, offDoor = new Vector2(at.x - doorSide.x, at.z - doorSide.z).magnitude;
                Check("lift: getting out with the door side blocked puts the player behind the car (capsule check fallback)", !pas.Active && offBehind < 0.05f,
                      "behind off " + offBehind.ToString("0.00") + " m, door side off " + offDoor.ToString("0.00") + " m");
                Check("lift: out of the car: InCar off, back in the traffic sim, controller on, cabin listener off, Interactor free",
                      !gp.InCar && !rig.game.InCar && IwTrafficSystem.PlayerInSim && gp.Controller.enabled && !ride.CabinListener && rig.it.restrictTo == null,
                      "in car " + rig.game.InCar + ", in sim " + IwTrafficSystem.PlayerInSim + ", controller " + gp.Controller.enabled);
                Check("lift: the ride is done: done flag set, ride ended, the car released to traffic, director idle",
                      GameState.Flag(CarRideDirector.DoneFlag(def.id)) == 1 && ride.State == IwRideState.Ended && veh.active && !veh.pinned && dir.Ride == null && dir.Phase == CarRidePhase.Idle && sys.RideCount == 0,
                      "flag " + GameState.Flag(CarRideDirector.DoneFlag(def.id)) + ", state " + ride.State + ", pinned " + veh.pinned + ", phase " + dir.Phase);
                string seq = string.Join(",", said.ToArray());
                Check("lift: ride state changes in order: requested, at_pickup, departed, stop:mid, stop:drop", InOrder(said, "requested", "at_pickup", "departed", "stop:mid", "stop:drop") && !said.Contains("failed"), seq);

                // FR-45: a save applied while the player sits in the car: out, director idle, nothing scripted left over
                IwTrafficTests.ClearTraffic(sys);                                  // the body of the first ride back in its pool
                string again = dir.StartRide(def); bool sat = false;
                if (again == null)
                {
                    for (t = 0f; t < 180f && dir.Phase != CarRidePhase.WaitingAtPickup; t += Dt) sys.StepForTests(Dt);
                    sat = dir.BoardNowForTests();
                    TransitCommon.BeginScripted(true);                             // in the middle of a fade
                    typeof(CarRideDirector).GetMethod("OnReset", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).Invoke(dir, null);
                }
                Check("lift: a load during a ride's fade ends it: out of the car, director idle, no transition, the mode is the load's to set (FR-45)",
                      sat && !pas.Active && !rig.game.InCar && dir.Ride == null && dir.Phase == CarRidePhase.Idle && !dir.Busy && !rig.game.CarTransition, (again ?? "ok") + ", sat " + sat + ", " + dir.Phase);
            }
            finally
            {
                CarRideDirector.Changed -= onChanged;
                IwTrafficSystem.PlayerInSim = true;
                if (pas != null && pas.Active) pas.Alight(gp.transform.position, gp.Yaw);
                if (block != null) UnityEngine.Object.DestroyImmediate(block);
                if (dirGo != null) UnityEngine.Object.DestroyImmediate(dirGo);
                if (trafficRoot != null) UnityEngine.Object.DestroyImmediate(trafficRoot);
                UnityEngine.Object.DestroyImmediate(kei); UnityEngine.Object.DestroyImmediate(body); UnityEngine.Object.DestroyImmediate(dummy);
            }
        }

        static bool InOrder(List<string> list, params string[] want)
        {
            int j = 0;
            for (int i = 0; i < list.Count && j < want.Length; i++) if (list[i] == want[j]) j++;
            return j == want.Length;
        }
    }
}
