// IwWorldBuilder.Lighting.cs  -  sun / moon, street lamps, probes, LightingSettings and the CLI bake of the world scenes (report §7, §10.3; W§8).
//   Sun: one Directional light, Realtime, soft shadows, intensity 0.48, dusk (0.49, 0.18, 0.16) low in the WNW along Route 122 / night
//     (0.14, 0.25, 0.34) (§10.3 step 7, W§8).
//   Lamps (layout.lamps): pole_arm / plain_pole / wall -> Spot pointing down (tilted towards the lamp's facing), lantern3 / urakoji_lantern ->
//     Point; colour cool = slightly cool white (ordinary pole lamps), warm = the look's lamp colour (lanterns) (W§8 recommendation);
//     range and intensity from the layout; Baked, except `mixed: true` -> Mixed with soft shadows (W§8: "Baked except the few the player
//     stands under"). At most 4 Mixed lights may overlap (§10.3 step 6): checked with Unity's bounding-box rule; a lamp that cannot get one
//     of the 4 shadowmask channels is demoted to Baked (WARN).
//   Lamps on / off per time set (IwWorldConfig): on in both (dusk 18:40 = photocells on; integration decision). Off = the light objects are inactive, so a
//     bake writes no lamp light and no shadowmask channel for them (§10.3 step 11 mechanics). Night with lamps on and Mixed lamps writes a
//     shadowmask: a deliberate deviation from "night = Mixed lamps off" of the Look Lab rooms (proposed DECISIONS row).
//   Probes (§10.3 step 9): a light-probe group along every road and around kit / vegetation (they are probe-lit); baked reflection probes
//     (128) along the walk route and at every spawn, intensity per time set (G32 values as the start).
//   Lightmapping (§10.3 step 8): Baked GI on, Realtime GI off, Shadowmask, Directional, page 512, but 1.5 texels per unit (not 10) for a
//     ~460 x 230 m core; backdrop chunks x0.35 (proposed DECISIONS row).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string LightsRootName = "Lighting";
        public const string ProbesRootName = "Probes";

        static void BuildLighting(Result res, IwTimeSet ts, IwLayout L)
        {
            var root = new GameObject(LightsRootName).transform;

            var sunGo = new GameObject(ts.night ? "Moon" : "Sun"); sunGo.transform.SetParent(root, false);
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional; sun.color = ts.sunColor; sun.intensity = ts.sunIntensity;
            sun.shadows = LightShadows.Soft; sun.lightmapBakeType = LightmapBakeType.Realtime;          // §10.3 step 7
            sunGo.transform.rotation = Quaternion.LookRotation(ts.SunForward, Vector3.up);
            RenderSettings.sun = sun;
            Debug.Log("FTF-BUILD " + sunGo.name + ": colour " + ts.sunColor + " intensity " + F(ts.sunIntensity) + " from azimuth " + F(ts.sunAzimuth) + " elevation " + F(ts.sunElevation) + ", forward " + V(ts.SunForward));

            var lampsRoot = new GameObject("Lamps").transform; lampsRoot.SetParent(root, false);
            var mixed = new List<Light>();
            foreach (var lp in L.lamps)
            {
                var go = new GameObject(lp.id); go.transform.SetParent(lampsRoot, false);
                var l = go.AddComponent<Light>();
                bool spot = lp.kind == "pole_arm" || lp.kind == "plain_pole" || lp.kind == "wall";
                go.transform.position = LampLightPosition(lp, spot);
                l.type = spot ? LightType.Spot : LightType.Point;
                if (spot)
                {
                    l.spotAngle = IwWorldConfig.PoleSpotAngle;
                    float fr = lp.facing * Mathf.Deg2Rad, tilt = IwWorldConfig.PoleSpotTilt * Mathf.Deg2Rad;
                    var f = new Vector3(Mathf.Sin(fr), 0f, Mathf.Cos(fr));
                    var dir = (Vector3.down * Mathf.Cos(tilt) + f * Mathf.Sin(tilt)).normalized;
                    go.transform.rotation = Quaternion.LookRotation(dir, f);
                }
                l.color = lp.color == "warm" ? IwWorldConfig.WarmLamp : IwWorldConfig.CoolLamp;
                l.intensity = lp.intensity * (spot ? ts.poleLampScale : ts.lanternLampScale); l.range = lp.range;
                l.shadows = LightShadows.Soft;
                l.lightmapBakeType = lp.mixed ? LightmapBakeType.Mixed : LightmapBakeType.Baked;
                go.SetActive(ts.lampsOn);
                if (lp.mixed && ts.lampsOn) mixed.Add(l);
            }
            res.demoted = LimitMixedOverlap(res, mixed);
            var all = lampsRoot.GetComponentsInChildren<Light>(true);
            res.lampsMixed = all.Count(x => x.lightmapBakeType == LightmapBakeType.Mixed);
            res.lampsBaked = all.Count(x => x.lightmapBakeType == LightmapBakeType.Baked);
            Debug.Log("FTF-BUILD lamps: " + all.Length + " (" + res.lampsBaked + " Baked, " + res.lampsMixed + " Mixed), " + (ts.lampsOn ? "ON" : "OFF (inactive: no light, no shadowmask)") + " in the " + ts.name.ToLowerInvariant());
        }

        /// <summary>Where the light sits: out of the lamp geometry (IwWorldConfig.PoleLightDrop / LanternLight*), so baked shadow rays reach it.</summary>
        public static Vector3 LampLightPosition(IwLayout.Lamp lp, bool spot)
        {
            if (spot) return lp.pos + Vector3.down * IwWorldConfig.PoleLightDrop;
            float fr = lp.facing * Mathf.Deg2Rad;
            return lp.pos + new Vector3(Mathf.Sin(fr), 0f, Mathf.Cos(fr)) * IwWorldConfig.LanternLightOut + Vector3.down * IwWorldConfig.LanternLightDrop;
        }

        // ------------------------------------------------------------------ the 4-Mixed-overlap rule (§10.3 step 6), bounding boxes (DECISIONS G25)

        static bool BoxesOverlap(Light a, Light b)
        {
            Vector3 d = a.transform.position - b.transform.position; float r = a.range + b.range;
            return Mathf.Abs(d.x) < r && Mathf.Abs(d.y) < r && Mathf.Abs(d.z) < r;
        }

        /// <summary>Largest number of Mixed light boxes (centre +- range) sharing one point. Exact for boxes: the maximum is reached at a point
        /// whose coordinates are box minima, so every combination of minima is tested.</summary>
        public static int MaxBoxOverlap(IList<Light> lights, out Vector3 at)
        {
            at = Vector3.zero; int best = 0;
            var mins = lights.Select(l => l.transform.position - Vector3.one * l.range).ToArray();
            var maxs = lights.Select(l => l.transform.position + Vector3.one * l.range).ToArray();
            for (int i = 0; i < mins.Length; i++) for (int j = 0; j < mins.Length; j++) for (int k = 0; k < mins.Length; k++)
                    {
                        var p = new Vector3(mins[i].x, mins[j].y, mins[k].z);
                        int c = 0;
                        for (int n = 0; n < mins.Length; n++)
                            if (p.x >= mins[n].x && p.x <= maxs[n].x && p.y >= mins[n].y && p.y <= maxs[n].y && p.z >= mins[n].z && p.z <= maxs[n].z) c++;
                        if (c > best) { best = c; at = p; }
                    }
            return best;
        }

        /// <summary>Greedy 4-colouring of the Mixed lamps' overlap graph in id order (Unity's own order is undocumented); a lamp without a free
        /// channel becomes Baked. Returns the number demoted.</summary>
        static int LimitMixedOverlap(Result res, List<Light> mixed)
        {
            var order = mixed.OrderBy(l => l.name, StringComparer.Ordinal).ToList();
            var channel = new Dictionary<Light, int>();
            int demoted = 0;
            foreach (var l in order)
            {
                int c = 0;
                while (c < IwWorldConfig.MaxMixedOverlap && channel.Any(kv => kv.Value == c && BoxesOverlap(kv.Key, l))) c++;
                if (c < IwWorldConfig.MaxMixedOverlap) channel[l] = c;
                else { l.lightmapBakeType = LightmapBakeType.Baked; demoted++; Warn(res, "Mixed lamp " + l.name + " has no free shadowmask channel: demoted to Baked (§10.3 step 6)"); }
            }
            Vector3 at;
            var kept = channel.Keys.ToList();
            int max = MaxBoxOverlap(kept, out at);
            Check(res, "MixedOverlap<=" + IwWorldConfig.MaxMixedOverlap, max <= IwWorldConfig.MaxMixedOverlap, "max " + max + " overlapping Mixed lamp boxes at " + V(at) + ", " + kept.Count + " Mixed lamps, channels " +
                  string.Join(", ", channel.OrderBy(kv => kv.Key.name).Select(kv => kv.Key.name + "=" + kv.Value).ToArray()));
            return demoted;
        }

        // ------------------------------------------------------------------ probes (§10.3 step 9)

        static void BuildProbes(Result res, IwTimeSet ts, IwLayout L)
        {
            var root = new GameObject(ProbesRootName).transform;
            var cells = new HashSet<Vector3Int>();
            var pts = new List<Vector3>();
            Action<Vector3> add = p =>
            {
                var c = new Vector3Int(Mathf.RoundToInt(p.x / IwWorldConfig.ProbeDedupCell), Mathf.RoundToInt(p.y / IwWorldConfig.ProbeDedupCell), Mathf.RoundToInt(p.z / IwWorldConfig.ProbeDedupCell));
                if (cells.Add(c)) pts.Add(p);
            };
            foreach (var r in L.roads)
                foreach (var s in IwLayout.Sample(r.polyline, IwWorldConfig.ProbeRoadSpacing))
                {
                    var n = new Vector2(s.Value.y, -s.Value.x);
                    foreach (float off in new[] { 0f, r.width * 0.5f + 2f, -(r.width * 0.5f + 2f) })
                        foreach (float h in IwWorldConfig.ProbeHeights) add(new Vector3(s.Key.x + n.x * off, h, s.Key.y + n.y * off));
                }
            foreach (var p in L.props) { add(p.pos + Vector3.up * 0.5f); add(p.pos + Vector3.up * 2.0f); }
            foreach (var v in L.vegetation) { add(new Vector3(v.pos.x, 0.5f, v.pos.y)); add(new Vector3(v.pos.x, Mathf.Max(1.0f, v.height + 0.5f), v.pos.y)); }
            foreach (var s in L.spawns) add(s.pos + Vector3.up * s.eyeHeight);
            var lpg = new GameObject("LightProbes").AddComponent<LightProbeGroup>();
            lpg.transform.SetParent(root, false);
            lpg.probePositions = pts.ToArray();

            // reflection probes along the walk route and at every spawn; none where their intensity is 0 (evening, night): they add nothing to the
            // picture, but renderers under different probes cannot share a batch (FR-86)
            var refl = new List<Vector3>();
            if (ts.reflectionIntensity > 0f)
            foreach (var route in L.WalkRoutes())
                foreach (var s in IwLayout.Sample(route.Value, IwWorldConfig.ReflectionProbeSpacing)) refl.Add(new Vector3(s.Key.x, 2f, s.Key.y));
            if (ts.reflectionIntensity > 0f)
            foreach (var s in L.spawns) if (!refl.Any(p => Vector2.Distance(new Vector2(p.x, p.z), new Vector2(s.pos.x, s.pos.z)) < 15f)) refl.Add(new Vector3(s.pos.x, 2f, s.pos.z));
            int i = 0;
            foreach (var p in refl)
            {
                var go = new GameObject("ReflectionProbe_" + (i++).ToString("00")); go.transform.SetParent(root, false); go.transform.position = p;
                var rp = go.AddComponent<ReflectionProbe>();
                rp.mode = ReflectionProbeMode.Baked; rp.resolution = IwWorldConfig.ReflectionProbeResolution;
                rp.size = IwWorldConfig.ReflectionProbeSize; rp.center = new Vector3(0f, IwWorldConfig.ReflectionProbeSize.y * 0.5f - 2f, 0f);
                rp.boxProjection = false; rp.intensity = ts.reflectionIntensity; rp.importance = 1; rp.blendDistance = 5f;
                rp.hdr = true;
            }
            Debug.Log("FTF-BUILD probes: " + pts.Count + " light probes, " + refl.Count + " reflection probes (intensity " + F(ts.reflectionIntensity) + ")");
        }

        // ------------------------------------------------------------------ LightingSettings (§10.3 step 8)

        public static LightingSettings ApplyLightingSettings(IwTimeSet ts)
        {
            string path = IwWorldConfig.SceneDir + "/" + ts.sceneName + ".lighting";
            var ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(path);
            bool isNew = ls == null;
            if (isNew) ls = new LightingSettings();
            ls.name = ts.sceneName;
            ls.bakedGI = true; ls.realtimeGI = false;                                   // Unity 6: no Auto Generate (autoGenerate is obsolete); bakes are on demand
            ls.mixedBakeMode = MixedLightingMode.Shadowmask;
            ls.directionalityMode = LightmapsMode.CombinedDirectional;
            ls.lightmapper = LightingSettings.Lightmapper.ProgressiveCPU;                  // no GPU in the build container
            ls.lightmapMaxSize = IwWorldConfig.LightmapMaxSize;
            ls.lightmapResolution = IwWorldConfig.LightmapResolution;
            ls.lightmapPadding = IwWorldConfig.LightmapPadding;
            ls.lightmapCompression = IwWorldConfig.CompressLightmaps ? LightmapCompression.HighQuality : LightmapCompression.None;   // = the Look Lab .lighting (m_LightmapCompression 3); compressLightmaps is obsolete
            ls.directSampleCount = IwWorldConfig.DirectSamples; ls.indirectSampleCount = IwWorldConfig.IndirectSamples;
            ls.environmentSampleCount = IwWorldConfig.EnvironmentSamples; ls.maxBounces = IwWorldConfig.Bounces;
            ls.filteringMode = LightingSettings.FilterMode.Auto;
            ls.indirectScale = ts.indirectIntensity;
            SetBakedOcclusion(ls);                                                             // IwWorldBuilder.LightmapScale.cs
            if (isNew) AssetDatabase.CreateAsset(ls, path); else EditorUtility.SetDirty(ls);
            Lightmapping.lightingSettings = ls;                                                // on-demand bakes only (giWorkflowMode / autoGenerate are obsolete in Unity 6)
            return ls;
        }

        // ------------------------------------------------------------------ bake (CLI)

        [MenuItem("Tools/Iwatsuki/Bake Evening Scene")] static void MenuBakeEvening() { Bake(IwWorldConfig.Evening); }
        [MenuItem("Tools/Iwatsuki/Bake Night Scene")] static void MenuBakeNight() { Bake(IwWorldConfig.Night); }
        public static void BakeEveningBatch() { RunBatch(() => Bake(IwWorldConfig.Evening)); }
        public static void BakeNightBatch() { RunBatch(() => Bake(IwWorldConfig.Night)); }
        [MenuItem("Tools/Iwatsuki/Bake Day Scene")] static void MenuBakeDay() { Bake(IwWorldConfig.Day); }
        public static void BakeDayBatch() { RunBatch(() => Bake(IwWorldConfig.Day)); }

        public static bool Bake(IwTimeSet ts)
        {
            var res = new Result();
            string path = IwWorldConfig.ScenePath(ts);
            if (!System.IO.File.Exists(path)) { Debug.LogError("FTF-CHECK scene exists " + path + ": FAIL (run IwWorldBuilder.BuildAllBatch first)"); return false; }
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            var ls = ApplyLightingSettings(ts);
            Debug.Log("FTF-BAKE start " + ts.name + ": " + ls.lightmapper + ", " + F(ls.lightmapResolution) + " texels/unit, page " + ls.lightmapMaxSize + ", samples " + ls.directSampleCount + "/" + ls.indirectSampleCount + "/" + ls.environmentSampleCount + ", cores " + SystemInfo.processorCount);
            Lightmapping.Clear();
            var sw = Stopwatch.StartNew();
            bool ok = Lightmapping.Bake();
            sw.Stop();
            Debug.Log("FTF-BAKE Lightmapping.Bake() returned " + ok + " after " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s");
            if (!ok) return false;
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();

            var maps = LightmapSettings.lightmaps;
            int shadowmasks = maps.Count(m => m.shadowMask != null), dirs = maps.Count(m => m.lightmapDir != null);
            Check(res, ts.name + " lightmap pages > 0, all <= " + IwWorldConfig.LightmapMaxSize, maps.Length > 0 && maps.All(m => m.lightmapColor != null && m.lightmapColor.width <= IwWorldConfig.LightmapMaxSize && m.lightmapColor.height <= IwWorldConfig.LightmapMaxSize),
                  maps.Length + " pages, " + dirs + " directional");
            Check(res, ts.name + " directional mode", LightmapSettings.lightmapsMode == LightmapsMode.CombinedDirectional && dirs == maps.Length, LightmapSettings.lightmapsMode.ToString());
            var activeMixed = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).Where(l => l.lightmapBakeType == LightmapBakeType.Mixed && l.type != LightType.Directional).ToArray();
            if (activeMixed.Length > 0)
            {
                Check(res, ts.name + " shadowmask written (" + activeMixed.Length + " active Mixed lamps)", shadowmasks > 0, shadowmasks + " shadowmask pages");
                var outs = activeMixed.OrderBy(l => l.name).Select(l => l.name + "=" + l.bakingOutput.lightmapBakeType + "/ch" + l.bakingOutput.occlusionMaskChannel).ToArray();
                Check(res, ts.name + " Mixed lamps kept Mixed with a shadowmask channel", activeMixed.All(l => l.bakingOutput.isBaked && l.bakingOutput.lightmapBakeType == LightmapBakeType.Mixed && l.bakingOutput.occlusionMaskChannel >= 0), string.Join(", ", outs));
            }
            else Check(res, ts.name + " no shadowmask without Mixed lamps (§10.3 step 11)", shadowmasks == 0, shadowmasks + " shadowmask pages");
            var lp = LightmapSettings.lightProbes;
            var group = UnityEngine.Object.FindFirstObjectByType<LightProbeGroup>();
            Check(res, ts.name + " light probes baked", lp != null && group != null && lp.count > 0, "baked " + (lp != null ? lp.count : 0) + " of " + (group != null ? group.probePositions.Length : 0) + " placed");
            var rps = UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None);
            Check(res, ts.name + " reflection probes baked", rps.All(r => r.bakedTexture != null) && (rps.Length > 0 || ts.reflectionIntensity <= 0f), rps.Count(r => r.bakedTexture != null) + " of " + rps.Length);
            var unbaked = IwWorldValidate.UnbakedLights();
            Check(res, ts.name + " every baked light and probe has bake output", unbaked.Count == 0, unbaked.Count == 0 ? "all" : unbaked.Count + " without: " + string.Join(", ", unbaked.Take(8).ToArray()));
            Check(res, ts.name + " ambient Source Color " + ts.ambient + ", fog off", RenderSettings.ambientMode == AmbientMode.Flat && !RenderSettings.fog &&
                  Mathf.Abs(RenderSettings.ambientLight.r - ts.ambient.r) < 1e-3f && Mathf.Abs(RenderSettings.ambientLight.g - ts.ambient.g) < 1e-3f && Mathf.Abs(RenderSettings.ambientLight.b - ts.ambient.b) < 1e-3f,
                  RenderSettings.ambientLight + " fog=" + RenderSettings.fog);
            Debug.Log("FTF-BAKE " + ts.name + " done in " + sw.Elapsed.TotalMinutes.ToString("F1", CultureInfo.InvariantCulture) + " min: " + res.fails + " FAIL");
            return res.fails == 0;
        }
    }
}
