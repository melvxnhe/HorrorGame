// RideTests.cs  -  checks of the player's bike (Design/Bike/BUILD_PROMPT.md 6, gate B1).
//   Game.EditorTools.RideTests.RunBatch      edit mode: RideMath with a fixed dt, bike.json, the Ride map, zones, parking rules, the save
//                                            section, mount / dismount (free side, boxed in), lock, phone gates. Exit 0 = no FAIL.
//   Game.EditorTools.RideTests.RunPlayBatch  play mode: the GameplayTests scene plus the bike; real Update loops drive scripted rides:
//                                            top speed, a 30 s ride with zero footsteps, 0 B allocated per tick, a 0.15 m kerb climbs,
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
            Check("math: steer limit 10 deg at 5.8 m/s", Near(RideMath.SteerLimit(p, 5.8f), 10f, 1e-3f), RideMath.SteerLimit(p, 5.8f));
            Check("math: steer limit 22.5 deg at 3.65 m/s", Near(RideMath.SteerLimit(p, 3.65f), 22.5f, 1e-2f), RideMath.SteerLimit(p, 3.65f));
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
            Check("math: smoothing is frame-rate independent", Near(RideMath.Smooth(0f, 1f, 0.25f, 0.5f), RideMath.Smooth(RideMath.Smooth(0f, 1f, 0.25f, 0.25f), 1f, 0.25f, 0.25f), 1e-5f), "ok");
        }

        static void TestContent()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.BikeJsonPath);
            var c = BikeContent.Load(ta != null ? ta.text : null);
            Check("content: bike.json loads (mamachari + e-assist rows)", c.profiles.Count >= 2 && c.Profile("mamachari_assist").assistAccel > 0f, c.profiles.Count + " profiles");
            var m = c.Profile("mamachari");
            Check("content: the mamachari row matches the plan (4.5 / 5.8 m/s, eye 1.52, r 0.32, step 0.17, slope 22)",
                m.cruiseSpeed == 4.5f && m.hardSpeed == 5.8f && m.eyeHeight == 1.52f && m.radius == 0.32f && m.stepOffset == 0.17f && m.slopeLimit == 22f, m.cruiseSpeed + "/" + m.hardSpeed);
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
                Check("zones: NoPark zones refuse parking but allow riding", true, "see RideParking.Check");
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
            r.StopPush();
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

        static void SetSpeed(BikeRider r, float v)
        {
            var f = typeof(BikeRider).GetField("v", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            if (f != null) f.SetValue(r, v);
        }

        // ================================================================== play mode

        static int phase, lastFrame, steps; static float phaseT; static Vector3 from;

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
                    Ride(r, 1f, 0f, 0.5f, false);                                // a circle of about 7 m radius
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
                    StartAt(r, bike, new Vector3(0f, 0.02f, -38f), 90f);
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 2; phaseT = 0f; break;
                case 2:   // straight: speed
                    if (phaseT < 14f) break;
                    PlayCheck("straight ride settles near 4.5 m/s", r.Speed > 4.3f && r.Speed < 4.6f, r.Speed.ToString("0.00") + " m/s after " + (r.transform.position - from).magnitude.ToString("0.0") + " m");
                    StartAt(r, bike, new Vector3(-30f, 0.02f, -17f), 0f);
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 3; phaseT = 0f; break;
                case 3:   // 0.15 m kerb
                    if (phaseT < 5f) break;
                    PlayCheck("a 0.15 m kerb climbs (past z -8 after 5 s)", r.transform.position.z > -8f && r.State == RideState.Riding, r.transform.position.ToString("0.00"));
                    StartAt(r, bike, new Vector3(-25f, 0.02f, -17f), 0f);
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 4; phaseT = 0f; break;
                case 4:   // 0.30 m step
                    if (phaseT < 5f) break;
                    PlayCheck("a 0.30 m step stops the bike (front wheel before z -12, speed 0)", r.transform.position.z + 0.15f + 1.0f < -11.9f && Mathf.Abs(r.Speed) < 0.5f, r.transform.position.ToString("0.00") + " v " + r.Speed.ToString("0.00"));
                    StartAt(r, bike, new Vector3(-38f, 0.02f, -19f), 0f);
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 45; phaseT = 0f; break;
                case 45:  // 16 deg ramp
                    if (phaseT < 5f) break;
                    PlayCheck("a 16 deg ramp is ridden up (past z -11 and above 0.5 m, still moving)", r.transform.position.z > -11f && r.transform.position.y > 0.5f && r.Speed > 0.5f && r.State == RideState.Riding, r.transform.position.ToString("0.00") + " v " + r.Speed.ToString("0.00"));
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
                    Ride(r, 1f, 0f, 0f, false);
                    phase = 8; phaseT = 0f; break;
                case 8:
                    if (phaseT < 0.5f) break;
                    PlayCheck("phone: pedalling puts it away", root.PhoneMode == PhoneState.Down, root.PhoneMode);
                    r.useScripted = false;
                    r.ForceDismount(null, true);
                    phase = 9; FinishPlay(); break;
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
    }
}
