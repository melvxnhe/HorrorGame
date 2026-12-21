// PerfWalk.cs  -  an automatic, repeatable performance walk (Living Iwatsuki M0, Design/TownLife/PLAN.md "Performance").
// Started by the command-line flag -perfWalk (PerfBoot). It enters play in the wanted scene without the menu, walks the player along the
// layout's walk routes at walking speed (1.5 m/s, the real controller, head bob and all), records every frame and writes:
//   <out>/perf_<scene>_<route>.csv   one row per frame (frame, main, render ms; GC bytes; draws, batches, setpass, triangles; town life)
//   <out>/perf_summary_<scene>.json  per route: frames, mean fps, frame-time p50 / p95 / p99 / max, share of frames over 16.7 / 33.3 ms,
//                                    mean main-thread ms, GC bytes per frame (mean, max, frames with GC), draw calls (mean, max), town
//                                    life ms (mean, max per slot)
// and the same summary as "PERF-WALK" lines in the player log, then quits: exit code 0, 2 = could not run, 3 = an exception was logged on
// the way (Unity itself runs on after one). Saves are never written (SaveSystem.SuppressWrites).
// Flags (all optional):
//   -perfWalk [outDir]        default <persistentDataPath>/perf/<yyyyMMdd_HHmmss>
//   -perfScene evening|night|day   default: the scene the build starts in
//   -perfRoutes a,b           default walk_route,walk_route_2
//   -perfClock HH:MM          game clock at the start (default 18:40 evening, 22:30 night, 10:00 day)
//   -perfVsync                keep vSync (default off during the walk, so the numbers show the headroom)
//   -perfStay                 do not quit at the end
//   -perfRes WxH              windowed resolution for the walk (default: the player's settings; the cloud script passes 1280x720)
// The walk turns off "pause on focus loss" for this run only (not saved): an unfocused Xvfb window would otherwise open the pause
// menu and stop the clock. If anything still pauses the game, the walk resumes it (counted as "resumes" in the log).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game
{
    public sealed class PerfWalk : MonoBehaviour
    {
        [Serializable] class RouteFile { public RouteData[] routes; }
        [Serializable] class RouteData { public string name; public float[] x; public float[] z; }

        public const float WarmSeconds = 3f, TurnRate = 120f, ReachRadius = 0.6f, StuckSeconds = 3f;

        string outDir, sceneKey;
        string[] routeNames = { "walk_route", "walk_route_2" };
        float clockMinutes = -1f;
        bool keepVsync, stay;
        PerfProbe probe;
        readonly List<PerfSample> samples = new List<PerfSample>(100000);
        readonly StringBuilder summary = new StringBuilder(4096);
        public bool Finished { get; private set; }

        public static bool Requested(string[] args) { return Array.IndexOf(args, "-perfWalk") >= 0; }

        public void Configure(string[] a)
        {
            int i = Array.IndexOf(a, "-perfWalk");
            outDir = i >= 0 && i + 1 < a.Length && !a[i + 1].StartsWith("-") ? a[i + 1]
                : Path.Combine(Application.persistentDataPath, "perf", DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture));
            sceneKey = Arg(a, "-perfScene");
            var r = Arg(a, "-perfRoutes"); if (!string.IsNullOrEmpty(r)) routeNames = r.Split(',');
            var c = Arg(a, "-perfClock");
            if (!string.IsNullOrEmpty(c))
            {
                var p = c.Split(':'); int h, m;
                if (p.Length == 2 && int.TryParse(p[0], out h) && int.TryParse(p[1], out m)) clockMinutes = h * 60 + m;
            }
            keepVsync = Array.IndexOf(a, "-perfVsync") >= 0;
            stay = Array.IndexOf(a, "-perfStay") >= 0;
            var res = Arg(a, "-perfRes");
            if (!string.IsNullOrEmpty(res)) { var q = res.ToLowerInvariant().Split('x'); int w, h; if (q.Length == 2 && int.TryParse(q[0], out w) && int.TryParse(q[1], out h)) { resW = w; resH = h; } }
        }

        int resW, resH, resumes;

        internal static string Arg(string[] a, string key)
        {
            int i = Array.IndexOf(a, key);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
        }

        void Start() { DontDestroyOnLoad(gameObject); StartCoroutine(Run()); }

        int exceptions;
        void OnEnable() { Application.logMessageReceived += OnLog; }
        void OnDisable() { Application.logMessageReceived -= OnLog; }
        void OnLog(string text, string stack, LogType type) { if (type == LogType.Exception || type == LogType.Assert) exceptions++; }

        IEnumerator Run()
        {
            Log("start, out " + outDir);
            while (GameRoot.I == null || GameRoot.I.Get<GamePlayer>() == null) yield return null;
            if (string.IsNullOrEmpty(sceneKey)) sceneKey = GameRoot.I.sceneKey;
            if (GameRoot.I.sceneKey != sceneKey)
            {
                string path = MenuController.ScenePath(sceneKey);
                if (SceneUtility.GetBuildIndexByScenePath(path) < 0) { Log("FAIL scene not in the build: " + path); yield return Quit(2); yield break; }
                SceneManager.LoadScene(path);
                while (GameRoot.I == null || GameRoot.I.sceneKey != sceneKey || GameRoot.I.Get<GamePlayer>() == null) yield return null;
            }
            yield return null; yield return null;                       // every Start of the scene has run

            SaveSystem.SuppressWrites = true;
            GameSettings.Current.pauseOnFocusLoss = false;                  // this run only: never saved (SuppressWrites; settings are not written here)
            Application.runInBackground = true;
            if (resW > 0 && resH > 0) { Screen.SetResolution(resW, resH, FullScreenMode.Windowed); yield return null; yield return null; }
            if (clockMinutes < 0f) clockMinutes = sceneKey == "night" ? 22 * 60 + 30 : sceneKey == "day" ? 10 * 60 : 18 * 60 + 40;
            GameState.NewGame(sceneKey, clockMinutes);
            var menus = GameRoot.I.Get<MenuController>();
            if (menus != null) menus.ToolEnterPlay(); else GameRoot.I.SetMode(GameMode.Playing);
            if (!keepVsync) { QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; }
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) Application.targetFrameRate = 60;   // -nographics: game time at a real cadence
            Directory.CreateDirectory(outDir);
            probe = new PerfProbe();

            var file = Resources.Load<TextAsset>("perf_routes");
            var routes = file != null ? JsonUtility.FromJson<RouteFile>(file.text) : null;
            if (routes == null || routes.routes == null) { Log("FAIL no Resources/perf_routes.json"); yield return Quit(2); yield break; }
            summary.Append("{\n  \"scene\": \"").Append(sceneKey).Append("\",\n  \"clock\": ").Append(clockMinutes.ToString(CultureInfo.InvariantCulture))
                   .Append(",\n  \"unity\": \"").Append(Application.unityVersion).Append("\",\n  \"device\": \"").Append(Escape(SystemInfo.graphicsDeviceName))
                   .Append("\",\n  \"cpu\": \"").Append(Escape(SystemInfo.processorType)).Append("\",\n  \"screen\": \"").Append(Screen.width).Append('x').Append(Screen.height)
                   .Append("\",\n  \"quality\": ").Append(GameSettings.Current.quality).Append(",\n  \"vsync\": ").Append(keepVsync ? "true" : "false")
                   .Append(",\n  \"routes\": [");
            bool first = true;
            foreach (var name in routeNames)
            {
                RouteData rd = null;
                foreach (var x in routes.routes) if (x.name == name) rd = x;
                if (rd == null || rd.x == null || rd.x.Length < 2) { Log("skip unknown route " + name); continue; }
                yield return WalkRoute(rd);
                if (!first) summary.Append(','); first = false;
                summary.Append('\n').Append(Summarise(rd.name));
                WriteCsv(rd.name);
            }
            summary.Append("\n  ],\n  \"exceptions\": ").Append(exceptions).Append("\n}\n");
            File.WriteAllText(Path.Combine(outDir, "perf_summary_" + sceneKey + ".json"), summary.ToString());
            Log("done, summary " + Path.Combine(outDir, "perf_summary_" + sceneKey + ".json"));
            probe.Dispose(); probe = null;
            Finished = true;
            if (exceptions > 0) Log("FAIL " + exceptions + " exceptions logged during the walk");
            if (!stay) yield return Quit(exceptions > 0 ? 3 : 0);
        }

        IEnumerator WalkRoute(RouteData r)
        {
            var player = GameRoot.I.Get<GamePlayer>();
            samples.Clear();
            Vector3 start = Ground(r.x[0], r.z[0]);
            float yaw0 = Mathf.Atan2(r.x[1] - r.x[0], r.z[1] - r.z[0]) * Mathf.Rad2Deg;
            player.Teleport(start, yaw0, 0f);
            player.useScriptedMove = true; player.scriptedMove = Vector2.zero; player.scriptedSprint = false;
            float t = 0f; while (t < WarmSeconds) { t += Time.unscaledDeltaTime; yield return null; }   // shaders, streaming, GC settle

            int wp = 1, stuck = 0; float yaw = yaw0, stuckT = 0f; Vector3 stuckFrom = player.transform.position;
            float walked = 0f; Vector3 last = player.transform.position;
            Log("route " + r.name + " " + r.x.Length + " points");
            while (wp < r.x.Length)
            {
                var p = player.transform.position;
                walked += Vector3.Distance(new Vector3(p.x, 0f, p.z), new Vector3(last.x, 0f, last.z)); last = p;
                var to = new Vector2(r.x[wp] - p.x, r.z[wp] - p.z);
                if (to.magnitude < ReachRadius) { wp++; if (wp % 10 == 0) Log("point " + wp + " of " + r.x.Length + ", frames " + samples.Count); continue; }
                float want = Mathf.Atan2(to.x, to.y) * Mathf.Rad2Deg;
                float err = Mathf.DeltaAngle(yaw, want);
                yaw += Mathf.Clamp(err, -TurnRate * Time.deltaTime, TurnRate * Time.deltaTime);
                player.SetLook(yaw, 0f);
                player.scriptedMove = Mathf.Abs(err) < 60f ? new Vector2(0f, 1f) : new Vector2(0f, 0.3f);
                if (GameRoot.I.Mode == GameMode.Paused)
                {   // the pause menu opened anyway (focus): resume, so the clock runs again
                    var menus = GameRoot.I.Get<MenuController>(); if (menus != null) menus.ToolEnterPlay(); else GameRoot.I.SetMode(GameMode.Playing);
                    resumes++; Log("resumed from pause (" + resumes + ")");
                }
                if (GameRoot.I.Mode != GameMode.Playing) player.scriptedMove = Vector2.zero;     // a card or the menu took over: hold still
                stuckT += Time.unscaledDeltaTime;
                if (stuckT >= StuckSeconds)
                {
                    if (Vector3.Distance(p, stuckFrom) < 0.3f)
                    {   // blocked (a door, a prop): hop to the next point so the walk goes on; counted in the summary
                        stuck++;
                        Log("stuck hop at (" + p.x.ToString("0.0") + ", " + p.z.ToString("0.0") + ") before point " + wp);
                        player.Teleport(Ground(r.x[wp], r.z[wp]), yaw, 0f);
                        wp++;
                    }
                    stuckT = 0f; stuckFrom = player.transform.position;
                }
                yield return null;
                samples.Add(probe.Read());
            }
            player.scriptedMove = Vector2.zero; player.useScriptedMove = false;
            stuckCount = stuck; walkedM = walked;
        }

        int stuckCount; float walkedM;

        // the ground under (x, z), never a passing car's roof (vehicles and trains are on the Vehicle layer, review M5)
        static Vector3 Ground(float x, float z) { return Ground(x, z, 60f); }

        /// <summary>The same from the height `top` down: under a roof or a wire.</summary>
        internal static Vector3 Ground(float x, float z, float top)
        {
            RaycastHit hit;
            int veh = LayerMask.NameToLayer("Vehicle");
            int mask = veh >= 0 ? ~(1 << veh) : ~0;
            if (Physics.Raycast(new Vector3(x, top, z), Vector3.down, out hit, top + 60f, mask, QueryTriggerInteraction.Ignore)) return hit.point + Vector3.up * 0.05f;
            return new Vector3(x, 0.05f, z);
        }

        string Summarise(string route)
        {
            int n = samples.Count;
            var ft = new float[n];
            double sumF = 0, sumMain = 0, sumGc = 0, sumDraw = 0, sumTl = 0, sumGpu = 0, sumCast = 0; int mainN = 0, gcFrames = 0, drawN = 0, gpuN = 0, castN = 0;
            long gcMax = 0, drawMax = 0; float tlMax = 0f; var slotMax = new float[Iwatsuki.IwPerf.SlotCount]; var slotSum = new double[Iwatsuki.IwPerf.SlotCount];
            int over16 = 0, over33 = 0; bool gcKnown = false;
            for (int i = 0; i < n; i++)
            {
                var s = samples[i];
                ft[i] = s.frameMs; sumF += s.frameMs;
                if (s.frameMs > 16.7f) over16++;
                if (s.frameMs > 33.3f) over33++;
                if (s.mainMs >= 0f) { sumMain += s.mainMs; mainN++; }
                if (s.gcBytes >= 0) { gcKnown = true; sumGc += s.gcBytes; if (s.gcBytes > 0) gcFrames++; gcMax = Math.Max(gcMax, s.gcBytes); }
                if (s.drawCalls >= 0) { sumDraw += s.drawCalls; drawN++; drawMax = Math.Max(drawMax, s.drawCalls); }
                if (s.gpuMs >= 0f) { sumGpu += s.gpuMs; gpuN++; }
                if (s.shadowCasters >= 0) { sumCast += s.shadowCasters; castN++; }
                sumTl += s.townLifeMs; tlMax = Mathf.Max(tlMax, s.townLifeMs);
                float[] sl = { s.trafficMs, s.trainsMs, s.beatsMs, s.phoneMs };
                for (int k = 0; k < sl.Length; k++) { slotSum[k] += sl[k]; slotMax[k] = Mathf.Max(slotMax[k], sl[k]); }
            }
            Array.Sort(ft);
            Func<float, float> pct = q => n == 0 ? 0f : ft[Mathf.Clamp(Mathf.CeilToInt(q * n) - 1, 0, n - 1)];
            float mean = n > 0 ? (float)(sumF / n) : 0f;
            var sb = new StringBuilder(1024);
            sb.Append("    {\"route\": \"").Append(route).Append("\", \"frames\": ").Append(n)
              .Append(", \"walkedM\": ").Append(F(walkedM)).Append(", \"stuckHops\": ").Append(stuckCount)
              .Append(", \"meanFps\": ").Append(F(mean > 0 ? 1000f / mean : 0f)).Append(", \"frameMs\": {\"mean\": ").Append(F(mean))
              .Append(", \"p50\": ").Append(F(pct(0.5f))).Append(", \"p95\": ").Append(F(pct(0.95f))).Append(", \"p99\": ").Append(F(pct(0.99f)))
              .Append(", \"max\": ").Append(F(n > 0 ? ft[n - 1] : 0f)).Append("}, \"over16ms\": ").Append(F(n > 0 ? 100f * over16 / n : 0f))
              .Append(", \"over33ms\": ").Append(F(n > 0 ? 100f * over33 / n : 0f))
              .Append(", \"mainMs\": ").Append(mainN > 0 ? F((float)(sumMain / mainN)) : "null")
              .Append(", \"gcBytesPerFrame\": ").Append(gcKnown ? F((float)(sumGc / Math.Max(1, n))) : "null")
              .Append(", \"gcMax\": ").Append(gcKnown ? gcMax.ToString() : "null").Append(", \"gcFrames\": ").Append(gcKnown ? gcFrames.ToString() : "null")
              .Append(", \"drawCalls\": ").Append(drawN > 0 ? F((float)(sumDraw / drawN)) : "null").Append(", \"drawCallsMax\": ").Append(drawN > 0 ? drawMax.ToString() : "null")
              .Append(", \"gpuMs\": ").Append(gpuN > 0 ? F((float)(sumGpu / gpuN)) : "null").Append(", \"shadowCasters\": ").Append(castN > 0 ? F((float)(sumCast / castN)) : "null")
              .Append(", \"townLifeMs\": {\"mean\": ").Append(F(n > 0 ? (float)(sumTl / n) : 0f)).Append(", \"max\": ").Append(F(tlMax));
            for (int k = 0; k < Iwatsuki.IwPerf.SlotCount; k++)
                sb.Append(", \"").Append(Iwatsuki.IwPerf.Names[k].Substring(3)).Append("\": [").Append(F(n > 0 ? (float)(slotSum[k] / n) : 0f)).Append(", ").Append(F(slotMax[k])).Append(']');
            sb.Append("}}");
            Log(sceneKey + " " + route + " frames " + n + " meanFps " + F(mean > 0 ? 1000f / mean : 0f) + " p95 " + F(pct(0.95f)) + " ms p99 " + F(pct(0.99f))
                + " ms max " + F(n > 0 ? ft[n - 1] : 0f) + " ms over33 " + F(n > 0 ? 100f * over33 / n : 0f) + "% main " + (mainN > 0 ? F((float)(sumMain / mainN)) : "n/a")
                + " ms gpu " + (gpuN > 0 ? F((float)(sumGpu / gpuN)) : "n/a") + " ms gc/frame " + (gcKnown ? F((float)(sumGc / Math.Max(1, n))) : "n/a") + " draws " + (drawN > 0 ? F((float)(sumDraw / drawN)) : "n/a")
                + " townLife " + F(n > 0 ? (float)(sumTl / n) : 0f) + " ms stuckHops " + stuckCount);
            return sb.ToString();
        }

        void WriteCsv(string route)
        {
            var sb = new StringBuilder(samples.Count * 64 + 256);
            sb.Append("frame,frameMs,mainMs,renderMs,gcBytes,drawCalls,batches,setPass,triangles,townLifeMs,trafficMs,trainsMs,beatsMs,phoneMs,gpuMs,shadowCasters\n");
            for (int i = 0; i < samples.Count; i++)
            {
                var s = samples[i];
                sb.Append(i).Append(',').Append(F(s.frameMs)).Append(',').Append(F(s.mainMs)).Append(',').Append(F(s.renderMs)).Append(',')
                  .Append(s.gcBytes).Append(',').Append(s.drawCalls).Append(',').Append(s.batches).Append(',').Append(s.setPass).Append(',')
                  .Append(s.triangles).Append(',').Append(F(s.townLifeMs)).Append(',').Append(F(s.trafficMs)).Append(',').Append(F(s.trainsMs))
                  .Append(',').Append(F(s.beatsMs)).Append(',').Append(F(s.phoneMs)).Append(',').Append(F(s.gpuMs)).Append(',').Append(s.shadowCasters).Append('\n');
            }
            File.WriteAllText(Path.Combine(outDir, "perf_" + sceneKey + "_" + route + ".csv"), sb.ToString());
        }

        internal static string F(float v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }
        internal static string Escape(string s) { return (s ?? "").Replace("\\", "\\\\").Replace("\"", "'"); }
        static void Log(string line) { Debug.Log("PERF-WALK " + line); }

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
