// RailCapture.cs  -  batch captures of the rail scenes through the real look chain (method of IwWorldCapture: camera -> PPv2 ->
// FtfRecipeLook into an exact-size RT, fixed clock frame 1000 with 3 warm-ups, PNG + sidecar JSON for Tools/look_check.py).
// Views: Tools/world/station/shots.json, an array of {scene, set, name, pos [x,y,z], yaw, pitch, clock "HH:MM" (optional)}; scene is a
// rail scene file name (e.g. "Iwatsuki_Station_Evening"). With a clock the game clock is set and every PlatformTrain is stepped to it,
// so a timetabled train stands at the platform in the picture. Output: Captures/rail/<scene>/<set>/.
// Entry: Game.EditorTools.RailCapture.CaptureBatch [-railRes 960x540] [-railOnly <substr>] [-iwSince <seconds since 1970> (IwCaptureMemory.Made)]
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using FtfLook.EditorTools;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Game.EditorTools
{
    public static class RailCapture
    {
        public const string ShotsPath = "Tools/world/station/shots.json";
        public const string OutDir = "Captures/rail";
        const int FinalFrame = 1000;
        static int Warmups = 3;                                                // the first picture of a run; then 1 (IwWorldCapture)
        const float FinalTime = 1000f / 60f, Fov = 60f;

        [Serializable] class ShotJ { public string scene, set, name, clock; public float[] pos; public float yaw, pitch; }
        [Serializable] class ShotsJ { public ShotJ[] items; }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }
        static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }

        public static void CaptureBatch()
        {
            int code = 1;
            try { code = Execute() ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-CAPTURE exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool Execute()
        {
            int W = 960, H = 540;
            var res = Arg("-railRes");
            if (res != null) { var p = res.Split('x'); W = int.Parse(p[0]); H = int.Parse(p[1]); }
            return Capture(W, H, Arg("-railOnly"));
        }

        /// <summary>The shots of shots.json whose file name contains one of `only` ("a,b"; null = all).</summary>
        public static bool Capture(int W, int H, string only)
        {
            if (!File.Exists(ShotsPath)) { Debug.LogError("FTF-CAPTURE no " + ShotsPath); return false; }
            var list = JsonUtility.FromJson<ShotsJ>("{\"items\":" + File.ReadAllText(ShotsPath) + "}");
            string commit = IwEditorUtil.GitCommit();
            int n = 0, bad = 0, kept = 0;
            foreach (var group in list.items.Where(s => s != null && s.pos != null && s.pos.Length == 3).GroupBy(s => s.scene))
            {
                if (only != null && !group.Any(s => only.Split(',').Any((group.Key + "_" + s.name + "_").Contains))) continue;
                string path = RailScenes.Dir + "/" + group.Key + ".unity";
                if (!File.Exists(path)) { Debug.LogWarning("FTF-CAPTURE scene missing: " + path); continue; }
                bool night = group.Key.EndsWith("_Night", StringComparison.Ordinal);
                EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                IwEditorUtil.BindLightingNow();
                var lookCam = UnityEngine.Object.FindObjectsByType<FtfLookCamera>(FindObjectsInactive.Include, FindObjectsSortMode.None).FirstOrDefault();
                if (lookCam == null) { Debug.LogError("FTF-CAPTURE " + group.Key + ": no FtfLookCamera"); bad++; continue; }
                var look = lookCam.GetComponent<FtfRecipeLook>(); var cam = lookCam.GetComponent<Camera>();
                if (lookCam.look == null) lookCam.look = look;
                for (var t = lookCam.transform; t != null; t = t.parent) t.gameObject.SetActive(true);
                var state = night ? FtfRecipeLook.CameraState.WalkingDark : FtfRecipeLook.CameraState.WalkingLit;
                var preset = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(FtfLookAssetBuilder.PresetPath(state));
                lookCam.Apply(preset);
                cam.fieldOfView = Fov;
                var rt = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear) { name = "RailCaptureRT", antiAliasing = 1 };
                rt.Create(); int taken = 0; IwCaptureMemory.Free("scene open");
                foreach (var s in group)
                {
                    string file = group.Key + "_" + s.name + "_" + W + "x" + H;
                    if (only != null && !only.Split(',').Any(file.Contains)) continue;                       // -railOnly a,b: any of them
                    PoseClock(string.IsNullOrEmpty(s.clock) ? (night ? "23:30" : "18:50") : s.clock);    // boards show the timetable at this clock (review R1 flow #24)
                    IwEditorUtil.FillProbeVolumes();                                                         // the trains moved: their light volumes as the running game fills them (FR-690)
                    string dir = Path.Combine(OutDir, group.Key, string.IsNullOrEmpty(s.set) ? "views" : s.set);
                    Directory.CreateDirectory(dir); string json = Path.Combine(dir, file + ".json");
                    if (IwCaptureMemory.Made(json)) { n++; kept++; continue; }
                    var pos = new Vector3(s.pos[0], s.pos[1], s.pos[2]); var rot = Quaternion.Euler(s.pitch, s.yaw, 0f);
                    cam.transform.SetPositionAndRotation(pos, rot);
                    var tex = Render(cam, look, rt, W, H);
                    double mean = MeanLuma(tex);
                    File.WriteAllBytes(Path.Combine(dir, file + ".png"), tex.EncodeToPNG());
                    File.WriteAllText(json, Sidecar(group.Key, night, state, W, H, commit, mean, pos, rot, s));
                    UnityEngine.Object.DestroyImmediate(tex);
                    if (taken++ == 0) IwCaptureMemory.Free("first picture");
                    n++; bool ok = mean > 0.05; if (!ok) { bad++; IwCaptureMemory.Unmake(json); }
                    Debug.Log("FTF-CAPTURE " + (ok ? "ok " : "BAD ") + file + " meanLuma=" + F(mean) + Count(cam) + " [" + IwCaptureMemory.Megabytes("VmRSS") + " MB]");
                }
                look.useFixedClock = false;
                rt.Release(); UnityEngine.Object.DestroyImmediate(rt);
            }
            Debug.Log("FTF-CAPTURE done: " + n + " captures, " + bad + " bad, " + (kept > 0 ? kept + " of them made before the run was killed, " : "") + "out=" + OutDir);
            return bad == 0 && n > 0;
        }

        /// <summary>Sets the game clock and steps every PlatformTrain to it (edit mode: their Update does not run).</summary>
        static void PoseClock(string hhmm)
        {
            var p = hhmm.Split(':');
            float minutes = int.Parse(p[0], CultureInfo.InvariantCulture) * 60 + float.Parse(p[1], CultureInfo.InvariantCulture);
            GameState.Data.clockMinutes = minutes;
            var step = typeof(PlatformTrain).GetMethod("Step", BindingFlags.Instance | BindingFlags.NonPublic);
            var st = UnityEngine.Object.FindFirstObjectByType<RailStation>();
            if (st != null) { var aw = typeof(RailStation).GetMethod("Awake", BindingFlags.Instance | BindingFlags.NonPublic); if (aw != null) aw.Invoke(st, null); }
            foreach (var c in UnityEngine.Object.FindObjectsByType<StationClock>(FindObjectsSortMode.None)) c.Show(Mathf.Floor(minutes));
            foreach (var pt in UnityEngine.Object.FindObjectsByType<PlatformTrain>(FindObjectsSortMode.None))
            {
                pt.Init();
                if (step != null) for (int i = 0; i < 40; i++) step.Invoke(pt, new object[] { 0.05f });
            }
            var upd = typeof(DepartureBoard).GetMethod("Update", BindingFlags.Instance | BindingFlags.NonPublic);
            var next = typeof(DepartureBoard).GetField("nextCheck", BindingFlags.Instance | BindingFlags.NonPublic);
            foreach (var b in UnityEngine.Object.FindObjectsByType<DepartureBoard>(FindObjectsSortMode.None))
            {
                if (next != null) next.SetValue(b, float.MinValue);
                if (upd != null) upd.Invoke(b, null);
                if (b.text != null) b.text.ForceMeshUpdate();
            }
            Physics.SyncTransforms();
        }

        static Texture2D Render(Camera cam, FtfRecipeLook look, RenderTexture rt, int W, int H)
        {
            Texture2D tex = null;
            for (int i = 0; i <= Warmups; i++)
            {
                bool last = i == Warmups;
                look.SetFixedClock(last ? FinalFrame : FinalFrame - (Warmups + 1 - i), last ? FinalTime : FinalTime - (Warmups + 1 - i) / 60f);
                cam.targetTexture = rt; cam.Render(); cam.targetTexture = null;
                if (last)
                {
                    var prev = RenderTexture.active; RenderTexture.active = rt;
                    tex = new Texture2D(W, H, TextureFormat.RGBA32, false, true);
                    tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
                    RenderTexture.active = prev;
                }
            }
            Warmups = 1;
            return tex;
        }

        /// <summary>Triangles and draws (renderer x material slot) in the picture, nothing hidden by walls: the measure of IwDrawCount for the town.
        /// Of a thing with levels of detail only the one that is drawn from here (the kits of the town); sceneTris = all levels.</summary>
        static string Count(Camera cam)
        {
            var idle = new HashSet<Renderer>();
            foreach (var g in UnityEngine.Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                var s = g.transform.lossyScale; float d = Mathf.Max(0.01f, Vector3.Distance(cam.transform.position, g.transform.TransformPoint(g.localReferencePoint)));
                float h = g.size * Mathf.Max(Mathf.Abs(s.x), Mathf.Abs(s.y), Mathf.Abs(s.z)) * QualitySettings.lodBias / (2f * d * Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad));
                bool taken = false; foreach (var l in g.GetLODs()) { bool on = !taken && h >= l.screenRelativeTransitionHeight; taken |= on; if (!on) foreach (var r in l.renderers) if (r != null) idle.Add(r); }
            }
            var planes = GeometryUtility.CalculateFrustumPlanes(cam); long tris = 0, draws = 0, all = 0;
            foreach (var r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                var mf = r.GetComponent<MeshFilter>(); if (!r.enabled || mf == null || mf.sharedMesh == null) continue;
                long t = 0; for (int i = 0; i < mf.sharedMesh.subMeshCount; i++) t += (long)mf.sharedMesh.GetIndexCount(i) / 3;
                all += t; if (idle.Contains(r) || !GeometryUtility.TestPlanesAABB(planes, r.bounds)) continue;
                tris += t; draws += r.sharedMaterials.Length;
            }
            return " tris=" + tris + " draws=" + draws + " sceneTris=" + all;
        }

        static double MeanLuma(Texture2D t)
        {
            var px = t.GetPixels32(); double s = 0;
            for (int i = 0; i < px.Length; i++) s += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b;
            return s / px.Length;
        }

        static string Sidecar(string scene, bool night, FtfRecipeLook.CameraState state, int W, int H, string commit, double mean, Vector3 pos, Quaternion rot, ShotJ s)
        {
            var sb = new StringBuilder();
            sb.Append("{\n");
            sb.Append("  \"scene\": \"" + scene + "\", \"timeOfDay\": \"" + (night ? "night" : "evening") + "\", \"cameraState\": \"" + state + "\",\n");
            sb.Append("  \"resolution\": [" + W + ", " + H + "],\n");
            sb.Append("  \"gitCommit\": \"" + commit + "\", \"capturedUtc\": \"" + DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'") + "\",\n");
            sb.Append("  \"camera\": {\"pos\": [" + F(pos.x) + ", " + F(pos.y) + ", " + F(pos.z) + "], \"euler\": [" + F(rot.eulerAngles.x) + ", " + F(rot.eulerAngles.y) + ", 0], \"fov\": " + F(Fov) + "},\n");
            sb.Append("  \"skip\": [\"bleed\", \"luma\"],\n");
            sb.Append("  \"notes\": \"rail view " + s.name + (string.IsNullOrEmpty(s.clock) ? "" : " at " + s.clock) + "; single view: no luma target, (b) skipped as in the street sets; fixed clock frame " + FinalFrame + "; mean luma " + F(mean) + "\"\n}\n");
            return sb.ToString();
        }
    }
}
