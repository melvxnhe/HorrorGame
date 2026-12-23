// IwWorldBuilder.Town.cs  -  the town sound layer of a world scene (phase T, Design/TownAudio/PLAN.md): builds
//   IwatsukiRuntime/Audio/Town      IwTownSoundscape (profile, FtfAudioRoot, IwTimeOfDay, Bed2D preset, the scene's one listener)
//     Bell_<em_bell>                anchor at the layout `bell` emitter (the soundscape adds its 3D source at run time)
//     Hotspot_<em_cicadas_*>        one anchor per layout `cicadas` emitter (at most MaxHotspots, PLAN voice budget)
// and the profile asset Assets/Iwatsuki/Audio/Town/IwTownSoundProfile.asset from town_sound.json. Generator code only, idempotent: the
// Town object is rebuilt with IwatsukiRuntime, the profile asset is overwritten in place (same GUID, so scenes keep their reference).
// No AudioListener is added (audio rule 3); no reverb, spatializer or occlusion (audio rule 8).
//
// town_sound.json schema (version 1). Times are "HH:MM" strings (or numbers = minutes since midnight); dB are source gains (dBFS of the clip);
// clip fields are asset paths (a missing file = FTF-CHECK FAIL line, the build still finishes; null / "" = no clip, no FAIL):
//   version          int (1)
//   placeholder      bool: true while the numbers are placeholders (research R1 pending); the console `town` shows it
//   note             string
//   global           {gain_slew_db_per_second, scene_fade_in_seconds, fade_in_from_db, indoor_db, indoor_ramp_seconds, event_fade_out_seconds, jump_threshold_minutes, update_hz, silence_below_db, max_bed_voices}
//   hotspots         {db (relative to the species bed level), min_distance, max_distance (m), cull_fade_start (0..1 of max)}
//   species          [{id, name, clips: [path, ...], hotspot_clip: path | null, base_db, scene_db: {evening, night, day},
//                      at_hotspots: bool, hotspot_db (optional, extra dB at hotspots, default 0), activity: [[time, dB offset], ...]}]   activity: linear in dB, wraps at 24:00, <= -80 = silent
//   bell             {clip, times: [time, ...], db, min_distance, max_distance}
//   chime            {clip, times: [time, ...], db}   (one list: the game date is always 15 August)
//   hums             [{id, clip, db, min_distance, max_distance}]   machines in the street; id = kind of the layout emitters they stand at (FR-413)
//   hush             {enabled, species, chance, rest_seconds, fade_out_seconds, quiet_seconds: [min, max], fade_in_seconds, places: [{x, z, radius}]}   (FR-418)
// Missing keys keep the IwTownSoundProfile defaults. Profile only: Iwatsuki.EditorTools.IwWorldBuilder.BuildTownProfileBatch.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;
using AudioPresets = FtfAudio.EditorTools.FtfAudioPresetBuilder;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string TownAudioDir = "Assets/Iwatsuki/Audio/Town";
        public const string TownJsonPath = TownAudioDir + "/town_sound.json";
        public const string TownProfilePath = TownAudioDir + "/IwTownSoundProfile.asset";
        public const string TownObjectName = "Town";
        /// <summary>Hotspot sources at most (PLAN performance rules: 4 beds + 2 hotspots + 1 event = 7 voices).</summary>
        public const int MaxTownHotspots = 2;

        [MenuItem("Tools/Iwatsuki/Build Town Sound Profile")] static void TownProfileMenu() { BuildTownProfile(new Result()); AssetDatabase.SaveAssets(); }

        /// <summary>Batch: rebuilds only the profile asset from the JSON (scenes keep their reference). Exit 0 when no FAIL line was written.</summary>
        public static void BuildTownProfileBatch()
        {
            int code = 1;
            try { var r = new Result(); var p = BuildTownProfile(r); AssetDatabase.SaveAssets(); code = p != null && r.fails == 0 ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        /// <summary>Batch (DECISIONS T-11): replaces only IwatsukiRuntime/Audio/Town in the three baked world scenes, with the same BuildTown
        /// the full build uses, so the town layer can be updated without a rebuild and the 10-15 min bakes. Generator code, idempotent.
        /// Exit 0 when no FAIL line was written.</summary>
        public static void PatchTownBatch() { RunBatch(() => IwWorldConfig.All.Select(PatchTown).ToList().All(ok => ok)); }

        static bool PatchTown(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN town patch: scene missing, skipped: " + path); return true; }
            var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
            var res = new Result();
            var L = IwLayout.Load();
            GameObject rt = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "IwatsukiRuntime");
            Check(res, "town patch " + ts.name + ": IwatsukiRuntime present", rt != null, scene.name);
            if (rt == null) return false;
            var audio = rt.transform.Find("Audio");
            var al = rt.transform.Find("AudioListener");
            var tod = rt.GetComponentInChildren<IwTimeOfDay>(true);
            var audioRoot = audio != null ? audio.GetComponent<FtfAudioRoot>() : null;
            Check(res, "town patch " + ts.name + ": Audio, AudioListener, IwTimeOfDay present", audio != null && al != null && tod != null && audioRoot != null,
                  (audio != null) + "/" + (al != null) + "/" + (tod != null) + "/" + (audioRoot != null));
            if (audio == null || al == null || audioRoot == null) return false;
            for (int i = audio.childCount - 1; i >= 0; i--) if (audio.GetChild(i).name == TownObjectName) UnityEngine.Object.DestroyImmediate(audio.GetChild(i).gameObject);
            BuildTown(res, audio, ts, L, audioRoot, tod, al);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD town patch " + ts.name + ": done, " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        static void BuildTown(Result res, Transform audioParent, IwTimeSet ts, IwLayout L, FtfAudioRoot audioRoot, IwTimeOfDay tod, Transform listener)
        {
            var profile = BuildTownProfile(res);
            var town = new GameObject(TownObjectName); town.transform.SetParent(audioParent, false);
            var sc = town.AddComponent<IwTownSoundscape>();
            sc.profile = profile; sc.audioRoot = audioRoot; sc.timeOfDay = tod; sc.listener = listener;
            sc.bedPreset = SrcPreset(res, "Bed2D");
            sc.ambience = audioParent.GetComponentInChildren<FtfAmbienceController>(true);      // the bed, lowered inside buildings (FR-58)
            Check(res, "town: the ambience bed is wired", sc.ambience != null, sc.ambience != null ? sc.ambience.name : "none under " + audioParent.name);
            sc.bedsGroup = "Beds"; sc.positionalGroup = "Positional"; sc.seed = 1;

            var bells = L.EmittersOf("bell");
            if (bells.Count == 0) Warn(res, "town: layout has no `bell` emitter: no bell");
            else
            {
                if (bells.Count > 1) Warn(res, "town: " + bells.Count + " `bell` emitters, using " + bells[0].id);
                var b = bells[0];
                var go = new GameObject("Bell_" + b.id); go.transform.SetParent(town.transform, false); go.transform.position = b.pos;
                sc.bellAnchor = go.transform;
                // the layout's `times` are the bell's placeholder source; the JSON decides, a difference is worth a look
                if (profile != null && b.times.Count > 0)
                {
                    var lt = b.times.Select(t => { float m; return IwTownClock.TryParse(t, out m) ? m : -1f; }).OrderBy(x => x).ToArray();
                    var pt = (profile.bellTimes ?? new float[0]).OrderBy(x => x).ToArray();
                    if (!lt.SequenceEqual(pt)) Warn(res, "town: bell times in town_sound.json (" + string.Join(" ", pt.Select(x => IwTownClock.Format(x)).ToArray()) + ") differ from the layout emitter " + b.id + " (" + string.Join(" ", b.times.ToArray()) + ")");
                }
            }

            var cic = L.EmittersOf("cicadas");
            if (cic.Count == 0) Warn(res, "town: layout has no `cicadas` emitters: no hotspots");
            if (cic.Count > MaxTownHotspots) Warn(res, "town: " + cic.Count + " `cicadas` emitters, only the first " + MaxTownHotspots + " get a hotspot (voice budget)");
            var anchors = new List<Transform>();
            foreach (var e in cic.Take(MaxTownHotspots))
            {
                var go = new GameObject("Hotspot_" + e.id); go.transform.SetParent(town.transform, false); go.transform.position = e.pos;
                anchors.Add(go.transform);
            }
            sc.hotspotAnchors = anchors.ToArray();

            int voices = IwTownSoundscape.PlannedMaxVoices(profile, anchors.Count);
            Check(res, "town voices <= " + IwTownSoundscape.MaxVoices, voices <= IwTownSoundscape.MaxVoices, voices + " (beds + " + anchors.Count + " hotspots + 1 event)");
            Check(res, "town mixer groups Beds / Positional", audioRoot != null && audioRoot.Group("Beds") != null && audioRoot.Group("Positional") != null,
                  audioRoot == null || audioRoot.mixer == null ? "no mixer" : "found");
            Debug.Log("FTF-BUILD town: soundscape " + ts.name + ", " + (profile != null && profile.species != null ? profile.species.Length : 0) + " species, " + anchors.Count + " hotspots, bell " +
                      (sc.bellAnchor != null ? V(sc.bellAnchor.position) : "none") + (profile != null && profile.placeholder ? " [placeholder data]" : ""));
        }

        /// <summary>Creates or overwrites the profile asset from town_sound.json. A missing or unreadable JSON is a FAIL; the profile then
        /// keeps its current (or default) values so the scene still builds.</summary>
        static IwTownSoundProfile BuildTownProfile(Result res)
        {
            Directory.CreateDirectory(TownAudioDir);
            var p = AssetDatabase.LoadAssetAtPath<IwTownSoundProfile>(TownProfilePath);
            bool isNew = p == null;
            if (isNew) p = ScriptableObject.CreateInstance<IwTownSoundProfile>();

            Dictionary<string, object> root = null;
            try { if (File.Exists(TownJsonPath)) root = J.O(IwJson.Parse(File.ReadAllText(TownJsonPath))); }
            catch (Exception e) { Check(res, "town json readable", false, TownJsonPath + ": " + e.Message); }
            if (root == null) { if (!File.Exists(TownJsonPath)) Check(res, "town json readable", false, TownJsonPath + " missing"); }
            else
            {
                Check(res, "town json readable", true, TownJsonPath + " version " + J.I(root, "version"));
                FillTownProfile(res, p, root);
            }

            if (isNew) AssetDatabase.CreateAsset(p, TownProfilePath); else EditorUtility.SetDirty(p);
            return p;
        }

        /// <summary>True when the profile asset holds what town_sound.json and the layout say now (FR-412: new hours in the JSON are not heard
        /// before BuildTownProfileBatch has run).</summary>
        public static bool TownProfileCurrent()
        {
            var asset = AssetDatabase.LoadAssetAtPath<IwTownSoundProfile>(TownProfilePath); if (asset == null || !File.Exists(TownJsonPath)) return false;
            var p = ScriptableObject.CreateInstance<IwTownSoundProfile>();
            try { p.name = asset.name; FillTownProfile(new Result(), p, J.O(IwJson.Parse(File.ReadAllText(TownJsonPath)))); return EditorJsonUtility.ToJson(p) == EditorJsonUtility.ToJson(asset); }
            finally { UnityEngine.Object.DestroyImmediate(p); }
        }

        static void FillTownProfile(Result res, IwTownSoundProfile p, Dictionary<string, object> root)
        {
            p.placeholder = J.B(root, "placeholder", true);
            p.note = J.S(root, "note", "");
            var g = J.O(root, "global");
            if (g != null)
            {
                p.gainSlewDbPerSecond = J.F(g, "gain_slew_db_per_second", 20f);
                p.sceneFadeInSeconds = J.F(g, "scene_fade_in_seconds", 3f);
                p.fadeInFromDb = J.F(g, "fade_in_from_db", -40f);
                p.indoorDb = J.F(g, "indoor_db", -14f);
                p.indoorRampSeconds = J.F(g, "indoor_ramp_seconds", 0.75f);
                p.eventFadeOutSeconds = J.F(g, "event_fade_out_seconds", p.eventFadeOutSeconds);
                p.jumpThresholdMinutes = J.F(g, "jump_threshold_minutes", p.jumpThresholdMinutes);
                p.updateHz = J.F(g, "update_hz", p.updateHz);
                p.silenceBelowDb = J.F(g, "silence_below_db", p.silenceBelowDb);
                p.maxBedVoices = J.I(g, "max_bed_voices", p.maxBedVoices);
            }
            var h = J.O(root, "hotspots");
            if (h != null)
            {
                p.hotspotDb = J.F(h, "db", p.hotspotDb);
                p.hotspotMinDistance = J.F(h, "min_distance", p.hotspotMinDistance);
                p.hotspotMaxDistance = J.F(h, "max_distance", p.hotspotMaxDistance);
                p.hotspotCullFadeStart = Mathf.Clamp01(J.F(h, "cull_fade_start", p.hotspotCullFadeStart));
            }

            var list = new List<IwTownSoundProfile.Species>();
            foreach (var o in J.A(root, "species") ?? new List<object>())
            {
                var d = J.O(o); if (d == null) continue;
                var s = new IwTownSoundProfile.Species();
                s.id = J.S(d, "id", "species" + list.Count);
                s.displayName = J.S(d, "name", "");
                var clips = new List<AudioClip>();
                foreach (var c in J.A(d, "clips") ?? new List<object>()) { var clip = TownClip(res, c as string, "species " + s.id); if (clip != null) clips.Add(clip); }
                s.clips = clips.ToArray();
                s.hotspotClip = TownClip(res, J.S(d, "hotspot_clip"), "species " + s.id + " hotspot");
                s.baseDb = J.F(d, "base_db", s.baseDb);
                var sd = J.O(d, "scene_db");
                if (sd != null) { s.eveningDb = J.F(sd, "evening"); s.nightDb = J.F(sd, "night"); s.dayDb = J.F(sd, "day"); }
                s.atHotspots = J.B(d, "at_hotspots", true);
                s.hotspotDb = J.F(d, "hotspot_db", 0f);
                var keys = new List<Vector2>();
                foreach (var k in J.A(d, "activity") ?? new List<object>())
                {
                    var kl = k as List<object>; float m;
                    if (kl == null || kl.Count < 2 || !TownMinutes(kl[0], out m)) { Warn(res, "town: species " + s.id + " has a bad activity key (want [\"HH:MM\", dB])"); continue; }
                    keys.Add(new Vector2(m, J.F(kl[1], IwTownSoundProfile.SilentDb)));
                }
                var sorted = keys.OrderBy(v => v.x).ToList();
                if (!sorted.SequenceEqual(keys)) Warn(res, "town: species " + s.id + " activity keys were not sorted by time (sorted now)");
                s.activity = sorted.ToArray();
                if (s.activity.Length == 0) Warn(res, "town: species " + s.id + " has no activity keys: it sings all day at base_db");
                list.Add(s);
            }
            p.species = list.ToArray();
            if (list.Select(x => x.id).Distinct().Count() != list.Count) Warn(res, "town: duplicate species ids");

            var b = J.O(root, "bell");
            if (b != null)
            {
                p.bellClip = TownClip(res, J.S(b, "clip"), "bell");
                p.bellTimes = TownTimes(res, J.A(b, "times"), "bell", p.bellTimes);
                p.bellDb = J.F(b, "db", p.bellDb);
                p.bellMinDistance = J.F(b, "min_distance", p.bellMinDistance);
                p.bellMaxDistance = J.F(b, "max_distance", p.bellMaxDistance);
            }
            var ch = J.O(root, "chime");
            if (ch != null)
            {
                p.chimeClip = TownClip(res, J.S(ch, "clip"), "chime");
                p.chimeTimes = TownTimes(res, J.A(ch, "times"), "chime", p.chimeTimes);
                p.chimeDb = J.F(ch, "db", p.chimeDb);
            }
            FillHums(res, p, J.A(root, "hums"));
            var q = J.O(root, "hush");
            if (q != null)
            {
                p.hushEnabled = J.B(q, "enabled", false); p.hushSpecies = J.S(q, "species", p.hushSpecies);
                p.hushChance = J.F(q, "chance", p.hushChance); p.hushRestSeconds = J.F(q, "rest_seconds", p.hushRestSeconds);
                p.hushFadeOut = J.F(q, "fade_out_seconds", p.hushFadeOut); p.hushFadeIn = J.F(q, "fade_in_seconds", p.hushFadeIn);
                var span = J.A(q, "quiet_seconds"); if (span != null && span.Count == 2) { p.hushQuietMin = J.F(span[0], p.hushQuietMin); p.hushQuietMax = J.F(span[1], p.hushQuietMax); }
                p.hushPlaces = (J.A(q, "places") ?? new List<object>()).Select(J.O).Where(o => o != null).Select(o => new Vector3(J.F(o, "x"), J.F(o, "z"), J.F(o, "radius", 12f))).ToArray();
            }
        }

        /// <summary>Kinds and levels from the JSON, places from the layout: the scenes need no rebuild when either changes.</summary>
        static void FillHums(Result res, IwTownSoundProfile p, List<object> list)
        {
            var L = IwLayout.Load();
            var kinds = new List<IwTownSoundProfile.Hum>(); var spots = new List<IwTownSoundProfile.HumSpot>();
            foreach (var d in (list ?? new List<object>()).Select(J.O))
            {
                if (d == null) continue;
                var h = new IwTownSoundProfile.Hum { id = J.S(d, "id", "") };
                h.clip = TownClip(res, J.S(d, "clip"), "hum " + h.id);
                h.db = J.F(d, "db", h.db); h.minDistance = J.F(d, "min_distance", h.minDistance); h.maxDistance = J.F(d, "max_distance", h.maxDistance);
                var at = L.EmittersOf(h.id);
                Check(res, "town hum " + h.id + ": emitters in the layout", at.Count > 0, at.Count);
                foreach (var e in at) spots.Add(new IwTownSoundProfile.HumSpot { id = e.id, hum = kinds.Count, pos = e.pos });
                kinds.Add(h);
            }
            p.hums = kinds.ToArray(); p.humSpots = spots.ToArray();
        }

        /// <summary>Loads a clip by asset path. Null / "" = no clip (silent, no line). A path that does not load = FTF-CHECK FAIL (the build continues).</summary>
        static AudioClip TownClip(Result res, string path, string what)
        {
            if (string.IsNullOrEmpty(path)) return null;
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            Check(res, "town clip " + what + " " + path, clip != null, clip != null ? clip.length.ToString("0.0", CultureInfo.InvariantCulture) + " s" : "missing (sound designer delivery pending?)");
            return clip;
        }

        static float[] TownTimes(Result res, List<object> list, string what, float[] fallback)
        {
            if (list == null) return fallback;
            var r = new List<float>();
            foreach (var o in list) { float m; if (TownMinutes(o, out m)) r.Add(m); else Warn(res, "town: bad " + what + " time " + o); }
            return r.OrderBy(x => x).ToArray();
        }

        /// <summary>"HH:MM" string or a number of minutes since midnight.</summary>
        static bool TownMinutes(object o, out float minutes)
        {
            minutes = 0f;
            if (o is string) return IwTownClock.TryParse((string)o, out minutes);
            if (o is double) { minutes = (float)(double)o; return minutes >= 0f && minutes <= IwTownClock.DayMinutes; }
            return false;
        }
    }
}
