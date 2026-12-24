// GameSettings.cs  -  player options (Design/PhaseC/RESEARCH_MENUS.md C.5, PLAN 1 #11), kept apart from saves in
// <persistentDataPath>/settings.json (atomic write, RM C.4). Defaults are the look / audio values of CLAUDE.md, so a player who never
// opens Options sees exactly the measured game. Systems read GameSettings.Current and listen to GameSettings.Changed.
using System;
using System.IO;
using UnityEngine;

namespace Game
{
    public enum HeadBobSetting { Full = 0, Reduced = 1, Off = 2 }
    public enum CrosshairSetting { RingAndDot = 0, DotOnly = 1, Off = 2 }
    public enum SubtitleSize { Original = 0, Large = 1, ExtraLarge = 2 }

    [Serializable]
    public class GameSettings
    {
        public int version = 1;
        public bool firstLaunchDone;

        // Display
        public int resolutionWidth, resolutionHeight;                 // 0 = native
        public int windowMode = 0;                                     // 0 fullscreen window, 1 exclusive, 2 windowed
        public bool vSync = true;
        public int frameCap = 60;                                      // used when vSync is off; 0 = unlimited
        public int quality = 2;                                        // 0 low, 1 medium, 2 high (shadows and distances; the look stays, §4.1; FR-62)
        public int townLife = 1;                                       // Living Iwatsuki traffic: 0 low (12 vehicles), 1 medium (26), 2 high (36) (TL-31)
        [Tooltip("Multiplies the preset gain (x1.3 / x2.0 / x1.36), 0.8-1.5 (DECISIONS C-row, RM C.1).")]
        public float brightness = 1f;

        // Camera and comfort
        public float fov = 60f;                                        // 55-80, §8.1 default 60
        public HeadBobSetting headBob = HeadBobSetting.Full;
        public bool sprintFov = true;
        public bool reduceScreenEffects;
        // the bike (Design/Bike, BK-3): camera roll with the lean (30 %, cap 5 deg) and the wider view at speed (+4 deg) share one switch;
        // the look drifts back to the road when the mouse rests; mouse steering is off (keys steer, the mouse looks)
        public bool bikeCameraRoll = true;
        public bool bikeLookRecentre = true;
        public bool bikeMouseSteer;
        // rental e-scooter (Design/Scooter, answer 6): the のりば rules quiz before the first rental; off = sign-up without the quiz
        public bool shareQuiz = true;

        // Controls
        public float mouseSensitivity = 1f;                            // 0.1-3.0 x FtfLookMath.DegreesPerCount
        public bool invertY, invertX;
        public int mouseSmoothing;                                     // 0 off, 1 low, 2 high
        public float stickSensitivity = 1f;                            // 0.3-2.0 x the pad's turn rate (GameInput.LookDegrees); the mouse has its own
        public bool stickInvertY;                                      // vertical look of the stick; invertY is the mouse's
        public bool sprintToggle, crouchHold;
        public bool holdToPress;                                       // accessibility: every hold interaction becomes a press
        public bool interactionPrompts = true;
        public CrosshairSetting crosshair = CrosshairSetting.RingAndDot;
        public string bindingOverrides = "";                           // InputActionAsset.SaveBindingOverridesAsJson()
        public bool phoneTabAlwaysUse;

        // Audio (0-1 linear slider; dB = 20 log10(v), 0 = -80 dB) on the exposed mixer parents (S§2.1)
        public float volMaster = 1f, volAmbience = 1f, volFoley = 1f, volVoice = 1f, volStingers = 1f, volMusic = 1f, volUI = 1f;
        public bool messageSound = true;                               // T1 (A106)
        public bool titleCardBedFade = true;                           // T1 (A106)
        public bool rigSwitchDuck;                                     // T2, off (A106)
        public bool monoAudio;
        public bool muteWhenUnfocused = true;
        public bool pauseOnFocusLoss = true;
        public int autosaveMinutes = 10;                               // timed autosave while playing (review C1-A #9); 0 = off

        // Subtitles and text
        public bool subtitles = true;
        public SubtitleSize subtitleSize = SubtitleSize.Original;
        public bool subtitleBox;
        public float subtitleBoxOpacity = 0.6f;
        public bool subtitleSans;
        public bool subtitleWhite;
        public bool speakerNames = true;
        public bool soundCaptions;
        public int titleCardSpeed;                                     // 0 normal (0.05 s/char), 1 fast, 2 instant

        // Microphone (S§8; closed unless the player opts in)
        public bool micEnabled;
        public string micDevice = "";
        public float micThresholdDb = -10f;

        // ------------------------------------------------------------------ storage
        static GameSettings current;
        public static event Action Changed;
        /// <summary>Tests only: another file than the player's settings.json (null = the real one).</summary>
        public static string PathOverride;
        public static string FilePath { get { return PathOverride ?? Path.Combine(Application.persistentDataPath, "settings.json"); } }

        public static GameSettings Current
        {
            get { if (current == null) current = Load(); return current; }
        }

        /// <summary>settings.json; when it is missing or does not parse, its .bak (AtomicFile keeps the previous file), so one bad write
        /// does not bring back the first-launch cards or lose the key bindings (review C1-A #14); defaults only when neither reads.</summary>
        public static GameSettings Load() { return LoadFrom(FilePath); }

        public static GameSettings LoadFrom(string path)
        {
            var s = TryRead(path);
            if (s == null)
            {
                s = TryRead(path + ".bak");
                if (s != null) Debug.LogWarning("GameSettings: settings file unreadable, using its .bak");
            }
            if (s != null) { s.Clamp(); return s; }
            if (File.Exists(path)) Debug.LogWarning("GameSettings: unreadable settings file, defaults used");
            return new GameSettings();
        }

        static GameSettings TryRead(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                string text = File.ReadAllText(path);
                if (string.IsNullOrWhiteSpace(text)) return null;
                var s = JsonUtility.FromJson<GameSettings>(text);
                return s != null && s.version > 0 ? s : null;
            }
            catch (Exception) { return null; }
        }

        /// <summary>The last Save could not write the file (disk full, folder write-protected): the options pages say so (R3F-7).</summary>
        public static bool SaveFailed { get; private set; }

        /// <summary>Writes the current settings (temp file, then replace) and raises Changed.</summary>
        public static void Save()
        {
            var s = Current; s.Clamp();
            try { AtomicFile.WriteAllText(FilePath, JsonUtility.ToJson(s, true)); SaveFailed = false; }
            catch (Exception e) { SaveFailed = true; Debug.LogWarning("GameSettings: could not save: " + e.Message); }
            NotifyChanged();
        }

        /// <summary>Raise Changed without writing (live preview while a slider moves).</summary>
        public static void NotifyChanged() { var h = Changed; if (h != null) h(); }

        public static void ResetToDefaults(bool keepFirstLaunch = true)
        {
            bool fl = Current.firstLaunchDone; current = new GameSettings();
            if (keepFirstLaunch) current.firstLaunchDone = fl;
            Save();
        }

        public void Clamp()
        {
            brightness = Mathf.Clamp(brightness, 0.8f, 1.5f);
            fov = Mathf.Clamp(fov, 55f, 80f);
            mouseSensitivity = Mathf.Clamp(mouseSensitivity, 0.1f, 3f);
            stickSensitivity = Mathf.Clamp(stickSensitivity, 0.3f, 2f);
            micThresholdDb = Mathf.Clamp(micThresholdDb, -30f, -3f);
            subtitleBoxOpacity = Mathf.Clamp(subtitleBoxOpacity, 0.25f, 1f);
            volMaster = Mathf.Clamp01(volMaster); volAmbience = Mathf.Clamp01(volAmbience); volFoley = Mathf.Clamp01(volFoley);
            autosaveMinutes = Mathf.Clamp(autosaveMinutes, 0, 120);
            volVoice = Mathf.Clamp01(volVoice); volStingers = Mathf.Clamp01(volStingers); volMusic = Mathf.Clamp01(volMusic); volUI = Mathf.Clamp01(volUI);
        }

        /// <summary>Slider 0-1 to mixer dB (0 = -80 dB, 1 = 0 dB).</summary>
        public static float SliderToDb(float v) { return v <= 0.0001f ? -80f : Mathf.Max(-80f, 20f * Mathf.Log10(v)); }

        /// <summary>Head-bob amplitude scale for the setting (footsteps keep firing at 0, PLAN 1 #11).</summary>
        public float HeadBobScale { get { return headBob == HeadBobSetting.Full ? 1f : headBob == HeadBobSetting.Reduced ? 0.5f : 0f; } }
    }

    /// <summary>Write-temp-then-replace with a .bak of the previous file (RM C.4, RP R7).</summary>
    public static class AtomicFile
    {
        public static void WriteAllText(string path, string text)
        {
            var dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            string tmp = path + ".tmp", bak = path + ".bak";
            File.WriteAllText(tmp, text);
            Retry(() =>
            {
                if (File.Exists(path))
                {
                    try { File.Replace(tmp, path, bak); return; }
                    catch (Exception) { if (File.Exists(path)) { File.Copy(path, bak, true); File.Delete(path); } }
                }
                File.Move(tmp, path);
            });
        }

        public static void WriteAllBytes(string path, byte[] bytes)
        {
            var dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            string tmp = path + ".tmp";
            File.WriteAllBytes(tmp, bytes);
            Retry(() => { if (File.Exists(path)) File.Delete(path); File.Move(tmp, path); });
        }

        /// <summary>On Windows a virus scanner or a picture viewer can hold a file for a moment: three tries, 50 ms apart (FR-663).</summary>
        static void Retry(Action move)
        {
            for (int k = 0; ; k++)
                try { move(); return; }
                catch (Exception e) when (k < 2 && (e is IOException || e is UnauthorizedAccessException)) { System.Threading.Thread.Sleep(50); }
        }
    }
}
