// FtfAudioStep0.cs  -  Step 0 of S§11.1 in the batch-mode Editor (the gate for every Phase B measurement; risks R1, R2, R5, R8):
// applies the S§9.1 sample rate, builds/validates the mixer, opens an empty scene with one AudioListener, enters play mode, runs
// FtfAudioCalibration under FtfAudioRenderCapture and writes Captures/audio/step0/step0_editor[_tap].wav + .csv + .txt (report).
// The WAV is judged outside Unity: python3 Tools/audio_check.py step0 Captures/audio/step0/step0_editor_tap.wav
// Batch: Tools/unity/run_method.sh FtfAudio.EditorTools.FtfAudioStep0.RunBatch -ftfAudioTap   (exit 0 = a WAV was written)
// Without -ftfAudioTap it tries AudioRenderer, which gives no samples in the cloud container (exit 2; DECISIONS A2).
// The same calibration runs in the built Linux player: Tools/unity/audio_render.sh step0 <wav>.
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Audio;
using UnityEngine.SceneManagement;

namespace FtfAudio.EditorTools
{
    [InitializeOnLoad]
    public static class FtfAudioStep0
    {
        const string Key = "FtfAudioStep0.pending";
        const string KeyStart = "FtfAudioStep0.realStart";
        const string KeyTap = "FtfAudioStep0.tap";
        public const string OutDir = "Captures/audio/step0";
        const double TimeoutSec = 1200;        // real seconds; software rendering is slow but 55 s of audio must not take 20 min

        static FtfAudioStep0()
        {
            if (SessionState.GetBool(Key, false)) EditorApplication.update += Tick;
        }

        public static void RunBatch()
        {
            try
            {
                FtfAudioSetup.Apply();
                FtfAudioMixerBuilder.Build(false);
                int mixFails = FtfAudioMixerBuilder.Validate();
                Debug.Log("FTF-STEP0 mixer validation fails: " + mixFails);
                EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                var l = new GameObject("AudioListener"); l.AddComponent<AudioListener>();
                SessionState.SetBool(Key, true);
                SessionState.SetBool(KeyTap, Array.IndexOf(Environment.GetCommandLineArgs(), "-ftfAudioTap") >= 0);
                SessionState.SetFloat(KeyStart, (float)EditorApplication.timeSinceStartup);
                EditorApplication.update -= Tick; EditorApplication.update += Tick;
                Debug.Log("FTF-STEP0 entering play mode (outputSampleRate before play " + AudioSettings.outputSampleRate + ")");
                EditorApplication.EnterPlaymode();
            }
            catch (Exception e) { Debug.LogError("FTF-STEP0 exception: " + e); EditorApplication.Exit(1); }
        }

        static FtfAudioCalibration cal;
        static FtfAudioRenderCapture capRef;
        static bool started;

        static void Tick()
        {
            if (!SessionState.GetBool(Key, false)) { EditorApplication.update -= Tick; return; }
            double elapsed = EditorApplication.timeSinceStartup - SessionState.GetFloat(KeyStart, 0f);
            if (elapsed > TimeoutSec) { Finish("timeout after " + elapsed.ToString("0") + " s", 3); return; }
            if (!EditorApplication.isPlaying) return;
            if (!started)
            {
                started = true;
                var go = new GameObject("FtfAudioStep0");
                go.SetActive(false);
                var cap = go.AddComponent<FtfAudioRenderCapture>();
                bool tapMode = Array.IndexOf(Environment.GetCommandLineArgs(), "-ftfAudioTap") >= 0 || SessionState.GetBool(KeyTap, false);
                cap.mode = tapMode ? FtfAudioCaptureMode.ListenerTap : FtfAudioCaptureMode.AudioRenderer;
                cap.outputPath = Path.Combine(OutDir, tapMode ? "step0_editor_tap.wav" : "step0_editor.wav");
                capRef = cap;
                cal = go.AddComponent<FtfAudioCalibration>();
                cal.capture = cap;
                cal.mixer = AssetDatabase.LoadAssetAtPath<AudioMixer>(FtfAudioMixerBuilder.MixerPath);
                go.SetActive(true);
                Debug.Log("FTF-STEP0 calibration started in play mode; outputSampleRate " + AudioSettings.outputSampleRate);
                return;
            }
            if (cal != null && cal.Done) { Finish(cal.Report + "\ncapture mode " + capRef.mode, 0); return; }
            // R1: AudioRenderer delivers nothing in this process -> stop early with the reason (fallback: Linux player, S§11.1 / R2)
            if (capRef != null && capRef.mode == FtfAudioCaptureMode.AudioRenderer && capRef.Updates >= 300 && (capRef.FramesRendered == 0 || capRef.RenderFailures >= capRef.Updates - 1))
            {
                capRef.Finish();
                Finish("AudioRenderer delivered 0 samples in " + capRef.Updates + " frames (outputSampleRate " + AudioSettings.outputSampleRate +
                       ", driverCaps " + AudioSettings.driverCapabilities + ", config " + AudioSettings.GetConfiguration().sampleRate + "/" + AudioSettings.GetConfiguration().speakerMode + ")", 2);
            }
        }

        static void Finish(string report, int code)
        {
            SessionState.SetBool(Key, false);
            EditorApplication.update -= Tick;
            try
            {
                Directory.CreateDirectory(OutDir);
                File.WriteAllText(Path.ChangeExtension(capRef != null ? capRef.outputPath : Path.Combine(OutDir, "step0_editor.wav"), ".txt"), "Step 0 (S§11.1) batch Editor, " + DateTime.UtcNow.ToString("u") + "\n" + report);
            }
            catch (Exception e) { Debug.LogError("FTF-STEP0 report write failed: " + e.Message); }
            foreach (var line in (report ?? "").Split('\n')) if (line.Trim().Length > 0) Debug.Log("FTF-STEP0 " + line.TrimEnd());
            Debug.Log("FTF-RESULT " + (code == 0 ? "PASS (WAV written; judge it with Tools/audio_check.py step0)" : "FAIL"));
            EditorApplication.Exit(code);
        }
    }
}
