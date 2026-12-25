// IwWorldBuilder.PlantLods.cs  -  levels, shadows and instancing of the plants (asset quality update, plants; Design/AssetQuality/plants/BRIEF.md "Meshes").
//   kit pieces     Tree_* / Plant_* with <Piece>_LOD0 .. _LOD3 and an entry with "lod_metres" in Tools/world/plants/kit/<family>.json: PlantPrefab, called by BuildKitPrefabs.
//                  A piece without such an entry keeps the rules of the town's kit.
//   world chunks   Nature_* with cells of three meshes <Cell>_near, <Cell>_mid, <Cell>_away: SetPlantLevel, called by SetChunkPerf. One LODGroup per cell, on the near mesh. The
//                  metres come from "lod_metres" of the chunk's entry ("chunks" in the same files; none = DefaultMetres).
// Metres are those of a player on High (LOD bias 1) with the walking camera (FOV 60). For a piece they count from its middle and grow with the scale of the instance; for a cell
// from its edge, because the engine measures to the middle: half the diagonal is added. So a cell of 6 to 8 m keeps the near mesh close to the player, one of 30 m would show it at 27 m.
// The last number is where the thing ends, 0 = never.
//
// Shadows: LOD0 always casts (the light bake needs it), LOD1 from CastMid metres height on, the levels beyond from CastAll on: the shadow of a tuft at 10 m is under a pixel.
// The player gets a simpler caster under heavy near meshes and soft changes between the levels: IwPlantBuildStep, while a player is built, never in a scene file. In
// the editor and the capture tools the levels change at once, so a picture depends on nothing but the place of the camera.
// Bake: only LOD0 and _near contribute to it.
//
// Instancing: static batching writes the vertices of EVERY level of EVERY copy into its batches, 28 to 44 bytes a corner. 120 flower beds of 7,400 triangles (about 11,000 corners)
// would take 40 to 60 MB, the 1,772 plants of the layout at the triangle limits of BRIEF.md 450 MB per scene and more (the old ones: about 30), one copy of each piece
// 30 to 40 MB. A piece with InstanceFrom corners or more is therefore not batched: its copies share one mesh and
// draw together by GPU instancing (one draw per level and material instead of one per copy). What is smaller stays in the batches: under that size the copies cost
// less than the draws they save. A cell of a chunk exists once and has a light volume of its own, so no other draw can join it: it is not batched either and stays one mesh in the
// build for all town scenes (a batch would write it into each).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string PlantKitDir = "Tools/world/plants/kit", FoliageShader = "IW/Foliage";
        public const int InstanceFrom = 500;                                              // corners of all levels together
        public const float CastMid = 0.4f, CastAll = 1.2f;                                // metres of height
        static readonly float[] DefaultMetres = { 9f, 24f, 70f };                         // ground cover (pl_common.DISTANCES)
        static readonly string[] LevelNames = { "_near", "_mid", "_away" };
        const string PlantAnchor = "LightAnchor";

        // ------------------------------------------------------------------ what the generators say about a piece

        public sealed class PlantSpec { public string name, cls, collider; public float[] metres = new float[0]; public float height, trunk; public bool chunk; }

        static Dictionary<string, PlantSpec> plantSpecs; static string plantSpecsOf;
        static List<string> PlantSpecFiles()
        {
            var l = new List<string>(); if (File.Exists(IwWorldConfig.NatureBakedIdsPath)) l.Add(IwWorldConfig.NatureBakedIdsPath);
            if (Directory.Exists(PlantKitDir)) l.AddRange(Directory.GetFiles(PlantKitDir, "*.json").Select(f => f.Replace('\\', '/')).OrderBy(f => f, StringComparer.Ordinal));
            return l;
        }

        /// <summary>Kit pieces and chunks that have levels, by name: nature_baked_ids.json (merged by build.py) and over it the files of the families.</summary>
        public static Dictionary<string, PlantSpec> PlantSpecs()
        {
            var files = PlantSpecFiles(); string now = string.Join(";", files.Select(f => f + File.GetLastWriteTimeUtc(f).Ticks).ToArray());
            if (plantSpecs != null && plantSpecsOf == now) return plantSpecs;
            var map = new Dictionary<string, PlantSpec>(StringComparer.Ordinal);
            foreach (var f in files)
            {
                var d = J.O(IwJson.Parse(File.ReadAllText(f)));
                foreach (var part in new[] { "kit", "chunks" })
                    foreach (var kv in J.O(d, part) ?? new Dictionary<string, object>())
                    {
                        var e = J.O(kv.Value); var metres = e != null ? J.A(e, "lod_metres") : null; if (metres == null) continue;
                        map[kv.Key] = new PlantSpec { name = kv.Key, chunk = part == "chunks", cls = J.S(e, "class", ""), collider = J.S(e, "collider"), height = J.F(e, "model_height"), trunk = J.F(e, "trunk_radius"),
                                                      metres = metres.Select(o => J.F(o)).ToArray() };
                    }
            }
            plantSpecsOf = now; return plantSpecs = map;
        }

        /// <summary>A chunk that is all leaves, by the name of its file.</summary>
        public static bool IsPlantChunk(string file) { return Array.IndexOf(PlantChunks, file) >= 0; }
        public static bool IsPlantPiece(string kit) { return kit.StartsWith("Tree_", StringComparison.Ordinal) || kit.StartsWith("Plant_", StringComparison.Ordinal); }

        /// <summary>The number behind _LOD at the end of a renderer's name; 0 without one.</summary>
        public static int LodOf(string renderer)
        {
            int i = renderer.LastIndexOf("_LOD", StringComparison.Ordinal), n; return i >= 0 && int.TryParse(renderer.Substring(i + 4), out n) ? n : 0;
        }
        /// <summary>0 near, 1 mid, 2 away; -1 = a renderer without levels in its name.</summary>
        public static int PlantLevel(string renderer) { return Array.FindIndex(LevelNames, s => renderer.EndsWith(s, StringComparison.Ordinal)); }
        public static bool IsPlantLevel(string renderer) { return PlantLevel(renderer) >= 0 && renderer.StartsWith("Nature_", StringComparison.Ordinal); }
        static MeshRenderer LevelBeside(MeshRenderer r, int level)
        {
            int own = PlantLevel(r.name); var t = r.transform.parent != null ? r.transform.parent.Find(r.name.Substring(0, r.name.Length - LevelNames[own].Length) + LevelNames[level]) : null;
            return t != null ? t.GetComponent<MeshRenderer>() : null;
        }
        /// <summary>How many levels the cell of this near mesh has: 1 to 3.</summary>
        static int CellLevels(MeshRenderer near) { return 1 + Enumerable.Range(1, LevelNames.Length - 1).Count(i => LevelBeside(near, i) != null); }
        static MeshRenderer NearLevel(MeshRenderer r) { return PlantLevel(r.name) == 0 ? r : LevelBeside(r, 0); }

        static bool Leafy(Material m) { return m != null && m.shader != null && m.shader.name == FoliageShader; }
        static int Corners(IEnumerable<MeshRenderer> rs) { return rs.Sum(r => { var f = r.GetComponent<MeshFilter>(); return f != null && f.sharedMesh != null ? f.sharedMesh.vertexCount : 0; }); }
        internal static int Triangles(IEnumerable<Renderer> rs)
        {
            long n = 0;
            foreach (var r in rs) { var f = r != null ? r.GetComponent<MeshFilter>() : null; if (f == null || f.sharedMesh == null) continue; for (int s = 0; s < f.sharedMesh.subMeshCount; s++) n += (long)f.sharedMesh.GetIndexCount(s) / 3; }
            return (int)n;
        }

        /// <summary>Does this level throw a shadow in a scene file?</summary>
        public static bool LevelCasts(int level, float height) { return level == 0 || height >= CastAll || level == 1 && height >= CastMid; }

        // ------------------------------------------------------------------ kit pieces

        /// <summary>Finishes a kit prefab before it is saved: levels at the metres of its entry, shadows, one place for the probe light of all levels, instancing or batching. Returns
        /// false for a piece without an entry with levels: it stays as BuildKitPrefabs made it.</summary>
        static bool PlantPrefab(GameObject root)
        {
            PlantSpec spec; if (!PlantSpecs().TryGetValue(root.name, out spec) || spec.chunk || spec.metres.Length == 0) return false;
            var all = root.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.GetComponent<MeshFilter>() != null && r.GetComponent<MeshFilter>().sharedMesh != null).ToArray();
            if (all.Length == 0) { Debug.LogError("FTF-BUILD plant " + root.name + ": no mesh"); return false; }
            var levels = all.GroupBy(r => LodOf(r.name)).OrderBy(g => g.Key).Select(g => g.Cast<Renderer>().ToArray()).ToList();
            if (levels.Count != spec.metres.Length) Debug.LogError("FTF-BUILD plant " + root.name + ": " + levels.Count + " levels in the FBX, " + spec.metres.Length + " numbers in lod_metres");

            // the box of LOD0 in the space of the piece (the root stands at 0, unturned, while this runs)
            var box = levels[0][0].bounds; foreach (var r in levels[0]) box.Encapsulate(r.bounds);
            var group = root.GetComponentInChildren<LODGroup>(true);                      // the importer makes one from the names _LOD0, _LOD1 ...; none for a piece with one level
            if (group == null) { var t = root.transform; for (int i = 0; i < 2 && t.childCount > 0; i++) t = t.GetChild(0); group = t.gameObject.AddComponent<LODGroup>(); }      // root / "Model" / the FBX
            SetLevels(group, levels, spec.metres, 0f);

            // The probes round lamps begin at PlantLow, and a level must not take its light somewhere else than the one before: one anchor for all
            var a = root.transform.Find(PlantAnchor); if (a == null) { a = new GameObject(PlantAnchor).transform; a.SetParent(root.transform, false); }
            a.localPosition = new Vector3(box.center.x, Mathf.Max(box.center.y, LowAnchor), box.center.z);

            bool instanced = Corners(all) >= InstanceFrom || all.Any(IwPlantMesh.Is);       // small corners (IwPlantMesh.cs) never go into a static batch
            foreach (var r in all)
            {
                int level = LodOf(r.name); r.shadowCastingMode = LevelCasts(level, box.size.y) ? ShadowCastingMode.On : ShadowCastingMode.Off; r.receiveShadows = true;
                r.probeAnchor = a; r.lightProbeUsage = LightProbeUsage.BlendProbes; r.receiveGI = ReceiveGI.LightProbes; r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                if (r.sharedMaterials.All(Leafy)) r.reflectionProbeUsage = ReflectionProbeUsage.Off;        // IW/Foliage reads none, and a probe of its own would keep a plant out of the shared draw
                var flags = WorldFlags; if (level > 0) flags &= ~StaticEditorFlags.ContributeGI; if (instanced) flags &= ~StaticEditorFlags.BatchingStatic;
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags);
                if (instanced) foreach (var m in r.sharedMaterials) if (m != null && !m.enableInstancing && AssetDatabase.Contains(m)) { m.enableInstancing = true; EditorUtility.SetDirty(m); }     // IwMaterialBuilder writes false at the start of every build
            }
            SetKitLayer(root);                                                            // 0 now, whatever it was before the group
            return true;
        }

        /// <summary>One LODGroup over the levels: each lasts to its metres (the last number: the end, 0 = never) + `edge`. In the editor the levels change at once.</summary>
        static void SetLevels(LODGroup g, IList<Renderer[]> levels, IList<float> metres, float edge)
        {
            var l = new LOD[levels.Count]; for (int i = 0; i < l.Length; i++) l[i] = new LOD(0.9f - 0.8f * i / l.Length, levels[i]);
            g.fadeMode = LODFadeMode.None; g.animateCrossFading = false; g.SetLODs(l); g.RecalculateBounds();
            float last = 1f;
            for (int i = 0; i < l.Length; i++)
            {
                bool end = i == l.Length - 1; float at = metres[end ? metres.Count - 1 : Mathf.Min(i, metres.Count - 1)];      // the end stays the end when a level is missing
                last = l[i].screenRelativeTransitionHeight = at <= 0f && end ? 0f : Mathf.Min(HeightAt(g, Mathf.Max(at, 0.5f) + edge), last * 0.98f);
            }
            g.SetLODs(l);
        }

        // ------------------------------------------------------------------ cells of the world chunks

        /// <summary>Flags, shadows and levels of one cell mesh. The near mesh carries the group of its cell. Returns whether anything changed.</summary>
        static bool SetPlantLevel(string chunk, MeshRenderer r)
        {
            int level = PlantLevel(r.name); var near = NearLevel(r); bool flat = IsFlat(chunk, r.name);
            var cast = !flat && LevelCasts(level, (near != null ? near : r).bounds.size.y) ? ShadowCastingMode.On : ShadowCastingMode.Off;
            var old = GameObjectUtility.GetStaticEditorFlags(r.gameObject); var now = (old | StaticEditorFlags.OccludeeStatic) & ~(StaticEditorFlags.OccluderStatic | StaticEditorFlags.BatchingStatic); if (level > 0) now &= ~StaticEditorFlags.ContributeGI;
            bool leafy = r.sharedMaterials.All(Leafy) && r.reflectionProbeUsage != ReflectionProbeUsage.Off;
            bool changed = r.shadowCastingMode != cast || now != old || leafy || r.motionVectorGenerationMode != MotionVectorGenerationMode.ForceNoMotion;
            if (changed)
            {
                r.shadowCastingMode = cast; r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion; if (leafy) r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, now); Record(r); Record(r.gameObject);
            }
            if (level != 0) { if (near == null) Debug.LogError("FTF-BUILD plants: " + r.name + " without a near mesh"); return changed; }

            // a cell may leave out a level (nothing to simplify, or too small to see from there): the one before it lasts until the next one begins
            PlantSpec spec; PlantSpecs().TryGetValue(chunk, out spec); var all = spec != null && spec.metres.Length > 0 ? spec.metres : DefaultMetres;
            var levels = new List<Renderer[]> { new Renderer[] { r } }; var metres = new List<float>();
            for (int i = 1; i < LevelNames.Length; i++) { var o = LevelBeside(r, i); if (o == null) continue; levels.Add(new Renderer[] { o }); metres.Add(all[Mathf.Min(i - 1, all.Length - 1)]); }
            metres.Add(all[all.Length - 1]);
            var g = r.GetComponent<LODGroup>(); string before = g != null ? Levels(g) : ""; if (g == null) g = r.gameObject.AddComponent<LODGroup>();
            SetLevels(g, levels, metres, CellEdge(r.bounds));
            if (Levels(g) == before) return changed;
            Record(g); return true;
        }
        /// <summary>From the middle of a cell to its corner, in the plan.</summary>
        public static float CellEdge(Bounds b) { return new Vector2(b.extents.x, b.extents.z).magnitude; }
        static string Levels(LODGroup g) { return F(g.size) + ":" + string.Join(" ", g.GetLODs().Select(l => l.screenRelativeTransitionHeight.ToString("F4") + string.Join(",", l.renderers.Select(x => x != null ? x.name : "-").ToArray())).ToArray()); }

        /// <summary>Every LODGroup of a plant below World: pieces of World/Vegetation and World/Plants, cells of the chunks.</summary>
        public static List<LODGroup> PlantGroups(Transform world)
        {
            var l = new List<LODGroup>();
            foreach (var n in new[] { "Vegetation", PlantsRootName }) { var t = world.Find(n); if (t != null) l.AddRange(t.GetComponentsInChildren<LODGroup>(true).Where(g => AnchorAbove(g.transform, t))); }
            var chunks = world.Find("Chunks"); if (chunks != null) l.AddRange(chunks.GetComponentsInChildren<LODGroup>(true).Where(g => IsPlantLevel(g.name)));
            return l;
        }
        static bool AnchorAbove(Transform t, Transform stop) { for (; t != null && t != stop; t = t.parent) if (t.Find(PlantAnchor) != null) return true; return false; }

        // ------------------------------------------------------------------ the plants alone (UNITY_RUN.md)

        /// <summary>Imports the models and pictures of the plants again, nothing else: Kit/Tree_*, Kit/Plant_*, Textures/Plant_*, and the Nature_* chunks that have an entry with levels.
        /// New and changed files import by themselves when the project opens; this is for a changed rule. Batch: exits 0 / 1.</summary>
        public static void PlantImportBatch() { RunBatch(PlantImport); }
        static bool PlantImport()
        {
            AssetDatabase.Refresh(); var specs = PlantSpecs(); int n = 0; var bad = new List<string>();
            var files = Fbxs(IwWorldConfig.KitArtDir).Where(f => IsPlantPiece(Path.GetFileNameWithoutExtension(f))).ToList();
            files.AddRange(Fbxs(IwWorldConfig.WorldArtDir).Where(f => specs.ContainsKey(Path.GetFileNameWithoutExtension(f))));
            foreach (var d in Directory.GetDirectories(IwWorldConfig.ArtDir + "/Textures", "Plant_*")) files.AddRange(Directory.GetFiles(d, "*.png").Select(p => p.Replace('\\', '/')));
            AssetDatabase.StartAssetEditing();
            try { foreach (var f in files) { AssetDatabase.ImportAsset(f, ImportAssetOptions.ForceUpdate); n++; } }
            finally { AssetDatabase.StopAssetEditing(); }
            foreach (var f in files) if (AssetDatabase.LoadMainAssetAtPath(f) == null) bad.Add(f);
            float mb = files.Where(f => f.EndsWith(".png", StringComparison.Ordinal)).Select(AssetDatabase.LoadAssetAtPath<Texture2D>).Where(t => t != null).Sum(t => UnityEngine.Profiling.Profiler.GetRuntimeMemorySizeLong(t) / 1048576f);
            var res = new Result(); Check(res, "plant files imported", bad.Count == 0 && n > 0, n + " files, pictures " + F(mb) + " MB" + (bad.Count > 0 ? ", not imported: " + string.Join(", ", bad.Take(8).ToArray()) : ""));
            return res.fails == 0;
        }

        /// <summary>Materials of the registry and the kit prefabs of the plants (Tree_*, Plant_*), without a scene. The town scenes show the new prefabs as soon as they are opened. Batch: exits 0 / 1.</summary>
        public static void PlantPrefabsBatch() { RunBatch(() => { AssetDatabase.Refresh(); var res = new Result(); if (!IwMaterialBuilder.Build()) res.fails++; BuildPlantPrefabs(res); return res.fails == 0; }); }

        /// <summary>The kit prefabs of the plants, as BuildKitPrefabs makes them, and what the scene builder has to know about them.</summary>
        static Dictionary<string, KitInfo> BuildPlantPrefabs(Result res)
        {
            registry = IwMaterialBuilder.LoadRegistry(); matCache = new Dictionary<string, Material>(); IwEditorUtil.EnsureFolder(IwWorldConfig.KitPrefabDir);
            var info = new Dictionary<string, KitInfo>(StringComparer.Ordinal); int levels = 0, instanced = 0;
            foreach (var f in Fbxs(IwWorldConfig.KitArtDir).Where(p => IsPlantPiece(Path.GetFileNameWithoutExtension(p))))
            {
                string kit = Path.GetFileNameWithoutExtension(f); var model = AssetDatabase.LoadAssetAtPath<GameObject>(f); if (model == null) { Warn(res, "kit " + f + " did not import"); continue; }
                var root = new GameObject(kit); var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, Wrapper("Model", root.transform));
                AssignMaterials(res, inst); SetStatic(root, false, 1f); SetKitLods(inst); var b = LocalBounds(root); SetKitLayer(root);
                if (PlantPrefab(root)) { levels++; if ((GameObjectUtility.GetStaticEditorFlags(root.GetComponentInChildren<MeshRenderer>(true).gameObject) & StaticEditorFlags.BatchingStatic) == 0) instanced++; }
                var prefab = PrefabUtility.SaveAsPrefabAsset(root, KitPrefabPath(kit)); UnityEngine.Object.DestroyImmediate(root);
                if (prefab == null) { Warn(res, "kit prefab not saved: " + KitPrefabPath(kit)); continue; }
                info[kit] = new KitInfo { name = kit, prefab = prefab, bounds = b };
            }
            AssetDatabase.SaveAssets();
            Check(res, "materials of the plants", res.missingMaterials.Count == 0, res.missingMaterials.Count == 0 ? "all in the registry" : "not in the registry: " + string.Join(", ", res.missingMaterials.OrderBy(x => x).ToArray()));
            Debug.Log("FTF-BUILD plant prefabs: " + info.Count + ", " + levels + " with levels of the update, " + instanced + " of them instanced");
            return info;
        }
    }
}
