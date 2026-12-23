// MenuSettingsApplier.cs  -  turns GameSettings into engine state (Phase C menus, PLAN C5; RESEARCH_MENUS C.5). Listens to
// GameSettings.Changed (every option row raises it live) and applies only what changed:
//   * Display: Screen.SetResolution + FullScreenMode (not in the Editor; at the first boot and on a change only, C1-A #10; not while
//     HoldDisplay is set, 02-7), V-Sync, frame cap, quality (shadows, detail distance and how far small things are drawn, ApplyQuality;
//     AO, bloom and every look setting stay, §4.1, §10.5; C-25, FR-62), brightness = FtfRecipeLook.UserBrightness (DECISIONS C-2),
//     reduce screen effects = FtfRecipeLook.ReduceScreenEffects (C-4).
//   * Audio: the seven exposed mixer parents (S§2.1) at dB = 20 log10(v), 0 % = -80 dB (GameSettings.SliderToDb); snapshots never touch
//     them. AmbienceVol is shared with FtfUiAudio's T1 / T2 fades, which write only their own offset: this component re-writes
//     user dB + FtfUiAudio.AmbienceOffsetDb in LateUpdate (after FtfUiAudio.Update) when the mixer value differs (request to the lead:
//     let FtfUiAudio add a user offset itself). MusicVol also carries `musicOffsetDb`, which MenuController ramps for the menu drone
//     (-40 dB -> 0 over 3 s at boot, to silence over 1 s when the game starts, RM C.1 / C.3). The four world parents also carry
//     WorldSound.Db: down with the picture when a scene is left, back when play begins (FR-414).
//     T1 / T2 toggles go to FtfUiAudio.Current (incomingMessageSound, titleCardBedFade, rigSwitchDuckDb -12 / 0, A106). Mono = a
//     MenuMonoDownmix on the AudioListener. Mute when unfocused = AudioListener.volume 0 while the window has no focus, also in a scene that
//     loads without it.
//   * Subtitles: size / font / colour / box on every FtfSubtitle of the scene (FtfLook untouched: the text component is restyled, a
//     MenuSubtitleBox sibling is added); title-card typing speed on every FtfTitleCard.
//   * Microphone: the game's FtfMicInput opens / closes with "Use microphone", device and threshold (sensitivityDb = -10 - threshold,
//     the S§8 trigger stays at -10 dBFS inside FtfMicCore); never while MenuSettingsTable.MicInUse is false (02-8).
// FOV, head bob, sensitivity, invert, smoothing, crosshair and prompts are read by their owners from GameSettings.Current on Changed.
using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    [DefaultExecutionOrder(500)]
    public sealed class MenuSettingsApplier : MonoBehaviour
    {
        public static readonly string[] MixerParams = { "MasterVol", "AmbienceVol", "FoleyVol", "VoiceVol", "StingersVol", "UIVol", "MusicVol" };

        [Header("Wiring (MenuBuilder / GameAssembler.Menus)")]
        [Tooltip("The game's microphone (closed unless the player opts in).")]
        public FtfMicInput gameMic;
        public TMP_FontAsset subtitleSerif, subtitleSans;
        [Header("Run time")]
        [Tooltip("Added to MusicVol (dB); MenuController ramps it for the menu drone.")]
        public float musicOffsetDb;

        public static MenuSettingsApplier Current { get; private set; }

        readonly float[] written = { float.NaN, float.NaN, float.NaN, float.NaN, float.NaN, float.NaN, float.NaN };
        readonly List<FtfSubtitle> subtitles = new List<FtfSubtitle>();
        readonly Dictionary<FtfSubtitle, MenuSubtitleBox> boxes = new Dictionary<FtfSubtitle, MenuSubtitleBox>();
        bool focused = true;
        string lastSubs, lastMic;
        // display mode once per process (C1-A #10): set at the first boot and when the player changes it, never again on a scene load
        // (each Return to title / cross-scene load re-enables this component; on exclusive fullscreen a set is a mode switch)
        static string lastDisplay;
        static bool displayBooted;
        /// <summary>While set, a new resolution / window mode is not applied: MenuController waits until the player has stopped stepping (02-7).</summary>
        public static bool HoldDisplay;
        int lastCardSpeed = -1;
        MenuMonoDownmix mono;

        // quality baseline = the project's own values (the "High" level), captured once per session
        static bool haveBaseline;
        static ShadowResolution baseShadowRes;
        static float baseShadowDistance;
        static int baseCascades;
        static ShadowmaskMode baseShadowmask;
        static float baseLodBias;
        static int baseMsaa;
        int lastQuality = -1;
        bool plainPicture;                  // Low with LowDropsAoAndMsaa

        void OnEnable()
        {
            Current = this;
            focused = MenuController.WindowFocused();                 // a scene that loads behind another window: OnApplicationFocus comes on a change only (R3F-3)
            GameSettings.Changed += OnChanged; FtfAudioDevice.Changed += OnDevice;
            FillResolutions();
            FillMicDevices();
            ApplyAll(true);
            StartCoroutine(LateRescan());
        }

        static void CaptureBaseline()
        {
            if (haveBaseline) return;
            haveBaseline = true;
            baseShadowRes = QualitySettings.shadowResolution; baseShadowDistance = QualitySettings.shadowDistance; baseCascades = QualitySettings.shadowCascades;
            baseShadowmask = QualitySettings.shadowmaskMode; baseLodBias = QualitySettings.lodBias; baseMsaa = QualitySettings.antiAliasing;
        }

        void OnDisable()
        {
            GameSettings.Changed -= OnChanged; FtfAudioDevice.Changed -= OnDevice;
            if (Current == this) Current = null;
        }

        IEnumerator LateRescan()
        {
            // HUDs instantiated by other systems in their Start (one frame) or a little later still get the subtitle style
            yield return null; yield return null;
            RescanSubtitles(); ApplySubtitles(GameSettings.Current, true);
            yield return new WaitForSecondsRealtime(1f);
            RescanSubtitles(); ApplySubtitles(GameSettings.Current, true); ApplyTitleCards(GameSettings.Current, true);
        }

        void OnChanged() { ApplyAll(false); }
        void OnDevice(double shift) { for (int i = 0; i < written.Length; i++) written[i] = float.NaN; Mute(); }      // a new mixer: every volume again (LateUpdate)
        void Mute() { AudioListener.volume = !focused && GameSettings.Current.muteWhenUnfocused ? 0f : 1f; }

        /// <summary>Applies every setting; `force` re-applies groups that did not change.</summary>
        public void ApplyAll(bool force)
        {
            var s = GameSettings.Current;
            ApplyDisplay(s, force);
            FtfRecipeLook.UserBrightness = s.brightness;
            FtfRecipeLook.ReduceScreenEffects = s.reduceScreenEffects;
            ApplyAudioOptions(s);
            ApplySubtitles(s, force);
            ApplyTitleCards(s, force);
            ApplyMic(s, force);
            Mute();
        }

        // ---------------------------------------------------------------------------------------------------------------- display
        public static void FillResolutions()
        {
            var list = MenuSettingsTable.Resolutions; var names = MenuSettingsTable.ResolutionNames;
            list.Clear(); names.Clear(); list.Add(Vector2Int.zero); names.Add("Native");
            Resolution[] rs; try { rs = Screen.resolutions; } catch { rs = new Resolution[0]; }
            for (int i = rs.Length - 1; i >= 0; i--)              // largest first
            {
                var v = new Vector2Int(rs[i].width, rs[i].height);
                if (v.x < 800 || v.y < 600 || list.Contains(v)) continue;
                list.Add(v); names.Add(v.x + " x " + v.y);
            }
            var cur = GameSettings.Current;
            var want = new Vector2Int(cur.resolutionWidth, cur.resolutionHeight);
            if (want != Vector2Int.zero && !list.Contains(want)) { list.Add(want); names.Add(want.x + " x " + want.y); }
        }

        public static FullScreenMode ModeOf(int windowMode)
        {
            return windowMode == 1 ? FullScreenMode.ExclusiveFullScreen : windowMode == 2 ? FullScreenMode.Windowed : FullScreenMode.FullScreenWindow;
        }

        void ApplyDisplay(GameSettings s, bool force)
        {
            if (!HoldDisplay)
            {
                string key = s.resolutionWidth + "x" + s.resolutionHeight + "/" + s.windowMode;
                bool first = !displayBooted; displayBooted = true;
                if ((first || key != lastDisplay) && !Application.isEditor)
                {
                    var size = WindowSize(s.resolutionWidth, s.resolutionHeight, s.windowMode, Display.main.systemWidth, Display.main.systemHeight);
                    if (size.x > 0 && size.y > 0) Screen.SetResolution(size.x, size.y, ModeOf(s.windowMode));
                }
                lastDisplay = key;
            }
            QualitySettings.vSyncCount = s.vSync ? 1 : 0;
            Application.targetFrameRate = s.vSync ? -1 : (s.frameCap > 0 ? s.frameCap : -1);
            Iwatsuki.IwTrafficSystem.Quality = Mathf.Clamp(s.townLife, 0, 2);   // Living Iwatsuki M3 (TL-15)
            ApplyQuality(s.quality, force);
        }

        /// <summary>Size to set for a chosen resolution (0 x 0 = native) on a desktop of `sysW` x `sysH`. A window as large as the desktop has its
        /// title bar outside the screen: native then means 80 % of the desktop, and so does a resolution that does not fit (02-13).</summary>
        public static Vector2Int WindowSize(int w, int h, int windowMode, int sysW, int sysH)
        {
            bool native = w <= 0 || h <= 0;
            if (windowMode == 2 && sysW > 0 && sysH > 0 && (native || w >= sysW || h >= sysH))
                return new Vector2Int(Mathf.RoundToInt(sysW * 0.4f) * 2, Mathf.RoundToInt(sysH * 0.4f) * 2);
            return native ? new Vector2Int(sysW, sysH) : new Vector2Int(w, h);
        }

        // ---- quality (C-25, FR-62; finding 12-8). High is the project's own values. Medium and Low save where the time goes: how many
        //      things are drawn into the shadow maps and how far small things are drawn. Never the look: AO, bloom, the filter and the
        //      textures are the same on every level.
        /// <summary>Metres beyond which small props cast no shadow / are not drawn, per level. For Iwatsuki.IwDrawDistance (package H).</summary>
        public static readonly Vector2[] PropDistances = { new Vector2(20f, 60f), new Vector2(30f, 120f), new Vector2(40f, 200f) };
        /// <summary>Proposal FR-63, off until the owner decides: Low also without contact shadows (AO) and edge smoothing (MSAA).</summary>
        public static bool LowDropsAoAndMsaa = false;

        void ApplyQuality(int quality, bool force)
        {
            int q = Mathf.Clamp(quality, 0, 2);
            if (!force && q == lastQuality) return;
            lastQuality = q;
            CaptureBaseline();
            QualitySettings.shadowResolution = q == 0 ? ShadowResolution.Low : q == 1 ? ShadowResolution.Medium : baseShadowRes;
            QualitySettings.shadowDistance = q == 0 ? Mathf.Min(baseShadowDistance, 40f) : q == 1 ? Mathf.Min(baseShadowDistance, 80f) : baseShadowDistance;
            QualitySettings.shadowCascades = q < 2 ? Mathf.Min(baseCascades, 2) : baseCascades;
            QualitySettings.shadowmaskMode = q == 0 ? ShadowmaskMode.Shadowmask : baseShadowmask;      // lamp shadows of fixed things from the bake
            QualitySettings.lodBias = q == 0 ? Mathf.Min(baseLodBias, 0.5f) : baseLodBias;
            Iwatsuki.IwDrawDistance.SetDistances(PropDistances[q].x, PropDistances[q].y);
            bool plain = q == 0 && LowDropsAoAndMsaa;
            if (plain || plainPicture)
            {
                plainPicture = plain;
                QualitySettings.antiAliasing = plain ? 0 : baseMsaa;
                foreach (var c in FindObjectsByType<FtfLookCamera>(FindObjectsInactive.Include, FindObjectsSortMode.None)) c.AmbientOcclusionEnabled = !plain;
            }
        }

        // ---------------------------------------------------------------------------------------------------------------- audio
        public static float[] UserDb(GameSettings s)
        {
            return new[] { GameSettings.SliderToDb(s.volMaster), GameSettings.SliderToDb(s.volAmbience), GameSettings.SliderToDb(s.volFoley),
                           GameSettings.SliderToDb(s.volVoice), GameSettings.SliderToDb(s.volStingers), GameSettings.SliderToDb(s.volUI), GameSettings.SliderToDb(s.volMusic) };
        }

        static float Vol(GameSettings s, int i)
        {
            switch (i) { case 0: return s.volMaster; case 1: return s.volAmbience; case 2: return s.volFoley; case 3: return s.volVoice; case 4: return s.volStingers; case 5: return s.volUI; default: return s.volMusic; }
        }

        void ApplyAudioOptions(GameSettings s)
        {
            var ui = FtfUiAudio.Current;
            if (ui != null)
            {
                ui.incomingMessageSound = s.messageSound;
                ui.titleCardBedFade = s.titleCardBedFade;
                ui.rigSwitchDuckDb = s.rigSwitchDuck ? -12f : 0f;               // S§6.1 T2 (A10, A106)
            }
            if (s.monoAudio && mono == null)
            {
                var l = FindFirstObjectByType<AudioListener>();
                if (l != null) { mono = l.GetComponent<MenuMonoDownmix>(); if (mono == null) mono = l.gameObject.AddComponent<MenuMonoDownmix>(); }
            }
            if (mono != null) mono.Mono = s.monoAudio;
        }

        /// <summary>What the mixer parent i (MixerParams) gets now: the player's volume and every offset on it.</summary>
        public float ParamDb(int i)
        {
            float db = GameSettings.SliderToDb(Vol(GameSettings.Current, i));
            var ui = FtfUiAudio.Current;
            if (i == 1 && ui != null) db += ui.AmbienceOffsetDb;
            if (i == 6) db += musicOffsetDb;
            if (WorldSound.IsWorld(i)) db += WorldSound.Db;
            return Mathf.Clamp(db, -80f, 20f);
        }

        void LateUpdate()
        {
            if (MenuController.WindowFocused() != focused) OnApplicationFocus(!focused);      // the event comes on a change only: none does when the window had no focus yet in the first OnEnable of the program (R3F-3)
            WorldSound.Tick(Time.unscaledDeltaTime);
            var root = FtfAudioRoot.Current;
            if (root == null || root.mixer == null) return;
            for (int i = 0; i < MixerParams.Length; i++)
            {
                float db = ParamDb(i);
                if (i == 1)
                {   // FtfUiAudio writes this parameter too: compare with the mixer's value, not with our last write
                    float cur;
                    if (!root.mixer.GetFloat(MixerParams[i], out cur) || Mathf.Abs(cur - db) > 0.01f) { root.mixer.SetFloat(MixerParams[i], db); written[i] = db; }
                    continue;
                }
                if (float.IsNaN(written[i]) || Mathf.Abs(written[i] - db) > 0.01f) { root.mixer.SetFloat(MixerParams[i], db); written[i] = db; }
            }
        }

        void OnApplicationFocus(bool f)
        {
            focused = f; Mute();
        }

        // ---------------------------------------------------------------------------------------------------------------- subtitles
        /// <summary>Finds every FtfSubtitle of the loaded scenes again (call after instantiating a HUD).</summary>
        public void RescanSubtitles()
        {
            subtitles.Clear();
            subtitles.AddRange(FindObjectsByType<FtfSubtitle>(FindObjectsInactive.Include, FindObjectsSortMode.None));
        }

        void ApplySubtitles(GameSettings s, bool force)
        {
            string key = s.subtitles + "/" + (int)s.subtitleSize + "/" + s.subtitleBox + "/" + s.subtitleBoxOpacity.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture) + "/" + s.subtitleSans + "/" + s.subtitleWhite;
            if (!force && key == lastSubs) return;
            lastSubs = key;
            if (subtitles.Count == 0) RescanSubtitles();
            foreach (var sub in subtitles)
            {
                if (sub == null || sub.text == null) continue;
                StyleSubtitle(sub.text, s, subtitleSerif, subtitleSans);
                MenuSubtitleBox box;
                if (!boxes.TryGetValue(sub, out box) || box == null)
                {
                    if (!s.subtitleBox) continue;                          // made only once a player asks for it
                    box = MakeBox(sub.text); boxes[sub] = box;
                }
                var rail = sub.transform.parent != null ? sub.transform.parent.GetComponent<RailSubtitle>() : null;
                box.also = rail != null ? rail.japanese : null;        // the station announcements: one box behind both lines (FR 02-14)
                box.Set(s.subtitleBox, s.subtitleBoxOpacity);
            }
        }

        /// <summary>Style of a subtitle line from the settings: font (serif = §10.6), size (33 / 46 / 60 px), colour (#F4E352 / white), alpha 0 when off.</summary>
        public static void StyleSubtitle(TMP_Text t, GameSettings s, TMP_FontAsset serif, TMP_FontAsset sans)
        {
            if (t == null) return;
            var f = s.subtitleSans ? sans : serif;
            if (f != null && t.font != f) { t.font = f; t.fontSharedMaterial = f.material; }
            t.fontSize = MenuSettingsTable.SubtitleSizes[Mathf.Clamp((int)s.subtitleSize, 0, 2)];
            Color c = s.subtitleWhite ? Color.white : (Color)FtfUiStyle.SubtitleColor;
            c.a = s.subtitles ? 1f : 0f;
            t.color = c;
        }

        /// <summary>A MenuSubtitleBox placed just before `text` under the same parent (drawn behind it).</summary>
        public static MenuSubtitleBox MakeBox(TMP_Text text)
        {
            var go = new GameObject("MenuSubtitleBox", typeof(RectTransform));
            var rt = (RectTransform)go.transform;
            rt.SetParent(text.transform.parent, false);
            rt.SetSiblingIndex(text.transform.GetSiblingIndex());
            rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
            go.AddComponent<CanvasRenderer>();
            var img = go.AddComponent<UnityEngine.UI.Image>(); img.raycastTarget = false; img.color = new Color(0f, 0f, 0f, 0f);
            var box = go.AddComponent<MenuSubtitleBox>(); box.target = text;
            return box;
        }

        void ApplyTitleCards(GameSettings s, bool force)
        {
            int k = Mathf.Clamp(s.titleCardSpeed, 0, 2);
            if (!force && k == lastCardSpeed) return;
            lastCardSpeed = k;
            float spc = MenuSettingsTable.TitleCardSpeeds[k];
            foreach (var card in FindObjectsByType<FtfTitleCard>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (card.title != null) card.title.secondsPerChar = spc;
                if (card.caption != null) card.caption.secondsPerChar = k == 0 ? FtfUiStyle.TimeCaptionSecondsPerChar : k == 1 ? 0.08f : 0f;
            }
        }

        // ---------------------------------------------------------------------------------------------------------------- microphone
        public static void FillMicDevices()
        {
            var d = MenuSettingsTable.MicDevices; var n = MenuSettingsTable.MicNames;
            d.Clear(); n.Clear(); d.Add(""); n.Add("System default");
            string[] devs; try { devs = Microphone.devices; } catch { devs = new string[0]; }
            foreach (var x in devs) if (!string.IsNullOrEmpty(x) && !d.Contains(x)) { d.Add(x); n.Add(x); }
        }

        /// <summary>FtfMicInput sensitivity for a trigger threshold: the core fires at peak + sensitivity > -10 dBFS (S§8.1).</summary>
        public static float SensitivityFor(float thresholdDb) { return -10f - thresholdDb; }

        void ApplyMic(GameSettings s, bool force)
        {
            if (gameMic == null) return;
            gameMic.sensitivityDb = SensitivityFor(s.micThresholdDb);
            bool want = s.micEnabled && MenuSettingsTable.MicInUse;
            string key = want + "/" + s.micDevice;
            if (!force && key == lastMic) return;
            lastMic = key;
            if ((gameMic.DeviceName ?? "") != (s.micDevice ?? "")) gameMic.SetDevice(s.micDevice);
            bool open = gameMic.State == FtfMicState.Starting || gameMic.State == FtfMicState.Recording || gameMic.Wanted;
            if (want && !open) gameMic.Open();
            else if (!want && open) gameMic.Close();
        }
    }
}
