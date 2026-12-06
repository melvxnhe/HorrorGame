// LookLabAudioCapture.cs  -  demo only. Audio renders in the BUILT player (S§11.1), under Xvfb (Tools/unity/audio_render.sh).
// AudioRenderer delivers no samples in this container, so the default capture is the real-time tap on the AudioListener
// (FtfAudioCaptureMode.ListenerTap, S§14 R3 b; DECISIONS A2). Arguments:
//   -ftfAudioRender <scenario>   scenario name: step0 (S§11.1 Step 0 calibration) or <e|n>-<kind> (S§11.2, AM1): e-walk, n-walk, e-quiet, n-quiet,
//                                e-step, n-step, n-open, e-loop, n-loop, e-cars, e-roll, e-rig, e-rigs, n-rigs. e = LookLab_Evening, n = LookLab_Night (loaded by this script).
//                                e-rigs / n-rigs: the A-LIST play-mode test (S§11.3): every rig of the switcher in turn with fades, then back to Walking.
//                                Timeline zero (S§11.1): 5 s after scene load (evening), 95 s (night); n-open starts at scene load. Cars off except e-cars.
//   -ftfAudioOut <file.wav>      output WAV (the event log is written next to it as .csv, the report as .txt)
//   -ftfAudioTimeout <seconds>   real-time limit (default 1800)
//   -ftfAudioMode tap|renderer   capture mode (default tap: AudioRenderer gives no samples in this container, DECISIONS A-rows)
//   -ftfAudioStem <leaf>         stem render: every AudioSource whose mixer group is not that leaf (Beds, Underscore, Positional, Props) is muted every frame
//                                (pooled and spawned sources included; S§11.1 review B-03). e-roll defaults to the Props stem (only the test tone).
//   -ftfAudioKeepCameras         keep the cameras rendering (default: every Camera is disabled, so software-rendered frames keep the
//                                real-time 50 fps the tap needs; the picture is not judged in audio renders)
// Exit code: 0 = render written, 2 = bad arguments, 3 = timeout, 4 = AudioRenderer delivered no samples, 5 = render guards failed
// (|frames written - DSP elapsed| > 0.05 s, mean frame time outside 0.0195-0.0210 s, or more than 1 % of frames over 30 ms; AM0 condition 6),
// 6 = A-LIST failed (S§11.3, every AM1 scenario audits it every frame: exactly one enabled AudioListener, its parent never changes).
using System;
using System.Collections;
using System.Diagnostics;
using System.Text;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

namespace LookLab
{
    public class LookLabAudioCapture : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            if (!LookLabArgs.Has(args, "-ftfAudioRender")) return;
            if (Application.isEditor) { Debug.LogWarning("FTF-AUDIO -ftfAudioRender is ignored in the Editor"); return; }
            LookLabOverlayState.captureMode = true;
            var go = new GameObject("LookLabAudioCapture");
            DontDestroyOnLoad(go);
            go.AddComponent<LookLabAudioCapture>();
        }

        string scenario, outPath;
        float timeout = 1800f;
        readonly Stopwatch clock = Stopwatch.StartNew();
        FtfAudioRenderCapture cap;
        bool finished;

        void Fail(string msg, int code)
        {
            Debug.LogError("FTF-AUDIO FAIL " + msg);
            Quit(code);
        }

        void Quit(int code)
        {
            if (finished) return;
            finished = true;
            if (cap != null && cap.IsRunning) cap.Finish();
            Debug.Log("FTF-AUDIO exit " + code);
            Application.Quit(code);
        }

        void Start()
        {
            var a = Environment.GetCommandLineArgs();
            scenario = LookLabArgs.Value(a, "-ftfAudioRender");
            outPath = LookLabArgs.Value(a, "-ftfAudioOut");
            float t; if (float.TryParse(LookLabArgs.Value(a, "-ftfAudioTimeout"), NumberStyles.Float, CultureInfo.InvariantCulture, out t) && t > 10) timeout = t;
            if (string.IsNullOrEmpty(scenario) || scenario.StartsWith("-")) { Fail("missing scenario after -ftfAudioRender", 2); return; }
            if (string.IsNullOrEmpty(outPath) || outPath.StartsWith("-")) { Fail("missing -ftfAudioOut <file.wav>", 2); return; }
            Debug.Log("FTF-AUDIO scenario " + scenario + " -> " + outPath + "; outputSampleRate " + AudioSettings.outputSampleRate + " driverCaps " + AudioSettings.driverCapabilities);
            switch (scenario)
            {
                case "step0": StartCoroutine(Step0()); break;
                default:
                    if (!ParseScenario(scenario)) { Fail("unknown scenario '" + scenario + "'", 2); break; }
                    stem = LookLabArgs.Value(a, "-ftfAudioStem");
                    if (string.IsNullOrEmpty(stem) || stem.StartsWith("-")) stem = kind == "roll" ? "Props" : null;
                    StartCoroutine(RunScenario());
                    break;
            }
        }

        FtfAudioRenderCapture NewCapture(GameObject host)
        {
            var c = host.AddComponent<FtfAudioRenderCapture>();
            c.startOnEnable = false;
            c.outputPath = outPath;
            var a = Environment.GetCommandLineArgs();
            c.mode = LookLabArgs.Value(a, "-ftfAudioMode") == "renderer" ? FtfAudioCaptureMode.AudioRenderer : FtfAudioCaptureMode.ListenerTap;
            if (!LookLabArgs.Has(a, "-ftfAudioKeepCameras"))
                foreach (var cam in FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None)) cam.enabled = false;
            Debug.Log("FTF-AUDIO capture mode " + c.mode);
            return c;
        }

        IEnumerator Step0()
        {
            for (int i = 0; i < 10; i++) yield return null;         // scene settled
            var host = new GameObject("FtfAudioStep0"); host.SetActive(false);
            cap = NewCapture(host);
            var cal = host.AddComponent<FtfAudioCalibration>();
            cal.capture = cap;
            var root = FindFirstObjectByType<FtfAudioRoot>();
            cal.mixer = root != null ? root.mixer : null;
            Debug.Log("FTF-AUDIO step0 mixer " + (cal.mixer != null ? cal.mixer.name : "none (no FtfAudioRoot in the scene)"));
            host.SetActive(true);
            cap.Begin();
            while (!cal.Done)
            {
                if (cap.mode == FtfAudioCaptureMode.AudioRenderer && cap.Updates >= 300 && cap.FramesRendered == 0) { WriteReport("AudioRenderer delivered 0 samples in " + cap.Updates + " frames"); Fail("no samples (R1)", 4); yield break; }
                yield return null;
            }
            string why; bool ok = cap.GuardsPass(out why);
            WriteReport(cal.Report + "\n" + cap.GuardReport());
            if (!ok) { Fail("render guards: " + why, 5); yield break; }
            Quit(0);
        }

        // ------------------------------------------------------------------ AM1 scenarios (S§11.2)

        bool night; string kind, stem;
        FtfAmbienceController ctl; FtfRigSwitcher switcher; LookLabViewer viewer; LookLabAudioKeys keys; FtfListenerFollower follower;
        Transform poses; string sceneName;
        bool camsDirty, keepCameras;
        readonly StringBuilder rep = new StringBuilder();
        float lead; double t0;

        static readonly string[] Kinds = { "walk", "quiet", "step", "open", "loop", "cars", "roll", "rig", "rigs" };

        bool ParseScenario(string sc)
        {
            if (sc.Length < 3 || sc[1] != '-' || (sc[0] != 'e' && sc[0] != 'n')) return false;
            night = sc[0] == 'n'; kind = sc.Substring(2);
            if (System.Array.IndexOf(Kinds, kind) < 0) return false;
            if (night && (kind == "cars" || kind == "roll" || kind == "rig")) return false;       // S§11.2: AR-CARS, AR-ROLL, AR-RIG are evening renders
            if (!night && kind == "open") return false;                                           // AR-N-open only
            return true;
        }

        void Note(string line) { rep.AppendLine(line); Debug.Log("FTF-AUDIO " + line); }

        IEnumerator WaitClock(double t) { while (cap != null && cap.IsRunning && cap.Clock < t) yield return null; }

        /// <summary>Stems and camera upkeep, every frame (S§11.1 review B-03: pooled and spawned sources included).</summary>
        void LateUpdate()
        {
            AuditListeners();
            // Stems are muted from the first frame a stem is chosen, not only while the capture runs: the tap's first DSP block already
            // holds audio mixed before Begin() (n-open: the drone started at scene load leaked into the Beds stem for 0.5 s).
            if (!string.IsNullOrEmpty(stem))
                foreach (var s in FindObjectsByType<AudioSource>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    s.mute = s.outputAudioMixerGroup == null || s.outputAudioMixerGroup.name != stem;
            if (cap == null || !cap.IsRunning) return;
            if (camsDirty && !keepCameras)
            {
                camsDirty = false;
                foreach (var cam in FindObjectsByType<Camera>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) cam.enabled = false;
            }
        }

        // ---- A-LIST (S§11.3, S§10.1, S§10.2): exactly one enabled AudioListener at all times, its parent never changes. Audited every
        // frame from the moment the scenario scene is set up (follower found) to the end; a breach fails the render with exit code 6.
        int listMin = int.MaxValue, listMax, listFrames, listParentChanges; Transform listParent, listObj; bool listArmed;
        void AuditListeners()
        {
            if (!listArmed) return;
            int n = 0; AudioListener one = null;
            foreach (var l in FindObjectsByType<AudioListener>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                if (l.isActiveAndEnabled) { n++; one = l; }
            listFrames++; listMin = Mathf.Min(listMin, n); listMax = Mathf.Max(listMax, n);
            if (n == 1)
            {
                if (listObj == null) { listObj = one.transform; listParent = listObj.parent; }
                else if (one.transform != listObj || one.transform.parent != listParent) { listParentChanges++; listObj = one.transform; listParent = listObj.parent; }
            }
        }
        bool ListPass(out string line)
        {
            bool ok = listFrames > 0 && listMin == 1 && listMax == 1 && listParentChanges == 0;
            line = "FTF-CHECK A-LIST enabled AudioListeners min " + (listFrames > 0 ? listMin : 0) + " max " + listMax + " over " + listFrames + " frames, listener object or parent changes " +
                   listParentChanges + " (parent " + (listParent != null ? listParent.name : "none") + "): " + (ok ? "PASS" : "FAIL");
            return ok;
        }

        Transform Pose(string name) { return poses != null ? poses.Find(name) : null; }

        /// <summary>Puts the walking viewer on a capture pose (feet = pose minus eye height, yaw and pitch of the pose), standing.</summary>
        void StandAt(string poseName)
        {
            var p = Pose(poseName); if (p == null || viewer == null) { Note("WARN pose " + poseName + " missing: viewer stays where it is"); return; }
            viewer.SetMode(LookLabViewer.ViewMode.Walk);
            viewer.TeleportTo(p.position - Vector3.up * viewer.eyeHeight, p.eulerAngles.y);
            float pitch = p.eulerAngles.x; if (pitch > 180f) pitch -= 360f;
            if (viewer.head != null) viewer.head.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            Note("standing at pose " + poseName + " " + p.position.ToString("F2"));
        }

        void Stand() { if (viewer != null) viewer.SetScriptedInput(Vector2.zero, false, viewer.transform.eulerAngles.y); }

        IEnumerator RunScenario()
        {
            for (int i = 0; i < 3; i++) yield return null;
            sceneName = night ? "LookLab_Night" : "LookLab_Evening";
            keepCameras = LookLabArgs.Has(Environment.GetCommandLineArgs(), "-ftfAudioKeepCameras");
            if (SceneManager.GetActiveScene().name != sceneName)
            {
                SceneManager.LoadScene(sceneName);
                for (int i = 0; i < 3; i++) yield return null;
            }
            ctl = FindFirstObjectByType<FtfAmbienceController>(); switcher = FindFirstObjectByType<FtfRigSwitcher>();
            viewer = FindFirstObjectByType<LookLabViewer>(); keys = FindFirstObjectByType<LookLabAudioKeys>(); follower = FindFirstObjectByType<FtfListenerFollower>();
            var pg = GameObject.Find("CapturePoses"); poses = pg != null ? pg.transform : null;
            if (ctl == null || switcher == null || viewer == null || keys == null || follower == null) { Fail("scene " + sceneName + " lacks the audio step (run LookLabAssembler.AssembleAllBatch and rebuild)", 2); yield break; }
            listArmed = true;
            lead = kind == "open" ? 0f : (night && kind != "rigs" ? 95f : 5f);                // rigs: listener test only, no level judged
            Note("scenario " + scenario + ": scene " + sceneName + ", stem " + (stem ?? "all") + ", lead " + lead + " s, profile " + ctl.profile.name);
            if (kind != "cars") ctl.SetCarsEnabled(false);                                  // S§11.1 "cars off" in every render except AR-CARS
            Stand();

            // preparation before the clock starts
            if (kind == "quiet") switcher.SwitchImmediate(3);                                // Bed rig: the quiet zone
            if (kind == "step") StandAt("WalkHallway");
            if (kind == "walk" || kind == "cars") StandAt("WalkLiving");                     // S§11.2: AR-*-walk and AR-CARS stand at the WalkLiving start pose
            camsDirty = true; yield return null;

            var host = new GameObject("FtfAudioScenario"); host.SetActive(false);
            cap = NewCapture(host);
            host.SetActive(true);
            while (Time.timeSinceLevelLoad < lead) { if (camsDirty) { camsDirty = false; foreach (var cam in FindObjectsByType<Camera>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) if (!keepCameras) cam.enabled = false; } yield return null; }
            if (kind == "loop" && ctl.BedSource != null && ctl.BedSource.clip != null)
            {
                var c = ctl.BedSource.clip;
                ctl.BedSource.timeSamples = Mathf.Max(0, c.samples - 20 * c.frequency);       // 20 s before the loop end (S§11.2 AR-LOOP)
                Note("bed timeSamples set to " + ctl.BedSource.timeSamples + " of " + c.samples + " (20 s before the loop end)");
                for (int i = 0; i < 10; i++) yield return null;
            }
            if (kind == "cars") ctl.RestartCars();
            camsDirty = true;
            cap.Begin();
            if (cap.LastError != null) { Fail("capture: " + cap.LastError, 2); yield break; }
            t0 = cap.Clock;
            FtfAudioEventLog.Mark("scenario", scenario + " start; scene time " + Time.timeSinceLevelLoad.ToString("0.00", CultureInfo.InvariantCulture) + " s");
            Note("capture started at scene time " + Time.timeSinceLevelLoad.ToString("0.00", CultureInfo.InvariantCulture) + " s");

            float total = 0f;
            switch (kind)
            {
                case "walk": total = 80f; yield return Walk(); break;
                case "quiet": total = 60f; yield return WaitClock(total); break;
                case "step": total = 60f; yield return Step(); break;
                case "open": total = 100f; yield return WaitClock(total); break;
                case "loop": total = 40f; yield return WaitClock(total); break;
                case "cars": total = 120f; yield return WaitClock(total); break;
                case "roll": total = 12f; yield return Roll(); break;
                case "rig": total = 40f; yield return Rig(); break;
                case "rigs": yield return Rigs(); total = (float)(cap.Clock - t0); break;
            }
            FtfAudioEventLog.Mark("scenario", scenario + " end");
            Note("scenario ended at clock " + cap.Clock.ToString("0.000", CultureInfo.InvariantCulture) + " s (planned " + total + " s)");
            Note("ambience: zone " + ctl.ZoneName + ", bed " + ctl.BedDb.ToString("0.0", CultureInfo.InvariantCulture) + " dB, forced " + ctl.Forced + ", cars active " + ctl.CarsActive +
                 ", alarm " + ctl.Alarm + ", listener rig " + follower.RigName + ", teleports " + follower.TeleportCount);
            cap.Finish();
            string listLine; bool listOk = ListPass(out listLine); Note(listLine);
            string why; bool ok = cap.GuardsPass(out why);
            WriteReport(rep.ToString() + cap.GuardReport() + "\n");
            if (!ok) { Fail("render guards: " + why, 5); yield break; }
            if (!listOk) { Fail("A-LIST: " + listLine, 6); yield break; }
            Quit(0);
        }

        // ---- walk: 10 s standing, 60 s along the loud-zone WalkRouteNN frames as waypoints at 1.5 m/s (ping-pong), 10 s standing (S§11.2)
        List<Vector3> LoudRoute()
        {
            var l = new List<Vector3>();
            if (poses == null) return l;
            var names = new List<string>();
            foreach (Transform t in poses) if (t.name.StartsWith("WalkRoute", StringComparison.Ordinal)) names.Add(t.name);
            names.Sort(StringComparer.Ordinal);
            foreach (var n in names)
            {
                var p = poses.Find(n).position;
                if (p.x >= 12.2f) break;                                                  // first frame inside the bedroom ends the loud-zone run
                l.Add(p);
            }
            return l;
        }

        IEnumerator Walk()
        {
            var route = LoudRoute();
            Note("walk route: " + route.Count + " waypoints (WalkRoute frames with x < 12.2)");
            if (route.Count < 2) { Note("WARN no walk route in the scene: standing the whole time"); yield return WaitClock(80); yield break; }
            yield return WaitClock(10);
            FtfAudioEventLog.Mark("walk", "start");
            int idx = 1, dir = 1; float yaw = viewer.transform.eulerAngles.y, stuck = 0f; Vector3 lastPos = viewer.transform.position;
            while (cap.Clock < 70)
            {
                Vector3 pos = viewer.transform.position; Vector3 to = route[idx] - pos; to.y = 0f;
                if (to.magnitude < 0.2f || stuck > 3f)
                {
                    stuck = 0f; idx += dir;
                    if (idx >= route.Count) { dir = -1; idx = route.Count - 2; }
                    else if (idx < 0) { dir = 1; idx = 1; }
                    to = route[idx] - pos; to.y = 0f;
                }
                float want = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
                yaw = Mathf.MoveTowardsAngle(yaw, want, 240f * Time.deltaTime);
                float diff = Mathf.Abs(Mathf.DeltaAngle(yaw, want));
                viewer.SetScriptedInput(new Vector2(0f, diff < 35f ? 1f : 0f), false, yaw);   // turn on the spot until roughly facing the waypoint
                stuck = (viewer.transform.position - lastPos).sqrMagnitude < 1e-6f && diff < 35f ? stuck + Time.deltaTime : 0f; lastPos = viewer.transform.position;
                yield return null;
            }
            viewer.SetScriptedInput(Vector2.zero, false, yaw);
            FtfAudioEventLog.Mark("walk", "end");
            yield return WaitClock(80);
        }

        // ---- step: standing in the hall, key 7 at t = 20 s and 40 s, 60 s (S§11.2 AR-x-step)
        IEnumerator Step()
        {
            yield return WaitClock(20); keys.PressForceLevel();
            yield return WaitClock(40); keys.PressForceLevel();
            yield return WaitClock(60);
        }

        // ---- roll: 1 kHz sine, -20 dBFS, mono, on a Prop3D source at 1, 2, 4, 8 m from the static listener, 3 s each (S§11.2 AR-ROLL, A-ROLL)
        IEnumerator Roll()
        {
            var clip = FtfAudioCalibration.MakeSine("ftf_roll_sine", AudioSettings.outputSampleRate, 1, 1f, 1000f, -20f);      // 1000 whole cycles per second: loops without a seam
            var go = new GameObject("RollTone"); go.transform.SetParent(transform, false);
            var s = go.AddComponent<AudioSource>();
            if (ctl.propPreset != null) ctl.propPreset.Apply(s); else { s.spatialBlend = 1f; s.rolloffMode = AudioRolloffMode.Logarithmic; s.minDistance = 1f; s.maxDistance = 500f; s.dopplerLevel = 0f; s.priority = 128; }
            s.clip = clip; s.loop = true; s.volume = 1f;
            var root = FtfAudioRoot.Current; if (root != null) s.outputAudioMixerGroup = root.Group("Props");
            Vector3 lp = follower.transform.position;
            float[] dist = { 1f, 2f, 4f, 8f };
            yield return WaitClock(0.5);
            for (int i = 0; i < dist.Length; i++)
            {
                s.Stop(); go.transform.position = lp + Vector3.forward * dist[i]; s.Play();
                FtfAudioEventLog.Log("roll", clip.name, -20f, 1f, go.transform.position, "Props", "", "tone at " + dist[i].ToString("0", CultureInfo.InvariantCulture) + " m");
                yield return WaitClock(0.5 + 3.0 * (i + 1));
            }
            s.Stop();
            yield return WaitClock(12);
        }

        // ---- rig: Walking -> Sofa -> Desk -> Bed through FtfRigSwitcher (1 / 0.5 / 1 s fades), 10 s each (S§11.2 AR-RIG)
        IEnumerator Rig()
        {
            switcher.RigChanged += (a, b) => camsDirty = true;
            for (int i = 1; i <= 3; i++)
            {
                yield return WaitClock(10.0 * i);
                bool ok = switcher.SwitchTo(i);
                double req = cap.Clock;
                FtfAudioEventLog.Mark("rigswitch", "to " + switcher.rigs[i].rigName + " " + (ok ? "started" : "REFUSED"));
                // AM0 condition / DECISIONS A5: a switch is 1 s out + 0.5 s hold + 1 s in = 2.5 s on the WAV clock
                while (ok && switcher.IsSwitching) yield return null;
                FtfAudioEventLog.Mark("rigswitch", "done after " + (cap.Clock - req).ToString("0.000", CultureInfo.InvariantCulture) + " s");
            }
            yield return WaitClock(40);
        }

        // ---- rigs (A-LIST play-mode test, S§11.3): every rig of the switcher in turn (1 / 0.5 / 1 s fades), 1 s on each, then back to rig 0
        IEnumerator Rigs()
        {
            switcher.RigChanged += (a, b) => camsDirty = true;
            yield return WaitClock(t0 + 2.0);
            int n = switcher.rigs.Count;
            Note("rigs: " + n + " in the switcher");
            for (int k = 1; k <= n; k++)
            {
                int i = k % n;                                                             // ..., then rig 0 (Walking) again
                bool ok = switcher.SwitchTo(i);
                FtfAudioEventLog.Mark("rigswitch", "to " + (switcher.rigs[i] != null ? switcher.rigs[i].rigName : "null") + " " + (ok ? "started" : "REFUSED"));
                if (!ok) Note("WARN switch to rig " + i + " refused");
                while (ok && switcher.IsSwitching) yield return null;
                yield return WaitClock(cap.Clock + 1.0);
            }
        }

        void WriteReport(string report)
        {
            try { File.WriteAllText(Path.ChangeExtension(outPath, ".txt"), "Scenario " + scenario + ", Linux player, " + DateTime.UtcNow.ToString("u") + "\n" + report); }
            catch (Exception e) { Debug.LogError("FTF-AUDIO report write failed: " + e.Message); }
            foreach (var line in (report ?? "").Split('\n')) if (line.Trim().Length > 0) Debug.Log("FTF-AUDIO " + line.TrimEnd());
        }

        void Update()
        {
            if (!finished && clock.Elapsed.TotalSeconds > timeout) Fail("timeout after " + timeout + " s", 3);
        }
    }
}
