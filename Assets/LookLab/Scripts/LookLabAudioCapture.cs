// LookLabAudioCapture.cs  -  demo only. Audio renders in the BUILT player (S§11.1), under Xvfb (Tools/unity/audio_render.sh).
// AudioRenderer delivers no samples in this container, so the default capture is the real-time tap on the AudioListener
// (FtfAudioCaptureMode.ListenerTap, S§14 R3 b; DECISIONS A2). Arguments:
//   -ftfAudioRender <scenario>   scenario name: step0 (S§11.1 Step 0 calibration) or <e|n>-<kind> (S§11.2, AM1): e-walk, n-walk, e-quiet, n-quiet,
//                                e-step, n-step, n-open, e-loop, n-loop, e-cars, e-roll, e-rig, e-rigs, n-rigs;
//                                AM2: e-feet, n-feet (S§11.2 AR-*-feet, Footsteps stem: 30 s walk on wood, 15 s on the living-room rug, 15 s sprint on wood, seeded),
//                                e-alarm (Bed rig, key R at t = 5 s, 25 s, Props stem). e = LookLab_Evening, n = LookLab_Night (loaded by this script).
//                                AM3d (S§11.2): e|n-k (AR-K: WalkHallway, 40 s of bed, key K, 30 s after), e|n-y (AR-Y), e|n-u (AR-U), n-x (AR-X-N: 40 s, death stack on, 15 s),
//                                e-f4 / e-f5 / e-f6 (WalkLiving, 40 s of bed, the UI sample, 15 s; T1 OFF = the Ep 1 behaviour, A-SILENT-UI), e-f7 (10 s, menu rig, hover + click, 40 s, back), e-f5opt / e-f6opt (T1 on = the package default since DECISIONS A106),
//                                e-rigopt (AR-RIG-opt: T2 duck -12 dB; T1 on, a car on the road for the Doppler guard), e-voice (AR-VOICE: narration, phone, body lines).
//                                AM3e: n-tour (S§11.2 AR-TOUR: night, every key of S§10.3 in sequence, 300 s from scene load with the opening drone, cars not switched off).
//                                AM4: e-unear / n-unear (AR-U from the nearest point the walker can reach to the LocatedEmitter, emitter at 90 degrees right; DECISIONS A83).
//                                Stems of the new renders: Beds, Stings2D (k, y, x), Located3D (u), UI (f4, f6opt), Positional (f7).
//                                e-rigs / n-rigs: the A-LIST play-mode test (S§11.3): every rig of the switcher in turn with fades, then back to Walking.
//                                Timeline zero (S§11.1): 5 s after scene load (evening), 95 s (night); n-open starts at scene load. Cars off except e-cars.
//   -ftfAudioOut <file.wav>      output WAV (the event log is written next to it as .csv, the report as .txt)
//   -ftfAudioTimeout <seconds>   real-time limit (default 1800)
//   -ftfCommit <hash>            the commit of the build, printed in the report header (audio_render.sh passes Builds/Linux/build_commit.txt, AM4)
//   -ftfAudioMode tap|renderer   capture mode (default tap: AudioRenderer gives no samples in this container, DECISIONS A-rows)
//   Options (A106): every scenario sets T1 and T2 explicitly before the clock starts, so a render never depends on the package default:
//                                e-f5 / e-f6 = T1 off, T2 0; e-f5opt / e-f6opt = T1 on (set again at 2 s), T2 0; e-rigopt = T1 on, T2 -12 dB (at 2 s); everything else = T1 on, T2 0 (the defaults).
//   -ftfAudioStem <leaf>         stem render: every AudioSource whose mixer group is not that leaf (Beds, Underscore, Positional, Props) is muted every frame
//                                (pooled and spawned sources included; S§11.1 review B-03). e-roll defaults to the Props stem (only the test tone).
//   -ftfAudioEp1Exact            e-feet / n-feet: render with FtfFootsteps.ep1Exact on (A-JIT ep1Exact check)
//   -ftfNoUiWarm                 (read by LookLabUiShowcase) no off-screen UI warm-up at start: the cold A/B of AM4 (the capture has no warm-ups of its own since AM4)
//   -ftfAudioGlitchDelay <s>     x: FtfStingDirector.glitchDelay for this render (AM4: the death stack without stagger, 0, against A-TP; DECISIONS A62)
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
    // Runs after every other script's LateUpdate (AM2 Lead condition 2): the stem mute pass sees every source that started this frame.
    [DefaultExecutionOrder(32000)]
    public class LookLabAudioCapture : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            if (!LookLabArgs.Has(args, "-ftfAudioRender")) return;
            if (Application.isEditor) { Debug.LogWarning("FTF-AUDIO -ftfAudioRender is ignored in the Editor"); return; }
            LookLabOverlayState.captureMode = true;
            var scn = LookLabArgs.Value(args, "-ftfAudioRender");
            if (scn == "n-open" || scn == "n-tour") FtfAmbienceController.deferAutoStart = true;   // AM1 condition 2: the tap starts before the drone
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
                    if (string.IsNullOrEmpty(stem) || stem.StartsWith("-")) stem = kind == "roll" || kind == "alarm" ? "Props" : null;
                    FtfAudioStem.Only = stem;                                                  // sources that start in another LateUpdate (steps) start muted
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
        FtfAmbienceController ctl; FtfFootsteps feet; FtfRigSwitcher switcher; LookLabViewer viewer; LookLabAudioKeys keys; FtfListenerFollower follower;
        LookLabUiShowcase showcase; LookLabAudioGlue glue; FtfUiAudio uiAudio;
        Transform poses; string sceneName;
        bool camsDirty, keepCameras;
        readonly StringBuilder rep = new StringBuilder();
        float lead; double t0;

        static readonly string[] Kinds = { "walk", "quiet", "step", "open", "loop", "cars", "roll", "rig", "rigs", "feet", "alarm",
                                           "k", "y", "u", "x", "f4", "f5", "f6", "f7", "f5opt", "f6opt", "rigopt", "voice",          // AM3d
                                           "tour",                                                                                // AM3e
                                           "unear" };                                                                             // AM4 (A83)

        bool ParseScenario(string sc)
        {
            if (sc.Length < 3 || sc[1] != '-' || (sc[0] != 'e' && sc[0] != 'n')) return false;
            night = sc[0] == 'n'; kind = sc.Substring(2);
            if (System.Array.IndexOf(Kinds, kind) < 0) return false;
            if (night && (kind == "cars" || kind == "roll" || kind == "rig")) return false;       // S§11.2: AR-CARS, AR-ROLL, AR-RIG are evening renders
            if (night && kind == "alarm") return false;                                          // S§4.2: the alarm clock is off at night
            if (!night && kind == "open") return false;                                           // AR-N-open only
            if (night && (kind == "f4" || kind == "f5" || kind == "f6" || kind == "f7" || kind == "f5opt" || kind == "f6opt" || kind == "rigopt" || kind == "voice")) return false;   // S§11.2: AR-F*, AR-RIG-opt are evening renders
            if (!night && kind == "x") return false;                                              // AR-X-N only
            if (!night && kind == "tour") return false;                                           // AR-TOUR is a night render (S§11.2)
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
            ctl = FindFirstObjectByType<FtfAmbienceController>(); feet = FindFirstObjectByType<FtfFootsteps>(); switcher = FindFirstObjectByType<FtfRigSwitcher>();
            showcase = FindFirstObjectByType<LookLabUiShowcase>(); glue = FindFirstObjectByType<LookLabAudioGlue>(); uiAudio = FtfUiAudio.Current != null ? FtfUiAudio.Current : FindFirstObjectByType<FtfUiAudio>();
            viewer = FindFirstObjectByType<LookLabViewer>(); keys = FindFirstObjectByType<LookLabAudioKeys>(); follower = FindFirstObjectByType<FtfListenerFollower>();
            var pg = GameObject.Find("CapturePoses"); poses = pg != null ? pg.transform : null;
            if (ctl == null || switcher == null || viewer == null || keys == null || follower == null || showcase == null || glue == null || keys.director == null) { Fail("scene " + sceneName + " lacks the audio step (run LookLabAssembler.AssembleAllBatch and rebuild)", 2); yield break; }
            listArmed = true;
            { var le = Environment.GetEnvironmentVariable("FTF_UI_LEAD"); float lb; if (!string.IsNullOrEmpty(le) && float.TryParse(le, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out lb) && uiAudio != null) { uiAudio.scheduleLeadBlocks = lb; Note("FTF_UI_LEAD " + lb); } }   // calibration hook (AM3d)
            Note("UI panels warmed off-screen at start (game path, AM4): " + (showcase.Warmed ? "yes, " + (showcase.WarmSeconds * 1000f).ToString("0", CultureInfo.InvariantCulture) + " ms" : "no (-ftfNoUiWarm)"));
            { var gd = LookLabArgs.Value(Environment.GetCommandLineArgs(), "-ftfAudioGlitchDelay"); float g; if (!string.IsNullOrEmpty(gd) && float.TryParse(gd, NumberStyles.Float, CultureInfo.InvariantCulture, out g)) { keys.director.glitchDelay = g; Note("glitch delay " + g.ToString("0.###", CultureInfo.InvariantCulture) + " s (-ftfAudioGlitchDelay)"); } }   // AM4: death stack stagger retry (A62)
            // rigs: listener test only. feet on the Footsteps stem: the drone and the bed are muted (other leaves), so the 95 s lead is irrelevant there and 5 s is used (AM2);
            // the same scenario without that stem keeps the 95 s of the other night renders.
            bool feetStem = kind == "feet" && stem == "Footsteps";
            // AM3d: an event render on a stem other than the drone's needs no 95 s lead (the drone is on Underscore and muted; the bed has long started at 5 s + 3 s fade-in)
            bool eventStem = (kind == "k" || kind == "y" || kind == "u" || kind == "unear" || kind == "x") && !string.IsNullOrEmpty(stem) && stem != "Underscore";
            lead = kind == "open" || kind == "tour" ? 0f : (night && kind != "rigs" && !feetStem && !eventStem ? 95f : 5f);   // AR-TOUR contains the drone (S§11.2)
            Note("scenario " + scenario + ": scene " + sceneName + ", stem " + (stem ?? "all") + ", lead " + lead + " s, profile " + ctl.profile.name);
            if (kind != "cars" && kind != "tour") ctl.SetCarsEnabled(false);                // S§11.1 "cars off" in every render except AR-CARS and AR-TOUR (the night scene has no spawners, S§4.2)
            Stand();

            // preparation before the clock starts
            if (kind == "quiet" || kind == "alarm") switcher.SwitchImmediate(3);             // Bed rig: the quiet zone (AR-E-alarm: the alarm clock sits in the bedroom)
            if (kind == "feet") PrepareFeet();
            if (kind == "step") StandAt("WalkHallway");
            if (kind == "walk" || kind == "cars") StandAt("WalkLiving");                     // S§11.2: AR-*-walk and AR-CARS stand at the WalkLiving start pose
            if (kind == "k" || kind == "y" || kind == "u") StandAt("WalkHallway");           // S§11.2: AR-K / AR-Y / AR-U stand at the WalkHallway pose
            if (kind == "unear") yield return NearEmitter();                                 // AM4 (A83): AR-U from the nearest point the walker can reach
            if (kind == "x" || kind == "f4" || kind == "f5" || kind == "f6" || kind == "f5opt" || kind == "f6opt" || kind == "voice") StandAt("WalkLiving");   // loud zone standing
            if (kind == "rigopt" || kind == "f7" || kind == "tour") StandAt("WalkLiving");
            // A106: T1 / T2 explicit for every scenario (e-f5 / e-f6 keep the Ep 1 behaviour that A-SILENT-UI measures; the rest follow the new default)
            keys.SetOptionT1(!(kind == "f5" || kind == "f6")); keys.SetOptionT2(0f);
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
            if (kind == "feet" && feet != null) { feet.SetSeed(feetSeed); if (LookLabArgs.Has(Environment.GetCommandLineArgs(), "-ftfAudioEp1Exact")) feet.ep1Exact = true; }
            camsDirty = true;
            cap.Begin();
            if (cap.LastError != null) { Fail("capture: " + cap.LastError, 2); yield break; }
            t0 = cap.Clock;
            if (kind == "open" || kind == "tour")
            {
                // AM1 condition 2: the tap is running, now the ambience starts (drone at t = 0, bed 5.5 s later); both are logged on the tap clock
                ctl.BeginAmbience();
                Note("ambience begun at clock " + (cap.Clock - t0).ToString("0.000", CultureInfo.InvariantCulture) + " s after the capture start (autoStart off; bed starts " + ctl.profile.bedStartDelay.ToString("0.0", CultureInfo.InvariantCulture) + " s later)");
            }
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
                case "feet": total = 66f; yield return Feet(); break;
                case "alarm": total = 25f; yield return Alarm(); break;
                case "k": total = 70f; yield return EventAt(40, () => keys.PressBigSting(), 70); break;
                case "y": total = 70f; yield return EventAt(40, () => keys.PressSoftSting(), 70); break;
                case "u": total = 70f; yield return EventAt(40, () => keys.PressLocated(), 70); break;
                case "unear": total = 70f; yield return EventAt(40, () => keys.PressLocated(), 70); break;
                case "x": total = 55f; yield return EventAt(40, () => LookLabOverlayState.SetDeath(true), 55); break;                 // the same call as the X key
                case "f4": total = 55f; yield return EventAt(40, () => showcase.ShowNotificationSample(), 55); break;                // key F4 (panels warmed by the game path, AM4)
                case "f5": total = 55f; yield return EventAt(40, () => showcase.PlayTitleCard(), 55); break;                         // key F5 (first press)
                case "f6": total = 55f; yield return EventAt(40, () => showcase.ShowTextingWindow(true), 55); break;                 // key F6
                case "f5opt": total = 65f; yield return F5Opt(); break;
                case "f6opt": total = 55f; yield return F6Opt(); break;
                case "f7": total = 60f; yield return F7(); break;
                case "rigopt": total = 50f; yield return RigOpt(); break;
                case "voice": total = 48f; yield return Voice(); break;
                case "tour": total = 300f; yield return Tour(); break;
            }
            FtfAudioEventLog.Mark("scenario", scenario + " end");
            Note("scenario ended at clock " + cap.Clock.ToString("0.000", CultureInfo.InvariantCulture) + " s (planned " + total + " s)");
            if (feet != null) Note("footsteps: " + feet.Steps + " steps, last " + feet.LastSurface + " / " + feet.LastClip + ", seed " + feet.seed + ", ep1Exact " + feet.ep1Exact);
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

        // ---- unear (AM4, DECISIONS A83): the U event heard from the nearest point to the LocatedEmitter that the walker can reach. From the WalkHallway pose the viewer is
        // put on the hall centre line level with the emitter (x of the emitter, z 2.25) and walks straight at it until the wall stops the CharacterController; then it
        // turns to face along the hall (+x, as WalkHallway), so the emitter is at 90 degrees on its right: the most one-sided pan of the 3D source (worst case for A-TP).
        IEnumerator NearEmitter()
        {
            var em = keys.director != null ? keys.director.locatedEmitter : null;
            StandAt("WalkHallway");
            if (em == null) { Note("WARN no LocatedEmitter: unear stands at WalkHallway"); yield break; }
            Vector3 e = em.position, feet = viewer.transform.position;
            float yawTo = e.z < 2.25f ? 180f : 0f;                                             // straight at the emitter across the hall (it sits in the south wall, -z)
            viewer.TeleportTo(new Vector3(e.x, feet.y, 2.25f), yawTo);
            float still = 0f, t = 0f; Vector3 last = viewer.transform.position;
            while (t < 6f && still < 0.5f)
            {
                viewer.SetScriptedInput(new Vector2(0f, 1f), false, yawTo);
                yield return null;
                t += Time.deltaTime;
                still = (viewer.transform.position - last).sqrMagnitude < 1e-8f ? still + Time.deltaTime : 0f; last = viewer.transform.position;
            }
            viewer.SetScriptedInput(Vector2.zero, false, 90f);                                 // face +x along the hall: emitter at 90 degrees right
            for (int i = 0; i < 10; i++) yield return null;
            Vector3 lp = follower.transform.position;
            Note("unear: walked " + t.ToString("0.00", CultureInfo.InvariantCulture) + " s toward the emitter " + e.ToString("F2") + "; stopped at feet " + viewer.transform.position.ToString("F2") +
                 ", listener " + lp.ToString("F2") + ", distance " + Vector3.Distance(lp, e).ToString("0.00", CultureInfo.InvariantCulture) + " m (Located3D min distance " +
                 (keys.director.windowKnock != null && keys.director.windowKnock.preset != null ? keys.director.windowKnock.preset.minDistance.ToString("0.0", CultureInfo.InvariantCulture) : "?") + " m)");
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
            yield return WalkRoute(route, 70);
            yield return WaitClock(80);
        }

        /// <summary>Walks the loud-zone route (ping-pong over the waypoints, 1.5 m/s, turning on the spot) until the capture clock reaches `until`, then stands.</summary>
        IEnumerator WalkRoute(List<Vector3> route, double until)
        {
            FtfAudioEventLog.Mark("walk", "start");
            int idx = 1, dir = 1; float yaw = viewer.transform.eulerAngles.y, stuck = 0f; Vector3 lastPos = viewer.transform.position;
            while (cap.Clock < until)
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

        // ---- feet (S§11.2 AR-*-feet, A-FEET-E/-N, A-INT, A-CARPET, A-SURF, A-REP, A-JIT, A-UNIQ): 2 s standing, then 30 s walk on wood, 15 s walk on the
        // living-room rug, 15 s sprint on wood (clock 2-62 s), 4 s standing. Steps come from the real FtfHeadBob through LookLabViewer.SetScriptedInput.
        // The walker never stops between legs: it steers along a closed loop of waypoints at a limited turn rate (pure pursuit), so the step interval
        // stays constant (A-INT SD). Loops (world metres, feet position): the wood loop is the free strip south of the rug in the living room
        // (x 1.3-3.2, z 0.85-1.55: the desk starts at x 3.68, the plant ends at x 0.83, the rug at z 1.85), the rug loop goes round the coffee table
        // (x 2.8-4.0, z 2.45-3.05) on the rug (x 2.1-4.7, z 1.85-3.65; the sofa front is at z 3.68, its west corner at x 2.43), clearances from the collider bounds of the scene (CharacterController radius 0.3).
        const int feetSeed = 2401;
        const float TurnRate = 200f;                                                       // degrees per second: an arc of radius 0.43 m at 1.5 m/s
        static readonly Vector2[] WoodLoop = { new Vector2(1.3f, 0.85f), new Vector2(3.2f, 0.85f), new Vector2(3.2f, 1.55f), new Vector2(1.3f, 1.55f) };
        static readonly Vector2[] RugLoop = { new Vector2(4.5f, 2.0f), new Vector2(4.5f, 3.2f), new Vector2(2.3f, 3.2f), new Vector2(2.3f, 2.0f) };

        void PrepareFeet()
        {
            if (viewer == null) return;
            viewer.SetMode(LookLabViewer.ViewMode.Walk);
            var a = WoodLoop[0]; var b = WoodLoop[1];
            float yaw = Mathf.Atan2(b.x - a.x, b.y - a.y) * Mathf.Rad2Deg;
            viewer.TeleportTo(new Vector3(a.x, 0f, a.y), yaw);
            if (viewer.head != null) viewer.head.localRotation = Quaternion.identity;
            Stand();
            Note("feet: walker at " + a + " facing " + yaw.ToString("0") + " deg, seed " + feetSeed);
        }

        /// <summary>Walks the loop `loop` until the capture clock reaches `until` s after t0. Starts at waypoint `startIdx`, else at the one that lies ahead of the walker (within 70
        /// degrees of its heading, nearest), else the nearest. A walker that has not moved for 1 s (blocked by furniture) goes on to the next waypoint.</summary>
        IEnumerator Loop(Vector2[] loop, bool sprint, double until, int startIdx = -1, float turnRate = TurnRate)
        {
            Vector3 p0 = viewer.transform.position; float yaw = viewer.transform.eulerAngles.y;
            int idx = startIdx; float best = float.MaxValue;
            for (int pass = 0; pass < 2 && idx < 0; pass++)
                for (int i = 0; i < loop.Length; i++)
                {
                    Vector2 d = loop[i] - new Vector2(p0.x, p0.z);
                    float ang = Mathf.Abs(Mathf.DeltaAngle(yaw, Mathf.Atan2(d.x, d.y) * Mathf.Rad2Deg));
                    if (pass == 0 && ang > 70f) continue;
                    if (d.sqrMagnitude < best) { best = d.sqrMagnitude; idx = i; }
                }
            float still = 0f; Vector3 last = p0; int skipped = 0;
            while (cap.Clock - t0 < until)
            {
                Vector3 pos = viewer.transform.position; Vector2 to = loop[idx] - new Vector2(pos.x, pos.z);
                still = (pos - last).sqrMagnitude < 1e-6f ? still + Time.deltaTime : 0f; last = pos;
                if (to.magnitude < 0.4f || still > 1f) { if (still > 1f) { skipped++; still = 0f; } idx = (idx + 1) % loop.Length; to = loop[idx] - new Vector2(pos.x, pos.z); }
                float want = Mathf.Atan2(to.x, to.y) * Mathf.Rad2Deg;
                yaw = Mathf.MoveTowardsAngle(yaw, want, turnRate * (sprint ? 2f / 1.5f : 1f) * Time.deltaTime);   // same arc radius at both speeds
                viewer.SetScriptedInput(new Vector2(0f, 1f), sprint, yaw);
                yield return null;
            }
            if (skipped > 0) Note("WARN feet loop: the walker was blocked " + skipped + " time(s) and skipped a waypoint");
        }

        IEnumerator Feet()
        {
            yield return WaitClock(2);
            // AM2 Lead condition 7: the same bob state at the walk start in every render, so evening and night first steps come at the same time
            // and the clips pair by index.
            if (feet != null && feet.headBob != null) feet.headBob.ResetBob();
            FtfAudioEventLog.Mark("feet", "wood walk start");
            yield return Loop(WoodLoop, false, 32);                                         // clock 2-32 s: 30 s on wood
            FtfAudioEventLog.Mark("feet", "rug walk start");
            yield return Loop(RugLoop, false, 47, 0, 360f);                                // tight arcs (r 0.24 m): the rug is narrow                                          // 32-47 s: 15 s on the living-room rug
            FtfAudioEventLog.Mark("feet", "wood sprint start");
            yield return Loop(WoodLoop, true, 62);                                          // 47-62 s: 15 s sprint on wood
            viewer.SetScriptedInput(Vector2.zero, false, viewer.transform.eulerAngles.y);
            FtfAudioEventLog.Mark("feet", "standing");
            yield return WaitClock(66);
        }

        // ---- alarm (S§11.2 AM1 condition 3): Bed rig, key R at t = 5 s, 25 s (the 15 s fade ends at t = 20 s), Props stem
        IEnumerator Alarm()
        {
            yield return WaitClock(5); keys.PressAlarm();
            yield return WaitClock(25);
        }

        // ---- AM3d event scenarios (S§11.2): the same public calls the keys make; the clock is the capture clock
        // AM4: the capture's own silent UI warm-ups (A64: WarmUi before F4 / F6-opt, the F7 warm-up cycle) are gone: LookLabUiShowcase.WarmPanels warms every panel
        // off-screen at start in the game path, so the measured press meets the panels as a player would (-ftfNoUiWarm renders the cold case).

        IEnumerator EventAt(double t, Action act, double end)
        {
            yield return WaitClock(t); act();
            yield return WaitClock(end);
        }

        // AR-F5-opt: T1 on (set explicitly at 2 s; the default since A106), the title card at 40 s, hidden at 50 s: the beds fade to -18 dB over 1 s and back (DECISIONS A10)
        IEnumerator F5Opt()
        {
            yield return WaitClock(2); keys.SetOptionT1(true);
            yield return WaitClock(40); showcase.PlayTitleCard();
            yield return WaitClock(50); showcase.HideTitleCard();
            yield return WaitClock(65);
        }

        // AR-F6-opt: T1 on (set explicitly at 2 s), the texting window opens at 40 s: the message sound starts <= 20 ms after the open (DECISIONS A10, A-NOTIF method)
        IEnumerator F6Opt()
        {
            yield return WaitClock(2); keys.SetOptionT1(true);
            yield return WaitClock(40); showcase.ShowTextingWindow(true);
            yield return WaitClock(55);
        }

        // AR-F7: 10 s, F7 (menu rig: 1 s out, 0.5 s hold, swap, 1 s in), menu hover at 20 s and click at 25 s, F7 again at 40 s (back to the living room)
        IEnumerator F7()
        {
            switcher.RigChanged += (a, b) => camsDirty = true;
            // AM4: no warm-up cycle (A64 superseded): the panels are warmed at start by the game path (LookLabUiShowcase.WarmPanels) and the drone source is made in
            // FtfUiAudio.Start, so the first cycle is the checked one (A-MENU against its `rig` swap row)
            yield return WaitClock(20); showcase.ShowMenu(true);
            yield return WaitClock(30); Note("menu entries: " + glue.EntryCount); glue.HoverEntry(0);
            yield return WaitClock(35); glue.ClickEntry(0);
            yield return WaitClock(50); showcase.ShowMenu(false);
            yield return WaitClock(60);
        }

        // AR-RIG-opt (S§6.1, A10 T2, S§10.2 R6): T2 on (key 0, from 0 dB) at 2 s, a car on the road at 8 s (it is still moving at the first swap, 11.5 s), then Walking -> Sofa -> Desk -> Bed
        // with 10 s on each. The Doppler guard of the car is read after each swap: dopplerLevel 0 for two frames, then back.
        IEnumerator RigOpt()
        {
            switcher.RigChanged += (a, b) => camsDirty = true;
            ctl.SetCarsEnabled(true);
            yield return WaitClock(2); keys.PressOptionT2();
            yield return WaitClock(8); keys.PressCar();
            int g0 = 0; var sp = FindFirstObjectByType<FtfVehicleSpawner>(); if (sp != null) g0 = sp.GuardTriggers;
            for (int i = 1; i <= 3; i++)
            {
                yield return WaitClock(10.0 * i);
                bool ok = switcher.SwitchTo(i);
                FtfAudioEventLog.Mark("rigswitch", "to " + switcher.rigs[i].rigName + " " + (ok ? "started" : "REFUSED"));
                while (ok && switcher.IsSwitching) yield return null;
            }
            if (sp != null) Note("Doppler guard: " + (sp.GuardTriggers - g0) + " listener jump(s) handled, " + sp.GuardedSources + " moving source(s) zeroed in total, cars active " + sp.ActiveCars);
            yield return WaitClock(40);
        }

        // AR-VOICE (S§7, A-VOICE): every voice asset once (AM3e: the AM3d version played 4 of the 9 lines, so FtfNarr_02/03, FtfPhone_02, FtfBody_Gasp/Hmm were never
        // measured in a render). Each line starts after the previous one and its subtitle hold (max(3, clip + 0.5) s) are over; subtitles on the start frame.
        IEnumerator Voice()
        {
            yield return WaitClock(5); glue.PlayNarration(0);
            yield return WaitClock(11); glue.PlayNarration(1);
            yield return WaitClock(16); glue.PlayNarration(2);
            yield return WaitClock(21); glue.PlayNarration(3);
            yield return WaitClock(26); glue.PlayPhone(0);
            yield return WaitClock(32); glue.PlayPhone(1);
            yield return WaitClock(38); glue.PlayBody(0);
            yield return WaitClock(41); glue.PlayBody(1);
            yield return WaitClock(44); glue.PlayBody(2);
            yield return WaitClock(48);
        }

        // AR-TOUR (S§11.2, AM3e): night, from scene load (the opening drone at 0 s, the bed at 5.5 s), every key of S§10.3 in sequence through the same calls the keys
        // make, 300 s; the worst case for the true peak and the loudness range (A-TP <= -1 dBTP, A-LRA >= 20 LU). Cars are not switched off (S§11.1); the night scene has
        // no spawners (S§4.2), so R (alarm) and 6 (car) are pressed and do nothing at night, as in the game. Times are capture-clock seconds.
        void TourKey(string what, Action act) { FtfAudioEventLog.Mark("tour", what); Note("tour " + cap.Clock.ToString("0.00", CultureInfo.InvariantCulture) + " s: " + what); act(); }

        IEnumerator TourRig(double t, int index)
        {
            yield return WaitClock(t);
            bool ok = false; TourKey("key " + (index + 1) + " rig " + switcher.rigs[index].rigName, () => ok = switcher.SwitchTo(index));
            if (!ok) Note("WARN rig switch to " + index + " refused");
            while (ok && switcher.IsSwitching) yield return null;
        }

        IEnumerator Tour()
        {
            switcher.RigChanged += (a, b) => camsDirty = true;
            var route = LoudRoute();
            Note("tour walk route: " + route.Count + " waypoints");
            yield return WaitClock(10);
            if (route.Count >= 2)
            {
                bool e8 = false;
                var walk = StartCoroutine(WalkRoute(route, 40));
                while (cap.Clock < 40)
                {
                    if (!e8 && cap.Clock >= 25) { e8 = true; TourKey("key 8 ep1Exact on", () => keys.PressEp1Exact()); }
                    if (e8 && cap.Clock >= 35 && feet != null && feet.ep1Exact) TourKey("key 8 ep1Exact off", () => keys.PressEp1Exact());
                    yield return null;
                }
                yield return walk;
            }
            else Note("WARN no walk route: the tour stands");
            yield return WaitClock(45); TourKey("key 7 force the quiet bed level", () => keys.PressForceLevel());
            yield return WaitClock(60); TourKey("key 7 back to the loud level", () => keys.PressForceLevel());
            yield return WaitClock(65); TourKey("key R alarm (off at night)", () => keys.PressAlarm());
            yield return WaitClock(67); TourKey("key 6 car (no spawner at night)", () => keys.PressCar());
            yield return WaitClock(70); TourKey("key Y soft sting (night low hit)", () => keys.PressSoftSting());
            yield return WaitClock(90); TourKey("key U located event (knock + glass)", () => keys.PressLocated());
            yield return WaitClock(110); TourKey("key K big sting with pre-dip", () => keys.PressBigSting());
            yield return WaitClock(140); TourKey("key X death stack on", () => LookLabOverlayState.SetDeath(true));
            yield return WaitClock(155); TourKey("key X death stack off", () => LookLabOverlayState.SetDeath(false));
            yield return WaitClock(165); TourKey("key F4 notification", () => showcase.ShowNotificationSample());
            yield return WaitClock(175); TourKey("key F5 title card", () => showcase.PlayTitleCard());
            yield return WaitClock(185); TourKey("key F5 title card off", () => showcase.HideTitleCard());
            yield return WaitClock(190); TourKey("key F6 texting window open", () => showcase.ShowTextingWindow(true));
            yield return WaitClock(196); TourKey("key F6 texting window closed", () => showcase.ShowTextingWindow(false));
            yield return WaitClock(200); TourKey("key 9 options T1 off (default on since A106)", () => keys.PressOptionT1());
            yield return WaitClock(203); TourKey("key F6 texting window open (T1 off: no sound)", () => showcase.ShowTextingWindow(true));
            yield return WaitClock(208); TourKey("key F6 texting window closed", () => showcase.ShowTextingWindow(false));
            yield return WaitClock(210); TourKey("key F5 title card (T1 off: no bed fade)", () => showcase.PlayTitleCard());
            yield return WaitClock(218); TourKey("key F5 title card off", () => showcase.HideTitleCard());
            yield return WaitClock(222); TourKey("key 9 options T1 on again", () => keys.PressOptionT1());
            yield return WaitClock(225); TourKey("key 0 option T2 duck -12 dB", () => keys.PressOptionT2());
            yield return TourRig(228, 1); yield return TourRig(238, 2); yield return TourRig(248, 3); yield return TourRig(258, 0);
            yield return WaitClock(266); TourKey("key 0 option T2 duck 0 dB", () => keys.PressOptionT2());
            yield return WaitClock(268); TourKey("key F7 menu", () => showcase.ShowMenu(true));
            yield return WaitClock(272); TourKey("menu hover", () => glue.HoverEntry(0));
            yield return WaitClock(274); TourKey("menu click", () => glue.ClickEntry(0));
            yield return WaitClock(280); TourKey("key F7 menu off", () => showcase.ShowMenu(false));
            yield return WaitClock(285); TourKey("key V mic meter on (mic open)", () => keys.PressMicMeter());
            yield return WaitClock(288); TourKey("key I mic inject -5 dBFS", () => keys.PressMicInject());
            yield return WaitClock(291); TourKey("key I mic inject -5 dBFS", () => keys.PressMicInject());
            yield return WaitClock(294); TourKey("key V mic meter off (mic closed)", () => keys.PressMicMeter());
            var mic = keys.mic;
            Note("tour mic: state " + (mic != null ? mic.State + " " + mic.UnavailableReason + ", loud peaks " + mic.LoudPeaks : "none") + "; sting presses " + keys.director.Presses);
            yield return WaitClock(300);
        }

        void WriteReport(string report)
        {
            string commit = LookLabArgs.Value(Environment.GetCommandLineArgs(), "-ftfCommit");     // AM4: the build's commit (audio_render.sh reads build_commit.txt)
            try { File.WriteAllText(Path.ChangeExtension(outPath, ".txt"), "Scenario " + scenario + ", Linux player, " + DateTime.UtcNow.ToString("u") + ", build commit " + (string.IsNullOrEmpty(commit) ? "unknown" : commit) + "\n" + report); }
            catch (Exception e) { Debug.LogError("FTF-AUDIO report write failed: " + e.Message); }
            foreach (var line in (report ?? "").Split('\n')) if (line.Trim().Length > 0) Debug.Log("FTF-AUDIO " + line.TrimEnd());
        }

        void Update()
        {
            if (!finished && clock.Elapsed.TotalSeconds > timeout) Fail("timeout after " + timeout + " s", 3);
        }
    }
}
