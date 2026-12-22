// RenderCensus.cs  -  what the renderer has to draw, counted at fixed places (FR 12-6). Started by -renderCensus <out.json> (PerfBoot); needs a
// development build for the counters. It enters play in the evening scene without the menu, stops the time (timeScale 0), hides everything
// that moves (traffic, trains, bus) and looks into 8 directions at 8 places. Each view is held for a few frames and the last one is
// counted: draw calls, batches, SetPass calls, triangles, shadow casters, render-texture memory; with 10 or more frames per view also the
// mean CPU and GPU time. The counts do not depend on the machine or the frame rate, so the cloud container (software OpenGL) can compare
// two versions; two runs of one build must give the same numbers. Tools/game/render_census.sh / .bat, render_census.py (comparison).
// Flags (all optional): -censusScene evening|night|day, -censusFrames n (default 3), -censusRes WxH, -censusQuality 0|1|2 (default: the
// player's setting), -censusNoOcclusion (the occlusion data off: what it saves is the difference). Saves and settings are never written. Exit code 0, 2 = could not run, 3 = an exception was logged on the way.
using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game
{
    public sealed class RenderCensus : MonoBehaviour
    {
        struct Spot { public string name; public float x, z, top; public Spot(string n, float x, float z, float top = 4f) { name = n; this.x = x; this.z = z; this.top = top; } }

        // layout points and place ids (iwatsuki_layout.json, places.json); top = height the ground is searched from (under wires, lanterns, the café ceiling)
        static readonly Spot[] Spots =
        {
            new Spot("home", 30.04f, 80.42f), new Spot("p1", -38f, 10f), new Spot("r122_bus_stop", 146.5f, -32.03f), new Spot("p7", 229f, -43f),
            new Spot("cafe_inside", 234.19f, -26f, 1.5f), new Spot("pref2_lanterns", 276.5f, -9.5f), new Spot("mound", -8.33f, 81.97f), new Spot("plaza", 362.53f, 13.87f),
        };
        const int Headings = 8, TimingFrames = 10;

        string outFile, sceneKey = "evening";
        int frames = 3, resW, resH, quality = -1, exceptions;
        bool noOcclusion;

        public static bool Requested(string[] args) { return Array.IndexOf(args, "-renderCensus") >= 0; }

        public void Configure(string[] a)
        {
            outFile = PerfWalk.Arg(a, "-renderCensus");
            if (string.IsNullOrEmpty(outFile) || outFile.StartsWith("-")) outFile = Path.Combine(Application.persistentDataPath, "perf", "render_census.json");
            sceneKey = PerfWalk.Arg(a, "-censusScene") ?? sceneKey;
            int n;
            if (int.TryParse(PerfWalk.Arg(a, "-censusFrames"), out n)) frames = Mathf.Clamp(n, 2, 600);
            if (int.TryParse(PerfWalk.Arg(a, "-censusQuality"), out n)) quality = Mathf.Clamp(n, 0, 2);
            noOcclusion = Array.IndexOf(a, "-censusNoOcclusion") >= 0;
            var res = (PerfWalk.Arg(a, "-censusRes") ?? "").ToLowerInvariant().Split('x');
            if (res.Length == 2 && int.TryParse(res[0], out resW) && int.TryParse(res[1], out resH)) { } else resW = resH = 0;
        }

        void Start() { DontDestroyOnLoad(gameObject); StartCoroutine(Run()); }
        void OnEnable() { Application.logMessageReceived += OnLog; }
        void OnDisable() { Application.logMessageReceived -= OnLog; }
        void OnLog(string text, string stack, LogType type) { if (type == LogType.Exception || type == LogType.Assert) exceptions++; }

        IEnumerator Run()
        {
            Log("start, out " + outFile);
            SaveSystem.SuppressWrites = true;
            while (GameRoot.I == null || GameRoot.I.Get<GamePlayer>() == null) yield return null;
            if (GameRoot.I.sceneKey != sceneKey)
            {
                string path = MenuController.ScenePath(sceneKey);
                if (SceneUtility.GetBuildIndexByScenePath(path) < 0) { Log("FAIL scene not in the build: " + path); yield return Quit(2); yield break; }
                SceneManager.LoadScene(path);
                while (GameRoot.I == null || GameRoot.I.sceneKey != sceneKey || GameRoot.I.Get<GamePlayer>() == null) yield return null;
            }
            yield return null; yield return null;                       // every Start of the scene has run

            GameSettings.Current.pauseOnFocusLoss = false;              // this run only, never saved
            if (quality >= 0) { GameSettings.Current.quality = quality; GameSettings.NotifyChanged(); }
            Application.runInBackground = true;
            GameState.NewGame(sceneKey, sceneKey == "night" ? 22 * 60 + 30 : sceneKey == "day" ? 10 * 60 : 18 * 60 + 40);
            var menus = GameRoot.I.Get<MenuController>();
            if (menus != null) menus.ToolEnterPlay(); else GameRoot.I.SetMode(GameMode.Playing);
            if (resW > 0) Screen.SetResolution(resW, resH, FullScreenMode.Windowed);
            QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
            for (int i = 0; i < 10; i++) yield return null;             // the fade from black, the new resolution
            Time.timeScale = 0f;
            int hidden = HideMoving();

            var player = GameRoot.I.Get<GamePlayer>();
            var cam = player.walkingRig != null ? player.walkingRig.GetComponentInChildren<Camera>() : null;
            if (cam == null) { Log("FAIL no walking camera"); yield return Quit(2); yield break; }
            if (noOcclusion) cam.useOcclusionCulling = false;
            var probe = new PerfProbe(); var renderers = FindObjectsByType<Renderer>(FindObjectsSortMode.None);
            var sb = new StringBuilder(16384);
            sb.Append("{\n  \"scene\": \"").Append(sceneKey).Append("\",\n  \"build\": \"").Append(PerfWalk.Escape(BuildInfo.Label)).Append("\",\n  \"device\": \"").Append(PerfWalk.Escape(SystemInfo.graphicsDeviceName))
              .Append("\",\n  \"screen\": \"").Append(Screen.width).Append('x').Append(Screen.height).Append("\",\n  \"quality\": ").Append(GameSettings.Current.quality)
              .Append(",\n  \"framesPerView\": ").Append(frames).Append(",\n  \"hiddenMoving\": ").Append(hidden).Append(",\n  \"occlusion\": ").Append(cam.useOcclusionCulling ? "true" : "false").Append(",\n  \"views\": [");
            bool first = true; int off = 0, noCounters = 0; long draws = 0, worst = 0;
            foreach (var spot in Spots)
            {
                var feet = PerfWalk.Ground(spot.x, spot.z, spot.top);
                for (int h = 0; h < Headings; h++)
                {
                    float yaw = h * 360f / Headings;
                    player.Teleport(feet, yaw);
                    if (menus != null && GameRoot.I.Mode != GameMode.Playing) { menus.ToolEnterPlay(); Time.timeScale = 0f; }
                    double cpu = 0, gpu = 0; int cpuN = 0, gpuN = 0; var s = new PerfSample();
                    for (int f = 0; f < frames; f++)
                    {
                        yield return null;
                        s = probe.Read();                              // the frame before this one
                        if (f < TimingFrames / 2) continue;            // GPU times come up to four frames late
                        cpu += s.frameMs; cpuN++;
                        if (s.gpuMs >= 0f) { gpu += s.gpuMs; gpuN++; }
                    }
                    var at = cam.transform;
                    if (Mathf.Abs(Mathf.DeltaAngle(at.eulerAngles.y, yaw)) > 0.5f || Vector2.Distance(new Vector2(at.position.x, at.position.z), new Vector2(spot.x, spot.z)) > 0.5f) off++;
                    if (s.drawCalls < 0) noCounters++;
                    draws += Math.Max(0, s.drawCalls); worst = Math.Max(worst, s.drawCalls);
                    if (!first) sb.Append(','); first = false;
                    sb.Append("\n    {\"view\": \"").Append(spot.name).Append('_').Append(((int)yaw).ToString("000")).Append("\", \"drawCalls\": ").Append(s.drawCalls)
                      .Append(", \"batches\": ").Append(s.batches).Append(", \"setPass\": ").Append(s.setPass).Append(", \"triangles\": ").Append(s.triangles)
                      .Append(", \"shadowCasters\": ").Append(s.shadowCasters).Append(", \"rtBytes\": ").Append(s.rtBytes).Append(", \"visibleRenderers\": ").Append(CountVisible(renderers));
                    if (frames >= TimingFrames)
                        sb.Append(", \"frameMs\": ").Append(cpuN > 0 ? PerfWalk.F((float)(cpu / cpuN)) : "null").Append(", \"gpuMs\": ").Append(gpuN > 0 ? PerfWalk.F((float)(gpu / gpuN)) : "null");
                    sb.Append('}');
                }
                Log(spot.name + " done, feet (" + PerfWalk.F(feet.x) + ", " + PerfWalk.F(feet.y) + ", " + PerfWalk.F(feet.z) + ")");
            }
            sb.Append("\n  ],\n  \"viewsOffPose\": ").Append(off).Append(",\n  \"exceptions\": ").Append(exceptions).Append("\n}\n");
            probe.Dispose();
            string dir = Path.GetDirectoryName(Path.GetFullPath(outFile));
            Directory.CreateDirectory(dir);
            File.WriteAllText(outFile, sb.ToString());
            int n = Spots.Length * Headings;
            Log("done: " + n + " views, draw calls mean " + (draws / n).ToString(CultureInfo.InvariantCulture) + " max " + worst + ", " + off + " views off their pose, " + exceptions + " exceptions, " + outFile);
            if (noCounters > 0) Log("FAIL " + noCounters + " views without counters: build with -ftfDev and run with a graphics device");
            Time.timeScale = 1f;
            yield return Quit(noCounters > 0 || off > 0 ? 2 : exceptions > 0 ? 3 : 0);
        }

        /// <summary>Renderers some camera or shadow map drew in the last frame.</summary>
        static int CountVisible(Renderer[] all) { int n = 0; foreach (var r in all) if (r != null && r.isVisible) n++; return n; }

        /// <summary>Vehicles, trains and the bus depend on how fast the scene started: not drawn, and their lights light nothing.</summary>
        static int HideMoving()
        {
            int n = 0;
            foreach (var root in new Component[] { FindFirstObjectByType<Iwatsuki.IwTrafficSystem>(), FindFirstObjectByType<Iwatsuki.IwTrainSystem>(), FindFirstObjectByType<Iwatsuki.IwBusSystem>() })
                if (root != null) n += Hide(root);
            foreach (var rig in FindObjectsByType<Iwatsuki.IwVehicleRig>(FindObjectsInactive.Include, FindObjectsSortMode.None)) n += Hide(rig);
            return n;
        }

        static int Hide(Component root)
        {
            int n = 0;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true)) if (!r.forceRenderingOff) { r.forceRenderingOff = true; n++; }
            foreach (var l in root.GetComponentsInChildren<Light>(true)) l.cullingMask = 0;
            return n;
        }

        static void Log(string line) { Debug.Log("RENDER-CENSUS " + line); }

        IEnumerator Quit(int code)
        {
            yield return null;
            Log("exit " + code);
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit(code);
#endif
        }
    }
}
