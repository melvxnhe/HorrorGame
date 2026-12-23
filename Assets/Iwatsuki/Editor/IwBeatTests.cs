// IwBeatTests.cs  -  edit-mode checks of the place beats (Living Iwatsuki M2, BUILD_PROMPT 6 gate): beats.json parses, every variation
// has a clip under Assets/Iwatsuki/Audio/Beats, emitters sit near their zone; per beat, walking into the zone inside its clock window
// fires it once, re-entering during the cooldown does not, entering outside the window does not, and the quiet rule holds.
// Run: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwBeatTests.RunBatch    (exit 0 = no FAIL)
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwBeatTests
    {
        static int fails, passes;
        static void Check(string n, bool ok, object d) { if (ok) passes++; else fails++; Debug.Log("FTF-CHECK beats " + n + ": " + (ok ? "PASS" : "FAIL") + " " + d); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-CHECK beats exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static bool Run()
        {
            fails = passes = 0;
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(IwWorldBuilder.BeatsJsonPath);
            Check("beats.json present", json != null, IwWorldBuilder.BeatsJsonPath);
            if (json == null) return Finish();
            var file = JsonUtility.FromJson<BeatFile>(json.text);
            var clips = AssetDatabase.FindAssets("t:AudioClip", new[] { IwWorldBuilder.BeatsDir }).Select(g => AssetDatabase.LoadAssetAtPath<AudioClip>(AssetDatabase.GUIDToAssetPath(g))).Where(c => c != null).ToArray();
            int missing = file.beats.Sum(b => b.variations.Count(v => !clips.Any(c => c.name == v.clip)));
            Check("every variation has a clip", missing == 0 && file.beats.Length > 0, file.beats.Length + " beats, " + clips.Length + " clips, " + missing + " missing");
            var far = file.beats.Where(b => Vector2.Distance(new Vector2(b.emitter[0], b.emitter[2]), new Vector2(b.zone.x, b.zone.z)) > b.zone.radius).Select(b => b.id).ToArray();
            Check("emitters inside their zone radius", far.Length == 0, far.Length == 0 ? "all" : string.Join(",", far));
            Reach(file);
            Check("loop lead scales with speed (10 m walking, 20 m at 3 m/s, 30 m at 4.5 m/s and above; BK-15)",
                Mathf.Approximately(IwBeatDirector.LeadFor(10f, 1.0f), 10f) && Mathf.Approximately(IwBeatDirector.LeadFor(10f, 3f), 20f)
                && Mathf.Approximately(IwBeatDirector.LeadFor(10f, 4.5f), 30f) && Mathf.Approximately(IwBeatDirector.LeadFor(10f, 9f), 30f),
                IwBeatDirector.LeadFor(10f, 1f) + " / " + IwBeatDirector.LeadFor(10f, 3f) + " / " + IwBeatDirector.LeadFor(10f, 4.5f));
            var dark = file.beats.Where(b => b.visual == "tv_flicker" && (b.screen == null || b.screen.Length != 5 || Vector2.Distance(new Vector2(b.screen[0], b.screen[2]), new Vector2(b.emitter[0], b.emitter[2])) > 5f)).Select(b => b.id).ToArray();
            Check("every TV beat has a screen within 5 m of its sound", dark.Length == 0, dark.Length == 0 ? "all" : string.Join(",", dark));
            Check("ids unique", file.beats.Select(b => b.id).Distinct().Count() == file.beats.Length, file.beats.Length);

            var go = new GameObject("BeatTest");
            try
            {
                var d = go.AddComponent<IwBeatDirector>();
                d.beatsJson = json; d.clips = clips; d.sceneKey = "evening"; d.Init();
                int fired = 0; string firedIds = "";
                for (int i = 0; i < d.Count; i++)
                {
                    var b = d.Def(i);
                    if (b.scenes != null && b.scenes.Length > 0 && Array.IndexOf(b.scenes, "evening") < 0) continue;
                    float a; IwTownClock.TryParse(b.window[0], out a);
                    float inside = IwTownClock.Wrap(a + 5f);
                    var zone = new Vector3(b.zone.x, 0f, b.zone.z); var outside = zone + new Vector3(500f, 0f, 500f);
                    float savedChance = b.chance; b.chance = 1f;
                    d.Advance(10000f); d.ResetPacing();
                    d.Check(outside, inside, false);
                    int got = d.Check(zone, inside, false);
                    bool ok1 = got == i;
                    d.Check(outside, inside, false); d.ResetPacing();
                    int again = d.Check(zone, inside, false);
                    bool ok2 = again != i;
                    d.Advance(10000f); d.ResetPacing(); d.Check(outside, inside, false);
                    float before = IwTownClock.Wrap(a - 30f);
                    bool full = b.window.Length > 1 && (b.window[0] == "00:00" && b.window[1] == "24:00");
                    int offWin = d.Check(zone, before, false);
                    bool ok3 = full || offWin != i;
                    d.Check(outside, inside, false); d.Advance(10000f); d.ResetPacing();
                    int quiet = d.Check(zone, inside, true);
                    bool ok4 = quiet != i;
                    Check("beat " + b.id + ": fires on entry in its window, not again in the cooldown, not outside the window, not when quiet",
                          ok1 && ok2 && ok3 && ok4, ok1 + "/" + ok2 + "/" + ok3 + "/" + ok4 + " (" + b.window[0] + "-" + b.window[1] + ")");
                    b.chance = savedChance;
                    d.StopAll();
                    if (ok1) { fired++; firedIds += b.id + " "; }
                }
                Check("evening beats fire", fired > 0, fired + ": " + firedIds);
                Visits(d);
                // review M5: the least recently used variation (no immediate repeat, every take used)
                int multi = -1;
                for (int i = 0; i < d.Count; i++) if (d.Def(i).variations != null && d.Def(i).variations.Length >= 2) { multi = i; break; }
                if (multi >= 0)
                {
                    int vn = d.Def(multi).variations.Length, prev = -1; bool repeat = false; var used = new HashSet<int>();
                    for (int n = 0; n < vn * 3; n++)
                    {
                        d.StopAll(); d.Advance(1f);
                        if (!d.Fire(multi)) break;
                        int v = d.LastVariation(multi);
                        if (v == prev) repeat = true;
                        prev = v; used.Add(v);
                    }
                    d.StopAll();
                    Check("variations: least recently used (" + d.Def(multi).id + ", " + vn + " takes)", !repeat && used.Count == vn, (repeat ? "repeated" : "no repeat") + ", " + used.Count + " of " + vn + " used");
                }
                else Check("variations: a beat with two or more takes", false, "none");
            }
            finally { UnityEngine.Object.DestroyImmediate(go); }
            Indoors(json, clips);
            Town();
            return Finish();
        }

        /// <summary>07-7: a walker can hear every beat: its zone reaches onto the walk graph of the phone map, its sound is at most 12 m from it.</summary>
        static void Reach(BeatFile file)
        {
            var o = IwJson.O(IwJson.Parse(System.IO.File.ReadAllText(WalkGraphPath)));
            var nodes = IwJson.A(o, "nodes").Select(n => new Vector2(IwJson.F(IwJson.O(n), "x"), IwJson.F(IwJson.O(n), "z"))).ToArray();
            var edges = IwJson.A(o, "edges").Select(e => new KeyValuePair<Vector2, Vector2>(nodes[(int)IwJson.F(IwJson.O(e), "a")], nodes[(int)IwJson.F(IwJson.O(e), "b")])).ToArray();
            Func<Vector2, float> dist = p => edges.Min(e => { var d = e.Value - e.Key; float t = Mathf.Clamp01(Vector2.Dot(p - e.Key, d) / Mathf.Max(1e-6f, d.sqrMagnitude)); return Vector2.Distance(p, e.Key + d * t); });
            var bad = file.beats.Where(b => dist(new Vector2(b.zone.x, b.zone.z)) >= b.zone.radius || dist(new Vector2(b.emitter[0], b.emitter[2])) > 12f).Select(b => b.id).ToArray();
            Check("every zone reaches onto the walk graph, every sound at most 12 m from it", edges.Length > 0 && bad.Length == 0, bad.Length == 0 ? edges.Length + " edges" : string.Join(",", bad) + " (re-run Tools/town_life/place_beats.py)");
        }
        const string WalkGraphPath = "Assets/Game/Content/walkgraph.json";

        /// <summary>07-9 / 11-13: a zone entered while the gap (or a quiet rule) holds its beat back plays when that ends; one try per visit; the
        /// same category again after its rest; a new visit when a story scene or the menu ends.</summary>
        static void Visits(IwBeatDirector d)
        {
            int i = d.IndexOf("furin_eave"); if (i < 0) { Check("visits: furin_eave", false, "missing"); return; }
            var b = d.Def(i); float chance = b.chance, cool = b.cooldownSeconds; const float noon = 720f;
            var zone = new Vector3(b.zone.x, 0f, b.zone.z); var outside = zone + new Vector3(500f, 0f, 500f);
            try
            {
                b.chance = 1f; b.cooldownSeconds = 30f;
                Action fresh = () => { d.StopAll(); d.Advance(10000f); d.ResetPacing(); d.Check(outside, noon, false); };

                fresh(); d.Fire(i); d.StopAll();                       // the gap (20-40 s) and the category rest (120 s) run from here
                bool early = d.Check(zone, noon, false) == i; float t = 0f; int got = -1;
                while (t < 200f && got < 0) { d.Advance(1f); t += 1f; got = d.Check(zone, noon, false); }
                Check("visits: waiting in the zone, the beat of the last category plays when its rest of 120 s ends", !early && got == i && t >= 119f && t <= 121f, "after " + t + " s");

                fresh(); int other = d.IndexOf("bike_bell"); d.Fire(other); d.StopAll();
                early = d.Check(zone, noon, false) == i; t = 0f; got = -1;
                while (t < 100f && got < 0) { d.Advance(1f); t += 1f; got = d.Check(zone, noon, false); }
                Check("visits: entered in the gap after another beat, it plays when the gap ends (20-40 s)", !early && got == i && t >= 19f && t <= 41f, "after " + t + " s");

                fresh(); bool quiet = d.Check(zone, noon, true) == i; d.Advance(1f);
                Check("visits: entered while something else must be heard, it plays afterwards", !quiet && d.Check(zone, noon, false) == i, "");

                fresh(); b.chance = 0f; got = 0;
                for (int k = 0; k < 600; k++) { if (d.Check(zone, noon, false) == i) got++; d.Advance(0.2f); if (k == 0) b.chance = 1f; }
                Check("visits: one roll of the dice per visit (a miss stays a miss for two minutes inside)", got == 0, got + " times");
                IwBeatDirector.Suppressed = true; d.Check(zone, noon, true); IwBeatDirector.Suppressed = false;
                Check("visits: after a story scene or the menu the same spot counts as a new visit", d.Check(zone, noon, false) == i, "");
            }
            finally { IwBeatDirector.Suppressed = false; b.chance = chance; b.cooldownSeconds = cool; d.StopAll(); d.Advance(10000f); d.ResetPacing(); }
        }

        /// <summary>11-3: while the listener is in a building the street follows: beats and the crossing bell take IwTownSoundscape.OutsideGain, the bed its
        /// zone offset. (That the zone sets both: Tools/unity/tests/town_audio, region FR E.)</summary>
        static void Indoors(TextAsset json, AudioClip[] clips)
        {
            var outside = typeof(IwTownSoundscape).GetProperty("OutsideGain"); float was = IwTownSoundscape.OutsideGain;
            var go = new GameObject("IndoorTest"); var profile = ScriptableObject.CreateInstance<FtfAmbienceProfile>();
            try
            {
                var d = go.AddComponent<IwBeatDirector>(); d.beatsJson = json; d.clips = clips; d.sceneKey = "evening"; d.Init();
                int one = -1; for (int i = 0; i < d.Count && one < 0; i++) if (!d.Def(i).loop && d.Def(i).variations.Length == 1) one = i;
                Func<float> fire = () => { d.StopAll(); d.Advance(10000f); d.ResetPacing(); foreach (var s in go.GetComponentsInChildren<AudioSource>(true)) s.volume = 0f; return d.Fire(one) ? go.GetComponentsInChildren<AudioSource>(true).Max(s => s.volume) : 0f; };
                outside.SetValue(null, 1f); float loud = one >= 0 ? fire() : 0f;
                outside.SetValue(null, 0.25f); float soft = one >= 0 ? fire() : 0f;
                Check("indoors: a beat follows the level of the street", loud > 0f && Mathf.Abs(soft - loud * 0.25f) < 1e-3f, loud + " outdoors, " + soft + " at a quarter");

                var lc = new GameObject("Crossing").AddComponent<IwLevelCrossing>(); lc.transform.SetParent(go.transform, false);
                lc.bell = lc.gameObject.AddComponent<AudioSource>(); lc.bell.volume = IwWorldBuilder.CrossingBellVolume; lc.Init();
                lc.Show(true, 0f, true, false); float bellIn = lc.bell.volume; outside.SetValue(null, 1f); lc.Show(true, 0f, true, false);
                Check("indoors: the crossing bell too, and back outdoors", Mathf.Abs(bellIn - IwWorldBuilder.CrossingBellVolume * 0.25f) < 1e-3f && Mathf.Approximately(lc.bell.volume, IwWorldBuilder.CrossingBellVolume), bellIn + " / " + lc.bell.volume);

                profile.bedLoudDb = -20f;
                var amb = new GameObject("Ambience").AddComponent<FtfAmbienceController>(); amb.transform.SetParent(go.transform, false); amb.profile = profile;
                typeof(FtfAmbienceController).GetMethod("Start", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).Invoke(amb, null);
                amb.SetBedOffset(0f); float open = amb.BedTargetDb; amb.SetBedOffset(-12f); float shut = amb.BedTargetDb; amb.SetBedOffset(0f);
                Check("indoors: the ambience bed is unchanged at offset 0 and 12 dB lower at -12", Mathf.Approximately(open, -20f) && Mathf.Abs(shut + 32f) < 1e-3f && Mathf.Approximately(amb.BedTargetDb, open), open + " / " + shut + " dB");
            }
            finally { outside.SetValue(null, was); UnityEngine.Object.DestroyImmediate(go); UnityEngine.Object.DestroyImmediate(profile); }
        }

        /// <summary>What the scenes load (the asset, not the JSON): insects from New Game to the night, machines that hum, no hush (FR-412, 413, 418).
        /// How the layer plays them: Tools/unity/tests/town_audio.</summary>
        static void Town()
        {
            var p = AssetDatabase.LoadAssetAtPath<IwTownSoundProfile>(IwWorldBuilder.TownProfilePath);
            Check("town: the profile asset is built from the town_sound.json of today", IwWorldBuilder.TownProfileCurrent(), p != null ? p.species.Length + " species" : "no asset");
            if (p == null) return;
            float least = 0f, at = 0f;
            for (float m = 17 * 60 + 58; m <= 19 * 60 + 30; m += 1f)
            {
                float sum = 0f; foreach (var s in p.species) { float db = p.SpeciesDb(s, m, m < 19 * 60 + 20 ? "evening" : "night"); if (db > IwTownSoundProfile.SilentDb) sum += Mathf.Pow(10f, db / 10f); }
                float v = sum > 0f ? 10f * Mathf.Log10(sum) - 23f : -99f; if (v < least) { least = v; at = m; }          // every bed clip is -23 LUFS-I
            }
            Check("town: insects without a hole from 17:58 to 19:30 (at least R_E - 8.5 LUFS)", least >= -39.6f, least + " at " + IwTownClock.Format(at));
            int near = 0; foreach (var s in p.humSpots) if (s.hum >= 0 && s.hum < p.hums.Length && p.hums[s.hum].clip != null) near++;
            Check("town: machines hum at their places in the layout", p.hums.Length == 3 && near == p.humSpots.Length && near > 0, p.hums.Length + " kinds, " + near + " of " + p.humSpots.Length + " places");
            var L = IwLayout.Load(); bool there = p.humSpots.All(s => L.emitters.Any(e => e.id == s.id && (e.pos - s.pos).magnitude < 0.01f));
            Check("town: the places are those of the layout; the crickets' hush is off", there && !p.hushEnabled, p.hushPlaces.Length + " places for the hush");
        }

        static bool Finish() { Debug.Log("FTF-CHECK beats summary: " + passes + " PASS, " + fails + " FAIL"); return fails == 0; }
    }
}
