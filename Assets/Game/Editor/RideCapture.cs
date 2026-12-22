// RideCapture.cs  -  pictures from the saddle, taken while riding (finding FR 04-17): the bike and the rental scooter in the day, evening and
// night town, on a lane with a street lamp ahead. The parked vehicles have their own sets (Tools/world/bike/bike_shots.json,
// Tools/world/share/port_shots.json). One play-mode run: get on at once, 2 s of pedal, then four pictures per vehicle and scene:
//   ahead        rolling, the view along the road: is the road readable, the lamp's light on it
//   bar          still rolling, the view down at the handlebar: hands on the grips, display, levers
//   lock_right, lock_left   at walking pace with the bar at full lock: hands and forearms still on it, nothing cuts through
// Each is rendered into a texture through the walking rig's own look (Post Processing, FtfRecipeLook), after 24 warm-up frames on a fixed clock,
// with a sidecar for Tools/look_check.py ((b) and (d) skipped as in every street set). HUD lines are overlay UI and not in the picture.
//   Game.EditorTools.RideCapture.RunPlayBatch   [-rideOut <dir> = Captures/ride]  [-rideTimes day,evening,night]  [-rideRes 1920x1080]
// BAD (exit 1) = black, not riding, no headlight in the evening or at night, a bar that is not at its lock. Whether it looks right is for a
// person: hands, clipping, the road at night.
// Run: Tools/game/ride_shots.sh
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game.EditorTools
{
    [InitializeOnLoad]
    public static class RideCapture
    {
        const string Key = "RideCapture.play", DefaultOut = "Captures/ride";
        const double Limit = 2400.0;                                                  // seconds for everything (software rendering)
        const int WarmupShots = 24, FinalFrame = 1000; const float FinalTime = 1000f / 60f;
        static readonly (string key, float clock)[] Times = { ("day", 10 * 60), ("evening", 18 * 60 + 40), ("night", 22 * 60 + 30) };

        // two straight lanes of the layout: the ride starts so that the lane's lamp is about 10 m ahead in the pictures
        sealed class Ride { public string name; public Vector3 a, b; public float start; }
        static readonly Ride[] Rides =
        {
            new Ride { name = "bike", a = new Vector3(-6f, 0f, 36.42f), b = new Vector3(65.28f, 0f, 102.89f), start = 32f },          // lane_mound, lamp at 45.6 m
            new Ride { name = "scooter", a = new Vector3(-3.72f, 0f, -27.9f), b = new Vector3(72.78f, 0f, -43.09f), start = 16f },    // lane_a, lamp at 31.4 m
        };

        static RideCapture() { if (SessionState.GetBool(Key, false)) { EditorApplication.update -= Driver; EditorApplication.update += Driver; } }

        static string Arg(string name, string def)
        {
            var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, name);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : def;
        }
        static List<(string key, float clock)> Wanted()
        {
            var want = Arg("-rideTimes", "day,evening,night").Split(',');
            return new List<(string key, float clock)>(Array.FindAll(Times, t => Array.IndexOf(want, t.key) >= 0));
        }
        static string F(float v) { return v.ToString("0.00", CultureInfo.InvariantCulture); }

        public static void RunPlayBatch()
        {
            try
            {
                var times = Wanted();
                if (times.Count == 0) { Debug.LogError("FTF-CAPTURE ride: no scene in -rideTimes " + Arg("-rideTimes", "")); EditorApplication.Exit(1); return; }
                EditorSceneManager.OpenScene(MenuController.ScenePath(times[0].key), OpenSceneMode.Single);
                SessionState.SetBool(Key, true);
                SessionState.SetFloat(Key + ".start", (float)EditorApplication.timeSinceStartup);
                EditorApplication.update -= Driver; EditorApplication.update += Driver;
                EditorApplication.EnterPlaymode();
            }
            catch (Exception e) { Debug.LogError("FTF-CAPTURE ride exception: " + e); EditorApplication.Exit(1); }
        }

        // ================================================================== the run, one step per frame
        static readonly Stack<IEnumerator> run = new Stack<IEnumerator>();
        static bool started;
        static int lastFrame = -1, shots, bad;

        static void Driver()
        {
            double age = EditorApplication.timeSinceStartup - SessionState.GetFloat(Key + ".start", (float)EditorApplication.timeSinceStartup);
            if (!EditorApplication.isPlaying) { if (age > 300.0) Finish("play mode did not start within 300 s"); return; }
            if (age > Limit) { Finish("not finished within " + Limit + " s"); return; }
            if (Time.frameCount == lastFrame) return;
            lastFrame = Time.frameCount;
            if (!started) { started = true; SaveSystem.SuppressWrites = true; run.Push(Script()); }
            try
            {
                while (run.Count > 0)
                {
                    if (!run.Peek().MoveNext()) { run.Pop(); continue; }
                    if (run.Peek().Current is IEnumerator inner) { run.Push(inner); continue; }
                    return;                                                           // the next frame
                }
                Finish(null);
            }
            catch (Exception e) { Finish("exception: " + e); }
        }

        static void Finish(string error)
        {
            SessionState.EraseBool(Key);
            EditorApplication.update -= Driver;
            Time.captureFramerate = 0; SaveSystem.SuppressWrites = false;
            if (error != null) { bad++; Debug.LogError("FTF-CAPTURE BAD ride: " + error); }
            int want = Wanted().Count * Rides.Length * 4;
            Debug.Log("FTF-CAPTURE done: " + shots + " of " + want + " captures, " + bad + " bad, out=" + Arg("-rideOut", DefaultOut));
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            EditorApplication.Exit(bad == 0 && shots == want ? 0 : 1);
        }

        static IEnumerator Wait(float seconds) { for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null; }

        static IEnumerator Script()
        {
            bool first = true;
            foreach (var (key, clock) in Wanted())
            {
                double t0 = EditorApplication.timeSinceStartup;
                if (!first) { EditorSceneManager.LoadSceneInPlayMode(MenuController.ScenePath(key), new LoadSceneParameters(LoadSceneMode.Single)); yield return null; }
                first = false;
                while (GameRoot.I == null || GameRoot.I.sceneKey != key || GamePlayerNow == null || PlayerBike.Main == null || ShareSystem.I == null || ShareSystem.I.Model == null)
                {
                    if (EditorApplication.timeSinceStartup - t0 > 300.0) throw new Exception(key + ": the town did not start (game root, player, bike, rental service) within 300 s");
                    yield return null;
                }
                yield return null; yield return null;                                  // every Start of the scene has run
                GameSettings.Current.pauseOnFocusLoss = false;                         // this run only, never stored
                Time.captureFramerate = 30;                                            // the same ride however slow the pictures are
                GameState.NewGame(key, clock);
                var menus = GameRoot.I.Get<MenuController>();
                if (menus != null) menus.ToolEnterPlay(); else GameRoot.I.SetMode(GameMode.Playing);
                IwTrafficSystem.Suppressed = true;                                     // no new cars in front of the lens
                yield return Wait(1.5f);
                foreach (var ride in Rides) yield return Pictures(ride, key);
                Debug.Log("FTF-CAPTURE ride: " + key + " took " + (EditorApplication.timeSinceStartup - t0).ToString("0", CultureInfo.InvariantCulture) + " s");
            }
        }

        static GamePlayer GamePlayerNow { get { return GameRoot.I != null ? GameRoot.I.Get<GamePlayer>() : null; } }

        /// <summary>One vehicle in the open scene: on at once, 2 s of pedal, the four pictures, off.</summary>
        static IEnumerator Pictures(Ride ride, string key)
        {
            var p = GamePlayerNow; var r = p.GetComponent<BikeRider>();
            if (r == null) throw new Exception("no BikeRider on the player");
            RideVehicle v; Func<bool> lit;
            if (ride.name == "bike")
            {
                var bike = PlayerBike.Main; bike.locked = false; v = bike;
                var vm = bike.GetComponent<BikeViewmodel>(); lit = () => vm != null && vm.LampLit;
            }
            else
            {
                var sys = ShareSystem.I; sys.Model.SignUp(true);
                var dock = sys.Model.Docked("port_a", 0); var s = dock != null ? sys.Scooter(dock.id) : null;
                if (s == null) throw new Exception("no scooter in slot 0 of port A");
                var res = sys.Model.Rent(s.vehicleId, GameState.Data.playSeconds, GameState.ClockText());
                if (res != ShareRentResult.Ok) throw new Exception("the scooter cannot be rented: " + res);
                v = s; lit = () => s.roadGlow != null && s.roadGlow.activeSelf;
            }
            Vector3 dir = ride.b - ride.a; dir.y = 0f; dir.Normalize();
            float yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
            Vector3 left = -(Quaternion.Euler(0f, yaw, 0f) * Vector3.right);
            v.Park(RideVehicle.GroundAt(ride.a + dir * ride.start + left), yaw); Physics.SyncTransforms();      // on the left of the lane
            p.Teleport(v.SeatFeet, yaw, 0f);
            r.Mount(v, true);
            yield return null;

            Look(r, 4f);
            Drive(r, 1f, 0f, 0f);
            for (float t = 0f; t < 2f; t += Time.deltaTime) { Look(r, 4f); yield return null; }
            yield return Shoot(ride, key, "ahead", r, v, lit, 4f, r.Speed > 1.5f ? null : "only " + F(r.Speed) + " m/s after 2 s of pedal");
            for (float t = 0f; t < 0.4f; t += Time.deltaTime) { Look(r, BarPitch); yield return null; }
            yield return Shoot(ride, key, "bar", r, v, lit, BarPitch, null);

            // down to a walking pace: only there the bar turns to its full lock (steerMaxLow below steerLowSpeed)
            for (float t = 0f; t < 6f && r.Speed > 1.1f; t += Time.deltaTime) { Drive(r, 0f, 0.6f, 0f); Look(r, LockPitch); yield return null; }
            foreach (float side in new[] { 1f, -1f })
            {
                float lockAt = 0.9f * r.Profile.steerMaxLow;
                for (float t = 0f; t < 1.5f && r.Steer * side < lockAt; t += Time.deltaTime) { Drive(r, r.Speed < 0.9f ? 0.4f : 0f, 0f, side); Look(r, LockPitch); yield return null; }
                yield return Shoot(ride, key, side > 0f ? "lock_right" : "lock_left", r, v, lit, LockPitch, r.Steer * side >= lockAt ? null : "the bar is at " + F(r.Steer) + " of " + F(r.Profile.steerMaxLow * side) + " deg");
            }
            Drive(r, 0f, 0f, 0f); r.useScripted = false;
            if (r.Active) r.ForceDismount(null, true);
            yield return null;
        }

        const float BarPitch = 48f, LockPitch = 40f;                                  // degrees down (the ride allows 70)

        static void Drive(BikeRider r, float pedal, float brake, float steer) { r.useScripted = true; r.scriptedPedal = pedal; r.scriptedBrake = brake; r.scriptedSteer = steer; r.scriptedHard = false; }

        // the view while riding belongs to the rider; a mouse move is counted in frames and settings, so its pitch is set directly
        static readonly FieldInfo pitchField = typeof(BikeRider).GetField("pitch", BindingFlags.Instance | BindingFlags.NonPublic);
        static void Look(BikeRider r, float down)
        {
            if (pitchField == null) throw new Exception("BikeRider.pitch is gone: set the view of the ride another way");
            pitchField.SetValue(r, down);
        }

        // ================================================================== one picture
        static IEnumerator Shoot(Ride ride, string key, string shot, BikeRider r, RideVehicle v, Func<bool> lit, float down, string wrong)
        {
            Look(r, down); yield return null;
            var res = Arg("-rideRes", "1920x1080").Split('x'); int w = int.Parse(res[0], CultureInfo.InvariantCulture), h = int.Parse(res[1], CultureInfo.InvariantCulture);
            var rig = GameRoot.I.walkingRig; var cam = rig != null ? rig.GetComponentInChildren<Camera>() : null; var look = cam != null ? cam.GetComponent<FtfRecipeLook>() : null;
            if (cam == null || look == null) throw new Exception("no camera with the look on the walking rig");
            bool dark = key != "day", lamp = lit();
            if (!r.Riding) wrong = "not riding: " + r.State + (r.PromptLine != null ? ", '" + r.PromptLine + "'" : "");
            else if (lamp != dark) wrong = (wrong != null ? wrong + "; " : "") + (dark ? "the headlight is off" : "the headlight is on by day");

            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear) { name = "RideRT", antiAliasing = 1 };
            rt.Create();
            var target = cam.targetTexture; bool fixedClock = look.useFixedClock;
            cam.targetTexture = rt; cam.aspect = w / (float)h;
            for (int i = WarmupShots; i >= 0; i--) { look.SetFixedClock(FinalFrame - i, FinalTime - i / 60f); cam.Render(); }
            look.useFixedClock = fixedClock;
            var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false, true);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            RenderTexture.active = prev;
            cam.targetTexture = target; cam.ResetAspect();
            rt.Release(); UnityEngine.Object.DestroyImmediate(rt);

            var px = tex.GetPixels32();
            double mean = Luma(px, w, 0, w, 0, h);
            double road = Luma(px, w, (int)(w * 0.35f), (int)(w * 0.65f), (int)(h * 0.36f), (int)(h * 0.46f));    // the road some 6 to 15 m ahead in the level view
            if (mean < 0.05) wrong = (wrong != null ? wrong + "; " : "") + "black";
            string outDir = Path.Combine(Arg("-rideOut", DefaultOut), "Iwatsuki_" + char.ToUpperInvariant(key[0]) + key.Substring(1)); Directory.CreateDirectory(outDir);
            string file = SceneManager.GetActiveScene().name + "_" + key + "_" + look.state + "_ride_" + ride.name + "_" + shot + "_" + w + "x" + h;
            File.WriteAllBytes(Path.Combine(outDir, file + ".png"), tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            string how = F(r.Speed) + " m/s, bar " + F(r.Steer) + " deg, headlight " + (lamp ? "on" : "off") + ", clock " + GameState.ClockText();
            File.WriteAllText(Path.Combine(outDir, file + ".json"), Sidecar(key, w, h, look, cam, ride.name + " " + shot + ", " + how, mean));
            shots++; if (wrong != null) bad++;
            Debug.Log("FTF-CAPTURE " + (wrong == null ? "ok " : "BAD ") + file + " meanLuma=" + mean.ToString("0.00", CultureInfo.InvariantCulture)
                      + (shot == "ahead" ? " roadLuma=" + road.ToString("0.00", CultureInfo.InvariantCulture) : "") + " (" + how + ")" + (wrong != null ? "  <<  " + wrong : ""));
        }

        static double Luma(Color32[] px, int w, int x0, int x1, int y0, int y1)
        {
            double s = 0;
            for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) { var c = px[y * w + x]; s += 0.299 * c.r + 0.587 * c.g + 0.114 * c.b; }
            return s / Math.Max(1, (x1 - x0) * (y1 - y0));
        }

        // Tools/README.md sidecar schema, as IwWorldCapture writes it: (b) and (d) do not apply to a street frame
        static string Sidecar(string key, int w, int h, FtfRecipeLook look, Camera cam, string notes, double mean)
        {
            Vector3 p = cam.transform.position, e = cam.transform.eulerAngles;
            return "{\n" +
                "  \"scene\": \"" + SceneManager.GetActiveScene().name + "\", \"timeOfDay\": \"" + key + "\", \"cameraState\": \"" + look.state + "\",\n" +
                "  \"resolution\": [" + w + ", " + h + "],\n" +
                "  \"gitCommit\": \"" + IwEditorUtil.GitCommit() + "\", \"capturedUtc\": \"" + DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture) + "\",\n" +
                "  \"camera\": {\"pos\": [" + F(p.x) + ", " + F(p.y) + ", " + F(p.z) + "], \"euler\": [" + F(e.x) + ", " + F(e.y) + ", " + F(e.z) + "], \"fov\": " + F(cam.fieldOfView) + "},\n" +
                "  \"skip\": [\"bleed\", \"luma\"],\n" +
                "  \"notes\": \"riding in play mode: " + notes + "; (b) skipped: no sharp flat-surround edge in a street view; fixed clock frame " + FinalFrame + "; measured mean luma "
                + mean.ToString("0.00", CultureInfo.InvariantCulture) + "; RT capture\"\n}\n";
        }
    }
}
