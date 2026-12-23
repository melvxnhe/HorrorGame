// IwDrawCount.cs  -  what the camera has to draw at fixed views of a town scene, counted in the Editor (graphics loop r2, LO; DECISIONS FR-270).
// Tools/game/render_census.sh asks the renderer itself, but needs a player build and only knows its own eight places. This one takes the view
// files of the graphics loop (Design/FullReview/graphics/views/*.json: name, pos, yaw, pitch), saves nothing and takes a minute.
// Entry: Iwatsuki.EditorTools.IwDrawCount.CountBatch -iwScene Evening|Night|Day -iwViews <a.json,b.json> -iwOut <folder> [-iwDump]
//   <folder>/count_<scene>.csv  per view: triangles and draws (renderer x material slot) in the picture after LOD and distance limits
//     tris, draws, rend       all in the view frustum, nothing hidden by houses (comparable with the tables of round 1)
//     otris, odraws, orend    what the occlusion data leaves of it (what the game draws; without occlusion data the same as before)
//     stris, sdraws           shadow casters within 40 m of the eye, the measure of round 1
//   -iwDump                   also renderers_<scene>.csv (every renderer) and seen_<scene>.csv (which of them each view draws)
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static class IwDrawCount
    {
        const float ShadowMetres = 40f;

        class Row { public MeshRenderer r; public int tris, slots, level = -1; public LODGroup group; }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }
        static string F(float v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }
        static string F(Vector3 v) { return F(v.x) + "," + F(v.y) + "," + F(v.z); }

        public static void CountBatch()
        {
            int code = 1;
            try { Count(); code = 0; }
            catch (Exception e) { Debug.LogError("FTF-BUILD draw count exception: " + e); }
            EditorApplication.Exit(code);
        }

        internal static void Count(string dir = null)
        {
            dir = dir ?? Arg("-iwOut"); string only = Arg("-iwScene"); var files = (Arg("-iwViews") ?? "").Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
            if (dir == null || files.Length == 0) throw new ArgumentException("-iwOut and -iwViews are needed");
            Directory.CreateDirectory(dir);
            var views = new List<IDictionary<string, object>>(); var names = new HashSet<string>();
            foreach (var f in files)
                foreach (var o in (List<object>)IwJson.Parse(File.ReadAllText(f)))
                    if (names.Add((string)((IDictionary<string, object>)o)["name"])) views.Add((IDictionary<string, object>)o);
            foreach (var ts in IwWorldConfig.All)
            {
                if (only != null && !string.Equals(only, ts.name, StringComparison.OrdinalIgnoreCase)) continue;
                EditorSceneManager.OpenScene(IwWorldConfig.ScenePath(ts), OpenSceneMode.Single);
                Scene(ts, views, dir, Environment.GetCommandLineArgs().Contains("-iwDump"));
            }
        }

        static void Scene(IwTimeSet ts, List<IDictionary<string, object>> views, string dir, bool dump)
        {
            var go = new GameObject("IwDrawCountCamera"); var cam = go.AddComponent<Camera>();
            var walk = UnityEngine.Object.FindObjectsByType<FtfLookCamera>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(c => c.GetComponent<Camera>()).FirstOrDefault(c => c != null);
            if (walk != null) { cam.nearClipPlane = walk.nearClipPlane; cam.farClipPlane = walk.farClipPlane; }
            cam.fieldOfView = 60f; cam.aspect = 16f / 9f; cam.useOcclusionCulling = true;
            var rt = new RenderTexture(320, 180, 24); cam.targetTexture = rt;
            IwDrawDistance.Apply(RenderSettings.sun); IwDrawDistance.Apply(cam);

            var rows = new List<Row>(); var by = new Dictionary<Renderer, Row>();
            foreach (var r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.InstanceID))
            {
                var mf = r.GetComponent<MeshFilter>();
                if (!r.enabled || mf == null || mf.sharedMesh == null) continue;
                var row = new Row { r = r, slots = r.sharedMaterials.Length };
                for (int s = 0; s < mf.sharedMesh.subMeshCount; s++) row.tris += (int)mf.sharedMesh.GetIndexCount(s) / 3;
                rows.Add(row); by[r] = row;
            }
            foreach (var g in UnityEngine.Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                var ls = g.GetLODs();
                for (int i = 0; i < ls.Length; i++) foreach (var r in ls[i].renderers) { Row row; if (r != null && by.TryGetValue(r, out row) && row.group == null) { row.group = g; row.level = i; } }
            }
            // the engine culls (frustum, houses, LOD, distances) and draws nothing: no object has this tag. No shadow maps: isVisible would count their casters too
            foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None)) l.shadows = LightShadows.None;
            var none = Shader.Find("Hidden/BlitCopy");
            string t = ts.name.ToLowerInvariant();
            if (dump) Dump(rows, Path.Combine(dir, "renderers_" + t + ".csv"));

            var csv = new StringBuilder("view,tris,draws,rend,otris,odraws,orend,stris,sdraws\n"); var seen = new StringBuilder();
            foreach (var v in views)
            {
                var p = ((List<object>)v["pos"]).Select(x => Convert.ToSingle(x)).ToArray();
                go.transform.SetPositionAndRotation(new Vector3(p[0], p[1], p[2]), Quaternion.Euler(v.ContainsKey("pitch") ? Convert.ToSingle(v["pitch"]) : 0f, Convert.ToSingle(v["yaw"]), 0f));
                // isVisible means "seen by any camera since the frame began" and all views are one frame here: a renderer that was off and on starts anew
                foreach (var o in rows) if (o.r.isVisible) { o.r.enabled = false; o.r.enabled = true; }
                cam.RenderWithShader(none, "IwDrawCountNone");
                var planes = GeometryUtility.CalculateFrustumPlanes(cam); var eye = cam.transform.position;
                long tr = 0, dr = 0, n = 0, otr = 0, odr = 0, on = 0, str = 0, sdr = 0;
                seen.Append(v["name"]);
                for (int i = 0; i < rows.Count; i++)
                {
                    var o = rows[i];
                    if (!Level(o, eye)) continue;
                    float d = Vector3.Distance(o.r.bounds.ClosestPoint(eye), eye);
                    if (o.r.shadowCastingMode != ShadowCastingMode.Off && d < ShadowMetres) { str += o.tris; sdr += o.slots; }
                    float limit = cam.layerCullDistances[o.r.gameObject.layer];
                    if (limit > 0f && d > limit || !GeometryUtility.TestPlanesAABB(planes, o.r.bounds)) continue;
                    tr += o.tris; dr += o.slots; n++;
                    if (o.r.isVisible) { otr += o.tris; odr += o.slots; on++; seen.Append(',').Append(i); } else seen.Append(',').Append(-i - 1);
                }
                seen.Append('\n');
                csv.Append(v["name"]).Append(',').Append(string.Join(",", new[] { tr, dr, n, otr, odr, on, str, sdr })).Append('\n');
            }
            File.WriteAllText(Path.Combine(dir, "count_" + t + ".csv"), csv.ToString());
            if (dump) File.WriteAllText(Path.Combine(dir, "seen_" + t + ".csv"), seen.ToString());
            Debug.Log("FTF-BUILD draw count " + ts.name + ": " + views.Count + " views, " + rows.Count + " renderers, " + rows.Sum(r => r.tris) + " triangles, " + rows.Sum(r => r.slots) + " draws in the scene -> " + dir);
            cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(go);
        }

        /// <summary>Is this renderer the level its LODGroup shows from here (no group: always)?</summary>
        static bool Level(Row o, Vector3 eye)
        {
            if (o.group == null || !o.group.enabled) return true;
            var tf = o.group.transform; var s = tf.lossyScale;
            float d = Vector3.Distance(tf.TransformPoint(o.group.localReferencePoint), eye);
            float h = o.group.size * Mathf.Max(Mathf.Abs(s.x), Mathf.Abs(s.y), Mathf.Abs(s.z)) * QualitySettings.lodBias / (2f * d * Mathf.Tan(30f * Mathf.Deg2Rad));
            var ls = o.group.GetLODs();
            for (int i = 0; i < ls.Length; i++) if (h >= ls[i].screenRelativeTransitionHeight) return i == o.level;
            return false;
        }

        static void Dump(List<Row> rows, string file)
        {
            var b = new StringBuilder("id,path,mesh,tris,slots,layer,shadow,lightmap,static,level,cx,cy,cz,ex,ey,ez,rx,ry,rz,size,heights,mats\n");
            for (int i = 0; i < rows.Count; i++)
            {
                var o = rows[i]; var r = o.r; var path = r.name;
                for (var p = r.transform.parent; p != null; p = p.parent) path = p.name + "/" + path;
                var g = o.group; var s = g != null ? g.transform.lossyScale : Vector3.one;
                b.Append(i).Append(',').Append(path.Replace(',', ';')).Append(',').Append(r.GetComponent<MeshFilter>().sharedMesh.name).Append(',').Append(o.tris).Append(',').Append(o.slots).Append(',')
                 .Append(r.gameObject.layer).Append(',').Append(r.shadowCastingMode).Append(',').Append(r.lightmapIndex).Append(',').Append((int)GameObjectUtility.GetStaticEditorFlags(r.gameObject)).Append(',').Append(o.level).Append(',')
                 .Append(F(r.bounds.center)).Append(',').Append(F(r.bounds.extents)).Append(',').Append(g != null ? F(g.transform.TransformPoint(g.localReferencePoint)) : ",,").Append(',')
                 .Append(g != null ? F(g.size * Mathf.Max(Mathf.Abs(s.x), Mathf.Abs(s.y), Mathf.Abs(s.z))) : "").Append(',').Append(g != null ? string.Join(";", g.GetLODs().Select(l => F(l.screenRelativeTransitionHeight))) : "").Append(',')
                 .Append(string.Join(";", r.sharedMaterials.Select(m => m != null ? m.name : "-"))).Append('\n');
            }
            File.WriteAllText(file, b.ToString());
        }
    }
}
