// UiCapture.cs  -  acceptance check (c) of §10.12 on the REAL UI prefabs (Assets/FtfLook/UI/Prefabs), in the stable grey-box scene.
//   overlay : FtfOverlayHud (crosshair + prompt + subtitle) is drawn AFTER the look chain by a separate unfiltered UI camera
//             -> overlay text must show no colour trail (§8.2, §10.6 step 1; DECISIONS L13: batch mode has no Game view and
//             Screen Space - Overlay cannot render into a RenderTexture, so the same draw order is built with a UI camera).
//   menu    : FtfMenuCanvas on Screen Space - Camera on the look camera itself, plane distance near + 0.04 (§10.6 step 2),
//             Menu preset (PPv2 off, §4.2) -> menu text must show the right-hand trail.
// Same conventions as LookCapture: fixed clock (frame 1000), exact-size ARGB32 RenderTexture, JSON sidecar (Tools/look_check.py).
// GreyBox.unity is opened and never saved; the prefabs are instantiated for the shot and destroyed again.
// Batch:  Tools/unity/run_method.sh LookLab.EditorTools.UiCapture.Run [-ftfRes 1920x1080]   ->  Captures/ui/*.png + .json
//         python3 Tools/look_check.py Captures/ui/
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using Debug = UnityEngine.Debug;

namespace LookLab.EditorTools
{
    public static class UiCapture
    {
        const string Dir = "Assets/FtfLook/UI/Prefabs/";
        const int FinalFrame = 1000; const float FinalTime = 1000f / 60f;
        const int UiLayer = 5;

        class Shot
        {
            public string name, pose, timeOfDay = "evening", prefab, notes;
            public FtfRecipeLook.CameraState state;
            public bool overlay;                 // true: UI camera after the filter; false: camera canvas inside the filter
            public bool measureC = true;         // declare UI ROIs (check c)
            public float? luma0, luma1;
            public string[] skip;
        }

        static List<Shot> Shots()
        {
            return new List<Shot>
            {
                new Shot { name = "UiOverlayHud_ChartDarkFlat", pose = "ChartDarkFlat", prefab = "FtfOverlayHud.prefab", overlay = true,
                    state = FtfRecipeLook.CameraState.WalkingLit, skip = new[] { "bleed", "luma" },
                    notes = "FtfOverlayHud (crosshair, prompt, subtitle) drawn after the filter by an unfiltered UI camera" },
                new Shot { name = "UiMenu_ChartDarkFlat", pose = "ChartDarkFlat", timeOfDay = "menu", prefab = "FtfMenuCanvas.prefab", overlay = false,
                    state = FtfRecipeLook.CameraState.Menu, skip = new[] { "bleed", "luma", "grain" },
                    notes = "FtfMenuCanvas on Screen Space - Camera inside the filter, Menu preset, PPv2 off" },
                // Informational: mean luma of the Menu preset over a lit room view. The §10.12 item 4 target (about 23) belongs to the real menu backdrop
                // (LookLab_Menu, M5), so (d) is skipped here and the number is only reported. (c) is not measured: busy background.
                new Shot { name = "UiMenu_RoomWide", pose = "RoomWide", timeOfDay = "evening", prefab = "FtfMenuCanvas.prefab", overlay = false, measureC = false,
                    state = FtfRecipeLook.CameraState.Menu, skip = new[] { "bleed", "grain", "ui", "luma" },
                    notes = "Menu preset + FtfMenuCanvas over the evening grey-box room: mean luma is informational (menu target 23 is for the real menu scene)" },
            };
        }

        public static void Run()
        {
            int code = 1;
            try { code = Execute() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CAPTURE exception: " + e); }
            EditorApplication.Exit(code);
        }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }

        static bool Execute()
        {
            string outDir = Arg("-ftfOut") ?? Path.Combine("Captures", "ui"), resArg = Arg("-ftfRes");
            Directory.CreateDirectory(outDir);
            var scene = EditorSceneManager.OpenScene(GreyBoxBuilder.ScenePath, OpenSceneMode.Single);
            var rig = new LookCapture.Rig(scene);
            int n = 0, bad = 0;
            string commit = Git();
            foreach (var s in Shots())
                foreach (var r in LookCapture.Resolutions)
                {
                    if (resArg != null && resArg != r[0] + "x" + r[1]) continue;
                    string reason; bool ok;
                    try { ok = Shoot(rig, s, r[0], r[1], outDir, commit, out reason); }
                    catch (Exception e) { ok = false; reason = e.ToString(); }
                    n++; if (!ok) bad++;
                    Debug.Log("FTF-CAPTURE " + (ok ? "ok " : "BAD ") + s.name + "_" + r[0] + "x" + r[1] + " " + reason);
                }
            rig.Dispose();
            Debug.Log("FTF-CAPTURE done: " + n + " captures, " + bad + " bad, out=" + outDir);
            return bad == 0 && n > 0;
        }

        static string Git()
        {
            try
            {
                var p = System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo("git", "rev-parse --short HEAD") { RedirectStandardOutput = true, UseShellExecute = false });
                string s = p.StandardOutput.ReadToEnd().Trim(); p.WaitForExit();
                // provenance: "-dirty" when tracked files outside Captures/ differ from HEAD (DECISIONS LL17)
                var d = System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo("git", "status --porcelain --untracked-files=no -- . \":!Captures\"") { RedirectStandardOutput = true, UseShellExecute = false });
                string dirty = d.StandardOutput.ReadToEnd().Trim(); d.WaitForExit();
                return dirty.Length > 0 && s.Length > 0 ? s + "-dirty" : s;
            }
            catch { return ""; }
        }

        static void SetLayer(GameObject go) { foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = UiLayer; }

        static bool Shoot(LookCapture.Rig rig, Shot s, int W, int H, string outDir, string commit, out string reason)
        {
            var pose = rig.poses.Find(s.pose);
            if (pose == null) { reason = "pose not found: " + s.pose; return false; }
            rig.SetSize(W, H);
            var cam = rig.cam;
            cam.transform.SetPositionAndRotation(pose.position, pose.rotation);
            var e = new CaptureEntry { scenePath = GreyBoxBuilder.ScenePath, scene = "GreyBox", pose = s.pose, state = s.state, timeOfDay = s.timeOfDay, ui = UiMode.None };

            var preset = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(FtfLook.EditorTools.FtfLookAssetBuilder.PresetPath(s.state));
            rig.lookCam.Apply(preset);                    // FOV and state first, so the canvas is placed for the final frustum
            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Dir + s.prefab));
            try
            {
                SetLayer(go);
                var canvas = go.GetComponent<Canvas>();
                if (s.overlay)
                {
                    // the UI camera looks like the final shot, then draws the canvas into the same RT after the look chain
                    rig.uiCam.transform.SetPositionAndRotation(cam.transform.position, cam.transform.rotation);
                    rig.uiCam.fieldOfView = cam.fieldOfView; rig.uiCam.targetTexture = rig.rt;
                    canvas.renderMode = RenderMode.ScreenSpaceCamera; canvas.worldCamera = rig.uiCam; canvas.planeDistance = 1f;
                    var sub = go.GetComponentInChildren<FtfSubtitle>(true); if (sub != null) sub.ShowSample();
                }
                else
                {
                    canvas.renderMode = RenderMode.ScreenSpaceCamera; canvas.worldCamera = cam;
                    canvas.planeDistance = cam.nearClipPlane + FtfUiStyle.MenuPlaneBeyondNear;      // §10.6 step 2: 0.34 vs near 0.3
                }
                go.SetActive(false); go.SetActive(true);     // no player loop: recompute the scaler and canvas placement now
                Canvas.ForceUpdateCanvases();

                var tex = LookCapture.Render(rig, e, pose, W, H, FinalFrame, FinalTime, true);
                UnityEngine.Object.DestroyImmediate(tex);
                Camera viewCam = s.overlay ? rig.uiCam : cam;
                if (s.overlay)
                {
                    rig.uiCam.transform.SetPositionAndRotation(cam.transform.position, cam.transform.rotation);
                    rig.uiCam.fieldOfView = cam.fieldOfView; rig.uiCam.targetTexture = rig.rt; rig.uiCam.cullingMask = 1 << UiLayer;
                    rig.uiCam.Render();
                    rig.uiCam.targetTexture = null;
                }
                var outTex = Read(rig.rt, W, H);
                double mean = Mean(outTex);
                var rois = s.measureC ? TextRois(go, viewCam, W, H) : new List<int[]>();
                string baseName = Path.Combine(outDir, "GreyBox_" + s.name + "_" + W + "x" + H);
                File.WriteAllBytes(baseName + ".png", outTex.EncodeToPNG());
                File.WriteAllText(baseName + ".json", Sidecar(s, W, H, commit, mean, rois, canvas.scaleFactor));
                UnityEngine.Object.DestroyImmediate(outTex);
                reason = "meanLuma=" + mean.ToString("F1", CultureInfo.InvariantCulture) + " rois=" + rois.Count + " canvasScale=" + canvas.scaleFactor.ToString("F3", CultureInfo.InvariantCulture);
                return mean > 0.05;
            }
            finally { UnityEngine.Object.DestroyImmediate(go); rig.uiCam.targetTexture = null; rig.look.useFixedClock = false; }
        }

        static Texture2D Read(RenderTexture rt, int W, int H)
        {
            var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGBA32, false, true);
            tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = prev; return tex;
        }

        static double Mean(Texture2D t)
        {
            var px = t.GetPixels32(); double s = 0;
            for (int i = 0; i < px.Length; i++) s += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b;
            return s / px.Length;
        }

        // tight text boxes (glyph bounds of every visible TMP text, padded 40 px sideways: Tools/look_check.py wants >= 32 px of plain background)
        static List<int[]> TextRois(GameObject root, Camera view, int W, int H)
        {
            var res = new List<int[]>();
            foreach (var t in root.GetComponentsInChildren<TMP_Text>())
            {
                if (!t.enabled || string.IsNullOrEmpty(t.text)) continue;
                t.ForceMeshUpdate();
                var b = t.textBounds;
                var corners = new[] { new Vector3(b.min.x, b.min.y), new Vector3(b.max.x, b.min.y), new Vector3(b.max.x, b.max.y), new Vector3(b.min.x, b.max.y) }
                    .Select(c => t.transform.TransformPoint(c)).ToArray();
                var r = Project(view, corners, W, H);
                if (r != null) res.Add(r);
            }
            return res;
        }

        static int[] Project(Camera cam, Vector3[] pts, int W, int H)
        {
            var proj = Matrix4x4.Perspective(cam.fieldOfView, W / (float)H, cam.nearClipPlane, cam.farClipPlane) * cam.worldToCameraMatrix;
            float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
            foreach (var p in pts)
            {
                var c = proj * new Vector4(p.x, p.y, p.z, 1f);
                if (c.w <= 0.0001f) return null;
                float sx = (c.x / c.w * 0.5f + 0.5f) * W, sy = (c.y / c.w * 0.5f + 0.5f) * H;
                x0 = Mathf.Min(x0, sx); x1 = Mathf.Max(x1, sx); y0 = Mathf.Min(y0, sy); y1 = Mathf.Max(y1, sy);
            }
            x0 -= 40f; x1 += 40f; y0 -= 6f; y1 += 6f;
            float cx0 = Mathf.Clamp(x0, 0, W), cx1 = Mathf.Clamp(x1, 0, W), cy0 = Mathf.Clamp(y0, 0, H), cy1 = Mathf.Clamp(y1, 0, H);
            if (cx1 - cx0 < 4 || cy1 - cy0 < 4) return null;
            return new[] { Mathf.RoundToInt(cx0), Mathf.RoundToInt(H - cy1), Mathf.RoundToInt(cx1 - cx0), Mathf.RoundToInt(cy1 - cy0) };
        }

        static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }

        static string Sidecar(Shot s, int W, int H, string commit, double mean, List<int[]> rois, float scale)
        {
            string rects = "[" + string.Join(", ", rois.Select(r => "[" + r[0] + ", " + r[1] + ", " + r[2] + ", " + r[3] + "]").ToArray()) + "]";
            var sb = new StringBuilder("{\n");
            sb.Append("  \"scene\": \"GreyBox\", \"timeOfDay\": \"" + s.timeOfDay + "\", \"cameraState\": \"" + s.state + "\",\n");
            sb.Append("  \"resolution\": [" + W + ", " + H + "],\n");
            if (s.luma0.HasValue) sb.Append("  \"expectLuma\": [" + F(s.luma0.Value) + ", " + F(s.luma1.Value) + "],\n");
            sb.Append("  \"gitCommit\": \"" + commit + "\", \"capturedUtc\": \"" + DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'") + "\",\n");
            sb.Append("  \"rois\": {\n    \"darkFlat\": [], \"verticalEdge\": [], \"horizontalEdge\": [],\n");
            sb.Append("    \"uiOverlay\": " + (s.overlay ? rects : "[]") + ",\n    \"uiMenu\": " + (!s.overlay ? rects : "[]") + ",\n    \"flatField\": false\n  },\n");
            sb.Append("  \"skip\": [" + string.Join(", ", (s.skip ?? new string[0]).Select(x => "\"" + x + "\"").ToArray()) + "],\n");
            sb.Append("  \"notes\": \"" + (s.notes + "; fixed clock frame " + FinalFrame + "; canvas scale " + F(scale) + "; measured mean luma " + F(mean) + "; RT capture, UI prefab from Assets/FtfLook/UI/Prefabs").Replace("\"", "'") + "\"\n}\n");
            return sb.ToString();
        }
    }
}
