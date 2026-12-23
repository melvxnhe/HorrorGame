// IwWorldCapture.cs  -  batch captures of the two world scenes through the real look chain (same method as LookLab LookCapture, which this
// assembly may not reference, rule 8 analogue): camera -> PPv2 (AO, bloom) -> FtfRecipeLook (OnRenderImage) into an exact-size ARGB32 RT,
// fixed clock (frame 1000, 3 warm-up renders), PNG + sidecar JSON for Tools/look_check.py, into Captures/world/unity/<Scene>/.
//
// Sets (per scene; evening = WalkingLit x1.3, night = WalkingDark x2.0, FOV 60, §8.1 / §10.4):
//   spawn_<id>     every layout spawn at its eye height, facing and pitch (single views: no per-frame luma target, "luma" and "bleed" skipped)
//   walk_NN        the layout walk route, one frame every IW_WALK_STEP metres (default 6), eye 1.6 m over the ground, pitch -5 (as the Look Lab
//                  walk sets, LIGHTING.md section 13): judge with Tools/walk_mean.py <dir>/walk --target 23.5 (evening) / 12.5 (night)
//   walk2_NN       the same for walk_route_2 (P7, Pref Rd 2, plaza) into <dir>/walk2
// Entry: Iwatsuki.EditorTools.IwWorldCapture.CaptureBatch   [-iwScene Evening|Night|Day] [-iwRes 1920x1080] [-iwOnly <substr>] [-iwNoWalk]
//        [-iwOut <dir>] [-iwNoCull] [-iwNoOcclusion] [-iwCullCheck] [-iwShadowMerge (the shadow casters and meshes of a player build,
//        IwShadowMerge, IwMeshTrim, texture coordinates in 16 bits)] [-iwSince <seconds since 1970> (goes on after a killed run, IwCaptureMemory.Made)]
// The pictures are taken with the occlusion data and the small-prop distances of the game (IwDrawDistance). -iwNoCull takes the same set with
// both off, -iwNoOcclusion with the occlusion data alone off: Tools/unity/picture_diff.py compares two folders. -iwCullCheck renders every view
// again at once without the occlusion data: a pixel that changes by more than 4 of 255 is something that culling hides although it can be seen
// (FR-85), or the sun shadow of a house outside the view, which the engine drops with it (seen at one place, FR-155). Such a view is BAD, and
// its second picture is kept as ..._noocc.png. How much culling saves: Tools/game/render_census.sh.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwWorldCapture
    {
        const int FinalFrame = 1000, FirstWarmup = 3;
        static int WarmupShots = FirstWarmup;                                  // 3 for the first picture of a run (shaders, probes, render targets); then 1: the picture has no history (no TAA, no auto exposure)
        const float FinalTime = 1000f / 60f, Fov = 60f, WalkPitch = -5f;

        /// <summary>Another scene file than the time set's own (IwWorldLab.cs); null = the town scene.</summary>
        public static string SceneOverride;
        /// <summary>The lab's own -iwScene, -iwOut and -iwOnly for one of several runs; null = the command line.</summary>
        public static string TimeOverride, OutOverride, OnlyOverride;

        /// <summary>Raised after a scene is opened for capture, before the first shot. Game.Editor registers its start-state hook.</summary>
        public static event Action<IwTimeSet> BeforeCapture;

        class Shot { public string set, name; public Vector3 pos; public Quaternion rot; public string notes; public float at; }
        [Serializable] class ExtraShot { public string set, name; public float[] pos; public float yaw, pitch, at; }
        [Serializable] class ExtraShots { public ExtraShot[] items; }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }
        static bool Flag(string name) { return Environment.GetCommandLineArgs().Contains(name); }
        static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }

        [MenuItem("Tools/Iwatsuki/Capture World Scenes")] static void Menu() { Execute(); }

        public static void CaptureBatch()
        {
            int code = 1;
            try { code = Execute() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CAPTURE exception: " + e); }
            EditorApplication.Exit(code);
        }

        internal static bool Execute()
        {
            int W = 1920, H = 1080;
            var res = Arg("-iwRes");
            if (res != null) { var p = res.Split('x'); W = int.Parse(p[0]); H = int.Parse(p[1]); }
            float step = 6f;
            float.TryParse(Environment.GetEnvironmentVariable("IW_WALK_STEP") ?? "6", NumberStyles.Float, CultureInfo.InvariantCulture, out step);
            if (step < 0.5f) step = 6f;
            string only = OnlyOverride ?? Arg("-iwOnly"), sceneArg = TimeOverride ?? Arg("-iwScene");
            string commit = IwEditorUtil.GitCommit(), outDir = OutOverride ?? Arg("-iwOut") ?? IwWorldConfig.CaptureDir;
            bool noCull = Flag("-iwNoCull"), noOcclusion = noCull || Flag("-iwNoOcclusion"), cullCheck = Flag("-iwCullCheck") && !noOcclusion;
            int n = 0, bad = 0, kept = 0;
            foreach (var ts in IwWorldConfig.All)
            {
                if (sceneArg != null && !string.Equals(sceneArg, ts.name, StringComparison.OrdinalIgnoreCase)) continue;
                string path = SceneOverride ?? IwWorldConfig.ScenePath(ts);
                if (!File.Exists(path)) { Debug.LogError("FTF-CAPTURE scene missing: " + path + " (run IwWorldBuilder.BuildAllBatch)"); bad++; continue; }
                var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                if (Flag("-iwShadowMerge")) { IwShadowMerge.Merge(scene, IwShadowMerge.Shared()); IwMeshTrim.Trim(scene, true); }
                IwEditorUtil.BindLightingNow();                                        // LL13: baked reflection probes bound as in the player
                // Phase C: the evening scene also has the main-menu rig ("MenuRig"); capture through the walking rig.
                var lookCam = UnityEngine.Object.FindObjectsByType<FtfLookCamera>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                    .OrderBy(lc => lc.GetComponentInParent<FtfViewpointRig>(true) != null && lc.GetComponentInParent<FtfViewpointRig>(true).name == "MenuRig" ? 1 : 0)
                    .FirstOrDefault();
                if (lookCam == null) { Debug.LogError("FTF-CAPTURE " + ts.name + ": no FtfLookCamera (walking rig missing)"); bad++; continue; }
                var look = lookCam.GetComponent<FtfRecipeLook>(); var cam = lookCam.GetComponent<Camera>();
                if (lookCam.look == null) lookCam.look = look;
                for (var t = lookCam.transform; t != null; t = t.parent) t.gameObject.SetActive(true);
                var em = UnityEngine.Object.FindFirstObjectByType<IwNightEmissives>();
                if (em != null && !ts.day) em.Apply(ts.night);          // day: the builder's day materials stay (W33)
                var state = ts.night ? FtfRecipeLook.CameraState.WalkingDark : FtfRecipeLook.CameraState.WalkingLit;
                var preset = AssetDatabase.LoadAssetAtPath<FtfLookPreset>(FtfLookAssetBuilder.PresetPath(state));
                if (preset == null) { Debug.LogError("FTF-CAPTURE preset missing for " + state); bad++; continue; }
                lookCam.Apply(preset);
                // Phase C (review C2-B M1): the game puts its start state on the scene here (light switches), which edit mode never runs.
                var hook = BeforeCapture; if (hook != null) { hook(ts); IwEditorUtil.FillProbeVolumes(); }      // the open cafe has other probes
                PoseTrain(ts, Environment.GetEnvironmentVariable("IW_TRAIN_AT"));     // Living Iwatsuki M4: a train in the picture
                cam.fieldOfView = Fov;
                // Camera.Render in the Editor does not run the player's IwDrawDistance hooks
                cam.useOcclusionCulling = !noOcclusion;
                if (noCull) IwDrawDistance.SetDistances(0f, 0f); else IwDrawDistance.SetDistances(IwDrawDistance.DefaultShadow, IwDrawDistance.DefaultDraw);
                IwDrawDistance.Apply(RenderSettings.sun); IwDrawDistance.Apply(cam);

                var shots = Shots(ts, step, Flag("-iwNoWalk"));
                var rt = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear) { name = "IwCaptureRT", antiAliasing = 1 };
                rt.Create(); int taken = 0; IwCaptureMemory.Free("scene open");
                string outRoot = Path.Combine(outDir, ts.sceneName);
                foreach (var s in shots)
                {
                    string file = ts.sceneName + "_" + ts.name.ToLowerInvariant() + "_" + state + "_" + s.name + "_" + W + "x" + H;
                    if (only != null && !file.Contains(only)) continue;
                    string dir = Path.Combine(outRoot, s.set); Directory.CreateDirectory(dir); string json = Path.Combine(dir, file + ".json");
                    if (IwCaptureMemory.Made(json)) { n++; kept++; continue; }
                    cam.transform.SetPositionAndRotation(s.pos, s.rot);
                    IwSmallLife.Pose(s.at);
                    var tex = Render(cam, look, rt, W, H);
                    double mean = MeanLuma(tex);
                    File.WriteAllBytes(Path.Combine(dir, file + ".png"), tex.EncodeToPNG());
                    File.WriteAllText(json, Sidecar(ts, state, W, H, commit, mean, s));
                    string hidden = null;
                    if (cullCheck)
                    {
                        cam.useOcclusionCulling = false; var all = Render(cam, look, rt, W, H); cam.useOcclusionCulling = true;
                        int most, px = Changed(tex, all, out most);
                        if (px > 0) { hidden = " (CULLING hides something: " + px + " pixels, up to " + most + " of 255)"; File.WriteAllBytes(Path.Combine(dir, file + "_noocc.png"), all.EncodeToPNG()); }
                        UnityEngine.Object.DestroyImmediate(all);
                    }
                    UnityEngine.Object.DestroyImmediate(tex);
                    if (taken++ == 0) IwCaptureMemory.Free("first picture");            // shaders, render targets and the driver's copies are there now
                    n++; bool ok = mean > 0.05 && hidden == null; if (!ok) { bad++; IwCaptureMemory.Unmake(json); }
                    Debug.Log("FTF-CAPTURE " + (ok ? "ok " : "BAD ") + file + " meanLuma=" + F(mean) + (mean > 0.05 ? "" : " (BLACK)") + hidden + " [" + IwCaptureMemory.Megabytes("VmRSS") + " MB]");
                }
                look.useFixedClock = false; IwSmallLife.Pose(0f);
                rt.Release(); UnityEngine.Object.DestroyImmediate(rt);
            }
            Debug.Log("FTF-CAPTURE done: " + n + " captures, " + bad + " bad, " + (kept > 0 ? kept + " of them made before the run was killed, " : "") + "out=" + outDir + (noCull ? " (culling off)" : noOcclusion ? " (occlusion off)" : ""));
            return bad == 0 && n > 0;
        }

        /// <summary>IW_TRAIN_AT = "<dir>:<seconds>" (dir 0 east / 1 west): steps the scene's IwTrainSystem through the first isolated train of
        /// that direction after 19:00 until <seconds> relative to the moment its front reaches the crossing (negative = still approaching),
        /// so the train, the barrier arms, the lamps and the arrows are where they would be in play.</summary>
        static void PoseTrain(IwTimeSet ts, string spec)
        {
            if (string.IsNullOrEmpty(spec)) return;
            var parts = spec.Split(':');
            int dir = int.Parse(parts[0], CultureInfo.InvariantCulture);
            float rel = float.Parse(parts[1], CultureInfo.InvariantCulture);
            var sys = UnityEngine.Object.FindFirstObjectByType<IwTrainSystem>(FindObjectsInactive.Include);
            if (sys == null) { Debug.LogWarning("FTF-CAPTURE " + ts.name + ": IW_TRAIN_AT set but no IwTrainSystem"); return; }
            if (sys.crossing != null) sys.crossing.Init();
            sys.Init();
            var p = sys.Plan; int k = -1;
            for (int i = 0; i < p.trains.Length && k < 0; i++)
            {
                var c = p.trains[i];
                if (c.dir != dir || c.tA < 19f * 3600f) continue;
                bool alone = true;
                for (int j = 0; j < p.trains.Length; j++) if (j != i && Mathf.Abs(p.trains[j].tBell - c.tBell) < 240f) alone = false;
                if (alone) k = i;
            }
            if (k < 0) { Debug.LogWarning("FTF-CAPTURE no isolated train for IW_TRAIN_AT " + spec); return; }
            var tr = p.trains[k];
            float tEnd = tr.tHit + rel;
            for (float t = tr.tEnter - 1f; t < tEnd; t += 0.05f) sys.Step(t, 0.05f);
            foreach (var b in UnityEngine.Object.FindObjectsByType<IwLightBreath>(FindObjectsSortMode.None)) b.Refresh();     // the red light on the road follows the lamps
            Physics.SyncTransforms();
            Debug.Log("FTF-CAPTURE " + ts.name + ": train dir " + dir + " (arrival " + F(tr.tA / 3600.0) + " h) posed at " + F(rel) + " s from the crossing; bell " +
                      (sys.crossing != null && sys.crossing.BellOn) + ", arms down " + F(sys.crossing != null ? sys.crossing.Down : 0f));
        }

        static List<Shot> Shots(IwTimeSet ts, float step, bool noWalk)
        {
            var l = new List<Shot>();
            Physics.SyncTransforms();
            foreach (var sp in UnityEngine.Object.FindObjectsByType<IwSpawnPoint>(FindObjectsSortMode.None).OrderBy(s => s.id))
                l.Add(new Shot { set = "spawns", name = "spawn_" + sp.id, pos = sp.Eye, rot = sp.ViewRotation,
                                 notes = "spawn '" + sp.id + "' facing " + F(sp.facing) + " pitch " + F(sp.pitch) + "; " + sp.note });
            // Extra fixed views (e.g. Tools/game/cafe_shots.json, phase C): env IW_EXTRA_SHOTS = path of a JSON array of
            // {set, name, pos [x, y, z], yaw, pitch, at}; each lands in its own set folder. at = seconds of game time for wind and small life
            // (0: the still moment of every other picture); views 0.1 s apart make a motion series (FR-389).
            string extra = Environment.GetEnvironmentVariable("IW_EXTRA_SHOTS");
            if (!string.IsNullOrEmpty(extra) && File.Exists(extra))
            {
                var list = JsonUtility.FromJson<ExtraShots>("{\"items\":" + File.ReadAllText(extra) + "}");
                if (list != null && list.items != null)
                    foreach (var e in list.items)
                        if (e.pos != null && e.pos.Length == 3)
                            l.Add(new Shot { set = string.IsNullOrEmpty(e.set) ? "extra" : e.set, name = e.name, pos = new Vector3(e.pos[0], e.pos[1], e.pos[2]),
                                             rot = Quaternion.Euler(e.pitch, e.yaw, 0f), at = e.at, notes = "extra view from " + Path.GetFileName(extra) + "; no luma target" });
            }
            if (noWalk) return l;
            IwLayout L;
            try { L = IwLayout.Load(); } catch (Exception e) { Debug.LogWarning("FTF-CAPTURE no layout, walk set skipped: " + e.Message); return l; }
            foreach (var route in L.WalkRoutes())
            {
                string set = route.Key == "walk_route" ? "walk" : "walk2";          // walk_route_2 -> its own folder (own walk mean)
                var samples = IwLayout.Sample(route.Value, step);
                for (int i = 0; i < samples.Count; i++)
                {
                    var p = samples[i].Key; var t = samples[i].Value;
                    bool real; var g = IwWorldBuilder.GroundAt(p, out real);
                    float yaw = Mathf.Atan2(t.x, t.y) * Mathf.Rad2Deg;
                    l.Add(new Shot { set = set, name = set + "_" + i.ToString("000"), pos = new Vector3(p.x, (g ?? 0f) + 1.6f, p.y), rot = Quaternion.Euler(-WalkPitch, yaw, 0f),
                                     notes = route.Key + " frame " + i + " of " + samples.Count + " at " + F(i * step) + " m, yaw " + F(yaw) + (real ? "" : " (safety floor only)") +
                                             "; no per-frame luma target: the walk mean is judged (Tools/walk_mean.py, G28)" });
                }
            }
            return l;
        }

        static Texture2D Render(Camera cam, FtfRecipeLook look, RenderTexture rt, int W, int H)
        {
            Texture2D tex = null;
            int total = WarmupShots + 1; int w; WarmupShots = int.TryParse(Environment.GetEnvironmentVariable("IW_WARMUP"), out w) ? w : 1;
            for (int i = 0; i < total; i++)
            {
                bool last = i == total - 1;
                look.SetFixedClock(last ? FinalFrame : FinalFrame - (total - i), last ? FinalTime : FinalTime - (total - i) / 60f);
                cam.targetTexture = rt; cam.Render(); cam.targetTexture = null;
                if (last)
                {
                    var prev = RenderTexture.active; RenderTexture.active = rt;
                    tex = new Texture2D(W, H, TextureFormat.RGBA32, false, true);
                    tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
                    RenderTexture.active = prev;
                }
            }
            return tex;
        }

        /// <summary>Pixels in which two pictures of one view differ by more than the rounding of the renderer (up to 3 of 255 measured in a channel).</summary>
        static int Changed(Texture2D a, Texture2D b, out int most)
        {
            var x = a.GetPixels32(); var y = b.GetPixels32(); int n = 0; most = 0;
            for (int i = 0; i < x.Length; i++)
            {
                int d = Math.Max(Math.Abs(x[i].r - y[i].r), Math.Max(Math.Abs(x[i].g - y[i].g), Math.Abs(x[i].b - y[i].b)));
                if (d > 4) n++;
                most = Math.Max(most, d);
            }
            return n;
        }

        static double MeanLuma(Texture2D t)
        {
            var px = t.GetPixels32(); double s = 0;
            for (int i = 0; i < px.Length; i++) s += 0.299 * px[i].r + 0.587 * px[i].g + 0.114 * px[i].b;
            return s / px.Length;
        }

        // Tools/README.md sidecar schema; single street views have no §10.12 luma target and no marker ROIs: "luma" and "bleed" skipped
        static string Sidecar(IwTimeSet ts, FtfRecipeLook.CameraState state, int W, int H, string commit, double mean, Shot s)
        {
            var sb = new StringBuilder();
            sb.Append("{\n");
            sb.Append("  \"scene\": \"" + ts.sceneName + "\", \"timeOfDay\": \"" + ts.name.ToLowerInvariant() + "\", \"cameraState\": \"" + state + "\",\n");
            sb.Append("  \"resolution\": [" + W + ", " + H + "],\n");
            sb.Append("  \"gitCommit\": \"" + commit + "\", \"capturedUtc\": \"" + DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'") + "\",\n");
            sb.Append("  \"camera\": {\"pos\": [" + F(s.pos.x) + ", " + F(s.pos.y) + ", " + F(s.pos.z) + "], \"euler\": [" + F(s.rot.eulerAngles.x) + ", " + F(s.rot.eulerAngles.y) + ", 0], \"fov\": " + F(Fov) + "},\n");
            // (b) skipped as in the Look Lab interior / walk sets (HANDOVER trap): street frames have no sharp flat-surround edge; the auto edge
            // search picks perspective lines (wires, kerbs) as "horizontal" edges and fails on their vertical width (first Unity run 2026-12-09)
            sb.Append("  \"skip\": [\"bleed\", \"luma\"],\n");
            sb.Append("  \"notes\": \"" + (s.notes + "; (b) skipped: no sharp flat-surround edge in a street view (checked in the grey-box); fixed clock frame " + FinalFrame + "; measured mean luma " + F(mean) + "; RT capture").Replace("\"", "'").Replace("\\", "/") + "\"\n}\n");
            return sb.ToString();
        }
    }
}
