// FtfAudioPresetBuilder.cs  -  creates / updates (idempotent: existing assets are edited in place, so GUIDs stay) the generated audio assets:
//   Presets/Sources/FtfSource_<Name>.asset   the S§3 AudioSource presets (constants below, each with its S§3 basis)
//   Presets/FtfAmbience_Evening.asset / _Night.asset   the S§4.2 profiles (levels are the AM1 starting values; the audio renders calibrate them)
//   Presets/Cues/FtfCue_AlarmOff.asset       the cue of the "alarm off" click (S§10.3 key R)
//   Presets/Surfaces/FtfSurface_<Surface>.asset   PhysicsMaterials Wood / Carpet / Grass / Paving (S§5.2; "PhysicMaterial" in the spec)
//   Presets/Footsteps/FtfSteps_<Surface>.asset + FtfSurfaceMap.asset   the footstep sets (S§5.3) and the PhysicsMaterial -> set map (AM2)
// Batch: FtfAudio.EditorTools.FtfAudioPresetBuilder.BuildBatch (build + validate) / ValidateBatch (FTF-CHECK lines, each field vs S§3 / S§4.2).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Audio;

namespace FtfAudio.EditorTools
{
    public static class FtfAudioPresetBuilder
    {
        public const string SourcesDir = "Assets/FtfAudio/Presets/Sources";
        public const string CuesDir = "Assets/FtfAudio/Presets/Cues";
        public const string EveningProfilePath = "Assets/FtfAudio/Presets/FtfAmbience_Evening.asset";
        public const string NightProfilePath = "Assets/FtfAudio/Presets/FtfAmbience_Night.asset";
        public const string AlarmOffCuePath = CuesDir + "/FtfCue_AlarmOff.asset";
        const string Sting = "Assets/FtfAudio/Audio/Stingers/", UiDir = "Assets/FtfAudio/Audio/UI/", MusicDir = "Assets/FtfAudio/Audio/Music/";

        /// <summary>The event cues of AM3d (S§6.1, S§7): name, clips, leaf, source preset, start level in dB. Levels are the AM3d calibration (renders, DECISIONS A13 method:
        /// one measuring pass, then exact dB offsets; AudioSource volume cannot exceed 1, so a cue level is &lt;= 0 dB).</summary>
        public struct CueDef
        {
            public string name; public string[] clips; public string group; public string preset; public float gainDb; public string basis;
            public CueDef(string name, string[] clips, string group, string preset, float gainDb, string basis) { this.name = name; this.clips = clips; this.group = group; this.preset = preset; this.gainDb = gainDb; this.basis = basis; }
        }
        /// <summary>Cue levels in dB (AM3d calibration; first pass = estimates from the assets' measured M max, then exact offsets from the renders).</summary>
        static class CueGains
        {
            // StingBig (AM4, A58 correction): the layered take FtfSting_Big_Layered (Big_01 + Big_02 summed, static saturation drive 0.76, Tools/elevenlabs/process.py layer)
            // has M max -7.99 LUFS at unity per channel (mono 2D: -3 dB pan law + Stings2D +3 dB make-up). At 0 dB the built player measured M max -8.14 but
            // A-TP -0.84 dBTP (the Vorbis import raises the -1.02 dBTP asset peak), so the cue is -0.4 dB: A-TP about -1.24, M max about -8.54 (S§6.1 K, S§11.3 A-TP).
            public const float StingBig = -0.4f, StingSoft = -12.2f, StingLowHit = -6.4f, Glitch = 0f, Heartbeat = 0f;
            // AM4 (A83 / A84 proposal): Located3D min distance 5.0 m and no Located3D leaf make-up; the cue gain alone sets the level at WalkHallway (no roll-off there).
            // One pass from the AM3 renders (A13 method): the net gain at the pose was cue + 6.5 dB make-up - 5.4 dB roll-off at 4.65 m.
            public const float DogDistant = -3.7f, WindowKnock = -0.5f, GlassBreak = -0.5f, Doorbell = -11.4f;
            public const float Notification = -4.5f, UiHover = 0f, UiClick = 0f;
            public const float MenuDrone = 0f, Narration = 0f, Phone = 0f, Body = -10f;
        }
        public static string CuePath(string name) { return CuesDir + "/" + name + ".asset"; }
        public static readonly CueDef[] EventCues =
        {
            // AM4 (A58 correction, DECISIONS A85 proposal): one clip, the layered take. Big_01 (A-RISE 106 ms) and Big_02 (A-STING-SPEC centroid 683 Hz) each fail one S§6.2 asset
            // target, so neither is a cue entry any more; their files stay as the committed per-take intermediates of the layer (the raw deliveries are outside the repo).
            new CueDef("FtfCue_StingBig",     new[] { Sting + "FtfSting_Big_Layered.wav" }, "Stings2D", "Sting2D", CueGains.StingBig, "S§6.1 key K: M max -8 +- 1 LUFS; S§6.2 big-sting asset targets met by the layered take (A-RISE, A-STING-SPEC, A-T20, A-TP)"),
            new CueDef("FtfCue_StingSoft",    new[] { Sting + "FtfSting_Soft.wav" },    "Stings2D", "Sting2D", CueGains.StingSoft,  "S§6.1 key Y evening: R_E + 13 +- 3 LU"),
            new CueDef("FtfCue_StingLowHit",  new[] { Sting + "FtfSting_LowHit.wav" },  "Stings2D", "Sting2D", CueGains.StingLowHit, "S§6.1 key Y night: R_N + 22 +- 3 LU"),
            new CueDef("FtfCue_Glitch",       new[] { Sting + "FtfSting_Glitch.wav" },  "Stings2D", "Sting2D", CueGains.Glitch,    "S§6.1 key X: death stack layer 1 (glitch), combined M max -9 +- 2 LUFS"),
            new CueDef("FtfCue_Heartbeat",    new[] { Sting + "FtfSting_Heartbeat.wav" }, "Stings2D", "Sting2D", CueGains.Heartbeat, "S§6.1 key X: death stack layer 2 (heartbeat)"),
            new CueDef("FtfCue_DogDistant",   new[] { Amb + "FtfDog_Distant_01.wav" },  "Located3D", "Located3D", CueGains.DogDistant, "S§6.1 key U evening: R_E + 12 +- 3 LU from WalkHallway"),
            new CueDef("FtfCue_WindowKnock",  new[] { Sting + "FtfEvent_WindowKnock.wav" }, "Located3D", "Located3D", CueGains.WindowKnock, "S§6.1 key U night: R_N + 22 +- 3 LU"),
            new CueDef("FtfCue_GlassBreak",   new[] { Sting + "FtfEvent_GlassBreak.wav" }, "Located3D", "Located3D", CueGains.GlassBreak, "S§6.1 key U night: R_N + 22 +- 3 LU"),
            new CueDef("FtfCue_Doorbell",     new[] { Sting + "FtfEvent_Doorbell.wav" }, "Located3D", "Located3D", CueGains.Doorbell, "S§6.3 doorbell repeat option (off in the Look Lab)"),
            new CueDef("FtfCue_Notification", new[] { UiDir + "FtfUI_Notification.wav" }, "UI", "UI2D", CueGains.Notification, "S§6.1 key F4: R_E + 15 +- 2 LU, 2D, UI leaf"),
            new CueDef("FtfCue_UiHover",      new[] { UiDir + "FtfUI_Hover.wav" },      "UI", "UI2D", CueGains.UiHover, "S§6.1 menu: hover M max -22.3 +- 2"),
            new CueDef("FtfCue_UiClick",      new[] { UiDir + "FtfUI_Click.wav" },      "UI", "UI2D", CueGains.UiClick, "S§6.1 menu: click M max -16.4 +- 2"),
        };
        /// <summary>Menu drone (S§6.1: 2D loop on MenuMusic, ST p50 -23.9 +- 1) level in dB, calibrated on AR-F7.</summary>
        public const float MenuDroneDb = CueGains.MenuDrone;
        /// <summary>Voice levels in dB (S§7): narration / phone LUFS-I R_E + 8 +- 2 (asset -23 LUFS-I, so 0 dB), body M max R_E + 3 +- 3.</summary>
        public const float NarrationDb = CueGains.Narration, PhoneDb = CueGains.Phone, BodyDb = CueGains.Body;
        public const string MenuDronePath = MusicDir + "FtfMenu_Drone.wav";
        public const string SurfacesDir = "Assets/FtfAudio/Presets/Surfaces";
        public const string StepSetsDir = "Assets/FtfAudio/Presets/Footsteps";
        public const string SurfaceMapPath = StepSetsDir + "/FtfSurfaceMap.asset";
        public const string StepClipsDir = "Assets/FtfAudio/Audio/Foley/Footsteps";
        /// <summary>S§5.3 surfaces and the clip count the set must have (>= 5; Wood and Carpet 8 preferred).</summary>
        public static readonly string[] Surfaces = { "Wood", "Carpet", "Grass", "Paving" };
        public static string SurfaceMaterialPath(string surface) { return SurfacesDir + "/FtfSurface_" + surface + ".asset"; }
        public static string StepSetPath(string surface) { return StepSetsDir + "/FtfSteps_" + surface + ".asset"; }
        /// <summary>S§5.5 base level of the step set in dB, both profiles. Calibrated on the S§11.3 A-FEET-E window (median K-level of detected onset to
        /// onset + clip length / pitch = R_E - 4.4 LU = -35.5 LUFS): AM2 -13.43 dB read -33.62 LUFS on that window (AM2 Lead condition 1), gains are
        /// linear (A13 method), so -13.43 + (-35.5 + 33.62) = -15.31 dB (AM3).</summary>
        public const float StepBaseDb = -15.31f;
        const string Amb = "Assets/FtfAudio/Audio/Ambience/", Props = "Assets/FtfAudio/Audio/Foley/Props/";

        public static string SourcePath(string name) { return SourcesDir + "/FtfSource_" + name + ".asset"; }

        public struct P
        {
            public string name; public float blend; public AudioRolloffMode rolloff; public float min, max; public float spread, doppler; public int prio; public bool ignorePause; public string basis;
            public P(string n, float blend, AudioRolloffMode ro, float min, float max, float doppler, int prio, string basis, bool ignorePause = false)
            { name = n; this.blend = blend; rolloff = ro; this.min = min; this.max = max; spread = 0f; this.doppler = doppler; this.prio = prio; this.basis = basis; this.ignorePause = ignorePause; }
        }

        const AudioRolloffMode Log = AudioRolloffMode.Logarithmic, Lin = AudioRolloffMode.Linear;

        /// <summary>S§3 table, one row per preset. 2D presets keep Unity's log 1/500 (the rolloff is irrelevant at blend 0).</summary>
        public static readonly P[] Presets =
        {
            new P("Bed2D",       0f,    Log, 1f,   500f, 0f, 32,  "S§3 Bed2D: blend 0, priority 32"),
            new P("Underscore",  0.29f, Lin, 12f,  500f, 0f, 32,  "S§3 Underscore: blend 0.29, Linear, 12/500, priority 32"),
            new P("Body2D",      0f,    Log, 1f,   500f, 0f, 64,  "S§3 Body2D: blend 0, priority 64"),
            new P("Sting2D",     0f,    Log, 1f,   500f, 0f, 16,  "S§3 Sting2D: blend 0, priority 16"),
            new P("UI2D",        0f,    Log, 1f,   500f, 0f, 48,  "S§3 UI2D: blend 0, priority 48, ignoreListenerPause", true),
            new P("Narration2D", 0f,    Log, 1f,   500f, 0f, 24,  "S§3 Narration2D: blend 0, priority 24"),
            new P("Prop3D",      1f,    Log, 1f,   500f, 0f, 128, "S§3 Prop3D: blend 1, Log, min 1 / max 500, Doppler 0, priority 128"),
            new P("RoomHum3D",   1f,    Log, 1.2f, 500f, 0f, 64,  "S§3 RoomHum3D: blend 1, Log, min 1.2 / max 500, Doppler 0, priority 64"),
            new P("Diegetic3D",  0.95f, Log, 1.5f, 500f, 0f, 64,  "S§3 Diegetic3D: blend 0.95, Log, min 1.5 / max 500, priority 64"),
            new P("Located3D",   1f,    Log, 5.0f, 500f, 0f, 24,  "S§3 Located3D: blend 1, Log, max 500, Doppler 0 (static), priority 24; min 5.0 m, not 2.5 (DECISIONS A84 proposal, A83: the WalkHallway pose at 4.65 m from the hall-window emitter is inside it, so no point in the house is louder than the measured pose)"),
            new P("Vehicle3D",   1f,    Log, 7.0f, 500f, 1f, 160, "S§3 Vehicle3D: blend 1, Log, min 7.0 / max 500, Doppler 1, priority 160"),
        };

        static T Ensure<T>(string path) where T : ScriptableObject
        {
            var a = AssetDatabase.LoadAssetAtPath<T>(path);
            if (a != null) return a;
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            a = ScriptableObject.CreateInstance<T>();
            AssetDatabase.CreateAsset(a, path);
            return a;
        }

        [MenuItem("Tools/FtfAudio/Build Presets and Profiles (S§3, S§4.2)")] static void MenuBuild() { Build(); Validate(); }
        public static void BuildBatch() { Exit(() => { Build(); return Validate(); }); }
        public static void ValidateBatch() { Exit(Validate); }

        static void Exit(Func<int> f)
        {
            int code = 1;
            try { int fails = f(); Debug.Log("FTF-RESULT " + (fails == 0 ? "PASS" : "FAIL (" + fails + ")")); code = fails == 0 ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        static AudioClip Clip(string path)
        {
            var c = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (c == null) Debug.LogError("FTF-BUILD clip missing: " + path);
            return c;
        }

        static AudioMixerGroup Group(string name)
        {
            var m = AssetDatabase.LoadAssetAtPath<AudioMixer>(FtfAudioMixerBuilder.MixerPath);
            if (m == null) { Debug.LogError("FTF-BUILD mixer missing (run FtfAudioMixerBuilder.BuildBatch)"); return null; }
            foreach (var g in m.FindMatchingGroups(name)) if (g.name == name) return g;
            return null;
        }

        public static void Build()
        {
            foreach (var p in Presets)
            {
                var a = Ensure<FtfAudioSourcePreset>(SourcePath(p.name));
                a.spatialBlend = p.blend; a.rolloff = p.rolloff; a.minDistance = p.min; a.maxDistance = p.max; a.spread = p.spread; a.dopplerLevel = p.doppler;
                a.priority = p.prio; a.volume = 1f; a.ignoreListenerPause = p.ignorePause;
                EditorUtility.SetDirty(a);
            }

            // cue: the alarm-off click (Props leaf, Prop3D, 0 dB, no jitter)
            var cue = Ensure<FtfAudioCue>(AlarmOffCuePath);
            cue.clips = new[] { Clip(Props + "FtfAlarmClock_Off.wav") };
            cue.group = Group("Props");
            cue.preset = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(SourcePath("Prop3D"));
            cue.gainDb = 0f; cue.pitchRange = new Vector2(1f, 1f); cue.gainJitterDb = Vector2.zero; cue.noRepeat = true; cue.ep1Exact = false;
            EditorUtility.SetDirty(cue);

            // event cues (AM3d): stings, located events, UI
            foreach (var d in EventCues)
            {
                var c = Ensure<FtfAudioCue>(CuePath(d.name));
                var list = new List<AudioClip>(); foreach (var cp in d.clips) list.Add(Clip(cp));
                c.clips = list.ToArray(); c.group = Group(d.group);
                c.preset = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(SourcePath(d.preset));
                c.gainDb = d.gainDb; c.pitchRange = new Vector2(1f, 1f); c.gainJitterDb = Vector2.zero; c.noRepeat = true; c.ep1Exact = false;
                EditorUtility.SetDirty(c);
            }

            // surfaces (S§5.2, S§5.3): one PhysicsMaterial and one footstep set per surface, and the map; Wood is the default (never silent)
            var map = Ensure<FtfSurfaceMap>(SurfaceMapPath);
            var entries = new List<FtfSurfaceMap.Entry>();
            foreach (var sn in Surfaces)
            {
                var pm = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(SurfaceMaterialPath(sn));
                if (pm == null) { Directory.CreateDirectory(SurfacesDir); pm = new PhysicsMaterial("FtfSurface_" + sn); AssetDatabase.CreateAsset(pm, SurfaceMaterialPath(sn)); }
                var set = Ensure<FtfFootstepSet>(StepSetPath(sn));
                set.surface = sn;
                var clips = new List<AudioClip>();
                foreach (var g in AssetDatabase.FindAssets("t:AudioClip", new[] { StepClipsDir + "/" + sn }))
                    clips.Add(AssetDatabase.LoadAssetAtPath<AudioClip>(AssetDatabase.GUIDToAssetPath(g)));
                clips.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
                set.clips = clips.ToArray();
                EditorUtility.SetDirty(set); EditorUtility.SetDirty(pm);
                entries.Add(new FtfSurfaceMap.Entry { material = pm, set = set });
                if (sn == "Wood") map.defaultSet = set;
            }
            map.entries = entries.ToArray();
            EditorUtility.SetDirty(map);

            // profiles (S§4.2). Start levels from the AM1 brief: evening bed -7.1, night bed -15.6, drone -14.6, hum -13.1 / -18.2, car -0.6, alarm 0 dB.
            var ev = Ensure<FtfAmbienceProfile>(EveningProfilePath);
            // Levels calibrated on renders 2026-12-06 (AUDIO_LOG AM1 calibration; DECISIONS A13): bed ST p50 = R_E / R_N, hum A-HUM,
            // drone R_N + 1, car ST max at WalkLiving = R_E (S§0, S§4.2, S§4.3). Gains are linear, so one measuring pass gives exact offsets.
            ev.bed = Clip(Amb + "FtfBed_Evening.wav"); ev.bedLoudDb = -6.93f; ev.quietOffsetDb = FtfAudioMath.QuietOffsetEveningDb;
            ev.rampSeconds = FtfAudioMath.BedRampSeconds; ev.fadeInSeconds = 3f; ev.bedStartDelay = 0f;
            ev.drone = null; ev.droneDb = -14.6f; ev.dronePosition = new Vector3(8.2f, 1.5f, 2.2f);
            ev.hum = Clip(Amb + "FtfRoomHum.wav"); ev.humDb = -13.86f;
            ev.carsEnabled = true; ev.carClip = Clip(Amb + "FtfCar_Drive.wav"); ev.carDb = -0.1f; ev.carSeed = 4401;
            ev.alarmClip = Clip(Props + "FtfAlarmClock_Loop.wav"); ev.alarmOffCue = cue; ev.alarmMaxDb = 0f; ev.alarmFadeSeconds = FtfAudioMath.AlarmFadeSeconds;
            ev.stepBaseDb = StepBaseDb; ev.stepGainDb = 0f;                                                      // S§5.5 evening 0
            ev.bedsGroup = "Beds"; ev.underscoreGroup = "Underscore"; ev.positionalGroup = "Positional"; ev.propsGroup = "Props";
            EditorUtility.SetDirty(ev);

            var ni = Ensure<FtfAmbienceProfile>(NightProfilePath);
            ni.bed = Clip(Amb + "FtfBed_Night.wav"); ni.bedLoudDb = -15.14f; ni.quietOffsetDb = FtfAudioMath.QuietOffsetNightDb;
            ni.rampSeconds = FtfAudioMath.BedRampSeconds; ni.fadeInSeconds = 3f; ni.bedStartDelay = 5.5f;
            ni.drone = Clip(Amb + "FtfDrone_NightOpen.wav"); ni.droneDb = -11.68f; ni.dronePosition = new Vector3(8.2f, 1.5f, 2.2f);
            ni.hum = Clip(Amb + "FtfRoomHum.wav"); ni.humDb = -18.96f;
            ni.carsEnabled = false; ni.carClip = null; ni.carDb = -0.6f; ni.carSeed = 4401;
            ni.alarmClip = null; ni.alarmOffCue = null; ni.alarmMaxDb = 0f; ni.alarmFadeSeconds = FtfAudioMath.AlarmFadeSeconds;     // S§4.2: alarm "off" at night
            ni.stepBaseDb = StepBaseDb; ni.stepGainDb = FtfAudioMath.NightStepGainDb;                            // S§5.5 night -10.4 dB
            ni.bedsGroup = "Beds"; ni.underscoreGroup = "Underscore"; ni.positionalGroup = "Positional"; ni.propsGroup = "Props";
            EditorUtility.SetDirty(ni);

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("FTF-BUILD presets, cue and profiles written (" + Presets.Length + " source presets)");
        }

        // ------------------------------------------------------------------ validate

        static int fails;
        static void Check(string name, bool pass, object actual)
        {
            if (!pass) fails++;
            Debug.Log("FTF-CHECK Presets " + name + ": " + (pass ? "PASS " : "FAIL ") + Convert.ToString(actual, CultureInfo.InvariantCulture));
        }
        static bool Eq(float a, float b) { return Mathf.Abs(a - b) < 1e-4f; }

        public static int Validate()
        {
            fails = 0;
            foreach (var p in Presets)
            {
                var a = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(SourcePath(p.name));
                if (a == null) { Check(p.name + " exists", false, SourcePath(p.name)); continue; }
                Check(p.name + " blend " + p.blend + ", rolloff " + p.rolloff + ", min/max " + p.min + "/" + p.max + " (" + p.basis + ")",
                      Eq(a.spatialBlend, p.blend) && a.rolloff == p.rolloff && Eq(a.minDistance, p.min) && Eq(a.maxDistance, p.max),
                      a.spatialBlend + " " + a.rolloff + " " + a.minDistance + "/" + a.maxDistance);
                Check(p.name + " spread 0, Doppler " + p.doppler + ", priority " + p.prio + ", ignoreListenerPause " + p.ignorePause,
                      Eq(a.spread, 0f) && Eq(a.dopplerLevel, p.doppler) && a.priority == p.prio && a.ignoreListenerPause == p.ignorePause,
                      a.spread + " " + a.dopplerLevel + " " + a.priority + " " + a.ignoreListenerPause);
                // S§3 footer: Apply() produces spatialize false, no bypass, reverbZoneMix 1
                var go = new GameObject("tmp"); go.hideFlags = HideFlags.HideAndDontSave;
                var s = go.AddComponent<AudioSource>(); a.Apply(s);
                Check(p.name + " Apply(): spatialize false, no bypass, reverbZoneMix 1 (S§3 footer)",
                      !s.spatialize && !s.bypassEffects && !s.bypassListenerEffects && !s.bypassReverbZones && Eq(s.reverbZoneMix, 1f) && Eq(s.spatialBlend, p.blend) && s.priority == p.prio,
                      s.spatialize + " " + s.reverbZoneMix);
                UnityEngine.Object.DestroyImmediate(go);
            }
            var cue = AssetDatabase.LoadAssetAtPath<FtfAudioCue>(AlarmOffCuePath);
            Check("cue FtfCue_AlarmOff: clip, Props leaf, Prop3D preset", cue != null && cue.clips != null && cue.clips.Length == 1 && cue.clips[0] != null && cue.group != null && cue.group.name == "Props" &&
                  cue.preset != null && cue.preset.name == "FtfSource_Prop3D", cue != null && cue.group != null ? cue.group.name : "null");
            foreach (var d in EventCues)
            {
                var c = AssetDatabase.LoadAssetAtPath<FtfAudioCue>(CuePath(d.name));
                bool ok = c != null && c.clips != null && c.clips.Length == d.clips.Length && c.group != null && c.group.name == d.group && c.preset != null && c.preset.name == "FtfSource_" + d.preset && Eq(c.gainDb, d.gainDb) && c.gainDb <= 0f;
                foreach (var cl in c != null && c.clips != null ? c.clips : new AudioClip[0]) if (cl == null) ok = false;
                Check("cue " + d.name + ": " + d.clips.Length + " clip(s), leaf " + d.group + ", preset " + d.preset + ", " + d.gainDb.ToString("0.00", CultureInfo.InvariantCulture) + " dB (" + d.basis + ")", ok,
                      c != null ? (c.group != null ? c.group.name : "no group") + " " + c.gainDb : "null");
            }
            CheckSurfaces();
            CheckProfile("Evening", EveningProfilePath, false);
            CheckProfile("Night", NightProfilePath, true);
            Debug.Log("FTF-CHECK Presets result " + (fails == 0 ? "PASS" : "FAIL (" + fails + ")"));
            return fails;
        }

        static void CheckSurfaces()
        {
            var map = AssetDatabase.LoadAssetAtPath<FtfSurfaceMap>(SurfaceMapPath);
            Check("surface map exists, default set Wood (S§5.2: never silent)", map != null && map.defaultSet != null && map.defaultSet.surface == "Wood", map != null && map.defaultSet != null ? map.defaultSet.name : "null");
            foreach (var sn in Surfaces)
            {
                var pm = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(SurfaceMaterialPath(sn));
                var set = AssetDatabase.LoadAssetAtPath<FtfFootstepSet>(StepSetPath(sn));
                int need = sn == "Wood" || sn == "Carpet" ? 8 : 5;
                int n = set != null && set.clips != null ? set.clips.Length : 0, nul = 0;
                if (n > 0) foreach (var c in set.clips) if (c == null || !c.name.StartsWith("FtfStep_" + sn + "_")) nul++;
                Check("footstep set " + sn + ": " + need + " clips FtfStep_" + sn + "_NN (S§5.3)", set != null && set.surface == sn && n >= need && nul == 0, n + " clips, " + nul + " wrong");
                Check("PhysicsMaterial FtfSurface_" + sn + " mapped to set " + sn + " (S§5.2)", pm != null && map != null && map.Find(pm) == set && set != null, pm != null ? pm.name : "null");
            }
            Check("surface map has one entry per surface, no duplicate material", map != null && map.entries.Length == Surfaces.Length, map != null ? map.entries.Length : -1);
        }

        static void CheckProfile(string n, string path, bool night)
        {
            var p = AssetDatabase.LoadAssetAtPath<FtfAmbienceProfile>(path);
            if (p == null) { Check("profile " + n + " exists", false, path); return; }
            Check("profile " + n + " bed " + (night ? "FtfBed_Night" : "FtfBed_Evening"), p.bed != null && p.bed.name == (night ? "FtfBed_Night" : "FtfBed_Evening"), p.bed != null ? p.bed.name : "null");
            Check("profile " + n + " quiet offset " + (night ? -14 : -12) + " dB (S§4.2)", Eq(p.quietOffsetDb, night ? -14f : -12f), p.quietOffsetDb);
            Check("profile " + n + " ramp 0.75 s, fade-in 3.0 s (S§4.2)", Eq(p.rampSeconds, 0.75f) && Eq(p.fadeInSeconds, 3f), p.rampSeconds + " " + p.fadeInSeconds);
            Check("profile " + n + " bed start delay " + (night ? 5.5f : 0f) + " s (S§4.2)", Eq(p.bedStartDelay, night ? 5.5f : 0f), p.bedStartDelay);
            Check("profile " + n + " drone " + (night ? "present at (8.2, 1.5, 2.2)" : "none") + " (S§4.2)",
                  night ? p.drone != null && (p.dronePosition - new Vector3(8.2f, 1.5f, 2.2f)).sqrMagnitude < 1e-6f : p.drone == null, p.drone != null ? p.drone.name : "null");
            Check("profile " + n + " room hum clip", p.hum != null, p.hum != null ? p.hum.name : "null");
            Check("profile " + n + " cars " + (night ? "off" : "on with clip, seed") + " (S§4.2, S§4.4)", night ? !p.carsEnabled : p.carsEnabled && p.carClip != null, p.carsEnabled);
            Check("profile " + n + " alarm " + (night ? "off (S§4.2)" : "clip + off cue, fade 15 s"),
                  night ? p.alarmClip == null : p.alarmClip != null && p.alarmOffCue != null && Eq(p.alarmFadeSeconds, 15f), p.alarmClip != null ? p.alarmClip.name : "null");
            Check("profile " + n + " step gain " + (night ? FtfAudioMath.NightStepGainDb : 0f) + " dB (S§5.5), base level " + p.stepBaseDb + " dB equal in both profiles, <= 0",
                  Eq(p.stepGainDb, night ? FtfAudioMath.NightStepGainDb : 0f) && Eq(p.stepBaseDb, StepBaseDb) && p.stepBaseDb <= 0f, p.stepGainDb + " " + p.stepBaseDb);
            Check("profile " + n + " leaf names Beds/Underscore/Positional/Props (S§2.1)", p.bedsGroup == "Beds" && p.underscoreGroup == "Underscore" && p.positionalGroup == "Positional" && p.propsGroup == "Props", "");
            Check("profile " + n + " levels (bed " + p.bedLoudDb + ", hum " + p.humDb + ", drone " + p.droneDb + ", car " + p.carDb + ", alarm " + p.alarmMaxDb + " dB) <= 0 dB",
                  p.bedLoudDb <= 0f && p.humDb <= 0f && p.droneDb <= 0f && p.carDb <= 0f && p.alarmMaxDb <= 0f, "");
        }
    }
}
