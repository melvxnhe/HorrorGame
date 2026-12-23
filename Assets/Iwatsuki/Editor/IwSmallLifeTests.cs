// IwSmallLifeTests.cs  -  edit-mode checks of the small life of the town (graphics loop r2, P10; DECISIONS FR-380..FR-389): the data file names only lamps and
// props that exist; the old tubes never flash faster than allowed and not at all with "Reduce screen effects"; the shaders compile and cast no
// shadow; the moving cloth keeps the triangles of its model; in the built scenes nothing small casts a shadow, collides, is static or is on in the menu.
// Run: Tools/unity/run_method.sh Iwatsuki.EditorTools.IwSmallLifeTests.RunBatch    (exit 0 = no FAIL; saves nothing)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static class IwSmallLifeTests
    {
        static int fails, passes;
        static void Check(string n, bool ok, object d) { if (ok) passes++; else fails++; Debug.Log("FTF-CHECK small life " + n + ": " + (ok ? "PASS" : "FAIL") + " " + d); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-CHECK small life exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static bool Run()
        {
            fails = passes = 0;
            Data(); Tube(); Shaders(); Cloth();
            foreach (var ts in IwWorldConfig.All) if (File.Exists(IwWorldConfig.ScenePath(ts))) Scene(ts);
            Debug.Log("FTF-CHECK small life TOTAL: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        static void Data()
        {
            var d = J.O(IwJson.Parse(File.ReadAllText(IwWorldBuilder.SmallLifePath))); var L = IwLayout.Load(); var ids = new HashSet<string>(L.lamps.Select(l => l.id).Concat(L.props.Select(p => p.id)));
            Func<string, string, IEnumerable<string>> names = (list, key) => (J.A(d, list) ?? new List<object>()).Select(o => J.S(J.O(o), key)).Where(s => s != null);
            var gone = names("insects", "at").Concat(names("sitters", "at")).Concat(names("tubes", "lamp")).Where(s => !ids.Contains(s)).ToList();
            Check("lamps and props of the data file exist", gone.Count == 0, gone.Count == 0 ? "all" : string.Join(", ", gone.ToArray()));
            var own = new[] { "curtains", "drips", "vents", "bats", "crows" }.SelectMany(k => names(k, "id")).ToList();
            Check("own ids are unique (their seeds come from them)", own.Distinct().Count() == own.Count, own.Count);
        }

        static void Tube()
        {
            float nearest = 99f, dark = 0f, longest = 0f; int most = 0, bursts = 0; const float Hours = 4f;
            for (int seed = 1; seed <= 20; seed++)
            {
                var u = new IwSmallLife.Tube { seed = seed }; IwSmallLife.Reset(u, 0f); var starts = new List<float>();
                while (u.until < Hours * 180f)
                {
                    float t = u.until; bool fresh = u.left <= 0; IwSmallLife.Step(u, t, true); if (!u.dark) continue;
                    if (fresh) bursts++; if (starts.Count > 0) nearest = Mathf.Min(nearest, t - starts[starts.Count - 1]);
                    starts.Add(t); dark += u.until - t; longest = Mathf.Max(longest, u.until - t); most = Mathf.Max(most, starts.Count(s => s > t - 1f));
                }
            }
            Check("old tube: at most three dark moments in any second", most <= 3 && nearest >= 0.36f, most + " at most, nearest starts " + nearest.ToString("F2") + " s apart, longest " + longest.ToString("F2") + " s");
            Check("old tube: rare", dark / (Hours * 180f * 20f) < 0.03f && bursts > 100, (100f * dark / (Hours * 180f * 20f)).ToString("F2") + " % of the time dark, " + bursts + " stutters in " + Hours * 60f + " min");
            var q = new IwSmallLife.Tube { seed = 5 }; IwSmallLife.Reset(q, 0f); bool any = false; for (int i = 0; i < 500; i++) { IwSmallLife.Step(q, q.until, false); any |= q.dark || q.dip > 0f; }
            Check("old tube: steady with 'Reduce screen effects' or far away", !any, any ? "stutters" : "500 steps, never dark");
        }

        static readonly string[] Names = { "Cloth", "Hidden", "Insects", "Sitter", "Birds", "Drip", "Steam", "TvGlow", "LampDip", "Rotor" };

        static void Shaders()
        {
            foreach (var n in Names)
            {
                var s = Shader.Find("Iwatsuki/" + n); if (s == null) { Check("shader Iwatsuki/" + n, false, "missing"); continue; }
                var bad = ShaderUtil.GetShaderMessages(s).Where(m => m.severity == UnityEditor.Rendering.ShaderCompilerMessageSeverity.Error).Select(m => m.message).ToArray();
                bool casts = new Material(s).FindPass("ShadowCaster") >= 0;
                Check("shader Iwatsuki/" + n, bad.Length == 0 && casts == (n == "Cloth"), (bad.Length > 0 ? string.Join("; ", bad) : "compiles") + (casts ? ", casts shadows" : ", no shadow"));
            }
        }

        static void Cloth()
        {
            int n = 0; var wrong = new List<string>();
            foreach (var g in AssetDatabase.FindAssets("Cloth_ t:Mesh", new[] { IwWorldBuilder.SmallLifeGenDir }))
            {
                var m = AssetDatabase.LoadAssetAtPath<Mesh>(AssetDatabase.GUIDToAssetPath(g)); var d = new List<Vector4>(); m.GetUVs(3, d); n++;
                var t = m.tangents; int moving = d.Count(v => v.z > 0.5f);
                if (d.Count != m.vertexCount || moving == 0 || d.Any(v => float.IsNaN(v.x + v.y + v.w) || v.x < -0.001f || v.x > 3f)) wrong.Add(m.name + " (" + moving + " of " + d.Count + " points move)");
                else for (int i = 0; i < t.Length; i++) if (d[i].z > 0.5f && Mathf.Abs(new Vector3(t[i].x, t[i].y, t[i].z).magnitude - 1f) > 0.01f) { wrong.Add(m.name + " tangent"); break; }
            }
            Check("meshes of moving cloth", n >= 3 && wrong.Count == 0, n + " meshes" + (wrong.Count > 0 ? "; wrong: " + string.Join(", ", wrong.ToArray()) : ""));
        }

        static float FacesAgainstNormal(Mesh m)
        {
            var v = m.vertices; var n = m.normals; var t = m.triangles; int bad = 0;
            for (int i = 0; i + 2 < t.Length; i += 3) if (Vector3.Dot(Vector3.Cross(v[t[i + 1]] - v[t[i]], v[t[i + 2]] - v[t[i]]), n[t[i]] + n[t[i + 1]] + n[t[i + 2]]) < 0f) bad++;
            return bad / Mathf.Max(1f, t.Length / 3f);
        }

        static void Scene(IwTimeSet ts)
        {
            EditorSceneManager.OpenScene(IwWorldConfig.ScenePath(ts), OpenSceneMode.Single); string at = ts.name + ": ";
            var c = UnityEngine.Object.FindFirstObjectByType<IwSmallLife>(FindObjectsInactive.Include);
            if (c == null) { Check(at + "built", false, "no IwSmallLife in the scene (PatchSmallLifeBatch)"); return; }
            var live = c.live.GetComponentsInChildren<MeshRenderer>(true); var all = c.GetComponentsInChildren<MeshRenderer>(true);
            Check(at + "nothing under Live casts a shadow", live.All(r => r.shadowCastingMode == ShadowCastingMode.Off), live.Length + " renderers");
            Check(at + "no collider, no light, nothing static (scaffold sheets: only for the bake)", c.GetComponentsInChildren<Collider>(true).Length == 0 && c.GetComponentsInChildren<Light>(true).Length == 0 && all.All(r => GameObjectUtility.GetStaticEditorFlags(r.gameObject) == (r.name.StartsWith("ScaffoldNet_", StringComparison.Ordinal) ? StaticEditorFlags.ContributeGI : 0)), all.Length + " renderers");
            var endless = all.Where(r => r.GetComponent<LODGroup>() == null && !r.name.StartsWith("Crows_", StringComparison.Ordinal) && !r.name.StartsWith("OldTube_", StringComparison.Ordinal) && !r.name.StartsWith("ScaffoldNet_", StringComparison.Ordinal)).Select(r => r.name).ToArray();
            Check(at + "all of it ends by distance", endless.Length == 0, endless.Length == 0 ? "crows, the box of the tube (off) and the scaffold sheets (they stand for a part of the house) excepted" : string.Join(", ", endless));
            Check(at + "materials and meshes there", all.All(r => r.sharedMaterials.All(m => m != null && m.shader.name != "Hidden/InternalErrorShader") && r.GetComponent<MeshFilter>().sharedMesh != null), all.Length);
            Check(at + "old tubes start lit", c.tubes.All(u => u.box != null && !u.box.enabled), c.tubes.Count + " tubes");
            var moving = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(r => r.sharedMaterials.Any(m => m != null && m.shader.name == "Iwatsuki/Cloth")).ToList();
            var stuck = moving.Where(r => (GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.BatchingStatic) != 0 || r.lightmapIndex >= 0 && r.lightmapIndex < 65000 && !r.name.StartsWith("ScaffoldNet_", StringComparison.Ordinal)).Select(r => r.name).ToArray();
            Check(at + "moving cloth is not in the static batch and lit by probes (scaffold sheets: a lightmap of their own)", moving.Count > 0 && stuck.Length == 0, moving.Count + " renderers" + (stuck.Length > 0 ? "; not: " + string.Join(", ", stuck.Take(8).ToArray()) : ""));
            var turned = c.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.sharedMaterial != null && r.sharedMaterial.shader.name == "Iwatsuki/Cloth" && FacesAgainstNormal(r.GetComponent<MeshFilter>().sharedMesh) > 0.02f).Select(r => r.name).ToArray();
            Check(at + "cloth: faces look where their normals look (else the light of the lamps falls on the back)", turned.Length == 0, turned.Length == 0 ? "all" : string.Join(", ", turned));
            var still = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(r => r.sharedMaterials.Any(m => m != null && m.shader.name == "Iwatsuki/Hidden")).ToList();
            Check(at + "chunks with a hidden slot keep their lightmap", still.Count == 0 || still.All(r => r.lightmapIndex >= 0 && r.lightmapIndex < 65000), still.Count + " chunks");
            if (c.switcher != null)
            {
                var menu = c.switcher.GetComponentsInChildren<FtfViewpointRig>(true).Concat(UnityEngine.Object.FindObjectsByType<FtfViewpointRig>(FindObjectsInactive.Include, FindObjectsSortMode.None)).FirstOrDefault(r => r.name == IwSmallLife.MenuRigName);
                var on = typeof(IwSmallLife).GetMethod("OnRig", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                if (menu != null) { on.Invoke(c, new object[] { null, menu }); bool off = !c.live.activeSelf; on.Invoke(c, new object[] { menu, null }); Check(at + "off in the menu, on again after it", off && c.live.activeSelf, "MenuRig"); }
            }
        }
    }
}
