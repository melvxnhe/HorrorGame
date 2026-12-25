// IwWorldBuilder.Far.cs  -  what a chunk shows from far away (graphics loop r2, LO; DECISIONS FR-272, FR-273). Called by SetChunkPerf, so by every
// world build and by PatchPerfBatch; the source FBX and the light bake stay as they are. The meshes are made here from the imported ones: same
// vertices, normals, colours and UVs, only fewer triangles, saved in Generated/Far.
//   far versions   a second level of a LODGroup without the parts that are under half a pixel (1080 rows, walking FOV) where it takes over:
//                  twigs in the wood on the mound; rods, tops and crumbs in the shop rooms. Same materials, same probe light, no lightmap on either.
//   ends           the thin and tiny parts of a house (pipes under 30 mm, clips, pegs: Tools/world/blender/bldg/far.py) are an object of their own that ends where
//                  they are under half a pixel.
//   cells          the thin roof parts of a chunk are one mesh of up to 300 m that is always in the picture: cut into cells that the houses can hide
//                  and that end where a rod of 40 mm is a quarter of a pixel.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string FarSuffix = "_far", CellMark = "_cell_";
        public static readonly string FarMeshDir = IwWorldConfig.GeneratedDir + "/Far";
        const float RoofKitCell = 60f, RoofKitEnd = 130f;
        /// <summary>"&lt;building&gt;_detail_fine": rods under 30 mm and crumbs under 150 mm. The end counts from the nearest corner of the object: a block of flats is 30 m long.</summary>
        public const string FineSuffix = "_detail_fine";
        const float FineEnd = 40f;

        /// <summary>Which renderers get a far version. metres = where it takes over (from the middle of the mesh); left out are rods and twigs thinner
        /// than `thin`, parts smaller than `small` all round, and (flat) level faces under 0.1 m2: seen from 45 m at eye height they are edge-on.</summary>
        sealed class FarRule { public Func<string, bool> name; public float metres, thin, small; public bool flat; }
        static readonly FarRule[] FarRules =
        {
            new FarRule { name = n => n.StartsWith("Nature_MoundTrees", StringComparison.Ordinal), metres = 60f, thin = 0.03f },
            new FarRule { name = n => n.EndsWith(ShopRoomSuffix, StringComparison.Ordinal), metres = 45f, thin = 0.03f, small = 0.05f, flat = true },
        };

        public static bool IsFarPart(string renderer) { return renderer.EndsWith(FarSuffix, StringComparison.Ordinal) || renderer.IndexOf(CellMark, StringComparison.Ordinal) >= 0; }
        public static bool WantsFar(string renderer) { return !IsFarPart(renderer) && FarRules.Any(r => r.name(renderer)); }
        public static bool WantsCells(string renderer) { return renderer.EndsWith(RoofKitSuffix, StringComparison.Ordinal); }

        /// <summary>Makes (or renews) the far version or the cells of one chunk renderer. Returns whether anything changed.</summary>
        static bool SetFar(MeshRenderer r)
        {
            if (IsFarPart(r.name)) return false;
            if (WantsCells(r.name)) return SetCells(r);
            if (r.name.EndsWith(FineSuffix, StringComparison.Ordinal)) return EndAt(r.gameObject, FineEnd + r.bounds.extents.magnitude);
            var rule = FarRules.FirstOrDefault(x => x.name(r.name));
            var src = r.GetComponent<MeshFilter>().sharedMesh;
            if (rule == null || src == null) return false;
            var p = new MeshParts(src, r.transform.localToWorldMatrix);
            var mesh = FarAsset(r.name + FarSuffix, src, (s, t) => !p.Small(s, t, rule), out bool fresh);
            var far = Child(r, r.name + FarSuffix, mesh, ref fresh);
            if (far.lightProbeProxyVolumeOverride != r.gameObject) { far.lightProbeProxyVolumeOverride = r.gameObject; fresh = true; }     // the volume of the near one (IwWorldBuilder.Plants.cs)
            var g = r.GetComponent<LODGroup>(); if (g == null) { g = r.gameObject.AddComponent<LODGroup>(); fresh = true; }
            var near = new Renderer[] { r }; var away = new Renderer[] { far };
            g.SetLODs(new[] { new LOD(0.5f, near), new LOD(0f, away) }); g.RecalculateBounds();
            g.SetLODs(new[] { new LOD(HeightAt(g, rule.metres), near), new LOD(0f, away) });
            Record(g); Record(far);
            return fresh;
        }

        static bool SetCells(MeshRenderer r)
        {
            var src = r.GetComponent<MeshFilter>().sharedMesh; if (src == null) return false;
            var p = new MeshParts(src, r.transform.localToWorldMatrix); bool changed = r.enabled;
            var keep = new HashSet<string>();
            foreach (var c in p.Cells(RoofKitCell))
            {
                string n = r.name + CellMark + c.x + "_" + c.y; keep.Add(n);
                var mesh = FarAsset(n, src, (s, t) => p.Cell(s, t, RoofKitCell) == c, out bool fresh);
                var o = Child(r, n, mesh, ref fresh);
                changed |= fresh | EndAt(o.gameObject, RoofKitEnd);
            }
            foreach (Transform t in r.transform.Cast<Transform>().ToArray()) if (IsFarPart(t.name) && !keep.Contains(t.name)) { UnityEngine.Object.DestroyImmediate(t.gameObject); changed = true; }
            if (r.enabled) { r.enabled = false; Record(r); }
            return changed;
        }

        /// <summary>A child at the same place with the flags and materials of `r`; not part of a bake (its light comes from probes or the ambient colour).</summary>
        static MeshRenderer Child(MeshRenderer r, string name, Mesh mesh, ref bool changed)
        {
            var t = r.transform.Find(name);
            if (t == null) { t = new GameObject(name).transform; t.SetParent(r.transform, false); t.gameObject.AddComponent<MeshFilter>(); t.gameObject.AddComponent<MeshRenderer>(); changed = true; }
            var o = t.GetComponent<MeshRenderer>();
            t.GetComponent<MeshFilter>().sharedMesh = mesh; t.gameObject.layer = r.gameObject.layer;
            var slots = farSlots[name]; var used = slots.Select(i => r.sharedMaterials[i]).ToArray();
            if (!o.sharedMaterials.SequenceEqual(used)) { o.sharedMaterials = used; changed = true; }
            o.shadowCastingMode = r.shadowCastingMode; o.receiveShadows = r.receiveShadows; o.reflectionProbeUsage = r.reflectionProbeUsage;
            o.receiveGI = ReceiveGI.LightProbes; o.lightProbeUsage = r.lightProbeUsage;
            GameObjectUtility.SetStaticEditorFlags(t.gameObject, (WorldFlags | StaticEditorFlags.OccludeeStatic) & ~StaticEditorFlags.ContributeGI);
            var em = r.GetComponentInParent<Iwatsuki.IwNightEmissives>();                    // an existing scene: the night material of the near one (a shop that left a lamp on)
            for (int k = 0; em != null && k < slots.Length; k++)
                foreach (var e in em.slots.Where(x => x.renderer == r && x.index == slots[k]).ToArray())
                    if (!em.slots.Any(x => x.renderer == o && x.index == k)) { em.slots.Add(new Iwatsuki.IwNightEmissives.Slot { renderer = o, index = k, evening = e.evening, night = e.night }); EditorUtility.SetDirty(em); }
            EditorUtility.SetDirty(o); EditorUtility.SetDirty(t.gameObject);
            return o;
        }

        /// <summary>Screen height of the group's bounds `metres` away at the walking FOV.</summary>
        static float HeightAt(LODGroup g, float metres)
        {
            var s = g.transform.lossyScale;
            return Mathf.Clamp(g.size * Mathf.Max(Mathf.Abs(s.x), Mathf.Abs(s.y), Mathf.Abs(s.z)) / (2f * metres * Mathf.Tan(30f * Mathf.Deg2Rad)), 0.001f, 0.99f);
        }

        static readonly Dictionary<string, Mesh> farDone = new Dictionary<string, Mesh>();      // the three scenes share the meshes: made once per run
        static readonly Dictionary<string, int[]> farSlots = new Dictionary<string, int[]>();   // submesh -> material slot of the source (slots without triangles are left out)

        static Mesh FarAsset(string name, Mesh src, Func<int, int, bool> keep, out bool fresh)
        {
            fresh = false; Mesh m;
            if (farDone.TryGetValue(name, out m) && m != null) return m;
            IwEditorUtil.EnsureFolder(FarMeshDir);
            string path = FarMeshDir + "/" + name + ".asset";
            int[] slots; m = Reduced(src, keep, out slots); m.name = name; farSlots[name] = slots;
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old == null) { AssetDatabase.CreateAsset(m, path); fresh = true; }
            else { IwEditorUtil.CopyMesh(m, old); EditorUtility.SetDirty(old); UnityEngine.Object.DestroyImmediate(m); m = old; }                // same GUID
            farDone[name] = m; return m;
        }

        /// <summary>A copy of `src` with the triangles that `keep` wants and only the vertices these use, all channels as they were.</summary>
        static Mesh Reduced(Mesh src, Func<int, int, bool> keep, out int[] slot)
        {
            var map = new int[src.vertexCount]; for (int i = 0; i < map.Length; i++) map[i] = -1;
            var used = new List<int>(); var subs = new List<List<int>>(); var slots = new List<int>();
            for (int s = 0; s < src.subMeshCount; s++)
            {
                var ix = src.GetIndices(s); var l = new List<int>();
                for (int t = 0; t * 3 + 2 < ix.Length; t++)
                {
                    if (!keep(s, t)) continue;
                    for (int k = 0; k < 3; k++) { int v = ix[t * 3 + k]; if (map[v] < 0) { map[v] = used.Count; used.Add(v); } l.Add(map[v]); }
                }
                if (l.Count > 0) { subs.Add(l); slots.Add(s); }
            }
            slot = slots.ToArray();
            var m = new Mesh { indexFormat = used.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            m.vertices = Pick(src.vertices, used); m.normals = Pick(src.normals, used); m.tangents = Pick(src.tangents, used); m.colors32 = Pick(src.colors32, used);
            for (int c = 0; c < 8; c++)
            {
                var at = VertexAttribute.TexCoord0 + c; if (!src.HasVertexAttribute(at)) continue;
                var uv = new List<Vector4>(); src.GetUVs(c, uv); int dim = src.GetVertexAttributeDimension(at);
                if (dim <= 2) m.SetUVs(c, used.Select(i => (Vector2)uv[i]).ToList()); else if (dim == 3) m.SetUVs(c, used.Select(i => (Vector3)uv[i]).ToList()); else m.SetUVs(c, used.Select(i => uv[i]).ToList());
            }
            m.subMeshCount = subs.Count;
            for (int s = 0; s < subs.Count; s++) m.SetTriangles(subs[s], s, false);
            m.RecalculateBounds(); m.UploadMeshData(false);
            return m;
        }
        static T[] Pick<T>(T[] a, List<int> used) { return a.Length == 0 ? a : used.Select(i => a[i]).ToArray(); }

        /// <summary>The connected parts of a mesh (corners at the same place count as one) with their size in the world.</summary>
        sealed class MeshParts
        {
            readonly Vector3[] v; readonly int[][] ix; readonly int[] root; readonly Dictionary<int, Bounds> box = new Dictionary<int, Bounds>();
            readonly Dictionary<int, Vector2> skin = new Dictionary<int, Vector2>();            // surface in m2, triangles
            public MeshParts(Mesh m, Matrix4x4 toWorld)
            {
                v = m.vertices; for (int i = 0; i < v.Length; i++) v[i] = toWorld.MultiplyPoint3x4(v[i]);
                root = new int[v.Length]; var at = new Dictionary<Vector3Int, int>();
                for (int i = 0; i < v.Length; i++) { var k = Vector3Int.RoundToInt(v[i] * 1000f); int j; if (at.TryGetValue(k, out j)) root[i] = j; else { at[k] = i; root[i] = i; } }
                ix = new int[m.subMeshCount][];
                for (int s = 0; s < ix.Length; s++) { ix[s] = m.GetIndices(s); for (int i = 0; i + 2 < ix[s].Length; i += 3) { Join(ix[s][i], ix[s][i + 1]); Join(ix[s][i], ix[s][i + 2]); } }
                foreach (var l in ix) foreach (int i in l) { int r = Root(i); Bounds b; if (box.TryGetValue(r, out b)) { b.Encapsulate(v[i]); box[r] = b; } else box[r] = new Bounds(v[i], Vector3.zero); }
                foreach (var l in ix) for (int i = 0; i + 2 < l.Length; i += 3) { int r = Root(l[i]); Vector2 a; skin.TryGetValue(r, out a); skin[r] = a + new Vector2(Vector3.Cross(v[l[i + 1]] - v[l[i]], v[l[i + 2]] - v[l[i]]).magnitude * 0.5f, 1f); }
            }
            int Root(int i) { while (root[i] != i) { root[i] = root[root[i]]; i = root[i]; } return i; }
            void Join(int a, int b) { a = Root(a); b = Root(b); if (a != b) root[Mathf.Max(a, b)] = Mathf.Min(a, b); }

            static float Longest(Bounds b) { return Mathf.Max(b.size.x, Mathf.Max(b.size.y, b.size.z)); }

            /// <summary>Diameter of a rod with this surface and length, whichever way it points; a single card counts with both sides.</summary>
            float Thickness(int r) { var a = skin[r]; return a.x * (a.y <= 2f ? 2f : 1f) / (Mathf.PI * Mathf.Max(box[r].size.magnitude, 1e-4f)); }

            public bool Small(int s, int t, FarRule rule)
            {
                int i = ix[s][t * 3], r = Root(i);
                if (Longest(box[r]) < rule.small || Thickness(r) < rule.thin) return true;
                if (!rule.flat) return false;
                var n = Vector3.Cross(v[ix[s][t * 3 + 1]] - v[i], v[ix[s][t * 3 + 2]] - v[i]);
                return n.magnitude < 0.2f && Mathf.Abs(n.y) > 0.8f * n.magnitude;
            }

            /// <summary>Parts up to 20 m go by their middle, longer ones triangle by triangle: nothing is cut.</summary>
            public Vector2Int Cell(int s, int t, float cell)
            {
                int i = ix[s][t * 3]; int r = Root(i);
                var c = Longest(box[r]) <= 20f ? box[r].center : (v[i] + v[ix[s][t * 3 + 1]] + v[ix[s][t * 3 + 2]]) / 3f;
                return new Vector2Int(Mathf.FloorToInt(c.x / cell), Mathf.FloorToInt(c.z / cell));
            }

            public List<Vector2Int> Cells(float cell)
            {
                var l = new HashSet<Vector2Int>();
                for (int s = 0; s < ix.Length; s++) for (int t = 0; t * 3 + 2 < ix[s].Length; t++) l.Add(Cell(s, t, cell));
                return l.OrderBy(c => c.x).ThenBy(c => c.y).ToList();
            }
        }
    }
}
