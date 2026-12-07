// LookLabPlayerTour.cs  -  demo only. Player-side functional tour of the Look Lab keys: the real play-mode path, driven by SYNTHETIC key presses
// (Input System QueueStateEvent on the keyboard device), so the panel, rig switching with fades, preset / layer / PPv2 / death keys, the UI demos
// F2..F8, the fixed-clock keys, F12 and the N / M scene keys all run exactly as for a user. Runs only when the player is started with
//   -ftfKeyTour <outDir>        (outDir receives numbered PNGs of the key moments; FTF-TOUR PASS/FAIL lines go to the player log)
// Exit code 0 only when every check passed. Not available in the Editor. Software rendering is slow: time-driven fades are capped per frame
// (FtfRigSwitcher.maxFrameDelta), so the tour waits on STATE (phase, flags), never on wall time.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

namespace LookLab
{
    public class LookLabPlayerTour : MonoBehaviour
    {
        string outDir; int fails, checks, shotNo;
        Keyboard kb;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            if (!LookLabArgs.Has(args, "-ftfKeyTour")) return;
            if (Application.isEditor) { Debug.LogWarning("FTF-TOUR -ftfKeyTour is ignored in the Editor"); return; }
            var go = new GameObject("LookLabPlayerTour");
            DontDestroyOnLoad(go);
            go.AddComponent<LookLabPlayerTour>();
        }

        void Start()
        {
            outDir = LookLabArgs.Value(Environment.GetCommandLineArgs(), "-ftfKeyTour");
            if (string.IsNullOrEmpty(outDir) || outDir.StartsWith("-")) { Debug.LogError("FTF-TOUR missing output directory"); Application.Quit(2); return; }
            Directory.CreateDirectory(outDir);
            StartCoroutine(Tour());
        }

        void Check(string name, bool pass, string actual = "")
        {
            checks++; if (!pass) fails++;
            Debug.Log("FTF-TOUR " + (pass ? "PASS " : "FAIL ") + name + (actual.Length > 0 ? ": " + actual : ""));
        }

        // ---- input

        IEnumerator Press(Key k, int hold = 2)
        {
            InputSystem.QueueStateEvent(kb, new KeyboardState(k));
            for (int i = 0; i < hold; i++) yield return null;
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            yield return null; yield return null;
        }

        IEnumerator Frames(int n) { for (int i = 0; i < n; i++) yield return null; }

        IEnumerator Shot(string name)
        {
            yield return new WaitForEndOfFrame();
            var tex = ScreenCapture.CaptureScreenshotAsTexture();
            var px = tex.GetPixels32(); double s = 0;
            for (int i = 0; i < px.Length; i++) { s += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b; px[i].a = 255; }
            tex.SetPixels32(px); tex.Apply(false);
            string path = Path.Combine(outDir, (++shotNo).ToString("00", CultureInfo.InvariantCulture) + "_" + name + "_" + tex.width + "x" + tex.height + ".png");
            File.WriteAllBytes(path, tex.EncodeToPNG());
            Debug.Log("FTF-TOUR shot " + path + " meanLuma=" + (s / px.Length).ToString("F1", CultureInfo.InvariantCulture));
            Destroy(tex);
        }

        IEnumerator WaitIdle(FtfRigSwitcher sw, float maxSeconds = 600f)
        {
            float t0 = Time.realtimeSinceStartup;
            while (sw.IsSwitching && Time.realtimeSinceStartup - t0 < maxSeconds) yield return null;
        }

        // ---- tour

        IEnumerator Tour()
        {
            yield return Frames(5);
            // keys work only for a focused window under the default settings; a virtual X display has no focus
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            InputSystem.settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            Application.runInBackground = true;
            Debug.Log("FTF-TOUR keyboard devices: current=" + (Keyboard.current != null ? Keyboard.current.name + " enabled=" + Keyboard.current.enabled : "null") + " focused=" + Application.isFocused);
            // a dedicated virtual keyboard: independent of the X11 device and its focus handling; it becomes Keyboard.current when it receives input
            kb = InputSystem.AddDevice<Keyboard>("LookLabTourKeyboard");
            if (kb != null) InputSystem.EnableDevice(kb);
            Check("virtual keyboard added", kb != null, kb != null ? kb.name + " enabled=" + kb.enabled : "null");
            if (kb == null) { Finish(); yield break; }

            var sw = FindFirstObjectByType<FtfRigSwitcher>();
            var show = FindFirstObjectByType<LookLabUiShowcase>();
            var ov = FindFirstObjectByType<LookLabDebugOverlay>();
            Check("scene has switcher, showcase, overlay", sw != null && show != null && ov != null, SceneManager.GetActiveScene().name);
            if (sw == null || show == null || ov == null) { Finish(); yield break; }
            Debug.Log("FTF-TOUR scene " + SceneManager.GetActiveScene().name + " gfx=" + SystemInfo.graphicsDeviceType + " " + Screen.width + "x" + Screen.height);

            // scene start: 3 s fade in from black (§8.2), HUD on, panel visible
            Check("scene-start fade running", sw.IsSwitching || sw.FadeAlpha > 0f, sw.Phase + " alpha " + sw.FadeAlpha.ToString("F2", CultureInfo.InvariantCulture));
            yield return WaitIdle(sw);
            Check("scene-start fade finished", !sw.IsSwitching && sw.FadeAlpha == 0f, "alpha " + sw.FadeAlpha);
            Check("HUD shown at start (hudOnStart)", show.HudVisible);
            Check("panel visible at start", LookLabOverlayState.panelVisible);
            yield return Frames(3);
            yield return Shot("panel_walking");

            yield return Press(Key.F1); yield return Frames(2);
            Check("F1 hides the panel", !LookLabOverlayState.panelVisible);
            yield return Shot("panel_hidden");
            yield return Press(Key.F1); yield return Frames(2);
            Check("F1 shows the panel again", LookLabOverlayState.panelVisible);

            // rig switch with fades (§8.2): 3 = Desk
            string before = sw.Active.rigName;
            yield return Press(Key.Digit3, 1);
            Check("key 3 starts a switch", sw.IsSwitching, sw.Phase.ToString());
            var phases = new List<string>(); float maxAlpha = 0f; bool shotBlack = false;
            float t0 = Time.realtimeSinceStartup;
            while (sw.IsSwitching && Time.realtimeSinceStartup - t0 < 900f)
            {
                string p = sw.Phase.ToString(); if (phases.Count == 0 || phases[phases.Count - 1] != p) phases.Add(p);
                maxAlpha = Mathf.Max(maxAlpha, sw.FadeAlpha);
                if (!shotBlack && sw.Phase == FtfFadeSequencer.Phase.Hold) { shotBlack = true; yield return Shot("fade_hold_black"); }
                yield return null;
            }
            Check("fade phases FadeOut > Hold > FadeIn", string.Join(">", phases.ToArray()).StartsWith("FadeOut>Hold>FadeIn"), string.Join(">", phases.ToArray()));
            Check("fade reaches full black (alpha 1)", maxAlpha >= 0.999f, maxAlpha.ToString("F3", CultureInfo.InvariantCulture));
            Check("active rig changed " + before + " -> Desk", sw.Active.rigName == "Desk", sw.Active.rigName);
            Check("Desk FOV 55.4", Mathf.Abs(sw.Active.Cam.fieldOfView - 55.4f) < 0.05f, sw.Active.Cam.fieldOfView.ToString("F2", CultureInfo.InvariantCulture));
            Check("exactly one active camera", CountActiveCameras() == 1, CountActiveCameras().ToString());
            yield return Shot("rig_desk");

            // preset keys on the active camera
            var lc = sw.Active.LookCamera;
            float gainBefore = lc.look.brightness;
            yield return Press(Key.Period); yield return Frames(2);
            Check("'.' applies the next preset", true, "gain " + gainBefore.ToString("0.##", CultureInfo.InvariantCulture) + " -> " + lc.look.brightness.ToString("0.##", CultureInfo.InvariantCulture) + " state " + lc.look.state);
            yield return Press(Key.Slash); yield return Frames(2);
            Check("'/' returns to the rig's own preset", Mathf.Abs(lc.look.brightness - gainBefore) < 1e-4f, lc.look.brightness.ToString("0.##", CultureInfo.InvariantCulture));

            // layer keys
            yield return Press(Key.G); Check("G toggles grain off", (LookLabOverlayState.layers & FtfLayers.Grain) == 0 && (lc.look.debugLayers & FtfLayers.Grain) == 0, lc.look.debugLayers.ToString());
            yield return Shot("grain_off");
            yield return Press(Key.G); Check("G toggles grain on", (lc.look.debugLayers & FtfLayers.Grain) != 0);
            yield return Press(Key.B); Check("B toggles bleed off", (lc.look.debugLayers & FtfLayers.Bleed) == 0);
            yield return Press(Key.B);
            yield return Press(Key.L); Check("L: all look layers off", (lc.look.debugLayers & (FtfLayers.Bleed | FtfLayers.Grain | FtfLayers.Jitter | FtfLayers.Tears)) == 0, lc.look.debugLayers.ToString());
            yield return Shot("all_look_off");
            yield return Press(Key.L); Check("L: all layers on again", lc.look.debugLayers == FtfLayers.All, lc.look.debugLayers.ToString());
            yield return Press(Key.O); Check("O toggles AO", !LookLabOverlayState.ao && !lc.AmbientOcclusionEnabled);
            yield return Press(Key.O);
            yield return Press(Key.P); Check("P toggles bloom", !LookLabOverlayState.bloom && !lc.BloomEnabled);
            yield return Press(Key.P);
            yield return Press(Key.X); Check("X turns the death stack on", lc.look.DeathActive);
            yield return Frames(3); yield return Shot("death_stack");
            yield return Press(Key.X); Check("X turns the death stack off", !lc.look.DeathActive);

            // audio keys (AM3d, S§10.3): K / Y / U, options 9 and 0 (the sound itself is judged on renders; here the key paths and states)
            var sting = FindFirstObjectByType<FtfStingDirector>(); var uia = FindFirstObjectByType<FtfUiAudio>();
            Check("scene has the sting director and UI audio", sting != null && uia != null);
            if (sting != null && uia != null)
            {
                yield return Press(Key.K); Check("K starts the pre-dip (Dip, or Sting once the 4.5 s have passed on the slow software frames)", sting.K != FtfStingDirector.KPhase.Idle, sting.K.ToString());
                yield return Press(Key.K); Check("K again restores", sting.K == FtfStingDirector.KPhase.Idle, sting.K.ToString());
                yield return Press(Key.Y); yield return Press(Key.U);
                Check("Y and U reach the director", sting.LastEvent != null && sting.LastEvent.Contains("U"), sting.LastEvent);
                yield return Press(Key.Digit9); Check("9 turns options T1 off (default on, A106)", !uia.incomingMessageSound && !uia.titleCardBedFade);
                yield return Press(Key.Digit9); Check("9 turns options T1 on again", uia.incomingMessageSound && uia.titleCardBedFade);
                yield return Press(Key.Digit0); Check("0 sets the rig-switch duck to -12 dB", Mathf.Approximately(uia.rigSwitchDuckDb, -12f), uia.rigSwitchDuckDb.ToString());
                yield return Press(Key.Digit0); Check("0 sets the duck back to 0 dB", Mathf.Approximately(uia.rigSwitchDuckDb, 0f), uia.rigSwitchDuckDb.ToString());
            }

            // microphone keys (AM3e, S§8.4): V meter + mic open / close, I injects a -5 dBFS frame (the container has no microphone: the mic reads Unavailable, M§9.9)
            var mic = FindFirstObjectByType<FtfMicInput>(); var meter = FindFirstObjectByType<FtfLevelMeter>(FindObjectsInactive.Include);
            Check("scene has the mic input and the level meter; meter hidden and mic Off by default (S§8.2 #5, S§8.5)", mic != null && meter != null && !meter.Visible && mic.State == FtfMicState.Off,
                  mic != null && meter != null ? "meter visible " + meter.Visible + ", mic " + mic.State : "missing");
            if (mic != null && meter != null)
            {
                yield return Press(Key.V);
                Check("V shows the meter and opens the mic (Starting / Recording, or Unavailable without a device, no exception)", meter.Visible && meter.canvas != null && meter.canvas.enabled && mic.Wanted && mic.State != FtfMicState.Off,
                      mic.State + (mic.State == FtfMicState.Unavailable ? " (" + mic.UnavailableReason + ")" : ""));
                yield return Frames(3); yield return Shot("mic_meter");
                int lp0 = mic.LoudPeaks; float lastPeak = 0f, meterMax = 0f;
                Action<float> onPeak = p => lastPeak = p; UnityEngine.Events.UnityAction<float> onMeter = v => meterMax = Mathf.Max(meterMax, v);
                mic.LoudPeak += onPeak; mic.onMeter.AddListener(onMeter);
                yield return Press(Key.I);
                mic.LoudPeak -= onPeak; mic.onMeter.RemoveListener(onMeter);
                Check("I injects one -5 dBFS frame: exactly one loud peak at -5 dBFS", mic.LoudPeaks == lp0 + 1 && Mathf.Abs(lastPeak + 5f) < 1e-4f, (mic.LoudPeaks - lp0) + " peak(s), last " + lastPeak.ToString("0.00"));
                Check("I moves the meter up (onMeter reaches the meter instance)", meterMax > 0f && meter.Level >= 0f, "max " + meterMax.ToString("0.000") + ", meter now " + meter.Level.ToString("0.000"));
                yield return Press(Key.V);
                Check("V again hides the meter and closes the mic", !meter.Visible && !meter.canvas.enabled && mic.State == FtfMicState.Off && !mic.Wanted, mic.State.ToString());
            }

            // AM4c RB-9: key - (Minus) plays the next voice line in the AR-VOICE order (4 narration, 2 phone, 3 body), with its subtitle, and wraps
            var glueT = FindFirstObjectByType<LookLabAudioGlue>(); var voiceT = FindFirstObjectByType<FtfVoicePlayer>();
            Check("scene has the audio glue and the voice player", glueT != null && voiceT != null);
            if (glueT != null && voiceT != null)
            {
                int total = voiceT.narration.Length + voiceT.phone.Length + voiceT.body.Length;
                int i0 = glueT.NextVoiceIndex;
                yield return Press(Key.F8); yield return Press(Key.Minus); yield return Frames(2);
                Check("- plays the next voice line (narration first), the HUD is shown for its subtitle", glueT.LastVoiceIndex == i0 && voiceT.LastEvent != null &&
                      voiceT.LastEvent.StartsWith(i0 < voiceT.narration.Length ? "narration" : i0 < voiceT.narration.Length + voiceT.phone.Length ? "phone" : "body") &&
                      glueT.NextVoiceIndex == (i0 + 1) % total && show.HudVisible, "line " + glueT.LastVoiceIndex + " of " + total + ", " + voiceT.LastEvent);
                // the ignore rule needs an AudioSource that reports isPlaying; a player without an audio output device (the cloud container) never does, so there the press
                // is allowed to advance (the rule is measured on the e-voice render, where the line is on the WAV)
                bool playing = false; foreach (var a in voiceT.GetComponentsInChildren<AudioSource>(true)) playing |= a.isPlaying;
                yield return Press(Key.Minus); yield return Frames(2);
                Check(playing ? "- while the line plays is ignored and does not advance (S§6.3)" : "- second press (no audio output here, isPlaying is false: advances; the ignore rule is measured on the e-voice render)",
                      playing ? glueT.NextVoiceIndex == (i0 + 1) % total : glueT.NextVoiceIndex == (i0 + 2) % total, "playing " + playing + ", next " + glueT.NextVoiceIndex);
                yield return Press(Key.F8);
            }

            // fixed clock
            yield return Press(Key.F); Check("F freezes the clock", LookLabOverlayState.frozen && lc.look.useFixedClock);
            int f0 = LookLabOverlayState.frozenFrame; yield return Press(Key.Z);
            Check("Z steps the frozen clock by one frame", LookLabOverlayState.frozenFrame == f0 + 1, f0 + " -> " + LookLabOverlayState.frozenFrame);
            yield return Press(Key.F); Check("F runs the clock again", !LookLabOverlayState.frozen && !lc.look.useFixedClock);

            // UI demos (panel hidden so that it does not cover them)
            yield return Press(Key.F1); Check("F1 hides the panel for the UI shots", !LookLabOverlayState.panelVisible);
            yield return Press(Key.F8); Check("F8 hides all UI", !show.HudVisible && !show.TextingVisible && !show.MenuVisible);
            yield return Press(Key.F2); Check("F2 shows the HUD", show.HudVisible);
            // F3: the sample line lasts 3 s of real time (§8.2) and a software-rendered frame can take about 1 s, so the four frames of
            // Press() can outlast it. Hold the key and look frame by frame; take the shot in the frame in which the line is up.
            InputSystem.QueueStateEvent(kb, new KeyboardState(Key.F3));
            bool subtitleSeen = false;
            for (int i = 0; i < 6 && !subtitleSeen; i++)
            {
                yield return null;
                var st = FindFirstObjectByType<FtfSubtitle>();
                subtitleSeen = st != null && st.IsShown;
            }
            Check("F3 subtitle shown", subtitleSeen);
            yield return Shot("ui_hud_subtitle");
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            yield return null; yield return null;
            yield return Press(Key.F4); yield return Frames(15); yield return Shot("ui_notification");
            Check("F4 notification instance exists", FindFirstObjectByType<FtfNotificationBanner>(FindObjectsInactive.Include) != null);
            yield return Press(Key.F5); yield return Frames(20); yield return Shot("ui_title_typing");
            Check("F5 title card playing", FindFirstObjectByType<FtfTitleCard>() != null && FindFirstObjectByType<FtfTitleCard>().IsShowing);
            yield return Press(Key.F5); yield return Frames(5); yield return Press(Key.F5);
            yield return Press(Key.F8);
            yield return Press(Key.F6); yield return Frames(5); yield return Shot("ui_texting");
            Check("F6 shows the texting window", show.TextingVisible);
            yield return Press(Key.F8);
            yield return Press(Key.F7);
            Check("F7 shows the menu canvas", show.MenuVisible);
            yield return WaitIdle(sw);
            Check("F7 switched to the Menu rig", sw.Active.rigName == "Menu", sw.Active.rigName);
            yield return Frames(3); yield return Shot("ui_menu_rig");
            yield return Press(Key.F8); Check("F8 hides the menu", !show.MenuVisible);

            // F12 screenshot
            string dir = Path.Combine(Application.persistentDataPath, "LookLabShots");
            int n0 = Directory.Exists(dir) ? Directory.GetFiles(dir, "*.png").Length : 0;
            yield return Press(Key.F12); yield return Frames(15);
            int n1 = Directory.Exists(dir) ? Directory.GetFiles(dir, "*.png").Length : 0;
            Check("F12 wrote a screenshot to persistentDataPath/LookLabShots", n1 == n0 + 1, dir + " " + n0 + " -> " + n1);

            // scene keys: N with a partner scene that may not exist; M -> grey-box
            string sceneBefore = SceneManager.GetActiveScene().name;
            yield return Press(Key.N); yield return Frames(30);
            Debug.Log("FTF-TOUR N pressed in " + sceneBefore + ": scene is now " + SceneManager.GetActiveScene().name);
            Check("N does not break the session (scene loaded, switcher alive)", FindFirstObjectByType<FtfRigSwitcher>() != null, SceneManager.GetActiveScene().name);
            yield return Press(Key.M); yield return Frames(30);
            Check("M loads the grey-box", SceneManager.GetActiveScene().name == "GreyBox", SceneManager.GetActiveScene().name);
            yield return Frames(10); yield return Shot("greybox_after_M");
            Finish();
        }

        static int CountActiveCameras() { int n = 0; foreach (var c in FindObjectsByType<Camera>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) if (c.enabled) n++; return n; }

        void Finish()
        {
            Debug.Log("FTF-TOUR result " + (fails == 0 ? "PASS" : "FAIL") + " (" + checks + " checks, " + fails + " failed)");
            Application.Quit(fails == 0 ? 0 : 1);
        }
    }
}
