// MenuTownCapture.cs  -  the real main menu over the real town (finding FR 02-17: until now the menu was only ever seen on a flat grey
// card or in the Look Lab room). Batch: Game.EditorTools.MenuTownCapture.CaptureBatch [-menuRes 1920x1080,3440x1440] [-iwOut <dir>]
// Opens the assembled, baked evening scene (never saved), switches to the menu rig with the Menu preset of the look (§10.5: no PPv2),
// shows the page "main" on its own canvas (Screen Space - Camera, §10.6: rendered into the picture and smeared by the look) and writes
// start, middle and end of the camera glide without saves, and the start with saves ("Continue" and its line), as PNG + sidecar JSON
// into Captures/menu_town. With -menuPoses <json> it draws the menu over each pose of that list instead (to choose the backdrop). Then: python3 Tools/look_check.py Captures/menu_town (mean 19.55-26.45, §10.12 "menu about 23").
// Edit mode: no cars, trains, sounds or fades; the picture is what a player sees some seconds after the start, without the traffic.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using FtfLook.EditorTools;
using Iwatsuki;
using Iwatsuki.EditorTools;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;

namespace Game.EditorTools
{
    public static class MenuTownCapture
    {
        const string DefaultOut = "Captures/menu_town";
        const int FinalFrame = 1000, WarmupShots = 3;
        const float FinalTime = 1000f / 60f;

        static string Arg(string name, string fallback)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return fallback;
        }
        static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }

        public static void CaptureBatch()
        {
            int code = 1;
            try { code = Execute() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CAPTURE exception: " + e); }
            EditorApplication.Exit(code);
        }

        static bool Execute()
        {
            string path = GameAssembler.ScenePaths[0], outDir = Arg("-iwOut", DefaultOut);
            if (!File.Exists(path)) { Debug.LogError("FTF-CAPTURE scene missing: " + path); return false; }
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            IwEditorUtil.BindLightingNow();
            GameRoot game = null;
            foreach (var go in scene.GetRootGameObjects()) if (go.name == GameAssembler.RootName) game = go.GetComponent<GameRoot>();
            var menus = game != null ? game.GetComponentInChildren<MenuController>(true) : null;
            var rig = game != null ? game.menuRig : null;
            if (menus == null || menus.mainCanvas == null || rig == null) { Debug.LogError("FTF-CAPTURE " + path + ": no main menu (run GameAssembler.AssembleAllBatch)"); return false; }

            string saves0 = SaveSystem.DirectoryOverride, saves = Path.GetFullPath("Temp/menu_town_saves");
            if (Directory.Exists(saves)) Directory.Delete(saves, true);
            Directory.CreateDirectory(saves);
            try
            {
                SaveSystem.DirectoryOverride = saves; SaveSystem.InvalidateInfoCache();
                // the start state of the scene, which edit mode never runs
                Call(game, "Awake"); Call(menus, "Awake");
                if (GameFonts.Japanese != null) GameFonts.PatchLoaded();               // Japanese place names in the "Continue" line (made here: edit mode has no GameFonts.Boot)
                foreach (var sw in UnityEngine.Object.FindObjectsByType<LightSwitch>(FindObjectsInactive.Include, FindObjectsSortMode.None)) sw.ApplyNow();
                var em = UnityEngine.Object.FindFirstObjectByType<IwNightEmissives>();
                if (em != null) em.Apply(false);
                // the menu rig in place of the walking rig
                if (game.walkingRig != null) game.walkingRig.gameObject.SetActive(false);
                rig.gameObject.SetActive(true);
                var lookCam = rig.GetComponent<FtfLookCamera>(); var cam = rig.GetComponent<Camera>(); var glide = rig.GetComponent<MenuBackdropGlide>();
                var preset = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(FtfLookAssetBuilder.PresetPath(FtfRecipeLook.CameraState.Menu));
                if (lookCam == null || cam == null || glide == null || preset == null)
                { Debug.LogError("FTF-CAPTURE menu rig: look camera " + (lookCam != null) + ", camera " + (cam != null) + ", glide " + (glide != null) + ", preset " + (preset != null)); return false; }
                if (lookCam.look == null) lookCam.look = rig.GetComponent<FtfRecipeLook>();
                lookCam.Apply(preset);
                cam.fieldOfView = rig.fieldOfView;
                IwDrawDistance.SetDistances(IwDrawDistance.DefaultShadow, IwDrawDistance.DefaultDraw);
                IwDrawDistance.Apply(RenderSettings.sun); IwDrawDistance.Apply(cam);
                game.SetMode(GameMode.Menu);

                string commit = IwEditorUtil.GitCommit(), posesFile = Arg("-menuPoses", "");
                Scout[] scout = posesFile.Length > 0 ? JsonUtility.FromJson<ScoutList>("{\"items\":" + File.ReadAllText(posesFile) + "}").items : null;
                Physics.SyncTransforms();
                int n = 0, bad = 0;
                Directory.CreateDirectory(outDir);
                foreach (var res in Arg("-menuRes", "1920x1080,3440x1440").Split(','))
                {
                    var p = res.Split('x'); int w = int.Parse(p[0], CultureInfo.InvariantCulture), h = int.Parse(p[1], CultureInfo.InvariantCulture);
                    var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear) { name = "MenuTownRT", antiAliasing = 1 };
                    rt.Create();
                    cam.targetTexture = rt; cam.aspect = w / (float)h;
                    var shots = new List<(string shot, float at, bool withSaves, Scout pose)>();
                    if (scout != null)
                    {
                        var found = MenuPoseFinder.Find(IwLayout.Load());               // what the next assembly would take, without an assembly
                        Debug.Log("FTF-CAPTURE menu pose finder: " + (found.found ? found.where + ", " + found.posA.ToString("F2") + " " + found.eulerA.ToString("F1") + ", " + found.distance.ToString("F1") + " m, " + found.angle.ToString("F0") + " deg, clear " + found.clearA + "/" + found.clearB + ", near " + found.near + ", posts " + found.posts : "nothing: ") + " " + found.note);
                        foreach (var s in scout) shots.Add(("scout_" + s.name, 0f, false, s));
                        if (found.found)
                        {
                            shots.Insert(0, ("found_start", 0f, false, new Scout { x = found.posA.x, z = found.posA.z, yaw = found.eulerA.y, pitch = found.eulerA.x }));
                            shots.Insert(1, ("found_end", 0f, false, new Scout { x = found.posB.x, z = found.posB.z, yaw = found.eulerB.y, pitch = found.eulerB.x }));
                        }
                    }
                    else { shots.Add(("glide_start", 0f, false, null)); shots.Add(("glide_middle", 0.5f, false, null)); shots.Add(("glide_end", 1f, false, null)); shots.Add(("with_saves", 0f, true, null)); }
                    foreach (var (shot, at, withSaves, pose) in shots)
                    {
                        WriteSaves(saves, withSaves);
                        if (pose == null) glide.Apply(at);
                        else rig.transform.SetPositionAndRotation(OnGround(pose), Quaternion.Euler(pose.pitch, pose.yaw, 0f));
                        ShowMain(menus, cam, w, h);
                        var tex = Render(cam, lookCam.look, rt, w, h);
                        double mean = MeanLuma(tex);
                        string file = scene.name + "_menu_Menu_" + shot + "_" + w + "x" + h;
                        File.WriteAllBytes(Path.Combine(outDir, file + ".png"), tex.EncodeToPNG());
                        File.WriteAllText(Path.Combine(outDir, file + ".json"), Sidecar(scene.name, w, h, commit, cam, mean, shot));
                        UnityEngine.Object.DestroyImmediate(tex);
                        bool ok = mean > 0.05 && menus.Top != null && menus.mainCanvas.isActiveAndEnabled; n++; if (!ok) bad++;
                        Debug.Log("FTF-CAPTURE " + (ok ? "ok " : "BAD ") + file + " meanLuma=" + F(mean) + " page=" + (menus.Top != null ? menus.Top.pageId : "none") + " version='" + (menus.versionLabel != null ? menus.versionLabel.text : "") + "'");
                    }
                    cam.targetTexture = null; rt.Release(); UnityEngine.Object.DestroyImmediate(rt);
                }
                Debug.Log("FTF-CAPTURE done: " + n + " captures, " + bad + " bad, out=" + outDir);
                return n > 0 && bad == 0;
            }
            finally { SaveSystem.DirectoryOverride = saves0; SaveSystem.InvalidateInfoCache(); }
        }

        /// <summary>-menuPoses: a JSON array of poses to try for the backdrop, x / z in metres, eye height above the ground there (FR-370).</summary>
        [Serializable] sealed class Scout { public string name; public float x, z, eye = MenuPoseFinder.EyeHeight, yaw, pitch; }
        [Serializable] sealed class ScoutList { public Scout[] items; }

        static Vector3 OnGround(Scout s)
        {
            RaycastHit h;
            float g = Physics.Raycast(new Vector3(s.x, 2.5f, s.z), Vector3.down, out h, 10f, ~0, QueryTriggerInteraction.Ignore) ? h.point.y : 0f;
            return new Vector3(s.x, g + s.eye, s.z);
        }

        /// <summary>Private lifecycle methods of the run-time classes (UiStressTest does the same).</summary>
        static void Call(object o, string method) { o.GetType().GetMethod(method, BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public).Invoke(o, null); }

        static void WriteSaves(string dir, bool some)
        {
            foreach (var f in Directory.GetFiles(dir)) File.Delete(f);
            if (some)
                for (int slot = 1; slot <= 2; slot++)
                {
                    var d = new SaveData { kind = SaveKind.Manual, slot = slot, placeName = "よたか珈琲店", playSeconds = 2520f, scene = "evening", clockMinutes = 19 * 60 + 40 - slot };
                    d.savedUtc = DateTime.UtcNow.AddMinutes(-slot).ToString("o", CultureInfo.InvariantCulture);
                    File.WriteAllText(SaveSystem.PathOf(SaveKind.Manual, slot), JsonUtility.ToJson(d, true));
                }
            SaveSystem.InvalidateInfoCache();
        }

        static void ShowMain(MenuController menus, Camera cam, int w, int h)
        {
            menus.ClearStack();
            Call(menus, "ShowMain");
            var canvas = menus.mainCanvas;
            canvas.GetComponent<FtfMenuCanvasBinder>().Bind(cam);
            var scaler = canvas.GetComponent<CanvasScaler>();                          // reads the screen, not the capture texture: GameUi.ConfigureScaler (Expand) by hand
            if (scaler != null) { scaler.enabled = false; canvas.scaleFactor = Mathf.Min(w / scaler.referenceResolution.x, h / scaler.referenceResolution.y); }
            for (int i = 0; i < 2; i++)                                                // the second pass lays out with the final canvas size
            {
                Canvas.ForceUpdateCanvases();
                LayoutRebuilder.ForceRebuildLayoutImmediate((RectTransform)canvas.transform);
                foreach (var t in canvas.GetComponentsInChildren<TMP_Text>(false)) t.ForceMeshUpdate(true, true);
            }
        }

        static Texture2D Render(Camera cam, FtfRecipeLook look, RenderTexture rt, int w, int h)
        {
            for (int i = WarmupShots; i >= 0; i--) { look.SetFixedClock(FinalFrame - i, FinalTime - i / 60f); cam.Render(); }
            look.useFixedClock = false;
            var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false, true);
            tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            RenderTexture.active = prev;
            return tex;
        }

        static double MeanLuma(Texture2D t)
        {
            var px = t.GetPixels32(); double s = 0;
            for (int i = 0; i < px.Length; i++) s += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b;
            return s / px.Length;
        }

        // Tools/README.md sidecar schema; the menu has a §10.12 luma target, so "luma" is checked here (IwWorldCapture skips it)
        static string Sidecar(string scene, int w, int h, string commit, Camera cam, double mean, string shot)
        {
            Vector3 p = cam.transform.position, e = cam.transform.eulerAngles;
            return "{\n" +
                "  \"scene\": \"" + scene + "\", \"timeOfDay\": \"menu\", \"cameraState\": \"Menu\",\n" +
                "  \"resolution\": [" + w + ", " + h + "],\n" +
                "  \"gitCommit\": \"" + commit + "\", \"capturedUtc\": \"" + DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture) + "\",\n" +
                "  \"camera\": {\"pos\": [" + F(p.x) + ", " + F(p.y) + ", " + F(p.z) + "], \"euler\": [" + F(e.x) + ", " + F(e.y) + ", 0], \"fov\": " + F(cam.fieldOfView) + "},\n" +
                "  \"skip\": [\"bleed\"],\n" +
                "  \"notes\": \"main menu over the town, " + shot + "; (b) skipped: no sharp flat-surround edge in a street view; fixed clock frame " + FinalFrame + "; measured mean luma " + F(mean) + "; RT capture\"\n}\n";
        }
    }
}
