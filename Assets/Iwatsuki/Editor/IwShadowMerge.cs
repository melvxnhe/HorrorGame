// IwShadowMerge.cs  -  the sun shadow of the town in fewer draws (graphics loop r2, LO; DECISIONS FR-274). A house is two renderers with up to
// thirty material slots, and the sun draws every slot again in each of its four shadow cascades, although a shadow has no colour. In a player
// build each house (and each wall, road and pole mesh, and each static street prop) gets one caster for all its opaque parts: the same triangles
// and normals, shadows only; parts with holes or glass get a second one with their own materials. The renderers of the picture then cast none.
// It happens while the player is built (static batching comes after), never in a scene file: a renderer without shadow casting would be left out
// of the shadows of the next light bake. IwWorldCapture -iwShadowMerge does the same in the open scene, to compare pictures.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    [BuildCallbackVersion(3)]                                                                    // raise it with every change of what comes out: an incremental build keeps the old casters otherwise
    public sealed class IwShadowMerge : IProcessSceneWithReport
    {
        public const string Suffix = "_shadow";
        public int callbackOrder { get { return 0; } }

        /// <summary>report is null when the Editor enters play mode: the scene stays as it is there.</summary>
        public void OnProcessScene(Scene scene, BuildReport report) { if (report != null) Merge(scene); }

        /// <summary>Returns the number of shadow casters made.</summary>
        public static int Merge(Scene scene)
        {
            var world = scene.GetRootGameObjects().FirstOrDefault(g => g.name == IwWorldBuilder.WorldRootName); if (world == null) return 0;
            int made = 0, before = 0, after = 0, left = 0; float bytes = 0f; var solid = new Material(Shader.Find("Standard")) { name = "ShadowSolid" };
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
                    foreach (var list in copies)
                    {
                        foreach (var c in casters) Add(list[0], c, levels);
                        foreach (var r in list) r.shadowCastingMode = ShadowCastingMode.Off;
                        made += casters.Length; before += slots; after += slots2;
                    }
                }
            }
            if (made > 0) Debug.Log("FTF-BUILD shadow merge " + scene.name + ": " + made + " casters, " + before + " -> " + after + " material slots (" + left + " left as they are), meshes " + (bytes / 1e6f).ToString("0.0") + " MB");
            return made;
        }

        /// <summary>A caster mesh costs memory in each scene: it has to save this many draws (of one shadow cascade) per megabyte. Houses save 35 to 100, props up to
        /// thousands; long road, wire and ground meshes with five materials under 30.</summary>
        const float SlotsPerMegabyte = 33f;

        sealed class Caster
        {
            public Mesh mesh; public Material[] materials; public bool holes;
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
        static readonly string[] NoShadow = { "Iwatsuki/Hidden", "Iwatsuki/ContactShadow", "Iwatsuki/LightPool", "Iwatsuki/Road Glow" };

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
            o.RecalculateBounds(); return new Caster { mesh = o, materials = order.ToArray(), holes = holes };
        }
    }
}
