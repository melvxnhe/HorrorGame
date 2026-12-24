// IwWorldRelight.cs  -  new light in an already built world scene: lamps, light sources, probes, contact shadows and signal light are placed
// again by the same code as in a world build, then the scene is baked. For judging light without the long way round (world build, game
// assembly, full bake). The final scenes still come from IwWorldBuilder.BuildAllBatch + GameAssembler + the bakes. Not named
// IwWorldBuilder.*: it adds nothing to a built scene, the world stamp (FR-134) stays as it is.
//   Entry: Iwatsuki.EditorTools.IwWorldBuilder.RelightBatch  [-iwScene Evening|Night|Day (default Evening)] [-iwNoBake] [-iwBakeQuick [-iwBakeArea x,z,r]]
//          Iwatsuki.EditorTools.IwWorldBuilder.RelightAndCaptureBatch  the same, then IwWorldCapture with its arguments in the same Editor run
//          -iwBalance "poleLampScale=4.2,shopLight=0.8"   tries values of the light balance without editing IwWorldConfig
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public static void RelightBatch() { RunBatch(RelightArgs); }

        public static void RelightAndCaptureBatch()
        {
            ResetGeneratedAssetFlags();
            bool ok = false;
            try { ok = RelightArgs(); } catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            if (!ok) Debug.LogError("FTF-BUILD relight: not clean, pictures are taken all the same");
            IwWorldCapture.CaptureBatch();                                  // exits the Editor
        }

        static bool triedValues;                                              // this run places the lamps with other values than IwWorldConfig has: the scene is not one to build a player from (FR-500)

        static bool RelightArgs()
        {
            string want = CmdArg("-iwScene") ?? "Evening";
            var ts = IwWorldConfig.All.First(t => string.Equals(t.name, want, StringComparison.OrdinalIgnoreCase));
            foreach (var kv in (CmdArg("-iwBalance") ?? "").Split(',').Select(p => p.Split('=')).Where(p => p.Length == 2))
            {
                var f = typeof(IwTimeSet).GetField(kv[0].Trim());
                if (f == null || f.FieldType != typeof(float)) { Debug.LogError("FTF-BUILD relight: no balance value " + kv[0]); return false; }
                f.SetValue(ts, float.Parse(kv[1], CultureInfo.InvariantCulture)); triedValues = true; Debug.Log("FTF-BUILD relight: " + kv[0] + " = " + kv[1]);
            }
            return Relight(ts, !CmdFlag("-iwNoBake"));
        }

        static bool Relight(IwTimeSet ts, bool bake)
        {
            var res = new Result(); string path = labAreas != null ? LabScene(ts) : IwWorldConfig.ScenePath(ts);      // IwWorldLab.cs
            AssetDatabase.Refresh();
            if (!IwMaterialBuilder.Build()) res.fails++;
            registry = IwMaterialBuilder.LoadRegistry(); matCache = new Dictionary<string, Material>();
            var L = IwLayout.Load();
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            var roots = scene.GetRootGameObjects();
            var world = roots.First(g => g.name == WorldRootName).transform; var lighting = roots.First(g => g.name == LightsRootName).transform; var probes = roots.First(g => g.name == ProbesRootName).transform;
            chunksRoot = world.Find("Chunks");

            // the lamp models (new lamps of the layout) and props the scene does not have yet
            RenewChunk(res, "Streets_Lamps"); RenewChunk(res, FittingsChunk);
            var kit = world.Find("Kit"); var fresh = new List<GameObject>();
            foreach (var p in labAreas != null ? new List<IwLayout.Prop>() : L.props)
            {
                if (kit.Find(p.id) != null) continue;
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(KitPrefabPath(p.kit)); if (prefab == null) continue;
                int st; fresh.Add(Place(new KitInfo { name = p.kit, prefab = prefab }, kit, p.id, new Vector3(p.pos.x, SnapY(p.pos, out st), p.pos.z), p.facing, Vector3.one));
            }
            // evening / night materials again (door lamps of an earlier relight go dark first), and the ones of new props
            var em = world.GetComponent<Iwatsuki.IwNightEmissives>();
            if (em != null)
            {
                var fittings = chunksRoot.Find(FittingsChunk); em.slots.RemoveAll(x => x.renderer == null);
                foreach (var r in fresh.Concat(fittings != null ? new[] { fittings.gameObject } : new GameObject[0]).SelectMany(g => g.GetComponentsInChildren<Renderer>(true)))
                    for (int i = 0; i < r.sharedMaterials.Length; i++)
                    {
                        string n = r.sharedMaterials[i] != null ? IwMaterialBuilder.CleanName(r.sharedMaterials[i].name) : null;
                        if (n != null && RegistryMaterial(n + IwMaterialBuilder.NightSuffix) != null) em.slots.Add(new Iwatsuki.IwNightEmissives.Slot { renderer = r, index = i, evening = RegistryMaterial(n), night = RegistryMaterial(n + IwMaterialBuilder.NightSuffix) });
                    }
                for (int i = 0; i < em.slots.Count; i++)
                {
                    var s = em.slots[i]; if (s.night == null) continue;
                    var eve = RegistryMaterial(IwMaterialBuilder.CleanName(s.night.name).Replace(IwMaterialBuilder.NightSuffix, "")); if (eve != null) { s.evening = eve; em.slots[i] = s; }
                }
                em.Apply(ts.night); EditorUtility.SetDirty(em);
            }
            if (ts.day) ApplyDayMaterials(world);                           // else the relit day has the lit windows and lamps of the evening, and bakes their light

            BuildSky(ts, lighting);
            foreach (var n in new[] { LampsRootName, SourcesRootName }) { var t = lighting.Find(n); if (t != null) UnityEngine.Object.DestroyImmediate(t.gameObject); }
            BuildLamps(res, ts, L, lighting);
            BuildLightSources(res, ts, L, lighting);
            foreach (Transform c in chunksRoot) if (Array.IndexOf(PlantChunks, c.name) >= 0) { SetChunkPerf(c.name, c.gameObject); SetPlantLight(c.name, c.gameObject); }     // a scene built before a change of the volumes
            PlaceLightProbes(res, L, probes);
            BuildGroundFx(res, ts, L, world); StampTried(scene, triedValues);
            foreach (var t in roots.SelectMany(g => g.GetComponentsInChildren<Transform>(true)).Where(t => t.name == "PlayerBike" || t.name.StartsWith("ShareScooter_", StringComparison.Ordinal)).ToList())
                AddContactQuad(t.gameObject, t.name == "PlayerBike" ? "PlayerBike" : "ShareScooter", 0.5f, t.name == "PlayerBike" ? 1.86f : 1.75f, false);     // as GameAssembler does
            Debug.Log("FTF-BUILD relight " + ts.name + ": " + fresh.Count + " new props, " + res.fails + " FAIL, " + res.warns + " WARN");
            if (labAreas != null) KeepLab();
            EditorSceneManager.MarkSceneDirty(scene);
            if (!bake) return EditorSceneManager.SaveScene(scene) && res.fails == 0;
            EditorSceneManager.SaveScene(scene);
            WaitForMemory(labAreas != null ? 2500 : 6000, 900);
            return BakeOpenScene(ts, scene, res);
        }

        /// <summary>The light baker is a second process that needs about 4 GB beside the Editor. On a machine that runs several Editors at once it
        /// is killed when the memory is gone and the bake ends with nothing, so wait for a free moment without another bake (Linux only).</summary>
        static void WaitForMemory(int megabytes, int seconds)
        {
            Func<int> free = () => { try { var l = File.ReadLines("/proc/meminfo").First(x => x.StartsWith("MemAvailable", StringComparison.Ordinal)); return int.Parse(new string(l.Where(char.IsDigit).ToArray())) / 1024; } catch { return int.MaxValue; } };
            EditorUtility.UnloadUnusedAssetsImmediate(); GC.Collect();
            int waited = 0;
            for (; (free() < megabytes || System.Diagnostics.Process.GetProcessesByName("LightBaker").Length > 0) && waited < seconds; waited += 5) System.Threading.Thread.Sleep(5000);
            Debug.Log("FTF-BAKE memory: " + free() + " MB free after waiting " + waited + " s");
        }

        /// <summary>Takes one world chunk out and puts it back from its FBX, as BuildChunks does.</summary>
        static void RenewChunk(Result res, string name)
        {
            var old = chunksRoot.Find(name); int at = old != null ? old.GetSiblingIndex() : -1; if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldConfig.WorldArtDir + "/" + name + ".fbx"); if (model == null) return;
            var wrap = Wrapper(name, chunksRoot); if (at >= 0) wrap.SetSiblingIndex(at);
            var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap);
            AssignMaterials(res, inst); SetStatic(inst, true, 1f); SetChunkPerf(name, inst); SetPlantLight(name, inst);
            foreach (var mf in inst.GetComponentsInChildren<MeshFilter>(true))
            {
                if (mf.sharedMesh == null) continue;
                var mc = mf.gameObject.AddComponent<MeshCollider>(); mc.sharedMesh = mf.sharedMesh; mc.sharedMaterial = SurfaceMaterial(SurfaceOf(res, mf));
            }
        }
    }
}
