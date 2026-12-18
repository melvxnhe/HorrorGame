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
            Check("loop lead scales with speed (10 m walking, 20 m at 3 m/s, 30 m at 4.5 m/s and above; BK-15)",
                Mathf.Approximately(IwBeatDirector.LeadFor(10f, 1.0f), 10f) && Mathf.Approximately(IwBeatDirector.LeadFor(10f, 3f), 20f)
                && Mathf.Approximately(IwBeatDirector.LeadFor(10f, 4.5f), 30f) && Mathf.Approximately(IwBeatDirector.LeadFor(10f, 9f), 30f),
                IwBeatDirector.LeadFor(10f, 1f) + " / " + IwBeatDirector.LeadFor(10f, 3f) + " / " + IwBeatDirector.LeadFor(10f, 4.5f));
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
            return Finish();
        }

        static bool Finish() { Debug.Log("FTF-CHECK beats summary: " + passes + " PASS, " + fails + " FAIL"); return fails == 0; }
    }
}
