// IwWorldBuilder.Lighting.cs  -  sun / moon, street lamps, probes, LightingSettings and the CLI bake of the world scenes (report §7, §10.3; W§8).
//   Sun: evening and night Baked and wide, with a second Baked light for the bright side of the sky (FR-290); by day one Directional light in Mixed mode with
//     soft shadows at run time and only its bounced light baked (FR-593). Colours of dusk and night from §10.3 step 7; every number is in IwTimeSet (IwWorldConfig.cs), in words LIGHTING.md section 14.1.
//   Lamps (layout.lamps): every lamp is a core cone pointing down (the pool on the ground; tilted towards the lamp's facing) plus a weak Baked
//     point (Fill) for the pole and the wall beside it (graphics loop r1, DECISIONS FR-170); colour cool = slightly cool white (ordinary pole lamps), warm = the look's lamp colour (lanterns) (W§8 recommendation);
//     range and intensity from the layout; Baked, except `mixed: true` -> Mixed with soft shadows (W§8: "Baked except the few the player
//     stands under"). At most 4 Mixed lights may overlap (§10.3 step 6): checked with Unity's bounding-box rule; a lamp that cannot get one
//     of the 4 shadowmask channels is demoted to Baked (WARN).
//   Lamps on / off per time set (IwWorldConfig): on in both (dusk 18:40 = photocells on; integration decision). Off = the light objects are inactive, so a
//     bake writes no lamp light and no shadowmask channel for them (§10.3 step 11 mechanics). Night with lamps on and Mixed lamps writes a
//     shadowmask: a deliberate deviation from "night = Mixed lamps off" of the Look Lab rooms (proposed DECISIONS row).
//   Shop windows, signs, vending machines and door lamps as light sources: IwWorldBuilder.LightSources.cs. Probes: IwWorldBuilder.Probes.cs.
//     Contact shadows and the coloured light of signals: IwWorldBuilder.LightPools.cs. Relight without a world build: IwWorldRelight.cs.
//   Lightmapping (§10.3 step 8): Baked GI on, Realtime GI off, Shadowmask, Directional, pages of 1024 (LightmapMaxSize, FR-182; 512 in the
//     Look Lab). Texels per unit by chunk and distance to the walk routes (IwWorldBuilder.LightmapScale.cs); what has no row there gets 1.5.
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
        public const string LightsRootName = "Lighting", LampsRootName = "Lamps", ThrowName = "Throw";
        public const string ProbesRootName = "Probes";

        static void BuildLighting(Result res, IwTimeSet ts, IwLayout L)
        {
            var root = new GameObject(LightsRootName).transform;

            BuildSky(ts, root);
            BuildLamps(res, ts, L, root);
            BuildLightSources(res, ts, L, root);                      // shop windows, signs, vending machines, doors (IwWorldBuilder.LightSources.cs)
        }

        /// <summary>Sun or moon, and the bright side of the sky (IwTimeSet.skyAngle): Realtime by day, Baked and wide at dusk and at night (FR-290). The one named
        /// Sun or Moon keeps the bearing in every scene: the sky and what mirrors it turn with it (IwSky).</summary>
        static void BuildSky(IwTimeSet ts, Transform root)
        {
            foreach (var n in new[] { "Sun", IwDrawDistance.MoonName, SkyGlowName }) { var t = root.Find(n); if (t != null) UnityEngine.Object.DestroyImmediate(t.gameObject); }
            var sun = SkyLight(root, ts.night ? IwDrawDistance.MoonName : "Sun", ts.sunColor, ts.skyAngle > 0f ? ts.skyIntensity : ts.sunIntensity, ts.sunAzimuth, ts.skyAngle > 0f ? ts.skyElevation : ts.sunElevation, ts.skyAngle, ts.sunBounce);
            RenderSettings.sun = sun;
            if (ts.glowIntensity > 0f) SkyLight(root, SkyGlowName, ts.glowColor, ts.glowIntensity, ts.glowAzimuth, ts.glowElevation, ts.glowAngle);
        }

        const string SkyGlowName = "SkyGlow";

        /// <summary>Baked at dusk and at night (wide, FR-290); by day Mixed for its bounced light alone (FR-593), without that Realtime.</summary>
        static LightmapBakeType SunMode(float angle, float bounce) { return angle > 0f ? LightmapBakeType.Baked : bounce > 0f ? LightmapBakeType.Mixed : LightmapBakeType.Realtime; }
        public static LightmapBakeType SunMode(IwTimeSet ts) { return SunMode(ts.skyAngle, ts.sunBounce); }

        /// <summary>"Baked Indirect" where the sun is Mixed for its bounced light (day): all Mixed lights of that scene, also the switch lamps of the café, keep their
        /// direct light and shadows at run time, and no page gets a shadowmask. Elsewhere Shadowmask (§10.3 step 8).</summary>
        public static MixedLightingMode MixedMode(IwTimeSet ts) { return SunMode(ts) == LightmapBakeType.Mixed ? MixedLightingMode.IndirectOnly : MixedLightingMode.Shadowmask; }

        static Light SkyLight(Transform root, string name, Color color, float intensity, float azimuth, float elevation, float angle, float bounce = 0f)
        {
            var go = new GameObject(name); go.transform.SetParent(root, false); go.transform.SetSiblingIndex(name == SkyGlowName ? 1 : 0);
            var l = go.AddComponent<Light>();
            l.type = LightType.Directional; l.color = color; l.intensity = intensity; l.shadows = LightShadows.Soft;
            l.lightmapBakeType = SunMode(angle, bounce); if (angle > 0f) l.shadowAngle = angle;       // Realtime: §10.3 step 7
            if (l.lightmapBakeType == LightmapBakeType.Mixed) l.bounceIntensity = bounce;
            var f = new IwTimeSet { sunAzimuth = azimuth, sunElevation = elevation }.SunForward;
            go.transform.rotation = Quaternion.LookRotation(f, Vector3.up);
            Debug.Log("FTF-BUILD " + name + ": " + l.lightmapBakeType + ", colour " + color + " intensity " + F(intensity) + " from azimuth " + F(azimuth) + " elevation " + F(elevation) + ", " + F(angle) + " degrees wide, forward " + V(f));
            return l;
        }

        /// <summary>One street lamp = a core cone that makes the pool (Baked, or Mixed where the player stands under it) and a weak Baked fill
        /// that reaches the pole, the wall behind it and the eaves (graphics loop r1: LI-7, ST-5, LI-11, LI-6, GR-11). Named by the layout id;
        /// the fill hangs under it as `Fill`.</summary>
        static void BuildLamps(Result res, IwTimeSet ts, IwLayout L, Transform root)
        {
            var lampsRoot = new GameObject(LampsRootName).transform; lampsRoot.SetParent(root, false);
            var mixed = new List<Light>();
            foreach (var lp in L.lamps)
            {
                var k = LampKind(lp, ts); if (k.scale <= 0f) continue;                                  // a lamp that is off at this hour (the canopy at night)
                var go = new GameObject(lp.id); go.transform.SetParent(lampsRoot, false);
                go.transform.position = LampLightPosition(lp, k.drop, k.lantern);
                float fr = lp.facing * Mathf.Deg2Rad, tilt = k.tilt * Mathf.Deg2Rad;
                var f = new Vector3(Mathf.Sin(fr), 0f, Mathf.Cos(fr)); go.transform.position += f * k.reach;
                go.transform.rotation = Quaternion.LookRotation((Vector3.down * Mathf.Cos(tilt) + f * Mathf.Sin(tilt)).normalized, f);
                float core = lp.intensity * k.scale * LampVariation(lp.id);
                var l = go.AddComponent<Light>();
                if (k.area.x > 0f) { l.type = LightType.Rectangle; l.areaSize = k.area; }
                else if (k.angle > 0f) { l.type = LightType.Spot; l.spotAngle = k.angle; l.innerSpotAngle = k.angle * k.inner; } else l.type = LightType.Point;
                l.shadowRadius = k.size; l.color = k.color; l.range = lp.range; l.shadows = LightShadows.Soft; l.intensity = core;
                l.lightmapBakeType = LightmapBakeType.Baked;
                if (lp.mixed)
                {
                    l.lightmapBakeType = LightmapBakeType.Mixed;
                    l.intensity = core * IwWorldConfig.MixedCoreBoost; l.bounceIntensity = 1f / IwWorldConfig.MixedCoreBoost;
                    if (l.type == LightType.Spot) l.cookie = LampCookie(l.spotAngle, l.innerSpotAngle);
                }
                if (k.fill > 0f)
                {
                    var fill = new GameObject("Fill"); fill.transform.SetParent(go.transform, false);
                    var fl = fill.AddComponent<Light>();
                    fl.type = LightType.Point; fl.color = k.color; fl.range = k.fillRange; fl.intensity = core * ts.lampFillScale * k.fill;
                    fl.shadows = LightShadows.Soft; fl.lightmapBakeType = LightmapBakeType.Baked;
                }
                if (lp.second != null)
                {
                    var side = new GameObject(ThrowName); side.transform.SetParent(go.transform, false);
                    side.transform.rotation = Quaternion.Euler(lp.second.down, lp.second.to, 0f);
                    var sl = side.AddComponent<Light>();
                    sl.type = LightType.Spot; sl.spotAngle = lp.second.cone; sl.innerSpotAngle = lp.second.cone * 0.1f; sl.color = k.color; sl.range = lp.second.range;
                    sl.intensity = core * ts.lampFillScale * lp.second.strength; sl.shadowRadius = k.size; sl.shadows = LightShadows.Soft; sl.lightmapBakeType = LightmapBakeType.Baked;
                }
                go.SetActive(ts.lampsOn);
                if (lp.mixed && ts.lampsOn) mixed.Add(l);
            }
            res.demoted = LimitMixedOverlap(res, mixed);
            var all = lampsRoot.GetComponentsInChildren<Light>(true);
            res.lampsMixed = all.Count(x => x.lightmapBakeType == LightmapBakeType.Mixed);
            res.lampsBaked = all.Count(x => x.lightmapBakeType == LightmapBakeType.Baked);
            Debug.Log("FTF-BUILD lamps: " + L.lamps.Count + " lamps = " + all.Length + " lights (" + res.lampsBaked + " Baked, " + res.lampsMixed + " Mixed), " + (ts.lampsOn ? "ON" : "OFF (inactive: no light, no shadowmask)") + " in the " + ts.name.ToLowerInvariant());
        }

        /// <summary>The picture a street lamp that burns at run time throws: the same soft pool as its baked neighbours (IwWorldBakeLights.cs). Unity's own cookie is full to three quarters of
        /// the radius and then a hard rim, and the realtime light knows no inner angle (FR-703). Only the alpha counts; the 0.909 is the baker's square, seen after the 2.2 of the lightmap.
        /// One picture of 128 px (16 KB) for each width of cone; black on its border, because it is clamped there.</summary>
        static Texture2D LampCookie(float cone, float inner)
        {
            const int N = 128; float half = cone * 0.5f * Mathf.Deg2Rad, co = Mathf.Cos(half), ci = Mathf.Cos(inner * 0.5f * Mathf.Deg2Rad), tan = Mathf.Tan(half);
            var a = new byte[N * N];
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    float r = new Vector2(x - (N - 1) * 0.5f, y - (N - 1) * 0.5f).magnitude / ((N - 1) * 0.5f);      // 1 on the middle of the outermost pixels
                    if (r >= 1f) continue;
                    a[y * N + x] = (byte)Mathf.RoundToInt(255f * Mathf.Pow(Mathf.Clamp01((Mathf.Cos(Mathf.Atan(r * tan)) - co) / (ci - co)), 0.909f));
                }
            IwEditorUtil.EnsureFolder(LightGenDir);
            string name = "LampCookie_" + Mathf.RoundToInt(cone), path = LightGenDir + "/" + name + ".asset";
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path); bool made = tex == null;
            if (made) tex = new Texture2D(N, N, TextureFormat.Alpha8, false, true) { name = name };
            tex.wrapMode = TextureWrapMode.Clamp; tex.filterMode = FilterMode.Bilinear;
            tex.SetPixelData(a, 0); tex.Apply(false, false);
            if (made) AssetDatabase.CreateAsset(tex, path); else EditorUtility.SetDirty(tex);
            return tex;
        }

        /// <summary>angle 0 = a point light (a lantern of paper); inner = share of the cone in full light; size = radius of the source (soft shadow edges in the bake);
        /// reach = metres out of the wall in front of the fitting; area = a row of flat lamps as one area light.</summary>
        struct LampShape { public bool lantern; public Vector2 area; public float angle, inner, tilt, scale, fill, fillRange, drop, reach, size; public Color color; }

        static LampShape LampKind(IwLayout.Lamp lp, IwTimeSet ts)
        {
            var s = new LampShape { fill = 1f, inner = IwWorldConfig.LampInner, drop = IwWorldConfig.PoleLightDrop, size = IwWorldConfig.LampShadowRadius, fillRange = IwWorldConfig.LampFillRange, color = lp.color == "warm" ? IwWorldConfig.WarmLamp : IwWorldConfig.CoolLamp };
            switch (lp.kind)
            {
                case "security":
                    s.angle = IwWorldConfig.SecuritySpotAngle; s.tilt = IwWorldConfig.SecuritySpotTilt; s.scale = ts.securityLampScale; s.fill = 0.6f; s.fillRange = 5.5f;      // a shielded head: the wall behind it falls off quickly
                    s.color = lp.color == "green" ? IwWorldConfig.SecurityLampGreen : IwWorldConfig.SecurityLamp; break;
                case "port_post":
                    s.angle = IwWorldConfig.PortSpotAngle; s.tilt = IwWorldConfig.PortSpotTilt; s.scale = ts.portLampScale; s.fill = 0.5f; s.fillRange = 4f; break;
                // the small lamps (FR-292; Tools/world/layout/lights_r2.py, the fitting is Light_Fittings.fbx)
                case "votive": s.angle = 0f; s.drop = 0f; s.size = 0.1f; s.fill = 0f; s.color = IwWorldConfig.PaperLamp; s.scale = ts.smallLampScale; break;
                case "eave_bulb": s.angle = 142f; s.inner = 0.35f; s.drop = 0.03f; s.size = 0.05f; s.fill = 0f; s.color = IwWorldConfig.BulbLamp; s.scale = ts.smallLampScale; break;
                case "wall_arm": case "board_arm": s.angle = 146f; s.inner = 0.3f; s.drop = 0.03f; s.size = 0.06f; s.fill = 0f; s.color = IwWorldConfig.BulbLamp; s.scale = ts.smallLampScale; break;       // over a shutter (FR-438), over the town map (FR-579)
                case "soffit_row": s.area = lp.size; s.drop = 0.10f; s.fill = 0f; s.color = IwWorldConfig.CanopyLamp; s.scale = ts.shopLight; break;                                       // under the canopy of the store (FR-580)
                case "wall_box": s.angle = 0f; s.drop = 0f; s.reach = lp.reach > 0f ? lp.reach : 0.24f; s.size = 0.06f; s.fill = 0f; s.color = lp.color == "warm" ? IwWorldConfig.BulbLamp : IwWorldConfig.CanopyLamp; s.scale = ts.smallLampScale; break;
                case "ground_spot":                                                                 // a spike lamp in a bed, aimed up into the tree. The cone is wide and fades to its rim (LampCookie): the trunk is lit from the ground up, flowers and paving are not (FR-509, FR-578, FR-700)
                    s.angle = 124f; s.inner = 0.3f; s.tilt = 90f + lp.aim; s.drop = 0f; s.size = 0.05f; s.fill = 0f; s.color = IwWorldConfig.BulbLamp; s.scale = ts.smallLampScale; break;
                case "canopy": case "canopy_eve":
                    s.angle = 118f; s.inner = 0.25f; s.drop = 0.02f; s.size = 0.08f; s.fill = 0f; s.color = IwWorldConfig.CanopyLamp; s.scale = lp.kind == "canopy_eve" && ts.night ? 0f : ts.smallLampScale; break;
                case "park_post": s.angle = 136f; s.inner = 0.2f; s.drop = 0.03f; s.size = 0.2f; s.fill = 0f; s.color = IwWorldConfig.CanopyLamp; s.scale = ts.parkLampScale; break;
                case "relay_mast": s.angle = 124f; s.inner = 0.2f; s.tilt = 14f; s.drop = 0.03f; s.size = 0.08f; s.fill = 0f; s.color = IwWorldConfig.SecurityLamp; s.scale = ts.parkLampScale; break;
                case "pole_arm": case "plain_pole": case "wall":
                    bool lane = lp.pos.y < IwWorldConfig.LaneLampMaxY;
                    s.angle = lane ? IwWorldConfig.LaneSpotAngle : IwWorldConfig.PoleSpotAngle; s.tilt = lane ? IwWorldConfig.LaneSpotTilt : IwWorldConfig.PoleSpotTilt;
                    s.scale = lane ? ts.laneLampScale : ts.poleLampScale; if (lane) s.fillRange = 7f; else s.fill = 2.5f;      // short and strong: the wall and the pole at the head, not the road between two lamps
                    break;
                default:
                    s.lantern = true; s.angle = IwWorldConfig.LanternSpotAngle; s.tilt = 0f; s.scale = ts.lanternLampScale; s.fillRange = 8f; break;
            }
            s.fill *= lp.fill;                                                                  // a lamp whose wall needs more than others (FR-624)
            return s;
        }

        /// <summary>No two lamps are equally old: +-12 %, and two tired ones (fixed, so a rebuild changes nothing).</summary>
        static float LampVariation(string id)
        {
            if (id == "lamp_r122_R04" || id == "lamp_pref2_lantern_L02") return 0.72f;
            return Mathf.Lerp(0.88f, 1.12f, Hash01(id));
        }

        /// <summary>FNV-1a of a name as 0..1: the same on every machine and in every run.</summary>
        static float Hash01(string s)
        {
            uint h = 2166136261;
            foreach (char c in s) { h ^= c; h *= 16777619; }
            h ^= h >> 15; h *= 0x2c1b3c6d; h ^= h >> 12;
            return (h & 0xffffff) / (float)0x1000000;
        }

        /// <summary>Where the light sits: out of the lamp geometry (IwWorldConfig.PoleLightDrop / LanternLight*), so baked shadow rays reach it.</summary>
        public static Vector3 LampLightPosition(IwLayout.Lamp lp, float drop, bool lantern)
        {
            if (!lantern) return lp.pos + Vector3.down * drop;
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

        // ------------------------------------------------------------------ LightingSettings (§10.3 step 8)

        public static LightingSettings ApplyLightingSettings(IwTimeSet ts)
        {
            string path = IwWorldConfig.SceneDir + "/" + ts.sceneName + ".lighting";
            var ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(path);
            bool isNew = ls == null;
            if (isNew) ls = new LightingSettings();
            ls.name = ts.sceneName;
            ls.bakedGI = true; ls.realtimeGI = false;                                   // Unity 6: no Auto Generate (autoGenerate is obsolete); bakes are on demand
            ls.mixedBakeMode = MixedMode(ts);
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
            return BakeOpenScene(ts, scene, res);
        }

        // -iwBakeQuick            a bake for judging light in 2-3 minutes: 1 texel per metre, few samples, one bounce. Never the final one: it is
        //                         grainy, small shadows are missing and the mean is up to 1 of 255 off.
        // -iwBakeArea x,z,r       (with -iwBakeQuick) only what stands within r metres of (x, z) gets its full texels, the rest a tenth.
        static bool CmdFlag(string n) { return Environment.GetCommandLineArgs().Contains(n); }
        static string CmdArg(string n) { var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, n); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }

        /// <summary>A mesh whose lightmap UVs have no area gets the whole first page as its place, and its thousands of point-sized charts write over the
        /// texels of the roads there (dark and bright spots in every pool). Such a renderer takes light from the probes instead.</summary>
        static void EmptyLightmapUvs()
        {
            var bad = new List<string>(); var area = new Dictionary<Mesh, float>();
            foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            {
                var mf = mr.GetComponent<MeshFilter>(); if (mr.receiveGI != ReceiveGI.Lightmaps || mf == null || mf.sharedMesh == null || !GameObjectUtility.AreStaticEditorFlagsSet(mr.gameObject, StaticEditorFlags.ContributeGI)) continue;
                float a;
                if (!area.TryGetValue(mf.sharedMesh, out a))
                {
                    var uv = mf.sharedMesh.uv2; if (uv.Length == 0) uv = mf.sharedMesh.uv; var t = mf.sharedMesh.triangles;
                    for (int i = 0; uv.Length > 0 && i + 2 < t.Length; i += 3) { Vector2 p = uv[t[i]], q = uv[t[i + 1]] - p, r = uv[t[i + 2]] - p; a += Mathf.Abs(q.x * r.y - q.y * r.x) * 0.5f; }
                    area[mf.sharedMesh] = a;
                }
                if (a > 1e-4f) continue;
                mr.receiveGI = ReceiveGI.LightProbes; Record(mr); bad.Add(mr.name);
            }
            if (bad.Count > 0) Debug.LogWarning("FTF-BAKE WARN " + bad.Count + " renderers without area in their lightmap UVs take light from probes: " + string.Join(" ", bad.Take(12).ToArray()));
        }

        static bool BakeOpenScene(IwTimeSet ts, UnityEngine.SceneManagement.Scene scene, Result res)
        {
            var ls = ApplyLightingSettings(ts);
            bool quick = CmdFlag("-iwBakeQuick"); var shrunk = new List<KeyValuePair<MeshRenderer, float>>(); var left = new List<GameObject>();
            if (quick)
            {
                ls.lightmapResolution = 1f; ls.directSampleCount = 64; ls.indirectSampleCount = 48; ls.environmentSampleCount = 32; ls.maxBounces = 1; ls.lightProbeSampleCountMultiplier = 1f;
                var area = (CmdArg("-iwBakeArea") ?? "").Split(',').Select(v => { float f; return float.TryParse(v, NumberStyles.Float, CultureInfo.InvariantCulture, out f) ? f : float.NaN; }).ToArray();
                if (area.Length == 3 && !area.Any(float.IsNaN))
                    foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
                    {
                        if (mr.receiveGI != ReceiveGI.Lightmaps || !GameObjectUtility.AreStaticEditorFlagsSet(mr.gameObject, StaticEditorFlags.ContributeGI)) continue;
                        var b = mr.bounds; if (Vector2.Distance(new Vector2(b.ClosestPoint(new Vector3(area[0], b.center.y, area[1])).x, b.ClosestPoint(new Vector3(area[0], b.center.y, area[1])).z), new Vector2(area[0], area[1])) < area[2]) continue;
                        shrunk.Add(new KeyValuePair<MeshRenderer, float>(mr, mr.scaleInLightmap)); mr.scaleInLightmap *= 0.1f;
                    }
                // weeds, wires, pots and the far LODs take light from probes and throw no shadow one could name: without them the light baker needs half the memory
                foreach (var mr in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
                    if (mr.receiveGI == ReceiveGI.LightProbes && GameObjectUtility.AreStaticEditorFlagsSet(mr.gameObject, StaticEditorFlags.ContributeGI) &&
                        (mr.bounds.size.y < 1.3f || mr.name.StartsWith("Nature_Weeds", StringComparison.Ordinal) || mr.name.StartsWith("Streets_Wires", StringComparison.Ordinal) || mr.name.Contains("LOD1") || mr.name.Contains("LOD2"))) left.Add(mr.gameObject);
                foreach (var g in left) GameObjectUtility.SetStaticEditorFlags(g, GameObjectUtility.GetStaticEditorFlags(g) & ~StaticEditorFlags.ContributeGI);
                Debug.LogWarning("FTF-BAKE WARN quick bake: only for judging light, never commit it; " + left.Count + " small or far-LOD renderers left out" + (shrunk.Count > 0 ? "; " + shrunk.Count + " renderers outside the area shrunk" : ""));
            }
            Debug.Log("FTF-BAKE start " + ts.name + ": " + ls.lightmapper + ", " + F(ls.lightmapResolution) + " texels/unit, page " + ls.lightmapMaxSize + ", samples " + ls.directSampleCount + "/" + ls.indirectSampleCount + "/" + ls.environmentSampleCount + ", cores " + SystemInfo.processorCount);
            EmptyLightmapUvs();
            var sw = Stopwatch.StartNew();
            bool ok = BakeWithSimplePlants(scene, () => BakeStates(ts, scene, res));           // IwPlantBake.cs: heavy plants bake with their level 1; IwWorldSecondLight.cs: the night scene twice, with the café open and closed (FR-263)
            sw.Stop();
            foreach (var kv in shrunk) kv.Key.scaleInLightmap = kv.Value;
            foreach (var g in left) GameObjectUtility.SetStaticEditorFlags(g, GameObjectUtility.GetStaticEditorFlags(g) | StaticEditorFlags.ContributeGI);
            if (ok && (LightmapSettings.lightmaps == null || LightmapSettings.lightmaps.Length == 0)) { Debug.LogError("FTF-BAKE no lightmap came back: the light baker was killed (memory?)"); return false; }
            if (quick) ApplyLightingSettings(ts);                                              // the asset keeps the real settings
            if (!ok) return false;
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();

            var maps = LightmapSettings.lightmaps;
            int shadowmasks = maps.Count(m => m.shadowMask != null), dirs = maps.Count(m => m.lightmapDir != null);
            Check(res, ts.name + " lightmap pages > 0, all <= " + IwWorldConfig.LightmapMaxSize, maps.Length > 0 && maps.All(m => m.lightmapColor != null && m.lightmapColor.width <= IwWorldConfig.LightmapMaxSize && m.lightmapColor.height <= IwWorldConfig.LightmapMaxSize),
                  maps.Length + " pages, " + dirs + " directional");
            Check(res, ts.name + " directional mode", LightmapSettings.lightmapsMode == LightmapsMode.CombinedDirectional && dirs == maps.Length, LightmapSettings.lightmapsMode.ToString());
            var activeMixed = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).Where(l => l.lightmapBakeType == LightmapBakeType.Mixed && l.type != LightType.Directional).ToArray();
            if (MixedMode(ts) == MixedLightingMode.IndirectOnly)
            {
                var all = UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).Where(l => l.lightmapBakeType == LightmapBakeType.Mixed).ToArray();
                Check(res, ts.name + " Mixed lights baked for their bounced light only, no shadowmask (FR-593)", shadowmasks == 0 && RenderSettings.sun != null && all.Contains(RenderSettings.sun) && all.All(l => l.bakingOutput.isBaked && l.bakingOutput.lightmapBakeType == LightmapBakeType.Mixed && l.bakingOutput.mixedLightingMode == MixedLightingMode.IndirectOnly),
                      shadowmasks + " shadowmask pages; " + string.Join(", ", all.Select(l => l.name + "=" + l.bakingOutput.lightmapBakeType + "/" + l.bakingOutput.mixedLightingMode).ToArray()));
            }
            else if (activeMixed.Length > 0)
            {
                Check(res, ts.name + " shadowmask written (" + activeMixed.Length + " active Mixed lamps)", shadowmasks > 0, shadowmasks + " shadowmask pages");
                var outs = activeMixed.OrderBy(l => l.name).Select(l => l.name + "=" + l.bakingOutput.lightmapBakeType + "/ch" + l.bakingOutput.occlusionMaskChannel).ToArray();
                Check(res, ts.name + " Mixed lamps kept Mixed with a shadowmask channel", activeMixed.All(l => l.bakingOutput.isBaked && l.bakingOutput.lightmapBakeType == LightmapBakeType.Mixed && l.bakingOutput.occlusionMaskChannel >= 0), string.Join(", ", outs));
            }
            else Check(res, ts.name + " no shadowmask without Mixed lamps (§10.3 step 11)", shadowmasks == 0, shadowmasks + " shadowmask pages");
            var lp = LightmapSettings.lightProbes;
            var group = UnityEngine.Object.FindFirstObjectByType<LightProbeGroup>();
            Check(res, ts.name + " light probes baked", lp != null && group != null && lp.count > 0, "baked " + (lp != null ? lp.count : 0) + " of " + (group != null ? group.probePositions.Length : 0) + " placed");
            int looked; var black = BlackProbes(IwLayout.Load(), 12f, out looked);
            Check(res, ts.name + " no black light probes beside the roads (GR-1; at most 1 %)", looked > 0 && black.Count <= looked * 0.01f, black.Count + " of " + looked + (black.Count > 0 ? ": " + string.Join("; ", black.Where((p, i) => i % Mathf.Max(1, black.Count / 12) == 0).Select(AboutProbe).ToArray()) : ""));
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
