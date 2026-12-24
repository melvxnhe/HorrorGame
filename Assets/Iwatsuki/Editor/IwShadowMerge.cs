// IwShadowMerge.cs  -  the sun shadow of the town in fewer draws (graphics loop r2, LO; DECISIONS FR-274). A house is two renderers with up to
// thirty material slots, and the sun draws every slot again in each of its four shadow cascades, although a shadow has no colour. In a player
// build each house (and each wall, road and pole mesh, and each static street prop) gets one caster for all its opaque parts: the same triangles
// and normals, shadows only; parts with holes or glass get a second one with their own materials. The renderers of the picture then cast none.
// It happens while the player is built (static batching comes after), never in a scene file: a renderer without shadow casting would be left out
// of the shadows of the next light bake. IwWorldCapture -iwShadowMerge does the same in the open scene, to compare pictures.
// The three town scenes have the same houses (FR-420): GameBuild calls Prepare first, which writes every different caster once into SharedPath (made
// for each build, not in git), and the scenes of the player point at those meshes instead of holding 43 MB each.
// An incremental build keeps a scene that Unity finds unchanged, with the casters of the build before (FR-421): Prepare also takes a print of what the
// merge leaves in each scene, and GameBuild builds without the cache when the last player got something else (Changed, Built) - or when SharedPath
// was written anew since (Ids): the same meshes then have other ids, and a kept scene would look for the old ones and have no shadows (R4_build).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    [BuildCallbackVersion(4)]                                                                    // counts only for a player that GameBuild did not make: there the prints see every change
    public sealed class IwShadowMerge : IProcessSceneWithReport
    {
        public const string Suffix = "_shadow", SharedPath = IwWorldConfig.GeneratedDir + "/Casters/ShadowCasters.asset";
        public int callbackOrder { get { return 0; } }

        /// <summary>report is null when the Editor enters play mode: the scene stays as it is there.</summary>
        public void OnProcessScene(Scene scene, BuildReport report)
        {
            if (report == null || Merge(scene, Shared()) == 0) return;
            Directory.CreateDirectory(Open); File.WriteAllText(Open + "/" + scene.name + ".txt", Print(scene));
            IwMeshTrim.Trim(scene);
        }

        // ------------------------------------------------------------------ one set of casters for all town scenes

        /// <summary>Makes the casters of the town scenes, writes each different mesh once into SharedPath and returns the print of every scene. The scenes are not saved.</summary>
        public static Dictionary<string, string> Prepare()
        {
            var prints = new Dictionary<string, string>(); var meshes = new Dictionary<string, Mesh>();
            foreach (var path in IwWorldConfig.All.Select(IwWorldConfig.ScenePath).Where(File.Exists))
            {
                var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                if (Merge(scene, meshes, true) > 0) prints[scene.name] = Print(scene);
            }
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);           // the merged scene must not be saved by anybody
            int kept = Store(meshes);
            Debug.Log("FTF-BUILD shadow casters: " + meshes.Count + " meshes for " + prints.Count + " town scenes, " + kept + " of them there already");
            return prints;
        }

        internal static string SharedFile = SharedPath;                                           // another one in the test

        /// <summary>Brings the file up to the given meshes and returns how many of them were there already; the ones that are not needed are destroyed.</summary>
        internal static int Store(Dictionary<string, Mesh> meshes)
        {
            var had = Shared(); int kept = had.Keys.Count(meshes.ContainsKey);
            if (kept != had.Count || kept != meshes.Count)
            {
                var set = AssetDatabase.LoadAssetAtPath<IwShadowCasterSet>(SharedFile);
                if (set == null) { Directory.CreateDirectory(Path.GetDirectoryName(SharedFile)); set = ScriptableObject.CreateInstance<IwShadowCasterSet>(); AssetDatabase.CreateAsset(set, SharedFile); }
                foreach (var m in had) if (!meshes.ContainsKey(m.Key)) UnityEngine.Object.DestroyImmediate(m.Value, true);
                foreach (var m in meshes)
                {
                    if (had.ContainsKey(m.Key)) continue;
                    m.Value.hideFlags = HideFlags.None; AssetDatabase.AddObjectToAsset(m.Value, set);
                    if (m.Value.HasVertexAttribute(VertexAttribute.TexCoord0)) continue;           // stays readable: the build would round the picture coordinates of the others to 16 bits, and holes would move
                    var o = new SerializedObject(m.Value); o.FindProperty("m_IsReadable").boolValue = false; o.ApplyModifiedPropertiesWithoutUndo();
                }
                EditorUtility.SetDirty(set); AssetDatabase.SaveAssetIfDirty(set);
            }
            foreach (var m in meshes) if (had.ContainsKey(m.Key)) UnityEngine.Object.DestroyImmediate(m.Value);
            return kept;
        }

        /// <summary>The meshes in SharedFile by their key, the last word of the name.</summary>
        public static Dictionary<string, Mesh> Shared()
        {
            return File.Exists(SharedFile) ? AssetDatabase.LoadAllAssetsAtPath(SharedFile).OfType<Mesh>().ToDictionary(m => m.name.Substring(m.name.LastIndexOf(' ') + 1)) : new Dictionary<string, Mesh>();
        }

        // ------------------------------------------------------------------ never the casters of an older build

        internal static string Records = "Library/IwShadowCasters";
        internal static string Open { get { return Records + "/open"; } }                        // there while a player is built; after a build that was killed it still is

        const string IdFile = "ShadowCasters.id";

        /// <summary>What the scenes of a player point at: the ids of the meshes in SharedFile, in one number. Other ones when the file was made again, also with the same meshes.</summary>
        internal static string Ids()
        {
            var h = new Hash128(); var l = new List<string>(); string guid; long id;
            foreach (var m in Shared().Values) l.Add(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m, out guid, out id) ? guid + " " + id : "none");
            l.Sort(StringComparer.Ordinal); foreach (var s in l) h.Append(s); return l.Count + " meshes " + h;
        }

        /// <summary>Did the last player of this kind ("StandaloneLinux64-dev") get other casters than Prepare found now, or is it unknown? Then its cache must not be used.</summary>
        public static bool Changed(string build, Dictionary<string, string> prints)
        {
            if (Directory.Exists(Open)) Directory.Delete(Records, true);
            Directory.CreateDirectory(Open); string kept = Records + "/" + build + "/";
            if (!File.Exists(kept + IdFile) || File.ReadAllText(kept + IdFile) != Ids()) return true;
            return prints.Any(p => !File.Exists(kept + p.Key + ".txt") || File.ReadAllText(kept + p.Key + ".txt") != p.Value);
        }

        /// <summary>After the build: what its scenes got is the record for the next one. Returns the scenes whose player version is not the prepared one.</summary>
        public static List<string> Built(string build, Dictionary<string, string> prints, bool ok)
        {
            string kept = Records + "/" + build + "/";
            if (!ok) { Directory.Delete(Records, true); return new List<string>(); }
            Directory.CreateDirectory(kept);
            foreach (var f in Directory.GetFiles(Open)) File.Copy(f, kept + Path.GetFileName(f), true);
            Directory.Delete(Open, true); File.WriteAllText(kept + IdFile, Ids());
            return prints.Where(p => !File.Exists(kept + p.Key + ".txt") || File.ReadAllText(kept + p.Key + ".txt") != p.Value).Select(p => p.Key).ToList();
        }

        /// <summary>What the merge left in the scene, in one number: every caster with its mesh, materials, place, LOD and switches, what casts none for it, what IwMeshTrim will take from which mesh, and the code of both.</summary>
        internal static string Print(Scene scene)
        {
            var h = new Hash128(); int n = 0;
            foreach (var code in new[] { "IwShadowMerge", "IwMeshTrim" }) h.Append(File.ReadAllText("Assets/Iwatsuki/Editor/" + code + ".cs"));          // what the two do to a scene and nobody can see in it before static batching
            foreach (var root in scene.GetRootGameObjects())
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (r.shadowCastingMode != ShadowCastingMode.ShadowsOnly || !r.name.EndsWith(Suffix, StringComparison.Ordinal)) continue;
                    var g = r.GetComponentInParent<LODGroup>(true); string mats = ""; n++;
                    foreach (var m in r.sharedMaterials) { string guid; long id; mats += AssetDatabase.TryGetGUIDAndLocalFileIdentifier(m, out guid, out id) ? guid + id : m.shader.name; }
                    h.Append(IwEditorUtil.PathOf(r.transform) + r.transform.localToWorldMatrix.ToString("R") + r.GetComponent<MeshFilter>().sharedMesh.name + mats + r.gameObject.layer + r.enabled + r.receiveShadows + r.lightProbeUsage + r.reflectionProbeUsage +
                             GameObjectUtility.GetStaticEditorFlags(r.gameObject) + (g != null ? Array.FindIndex(g.GetLODs(), l => l.renderers.Contains(r)) : -1));
                    foreach (var o in r.transform.parent.GetComponents<MeshRenderer>()) h.Append(o.shadowCastingMode.ToString());
                }
            var far = new Dictionary<Mesh, bool>();
            foreach (var root in scene.GetRootGameObjects())                                          // what IwMeshTrim takes away hangs on materials too, and how far it moves texture coordinates on their scale
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true)) { var d = IwMeshTrim.Unused(r); string s = IwMeshTrim.Steps(r, far); if (d != IwMeshTrim.Drop.None || s.Length > 0) h.Append(IwEditorUtil.PathOf(r.transform) + d + s); }
            return n + " casters " + h;
        }

        // ------------------------------------------------------------------ the merge

        /// <summary>Returns the number of shadow casters made. Meshes that are in `shared` are taken from there; the others stay in the scene, or go into `shared` with fill.</summary>
        public static int Merge(Scene scene, Dictionary<string, Mesh> shared = null, bool fill = false)
        {
            var world = scene.GetRootGameObjects().FirstOrDefault(g => g.name == IwWorldBuilder.WorldRootName); if (world == null) return 0;
            int made = 0, before = 0, after = 0, left = 0, own = 0; float bytes = 0f; var solid = new Material(Shader.Find("Standard")) { name = "ShadowSolid" };
            var kits = new Dictionary<string, Caster[]>();                                       // the copies of a prop share their casters
            var levels = new Dictionary<Renderer, KeyValuePair<LODGroup, int>>();
            foreach (var g in world.GetComponentsInChildren<LODGroup>()) { var l = g.GetLODs(); for (int i = 0; i < l.Length; i++) foreach (var r in l[i].renderers) if (r != null) levels[r] = new KeyValuePair<LODGroup, int>(g, i); }
            foreach (Transform part in world.transform)
            {
                bool chunks = part.name == "Chunks";
                if (!chunks && part.name != "Kit") continue;
                foreach (var same in part.GetComponentsInChildren<MeshRenderer>().Where(Fits).GroupBy(r => chunks ? House(r.name) : KitKey(r)).ToList())
                {
                    var copies = chunks ? new List<List<MeshRenderer>> { same.ToList() } : same.Select(r => new List<MeshRenderer> { r }).ToList();
                    var model = copies[0]; int slots = model.Sum(r => r.sharedMaterials.Length);
                    if (slots < 2 || model.Count > 1 && model.Any(r => levels.ContainsKey(r))) continue;
                    var casters = new[] { false, true }.Select(holes => Build(model, holes, solid)).Where(c => c != null).ToArray();
                    int slots2 = casters.Sum(c => c.materials.Length); float size = casters.Sum(c => c.Bytes);
                    if ((slots - slots2) * copies.Count < SlotsPerMegabyte * size / 1e6f || slots2 >= slots)      // nothing to win, or too little for its memory
                    {
                        left += slots * copies.Count; foreach (var c in casters) UnityEngine.Object.DestroyImmediate(c.mesh); continue;
                    }
                    bytes += size;
                    foreach (var c in casters)
                    {
                        Mesh there; if (shared != null && shared.TryGetValue(c.key, out there)) { UnityEngine.Object.DestroyImmediate(c.mesh); c.mesh = there; continue; }
                        if (fill) { c.mesh.hideFlags = HideFlags.DontSave; shared[c.key] = c.mesh; } else own++;       // DontSave: opening the next scene destroys other meshes
                    }
                    foreach (var list in copies)
                    {
                        foreach (var c in casters) Add(list[0], c, levels);
                        foreach (var r in list) r.shadowCastingMode = ShadowCastingMode.Off;
                        made += casters.Length; before += slots; after += slots2;
                    }
                }
            }
            if (made > 0) Debug.Log("FTF-BUILD shadow merge " + scene.name + ": " + made + " casters, " + before + " -> " + after + " material slots (" + left + " left as they are), meshes " + (bytes / 1e6f).ToString("0.0") + " MB, " + own + " of them in the scene itself");
            if (own > 0 && shared != null) Debug.LogWarning("FTF-BUILD WARN " + scene.name + " holds " + own + " shadow casters of its own: build the player with GameBuild, which shares them");
            return made;
        }

        /// <summary>A caster mesh costs memory in each scene: it has to save this many draws (of one shadow cascade) per megabyte. Houses save 35 to 100, props up to
        /// thousands; long road, wire and ground meshes with five materials under 30.</summary>
        const float SlotsPerMegabyte = 33f;

        sealed class Caster
        {
            public Mesh mesh; public Material[] materials; public bool holes; public string key;
            public float Bytes { get { return mesh.vertexCount * (holes ? 24f : 16f) + Enumerable.Range(0, mesh.subMeshCount).Sum(s => (float)mesh.GetIndexCount(s)) * (mesh.indexFormat == IndexFormat.UInt16 ? 2f : 4f); } }
        }

        static void Add(MeshRenderer of, Caster c, Dictionary<Renderer, KeyValuePair<LODGroup, int>> levels)
        {
            var go = new GameObject(of.name + Suffix) { layer = of.gameObject.layer }; go.transform.SetParent(of.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = c.mesh;
            var o = go.AddComponent<MeshRenderer>(); o.sharedMaterials = c.materials; o.shadowCastingMode = ShadowCastingMode.ShadowsOnly; o.receiveShadows = false;
            o.lightProbeUsage = LightProbeUsage.Off; o.reflectionProbeUsage = ReflectionProbeUsage.Off;   // not BatchingStatic: that writes one more mesh per copy of a prop
            KeyValuePair<LODGroup, int> at; if (!levels.TryGetValue(of, out at)) return;
            var l = at.Key.GetLODs(); l[at.Value].renderers = l[at.Value].renderers.Concat(new Renderer[] { o }).ToArray(); at.Key.SetLODs(l);
        }

        /// <summary>Copies of one prop: the same mesh and the same materials with holes.</summary>
        static string KitKey(MeshRenderer r) { return r.GetComponent<MeshFilter>().sharedMesh.GetInstanceID() + ":" + string.Join(",", r.sharedMaterials.Select(m => IwWorldBuilder.IsOpaque(m) ? "-" : m.GetInstanceID().ToString())); }

        /// <summary>Flat shadows and light on the ground: shaders without a shadow pass (Fallback Off). Material.FindPass cannot tell: it does not see the shadow pass that
        /// our wall and road shaders take from their fallback.</summary>
        static readonly string[] NoShadow = { "Iwatsuki/Hidden", "Iwatsuki/ContactShadow", "Iwatsuki/LightPool", "Iwatsuki/Road Glow", "Iwatsuki/WallMark" };

        /// <summary>A static caster without leaves (they sway, IwFoliage).</summary>
        static bool Fits(MeshRenderer r)
        {
            return r.enabled && r.shadowCastingMode == ShadowCastingMode.On && GameObjectUtility.AreStaticEditorFlagsSet(r.gameObject, StaticEditorFlags.BatchingStatic) && r.GetComponent<MeshFilter>() != null && r.GetComponent<MeshFilter>().sharedMesh != null &&
                   r.sharedMaterials.All(m => m != null && !m.shader.name.Contains("Foliage"));
        }

        /// <summary>"b_origin_01_detail" belongs to "b_origin_01".</summary>
        static string House(string name) { return name.EndsWith("_detail", StringComparison.Ordinal) ? name.Substring(0, name.Length - 7) : name; }

        [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
        struct Corner { public Vector3 p; public sbyte x, y, z, w; }
        static sbyte Byte(float f) { return (sbyte)Mathf.RoundToInt(Mathf.Clamp(f, -1f, 1f) * 127f); }

        /// <summary>holes = false: every opaque triangle in one submesh, positions and normals only. holes = true: the parts with holes or glass, a submesh per material,
        /// with their picture coordinates. In the space of the first renderer; null without such a part.</summary>
        static Caster Build(List<MeshRenderer> list, bool holes, Material solid)
        {
            var v = new List<Vector3>(); var n = new List<Vector3>(); var uv = new List<Vector2>();
            var parts = new Dictionary<Material, List<int>>(); var order = new List<Material>();
            foreach (var r in list)
            {
                var m = r.GetComponent<MeshFilter>().sharedMesh; var ms = r.sharedMaterials; var to = list[0].transform.worldToLocalMatrix * r.transform.localToWorldMatrix;
                var p = m.vertices; var q = m.normals; var t = m.uv; var map = new Dictionary<KeyValuePair<Vector3, Vector3>, int>(); var own = new Dictionary<int, int>();
                for (int s = 0; s < m.subMeshCount && s < ms.Length; s++)
                {
                    if (NoShadow.Contains(ms[s].shader.name) || IwWorldBuilder.IsOpaque(ms[s]) == holes) continue;
                    var key = holes ? ms[s] : solid; List<int> l; if (!parts.TryGetValue(key, out l)) { parts[key] = l = new List<int>(); order.Add(key); }
                    foreach (int i in m.GetIndices(s))
                    {
                        int k; var c = new KeyValuePair<Vector3, Vector3>(p[i], q[i]);            // corners that differ only in their picture are one in a solid caster
                        if (holes ? !own.TryGetValue(i, out k) : !map.TryGetValue(c, out k))
                        {
                            k = v.Count; v.Add(to.MultiplyPoint3x4(p[i])); n.Add(to.MultiplyVector(q[i]).normalized); uv.Add(t.Length > i ? t[i] : Vector2.zero);
                            if (holes) own[i] = k; else map[c] = k;
                        }
                        l.Add(k);
                    }
                }
            }
            if (v.Count == 0) return null;
            // 16 bytes a corner (normals in bytes: they only push the caster by a part of a shadow texel), 24 with a picture
            var o = new Mesh { name = list[0].name + Suffix, indexFormat = v.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            var format = new List<VertexAttributeDescriptor> { new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3), new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4) };
            if (holes) format.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2, 1));
            o.SetVertexBufferParams(v.Count, format.ToArray());
            var buffer = new Corner[v.Count]; for (int i = 0; i < buffer.Length; i++) buffer[i] = new Corner { p = v[i], x = Byte(n[i].x), y = Byte(n[i].y), z = Byte(n[i].z) };
            o.SetVertexBufferData(buffer, 0, 0, buffer.Length); if (holes) o.SetVertexBufferData(uv, 0, 0, uv.Count, 1);
            o.subMeshCount = order.Count; for (int s = 0; s < order.Count; s++) o.SetTriangles(parts[order[s]], s, false);
            o.RecalculateBounds();
            var h = new Hash128(); h.Append(buffer); if (holes) h.Append(uv); foreach (var m in order) { h.Append(parts[m]); h.Append(parts[m].Count); }
            o.name += " " + h; return new Caster { mesh = o, materials = order.ToArray(), holes = holes, key = h.ToString() };
        }
    }
}
