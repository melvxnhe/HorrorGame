// LightingDiagCapture.cs  -  debug tooling (M5 player-brightness investigation, DECISIONS LL13). Opens a scene, logs
// LookLabLightingDiag.Describe() ("FTF-DIAG ...") and renders the WalkLiving pose (every look layer off: PPv2 picture, row resampling only) through the same
// LookCapture.Render path as the capture sets, in controlled variants: as is / lightmaps removed / every light off / both.
// Batch:  LookLab.EditorTools.LightingDiagCapture.Run  [-ftfDiagScene <path>] [-ftfDiagPose <pose>] [-ftfOut <dir>]
using System;
using System.Globalization;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class LightingDiagCapture
    {
        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }

        // -ftfDiagDelay N: open the scene, then let the Editor run N update ticks before rendering (edit-mode render outside / after the Editor loop)
        public static void Run()
        {
            int delay; int.TryParse(Arg("-ftfDiagDelay") ?? "0", out delay);
            if (delay <= 0) { RunNow(null); return; }
            var scene = EditorSceneManager.OpenScene(Arg("-ftfDiagScene") ?? SetBuilder.EveningScenePath, OpenSceneMode.Single);
            int ticks = 0;
            EditorApplication.CallbackFunction cb = null;
            cb = () =>
            {
                ticks++;
                if (ticks < delay) { EditorApplication.QueuePlayerLoopUpdate(); return; }
                EditorApplication.update -= cb;
                Debug.Log("FTF-DIAG editor rendering after " + ticks + " Editor update ticks");
                RunNow(scene);
            };
            EditorApplication.update += cb;
        }

        static void RunNow(UnityEngine.SceneManagement.Scene? opened)
        {
            int code = 1;
            try
            {
                string scenePath = Arg("-ftfDiagScene") ?? SetBuilder.EveningScenePath;
                string poseName = Arg("-ftfDiagPose") ?? "WalkLiving";
                string outDir = Arg("-ftfOut") ?? "Captures/diag-editor";
                Directory.CreateDirectory(outDir);
                var scene = opened ?? EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
                var group = BuildPipeline.GetBuildTargetGroup(EditorUserBuildSettings.activeBuildTarget);
                string enc = "?";
                try
                {
                    var m = typeof(PlayerSettings).GetMethod("GetLightmapEncodingQualityForPlatformGroup", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
                    if (m != null) enc = m.Invoke(null, new object[] { group }).ToString();
                }
                catch (Exception e) { enc = "err " + e.GetType().Name; }
                Debug.Log("FTF-DIAG editor activeBuildTarget=" + EditorUserBuildSettings.activeBuildTarget + " lightmapEncoding=" + enc + " scene=" + scenePath);
                string fix = Arg("-ftfDiagFix") ?? "";
                if (fix == "lda") EditorLightingBind.BindNow();
                if (fix == "probes") foreach (var rp in UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None)) { rp.enabled = false; rp.enabled = true; }
                if (fix == "tick") { EditorApplication.QueuePlayerLoopUpdate(); }
                if (fix.Length > 0) Debug.Log("FTF-DIAG editor fix=" + fix);
                Debug.Log("FTF-DIAG editor " + LookLabLightingDiag.Describe());

                var rig = new LookCapture.Rig(scene);
                var pose = rig.poses != null ? rig.poses.Find(poseName) : null;
                if (pose == null) throw new InvalidOperationException("pose " + poseName + " missing");
                const int W = 1920, H = 1080;
                rig.SetSize(W, H);
                var variants = (Arg("-ftfDiagVariants") ?? "asIs,lightmapsOff,lightsOff,lightmapsOffLightsOff,reflOff,lightmapsOffLightsOffReflOff").Split(',');
                foreach (var v in variants)
                {
                    var undo = LookLabLightingDiag.Apply(v.Contains("lightmapsOff"), v.Replace("lightmapsOff", "").Contains("ightsOff"), v.Contains("eflOff"));
                    var e = new CaptureEntry { scenePath = scenePath, scene = Path.GetFileNameWithoutExtension(scenePath), pose = poseName, state = FtfRecipeLook.CameraState.WalkingLit, layers = FtfLayers.None, variant = "allLookOff-" + v };
                    var tex = LookCapture.Render(rig, e, pose, W, H, 1000, 1000f / 60f, false);
                    undo();
                    double sum = 0; var px = tex.GetPixels32();
                    for (int i = 0; i < px.Length; i++) sum += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b;
                    string file = Path.Combine(outDir, "editor_" + e.FileBase(W, H) + ".png");
                    File.WriteAllBytes(file, tex.EncodeToPNG());
                    Debug.Log("FTF-DIAG editor shot " + v + " meanLuma=" + (sum / px.Length).ToString("F2", CultureInfo.InvariantCulture) + " -> " + file);
                    UnityEngine.Object.DestroyImmediate(tex);
                }
                rig.Dispose();
                code = 0;
            }
            catch (Exception e) { Debug.LogError("FTF-DIAG exception: " + e); }
            EditorApplication.Exit(code);
        }

    }
}
