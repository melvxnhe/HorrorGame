// LookLabDebugOverlay.cs  -  demo only. The Look Lab debug panel (F1) and every debug key of the look (PLAN M5), Input System only (DECISIONS D7).
// Everything is a debug key, no game logic: rig switch (through FtfRigSwitcher with the 1 / 0.5 / 1 s fade, §4.2/§10.4), look-preset
// cycling on the active camera, evening/night scene switch, per-layer look toggles (FtfLayers, L6), PPv2 AO / bloom, the death stack (L9),
// the UI demos (LookLabUiShowcase), 1080p / 1440p / native window, frame-time readout, fixed-clock freeze (L7) and a screenshot key.
// The keys work whether or not the panel is visible. The key list lives in LookLabPure.cs (LookLabKeyMap) and is unit-tested for clashes.
// Drawing: IMGUI (OnGUI), i.e. after every camera and after the look filter, crisp (same reasoning as FtfScreenFade). The panel is hidden
// while a screenshot is taken. State that must survive a scene switch lives in the static LookLabOverlayState.
// Null-safe: a missing switcher, showcase, viewer or volume only disables the keys that need it (message on screen, no exception).
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace LookLab
{
    /// <summary>Survives scene switches (static). The player capture sets captureMode to keep the overlay silent.</summary>
    public static class LookLabOverlayState
    {
        public static bool captureMode;                 // true: no panel, no keys, no scene-start fade
        public static bool initialised;
        public static bool panelVisible = true;
        public static FtfLayers layers = FtfLayers.All;
        public static bool ao = true, bloom = true, death, frozen;
        /// <summary>Raised when the death stack flips (X key or a capture scenario), in the same call that sets `death`: the audio death stack (FtfStingDirector.SetDeath) follows on the same frame (S§6.1).</summary>
        public static event System.Action<bool> DeathChanged;
        /// <summary>Sets the death state and raises DeathChanged. The overlay pushes the state to the camera right after (PushState).</summary>
        public static void SetDeath(bool on) { if (death == on) return; death = on; if (DeathChanged != null) DeathChanged(on); }
        public static int frozenFrame; public static float frozenTime;
        public static int rigIndex = -1;                // rig active before a scene switch (-1 = scene default)
    }

    [DefaultExecutionOrder(50)]
    public class LookLabDebugOverlay : MonoBehaviour
    {
        [Header("Wiring (filled by LookLabAssembler; found at run time when empty)")]
        public FtfRigSwitcher switcher;
        public LookLabUiShowcase showcase;
        public LookLabViewer viewer;
        public LookLabTimeOfDay timeOfDay;
        [Tooltip("Ambience controller of the scene (audio lines of the panel); found at run time when empty.")]
        public FtfAmbienceController ambience;
        [Tooltip("Footsteps of the viewer (the F1 line 'last step'); found at run time when empty.")]
        public FtfFootsteps footsteps;
        [Tooltip("The 8 look presets cycled by , and . (assembler fills them from Assets/FtfLook/Presets). Empty = built-in values.")]
        public FtfLookPreset[] presets = new FtfLookPreset[0];
        [Header("Options")]
        public bool hudOnStart = true;
        public bool sceneStartFade = true;
        public string eveningSceneName = "LookLab_Evening", greyBoxSceneName = "GreyBox";

        const FtfLayers Six = FtfLayers.Bleed | FtfLayers.Grain | FtfLayers.Jitter | FtfLayers.Tears | FtfLayers.CornerCA | FtfLayers.Gain;

        readonly LookLabFrameStats stats = new LookLabFrameStats();
        readonly Dictionary<LookLabAction, Key> keys = new Dictionary<LookLabAction, Key>();
        List<string> overlayRows = new List<string>(), stateRows = new List<string>(), externalRows = new List<string>();
        float nextRefresh;
        FtfLookCamera cachedCam;
        int presetIndex = -1, titleStage;
        string toast = ""; float toastUntil;
        int shotStage, shotWait; string shotPath = "";
        bool ownRigKeys;
        GUIStyle keyStyle, textStyle, headStyle;
        static Texture2D white;

        // ------------------------------------------------------------------ setup

        void Awake()
        {
            foreach (var b in LookLabKeyMap.Overlay)
            {
                Key k;
                if (Enum.TryParse(b.Key, out k)) keys[b.Action] = k;
                else Debug.LogWarning("LookLabDebugOverlay: unknown key name '" + b.Key + "' for " + b.Action);
            }
        }

        void Start()
        {
            if (switcher == null) switcher = FindFirstObjectByType<FtfRigSwitcher>();
            if (showcase == null) showcase = FindFirstObjectByType<LookLabUiShowcase>();
            if (viewer == null) viewer = FindFirstObjectByType<LookLabViewer>();
            if (timeOfDay == null) timeOfDay = FindFirstObjectByType<LookLabTimeOfDay>();
            ownRigKeys = FindFirstObjectByType<LookLabRigInput>() == null && switcher != null;
            if (showcase != null) showcase.enableDebugKeys = false;          // the overlay owns F2..F7
            if (switcher != null) switcher.RigChanged += OnRigChanged;
            if (LookLabOverlayState.captureMode) return;

            bool first = !LookLabOverlayState.initialised;
            LookLabOverlayState.initialised = true;
            if (switcher != null && LookLabOverlayState.rigIndex > 0) switcher.SwitchImmediate(LookLabOverlayState.rigIndex);
            if (switcher != null && sceneStartFade) switcher.FadeInFromBlack(first ? switcher.sceneStartFade : switcher.fadeIn);   // §8.2: 3 s at start
            PushState();
            if (hudOnStart && showcase != null) showcase.ShowHud(true);
            Toast("F1: Look Lab debug panel");
        }

        void OnDestroy()
        {
            if (switcher != null) switcher.RigChanged -= OnRigChanged;
        }

        void OnRigChanged(FtfViewpointRig prev, FtfViewpointRig next)
        {
            presetIndex = -1;
            PushState();
        }

        // ------------------------------------------------------------------ helpers

        FtfLookCamera ActiveLook()
        {
            if (switcher != null && switcher.Active != null) return switcher.Active.LookCamera;
            if (cachedCam == null || !cachedCam.isActiveAndEnabled) cachedCam = FindFirstObjectByType<FtfLookCamera>();
            return cachedCam;
        }

        /// <summary>Writes the overlay's look state (layer mask, AO, bloom, death, clock) to the active camera.</summary>
        void PushState()
        {
            var lc = ActiveLook();
            if (lc == null) return;
            var s = LookLabOverlayState.layers;
            if (lc.look != null)
            {
                lc.look.debugLayers = s;
                if (LookLabOverlayState.frozen) lc.look.SetFixedClock(LookLabOverlayState.frozenFrame, LookLabOverlayState.frozenTime);
                else lc.look.useFixedClock = false;
            }
            lc.AmbientOcclusionEnabled = LookLabOverlayState.ao;
            lc.BloomEnabled = LookLabOverlayState.bloom;
            lc.SetDeath(LookLabOverlayState.death);
        }

        void Toast(string msg) { toast = msg; toastUntil = Time.unscaledTime + 5f; }

        static bool IsOn(FtfLayers l) { return (LookLabOverlayState.layers & l) == l; }

        string CurrentSceneName { get { return SceneManager.GetActiveScene().name; } }

        string TimeOfDayName
        {
            get
            {
                if (timeOfDay != null) return timeOfDay.Name;
                var gl = FindFirstObjectByType<GreyBoxLighting>();
                if (gl != null) return gl.Current;
                string s, t; LookLabNaming.SplitSceneName(CurrentSceneName, out s, out t);
                return t.Length > 0 ? t : "-";
            }
        }

        // ------------------------------------------------------------------ update / keys

        void Update()
        {
            stats.Add(Time.unscaledTimeAsDouble, Time.unscaledDeltaTime);
            if (LookLabOverlayState.captureMode) return;
            var kb = Keyboard.current;
            if (kb != null)
            {
                foreach (var kv in keys) if (kb[kv.Value].wasPressedThisFrame) Dispatch(kv.Key);
                if (ownRigKeys)
                {
                    for (int i = 0; i < LookLabKeys.RigActions.Length; i++)      // keys from LookLabKeyMap
                        if (LookLabKeys.Pressed(kb, LookLabKeys.RigActions[i])) switcher.SwitchTo(i);
                }
            }
            TickScreenshot();
            if (Time.unscaledTime >= nextRefresh) { RebuildRows(); nextRefresh = Time.unscaledTime + 0.25f; }
        }

        void Dispatch(LookLabAction a)
        {
            switch (a)
            {
                case LookLabAction.TogglePanel: LookLabOverlayState.panelVisible = !LookLabOverlayState.panelVisible; break;
                case LookLabAction.PresetPrev: CyclePreset(-1); break;
                case LookLabAction.PresetNext: CyclePreset(+1); break;
                case LookLabAction.PresetReset: ResetPreset(); break;
                case LookLabAction.ToggleNight: ToggleNight(); break;
                case LookLabAction.GoGreyBox: LoadScene(greyBoxSceneName); break;
                case LookLabAction.LayerBleed: ToggleLayer(FtfLayers.Bleed); break;
                case LookLabAction.LayerGrain: ToggleLayer(FtfLayers.Grain); break;
                case LookLabAction.LayerJitter: ToggleLayer(FtfLayers.Jitter); break;
                case LookLabAction.LayerTears: ToggleLayer(FtfLayers.Tears); break;
                case LookLabAction.LayerCornerCA: ToggleLayer(FtfLayers.CornerCA); break;
                case LookLabAction.LayerGain: ToggleLayer(FtfLayers.Gain); break;
                case LookLabAction.LayerAllLook:
                    LookLabOverlayState.layers = (LookLabOverlayState.layers & Six) != 0 ? FtfLayers.None : FtfLayers.All; PushState(); break;
                case LookLabAction.ToggleAO: LookLabOverlayState.ao = !LookLabOverlayState.ao; PushState(); break;
                case LookLabAction.ToggleBloom: LookLabOverlayState.bloom = !LookLabOverlayState.bloom; PushState(); break;
                case LookLabAction.ToggleDeath: LookLabOverlayState.SetDeath(!LookLabOverlayState.death); PushState(); break;
                case LookLabAction.UiHud: if (NeedShowcase()) showcase.ShowHud(!showcase.HudVisible); break;
                case LookLabAction.UiSubtitle: if (NeedShowcase()) showcase.ShowSubtitleSample(); break;
                case LookLabAction.UiNotification: if (NeedShowcase()) showcase.ShowNotificationSample(); break;
                case LookLabAction.UiTitleCard: CycleTitleCard(); break;
                case LookLabAction.UiTexting: if (NeedShowcase()) showcase.ShowTextingWindow(!showcase.TextingVisible); break;
                case LookLabAction.UiMenu: if (NeedShowcase()) showcase.ShowMenu(!showcase.MenuVisible); break;
                case LookLabAction.UiHideAll: if (NeedShowcase()) { showcase.HideAll(); titleStage = 0; } break;
                case LookLabAction.Res1080: SetWindowed(1920, 1080); break;
                case LookLabAction.Res1440: SetWindowed(2560, 1440); break;
                case LookLabAction.ResNative: SetNative(); break;
                case LookLabAction.FreezeClock: ToggleFreeze(); break;
                case LookLabAction.StepClock: StepClock(); break;
                case LookLabAction.Screenshot: if (shotStage == 0) shotStage = 1; break;
            }
        }

        bool NeedShowcase()
        {
            if (showcase != null) return true;
            Toast("No LookLabUiShowcase in this scene (run LookLabAssembler)");
            return false;
        }

        // ---- look layers

        void ToggleLayer(FtfLayers l)
        {
            LookLabOverlayState.layers ^= l;
            PushState();
        }

        void ToggleFreeze()
        {
            LookLabOverlayState.frozen = !LookLabOverlayState.frozen;
            if (LookLabOverlayState.frozen) { LookLabOverlayState.frozenFrame = Time.frameCount; LookLabOverlayState.frozenTime = Time.time; }
            PushState();
        }

        void StepClock()
        {
            if (!LookLabOverlayState.frozen) { Toast("Clock is running: press F first"); return; }
            LookLabOverlayState.frozenFrame += 1; LookLabOverlayState.frozenTime += 1f / 60f;
            PushState();
        }

        // ---- presets

        int PresetCount { get { return presets != null && presets.Length > 0 ? presets.Length : FtfLookPreset.BuiltInStates.Length; } }

        void CyclePreset(int dir)
        {
            var lc = ActiveLook();
            if (lc == null) { Toast("No look camera"); return; }
            int n = PresetCount;
            presetIndex = presetIndex < 0 ? (dir > 0 ? 0 : n - 1) : (presetIndex + dir + n) % n;
            if (presets != null && presets.Length > 0 && presets[presetIndex] != null) lc.Apply(presets[presetIndex]);
            else lc.Apply(FtfLookPreset.BuiltInSettings(FtfLookPreset.BuiltInStates[presetIndex % FtfLookPreset.BuiltInStates.Length]));
            PushState();
            Toast("Preset " + (presetIndex + 1) + "/" + n + ": " + PresetName(presetIndex));
        }

        string PresetName(int i)
        {
            if (presets != null && presets.Length > 0) return presets[i] != null ? presets[i].name : "(missing)";
            return FtfLookPreset.BuiltInStates[i % FtfLookPreset.BuiltInStates.Length].ToString();
        }

        void ResetPreset()
        {
            presetIndex = -1;
            if (switcher != null && switcher.Active != null) { switcher.Active.Activate(); PushState(); Toast("Rig's own preset"); }
        }

        // ---- scenes

        void LoadScene(string sceneName)
        {
            if (string.IsNullOrEmpty(sceneName) || !Application.CanStreamedLevelBeLoaded(sceneName))
            {
                Toast("Scene '" + sceneName + "' is not in the build / does not exist");
                Debug.LogWarning("LookLabDebugOverlay: scene '" + sceneName + "' cannot be loaded (Build Settings?)");
                return;
            }
            LookLabOverlayState.rigIndex = switcher != null && switcher.Active != null ? switcher.IndexOf(switcher.Active) : -1;
            SceneManager.LoadScene(sceneName, LoadSceneMode.Single);
        }

        void ToggleNight()
        {
            string other = LookLabNaming.OtherTimeOfDayScene(CurrentSceneName);
            if (other != null) { LoadScene(other); return; }
            var gl = FindFirstObjectByType<GreyBoxLighting>();         // grey-box: realtime switch in the same scene (L15, L22)
            if (gl == null) { Toast("This scene has no evening/night partner"); return; }
            bool toNight = gl.Current != "night";
            gl.Apply(toNight ? "night" : "evening");
            if (timeOfDay != null) timeOfDay.SetNight(toNight);
            else if (switcher != null) foreach (var r in switcher.rigs) if (r != null) r.SetDark(toNight);
            Toast("Grey-box: " + gl.Current);
        }

        // ---- UI demos

        void CycleTitleCard()
        {
            if (!NeedShowcase()) return;
            titleStage = (titleStage + 1) % 3;
            if (titleStage == 1) showcase.PlayTitleCard();
            else if (titleStage == 2) showcase.PlayTimeCaption();
            else showcase.HideTitleCard();
        }

        // ---- resolution

        void SetWindowed(int w, int h)
        {
            Screen.SetResolution(w, h, FullScreenMode.Windowed);
            Toast("Window " + w + " x " + h + (Application.isEditor ? " (no effect in the Editor: size the Game view)" : ""));
        }

        void SetNative()
        {
            var di = Screen.mainWindowDisplayInfo;
            Screen.SetResolution(di.width, di.height, FullScreenMode.FullScreenWindow);
            Toast("Native fullscreen window " + di.width + " x " + di.height + (Application.isEditor ? " (no effect in the Editor)" : ""));
        }

        // ---- screenshot: panel hidden for two frames, then ScreenCapture, then the path on screen

        void TickScreenshot()
        {
            if (shotStage == 0) return;
            if (shotStage == 1) { shotStage = 2; return; }
            if (shotStage == 2)
            {
                try
                {
                    string dir = Path.Combine(Application.persistentDataPath, "LookLabShots");
                    Directory.CreateDirectory(dir);
                    var rig = switcher != null && switcher.Active != null ? switcher.Active.rigName : "rig";
                    shotPath = Path.Combine(dir, LookLabNaming.ScreenshotFileName(DateTime.Now, CurrentSceneName, rig, Screen.width, Screen.height));
                    ScreenCapture.CaptureScreenshot(shotPath);
                }
                catch (Exception e) { shotPath = "FAILED: " + e.Message; }
                shotStage = 3; shotWait = 3; return;
            }
            if (--shotWait <= 0) { shotStage = 0; Toast("Screenshot: " + shotPath); Debug.Log("LookLab screenshot " + shotPath); }
        }

        // ------------------------------------------------------------------ text rows

        string OnOff(bool b) { return b ? "[on]" : "[off]"; }

        string Suffix(LookLabAction a)
        {
            var lc = ActiveLook();
            switch (a)
            {
                case LookLabAction.LayerBleed: return " " + OnOff(IsOn(FtfLayers.Bleed));
                case LookLabAction.LayerGrain: return " " + OnOff(IsOn(FtfLayers.Grain));
                case LookLabAction.LayerJitter: return " " + OnOff(IsOn(FtfLayers.Jitter));
                case LookLabAction.LayerTears: return " " + OnOff(IsOn(FtfLayers.Tears));
                case LookLabAction.LayerCornerCA: return " " + OnOff(IsOn(FtfLayers.CornerCA));
                case LookLabAction.LayerGain: return " " + OnOff(IsOn(FtfLayers.Gain));
                case LookLabAction.LayerAllLook: return " [" + ((LookLabOverlayState.layers & Six) == Six ? "all on" : (LookLabOverlayState.layers & Six) == 0 ? "all off" : "mixed") + "]";
                case LookLabAction.ToggleAO: return " " + OnOff(LookLabOverlayState.ao);
                case LookLabAction.ToggleBloom: return " " + OnOff(LookLabOverlayState.bloom);
                case LookLabAction.ToggleDeath: return " " + OnOff(LookLabOverlayState.death);
                case LookLabAction.FreezeClock: return " " + OnOff(LookLabOverlayState.frozen) + (LookLabOverlayState.frozen ? " frame " + LookLabOverlayState.frozenFrame : "");
                case LookLabAction.UiHud: return showcase != null ? " " + OnOff(showcase.HudVisible) : " [n/a]";
                case LookLabAction.UiTexting: return showcase != null ? " " + OnOff(showcase.TextingVisible) : " [n/a]";
                case LookLabAction.UiMenu: return showcase != null ? " " + OnOff(showcase.MenuVisible) : " [n/a]";
                case LookLabAction.UiTitleCard: return showcase != null ? " [" + (titleStage == 0 ? "off" : titleStage == 1 ? "title" : "caption") + "]" : " [n/a]";
                case LookLabAction.ToggleNight: return " [now " + TimeOfDayName + "]";
                case LookLabAction.PresetNext: return " [" + (presetIndex < 0 ? "rig's own" : PresetName(presetIndex)) + "]";
                case LookLabAction.Res1080: return Screen.width == 1920 && Screen.height == 1080 ? " [current]" : "";
                case LookLabAction.Res1440: return Screen.width == 2560 && Screen.height == 1440 ? " [current]" : "";
            }
            return "";
        }

        void RebuildRows()
        {
            var o = new List<string>();
            foreach (var b in LookLabKeyMap.Overlay) o.Add(b.Label + Suffix(b.Action));
            overlayRows = o;

            double now = Time.unscaledTimeAsDouble;
            var lc = ActiveLook();
            var s = new List<string>();
            double dt = stats.AverageDt(now);
            s.Add("FPS " + stats.AverageFps(now).ToString("F0") + "  (" + (dt * 1000.0).ToString("F1") + " ms avg 0.5 s)");
            s.Add("5 s: min " + (stats.MaxDt > 0 ? 1.0 / stats.MaxDt : 0).ToString("F0") + " fps (" + (stats.MaxDt * 1000.0).ToString("F1") + " ms), max " +
                  (stats.MinDt > 0 ? 1.0 / stats.MinDt : 0).ToString("F0") + " fps (" + (stats.MinDt * 1000.0).ToString("F1") + " ms)");
            s.Add("Resolution " + Screen.width + " x " + Screen.height + "  " + Screen.fullScreenMode + "  " + SystemInfo.graphicsDeviceType);
            s.Add("Scene " + CurrentSceneName + "   time of day " + TimeOfDayName);
            var rig = switcher != null ? switcher.Active : null;
            s.Add("Rig " + (rig != null ? rig.rigName : "-") + (switcher != null && switcher.IsSwitching ? " (switching, fade " + switcher.FadeAlpha.ToString("F2") + ")" : "") +
                  "   FOV " + (rig != null && rig.Cam != null ? rig.Cam.fieldOfView.ToString("F1") : "-"));
            string pn = lc != null && lc.look != null && lc.look.LastPreset != null ? lc.look.LastPreset.name : (lc != null && lc.look != null ? lc.look.state.ToString() : "-");
            s.Add("Preset " + pn + (presetIndex >= 0 ? "  (cycled)" : ""));
            if (lc != null && lc.look != null)
                s.Add("Look: grain " + lc.look.grain.ToString("0.000") + "  bleed " + lc.look.bleedPx.ToString("0.0") + " px  gain x" + lc.look.brightness.ToString("0.0") +
                      "  PPv2 " + (lc.PostProcessingWanted ? "on" : "off"));
            s.Add("Layers: bleed " + OnOff(IsOn(FtfLayers.Bleed)) + " grain " + OnOff(IsOn(FtfLayers.Grain)) + " jitter " + OnOff(IsOn(FtfLayers.Jitter)) +
                  " tears " + OnOff(IsOn(FtfLayers.Tears)));
            s.Add("        cornerCA " + OnOff(IsOn(FtfLayers.CornerCA)) + " gain " + OnOff(IsOn(FtfLayers.Gain)) + "  AO " + OnOff(LookLabOverlayState.ao) +
                  " bloom " + OnOff(LookLabOverlayState.bloom) + "  death " + OnOff(LookLabOverlayState.death));
            s.Add("Clock " + (LookLabOverlayState.frozen ? "FROZEN at frame " + LookLabOverlayState.frozenFrame : "live"));
            if (viewer != null) s.Add("Viewer " + viewer.Mode + "   cursor " + Cursor.lockState);
            AddAudioRows(s);
            stateRows = s;

            var e = new List<string>();
            foreach (var b in LookLabKeyMap.External) e.Add(b.KeyLabel + "  " + b.Label);
            externalRows = e;
        }

        // audio lines of the panel (Phase B, S§10.3): zone and bed level, snapshot, cars, alarm, listener rig
        void AddAudioRows(List<string> s)
        {
            if (ambience == null) ambience = FindFirstObjectByType<FtfAmbienceController>();
            if (ambience == null) { s.Add("Audio: no ambience controller in this scene"); return; }
            var root = FtfAudioRoot.Current; var fol = FtfListenerFollower.Current;
            s.Add("Audio zone " + ambience.ZoneName + " (" + (ambience.InQuietZone != ambience.Forced ? "quiet" : "loud") + ")  bed " + ambience.BedDb.ToString("F1") + " dB -> " +
                  ambience.BedTargetDb.ToString("F1") + (ambience.Forced ? "  [forced, key 7]" : "") + (ambience.BedPlaying ? "" : "  [bed not playing]"));
            s.Add("Audio snapshot " + (root != null && !string.IsNullOrEmpty(root.ActiveSnapshot) ? root.ActiveSnapshot : "?") + "   listener rig " + (fol != null ? fol.RigName : "-") +
                  "   cars " + (ambience.CarsEnabled ? ambience.CarsActive + " active" : "off") + "   alarm " + ambience.Alarm);
            var dir = FindFirstObjectByType<FtfStingDirector>(); var ui = FtfUiAudio.Current; var voice = FtfVoicePlayer.Current;
            if (dir != null)
                s.Add("Audio stings: K " + dir.K + (dir.DeathOn ? "  death stack ON" : "") + "   last event: " + (string.IsNullOrEmpty(dir.LastEvent) ? "none" : dir.LastEvent) +
                      (ui != null ? "   UI: " + (string.IsNullOrEmpty(ui.LastEvent) ? "none" : ui.LastEvent) + (ui.MenuActive ? " [menu drone]" : "") : "") +
                      (voice != null && !string.IsNullOrEmpty(voice.LastEvent) ? "   voice (key -): " + voice.LastEvent : ""));
            if (ui != null)
                s.Add("Audio options (key 9: T1, key 0: T2): message sound " + OnOff(ui.incomingMessageSound) + "  title-card bed fade " + OnOff(ui.titleCardBedFade) + "  rig-switch duck " + ui.rigSwitchDuckDb.ToString("0") + " dB (ambience offset " + ui.AmbienceOffsetDb.ToString("F1") + " dB)");
            var mic = FtfMicInput.Current;
            if (mic != null)
                s.Add("Audio mic (V meter, I inject): " + mic.State + (mic.State == FtfMicState.Unavailable ? " (" + mic.UnavailableReason + ")" : "") + (mic.Suspended ? " [suspended: menu]" : "") +
                      "  device " + (string.IsNullOrEmpty(mic.DeviceName) ? "default" : mic.DeviceName) + "  peak " + (float.IsNegativeInfinity(mic.PeakDbfs) ? "-inf" : mic.PeakDbfs.ToString("F1")) +
                      " dBFS  meter " + mic.Meter01.ToString("F2") + "  loud peaks " + mic.LoudPeaks);
            if (footsteps == null) footsteps = FindFirstObjectByType<FtfFootsteps>();
            if (footsteps != null)
                s.Add("Audio last step: " + (footsteps.Steps > 0 ? footsteps.LastSurface + " / " + footsteps.LastClip : "none yet") + "   steps " + footsteps.Steps + (footsteps.ep1Exact ? "  [ep1Exact, key 8]" : ""));
        }

        // ------------------------------------------------------------------ drawing

        void MakeStyles()
        {
            if (keyStyle != null) return;
            white = Texture2D.whiteTexture;
            textStyle = new GUIStyle(GUI.skin.label) { fontSize = 13, wordWrap = false, clipping = TextClipping.Overflow };
            textStyle.normal.textColor = Color.white;
            keyStyle = new GUIStyle(textStyle) { fontStyle = FontStyle.Bold };
            keyStyle.normal.textColor = new Color(1f, 0.9f, 0.4f);
            headStyle = new GUIStyle(textStyle) { fontSize = 15, fontStyle = FontStyle.Bold };
        }

        void Box(Rect r, float a)
        {
            var old = GUI.color; GUI.color = new Color(0f, 0f, 0f, a); GUI.DrawTexture(r, white); GUI.color = old;
        }

        void OnGUI()
        {
            if (LookLabOverlayState.captureMode) return;
            if (Event.current.type != EventType.Repaint) return;
            if (shotStage != 0) return;
            MakeStyles();
            GUI.depth = -32001;                                           // above the screen fade (-32000)
            const float lh = 17f, pad = 8f;
            float leftW = 420f, rightW = 520f;
            float h1 = pad * 2 + lh * (overlayRows.Count + 1);
            float h2 = pad * 2 + lh * (stateRows.Count + 1) + lh * (externalRows.Count + 2) + 8;
            float sc = Mathf.Max(1f, Screen.height / 1080f);
            if (LookLabOverlayState.panelVisible)
            {
                // AM4 (DECISIONS A78): the panel is laid out for 1080 rows; on a shorter (720p) or narrower screen it is scaled down until both panels and the
                // toast line fit, instead of running off the bottom. Only the debug panel changes; the picture is not touched.
                float needH = 8f + Mathf.Max(h1, h2) + 8f + 34f, needW = 8f + leftW + 8f + rightW + 8f;
                sc = Mathf.Min(sc, Mathf.Min(Screen.height / needH, Screen.width / needW));
            }
            var oldM = GUI.matrix; GUI.matrix = Matrix4x4.Scale(new Vector3(sc, sc, 1f));
            float vw = Screen.width / sc, vh = Screen.height / sc;

            if (LookLabOverlayState.panelVisible)
            {
                // keys panel
                Box(new Rect(8, 8, leftW, h1), 0.72f);
                GUI.Label(new Rect(8 + pad, 8 + pad, leftW, lh + 4), "LOOK LAB  -  debug keys (F1 hides)", headStyle);
                for (int i = 0; i < overlayRows.Count && i < LookLabKeyMap.Overlay.Length; i++)
                {
                    float y = 8 + pad + lh * (i + 1) + 4;
                    GUI.Label(new Rect(8 + pad, y, 44, lh), LookLabKeyMap.Overlay[i].KeyLabel, keyStyle);
                    GUI.Label(new Rect(8 + pad + 46, y, leftW - 60, lh), overlayRows[i], textStyle);
                }
                // state panel
                float x2 = 8 + leftW + 8;
                if (x2 + rightW > vw) x2 = Mathf.Max(8, vw - rightW - 8);
                Box(new Rect(x2, 8, rightW, h2), 0.72f);
                GUI.Label(new Rect(x2 + pad, 8 + pad, rightW, lh + 4), "State", headStyle);
                for (int i = 0; i < stateRows.Count; i++) GUI.Label(new Rect(x2 + pad, 8 + pad + lh * (i + 1) + 4, rightW - 2 * pad, lh), stateRows[i], textStyle);
                float y0 = 8 + pad + lh * (stateRows.Count + 1) + 12;
                GUI.Label(new Rect(x2 + pad, y0, rightW, lh + 4), "Other keys (rig input, viewer)", headStyle);
                for (int i = 0; i < externalRows.Count; i++) GUI.Label(new Rect(x2 + pad, y0 + lh * (i + 1) + 4, rightW - 2 * pad, lh), externalRows[i], textStyle);
                GUI.Label(new Rect(x2 + pad, y0 + lh * (externalRows.Count + 1) + 6, rightW, lh), "Right mouse: zoom (Sofa, Desk, Bed). Mouse: look.", textStyle);
            }

            if (Time.unscaledTime < toastUntil && !string.IsNullOrEmpty(toast))
            {
                var r = new Rect(8, vh - 34, Mathf.Min(vw - 16, 900), 26);
                Box(r, 0.72f);
                GUI.Label(new Rect(r.x + 8, r.y + 4, r.width - 16, 20), toast, textStyle);
            }
            GUI.matrix = oldM;
        }
    }
}
