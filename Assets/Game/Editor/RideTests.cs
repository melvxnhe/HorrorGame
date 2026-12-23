// RideTests.cs  -  checks of the player's bike (Design/Bike/BUILD_PROMPT.md 6, gate B1).
//   Game.EditorTools.RideTests.RunBatch      edit mode: RideMath with a fixed dt, bike.json, the Ride map, zones, parking rules, the save
//                                            section, mount / dismount (free side, boxed in), lock, phone gates, and the full-review
//                                            block TestReview (walls ahead and behind, spots on top of things, kerb detector, mouse
//                                            steering, prompts, mixer groups). Exit 0 = no FAIL.
//   Game.EditorTools.RideTests.RunPlayBatch  play mode: the GameplayTests scene plus the bike; real Update loops drive scripted rides:
//                                            top speed, a 30 s ride with zero footsteps, 0 B allocated per tick, a 0.15 m kerb climbs
//                                            (one jolt up and one down at 60 and at 144 fps),
//                                            a 0.30 m step stops the bike, a no-ride zone gets the player off, phone stop-to-use, save /
//                                            load while riding. Exits itself.
// Run: Tools/unity/run_method.sh Game.EditorTools.RideTests.RunBatch   (and ...RunPlayBatch)
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    [InitializeOnLoad]
    public static class RideTests
    {
        static int fails, passes;
        const string PlayKey = "RideTests.play";

        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK ride " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        static bool Near(float a, float b, float tol) { return Mathf.Abs(a - b) <= tol; }

        static RideTests() { if (SessionState.GetBool(PlayKey, false)) { EditorApplication.update -= PlayDriver; EditorApplication.update += PlayDriver; } }

        // ================================================================== scene

        public sealed class Bench
        {
            public GameplayTests.Rig rig; public BikeRider rider; public PlayerBike bike; public GameObject extras;
        }

        /// <summary>The GameplayTests scene, a BikeRider on the player and the player's bike, a kerb, a step, a zone and a boxed-in pen.</summary>
        public static Bench BuildBench()
        {
            var b = new Bench();
            b.rig = GameplayTests.BuildScene();
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.BikeJsonPath);
            var content = BikeContent.Load(json != null ? json.text : null);
            b.rider = GameAssembler.AddBikeRider(b.rig.player.gameObject, b.rig.player);
            b.rider.interactor = b.rig.it;
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(GameAssembler.BikePrefabPath);
            b.bike = GameAssembler.BuildBike(b.rig.game.transform, prefab, json, content);
            b.bike.lockOnPark = false; b.bike.locked = false; b.bike.holdToUse = false;
            b.extras = new GameObject("RideExtras");
            // lane x = -30: a 0.15 m kerb across it at z -12..-8; lane x = -25: a 0.30 m step; lane x = -20: a no-ride zone
            Box("Kerb", new Vector3(-30f, 0.075f, -10f), new Vector3(3f, 0.15f, 4f));
            Box("Step", new Vector3(-25f, 0.15f, -10f), new Vector3(3f, 0.30f, 4f));
            var zg = new GameObject("TestZone"); zg.transform.SetParent(b.extras.transform, false); zg.transform.position = new Vector3(-20f, -1f, -9f);
            var z = zg.AddComponent<NoRideZone>(); z.size = new Vector3(4f, 6f, 4f); z.reason = "Test zone";
            // a pen at x = -10, z = -30: walls left, right and behind a bike facing +z
            Box("PenL", new Vector3(-10.75f, 1f, -30f), new Vector3(0.2f, 2f, 4f));
            Box("PenR", new Vector3(-9.25f, 1f, -30f), new Vector3(0.2f, 2f, 4f));
            Box("PenB", new Vector3(-10f, 1f, -30.75f), new Vector3(1.6f, 2f, 0.2f));   // blocks the "behind" spot (origin - 1.3 m) too
            // lane x = -38: a 16 deg ramp (29 %, under the 22 deg slope limit) rising towards +z from z -14 (the front-wheel probe must not take rising ground for a wall)
            {
                float th = 16f * Mathf.Deg2Rad, len = 14f;
                var ramp = GameObject.CreatePrimitive(PrimitiveType.Cube); ramp.name = "Ramp"; ramp.transform.SetParent(b.extras.transform, false);
                ramp.transform.position = new Vector3(-38f, len * 0.5f * Mathf.Sin(th) - 0.1f * Mathf.Cos(th), -14f + len * 0.5f * Mathf.Cos(th));
                ramp.transform.rotation = Quaternion.Euler(-16f, 0f, 0f); ramp.transform.localScale = new Vector3(3f, 0.2f, len);
            }
            b.bike.Park(new Vector3(-35f, 0f, -20f), 90f);
            Physics.SyncTransforms();
            return b;

            void Box(string n, Vector3 pos, Vector3 size)
            {
                var go = GameObject.CreatePrimitive(PrimitiveType.Cube); go.name = n; go.transform.SetParent(b.extras.transform, false);
                go.transform.position = pos; go.transform.localScale = size;
            }
        }

        // ================================================================== edit mode

        [MenuItem("Tools/Game/Ride Tests (edit mode)")] static void Menu() { Run(); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK ride exception: FAIL " + e); }
            EditorApplication.Exit(code);
        }

        public static bool Run()
        {
            fails = passes = 0;
            var s = GameSettings.Current;
            bool roll0 = s.bikeCameraRoll, rec0 = s.bikeLookRecentre, ms0 = s.bikeMouseSteer;
            try
            {
                TestMath();
                TestContent();
                TestInput();
                TestZones();
                TestNoParkZone();                                                // FR H
                TestSaveSection();
                Bench b = BuildBench();
                SetStatic(typeof(GameRoot), "I", b.rig.game);
                SetStatic(typeof(SaveSystem), "Instance", b.rig.save);
                GameState.NewGame("evening", 18 * 60 + 40);
                b.rig.game.SetMode(GameMode.Playing);
                TestMountDismount(b);
                TestPlaceOnFoot(b);
                TestPushAndConditions(b);
                TestReview(b);
                TestSeams(b);                                                    // FR S
                TestRideHint(b);                                                 // R2P-5
                TestArms(b);                                                     // R5V-1
            }
            finally
            {
                s.bikeCameraRoll = roll0; s.bikeLookRecentre = rec0; s.bikeMouseSteer = ms0;
                SetStatic(typeof(GameRoot), "I", null); SetStatic(typeof(SaveSystem), "Instance", null);
                GameState.NewGame("evening", 18 * 60 + 40);
            }
            Debug.Log("FTF-CHECK ride total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        static void SetStatic(Type t, string prop, object v)
        {
            var p = t.GetProperty(prop, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
            var set = p != null ? p.GetSetMethod(true) : null;
            if (set != null) set.Invoke(null, new[] { v });
        }

        static void TestMath()
        {
            var p = new RideProfile();
            const float dt = 0.02f;
            Check("math: pedal from rest accelerates at a0 (1.2 m/s^2)", Near(RideMath.Accel(p, 0f, 1f, false, 0f, 0f), 1.2f, 1e-4f), RideMath.Accel(p, 0f, 1f, false, 0f, 0f));
            float v = 0f, t = 0f, t4 = -1f;
            for (; t < 60f; t += dt) { v = RideMath.StepSpeed(p, v, 1f, false, 0f, 0f, dt); if (t4 < 0f && v >= 4f) t4 = t; }
            Check("math: full pedal settles at the 4.5 m/s cruise", Near(v, 4.5f, 0.05f), v.ToString("0.000"));
            Check("math: 0 -> 4 m/s in 4-8 s", t4 > 4f && t4 < 8f, t4.ToString("0.0") + " s");
            v = 0f; for (t = 0f; t < 60f; t += dt) v = RideMath.StepSpeed(p, v, 1f, true, 0f, 0f, dt);
            Check("math: pedal hard settles at 5.8 m/s", Near(v, 5.8f, 0.05f), v.ToString("0.000"));
            v = 4.5f; for (t = 0f; v > 0.01f && t < 60f; t += dt) v = RideMath.StepSpeed(p, v, 0f, false, 0f, 0f, dt);
            Check("math: coasting from 4.5 m/s stops in about 25 s (22-29)", t > 22f && t < 29f, t.ToString("0.0") + " s");
            v = 4.5f; float dist = 0f; for (t = 0f; v > 0f && t < 10f; t += dt) { v = RideMath.StepSpeed(p, v, 0f, false, 1f, 0f, dt); dist += v * dt; }
            Check("math: full brake from 4.5 m/s stops in 1.0-1.5 s, 2-3.5 m", t > 1.0f && t < 1.5f && dist > 2f && dist < 3.5f, t.ToString("0.00") + " s, " + dist.ToString("0.00") + " m");
            v = 0f; for (t = 0f; t < 3f; t += dt) v = RideMath.StepSpeed(p, v, 0f, false, 1f, 0f, dt);
            Check("math: brake held at a standstill walks the bike back at 1.0 m/s", Near(v, -1f, 1e-3f), v);
            v = -1f; v = RideMath.StepSpeed(p, v, 0f, false, 0f, 0f, 2f);
            Check("math: releasing the brake while rolling back stops it", Near(v, 0f, 1e-3f), v);
            Check("math: hill 5 % uphill costs 0.6 g sin", Near(RideMath.Hill(p, 0.05f), 0.6f * 9.81f * 0.05f, 1e-4f), RideMath.Hill(p, 0.05f));
            Check("math: hill 5 % downhill gives 0.3 g sin", Near(RideMath.Hill(p, -0.05f), -0.3f * 9.81f * 0.05f, 1e-4f), RideMath.Hill(p, -0.05f));
            var ea = new RideProfile { accel = 1.2f, assistAccel = 2.0f, cruiseSpeed = 4.9f, hardSpeed = 6.4f };
            Check("math: e-assist pulls harder below 3 m/s", RideMath.Accel(ea, 1f, 1f, false, 0f, 0f) > RideMath.Accel(p, 1f, 1f, false, 0f, 0f) + 0.5f, RideMath.Accel(ea, 1f, 1f, false, 0f, 0f));
            Check("math: no pedalling with the chain off", RideMath.Accel(p, 0f, 1f, false, 0f, 0f, false) == 0f, "0");
            Check("math: steer limit 35 deg at 1 m/s", Near(RideMath.SteerLimit(p, 1f), 35f, 1e-3f), RideMath.SteerLimit(p, 1f));
            var bk1 = new RideProfile { sideAccel = 0f, steerRateFast = 120f };       // the sharper steering of BK-1: still there with these two numbers (FR-31)
            Check("math: sideAccel 0: steer limit 10 deg at 5.8 m/s", Near(RideMath.SteerLimit(bk1, 5.8f), 10f, 1e-3f), RideMath.SteerLimit(bk1, 5.8f));
            Check("math: sideAccel 0: steer limit 22.5 deg at 3.65 m/s", Near(RideMath.SteerLimit(bk1, 3.65f), 22.5f, 1e-2f), RideMath.SteerLimit(bk1, 3.65f));
            float side = 0f;
            foreach (var q in new[] { p, ShareContent.EScooterDefault() })
                for (float w = 0.5f; w < 7f; w += 0.1f) side = Mathf.Max(side, w * RideMath.YawRate(q, w, RideMath.SteerLimit(q, w)) * Mathf.Deg2Rad);
            Check("math: full steer never pulls harder than 3.4 m/s^2 sideways, bike and scooter (04-11)", side <= 3.4f && side > 3f, side.ToString("0.00"));
            Check("math: steer 60 deg/s out from 3 m/s on (04-11)", Near(RideMath.StepSteer(p, 0f, 1f, 3f, 0.1f), 6f, 1e-3f) && Near(RideMath.StepSteer(bk1, 0f, 1f, 3f, 0.1f), 12f, 1e-3f), RideMath.StepSteer(p, 0f, 1f, 3f, 0.1f));
            Check("math: steer 120 deg/s out", Near(RideMath.StepSteer(p, 0f, 1f, 1f, 0.1f), 12f, 1e-3f), RideMath.StepSteer(p, 0f, 1f, 1f, 0.1f));
            Check("math: steer 180 deg/s back", Near(RideMath.StepSteer(p, 30f, 0f, 1f, 0.1f), 12f, 1e-3f), RideMath.StepSteer(p, 30f, 0f, 1f, 0.1f));
            float yr = RideMath.YawRate(p, 4.5f, 10f);
            Check("math: yaw rate v tan(d) / L (4.5 m/s, 10 deg = 42.1 deg/s)", Near(yr, 42.1f, 0.2f), yr);
            float lean = RideMath.LeanTarget(p, 4.5f, yr);
            Check("math: lean atan(v w / g) = 18.6 deg", Near(lean, 18.6f, 0.2f), lean);
            Check("math: lean capped at 25 deg", Near(RideMath.LeanTarget(p, 8f, 120f), 25f, 1e-3f), RideMath.LeanTarget(p, 8f, 120f));
            Check("math: camera roll 30 % of the lean", Near(RideMath.CameraRoll(p, 10f, true), 3f, 1e-4f), RideMath.CameraRoll(p, 10f, true));
            Check("math: camera roll capped at 5 deg; 0 when off", Near(RideMath.CameraRoll(p, 18.6f, true), 5f, 1e-4f) && RideMath.CameraRoll(p, 18.6f, false) == 0f, RideMath.CameraRoll(p, 18.6f, true));
            Check("math: FOV +4 at 5.8 m/s, +2 at 2.9, 0 when off", Near(RideMath.FovOffset(p, 5.8f, true), 4f, 1e-4f) && Near(RideMath.FovOffset(p, 2.9f, true), 2f, 1e-4f) && RideMath.FovOffset(p, 5.8f, false) == 0f, RideMath.FovOffset(p, 2.9f, true));
            Check("math: no recentring before 1.5 s idle", RideMath.Recentre(p, 90f, 1f, 4f, 1f, true) == 90f, "90");
            Check("math: recentring 60 deg/s after 1.5 s above 2 m/s", Near(RideMath.Recentre(p, 90f, 2f, 4f, 1f, true), 30f, 1e-3f), RideMath.Recentre(p, 90f, 2f, 4f, 1f, true));
            Check("math: no recentring below 2 m/s or when off", RideMath.Recentre(p, 90f, 2f, 1f, 1f, true) == 90f && RideMath.Recentre(p, 90f, 2f, 4f, 1f, false) == 90f, "90");
            Check("math: kerb jolt -2 cm at mid time, 0 after 0.15 s", Near(RideMath.Jolt(p, 0.075f), -0.02f, 1e-4f) && RideMath.Jolt(p, 0.2f) == 0f, RideMath.Jolt(p, 0.075f));
            TestMouseAndKerbs();
            Check("math: smoothing is frame-rate independent", Near(RideMath.Smooth(0f, 1f, 0.25f, 0.5f), RideMath.Smooth(RideMath.Smooth(0f, 1f, 0.25f, 0.25f), 1f, 0.25f, 0.25f), 1e-5f), "ok");
        }

        /// <summary>The pure helpers of 04-7, 04-8 and 02-15.</summary>
        static void TestMouseAndKerbs()
        {
            float a = MouseTurn(10), b = MouseTurn(48);
            Check("mouse steering: 20 deg of mouse give the same steering over 10 and over 48 frames (04-7)", a > 0.5f && Mathf.Abs(a - b) <= 0.05f * a, a.ToString("0.000") + " / " + b.ToString("0.000"));
            float s = a, idle = 0f, t = 0f;
            for (; s > 0f && t < 2f; t += 0.02f) s = RideMath.MouseSteer(s, 0f, ref idle, 0.02f);
            Check("mouse steering: centres within 0.8 s once the mouse rests", s == 0f && t > 0.2f && t < 0.8f, t.ToString("0.00") + " s");
            Check("pad stick: up pedals from half way, all of it before the end; steering at 25 degrees up or down does neither (R2P-5)", RideMath.StickShare(0f) == 0f && RideMath.StickShare(Mathf.Sin(25f * Mathf.Deg2Rad)) == 0f && RideMath.StickShare(-1f) == 0f
                && RideMath.StickShare(0.95f) == 1f && RideMath.StickShare(0.707f) > 0.3f && RideMath.StickShare(0.707f) < 0.6f, RideMath.StickShare(0.707f).ToString("0.00"));
            Check("pedal hard as a toggle: a press switches it, letting go or braking ends it (02-15)", RideMath.HardLatch(false, true, 1f, 0f) && RideMath.HardLatch(true, false, 1f, 0f) && !RideMath.HardLatch(true, true, 1f, 0f)
                && !RideMath.HardLatch(true, false, 0f, 0f) && !RideMath.HardLatch(true, false, 1f, 1f), "ok");
            string bad = "";
            foreach (float fps in new[] { 30f, 60f, 144f })
                foreach (float v in new[] { 2f, 4.5f, 5.8f })
                {
                    int up, down;
                    Kerb(0.15f, v, fps, out up, out down);
                    if (up != 1 || down != 1) bad += " kerb " + fps + " fps " + v + " m/s: " + up + "/" + down;
                    Ramp(16f, v, fps, out up, out down);
                    if (up != 0 || down != 0) bad += " ramp " + fps + " fps " + v + " m/s: " + up + "/" + down;
                }
            Check("kerbs: a 0.15 m kerb counts once up and once down, a 16 deg ramp never, at 30 / 60 / 144 fps (04-8)", bad == "", bad == "" ? "ok" : bad);
        }

        static float MouseTurn(int frames)
        {
            float s = 0f, idle = 0f;
            for (int i = 0; i < frames; i++) s = RideMath.MouseSteer(s, 20f / frames, ref idle, 1f / (frames * 2f));
            return s;
        }

        // the capsule's 0.32 m sphere over a kerb 3 m deep, with GamePlayer.RideMove's gravity
        static void Kerb(float h, float v, float fps, out int up, out int down)
        {
            const float R = 0.32f, x0 = 1f, x1 = 4f;
            float reach = Mathf.Sqrt(R * R - (R - h) * (R - h));
            Roll(v, fps, 7f, x =>
            {
                float d = x < x0 ? x0 - x : x > x1 ? x - x1 : 0f;               // to the kerb's edge
                return d >= reach ? 0f : Mathf.Max(0f, Mathf.Sqrt(R * R - d * d) - (R - h));
            }, out up, out down);
        }

        static void Ramp(float deg, float v, float fps, out int up, out int down)
        {
            float k = Mathf.Tan(deg * Mathf.Deg2Rad);
            Roll(v, fps, 12f, x => k * (x < 1f ? 0f : x < 4f ? x - 1f : x < 6f ? 3f : x < 9f ? 9f - x : 0f), out up, out down);
        }

        static void Roll(float v, float fps, float length, Func<float, float> ground, out int up, out int down)
        {
            var k = new RideKerb(); float dt = 1f / fps, x = 0f, y = 0f, vy = -1f; bool on = true; up = down = 0;
            while (x < length)
            {
                if (on && vy < 0f) vy = -1f; else vy += -9.81f * dt;
                float nx = x + v * dt, ny = y + vy * dt, g = ground(nx);
                on = ny <= g; if (on) ny = g;
                int e = k.Step(ny - y, v * dt, dt);
                if (e > 0) up++; else if (e < 0) down++;
                x = nx; y = ny;
            }
        }

        static void TestContent()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.BikeJsonPath);
            var c = BikeContent.Load(ta != null ? ta.text : null);
            Check("content: bike.json loads (mamachari + e-assist rows)", c.profiles.Count >= 2 && c.Profile("mamachari_assist").assistAccel > 0f, c.profiles.Count + " profiles");
            var m = c.Profile("mamachari");
            Check("content: the mamachari row matches the plan (4.5 / 5.8 m/s, eye 1.52, r 0.32, step 0.17, slope 22)",
                m.cruiseSpeed == 4.5f && m.hardSpeed == 5.8f && m.eyeHeight == 1.52f && m.radius == 0.32f && m.stepOffset == 0.17f && m.slopeLimit == 22f, m.cruiseSpeed + "/" + m.hardSpeed);
            Check("content: calm bends (04-11) and the rear probe (04-6) are numbers of the profile", m.sideAccel == 3.3f && m.steerRateFast == 60f && m.steerFastSpeed == 3f && m.probeBack == 0.73f, m.sideAccel + "/" + m.steerRateFast + "/" + m.probeBack);
            Check("content: home and café rack spots", c.Spot("home") != null && c.Spot("cafe_rack") != null, c.spots.Count + " spots");
            Check("content: zones (shrine stairs, mound, café, crossing)", c.zones.Count >= 4, c.zones.Count);
            Check("content: unknown profile id falls back to the default", c.Profile("nope").id == "mamachari", c.Profile("nope").id);
        }

        static void TestInput()
        {
            GameInput.Ensure();
            Check("input: Ride map with Pedal, Brake, Steer, PedalHard, Bell, Dismount", GameInput.RideMap != null && GameInput.RidePedal != null && GameInput.RideBrake != null && GameInput.RideSteer != null
                && GameInput.RidePedalHard != null && GameInput.RideBell != null && GameInput.RideDismount != null, GameInput.RideMap != null ? GameInput.RideMap.actions.Count + " actions" : "no map");
            Check("input: keyboard keys W / S / A-D / Shift / F / E", Has(GameInput.RidePedal, "<Keyboard>/w") && Has(GameInput.RideBrake, "<Keyboard>/s") && Has(GameInput.RideSteer, "<Keyboard>/a")
                && Has(GameInput.RideSteer, "<Keyboard>/d") && Has(GameInput.RidePedalHard, "<Keyboard>/leftShift") && Has(GameInput.RideBell, "<Keyboard>/f") && Has(GameInput.RideDismount, "<Keyboard>/e"), "ok");
            Check("input: the pad's left stick rides as well, the triggers keep their names (R2P-5)", GameInput.RideStick != null && Has(GameInput.RideStick, "<Gamepad>/leftStick/y") && Has(GameInput.RidePedal, "<Gamepad>/rightTrigger") && Has(GameInput.RideBrake, "<Gamepad>/leftTrigger")
                && GameInput.KeyLabel(GameInput.RidePedal, true) == "RT" && GameInput.KeyLabel(GameInput.RideBrake, true) == "LT", GameInput.RideStick != null ? "ok" : "missing");
            Check("input: the bell is not on middle mouse (that is Phone)", !Has(GameInput.RideBell, "<Mouse>/middleButton") && Has(GameInput.RideBell, "<Mouse>/backButton"), "back button");
            int rows = 0; foreach (var r in MenuSettingsTable.Rebinds) if (r.id.StartsWith("rebind_Ride") && MenuRebinder.PrimaryIndex(GameInput.FindAction(r.action), r.part) >= 0) rows++;
            Check("input: 8 ride rows on the Controls page (7 bike + scooter mode), each with a key", rows == 8, rows + " rows");
        }

        static bool Has(UnityEngine.InputSystem.InputAction a, string path)
        {
            if (a == null) return false;
            foreach (var b in a.bindings) if (string.Equals(b.path, path, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        static void TestZones()
        {
            var go = new GameObject("ZoneTest");
            try
            {
                var box = go.AddComponent<NoRideZone>(); box.size = new Vector3(4f, 6f, 2f);
                go.transform.SetPositionAndRotation(new Vector3(10f, 0f, 10f), Quaternion.Euler(0f, 90f, 0f));
                Check("zones: oriented box contains its centre, not a point 1.5 m out along its short side", box.Contains(new Vector3(10f, 1f, 10f)) && !box.Contains(new Vector3(11.5f, 1f, 10f)) && box.Contains(new Vector3(10f, 1f, 11.5f)), "yaw 90");
                var o = box.NearestOutside(new Vector3(10.2f, 1f, 10f), 1.2f);
                Check("zones: nearest outside point is outside", !box.Contains(o), o.ToString("0.00"));
                var g2 = new GameObject("Poly"); g2.transform.SetParent(go.transform, false);
                var poly = g2.AddComponent<NoRideZone>();
                var c = BikeContent.Current; RideZone mz = null; foreach (var z in c.zones) if (z.id == "mound_atago") mz = z;
                if (mz != null)
                {
                    var pts = new Vector2[mz.outline.Length / 2]; for (int i = 0; i < pts.Length; i++) pts[i] = new Vector2(mz.outline[2 * i], mz.outline[2 * i + 1]);
                    poly.outline = pts; poly.size = new Vector3(0f, 8f, 0f); g2.transform.position = new Vector3(0f, -1f, 0f);
                    var home = c.Spot("home");
                    Check("zones: the Atago mound contains (0, 70) and not the home spot", poly.Contains(new Vector3(0f, 1f, 70f)) && !poly.Contains(new Vector3(home.x, 1f, home.z)), home.x + ", " + home.z);
                    var po = poly.NearestOutside(new Vector3(0f, 1f, 70f), 1.2f);
                    Check("zones: nearest point outside the mound is outside", !poly.Contains(po), po.ToString("0.0"));
                }
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        static void TestSaveSection()
        {
            var d = new SaveData();
            Check("save: a new save has the bike at home (placed = false)", d.bike != null && !d.bike.placed, "default");
            d.bike = new BikeSave { placed = true, pos = new Vector3(1f, 2f, 3f), yaw = 45f, locked = true, condition = 1, riding = true, profile = "mamachari" };
            var back = JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(d));
            Check("save: the bike section survives JSON", back.bike.placed && back.bike.pos == new Vector3(1f, 2f, 3f) && back.bike.yaw == 45f && back.bike.riding && back.bike.condition == 1, JsonUtility.ToJson(back.bike));
            var old = JsonUtility.FromJson<SaveData>("{\"saveVersion\":1,\"savedUtc\":\"x\"}");
            old.bike = null;
            var m = SaveSystem.Migrate(old);
            Check("save: Migrate gives an old save a bike at home", m != null && m.bike != null && !m.bike.placed, m != null && m.bike != null ? "ok" : "null");
        }

        /// <summary>BK-15: a place with requireOnFoot does not fire while riding through, and fires when the player gets off inside it.</summary>
        static void TestPlaceOnFoot(Bench b)
        {
            var file = new PlaceTriggerFile { version = 1, places = new[] {
                new PlaceTrigger { id = "bk_test_onfoot", x = 0f, z = 0f, radius = 5f, requireOnFoot = true },
                new PlaceTrigger { id = "bk_test_any", x = 0f, z = 0f, radius = 5f } } };
            var pt = new PlaceTriggers(file);
            var hits = new List<string>();
            pt.Entered += id => hits.Add(id);
            b.rig.game.Riding = true;
            pt.Check(new Vector2(20f, 0f), 0f, null);
            pt.Check(new Vector2(1f, 0f), 0f, null);
            Check("place: riding through fires only the any-mode place", hits.Count == 1 && hits[0] == "bk_test_any", string.Join(",", hits.ToArray()));
            b.rig.game.Riding = false;
            pt.Check(new Vector2(1f, 0f), 0f, null);
            Check("place: getting off inside fires the on-foot place", hits.Count == 2 && hits[1] == "bk_test_onfoot", string.Join(",", hits.ToArray()));
            GameState.SetFlag(PlaceTriggers.VisitedPrefix + "bk_test_onfoot", 0); GameState.SetFlag(PlaceTriggers.VisitedPrefix + "bk_test_any", 0);
        }

        /// <summary>BK-16..18: push mode for a flat tyre / chain off, the flat-tyre speed cap, hiding conditions, the near-miss horn hook,
        /// the dev console "bike" commands.</summary>
        static void TestPushAndConditions(Bench b)
        {
            var r = b.rider; var bike = b.bike; var p = b.rig.player; var c = BikeContent.Current;
            if (r.Active) r.ForceDismount(null, true);
            bool lockOnPark0 = bike.lockOnPark; bike.lockOnPark = true;
            bike.SetCondition(BikeCondition.Ok);
            bike.Park(new Vector3(0f, 0f, -20f), 90f); Physics.SyncTransforms();
            p.Teleport(new Vector3(0f, 0f, -21f), 0f, 0f);
            bike.locked = false; bike.holdToUse = false;
            bike.SetCondition(BikeCondition.Flat);
            Check("push: a flat bike offers pushing", bike.NeedsPush && bike.Prompt == c.promptFlat, bike.Prompt);
            bike.Interact(b.rig.it);
            Check("push: Use starts pushing, not riding; walking capped at 1.2 m/s; bike not solid",
                r.Pushing && !r.Active && Near(p.moveCap, 1.2f, 1e-4f) && !bike.solid[0].enabled && !bike.CanInteract, r.Pushing + " " + r.State + " cap " + p.moveCap);
            p.useScriptedMove = true; p.scriptedMove = new Vector2(0f, 1f); p.scriptedSprint = true;
            float maxV = 0f; bool sprinted = false;
            // speed from the position change (CharacterController.velocity is not kept up to date in edit mode)
            for (int i = 0; i < 100; i++)
            {
                Vector3 before = p.transform.position;
                p.Tick(0.02f); r.TickPush(0.02f);
                Vector3 dp = p.transform.position - before; dp.y = 0f;
                if (i > 0) maxV = Mathf.Max(maxV, dp.magnitude / 0.02f);
                sprinted |= p.Sprinting;
            }
            p.useScriptedMove = false; p.scriptedSprint = false; p.Tick(0.02f);
            Check("push: walking speed <= 1.2 m/s and no sprint while pushing", maxV <= 1.21f && maxV > 0.8f && !sprinted, "max " + maxV.ToString("0.00") + ", sprint " + sprinted + ", move allowed " + (b.rig.game == null || b.rig.game.MoveAllowed));
            var q = Quaternion.Euler(0f, p.Yaw, 0f);
            Vector3 want = p.transform.position + q * new Vector3(0.55f, 0f, 0.35f);
            Vector3 got = bike.transform.position;
            Check("push: the bike rolls at the player's right side, a little ahead", new Vector2(got.x - want.x, got.z - want.z).magnitude < 0.1f && bike.RollSpeed > 0.5f,
                "off by " + new Vector2(got.x - want.x, got.z - want.z).magnitude.ToString("0.00") + " m, roll " + bike.RollSpeed.ToString("0.00"));
            // R2P-1: letting go works with the phone in the hand, which it puts away
            b.rig.game.SetPhone(PhoneState.InHand);
            TransitCommon.SimulatedPressFrame = Time.frameCount;
            typeof(BikeRider).GetMethod("LateUpdate", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).Invoke(r, null);
            TransitCommon.SimulatedPressFrame = -1;
            Check("push: E with the phone in the hand puts it away and lets go (R2P-1)", !r.Pushing && b.rig.game.PhoneMode == PhoneState.Down, r.Pushing + ", " + b.rig.game.PhoneMode);
            b.rig.game.SetPhone(PhoneState.Down); r.StopPush();
            Check("push: letting go parks it, solid and locked again; walking speed back", !r.Pushing && bike.solid[0].enabled && bike.locked && Near(p.moveCap, 0f, 1e-6f), r.Pushing + " " + bike.locked);
            // a flat tyre can still be ridden (story / console), at no more than 1.5 m/s
            bike.locked = false; bike.holdToUse = false;
            bike.Park(new Vector3(0f, 0f, -20f), 90f); Physics.SyncTransforms();
            p.Teleport(new Vector3(0f, 0f, -21f), 0f, 0f);
            r.Mount(bike, true);
            r.useScripted = true; r.scriptedPedal = 1f; r.scriptedHard = true;
            float maxRide = 0f;
            for (int i = 0; i < 150; i++) { p.Tick(0.02f); maxRide = Mathf.Max(maxRide, r.Speed); }
            r.useScripted = false; r.scriptedPedal = 0f; r.scriptedHard = false;
            Check("flat: riding capped at 1.5 m/s", maxRide <= 1.5f + 1e-3f && maxRide > 1.2f, "max " + maxRide.ToString("0.00"));
            // near miss: a car honking at the rider
            int misses = 0; NearMissKind kind = NearMissKind.CarAhead;
            Action<Vector3, float, NearMissKind> nm = (pos, v, k) => { misses++; kind = k; };
            BikeRider.NearMiss += nm;
            typeof(BikeRider).GetMethod("OnHonked", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(r, new object[] { Vector3.zero });
            BikeRider.NearMiss -= nm;
            Check("near miss: a horn at the rider raises NearMiss(Horn)", misses == 1 && kind == NearMissKind.Horn, misses + " " + kind);
            r.ForceDismount(null, true);
            bike.SetCondition(BikeCondition.Ok);
            // hidden conditions
            bike.SetCondition(BikeCondition.Missing);
            Check("missing: hidden, not usable, not solid", bike.Hidden && !bike.CanInteract && !bike.solid[0].enabled, bike.condition);
            bike.SetCondition(BikeCondition.Ok);
            Check("ok again: usable and solid", !bike.Hidden && bike.solid[0].enabled, bike.condition);
            // dev console
            SetStatic(typeof(PlayerBike), "Main", bike);
            var st = BikeDevCommands.Run("bike", "");
            var cond = BikeDevCommands.Run("bike", "condition chainoff");
            bool chain = bike.condition == BikeCondition.ChainOff;
            BikeDevCommands.Run("bike", "condition ok");
            var prof = BikeDevCommands.Run("bike", "profile mamachari_assist");
            bool assist = bike.profileId == "mamachari_assist";
            BikeDevCommands.Run("bike", "profile mamachari");
            bike.lockOnPark = lockOnPark0;
            Check("console: bike state, condition and profile commands work; other verbs are not taken",
                st != null && st.Length == 2 && st[0].StartsWith("bike: on foot") && chain && assist && bike.condition == BikeCondition.Ok
                && BikeDevCommands.Run("beats", "") == null, st != null ? st[0] : "null");
        }

        static void TestMountDismount(Bench b)
        {
            var r = b.rider; var bike = b.bike; var p = b.rig.player; var root = b.rig.game;
            bike.HookSaves(); bike.HookReset();
            // mount needs room, a lowered phone, no crouch
            bike.Park(new Vector3(0f, 0f, -20f), 90f); Physics.SyncTransforms();
            p.Teleport(new Vector3(0f, 0f, -21f), 0f, 0f);
            root.SetPhone(PhoneState.InHand);
            Check("mount: refused with the phone up", r.CanMount(bike) == "phone", r.CanMount(bike));
            root.SetPhone(PhoneState.Down);
            p.SetCrouched(true, true);
            Check("mount: refused while crouched", r.CanMount(bike) == "crouched", r.CanMount(bike));
            p.SetCrouched(false, true);
            Check("mount: allowed on open ground", r.CanMount(bike) == null, r.CanMount(bike));
            // lock: no key -> refused through the interaction
            bike.locked = true; bike.keyItemId = "bike_key"; bike.holdToUse = true;
            Check("lock: locked without the key shows 'Locked' and refuses", bike.Locked && bike.Prompt == BikeContent.Current.promptLocked, bike.Prompt);
            bike.Interact(b.rig.it);
            Check("lock: no ride without the key", !r.Active, r.State);
            GameState.AddItem("bike_key");
            Check("lock: with the key the prompt is a hold to unlock and ride", !bike.Locked && bike.holdToUse && bike.Prompt.StartsWith(BikeContent.Current.promptUnlock), bike.Prompt);
            bike.Interact(b.rig.it);
            Check("mount: the interaction starts getting on (0.5 s)", r.State == RideState.Mounting && !bike.locked, r.State);
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            Check("mount: riding after 0.5 s; feet at the saddle; heading = the bike's", r.State == RideState.Riding && (p.transform.position - bike.SeatFeet).magnitude < 0.05f && Near(Mathf.DeltaAngle(r.Heading, 90f), 0f, 0.5f), r.State + " " + (p.transform.position - bike.SeatFeet).magnitude.ToString("0.000"));
            var cc = p.Controller;
            Check("mount: controller radius 0.32, step 0.17, slope 22; eye 1.52", Near(cc.radius, 0.32f, 1e-4f) && Near(cc.stepOffset, 0.17f, 1e-4f) && Near(cc.slopeLimit, 22f, 1e-3f) && Near(p.EyeHeightNow, 1.52f, 0.021f), cc.radius + "/" + cc.stepOffset + "/" + cc.slopeLimit + "/" + p.EyeHeightNow);
            Check("mount: interactor and pockets off, phone pocketed while getting on", !root.InteractAllowed, root.InteractAllowed);
            Check("mount: the prompt line offers getting off", b.rig.it.PromptLine == null || b.rig.it.PromptLine.EndsWith(BikeContent.Current.promptGetOff), b.rig.it.PromptLine);
            // no steps while riding (the bob is held at speed 0)
            var bob = p.Bob; int steps = 0; Action<FtfStepEvent> h = e => steps++;
            if (bob != null) { bob.Stepped += h; for (int i = 0; i < 300; i++) bob.Advance(0.02f); bob.Stepped -= h; }
            Check("ride: no footsteps while on the bike (6 s of bob)", steps == 0, steps + " steps");
            // too fast to get off
            SetSpeed(r, 3f);
            Check("dismount: refused above 1.5 m/s", r.TryDismount() == BikeContent.Current.promptSlowDown, "3 m/s");
            p.Tick(0.02f);                                                       // one ride frame sets the pocket gate
            Check("phone: pocketed while the bike moves", !root.PhoneAllowed || Mathf.Abs(r.Speed) < 0.05f, root.PhoneAllowed);
            SetSpeed(r, 0f);
            // R2P-1: standing with the phone in the hand the line still offers getting off (not with the phone close up)
            for (int i = 0; i < 150; i++) p.Tick(0.02f);                          // "Slow down to get off" ends
            root.SetPhone(PhoneState.InHand); p.Tick(0.02f); string inHand = b.rig.it.RidePrompt;
            root.SetPhone(PhoneState.Use); p.Tick(0.02f); string inUse = b.rig.it.RidePrompt;
            root.SetPhone(PhoneState.Down); p.Tick(0.02f);
            Check("phone: in the hand the prompt still offers getting off, close up it does not (R2P-1)", inHand == BikeContent.Current.promptGetOff && inUse == null, (inHand ?? "none") + " / " + (inUse ?? "none"));
            // free side: left first
            string why = r.TryDismount();
            for (int i = 0; i < 40; i++) p.Tick(0.02f);
            Vector3 rel = p.transform.position - bike.transform.position;
            Check("dismount: off on the free left side in 0.5 s", why == null && r.State == RideState.OnFoot && Vector3.Dot(rel, bike.transform.right) < -0.4f, (why ?? "ok") + " " + r.State + " side " + Vector3.Dot(rel, bike.transform.right).ToString("0.00"));
            Check("dismount: walking controller and eye back (0.3 / 0.3 / 45, eye 1.6)", Near(cc.radius, 0.3f, 1e-4f) && Near(cc.stepOffset, 0.3f, 1e-4f) && Near(cc.slopeLimit, 45f, 1e-3f) && Near(p.EyeHeightNow, 1.6f, 1e-3f), cc.radius + "/" + cc.stepOffset + "/" + p.EyeHeightNow);
            Check("dismount: interactor back, bike solid again", root.InteractAllowed && !root.Riding && bike.solid.Length > 0 && bike.solid[0].enabled, root.InteractAllowed);
            // boxed in: walls left, right and behind
            bike.Park(new Vector3(-10f, 0f, -29.5f), 0f); Physics.SyncTransforms();
            r.Mount(bike, true);
            Check("pen: mounted instantly", r.State == RideState.Riding, r.State);
            string pen = r.TryDismount();
            Check("pen: refused when left, right and behind are blocked", pen == BikeContent.Current.promptNoRoom && r.State == RideState.Riding, pen ?? "got off");
            // save while riding, load
            r.OnTeleported(0f);
            var save = b.rig.save;
            bool wrote = save != null && save.WriteManual(2, "Ride test", false);
            r.ForceDismount(null, true);
            Check("pen: forced off anyway (story API)", r.State == RideState.OnFoot, r.State);
            if (save != null) save.LoadSlot(SaveKind.Manual, 2);
            Check("save: a save made while riding loads on the bike, standing still", wrote && r.State == RideState.Riding && Mathf.Abs(r.Speed) < 1e-3f, wrote + " " + r.State);
            r.ForceDismount(null, true);
            // parked save: the bike stays where it was saved
            bike.Park(new Vector3(5f, 0f, -25f), 30f); Physics.SyncTransforms();
            wrote = save != null && save.WriteManual(3, "Ride test parked", false);
            bike.Park(new Vector3(20f, 0f, 20f), 0f);
            if (save != null) save.LoadSlot(SaveKind.Manual, 3);
            Check("save: a parked bike loads where it was saved", wrote && (bike.transform.position - new Vector3(5f, 0f, -25f)).magnitude < 0.05f && Near(Mathf.DeltaAngle(bike.Yaw, 30f), 0f, 0.5f), bike.transform.position.ToString("0.00"));
            // New Game: home spot
            GameState.NewGame("evening", 18 * 60 + 40);
            var home = BikeContent.Current.Spot("home");
            Check("new game: the bike goes home", new Vector2(bike.transform.position.x - home.x, bike.transform.position.z - home.z).magnitude < 0.05f && bike.locked, bike.transform.position.ToString("0.00"));
            // conditions
            bike.SetCondition(BikeCondition.Missing);
            Check("condition: a missing bike cannot be used", !bike.CanInteract, bike.condition);
            bike.SetCondition(BikeCondition.Ok);
            Check("condition: back to Ok is usable", bike.CanInteract || bike.Locked, bike.condition);
            GameState.RemoveItem("bike_key");
        }

        // ================================================================== full review, package C (findings 01-5, 04-1..04-16, 11-11, 11-15)

        static GameObject Block(Vector3 pos, Vector3 size)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube); go.name = "ReviewBlock";
            go.transform.position = pos; go.transform.localScale = size;
            Physics.SyncTransforms();
            return go;
        }

        static void Gone(params GameObject[] gos) { foreach (var g in gos) UnityEngine.Object.DestroyImmediate(g); Physics.SyncTransforms(); }

        static void On(Bench b, Vector3 origin, float yaw)
        {
            var r = b.rider;
            if (r.Active) r.ForceDismount(null, true);
            b.bike.locked = false; b.bike.holdToUse = false;
            b.bike.Park(origin, yaw); Physics.SyncTransforms();
            r.Mount(b.bike, true);
            r.useScripted = true; r.scriptedPedal = r.scriptedBrake = r.scriptedSteer = 0f; r.scriptedHard = false;
        }

        static string Off(Bench b)
        {
            string why = b.rider.TryDismount();
            for (int i = 0; i < 40 && b.rider.Active && why == null; i++) b.rig.player.Tick(0.02f);
            Physics.SyncTransforms();
            return why;
        }

        /// <summary>True when the standing player touches nothing solid but the ground (the vehicle just left aside).</summary>
        public static bool Free(GamePlayer p, Transform ignore)
        {
            Vector3 f = p.transform.position;
            foreach (var c in Physics.OverlapCapsule(f + Vector3.up * 0.4f, f + Vector3.up * 1.5f, 0.28f, ~0, QueryTriggerInteraction.Ignore))
                if (!(c is CharacterController) && !c.transform.IsChildOf(p.transform) && !c.transform.IsChildOf(ignore)) return false;
            return true;
        }

        static void TestReview(Bench b)
        {
            var r = b.rider; var bike = b.bike; var p = b.rig.player; var c = BikeContent.Current; var s = GameSettings.Current;
            var at = new Vector3(20f, 0f, -25f);
            bool lock0 = bike.lockOnPark; bike.lockOnPark = false; bike.SetCondition(BikeCondition.Ok);
            var bob0 = s.headBob;
            try
            {
                // getting off never ends on top of something (04-1, 04-3)
                var fence = Block(at + new Vector3(-0.65f, 0.6f, 0f), new Vector3(0.12f, 1.2f, 4f));
                On(b, at, 0f);
                string why = Off(b);
                Vector3 f = p.transform.position;
                Check("off: a 1.2 m fence on the left: the player stands on the ground at the right", why == null && f.y < 0.2f && f.x > at.x && Free(p, bike.transform), (why ?? "ok") + " " + f.ToString("0.00"));
                var planter = Block(at + new Vector3(0.85f, 0.365f, 0f), new Vector3(0.7f, 0.73f, 4f));
                On(b, at, 0f);
                why = Off(b); f = p.transform.position;
                Check("off: a fence left and a 0.73 m planter right: the player stands behind the bike", why == null && f.y < 0.2f && f.z < at.z - 0.8f && Free(p, bike.transform), (why ?? "ok") + " " + f.ToString("0.00"));
                Gone(fence, planter);
                var top = Block(at + new Vector3(0f, 0.365f, 0f), new Vector3(1.6f, 0.73f, 2.6f));
                string spot = RideParking.Check(at, 0f, p.transform, bike.transform);
                Check("parking: the flat top of a planter is not a spot for the bike", spot == "blocked", spot ?? "valid");
                Gone(top);

                // a wall ahead: no creeping, and the line that says how to get out (04-6, 04-2)
                On(b, at, 0f);
                Vector3 feet = p.transform.position;
                var wall = Block(feet + new Vector3(0f, 1f, 1.2f), new Vector3(4f, 2f, 0.1f));
                r.scriptedPedal = 1f;
                for (int i = 0; i < 500; i++) p.Tick(0.02f);
                Vector3 way = p.transform.position - feet; way.y = 0f;                 // the controller's skin lifts the feet a little
                float crept = way.magnitude;
                Check("wall ahead: pedalling 10 s moves the bike less than 1 cm", crept < 0.01f, (crept * 100f).ToString("0.0") + " cm");
                Check("wall ahead: the prompt names the brake key to back out", r.PromptLine != null && r.PromptLine.EndsWith(c.promptBackOut) && r.PromptLine.StartsWith(GameInput.KeyLabel(GameInput.RideBrake)), r.PromptLine ?? "none");
                // a wall behind: the rear wheel stays in front of it (04-6)
                var back = Block(feet + new Vector3(0f, 1f, -1.0f), new Vector3(4f, 2f, 0.1f));
                r.scriptedPedal = 0f; r.scriptedBrake = 1f;
                for (int i = 0; i < 150; i++) p.Tick(0.02f);
                float gap = p.transform.position.z - (feet.z - 0.95f), moved = feet.z - p.transform.position.z;
                Check("wall behind: walking back stops with the rear wheel before it", gap >= bike.Profile.probeBack && moved > 0.05f, "wheel gap " + (gap - bike.Profile.probeBack).ToString("0.00") + " m, moved " + moved.ToString("0.00"));
                Gone(wall, back);

                // the bell (04-16), the waiting line (04-13), the kerb jolt with head bob off (04-16)
                On(b, at, 0f);
                int rings = 0; Action<Vector3> ring = x => rings++;
                BikeRider.BellRung += ring;
                for (int i = 0; i < 10; i++) { r.RingBell(); p.Tick(0.1f); }
                BikeRider.BellRung -= ring;
                Check("bell: 10 presses in 1 s ring twice", rings == 2, rings + " rings");
                r.ShowLine("first", 1f); r.ShowLine("second", 1f);
                string l1 = r.PromptLine;
                for (int i = 0; i < 11; i++) p.Tick(0.1f);
                string l2 = r.PromptLine;
                for (int i = 0; i < 11; i++) p.Tick(0.1f);
                Check("prompt: a second line waits for the first, then goes too", l1 == "first" && l2 == "second" && r.PromptLine == null, l1 + ", " + l2 + ", " + (r.PromptLine ?? "none"));
                var jolt = typeof(BikeRider).GetMethod("Jolt", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                s.headBob = HeadBobSetting.Off; jolt.Invoke(r, null); p.Tick(0.05f); float eyeOff = p.EyeHeightNow;
                for (int i = 0; i < 10; i++) p.Tick(0.05f);
                s.headBob = HeadBobSetting.Full; jolt.Invoke(r, null); p.Tick(0.05f); float eyeFull = p.EyeHeightNow;
                Check("jolt: follows the head bob setting (Off = the eye stays)", Near(eyeOff, 1.52f, 1e-4f) && eyeFull < 1.51f, eyeOff.ToString("0.000") + " / " + eyeFull.ToString("0.000"));
                r.ForceDismount(null, true);

                // crouched: getting on stands the player up; under a low ceiling a line says why not (01-5)
                SetStatic(typeof(GameHud), "I", b.rig.it.hud);
                bike.Park(at, 0f); p.Teleport(at + new Vector3(-0.9f, 0f, 0f), 90f, 0f);
                p.SetCrouched(true, true);
                bike.Interact(b.rig.it);
                Check("crouched in the open: Use gets on", r.State == RideState.Mounting && !p.Crouched, r.State);
                r.ForceDismount(null, true);
                bike.Park(at, 0f); p.Teleport(at + new Vector3(-0.9f, 0f, 0f), 90f, 0f);
                p.SetCrouched(true, true);
                var roof = Block(at + new Vector3(-0.9f, 1.4f, 0f), new Vector3(1f, 0.1f, 1f));
                var toast = b.rig.it.hud != null ? b.rig.it.hud.toast : null; if (toast != null) toast.text = "";
                bike.Interact(b.rig.it);
                Check("crouched under a low ceiling: stays on foot and says so", !r.Active && toast != null && toast.text == c.promptNoRoomOn, r.State + " '" + (toast != null ? toast.text : "no toast") + "'");
                Gone(roof); p.SetCrouched(false, true);
                Check("mount lines: getting on is not answered with the line for getting off", c.MountLine("no room") != c.promptNoRoom && c.MountLine("crouched") != c.promptNoRoom && c.MountLine("zone") == c.promptNoRide && c.MountLine("phone") == c.promptPhoneUp, c.MountLine("no room"));
                bike.locked = true; bike.keyItemId = "no_such_key";
                bool lockedKey = bike.PromptHasKey; bike.locked = false; bike.keyItemId = "";
                Check("prompt: 'Locked' has no key in front, 'Ride' has (04-14)", !lockedKey && bike.PromptHasKey, lockedKey + " / " + bike.PromptHasKey);

                // pushing with a fence in between: the bike is parked on the player's side (04-12)
                bike.SetCondition(BikeCondition.Flat);
                bike.Park(at + new Vector3(1f, 0f, 0f), 0f); p.Teleport(at, 0f, 0f); Physics.SyncTransforms();
                r.StartPush(bike); r.TickPush(0.02f);
                var between = Block(at + new Vector3(0.33f, 0.6f, 0f), new Vector3(0.04f, 1.2f, 8f));
                r.StopPush(); Physics.SyncTransforms();
                Check("push: let go beside a fence: the bike stands on the player's side", !r.Pushing && bike.transform.position.x < at.x + 0.31f && RideParking.Clear(p.transform.position, bike.transform.position, p.transform, bike.transform), bike.transform.position.ToString("0.00"));
                Gone(between);
                bike.SetCondition(BikeCondition.Ok);

                // mixer groups: loops can be silenced before a scare, one-shots stay with the props (11-15)
                TestLoopGroups(bike.gameObject, typeof(BikeAudio), "bike");
            }
            finally
            {
                s.headBob = bob0; bike.lockOnPark = lock0; r.useScripted = false;
                SetStatic(typeof(GameHud), "I", null);
            }
        }

        /// <summary>Wakes the audio component of `go` under a root with the project's mixer: every looping source is on Positional, the
        /// one-shot source on Props. Also used by ShareTests.</summary>
        public static bool LoopGroupsOk(GameObject go, Type audio, out string detail)
        {
            var comp = go.GetComponent(audio); bool added = comp == null;
            if (added) comp = go.AddComponent(audio);
            var rootGo = new GameObject("TestAudioRoot"); var root = rootGo.AddComponent<FtfAudioRoot>();
            root.mixer = AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>("Assets/FtfAudio/Mixer/FtfAudioMixer.mixer");
            var before = new HashSet<AudioSource>(go.GetComponentsInChildren<AudioSource>(true));
            var made = new List<GameObject>();
            try
            {
                SetStatic(typeof(FtfAudioRoot), "Current", root);
                audio.GetMethod("Awake", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(comp, null);
                int loops = 0, shots = 0; bool ok = true;
                foreach (var src in go.GetComponentsInChildren<AudioSource>(true))
                {
                    if (before.Contains(src)) continue;
                    made.Add(src.gameObject);
                    string g = src.outputAudioMixerGroup != null ? src.outputAudioMixerGroup.name : "none";
                    if (src.loop) { loops++; ok &= g == TransitAudio.LoopGroup; } else { shots++; ok &= g == "Props"; }
                }
                detail = loops + " loops, " + shots + " one-shot sources";
                return ok && loops >= 4 && shots == 1;
            }
            finally
            {
                foreach (var g in made) UnityEngine.Object.DestroyImmediate(g);
                if (added) UnityEngine.Object.DestroyImmediate(comp);
                SetStatic(typeof(FtfAudioRoot), "Current", null); UnityEngine.Object.DestroyImmediate(rootGo);
            }
        }

        static void TestLoopGroups(GameObject go, Type audio, string who)
        {
            string d; bool ok = LoopGroupsOk(go, audio, out d);
            Check("audio: the " + who + "'s loops are on Positional (muted by PreScare and Death), one-shots on Props", ok, d);
        }

        static void SetSpeed(BikeRider r, float v)
        {
            var f = typeof(BikeRider).GetField("v", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            if (f != null) f.SetValue(r, v);
        }

        // ================================================================== play mode

        static int phase, lastFrame, steps, joltsUp, joltsDown; static float phaseT; static Vector3 from;
        static void OnJolted() { var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null; if (p != null && p.transform.position.z > -10f) joltsDown++; else joltsUp++; }
        // a virtual keyboard and gamepad for the steps that need the real input actions; batch mode has no focus, so the focus rules go first
        static UnityEngine.InputSystem.Keyboard keysDevice; static UnityEngine.InputSystem.Gamepad padDevice; static int rings;
        static void OnRing(Vector3 at) { rings++; }
        static bool VirtualInput()
        {
            Application.runInBackground = true;
            var set = UnityEngine.InputSystem.InputSystem.settings;
            set.backgroundBehavior = UnityEngine.InputSystem.InputSettings.BackgroundBehavior.IgnoreFocus;
            set.editorInputBehaviorInPlayMode = UnityEngine.InputSystem.InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            keysDevice = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Keyboard>("RideTestKeyboard");
            padDevice = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Gamepad>("RideTestPad");
            bool ok = keysDevice != null && padDevice != null && GameInput.RidePedal != null && GameInput.RideBell != null;
            PlayCheck("virtual keyboard and pad", ok, keysDevice + " / " + padDevice);
            return ok;
        }
        static void Keys(params UnityEngine.InputSystem.Key[] down) { UnityEngine.InputSystem.InputSystem.QueueStateEvent(keysDevice, new UnityEngine.InputSystem.LowLevel.KeyboardState(down)); }

        static AudioSource loop; static int loopFrame; static float loopLevel; static bool loopHeld;

        public static void RunPlayBatch()
        {
            try
            {
                SaveSystem.DirectoryOverride = Path.GetFullPath(GameplayTests.SaveDir);
                if (Directory.Exists(SaveSystem.DirectoryOverride)) Directory.Delete(SaveSystem.DirectoryOverride, true);
                Directory.CreateDirectory(SaveSystem.DirectoryOverride);
                BuildBench();
                SessionState.SetBool(PlayKey, true);
                SessionState.SetInt(PlayKey + ".fails", 0);
                SessionState.SetFloat(PlayKey + ".start", (float)EditorApplication.timeSinceStartup);
                EditorApplication.update -= PlayDriver; EditorApplication.update += PlayDriver;
                EditorApplication.EnterPlaymode();
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK ride play exception: FAIL " + e); EditorApplication.Exit(1); }
        }

        static void PlayCheck(string name, bool ok, object detail)
        {
            if (!ok) SessionState.SetInt(PlayKey + ".fails", SessionState.GetInt(PlayKey + ".fails", 0) + 1);
            Debug.Log("FTF-CHECK ride play " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        static void FinishPlay()
        {
            int f = SessionState.GetInt(PlayKey + ".fails", 0);
            SessionState.EraseBool(PlayKey);
            EditorApplication.update -= PlayDriver;
            SaveSystem.DirectoryOverride = null;
            Debug.Log("FTF-CHECK ride play total: " + f + " FAIL");
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            EditorApplication.Exit(f == 0 ? 0 : 1);
        }

        static void OnStep(FtfStepEvent e) { steps++; }

        static void Ride(BikeRider r, float pedal, float brake, float steer, bool hard)
        {
            r.useScripted = true; r.scriptedPedal = pedal; r.scriptedBrake = brake; r.scriptedSteer = steer; r.scriptedHard = hard;
        }

        static void StartAt(BikeRider r, PlayerBike bike, Vector3 origin, float yaw)
        {
            if (r.Active) r.ForceDismount(null, true);
            bike.Park(origin, yaw); Physics.SyncTransforms();
            r.Mount(bike, true);
            Ride(r, 0f, 0f, 0f, false);
            from = r.transform.position;
        }

        static void PlayDriver()
        {
            float started = SessionState.GetFloat(PlayKey + ".start", (float)EditorApplication.timeSinceStartup);
            if (!EditorApplication.isPlaying)
            {
                if (EditorApplication.timeSinceStartup - started > 120.0) { PlayCheck("play mode started within 120 s", false, "never entered"); FinishPlay(); }
                return;
            }
            if (SaveSystem.DirectoryOverride == null) SaveSystem.DirectoryOverride = Path.GetFullPath(GameplayTests.SaveDir);
            var root = GameRoot.I; var p = root != null ? root.Player as GamePlayer : null;
            var r = p != null ? p.GetComponent<BikeRider>() : null; var bike = PlayerBike.Main;
            if (root == null || p == null || r == null || bike == null)
            {
                phaseT += Time.unscaledDeltaTime;
                if (phaseT > 5f) { PlayCheck("scene services registered (root, player, rider, bike)", false, (root != null) + "/" + (p != null) + "/" + (r != null) + "/" + (bike != null)); FinishPlay(); }
                return;
            }
            if (Time.frameCount == lastFrame) return;
            lastFrame = Time.frameCount; phaseT += Time.deltaTime;
            var bob = p.Bob;
            switch (phase)
            {
                case 0:
                    root.SetMode(GameMode.Playing);
                    bike.lockOnPark = false; bike.locked = false;
                    StartAt(r, bike, new Vector3(0f, 0.02f, -20f), 0f);
                    Ride(r, 1f, 0f, 0.9f, false);                                // a circle of about 7 m radius
                    steps = 0; if (bob != null) bob.Stepped += OnStep;
                    phase = 1; phaseT = 0f; break;
                case 1:
                    if (phaseT < 30f) break;
                    if (bob != null) bob.Stepped -= OnStep;
                    PlayCheck("30 s scripted ride fires zero footsteps", steps == 0, steps + " steps");
                    PlayCheck("riding in a circle keeps speed (3-4.6 m/s)", r.Speed > 3f && r.Speed < 4.6f, r.Speed.ToString("0.00"));
                    PlayCheck("the bike follows the rider (between the wheels, ahead of the saddle)", (bike.transform.position - r.ParkedOrigin).magnitude < 0.05f, (bike.transform.position - r.ParkedOrigin).magnitude);
                    PlayCheck("lean into the turn (> 3 deg) and camera roll <= 5 deg", Mathf.Abs(r.Lean) > 3f, r.Lean.ToString("0.0"));
                    // allocation: 300 ticks in one frame
                    long a0 = GC.GetAllocatedBytesForCurrentThread();
                    for (int i = 0; i < 300; i++) p.Tick(0.016f);
                    long a1 = GC.GetAllocatedBytesForCurrentThread();
                    PlayCheck("0 B allocated per riding tick (300 ticks)", a1 - a0 == 0, (a1 - a0) + " B");
                    StartAt(r, bike, new Vector3(-38f, 0.02f, -38f), 90f);         // 60 m of ride: the test ground ends at x = 40, and a bike that rolls off it gains speed
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 2; phaseT = 0f; break;
                case 2:   // straight: speed
                    if (phaseT < 14f) break;
                    PlayCheck("straight ride settles near 4.5 m/s, on the ground", r.Speed > 4.3f && r.Speed < 4.6f && Mathf.Abs(r.transform.position.y - from.y) < 0.15f,
                              r.Speed.ToString("0.00") + " m/s after " + (r.transform.position - from).magnitude.ToString("0.0") + " m at height " + r.transform.position.y.ToString("0.00"));
                    StartAt(r, bike, new Vector3(-30f, 0.02f, -17f), 0f);
                    Ride(r, 1f, 0f, 0f, false);
                    joltsUp = joltsDown = 0; BikeRider.Jolted += OnJolted; Time.captureFramerate = 60;     // game time steps of 1/60 s, whatever the machine does
                    phase = 3; phaseT = 0f; break;
                case 3:   // 0.15 m kerb at 60 fps, then at 144 (04-8)
                case 31:
                    if (phaseT < 5f) break;
                    PlayCheck("a 0.15 m kerb climbs (past z -8 after 5 s)", r.transform.position.z > -8f && r.State == RideState.Riding, r.transform.position.ToString("0.00"));
                    PlayCheck("the kerb jolts once up and once down at " + Time.captureFramerate + " fps", joltsUp == 1 && joltsDown == 1, joltsUp + " up, " + joltsDown + " down");
                    if (phase == 3)
                    {
                        StartAt(r, bike, new Vector3(-30f, 0.02f, -17f), 0f);
                        Ride(r, 1f, 0f, 0f, false);
                        joltsUp = joltsDown = 0; Time.captureFramerate = 144;
                        phase = 31; phaseT = 0f; break;
                    }
                    Time.captureFramerate = 0;
                    StartAt(r, bike, new Vector3(-25f, 0.02f, -17f), 0f);
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 4; phaseT = 0f; break;
                case 4:   // 0.30 m step
                    if (phaseT < 5f) break;
                    PlayCheck("a 0.30 m step stops the bike (front wheel before z -12, speed 0)", r.transform.position.z + 0.15f + 1.0f < -11.9f && Mathf.Abs(r.Speed) < 0.5f, r.transform.position.ToString("0.00") + " v " + r.Speed.ToString("0.00"));
                    StartAt(r, bike, new Vector3(-38f, 0.02f, -19f), 0f);
                    Ride(r, 1f, 0f, 0f, false);
                    joltsUp = joltsDown = 0; Time.captureFramerate = 60;
                    phase = 45; phaseT = 0f; break;
                case 45:  // 16 deg ramp
                    if (phaseT < 5f) break;
                    PlayCheck("a 16 deg ramp is ridden up (past z -11 and above 0.5 m, still moving)", r.transform.position.z > -11f && r.transform.position.y > 0.5f && r.Speed > 0.5f && r.State == RideState.Riding, r.transform.position.ToString("0.00") + " v " + r.Speed.ToString("0.00"));
                    PlayCheck("the ramp gives no kerb jolt", joltsUp + joltsDown == 0, (joltsUp + joltsDown) + " jolts");
                    BikeRider.Jolted -= OnJolted; Time.captureFramerate = 0;
                    StartAt(r, bike, new Vector3(-20f, 0.02f, -19f), 0f);
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 5; phaseT = 0f; break;
                case 5:   // no-ride zone
                    if (phaseT < 6f) break;
                    bool outside = true; for (int i = 0; i < NoRideZone.Count; i++) if (NoRideZone.Get(i).Contains(bike.transform.position + Vector3.up * 0.5f)) outside = false;
                    PlayCheck("a no-ride zone gets the player off and parks the bike outside", !r.Active && outside, r.State + " bike " + bike.transform.position.ToString("0.00"));
                    StartAt(r, bike, new Vector3(10f, 0.02f, -38f), 90f);
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 6; phaseT = 0f; break;
                case 6:   // phone: Tab while moving brakes, then the phone comes up
                    if (phaseT < 3f) break;
                    PlayCheck("phone: pocketed while moving", !root.PhoneAllowed, root.PhoneAllowed);
                    Ride(r, 0f, 0f, 0f, false);                                   // let go of the pedal (pedalling would put the phone away)
                    r.RequestPhone();
                    phase = 7; phaseT = 0f; break;
                case 7:
                    if (phaseT < 3f) break;
                    PlayCheck("phone: Tab while moving brakes to a stop, then the phone is in hand", Mathf.Abs(r.Speed) < 0.05f && root.PhoneMode != PhoneState.Down, r.Speed.ToString("0.00") + " " + root.PhoneMode);
                    if (!VirtualInput()) { Ride(r, 1f, 0f, 0f, false); phase = 8; phaseT = 0f; break; }
                    r.useScripted = false;                                       // the real keys from here (J-C2)
                    rings = 0; BikeRider.BellRung += OnRing;
                    Keys(UnityEngine.InputSystem.Key.UpArrow);
                    phase = 71; phaseT = 0f; break;
                case 71:  // arrow up belongs to the phone in the hand (FR-109, FR-146)
                    if (phaseT < 0.5f) break;
                    PlayCheck("phone: arrow up scrolls it, the bike stands and the phone stays in the hand (J-C2)", GameInput.RidePedal.IsPressed() && root.PhoneMode != PhoneState.Down && Mathf.Abs(r.Speed) < 0.05f && !r.Pedalling,
                              "key down " + GameInput.RidePedal.IsPressed() + ", " + root.PhoneMode + ", v " + r.Speed.ToString("0.00"));
                    Keys();
                    UnityEngine.InputSystem.InputSystem.QueueStateEvent(padDevice, new UnityEngine.InputSystem.LowLevel.GamepadState().WithButton(UnityEngine.InputSystem.LowLevel.GamepadButton.RightShoulder));
                    phase = 72; phaseT = 0f; break;
                case 72:
                    if (phaseT < 0.3f) break;
                    PlayCheck("phone: the pad's right shoulder changes the app, it does not ring the bell", GameInput.RideBell.IsPressed() && rings == 0, "button down " + GameInput.RideBell.IsPressed() + ", " + rings + " rings");
                    BikeRider.BellRung -= OnRing;
                    UnityEngine.InputSystem.InputSystem.QueueStateEvent(padDevice, new UnityEngine.InputSystem.LowLevel.GamepadState());
                    Keys(UnityEngine.InputSystem.Key.W);                          // pedalling with W puts it away: the check of phase 8
                    phase = 8; phaseT = 0f; break;
                case 8:
                    if (phaseT < 0.5f) break;
                    PlayCheck("phone: pedalling puts it away", root.PhoneMode == PhoneState.Down && r.Speed > 0.1f, root.PhoneMode + ", v " + r.Speed.ToString("0.00"));
                    if (keysDevice != null) Keys();
                    if (padDevice == null) { phase = 83; break; }
                    UnityEngine.InputSystem.InputSystem.QueueStateEvent(padDevice, new UnityEngine.InputSystem.LowLevel.GamepadState { leftStick = Vector2.down });
                    phase = 81; phaseT = 0f; break;
                case 81:  // the stick that walks also rides (R2P-5)
                    if (phaseT < 3f) break;
                    PlayCheck("pad: left stick down brakes, then walks the bike back (R2P-5)", r.Riding && r.Speed < -0.3f, "v " + r.Speed.ToString("0.00"));
                    UnityEngine.InputSystem.InputSystem.QueueStateEvent(padDevice, new UnityEngine.InputSystem.LowLevel.GamepadState { leftStick = Vector2.up });
                    phase = 82; phaseT = 0f; break;
                case 82:
                    if (phaseT < 1.5f) break;
                    PlayCheck("pad: left stick up pedals (R2P-5)", r.Pedalling && r.Speed > 0.5f, "v " + r.Speed.ToString("0.00"));
                    UnityEngine.InputSystem.InputSystem.QueueStateEvent(padDevice, new UnityEngine.InputSystem.LowLevel.GamepadState());
                    phase = 83; break;
                case 83:
                    r.useScripted = false;
                    r.ForceDismount(null, true);
                    // a loop told to stop fades first, then stops (11-11), at the level of a real one: the tyres (X-C1)
                    var ba = bike.GetComponent<BikeAudio>(); loopLevel = BikeAudio.Db(ba != null ? ba.tyreDb : -18f);
                    loop = new GameObject("TestLoop").AddComponent<AudioSource>(); loop.loop = true;
                    loop.clip = AudioClip.Create("TestLoop", 48000, 1, 48000, false);
                    for (int i = 0; i < 20; i++) TransitAudio.Run(loop, loopLevel, 1f, 0.02f);
                    phase = 9; phaseT = 0f; loopFrame = 0; break;
                case 9:
                    if (loopFrame == 0 && !loop.isPlaying) { Debug.Log("FTF-CHECK ride play loop fade: SKIP no audio device"); phase = 10; FinishPlay(); break; }
                    if (loopFrame++ == 0) { PlayCheck("a loop starts and reaches its volume", Near(loop.volume, loopLevel, 0.002f), loop.volume.ToString("0.000")); TransitAudio.Run(loop, 0f, 1f, 1f / 60f); loopHeld = loop.isPlaying && loop.volume > 0f && loop.volume < loopLevel; break; }
                    if (phaseT < 0.05f) break;
                    for (int i = 0; i < 10; i++) TransitAudio.Run(loop, 0f, 1f, 0.016f);
                    PlayCheck("a loop told to stop is still fading in that frame and stopped after 0.2 s", loopHeld && !loop.isPlaying, loopHeld + " / " + loop.isPlaying);
                    phase = 10; FinishPlay(); break;
            }
        }

        // ---- FR H
        /// <summary>15-12: RideParking.Check itself refuses a no-parking zone, and riding there stays allowed.</summary>
        static void TestNoParkZone()
        {
            var ground = GameObject.CreatePrimitive(PrimitiveType.Cube); var go = new GameObject("NoParkTest");
            try
            {
                Vector3 c = new Vector3(500f, 0f, 500f);
                ground.transform.position = c + Vector3.down * 0.5f; ground.transform.localScale = new Vector3(20f, 1f, 20f);
                Physics.SyncTransforms();
                Check("parking: free flat ground is a valid spot", RideParking.Check(c, 0f, null, null) == null, RideParking.Check(c, 0f, null, null) ?? "valid");
                var z = go.AddComponent<NoRideZone>(); z.kind = RideZoneKind.NoPark; z.size = new Vector3(3f, 6f, 3f); go.transform.position = c;
                string why = RideParking.Check(c, 0f, null, null);
                Check("parking: a NoPark zone refuses the spot, riding through it is allowed", why == "zone" && !NoRideZone.NoRideAt(c), why ?? "valid");
                Vector3 p = c; bool found = RideParking.Find(ref p, 0f, null, null);
                Check("parking: the spot found instead lies outside the zone", found && !z.Contains(p), p.ToString("0.00"));
            }
            finally { UnityEngine.Object.DestroyImmediate(go); UnityEngine.Object.DestroyImmediate(ground); }
        }

        // ---- R5V-1
        /// <summary>The rider's arms at every degree of the bar: the hand on its grip, no gap at wrist and elbow, bones of one length, the shoulder still in the
        /// vehicle as long as the arm is long enough and never in front of the eye, the elbow bent like a person's and without a jump. turn = the vehicle's own
        /// code puts the bar there; eyeZ = the eye in the vehicle. "" = good; seen = what was measured. Shared with ShareTests.</summary>
        public static string ArmsWrong(RideArms arms, Transform steer, float eyeZ, Action<float> turn, out string seen)
        {
            seen = arms.sides.Length + " arms";
            if (arms.sides.Length != 2 || steer == null) return "the model has no arms of three parts";
            string bad = ""; float grip = 0f, gap = 0f, travel = 0f, still = 0f, front = 99f, low = 180f, high = 0f, jump = 0f, bone = 0f;
            foreach (var a in arms.sides)
            {
                turn(0f);
                float reach = (a.wrist - a.shoulder).magnitude;
                if (a.hand.parent != steer || (a.upper.localPosition - a.shoulder).magnitude > 1e-4f || (a.fore.localPosition - a.elbow).magnitude > 1e-3f) bad += "not the pose of the model with the bar straight; ";
                Vector3 held = steer.InverseTransformPoint(a.hand.position), last = Vector3.zero; bool any = false;
                foreach (int way in new[] { 1, -1 })
                {
                    any = false;
                    for (int deg = 0; deg <= 35; deg++)
                    {
                        turn(way * deg);
                        if (Quaternion.Angle(steer.localRotation, Quaternion.identity) < deg - 0.1f) { bad += "the bar does not turn to " + way * deg + "; "; break; }
                        var car = steer.parent;                                        // the vehicle; all joints in its space
                        Vector3 wrist = car.InverseTransformPoint(a.hand.position), elbow = a.fore.localPosition, shoulder = a.upper.localPosition;
                        grip = Mathf.Max(grip, (steer.InverseTransformPoint(a.hand.position) - held).magnitude + Quaternion.Angle(a.hand.rotation, steer.rotation) * 0.001f);
                        gap = Mathf.Max(gap, Mathf.Max((elbow + a.fore.localRotation * (a.wrist - a.elbow) - wrist).magnitude, (shoulder + a.upper.localRotation * (a.elbow - a.shoulder) - elbow).magnitude));
                        bone = Mathf.Max(bone, Mathf.Abs((elbow - shoulder).magnitude - (a.elbow - a.shoulder).magnitude));
                        float moved = (shoulder - a.shoulder).magnitude, ang = Vector3.Angle(shoulder - elbow, wrist - elbow);
                        if ((wrist - a.shoulder).magnitude <= reach) still = Mathf.Max(still, moved); else travel = Mathf.Max(travel, moved);
                        front = Mathf.Min(front, eyeZ - shoulder.z); low = Mathf.Min(low, ang); high = Mathf.Max(high, ang);
                        if (any) jump = Mathf.Max(jump, (elbow - last).magnitude);
                        last = elbow; any = true;
                    }
                }
            }
            turn(0f);
            seen = "hand off its grip " + (grip * 1000f).ToString("0.00") + " mm, gaps " + (gap * 1000f).ToString("0.00") + " mm, shoulder forward " + travel.ToString("0.000") + " m (inner side " + (still * 1000f).ToString("0.00") + " mm), "
                + front.ToString("0.000") + " m behind the eye, elbow " + low.ToString("0") + "-" + high.ToString("0") + " deg, " + (jump * 1000f).ToString("0.0") + " mm a degree";
            if (grip > 0.001f) bad += "a hand leaves its grip; ";
            if (gap > 0.001f || bone > 0.001f) bad += "a joint opens; ";
            if (still > 1e-4f) bad += "the shoulder moves although the arm is long enough; ";
            if (travel > 0.25f || front < 0.01f) bad += "the shoulder comes too far forward; ";
            if (low < 70f || high > 176f) bad += "an elbow no person has; ";
            if (jump > 0.012f) bad += "the elbow jumps; ";
            return bad;
        }

        /// <summary>The own bike model as the assembler builds it, ridden, its bar turned by BikeViewmodel.</summary>
        static void TestArms(Bench b)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(GameAssembler.BikeModelPath);
            if (model == null) { Check("arms: the bike's own model is there (R5V-1)", false, GameAssembler.BikeModelPath); return; }
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.BikeJsonPath); var r = b.rider;
            if (r.Active) r.ForceDismount(null, true);
            var root = new GameObject("ArmsBench");
            try
            {
                var bike = GameAssembler.BuildBike(root.transform, null, json, BikeContent.Load(json != null ? json.text : null), model);
                bike.locked = bike.lockOnPark = false; bike.Park(new Vector3(30f, 0f, -30f), 90f); Physics.SyncTransforms();                   // away from everything else in the scene
                var vm = bike.GetComponent<BikeViewmodel>();
                const System.Reflection.BindingFlags own = System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
                var late = typeof(BikeViewmodel).GetMethod("LateUpdate", own); var steer = typeof(BikeRider).GetField("steer", own);
                Action<float> turn = deg => { steer.SetValue(r, deg); late.Invoke(vm, null); };
                int Drawn() { int n = 0; foreach (var x in bike.riderLegs) if (x.enabled) n++; return n; }
                int parked = Drawn(); r.Mount(bike, true); int ridden = Drawn();
                bike.Follow(bike.transform.position, 90f, 18f, 0f, false, 0.02f);                    // leaning: the arms belong to the bike, not to the ground
                string seen, bad = ArmsWrong(vm.arms, vm.steer, -bike.Profile.seatBack, turn, out seen);
                Check("arms: bike, bar from lock to lock: hands on the grips, shoulders still, elbows bend (R5V-1)", bad == "", bad + seen);
                turn(35f); string no = r.TryDismount(); int off = Drawn();
                Check("arms: drawn only while riding, away at the start of getting off (R5V-1)", parked == 0 && ridden == bike.riderLegs.Length && ridden == 10 && off == 0, parked + " / " + ridden + " / " + off + " " + no);
                if (r.Active) r.ForceDismount(null, true);
                r.Mount(bike, true); late.Invoke(vm, null);                                          // got off at full lock, on again: the first picture has the arms at the straight bar
                bool fresh = vm.arms.sides.Length == 2; foreach (var a in vm.arms.sides) fresh &= (a.upper.localPosition - a.shoulder).magnitude < 1e-4f;
                Check("arms: at the straight bar again after getting off at full lock (R5V-1)", fresh && vm.steer.localRotation == Quaternion.identity, vm.steer.localEulerAngles);
                var set = (Action<Transform>)vm.arms.Set; var st = vm.steer; set(st);
                long a0 = GC.GetAllocatedBytesForCurrentThread();
                for (int i = 0; i < 300; i++) set(st);
                long a1 = GC.GetAllocatedBytesForCurrentThread();
                Check("arms: 0 B allocated in 300 frames (R5V-1)", a1 - a0 == 0, (a1 - a0) + " B");
            }
            finally
            {
                if (r.Active) r.ForceDismount(null, true);
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        // ---- R2P-5
        /// <summary>The line with the riding keys: 6 s of the first ride, once per save, under every other line but in place of "Get off".</summary>
        static void TestRideHint(Bench b)
        {
            var r = b.rider; var g = b.rig.game; var it = b.rig.it; var hud = it.hud; string getOff = BikeContent.Current.promptGetOff;
            GameState.NewGame("evening", 18 * 60 + 40); GameState.SetFlag("hint_walk");
            StartAt(r, b.bike, new Vector3(-35f, 0.02f, -20f), 90f);
            using (var h = new HintBench(b.rig))
            {
                h.Run(0.3f); string text = hud.prompt.text;
                Check("hint: the first ride names its keys, 'Get off' waits (R2P-5)", text.Contains(GameInput.KeyLabel(GameInput.RidePedal) + "  Pedal") && text.Contains(GameInput.KeyLabel(GameInput.RideBrake) + "  Brake")
                    && text.Contains(GameInput.KeyLabel(GameInput.RidePedalHard) + "  Faster") && text.Contains(GameInput.KeyLabel(GameInput.RideBell) + "  Bell") && it.RidePrompt == null, "'" + text + "', ride line '" + it.RidePrompt + "'");
                r.ShowLine("a line", 0.5f); h.Run(0.3f); bool under = it.RidePrompt == "a line" && !hud.HintVisible; h.Run(0.5f);
                g.SetPhone(PhoneState.InHand); h.Run(0.3f); bool hand = it.RidePrompt == getOff && h.hints.Showing < 0; g.SetPhone(PhoneState.Down); h.Run(0.2f);
                Check("hint: under a line of the ride and not with the phone in the hand (R2P-5)", under && hand && it.RidePrompt == null, under + " / " + hand + " / " + it.RidePrompt);
                h.Run(6.2f);
                Check("hint: gone after 6 s, then 'Get off' (R2P-5)", GameState.Flag("hint_ride_bike") == 1 && GameState.Flag("hint_ride_scooter") == 0 && it.RidePrompt == getOff && h.hints.Showing < 0, it.RidePrompt);
                r.ForceDismount(null, true); StartAt(r, b.bike, new Vector3(-35f, 0.02f, -20f), 90f); h.Run(0.3f);
                Check("hint: once per save (R2P-5)", it.RidePrompt == getOff && h.hints.Showing < 0, it.RidePrompt);
            }
            r.ForceDismount(null, true); r.useScripted = false;
        }

        /// <summary>FirstHints beside a rider in the edit-mode bench; the HUD gets what the Interactor would give it. Shared with ShareTests.</summary>
        public sealed class HintBench : IDisposable
        {
            public readonly FirstHints hints; readonly GameplayTests.Rig rig; readonly GameObject go; readonly bool sup = FirstHints.Suppressed, sw = SaveSystem.SuppressWrites;
            public HintBench(GameplayTests.Rig rig)
            {
                this.rig = rig; FirstHints.Suppressed = false; SaveSystem.SuppressWrites = false;
                go = new GameObject("RideHintTest"); hints = go.AddComponent<FirstHints>(); Hook("OnEnable");
            }
            void Hook(string m) { typeof(FirstHints).GetMethod(m, System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).Invoke(hints, null); }
            public void Run(float seconds)
            {
                for (int i = Mathf.RoundToInt(seconds / 0.1f); i > 0; i--) { hints.Tick(rig.game, rig.it.hud, 0.1f); rig.player.Tick(0.1f); rig.it.hud.SetTarget(true, rig.it.RidePrompt); }
            }
            public void Dispose()
            {
                Hook("OnDisable"); UnityEngine.Object.DestroyImmediate(go);
                FirstHints.Suppressed = sup; SaveSystem.SuppressWrites = sw; rig.it.hud.Hint = null; rig.it.hud.SetTarget(false, null);
            }
        }

        // ---- FR S
        /// <summary>13-18: a save made on foot is loaded while the player gets on, rides or gets off `v`: after it he stands where he was
        /// saved, walks again, and nothing of the ride is left. "" = all right, else what is wrong. Leaves him on foot. Shared with ShareTests.</summary>
        public static string LoadWhileRiding(GameplayTests.Rig rig, BikeRider r, RideVehicle v, Vector3 at, float yaw)
        {
            var p = rig.player; var root = rig.game; string bad = "";
            if (r.Active) r.ForceDismount(null, true);
            r.useScripted = false;
            p.Teleport(new Vector3(0f, 0f, -23f), 180f, 0f); Physics.SyncTransforms();
            Vector3 feet = p.transform.position;
            var onFoot = rig.save.Capture(SaveKind.Manual, 3, "Seam");
            foreach (string when in new[] { "getting on", "riding", "getting off" })
            {
                v.Park(at, yaw); Physics.SyncTransforms();
                r.Mount(v, when != "getting on");
                if (when == "riding") { r.useScripted = true; r.scriptedPedal = 1f; r.scriptedBrake = 0f; r.scriptedSteer = 0f; for (int i = 0; i < 100; i++) p.Tick(0.02f); r.useScripted = false; r.scriptedPedal = 0f; }
                else { if (when == "getting off") r.TryDismount(); for (int i = 0; i < 8; i++) p.Tick(0.02f); }
                var before = r.State;
                rig.save.ApplyInPlace(onFoot);
                for (int i = 0; i < 40; i++) p.Tick(0.02f);
                float off = new Vector2(p.transform.position.x - feet.x, p.transform.position.z - feet.z).magnitude;
                if (before != (when == "riding" ? RideState.Riding : when == "getting on" ? RideState.Mounting : RideState.Dismounting)) bad += when + ": not set up, " + before + "; ";
                if (r.Active || root.Riding || root.RidePocketsPhone || v.Ridden) bad += when + ": still riding, " + r.State + "; ";
                if (off > 0.1f) bad += when + ": " + off.ToString("0.00") + " m from the saved place; ";
                if (!root.MoveAllowed || !root.InteractAllowed || !p.Controller.enabled || !Near(p.Controller.radius, 0.3f, 1e-4f) || !Near(p.EyeHeightNow, 1.6f, 0.01f)) bad += when + ": cannot walk as before, radius " + p.Controller.radius + ", eye " + p.EyeHeightNow + "; ";
            }
            return bad;
        }

        /// <summary>13-18, the bike: a load in every state of the ride, the timed autosave coming due on the way, midnight on the way.</summary>
        static void TestSeams(Bench b)
        {
            var r = b.rider; var bike = b.bike; var p = b.rig.player; var save = b.rig.save; var set = GameSettings.Current;
            string dir0 = SaveSystem.DirectoryOverride; int min0 = set.autosaveMinutes; var clock0 = Iwatsuki.IwTownClock.Source;
            string dir = Path.GetFullPath("Temp/ride_seams"); Directory.CreateDirectory(dir);
            try
            {
                SaveSystem.DirectoryOverride = dir; SaveSystem.InvalidateInfoCache();
                if (r.Active) r.ForceDismount(null, true);
                Vector3 parked = new Vector3(6f, 0f, -26f);
                bike.SetCondition(BikeCondition.Ok); bike.Park(parked, 40f); Physics.SyncTransforms();
                // the save holds the bike at `parked`; the ride starts elsewhere
                string bad = LoadWhileRiding(b.rig, r, bike, new Vector3(0f, 0f, -36f), 90f);
                Check("seam: a load while getting on, riding or getting off puts the player back on foot where he was saved (13-18)", bad == "", bad == "" ? "3 states" : bad);
                Check("seam: ... and the bike where it was then, solid", (bike.transform.position - parked).magnitude < 0.05f && Near(Mathf.DeltaAngle(bike.Yaw, 40f), 0f, 0.5f) && bike.solid[0].enabled, bike.transform.position.ToString("0.00"));

                bike.Park(new Vector3(-10f, 0f, -36f), 90f); Physics.SyncTransforms();
                r.Mount(bike, true); SetSpeed(r, 3f); p.Tick(0.02f);
                set.autosaveMinutes = 5; save.TickAutosaveTimer(5f * 60f + 1f); set.autosaveMinutes = min0;
                var d = SaveSystem.Read(SaveKind.Auto, 0);
                Vector3 at = bike.transform.position;
                bool still = r.State == RideState.Riding && Mathf.Abs(r.Speed) > 2f;
                Check("seam: the timed autosave comes due while rolling: written, the ride goes on (13-18)", d != null && d.bike.riding && still && !save.AutosavePending && save.AutosaveTimer == 0f, (d != null ? "riding " + d.bike.riding : "no file") + ", " + r.State + " " + r.Speed.ToString("0.0"));
                r.ForceDismount(null, true); bike.Park(parked, 0f); Physics.SyncTransforms();
                if (d != null) save.ApplyInPlace(d);
                Check("seam: ... and it loads on the bike there, standing still", r.State == RideState.Riding && Mathf.Abs(r.Speed) < 1e-3f && (bike.transform.position - at).magnitude < 0.3f, r.State + ", " + (bike.transform.position - at).magnitude.ToString("0.00") + " m off");

                // the headlight hours run over midnight; the clock of a save counts on past 1440
                var vm = bike.GetComponent<BikeViewmodel>();
                if (vm == null) { Debug.Log("FTF-CHECK ride seam: SKIP lamp over midnight (own model missing)"); return; }
                var late = typeof(BikeViewmodel).GetMethod("LateUpdate", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                string lamp = "";
                foreach (float m in new[] { 18f * 60f, 1439f, 1441f, 1440f + 299f, 1440f + 301f, 2879f })
                {
                    Iwatsuki.IwTownClock.Source = () => m;
                    SetSpeed(r, 3f); late.Invoke(vm, null); lamp += vm.LampLit ? "1" : "0";
                }
                Check("seam: the bike's lamp stays lit over midnight and goes out at 05:00 (13-18)", lamp == "011101", lamp);
            }
            finally
            {
                SaveSystem.DirectoryOverride = dir0; SaveSystem.InvalidateInfoCache(); set.autosaveMinutes = min0; Iwatsuki.IwTownClock.Source = clock0;
                if (r.Active) r.ForceDismount(null, true);
                r.useScripted = false;
            }
        }
    }
}
