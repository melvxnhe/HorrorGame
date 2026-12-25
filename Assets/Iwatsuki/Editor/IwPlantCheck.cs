// IwPlantCheck.cs  -  checks of the plants (asset quality update, plants): the files of the generators, the pictures, materials and prefabs, and what stands in the scenes.
//   Iwatsuki.EditorTools.IwWorldBuilder.PlantCheckBatch [-iwScene Evening|Night|Day (default: all that exist)] [-iwAssetsOnly]      exits 0 / 1, one FTF-CHECK line per check
//   Iwatsuki.EditorTools.IwWorldBuilder.PlantFormatBatch      puts three plant meshes through a build (an asset bundle in Temp) and compares their corners before and after; exits 0 / 1
// IwWorldValidate can call IwWorldBuilder.PlantSceneProblems on the open scene. Not named IwWorldBuilder.*: it adds nothing to a scene, the world stamp (FR-134) stays as it is.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        const string DepthNormalsShader = "Hidden/IW/DepthNormals";                                   // IwDepthNormals.shader, set in ProjectSettings/GraphicsSettings.asset

        public static void PlantCheckBatch() { RunBatch(PlantCheck); }

        static bool PlantCheck()
        {
            var res = new Result(); string want = CmdArg("-iwScene");
            string n; var bad = PlantAssetProblems(out n); Lines(res, "plants, files and prefabs", bad, n);
            if (CmdFlag("-iwAssetsOnly")) return res.fails == 0;
            foreach (var ts in IwWorldConfig.All)
            {
                string path = IwWorldConfig.ScenePath(ts); if (want != null && !string.Equals(want, ts.name, StringComparison.OrdinalIgnoreCase)) continue;
                if (!File.Exists(path)) { if (want != null) Check(res, ts.name + " scene exists", false, path); continue; }
                EditorSceneManager.OpenScene(path, OpenSceneMode.Single); bad = PlantSceneProblems(out n); Lines(res, ts.name + " plants", bad, n);
            }
            return res.fails == 0;
        }

        static void Lines(Result res, string name, List<string> bad, string counted)
        {
            Check(res, name, bad.Count == 0, counted + (bad.Count > 0 ? "; " + bad.Count + " wrong" : ""));
            foreach (var b in bad.Take(40)) Debug.LogWarning("FTF-CHECK " + name + ": " + b);
        }

        /// <summary>Files, pictures, materials and prefabs of the plants with levels.</summary>
        public static List<string> PlantAssetProblems(out string counted)
        {
            var bad = new List<string>(); var specs = PlantSpecs(); var mats = new HashSet<Material>(); int pieces = 0, instanced = 0;
            foreach (var name in new[] { FoliageShader, DepthNormalsShader })
            {
                var shader = Shader.Find(name); if (shader == null) { bad.Add("shader " + name + " not found"); continue; }
                foreach (var m in ShaderUtil.GetShaderMessages(shader)) if (m.severity == UnityEditor.Rendering.ShaderCompilerMessageSeverity.Error) bad.Add(name + " line " + m.line + ": " + m.message); else Debug.Log("FTF-CHECK " + name + " warning, line " + m.line + ": " + m.message);
                if (ShaderUtil.ShaderHasError(shader) || !shader.isSupported) bad.Add(name + " does not compile or is not supported here");
            }
            var normals = GraphicsSettings.GetShaderMode(BuiltinShaderType.DepthNormals) == BuiltinShaderMode.UseCustom ? GraphicsSettings.GetCustomShader(BuiltinShaderType.DepthNormals) : null;
            if (normals == null || normals.name != DepthNormalsShader) bad.Add("Project Settings > Graphics > Depth Normals is not " + DepthNormalsShader + ": the contact shadows of the plants stand still and follow the bent normals");
            foreach (var s in specs.Values)
            {
                if (s.metres.Length == 0) { bad.Add(s.name + ": lod_metres is empty"); continue; }
                for (int i = 0; i < s.metres.Length; i++)
                    if (s.metres[i] <= 0f ? i < s.metres.Length - 1 : i > 0 && s.metres[i] <= s.metres[i - 1]) { bad.Add(s.name + ": lod_metres " + string.Join(", ", s.metres.Select(F).ToArray()) + " do not rise"); break; }
                if (!string.IsNullOrEmpty(s.collider) && s.collider != "trunk" && s.collider != "box") bad.Add(s.name + ": collider \"" + s.collider + "\" (trunk or box)");
                if (s.chunk) continue;
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(KitPrefabPath(s.name)); if (prefab == null) { bad.Add(s.name + ": no kit prefab (PlantPrefabsBatch)"); continue; }
                pieces++; var what = PieceProblem(prefab, s, mats, ref instanced); if (what != null) bad.Add(s.name + ": " + what);
            }
            float mb = 0f; foreach (var m in PlantMeshes()) mb += IwPlantMesh.Bytes(m) / 1048576f;
            foreach (var m in mats) { var what = LeafProblem(m); if (what != null) bad.Add("material " + m.name + ": " + what); }
            int pictures = 0;
            foreach (var d in Directory.Exists(IwWorldConfig.ArtDir + "/Textures") ? Directory.GetDirectories(IwWorldConfig.ArtDir + "/Textures", "Plant_*") : new string[0])
                foreach (var f in Directory.GetFiles(d, "*.png").Select(p => p.Replace('\\', '/')))
                {
                    pictures++; var ti = AssetImporter.GetAtPath(f) as TextureImporter; if (ti == null) { bad.Add(f + ": not imported"); continue; }
                    bool color = f.EndsWith("_Color.png", StringComparison.Ordinal), surf = f.EndsWith("_Surf.png", StringComparison.Ordinal);
                    if (ti.textureCompression != TextureImporterCompression.CompressedHQ || ti.filterMode != FilterMode.Trilinear || ti.alphaIsTransparency || color && !ti.mipMapsPreserveCoverage || surf && ti.sRGBTexture)
                        bad.Add(f + ": imported before the rule for Plant_* (PlantImportBatch)");
                }
            counted = specs.Count + " entries with levels, " + pieces + " prefabs (" + instanced + " instanced), " + mats.Count + " materials, " + pictures + " pictures, all meshes with levels " + F(mb) + " MB in a player"; return bad;
        }

        static string PieceProblem(GameObject prefab, PlantSpec s, HashSet<Material> mats, ref int instanced)
        {
            var all = prefab.GetComponentsInChildren<MeshRenderer>(true); var g = prefab.GetComponentInChildren<LODGroup>(true); if (g == null) return "no LODGroup";
            var l = g.GetLODs(); if (l.Length != s.metres.Length) return l.Length + " levels, " + s.metres.Length + " numbers in lod_metres";
            if (l.SelectMany(x => x.renderers).Count(r => r != null) != all.Length) return "a mesh belongs to no level or to two";
            int tris = int.MaxValue; float last = 1f, high = 0f; var seen = new HashSet<Mesh>(); bool batched = false, single = false; var anchor = all[0].probeAnchor;
            for (int i = 0; i < l.Length; i++)
            {
                float h = l[i].screenRelativeTransitionHeight; if (h >= last) return "switch heights do not fall: level " + i;
                bool open = i == l.Length - 1 && s.metres[i] <= 0f; if (open != h <= 0f) return open ? "ends although it has no end" : "level " + i + " never ends";
                if (!open) { float want = Mathf.Min(HeightAt(g, Mathf.Max(s.metres[i], 0.5f)), last * 0.98f); if (Mathf.Abs(h - want) > 0.002f + 0.02f * want) return "level " + i + " ends at the height " + F(h) + " of the picture, " + F(s.metres[i]) + " m would be " + F(want); }
                last = h;
                if (l[i].renderers.Length == 0) return "level " + i + " is empty";
                int n = Triangles(l[i].renderers); if (n == 0) return "level " + i + " has no triangles"; if (n >= tris) return "level " + i + " is not simpler than the one before (" + n + " triangles)"; tris = n;
                var box = l[i].renderers[0].bounds; foreach (var r in l[i].renderers) box.Encapsulate(r.bounds); if (i == 0) high = box.size.y;
                foreach (var r in l[i].renderers)
                {
                    if (LodOf(r.name) != i) return r.name + " in level " + i;
                    var what = MeshProblem(r) ?? CornerProblem(r, seen); if (what != null) return what; foreach (var m in r.sharedMaterials) mats.Add(m);
                    if (r.shadowCastingMode != (LevelCasts(i, high) ? ShadowCastingMode.On : ShadowCastingMode.Off)) return r.name + " casts " + r.shadowCastingMode;
                    var f = GameObjectUtility.GetStaticEditorFlags(r.gameObject); if ((f & StaticEditorFlags.ContributeGI) != 0 != (i == 0)) return r.name + (i == 0 ? " is not in the light bake" : " is in the light bake beside level 0");
                    if ((f & StaticEditorFlags.BatchingStatic) != 0) batched = true; else { single = true; var dull = r.sharedMaterials.FirstOrDefault(m => !m.enableInstancing); if (dull != null) return "neither batched nor instanced: " + dull.name; }
                    if (r.probeAnchor == null || r.probeAnchor != anchor) return r.name + " takes its light elsewhere than level 0";
                }
            }
            if (batched && single) return "some levels are batched, others instanced"; if (single) instanced++;
            return all.Any(r => r.gameObject.layer != 0) ? "on a layer of IwDrawDistance beside its LODGroup" : null;
        }

        static string MeshProblem(Renderer r)
        {
            var f = r.GetComponent<MeshFilter>(); var m = f != null ? f.sharedMesh : null; if (m == null) return r.name + " has no mesh";
            if (r.sharedMaterials.Length == 0 || r.sharedMaterials.Any(x => x == null)) return r.name + " has an empty material slot";
            if (r.sharedMaterials.Any(x => !AssetDatabase.GetAssetPath(x).StartsWith("Assets/Iwatsuki/", StringComparison.Ordinal) || !AssetDatabase.GetAssetPath(x).EndsWith(".mat", StringComparison.Ordinal))) return r.name + " still has a placeholder material of the FBX";
            if (r.sharedMaterials.Any(Leafy) && !m.HasVertexAttribute(VertexAttribute.Color)) return r.name + " has no vertex colours: it would sway from the root and have no shade inside (white is a safe default only for stiff things)";
            return m.HasVertexAttribute(VertexAttribute.Normal) && m.HasVertexAttribute(VertexAttribute.TexCoord0) ? null : r.name + " has no normals or picture coordinates";
        }
        /// <summary>The corners of a mesh of kit pieces and cells; each mesh once.</summary>
        static string CornerProblem(Renderer r, HashSet<Mesh> seen) { var m = r.GetComponent<MeshFilter>().sharedMesh; if (!seen.Add(m)) return null; var what = IwPlantMesh.Problem(m, r.sharedMaterials); return what != null ? r.name + " " + what : null; }

        /// <summary>All meshes with levels: kit pieces with an entry, cells of the chunks.</summary>
        static List<Mesh> PlantMeshes()
        {
            var l = new List<Mesh>(); var specs = PlantSpecs();
            foreach (var f in Fbxs(IwWorldConfig.KitArtDir).Concat(Fbxs(IwWorldConfig.WorldArtDir)))
            {
                string n = Path.GetFileNameWithoutExtension(f); PlantSpec s; bool piece = IsPlantPiece(n) && specs.TryGetValue(n, out s) && !s.chunk; if (!piece && !IsPlantChunk(n)) continue;
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(f); if (model != null) l.AddRange(model.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh != null && (piece || IsPlantLevel(m.name))).Select(m => m.sharedMesh));
            }
            return l.Distinct().ToList();
        }

        /// <summary>Does a build leave the corners as they are? The player rounds plain floats of the picture coordinates to 16 bits (vertex compression), and nothing written says what it does with
        /// other formats. An asset bundle takes the same way as a player, in seconds. Batch: exits 0 / 1.</summary>
        public static void PlantFormatBatch() { RunBatch(PlantFormat); }
        static bool PlantFormat()
        {
            var res = new Result(); const string dir = "Assets/IwPlantFormatTest", to = "Temp/IwPlantFormat"; var all = PlantMeshes(); var small = all.Where(IwPlantMesh.Is).ToList();
            var pick = new[] { small.FirstOrDefault(m => m.GetVertexAttributeFormat(VertexAttribute.TexCoord0) == VertexAttributeFormat.SNorm16), small.FirstOrDefault(m => m.GetVertexAttributeFormat(VertexAttribute.TexCoord0) == VertexAttributeFormat.Float16), small.FirstOrDefault(m => m.HasVertexAttribute(VertexAttribute.Tangent)) }.Where(m => m != null).Distinct().ToList();
            Check(res, "plant meshes with small corners", small.Count == all.Count && pick.Count > 0, small.Count + " of " + all.Count); if (pick.Count == 0) return false;
            try
            {
                Directory.CreateDirectory(dir); Directory.CreateDirectory(to); AssetDatabase.Refresh(); var names = new List<string>();
                for (int i = 0; i < pick.Count; i++)
                {
                    var c = UnityEngine.Object.Instantiate(pick[i]); c.name = "m" + i; names.Add(dir + "/m" + i + ".asset"); AssetDatabase.CreateAsset(c, names[i]);
                    var o = new SerializedObject(c); o.FindProperty("m_IsReadable").boolValue = false; o.ApplyModifiedPropertiesWithoutUndo();
                }
                AssetDatabase.SaveAssets();
                var made = BuildPipeline.BuildAssetBundles(to, new[] { new AssetBundleBuild { assetBundleName = "plants", assetNames = names.ToArray() } }, BuildAssetBundleOptions.UncompressedAssetBundle | BuildAssetBundleOptions.ForceRebuildAssetBundle, BuildTarget.StandaloneLinux64);
                var b = made != null ? AssetBundle.LoadFromFile(to + "/plants") : null; if (b == null) { Check(res, "plant meshes through a build", false, "no asset bundle"); return false; }
                for (int i = 0; i < pick.Count; i++)
                {
                    var m = b.LoadAsset<Mesh>(names[i]); var was = pick[i].GetVertexAttributes(); var now = m != null ? m.GetVertexAttributes() : new VertexAttributeDescriptor[0];
                    bool ok = m != null && now.SequenceEqual(was) && m.vertexCount == pick[i].vertexCount && m.indexFormat == pick[i].indexFormat && m.GetVertexBufferStride(0) == pick[i].GetVertexBufferStride(0);
                    Check(res, "corners of " + pick[i].name + " after a build", ok, ok ? pick[i].GetVertexBufferStride(0) + " bytes each, the same" : "before " + string.Join(" ", was.Select(a => a.attribute + ":" + a.format + "x" + a.dimension).ToArray()) + ", after " + string.Join(" ", now.Select(a => a.attribute + ":" + a.format + "x" + a.dimension).ToArray()));
                }
                b.Unload(true);
            }
            finally { AssetDatabase.DeleteAsset(dir); if (Directory.Exists(to)) Directory.Delete(to, true); }
            return res.fails == 0;
        }

        /// <summary>A leaf material whose relief or gloss is switched on needs the picture for it; the default (grey) would make every leaf half glossy.</summary>
        static string LeafProblem(Material m)
        {
            if (!Leafy(m)) return null; if (m.mainTexture == null) return "no picture";
            if (m.GetTexture("_SurfTex") == null && (m.GetFloat("_Bump") > 0f || m.GetFloat("_Gloss") > 0f)) return "_Bump or _Gloss without a _Surf picture";
            if (m.GetTexture("_SurfTex") != null && m.GetTexture("_SurfTex").width != m.mainTexture.width) Debug.Log("FTF-CHECK plants: " + m.name + " has a _Surf picture of another size than its colours (allowed)");
            float c = m.GetFloat("_Cutoff"); return Mathf.Abs(c - 0.5f) > 0.11f ? "cutoff " + F(c) + ": the mips keep the coverage at 0.5" : null;
        }

        /// <summary>The plants of the open scene.</summary>
        public static List<string> PlantSceneProblems(out string counted)
        {
            var bad = new List<string>(); counted = "no World"; var go = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName); if (go == null) { bad.Add("no World"); return bad; }
            var world = go.transform; chunksRoot = world.Find("Chunks"); Physics.SyncTransforms(); var specs = PlantSpecs();
            // pieces: what the files name stands there, at its place, on the ground
            var root = world.Find(PlantsRootName); int placed = 0;
            foreach (var f in PlantPlaceFiles())
            {
                List<PlantPlace> places; string family = Path.GetFileNameWithoutExtension(f); try { places = ReadPlaces(File.ReadAllText(f), family); } catch (Exception e) { bad.Add(f + ": " + e.Message); continue; }
                var group = root != null ? root.Find(family) : null; if (group == null) { if (places.Count > 0) bad.Add(places.Count + " plants of " + family + " are not in the scene (world build)"); continue; }
                var number = new Dictionary<string, int>();
                foreach (var p in places)
                {
                    int n; number.TryGetValue(p.piece, out n); number[p.piece] = n + 1; string id = p.piece + "_" + n.ToString("000"); var t = group.Find(id); if (t == null) { bad.Add(family + "/" + id + " is missing"); continue; }
                    placed++; if (new Vector2(t.position.x - p.pos.x, t.position.z - p.pos.z).magnitude > 0.01f) { bad.Add(family + "/" + id + " stands elsewhere than its file says"); continue; }
                    int st; float y = p.onGround ? PlantGround(p.pos.x, p.pos.z, out st) : p.pos.y; if (Mathf.Abs(t.position.y - y) > 0.03f) bad.Add(family + "/" + id + " stands " + F(t.position.y - y) + " m over the ground");
                    PlantSpec s; string want = specs.TryGetValue(p.piece, out s) ? s.collider ?? "" : ""; if (t.GetComponent<Collider>() != null != (want.Length > 0)) bad.Add(family + "/" + id + (want.Length > 0 ? " has no collider" : " has a collider nobody asked for"));
                }
            }
            var other = VariantsNotShown(world); if (other.Count > 0) bad.Add(other.Count + " plants of the layout show another piece than variants.json gives them (world build): " + string.Join(", ", other.Take(6).ToArray()));
            string light; int dull = PlantLights(world, false, out light); if (dull > 0) bad.Add(dull + " plants do not take the light the probes of this scene ask for (PatchPerfBatch)");
            // cells of the chunks
            int cells = 0; float slack = 0f; var seen = new HashSet<Mesh>();
            foreach (Transform chunk in chunksRoot != null ? chunksRoot.Cast<Transform>() : new Transform[0])
            {
                var levels = chunk.GetComponentsInChildren<MeshRenderer>(true).Where(r => IsPlantLevel(r.name)).ToArray(); PlantSpec s;
                if (levels.Length == 0) { if (specs.TryGetValue(chunk.name, out s) && s.chunk) bad.Add(chunk.name + " has lod_metres but no meshes _near, _mid, _away"); continue; }
                foreach (var r in levels)
                {
                    string what = MeshProblem(r) ?? CornerProblem(r, seen) ?? PlantLightProblem(r); if (what != null) { bad.Add(what); continue; }
                    if ((GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.BatchingStatic) != 0) bad.Add(r.name + " goes into a static batch (PatchPerfBatch)");
                    if (r.GetComponent<Collider>() != null) { bad.Add(r.name + " has a collider: the name of the chunk or the mesh needs one of the words " + string.Join(", ", IwWorldConfig.NoColliderTokens)); continue; }
                    if (WantsFar(r.name)) bad.Add(r.name + ": IwWorldBuilder.Far.cs would want a far version of it as well (WantsFar needs \"&& !IsPlantLevel(renderer)\")");
                    foreach (var m in r.sharedMaterials) { what = LeafProblem(m); if (what != null && !bad.Contains(m.name + ": " + what)) bad.Add(m.name + ": " + what); }
                    if (PlantLevel(r.name) != 0) { if (NearLevel(r) == null) bad.Add(r.name + " without a near mesh"); continue; }
                    cells++; var g = r.GetComponent<LODGroup>(); if (g == null || g.lodCount != CellLevels(r)) { bad.Add(r.name + " has " + (g == null ? "no LODGroup" : g.lodCount + " levels in its group, " + CellLevels(r) + " meshes") + " (PatchPerfBatch)"); continue; }
                    var l = g.GetLODs(); for (int i = 1; i < l.Length; i++) if (l[i].screenRelativeTransitionHeight >= l[i - 1].screenRelativeTransitionHeight || Triangles(l[i].renderers) > Triangles(l[i - 1].renderers)) { bad.Add(r.name + ": level " + i + " is not further or has more triangles"); break; }      // a small cell may be the same twice
                    slack = Mathf.Max(slack, CellEdge(r.bounds));
                }
            }
            var groups = PlantGroups(world); int soft = groups.Count(g => g.fadeMode != LODFadeMode.None); if (soft > 0) bad.Add(soft + " groups fade in the scene file: pictures would show the level of the view before (IwPlantBuildStep does it in the player)");
            var twin = world.GetComponentsInChildren<MeshRenderer>(true).Count(r => r.name.EndsWith(IwPlantBuildStep.Suffix, StringComparison.Ordinal)); if (twin > 0) bad.Add(twin + " casters of the player build are saved in the scene");
            counted = groups.Count + " plants with levels, " + placed + " from the places files, " + cells + " cells" + (cells > 0 ? " (largest: near mesh " + F(slack) + " m further than its metres)" : ""); return bad;
        }

        /// <summary>The plants of World/Vegetation whose prefab is not the piece of variants.json.</summary>
        static List<string> VariantsNotShown(Transform world)
        {
            var l = new List<string>(); string path = PlantPlacesDir + "/" + VariantsName; var veg = world.Find("Vegetation"); if (veg == null || !File.Exists(path)) return l;
            Dictionary<string, PlantVariant> map; try { map = ReadVariants(File.ReadAllText(path), new Dictionary<string, List<string>>()); } catch (Exception e) { l.Add(e.Message); return l; }
            foreach (Transform t in veg)
            {
                PlantVariant w; if (!map.TryGetValue(t.name, out w)) continue; var source = PrefabUtility.GetCorrespondingObjectFromSource(t.gameObject);
                if (source != null && source.name != w.piece) l.Add(t.name + " " + source.name + " for " + w.piece);
            }
            return l;
        }

        /// <summary>Memory of the plants in the open scene in a player, with the chunks: if every copy were batched, and as it is.</summary>
        public static string PlantMemory(Transform world)
        {
            double all = 0, now = 0; var once = new HashSet<Mesh>();
            foreach (var n in new[] { "Vegetation", PlantsRootName, "Chunks" })
            {
                var t = world.Find(n); if (t == null) continue;
                foreach (var f in t.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (f.sharedMesh == null || n == "Chunks" && !IsPlantLevel(f.name) && !PlantChunks.Any(c => f.name.StartsWith(c, StringComparison.Ordinal))) continue; double mb = IwPlantMesh.Bytes(f.sharedMesh) / 1048576.0; all += mb;
                    if ((GameObjectUtility.GetStaticEditorFlags(f.gameObject) & StaticEditorFlags.BatchingStatic) != 0 || once.Add(f.sharedMesh)) now += mb;
                }
            }
            return all.ToString("F0") + " MB if every copy were batched, " + now.ToString("F0") + " MB as it is";
        }
    }
}
