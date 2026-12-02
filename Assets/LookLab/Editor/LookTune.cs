// LookTune.cs  -  demo-only helper used to tune the grey-box exposure (§10.12 item 4). Not part of the standing checks.
// Batch: -executeMethod LookLab.EditorTools.LookTune.Run -ftfTune "WallAlbedo=0.1,NightFillIntensity=0.3;WallAlbedo=0.12" [-ftfOut dir]
// For every ';'-separated set it overrides GreyBoxBuilder's public static exposure fields (float, or Color/Vector3 as
// "a|b|c"), rebuilds the GreyBox scene and renders RoomWide (evening WalkingLit, night WalkingDark, menu Menu) and the
// DeathView pose (night, death on) at 960 x 540 through the real chain, logging the mean luma (FTF-TUNE lines).
// The last set stays built: run GreyBoxBuilder.BuildBatch afterwards to rebuild with the code defaults.
using System;
using System.Globalization;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class LookTune
    {
        public static void Run()
        {
            int code = 0;
            try
            {
                string spec = Arg("-ftfTune") ?? "";
                string outDir = Arg("-ftfOut") ?? "Logs/tune";
                Directory.CreateDirectory(outDir);
                int n = 0;
                foreach (var set in spec.Split(';'))
                {
                    foreach (var kv in set.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries))
                    {
                        var p = kv.Split('=');
                        var f = typeof(GreyBoxBuilder).GetField(p[0].Trim(), BindingFlags.Public | BindingFlags.Static);
                        if (f == null) throw new ArgumentException("unknown field " + p[0]);
                        f.SetValue(null, Parse(f.FieldType, p[1].Trim()));
                    }
                    GreyBoxBuilder.Build();
                    var scene = EditorSceneManager.OpenScene(GreyBoxBuilder.ScenePath, OpenSceneMode.Single);
                    var rig = new LookCapture.Rig(scene);
                    var shots = new[] {
                        Entry("RoomWide", FtfRecipeLook.CameraState.WalkingLit, "evening", false),
                        Entry("RoomWide", FtfRecipeLook.CameraState.WalkingDark, "night", false),
                        Entry("RoomWide", FtfRecipeLook.CameraState.Menu, "menu", false),
                        Entry("DeathView", FtfRecipeLook.CameraState.WalkingDark, "night", true),
                        Entry("DeathView", FtfRecipeLook.CameraState.WalkingDark, "night", false) };
                    string line = "FTF-TUNE set" + n + " [" + set + "]";
                    foreach (var e in shots)
                    {
                        rig.SetSize(960, 540);
                        if (!e.death) e.showDeathProps = e.pose == "DeathView";
                        var tex = LookCapture.Render(rig, e, rig.poses.Find(e.pose), 960, 540, 1000, 1000f / 60f, true);
                        double m = 0; var px = tex.GetPixels32();
                        foreach (var c in px) m += 0.299 * c.r + 0.587 * c.g + 0.114 * c.b;
                        m /= px.Length;
                        File.WriteAllBytes(Path.Combine(outDir, "set" + n + "_" + e.pose + "_" + e.StateName + "_" + e.timeOfDay + ".png"), tex.EncodeToPNG());
                        UnityEngine.Object.DestroyImmediate(tex);
                        line += " " + e.pose + "/" + e.StateName + "/" + e.timeOfDay + "=" + m.ToString("F2", CultureInfo.InvariantCulture);
                    }
                    rig.Dispose();
                    Debug.Log(line);
                    n++;
                }
            }
            catch (Exception e) { Debug.LogError("FTF-TUNE exception: " + e); code = 1; }
            EditorApplication.Exit(code);
        }

        static CaptureEntry Entry(string pose, FtfRecipeLook.CameraState s, string tod, bool death)
        {
            return new CaptureEntry { scenePath = GreyBoxBuilder.ScenePath, scene = "GreyBox", pose = pose, state = s, timeOfDay = tod, death = death };
        }

        static object Parse(Type t, string v)
        {
            if (t == typeof(float)) return float.Parse(v, CultureInfo.InvariantCulture);
            var p = Array.ConvertAll(v.Split('|'), x => float.Parse(x, CultureInfo.InvariantCulture));
            if (t == typeof(Color)) return new Color(p[0], p[1], p[2], 1f);
            if (t == typeof(Vector3)) return new Vector3(p[0], p[1], p[2]);
            throw new ArgumentException("unsupported field type " + t);
        }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }
    }
}
