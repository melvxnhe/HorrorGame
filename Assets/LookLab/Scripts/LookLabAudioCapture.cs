// LookLabAudioCapture.cs  -  demo only. Audio renders in the BUILT player (S§11.1), under Xvfb (Tools/unity/audio_render.sh).
// AudioRenderer delivers no samples in this container, so the default capture is the real-time tap on the AudioListener
// (FtfAudioCaptureMode.ListenerTap, S§14 R3 b; DECISIONS A2). Arguments:
//   -ftfAudioRender <scenario>   scenario name (step0 = the S§11.1 Step 0 calibration; more scenarios arrive with AM1-AM3)
//   -ftfAudioOut <file.wav>      output WAV (the event log is written next to it as .csv, the report as .txt)
//   -ftfAudioTimeout <seconds>   real-time limit (default 1800)
//   -ftfAudioMode tap|renderer   capture mode (default tap: AudioRenderer gives no samples in this container, DECISIONS A-rows)
//   -ftfAudioKeepCameras         keep the cameras rendering (default: every Camera is disabled, so software-rendered frames keep the
//                                real-time 50 fps the tap needs; the picture is not judged in audio renders)
// Exit code: 0 = render written, 2 = bad arguments, 3 = timeout, 4 = AudioRenderer delivered no samples.
using System;
using System.Collections;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using UnityEngine;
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
                default: Fail("unknown scenario '" + scenario + "'", 2); break;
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
            WriteReport(cal.Report);
            Quit(0);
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
