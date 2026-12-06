// FtfAudioMixerBuilder.cs  -  builds Assets/FtfAudio/Mixer/FtfAudioMixer.mixer by code (S§2, generator rule) and validates it.
// Unity has no public API to author an AudioMixer; this uses the internal UnityEditor.Audio.AudioMixerController /
// AudioMixerGroupController / AudioMixerSnapshotController through reflection (checked in 6000.3.29f1: CreateMixerControllerAtPath,
// CreateNewGroup, AddChildToParent, AddGroupToCurrentView, CloneNewSnapshotFromTarget, SetValueForVolume, GetGUIDForVolume,
// exposedParameters). Risk S§14 R5; fallback FtfAudioBus with the same names if this ever breaks (DECISIONS A-rows).
// Layout (S§2.1): Master > Ambience(Beds, Underscore, Positional), Foley(Footsteps, Props), Voice(Narration, Diegetic, Body),
// Stingers(Stings2D, Located3D), UI, Music(MenuMusic, Score). No effects anywhere (S§2.1, A§ "no mixer effects": Ep 1 had none).
// Exposed (parents only; snapshots never touch them, S§2.1): MasterVol, AmbienceVol, FoleyVol, VoiceVol, StingersVol, UIVol, MusicVol.
// Snapshots (S§2.2, leaf volumes in dB, unlisted 0): Play (start), PreScare, Death, Menu.
// Idempotent: an existing mixer is kept (its GUIDs are referenced by cues and scenes) unless Rebuild is called; Validate always runs.
// Batch: FtfAudio.EditorTools.FtfAudioMixerBuilder.BuildBatch (build if missing + validate) / RebuildBatch / ValidateBatch.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using UnityEngine.Audio;

namespace FtfAudio.EditorTools
{
    public static class FtfAudioMixerBuilder
    {
        public const string MixerPath = "Assets/FtfAudio/Mixer/FtfAudioMixer.mixer";

        /// <summary>Parent group -> its leaves (S§2.1). A parent without leaves (UI) is itself the routing target.</summary>
        public static readonly (string parent, string exposed, string[] leaves)[] Layout =
        {
            ("Ambience", "AmbienceVol", new[] { "Beds", "Underscore", "Positional" }),
            ("Foley", "FoleyVol", new[] { "Footsteps", "Props" }),
            ("Voice", "VoiceVol", new[] { "Narration", "Diegetic", "Body" }),
            ("Stingers", "StingersVol", new[] { "Stings2D", "Located3D" }),
            ("UI", "UIVol", new string[0]),
            ("Music", "MusicVol", new[] { "MenuMusic", "Score" }),
        };
        public const string MasterExposed = "MasterVol";

        public static readonly string[] Snapshots = { "Play", "PreScare", "Death", "Menu" };

        /// <summary>Leaf volume per snapshot in dB (S§2.2); unlisted leaves 0 dB.</summary>
        public static float LeafDb(string snapshot, string leaf)
        {
            float v = LeafDbRaw(snapshot, leaf);
            if (v <= FtfAudioMath.SilentDb + 1f) return v;
            return leaf == "Stings2D" ? v + Stings2DMakeupDb : v;
        }

        /// <summary>Stings2D leaf make-up gain in every snapshot that leaves it audible (AM3 DECISIONS proposal): a mono 2D clip loses 3 dB
        /// per channel to the pan law (S§4.2 A-PAN, R§1), so the -1 dBTP asset sits at -4.2 dBTP in the render and an AudioSource cannot
        /// boost (volume cap 1). +3.0 dB gives the 2D stings back the headroom the assets were built with: TP stays <= -1 dBTP (S§11.3 A-TP).</summary>
        public const float Stings2DMakeupDb = 3.0f;

        // Located3D has no leaf make-up any more (AM4, DECISIONS A83 / A84 proposal): the +6.5 dB of A60 made up for the roll-off at the WalkHallway pose only, so inside the
        // 2.5 m minimum distance the night knock reached about +4.5 dBTP. The Located3D preset now has a 5.0 m minimum distance (the pose is inside it) and the cue gains set the level.

        static float LeafDbRaw(string snapshot, string leaf)
        {
            const float off = FtfAudioMath.SilentDb;
            switch (snapshot)
            {
                case "PreScare": return leaf == "Beds" || leaf == "Underscore" || leaf == "Positional" || leaf == "Located3D" ? off : 0f;
                case "Death": return leaf == "Beds" || leaf == "Underscore" || leaf == "Positional" || leaf == "Located3D" || leaf == "Footsteps" ? off : 0f;
                case "Menu": return leaf == "MenuMusic" || leaf == "UI" ? 0f : off;
                default: return 0f;
            }
        }

        static IEnumerable<string> AllLeaves()
        {
            foreach (var p in Layout) { if (p.leaves.Length == 0) yield return p.parent; else foreach (var l in p.leaves) yield return l; }
        }

        // ------------------------------------------------------------------ reflection helpers

        static readonly Assembly EditorAsm = typeof(Editor).Assembly;
        static Type T(string name)
        {
            var t = EditorAsm.GetType(name);
            if (t == null) foreach (var a in AppDomain.CurrentDomain.GetAssemblies()) { t = a.GetType(name); if (t != null) break; }
            if (t == null) throw new Exception("internal type not found: " + name + " (risk R5: use the FtfAudioBus fallback)");
            return t;
        }
        const BindingFlags Any = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
        static object Call(object target, string method, params object[] args)
        {
            var type = target as Type ?? target.GetType();
            var m = type.GetMethods(Any).FirstOrDefault(x => x.Name == method && x.GetParameters().Length == args.Length);
            if (m == null) throw new Exception("internal method not found: " + type.Name + "." + method + "/" + args.Length + " (risk R5)");
            return m.Invoke(target is Type ? null : target, args);
        }
        static object Get(object target, string prop)
        {
            var p = target.GetType().GetProperty(prop, Any);
            if (p == null) throw new Exception("internal property not found: " + target.GetType().Name + "." + prop + " (risk R5)");
            return p.GetValue(target);
        }
        static void Set(object target, string prop, object value)
        {
            var p = target.GetType().GetProperty(prop, Any);
            if (p == null) throw new Exception("internal property not found: " + target.GetType().Name + "." + prop + " (risk R5)");
            p.SetValue(target, value);
        }

        // ------------------------------------------------------------------ build

        [MenuItem("Tools/FtfAudio/Build Mixer (S§2)")] static void MenuBuild() { Build(false); Validate(); }
        [MenuItem("Tools/FtfAudio/Rebuild Mixer (new GUIDs!)")] static void MenuRebuild() { Build(true); Validate(); }

        public static void BuildBatch() { Exit(() => { Build(false); return Validate(); }); }
        public static void RebuildBatch() { Exit(() => { Build(true); return Validate(); }); }
        public static void ValidateBatch() { Exit(Validate); }

        static void Exit(Func<int> f)
        {
            int code = 1;
            try { int fails = f(); Debug.Log("FTF-RESULT " + (fails == 0 ? "PASS" : "FAIL (" + fails + ")")); code = fails == 0 ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        /// <summary>Creates the mixer if missing (or always with rebuild = true). Returns the AudioMixer.</summary>
        public static AudioMixer Build(bool rebuild)
        {
            var existing = AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath);
            if (existing != null && !rebuild) { Debug.Log("FTF-BUILD mixer exists, kept: " + MixerPath); SetLevels(existing); return existing; }
            if (existing != null) { AssetDatabase.DeleteAsset(MixerPath); Debug.Log("FTF-BUILD mixer deleted for rebuild"); }
            System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(MixerPath));

            var ctrlType = T("UnityEditor.Audio.AudioMixerController");
            var ctrl = Call(ctrlType, "CreateMixerControllerAtPath", MixerPath);
            var master = Get(ctrl, "masterGroup");

            var groups = new Dictionary<string, object> { { "Master", master } };
            foreach (var p in Layout)
            {
                var g = Call(ctrl, "CreateNewGroup", p.parent, false);
                Call(ctrl, "AddChildToParent", g, master);
                groups[p.parent] = g;
                foreach (var leaf in p.leaves)
                {
                    var l = Call(ctrl, "CreateNewGroup", leaf, false);
                    Call(ctrl, "AddChildToParent", l, g);
                    groups[leaf] = l;
                }
            }

            // one mixer-window view "View" with every group (the fresh controller has none; only the Editor window uses it)
            try
            {
                var viewType = T("UnityEditor.Audio.MixerGroupView");
                var guids = new List<GUID>();
                foreach (var g in groups.Values) guids.Add((GUID)Get(g, "groupID"));
                var view = Activator.CreateInstance(viewType);
                viewType.GetField("guids").SetValue(view, guids.ToArray());
                viewType.GetField("name").SetValue(view, "View");
                var views = Array.CreateInstance(viewType, 1); views.SetValue(view, 0);
                Set(ctrl, "views", views);
            }
            catch (Exception e) { Debug.LogWarning("FTF-BUILD mixer view not set (Editor window only): " + e.Message); }

            // snapshots: the default one becomes "Play"; clone it for the others, then set the leaf volumes
            var snaps = (Array)Get(ctrl, "snapshots");
            var play = snaps.GetValue(0);
            ((UnityEngine.Object)play).name = "Play";
            var snapByName = new Dictionary<string, object> { { "Play", play } };
            foreach (var sn in Snapshots.Skip(1))
            {
                Set(ctrl, "TargetSnapshot", play);
                Call(ctrl, "CloneNewSnapshotFromTarget", false);
                var s = Get(ctrl, "TargetSnapshot");
                ((UnityEngine.Object)s).name = sn;
                snapByName[sn] = s;
            }
            foreach (var kv in snapByName)
                foreach (var leaf in AllLeaves())
                {
                    float db = LeafDb(kv.Key, leaf);
                    Call(groups[leaf], "SetValueForVolume", ctrl, kv.Value, db);
                }
            Set(ctrl, "TargetSnapshot", play);
            Set(ctrl, "startSnapshot", play);

            // exposed volumes on the master and the six parents
            var expType = T("UnityEditor.Audio.ExposedAudioParameter");
            var list = new List<object>();
            void Expose(string group, string name)
            {
                var guid = Call(groups[group], "GetGUIDForVolume");
                var e = Activator.CreateInstance(expType);
                expType.GetField("guid").SetValue(e, guid);
                expType.GetField("name").SetValue(e, name);
                list.Add(e);
            }
            Expose("Master", MasterExposed);
            foreach (var p in Layout) Expose(p.parent, p.exposed);
            var arr = Array.CreateInstance(expType, list.Count);
            for (int i = 0; i < list.Count; i++) arr.SetValue(list[i], i);
            Set(ctrl, "exposedParameters", arr);

            EditorUtility.SetDirty((UnityEngine.Object)ctrl);
            foreach (var g in groups.Values) EditorUtility.SetDirty((UnityEngine.Object)g);
            foreach (var s in snapByName.Values) EditorUtility.SetDirty((UnityEngine.Object)s);
            AssetDatabase.SaveAssets();
            AssetDatabase.ImportAsset(MixerPath, ImportAssetOptions.ForceUpdate);
            Debug.Log("FTF-BUILD mixer created " + MixerPath + " (" + groups.Count + " groups, " + snapByName.Count + " snapshots, " + list.Count + " exposed)");
            return AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath);
        }

        /// <summary>Sets every leaf volume of every snapshot of an existing mixer to LeafDb (idempotent, keeps all GUIDs, so cues and scenes stay valid; AM4).</summary>
        static void SetLevels(AudioMixer mixer)
        {
            var ctrl = (object)mixer;
            var byName = new Dictionary<string, AudioMixerGroup>();
            foreach (var g in mixer.FindMatchingGroups("Master")) byName[g.name] = g;
            int changed = 0;
            foreach (var s in (Array)Get(ctrl, "snapshots"))
            {
                string sn = ((UnityEngine.Object)s).name;
                foreach (var leaf in AllLeaves())
                {
                    if (!byName.ContainsKey(leaf)) continue;
                    float want = LeafDb(sn, leaf), v = (float)Call(byName[leaf], "GetValueForVolume", ctrl, s);
                    if (Mathf.Abs(v - want) < 0.001f) continue;
                    Call(byName[leaf], "SetValueForVolume", ctrl, s, want);
                    EditorUtility.SetDirty((UnityEngine.Object)s); changed++;
                    Debug.Log("FTF-BUILD mixer snapshot " + sn + " leaf " + leaf + ": " + v.ToString("0.###", CultureInfo.InvariantCulture) + " -> " + want.ToString("0.###", CultureInfo.InvariantCulture) + " dB");
                }
            }
            if (changed > 0) { EditorUtility.SetDirty(mixer); AssetDatabase.SaveAssets(); }
            Debug.Log("FTF-BUILD mixer levels: " + changed + " leaf volume(s) changed");
        }

        // ------------------------------------------------------------------ validate (FTF-CHECK lines)

        static int fails;
        static void Check(string name, bool pass, object actual)
        {
            if (!pass) fails++;
            Debug.Log("FTF-CHECK Mixer." + name + ": " + (pass ? "PASS " : "FAIL ") + Convert.ToString(actual, CultureInfo.InvariantCulture));
        }

        /// <summary>Checks every group path, snapshot, leaf volume per snapshot, exposed name, and that no group carries an effect other
        /// than its Attenuation (S§2.1 "no effects anywhere"). Returns the number of failed checks.</summary>
        public static int Validate()
        {
            fails = 0;
            var mixer = AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath);
            Check("asset exists", mixer != null, MixerPath);
            if (mixer == null) return fails;
            Check("Master group", mixer.FindMatchingGroups("Master").Length >= 1, mixer.FindMatchingGroups("Master").Length);
            foreach (var p in Layout)
            {
                var pg = mixer.FindMatchingGroups("Master/" + p.parent);
                Check("group Master/" + p.parent, pg.Length >= 1 && pg[0].name == p.parent, pg.Length);
                foreach (var leaf in p.leaves)
                {
                    var lg = mixer.FindMatchingGroups("Master/" + p.parent + "/" + leaf);
                    Check("group Master/" + p.parent + "/" + leaf, lg.Length == 1 && lg[0].name == leaf, lg.Length);
                }
            }
            foreach (var sn in Snapshots) Check("snapshot " + sn, mixer.FindSnapshot(sn) != null && mixer.FindSnapshot(sn).name == sn, mixer.FindSnapshot(sn) != null);

            try
            {
                var ctrl = (object)mixer;
                var start = (UnityEngine.Object)Get(ctrl, "startSnapshot");
                Check("start snapshot = Play", start != null && start.name == "Play", start != null ? start.name : "null");
                var exposed = (Array)Get(ctrl, "exposedParameters");
                var names = new List<string>();
                foreach (var e in exposed) names.Add((string)e.GetType().GetField("name").GetValue(e));
                foreach (var want in new[] { MasterExposed }.Concat(Layout.Select(l => l.exposed)))
                    Check("exposed " + want, names.Contains(want), string.Join("|", names.ToArray()));
                Check("exposed count 7", names.Count == 7, names.Count);

                // leaf volumes per snapshot and no effects but Attenuation
                var all = mixer.FindMatchingGroups("Master");
                var byName = new Dictionary<string, AudioMixerGroup>();
                foreach (var g in all) byName[g.name] = g;
                var snaps = (Array)Get(ctrl, "snapshots");
                foreach (var s in snaps)
                {
                    string sn = ((UnityEngine.Object)s).name;
                    foreach (var leaf in AllLeaves())
                    {
                        if (!byName.ContainsKey(leaf)) continue;
                        float v = (float)Call(byName[leaf], "GetValueForVolume", ctrl, s);
                        float want = LeafDb(sn, leaf);
                        Check("snapshot " + sn + " leaf " + leaf + " = " + want.ToString(CultureInfo.InvariantCulture) + " dB", Mathf.Abs(v - want) < 0.01f, v);
                    }
                    foreach (var p in Layout)
                    {
                        if (!byName.ContainsKey(p.parent)) continue;
                        float v = (float)Call(byName[p.parent], "GetValueForVolume", ctrl, s);
                        Check("snapshot " + sn + " parent " + p.parent + " = 0 dB", Mathf.Abs(v) < 0.01f, v);
                    }
                }
                int effects = 0; var odd = new List<string>();
                foreach (var g in all)
                {
                    var fx = (Array)Get(g, "effects");
                    foreach (var e in fx) { effects++; string en = (string)Get(e, "effectName"); if (en != "Attenuation") odd.Add(g.name + ":" + en); }
                }
                Check("no effects but Attenuation (S§2.1)", odd.Count == 0, effects + " effects" + (odd.Count > 0 ? " " + string.Join(",", odd.ToArray()) : ""));
            }
            catch (Exception e) { Check("internal API readable (R5)", false, e.Message); }
            Debug.Log("FTF-CHECK Mixer result " + (fails == 0 ? "PASS" : "FAIL (" + fails + ")"));
            return fails;
        }
    }
}
