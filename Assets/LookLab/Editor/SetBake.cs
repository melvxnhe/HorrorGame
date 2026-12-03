// SetBake.cs  -  CLI bake of the demo set and the §10.3 step 8/9 checks (FTF-BAKE / FTF-CHECK lines). Demo only.
//   Batch : Tools/unity/run_method.sh LookLab.EditorTools.SetBuilder.BakeEveningBatch
// Synchronous Lightmapping.Bake() (works in batch mode); the Progressive CPU lightmapper, since this container has no GPU.
// Night (M3): BakeNight() does the same on LookLab_Night (Mixed lamps inactive, so no shadowmask page is written).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace LookLab.EditorTools
{
    public static partial class SetBuilder
    {
        [MenuItem("Tools/LookLab/Bake Evening Set")]
        public static void BakeEveningMenu() { Bake(SetLightingConfig.Evening); }

        public static void BakeEveningBatch() { RunBatchBake(() => Bake(SetLightingConfig.Evening)); }

        /// <summary>M3 entry (not used in M2).</summary>
        public static void BakeNight() { Bake(SetLightingConfig.Night); }
        public static void BakeNightBatch() { RunBatchBake(() => Bake(SetLightingConfig.Night)); }

        static void RunBatchBake(Func<bool> a)
        {
            int code = 1;
            try { code = a() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-BAKE exception: " + e); }
            EditorApplication.Exit(code);
        }

        static string F(double v) { return v.ToString("0.####", CultureInfo.InvariantCulture); }

        static int checks, fails;
        static void Check(string name, bool ok, string detail) { checks++; if (!ok) fails++; Debug.Log("FTF-CHECK " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail); }

        public static bool Bake(TimeSet ts)
        {
            checks = 0; fails = 0;
            string scenePath = SceneDir + "/" + ts.sceneName + ".unity";
            var scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            tod = ts;
            var ls = ApplyLightingSettings(ts);
            Debug.Log("FTF-BAKE start " + ts.name + ": lightmapper=" + ls.lightmapper + " samples direct/indirect/env=" + ls.directSampleCount + "/" + ls.indirectSampleCount + "/" + ls.environmentSampleCount +
                      " bounces=" + ls.maxBounces + " indirectIntensity=" + ls.indirectScale + " filtering=" + ls.filteringMode + " denoiserDirect/Indirect/AO=" + ls.denoiserTypeDirect + "/" + ls.denoiserTypeIndirect + "/" + ls.denoiserTypeAO +
                      " cores=" + SystemInfo.processorCount);
            // Dev experiments only (never saved): FTF_BAKE_VARIANT="off:<ObjectName>|nofill|nomixed" bakes with objects / light groups switched off, to find
            // what pollutes a lightmap (this is how the PottedPlant / DeskLamp artefact lattice was found, DECISIONS G6).
            string variant = Environment.GetEnvironmentVariable("FTF_BAKE_VARIANT");
            if (!string.IsNullOrEmpty(variant))
            {
                foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                {
                    if (variant.Contains("nofill") && l.lightmapBakeType == LightmapBakeType.Baked) l.enabled = false;
                    if (variant.Contains("nomixed") && l.lightmapBakeType == LightmapBakeType.Mixed) l.gameObject.SetActive(false);
                }
                foreach (var tok in variant.Split('|')) if (tok.StartsWith("off:")) { var go = GameObject.Find(tok.Substring(4)); if (go != null) go.SetActive(false); else Debug.Log("FTF-BAKE no object " + tok); }
                Debug.Log("FTF-BAKE variant " + variant);
            }
            Lightmapping.Clear();
            var sw = Stopwatch.StartNew();
            bool ok = Lightmapping.Bake();
            sw.Stop();
            Debug.Log("FTF-BAKE Lightmapping.Bake() returned " + ok + " after " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s");
            if (!ok) return false;
            if (string.IsNullOrEmpty(variant)) EditorSceneManager.SaveScene(scene);                   // dev variants never touch the scene file
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();

            // ---- results
            var maps = LightmapSettings.lightmaps;
            int shadowmasks = maps.Count(m => m.shadowMask != null), dirs = maps.Count(m => m.lightmapDir != null);
            var sizes = maps.Select(m => m.lightmapColor != null ? m.lightmapColor.width + "x" + m.lightmapColor.height : "none").ToArray();
            Debug.Log("FTF-BAKE lightmaps: " + maps.Length + " color pages [" + string.Join(", ", sizes) + "], " + dirs + " directional pages, " + shadowmasks + " shadowmask pages, mode " + LightmapSettings.lightmapsMode);

            Check("Lightmapping.lightmapper=ProgressiveCPU", ls.lightmapper == LightingSettings.Lightmapper.ProgressiveCPU, ls.lightmapper.ToString());
            Check("LightmapSize=512", ls.lightmapMaxSize == 512 && maps.All(m => m.lightmapColor != null && m.lightmapColor.width <= 512 && m.lightmapColor.height <= 512), "max " + ls.lightmapMaxSize + ", pages " + string.Join(",", sizes));
            Check("LightmapResolution=10", Mathf.Approximately(ls.lightmapResolution, 10f), F(ls.lightmapResolution) + " texels/unit");
            Check("DirectionalMode=Directional", ls.directionalityMode == LightmapsMode.CombinedDirectional && LightmapSettings.lightmapsMode == LightmapsMode.CombinedDirectional && dirs == maps.Length, ls.directionalityMode + ", " + dirs + "/" + maps.Length + " directional pages");
            Check("LightingMode=Shadowmask", ls.mixedBakeMode == MixedLightingMode.Shadowmask, ls.mixedBakeMode.ToString());
            if (ts.lampsOn) Check("ShadowmaskWritten", shadowmasks > 0, shadowmasks + " shadowmask pages");
            else Check("NoShadowmaskAtNight", shadowmasks == 0, shadowmasks + " shadowmask pages (no Mixed light enabled, §10.3 step 11)");
            Check("BakedGI=on RealtimeGI=off", ls.bakedGI && !ls.realtimeGI, "bakedGI=" + ls.bakedGI + " realtimeGI=" + ls.realtimeGI);
            Check("LightmapCount>0", maps.Length > 0, maps.Length + " pages");
            var lp = LightmapSettings.lightProbes;
            var group = UnityEngine.Object.FindFirstObjectByType<LightProbeGroup>();
            Check("LightProbes", lp != null && group != null && lp.count >= group.probePositions.Length / 2, "baked " + (lp != null ? lp.count : 0) + " valid of " + (group != null ? group.probePositions.Length : 0) + " placed (Unity drops probes that fall inside geometry)");
            var rps = UnityEngine.Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None);
            int bakedRp = rps.Count(r => r.bakedTexture != null);
            Check("ReflectionProbes", rps.Length == 4 && bakedRp == 4 && rps.Count(r => r.boxProjection) == 1 && rps.All(r => r.resolution == 128 && r.mode == UnityEngine.Rendering.ReflectionProbeMode.Baked),
                  rps.Length + " probes, " + bakedRp + " baked, " + rps.Count(r => r.boxProjection) + " box-projected, res " + string.Join(",", rps.Select(r => r.resolution.ToString()).ToArray()));
            Check("Ambient=(0.158,0.162,0.165) fog=off", RenderSettings.ambientMode == UnityEngine.Rendering.AmbientMode.Flat && Mathf.Approximately(RenderSettings.ambientLight.r, 0.158f) && Mathf.Approximately(RenderSettings.ambientLight.g, 0.162f) && Mathf.Approximately(RenderSettings.ambientLight.b, 0.165f) && !RenderSettings.fog, RenderSettings.ambientLight.ToString("F3") + " fog=" + RenderSettings.fog);
            int mixed = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None).Count(l => l.lightmapBakeType == LightmapBakeType.Mixed);
            int baked = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None).Count(l => l.lightmapBakeType == LightmapBakeType.Baked);
            Check("Lights", mixed == MixedLamps.Length && baked == Fills.Length, mixed + " Mixed lamps, " + baked + " Baked area lights, sun " + RenderSettings.sun.lightmapBakeType);
            if (ts.lampsOn)
            {   // §10.3 step 6: a Mixed lamp that Unity demoted (more than 4 overlapping in Shadowmask mode) bakes out as "Baked" with no shadowmask channel
                var lamps = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.lightmapBakeType == LightmapBakeType.Mixed).OrderBy(l => l.name).ToArray();
                var outs = lamps.Select(l => l.name + "=" + l.bakingOutput.lightmapBakeType + "/" + l.bakingOutput.mixedLightingMode + "/ch" + l.bakingOutput.occlusionMaskChannel).ToArray();
                bool allMixed = lamps.Length == MixedLamps.Length && lamps.All(l => l.bakingOutput.isBaked && l.bakingOutput.lightmapBakeType == LightmapBakeType.Mixed && l.bakingOutput.mixedLightingMode == MixedLightingMode.Shadowmask && l.bakingOutput.occlusionMaskChannel >= 0);
                Check("MixedLampsBakeOutput=Mixed+shadowmask channel", allMixed, string.Join(", ", outs));
            }
            CheckMixedOverlap();
            LightmapStats(maps);
            ProbeStats(rps);
            Debug.Log("FTF-BAKE done: " + (checks - fails) + "/" + checks + " checks pass, " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s");
            return fails == 0;
        }

        // Mean of each baked reflection probe (all six faces, as stored: gamma-space values in Gamma colour space). With the Standard shader in
        // Gamma space a dielectric reflects about 0.22 x this at normal incidence (unity_ColorSpaceDielectricSpec), whatever its albedo (G27).
        static void ProbeStats(ReflectionProbe[] rps)
        {
            string tmp = ArtImport.GenDir + "/_tmpProbe"; Directory.CreateDirectory(tmp);
            foreach (var r in rps.OrderBy(r => r.name))
            {
                if (r.bakedTexture == null) continue;
                string src = AssetDatabase.GetAssetPath(r.bakedTexture), dst = tmp + "/" + r.name + Path.GetExtension(src);
                AssetDatabase.CopyAsset(src, dst);
                var ti = AssetImporter.GetAtPath(dst) as TextureImporter;
                if (ti != null) { ti.textureShape = TextureImporterShape.Texture2D; ti.textureType = TextureImporterType.Default; ti.sRGBTexture = false; ti.mipmapEnabled = false; ti.textureCompression = TextureImporterCompression.Uncompressed; ti.isReadable = true; ti.SaveAndReimport(); }
                var t = AssetDatabase.LoadAssetAtPath<Texture2D>(dst);
                if (t == null) { Debug.Log("FTF-BAKE probe " + r.name + ": cannot read " + src); continue; }
                var px = t.GetPixels(); double sr = 0, sg = 0, sb = 0; float max = 0;
                foreach (var c in px) { sr += c.r; sg += c.g; sb += c.b; max = Mathf.Max(max, c.maxColorComponent); }
                int n = Math.Max(px.Length, 1); double luma = 0.299 * sr / n + 0.587 * sg / n + 0.114 * sb / n;
                Debug.Log("FTF-BAKE probe " + r.name + " at " + r.transform.position.ToString("F2") + " box " + r.bounds.min.ToString("F2") + ".." + r.bounds.max.ToString("F2") + " intensity " + F(r.intensity) + ": " + t.width + "x" + t.height + " mean RGB " + F(sr / n) + "/" + F(sg / n) + "/" + F(sb / n) + ", mean luma " + F(luma) + ", max " + F(max) + "; 0.22 x mean x 255 = " + F(0.2209 * luma * 255.0) + ", x intensity = " + F(0.2209 * luma * 255.0 * r.intensity) + " (normal incidence, before gain)");
            }
            AssetDatabase.DeleteAsset(tmp); AssetDatabase.Refresh();
        }

        // Mean / max of the stored (encoded) colour lightmap pages: the EXR files are copied to a temporary readable import.
        static void LightmapStats(LightmapData[] maps)
        {
            string tmp = ArtImport.GenDir + "/_tmp"; Directory.CreateDirectory(tmp);
            for (int i = 0; i < maps.Length; i++)
            {
                if (maps[i].lightmapColor == null) continue;
                string src = AssetDatabase.GetAssetPath(maps[i].lightmapColor);
                string dst = tmp + "/page" + i + Path.GetExtension(src);
                AssetDatabase.CopyAsset(src, dst);
                var ti = AssetImporter.GetAtPath(dst) as TextureImporter;
                if (ti != null) { ti.textureType = TextureImporterType.Default; ti.sRGBTexture = false; ti.mipmapEnabled = false; ti.textureCompression = TextureImporterCompression.Uncompressed; ti.isReadable = true; ti.SaveAndReimport(); }
                var t = AssetDatabase.LoadAssetAtPath<Texture2D>(dst);
                if (t == null) { Debug.Log("FTF-BAKE page " + i + ": cannot read " + src); continue; }
                var px = t.GetPixels(); double sr = 0, sg = 0, sb = 0, sl = 0; float max = 0; int n = 0;
                foreach (var c in px)
                {
                    if (c.maxColorComponent <= 0f) continue;                    // unused texels
                    sr += c.r; sg += c.g; sb += c.b; sl += 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b; max = Mathf.Max(max, c.maxColorComponent); n++;
                }
                {   // visual copy of the page at x6 exposure (as figure 23), Captures/lightmaps/<scene>_page<i>_x6.png
                    string od = "Captures/lightmaps"; Directory.CreateDirectory(od);
                    var vis = new Texture2D(t.width, t.height, TextureFormat.RGBA32, false, true);
                    var vp = new Color32[px.Length];
                    for (int k = 0; k < px.Length; k++) vp[k] = new Color(Mathf.Clamp01(px[k].r * 6f), Mathf.Clamp01(px[k].g * 6f), Mathf.Clamp01(px[k].b * 6f), 1f);
                    vis.SetPixels32(vp); vis.Apply(); File.WriteAllBytes(od + "/" + tod.sceneName + "_page" + i + "_x6.png", vis.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(vis);
                }
                Debug.Log("FTF-BAKE page " + i + " (" + src + "): " + t.width + "x" + t.height + ", used texels " + n + " (" + F(100.0 * n / px.Length) + " %), mean RGB " + F(sr / Math.Max(n, 1)) + "/" + F(sg / Math.Max(n, 1)) + "/" + F(sb / Math.Max(n, 1)) + ", mean luma " + F(sl / Math.Max(n, 1)) + ", max " + F(max));
            }
            AssetDatabase.DeleteAsset(tmp); AssetDatabase.Refresh();
        }
    }
}
