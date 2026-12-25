// IwPlantMesh.cs  -  small corners for the meshes of the plants (asset quality update, plants; Design/AssetQuality/plants/ROUND1B.md "engine").
// The cells of the ground plants have millions of corners. As Unity imports them a corner has 60 bytes in the Editor (position, normal, tangent, colour, two picture coordinates) and 28 to
// 36 in a player, which rounds the picture coordinates to 16-bit floats (Player Settings, vertex compression). Real geometry marks itself with u + 1 (IwFoliageMove.cginc), and between 1 and 2 such
// a float has steps of 1/1024: four texels of a 4096 picture. So the importer (IwImportRules) hands every mesh of a plant with levels to Shrink:
//   position 12 bytes, normal 4 (signed bytes), colour 4, picture coordinates 4 = 24 bytes a corner; 4 more for tangents where a material has a normal map (bark).
//   u + 1 of real geometry becomes u - 1: the same texel (the pictures repeat), still a mark (below 0), and everything fits into -1 .. 1: two signed 16-bit numbers with steps of 1/8 texel.
//   A mesh whose bark, stones or bamboo repeat a picture takes 16-bit floats instead; pieces far from 0 are brought near 0 by whole repeats first (as IwMeshTrim does for houses).
//   Corners that are the same afterwards are one; the order is that of the triangles; a corner without a normal gets that of its triangle (a zero vector is NaN in the shader).
// Every reader of the corners is the graphics card: such a mesh is never put into a static batch (PlantLods.cs, IwPlantBuildStep.cs), and the light baker gets a copy with plain numbers (Plain,
// IwPlantBake.cs). Position stays a full float: Unity works with it (boxes, probes, occlusion).
//   Iwatsuki.EditorTools.IwWorldBuilder.PlantFormatBatch      proves in a minute that a build leaves these corners as they are (IwPlantCheck.cs)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static class IwPlantMesh
    {
        public const float Mark = 1.0001f;                                                        // u above it: real geometry (pl_common.sheet, blade)
        const float Slack = 0.0002f;                                                              // so far beyond -1 .. 1 a coordinate may lie and is cut

        [StructLayout(LayoutKind.Sequential)] public struct Leaf { public Vector3 p; public uint n, c, uv; }
        [StructLayout(LayoutKind.Sequential)]
        public struct Bark : IEquatable<Bark>
        {
            public Vector3 p; public uint n, t, c, uv;
            public bool Equals(Bark o) { return p.x == o.p.x && p.y == o.p.y && p.z == o.p.z && n == o.n && t == o.t && c == o.c && uv == o.uv; }
            public override bool Equals(object o) { return o is Bark && Equals((Bark)o); }
            public override int GetHashCode() { unchecked { uint h = Bits(p.x) * 73856093u ^ Bits(p.y) * 19349663u ^ Bits(p.z) * 83492791u; h = (h ^ n) * 16777619u; h = (h ^ c) * 16777619u; h = (h ^ uv) * 16777619u; return (int)(h ^ h >> 15); } }
        }
        /// <summary>A mesh with small corners. half: picture coordinates as 16-bit floats, else signed 16-bit numbers. error: the largest rounding of a leaf's coordinates.</summary>
        public sealed class Small { public Bark[] corners; public int[][] parts; public bool tangents, half; public float error; public int repaired; }

        /// <summary>What the registry says about a slot: leaves (IW/Foliage), a normal map, by how many units of u and v the picture may be moved (0 = not at all).</summary>
        public struct Slot { public bool leaf, relief; public int stepU, stepV; }

        // ------------------------------------------------------------------ numbers

        [StructLayout(LayoutKind.Explicit)] struct Union { [FieldOffset(0)] public float f; [FieldOffset(0)] public uint u; }
        static uint Bits(float f) { var x = new Union { f = f + 0f }; return x.u; }                 // -0 and 0 are one
        static uint S8(float v) { return (uint)(byte)(sbyte)Math.Round(Math.Max(-1f, Math.Min(1f, v)) * 127f); }
        static uint S16(float v) { return (uint)(ushort)(short)Math.Round(Math.Max(-1f, Math.Min(1f, v)) * 32767f); }
        public static uint Pack(Vector4 v) { return S8(v.x) | S8(v.y) << 8 | S8(v.z) << 16 | S8(v.w) << 24; }
        static uint Pack(Color32 c) { return (uint)(c.r | c.g << 8 | c.b << 16 | c.a << 24); }

        /// <summary>16-bit float, rounded to the nearest.</summary>
        public static uint Half(float v)
        {
            uint b = Bits(v), s = b >> 16 & 0x8000u; b &= 0x7fffffffu; if (b >= 0x47800000u) return s | 0x7bffu;       // beyond 65504: the largest
            if (b < 0x38800000u) return s | (uint)Math.Round(Math.Abs(v) * 16777216.0);                                // below 2^-14: steps of 2^-24
            uint h = (b >> 13) - (112u << 10), rest = b & 0x1fffu; if (rest > 0x1000u || rest == 0x1000u && (h & 1u) != 0) h++; return s | Math.Min(h, 0x7bffu);
        }
        public static float UnHalf(uint h)
        {
            int e = (int)(h >> 10 & 31u), m = (int)(h & 1023u); double v = e == 0 ? m / 16777216.0 : (1024 + m) * Math.Pow(2, e - 25); return (float)((h & 0x8000u) != 0 ? -v : v);
        }
        static uint PackUv(Vector2 uv, bool half) { return half ? Half(uv.x) | Half(uv.y) << 16 : S16(uv.x) | S16(uv.y) << 16; }
        public static Vector2 UnpackUv(uint q, bool half)
        {
            return half ? new Vector2(UnHalf(q & 0xffffu), UnHalf(q >> 16)) : new Vector2(Math.Max(-1f, (short)(q & 0xffffu) / 32767f), Math.Max(-1f, (short)(q >> 16) / 32767f));
        }
        public static Vector4 Unpack(uint q) { return new Vector4(Un8(q), Un8(q >> 8), Un8(q >> 16), Un8(q >> 24)); }
        static float Un8(uint q) { return Math.Max(-1f, (sbyte)(q & 255u) / 127f); }

        // ------------------------------------------------------------------ the mesh (no call into the engine: it runs in a test without Unity)

        /// <summary>n, t and c may be empty. parts: the corners of the triangles of every slot.</summary>
        public static Small Shrink(Vector3[] p, Vector3[] n, Vector4[] t, Color32[] c, Vector2[] uv, int[][] parts, Slot[] slots)
        {
            var o = new Small { tangents = t.Length == p.Length && t.Length > 0 && slots.Any(s => s.relief), parts = new int[parts.Length][] };
            var at = (Vector2[])uv.Clone(); for (int s = 0; s < parts.Length; s++) if (!slots[s].leaf && (slots[s].stepU > 0 || slots[s].stepV > 0)) Near(p, at, parts[s], slots[s]);
            // the mark: a triangle of real geometry has a corner beyond Mark, and then all three are shifted
            var move = parts.Select((part, s) => { var m = new bool[part.Length / 3]; if (slots[s].leaf) for (int i = 0; i < m.Length; i++) m[i] = Math.Max(at[part[i * 3]].x, Math.Max(at[part[i * 3 + 1]].x, at[part[i * 3 + 2]].x)) > Mark; return m; }).ToArray();
            for (int s = 0; s < parts.Length && !o.half; s++)
                for (int i = 0; i < parts[s].Length; i++) { var q = at[parts[s][i]]; float u = move[s][i / 3] ? q.x - 2f : q.x; if (!(Math.Abs(u) <= 1f + Slack && Math.Abs(q.y) <= 1f + Slack)) { o.half = true; break; } }
            var known = new Dictionary<Bark, int>(p.Length); var list = new List<Bark>(p.Length);
            for (int s = 0; s < parts.Length; s++)
            {
                var part = parts[s]; var to = o.parts[s] = new int[part.Length - part.Length % 3];
                for (int i = 0; i < to.Length; i++)
                {
                    int k = part[i], id; var q = at[k]; if (move[s][i / 3]) q.x -= 2f; var nor = n.Length > k ? n[k] : Vector3.zero;
                    if (!(nor.x * nor.x + nor.y * nor.y + nor.z * nor.z > 1e-6f)) { nor = Face(p, part, i / 3 * 3); o.repaired++; }
                    float l = (float)Math.Sqrt(nor.x * nor.x + nor.y * nor.y + nor.z * nor.z);
                    var x = new Bark { p = p[k], n = Pack(new Vector4(nor.x / l, nor.y / l, nor.z / l, 0f)), t = o.tangents ? Pack(t[k]) : 0u, c = c.Length > k ? Pack(c[k]) : 0xffffffffu, uv = PackUv(q, o.half) };
                    if (slots[s].leaf) { var e = UnpackUv(x.uv, o.half) - q; o.error = Math.Max(o.error, Math.Max(Math.Abs(e.x), Math.Abs(e.y))); }
                    if (!known.TryGetValue(x, out id)) { known[x] = id = list.Count; list.Add(x); }
                    to[i] = id;
                }
            }
            o.corners = list.ToArray(); return o;
        }

        /// <summary>The direction a triangle looks, the upper side of a level one; a triangle without area looks up.</summary>
        static Vector3 Face(Vector3[] p, int[] part, int i)
        {
            var a = p[part[i + 1]] - p[part[i]]; var b = p[part[i + 2]] - p[part[i]]; var f = Vector3.Cross(a, b); if (f.y < 0f) f = -f;
            float l = (float)Math.Sqrt(f.x * f.x + f.y * f.y + f.z * f.z); return l > 1e-12f ? new Vector3(f.x / l, f.y / l, f.z / l) : new Vector3(0f, 1f, 0f);
        }

        /// <summary>Every connected piece of these triangles moves by whole repeats until its lowest corner (the foot of a trunk, where people look) lies near 0. What already holds 0 stays.</summary>
        static void Near(Vector3[] p, Vector2[] uv, int[] part, Slot slot)
        {
            var up = new Dictionary<int, int>(); Func<int, int> root = i => { int r = i, q; while (up.TryGetValue(r, out q) && q != r) r = q; while (up.TryGetValue(i, out q) && q != r) { up[i] = r; i = q; } return r; };
            foreach (int i in part) if (!up.ContainsKey(i)) up[i] = i;
            for (int i = 0; i + 2 < part.Length; i += 3) { int a = root(part[i]); up[root(part[i + 1])] = a; up[root(part[i + 2])] = a; }
            var foot = new Dictionary<int, int>(); var lo = new Dictionary<int, Vector2>(); var hi = new Dictionary<int, Vector2>();
            foreach (int i in up.Keys.ToArray())
            {
                int r = root(i), f; if (!foot.TryGetValue(r, out f)) { foot[r] = i; lo[r] = hi[r] = uv[i]; continue; }
                if (p[i].y < p[f].y || p[i].y == p[f].y && i < f) foot[r] = i;
                lo[r] = new Vector2(Math.Min(lo[r].x, uv[i].x), Math.Min(lo[r].y, uv[i].y)); hi[r] = new Vector2(Math.Max(hi[r].x, uv[i].x), Math.Max(hi[r].y, uv[i].y));
            }
            var off = foot.ToDictionary(kv => kv.Key, kv => new Vector2(Off(lo[kv.Key].x, hi[kv.Key].x, uv[kv.Value].x, slot.stepU), Off(lo[kv.Key].y, hi[kv.Key].y, uv[kv.Value].y, slot.stepV)));
            foreach (int i in up.Keys.ToArray()) uv[i] -= off[root(i)];
        }
        static float Off(float lo, float hi, float foot, int step) { return step == 0 || lo <= 0.5f && hi >= -0.5f ? 0f : (float)Math.Round(foot / step) * step; }

        /// <summary>The least whole number of units that holds a whole number of repeats: 8 for a scale of 0.625; 0 = none up to 64.</summary>
        public static int Step(float scale) { for (int i = 1; i <= 64; i++) { double r = Math.Round((double)i * scale); if (r != 0 && Math.Abs(i * (double)scale - r) < 1e-5) return i; } return 0; }

        // ------------------------------------------------------------------ in the Editor

        public static VertexAttributeDescriptor[] Layout(bool tangents, bool half)
        {
            var l = new List<VertexAttributeDescriptor> { new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3), new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4) };
            if (tangents) l.Add(new VertexAttributeDescriptor(VertexAttribute.Tangent, VertexAttributeFormat.SNorm8, 4));
            l.Add(new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4)); l.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord0, half ? VertexAttributeFormat.Float16 : VertexAttributeFormat.SNorm16, 2));
            return l.ToArray();
        }

        /// <summary>Has this mesh small corners?</summary>
        public static bool Is(Mesh m)
        {
            return m != null && m.HasVertexAttribute(VertexAttribute.Color) && m.HasVertexAttribute(VertexAttribute.TexCoord0) && m.GetVertexAttributeFormat(VertexAttribute.Normal) == VertexAttributeFormat.SNorm8;
        }
        public static bool Is(Renderer r) { var f = r != null ? r.GetComponent<MeshFilter>() : null; return f != null && Is(f.sharedMesh); }

        /// <summary>Bytes of the mesh on the graphics card of a player: corners and triangles. A mesh that is not small has 28 a corner there.</summary>
        public static long Bytes(Mesh m)
        {
            long n = 0; for (int s = 0; s < m.subMeshCount; s++) n += m.GetIndexCount(s);
            return (long)m.vertexCount * (Is(m) ? m.GetVertexBufferStride(0) : 28) + n * (m.indexFormat == IndexFormat.UInt16 ? 2 : 4);
        }

        static Dictionary<string, Slot> slotsOf; static string slotsTime;
        /// <summary>The materials of the registry by name.</summary>
        static Dictionary<string, Slot> Slots()
        {
            var files = IwMaterialBuilder.RegistryFiles().ToList(); string looks = IwWorldConfig.RegistryDir + "/looks"; if (Directory.Exists(looks)) files.AddRange(Directory.GetFiles(looks, "*.json"));
            string now = string.Join(";", files.Select(f => f + File.GetLastWriteTimeUtc(f).Ticks).ToArray()); if (slotsOf != null && slotsTime == now) return slotsOf;
            var d = new Dictionary<string, Slot>(StringComparer.Ordinal);
            foreach (var s in IwMaterialBuilder.LoadRegistry().Values)
            {
                bool leaf = s.shader == IwWorldBuilder.FoliageShader, repeats = !leaf && IwMeshTrim.Repeating.Contains(string.IsNullOrEmpty(s.shader) ? "Standard" : s.shader);
                d[s.name] = new Slot { leaf = leaf, relief = !leaf && (!string.IsNullOrEmpty(s.normal) || s.keywords.Count > 0), stepU = repeats ? Step(s.tiling.x) : 0, stepV = repeats ? Step(s.tiling.y) : 0 };
            }
            slotsTime = now; return slotsOf = d;
        }

        /// <summary>Import of a plant (IwImportRules.OnPostprocessModel): every mesh of a kit piece with levels, every _near, _mid and _away of a chunk. What fails keeps the corners Unity gave it.</summary>
        public static void Import(string file, GameObject root, bool worldChunk)
        {
            IwWorldBuilder.PlantSpec spec; bool piece = !worldChunk && IwWorldBuilder.IsPlantPiece(file) && IwWorldBuilder.PlantSpecs().TryGetValue(file, out spec) && !spec.chunk; if (!piece && !worldChunk) return;
            var done = new HashSet<Mesh>(); long had = 0, has = 0; int repaired = 0, floats = 0; float error = 0f; Dictionary<string, Slot> known = null;
            foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
            {
                var m = f.sharedMesh; var r = f.GetComponent<MeshRenderer>(); if (m == null || r == null || worldChunk && !IwWorldBuilder.IsPlantLevel(f.name) || !done.Add(m)) continue;
                try
                {
                    known = known ?? Slots(); var mats = r.sharedMaterials; int n = m.subMeshCount; if (n == 0 || m.vertexCount == 0 || Enumerable.Range(0, n).Any(s => m.GetTopology(s) != MeshTopology.Triangles)) continue;
                    var slots = Enumerable.Range(0, n).Select(s => { Slot q; return s < mats.Length && mats[s] != null && known.TryGetValue(IwMaterialBuilder.CleanName(mats[s].name), out q) ? q : new Slot { relief = true }; }).ToArray();
                    had += m.vertexCount; var small = Shrink(m.vertices, m.normals, m.tangents, m.colors32, m.uv, Enumerable.Range(0, n).Select(s => m.GetTriangles(s)).ToArray(), slots); Write(m, small);
                    has += m.vertexCount; repaired += small.repaired; if (small.half) floats++; error = Mathf.Max(error, small.error);
                }
                catch (Exception e) { Debug.LogError("FTF-BUILD plant corners " + file + " / " + f.name + ": " + e.Message + " (the mesh stays as Unity imported it)"); }
            }
            if (done.Count > 0) Debug.Log("FTF-BUILD plant corners " + file + ": " + done.Count + " meshes, " + had + " -> " + has + " corners, " + floats + " with repeating pictures, largest rounding on a leaf 1/" + (error > 0f ? (1f / error).ToString("F0") : "-") + " of its picture, " + repaired + " corners without a normal repaired");
        }

        /// <summary>Puts the small corners into the mesh, in place of all it has.</summary>
        static void Write(Mesh m, Small s)
        {
            const MeshUpdateFlags quiet = MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontNotifyMeshUsers;
            var box = m.bounds; int n = s.corners.Length, total = s.parts.Sum(x => x.Length); m.Clear();
            m.SetVertexBufferParams(n, Layout(s.tangents, s.half));
            if (s.tangents) m.SetVertexBufferData(s.corners, 0, 0, n, 0, quiet); else m.SetVertexBufferData(s.corners.Select(c => new Leaf { p = c.p, n = c.n, c = c.c, uv = c.uv }).ToArray(), 0, 0, n, 0, quiet);
            m.SetIndexBufferParams(total, n > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16);
            if (n > 65535) m.SetIndexBufferData(s.parts.SelectMany(x => x).ToArray(), 0, 0, total, quiet); else m.SetIndexBufferData(s.parts.SelectMany(x => x).Select(i => (ushort)i).ToArray(), 0, 0, total, quiet);
            m.subMeshCount = s.parts.Length; int at = 0; for (int i = 0; i < s.parts.Length; i++) { m.SetSubMesh(i, new SubMeshDescriptor(at, s.parts[i].Length), MeshUpdateFlags.DontNotifyMeshUsers); at += s.parts[i].Length; }
            m.bounds = box;
        }

        /// <summary>The corners as they lie in the mesh.</summary>
        static Bark[] Raw(Mesh m, out bool half)
        {
            half = m.GetVertexAttributeFormat(VertexAttribute.TexCoord0) == VertexAttributeFormat.Float16; bool tangents = m.HasVertexAttribute(VertexAttribute.Tangent);
            using (var all = MeshUtility.AcquireReadOnlyMeshData(m))                              // also of a mesh without Read/Write
                return tangents ? all[0].GetVertexData<Bark>(0).ToArray() : all[0].GetVertexData<Leaf>(0).ToArray().Select(c => new Bark { p = c.p, n = c.n, c = c.c, uv = c.uv }).ToArray();
        }

        /// <summary>A copy with full floats, for the light baker: nobody has promised that it reads signed bytes. The caller destroys it.</summary>
        public static Mesh Plain(Mesh m)
        {
            bool half; var raw = Raw(m, out half); var o = new Mesh { name = m.name + "_plain", indexFormat = m.indexFormat };
            o.SetVertices(raw.Select(c => c.p).ToArray()); o.SetNormals(raw.Select(c => { var v = Unpack(c.n); return new Vector3(v.x, v.y, v.z).normalized; }).ToArray());
            o.SetColors(raw.Select(c => new Color32((byte)c.c, (byte)(c.c >> 8), (byte)(c.c >> 16), (byte)(c.c >> 24))).ToArray()); o.SetUVs(0, raw.Select(c => UnpackUv(c.uv, half) + Vector2.right).ToArray());      // u + 1 on every corner: nothing below 0, and the pictures repeat
            o.subMeshCount = m.subMeshCount; for (int s = 0; s < m.subMeshCount; s++) o.SetIndices(m.GetIndices(s), m.GetTopology(s), s, false);
            o.RecalculateBounds(); return o;
        }

        /// <summary>What is wrong with the corners themselves; null = nothing: a normal that is no direction, a coordinate that is no number, a layout nobody asked for.</summary>
        public static string Problem(Mesh m, Material[] mats)
        {
            if (!Is(m)) return "was not given small corners (PlantImportBatch; its log lines \"plant corners\")";
            bool half, tangents = m.HasVertexAttribute(VertexAttribute.Tangent); half = m.GetVertexAttributeFormat(VertexAttribute.TexCoord0) == VertexAttributeFormat.Float16; var want = Layout(tangents, half);
            if (!m.GetVertexAttributes().SequenceEqual(want)) return "has another layout of its corners: " + string.Join(", ", m.GetVertexAttributes().Select(a => a.ToString()).ToArray());
            if (tangents && mats.All(x => x != null && x.shader.name == IwWorldBuilder.FoliageShader)) return "has tangents that no leaf needs: its materials were not in the registry when it was imported (PlantImportBatch)";
            if (!tangents && mats.Any(x => x != null && x.IsKeywordEnabled("_NORMALMAP") && x.shader.name != IwWorldBuilder.FoliageShader)) return "has no tangents, but a material with a normal map (PlantImportBatch)";
            foreach (var c in Raw(m, out half)) { var v = Unpack(c.n); float l = v.x * v.x + v.y * v.y + v.z * v.z; if (!(l > 0.9f && l < 1.1f)) return "has a normal of the length " + Mathf.Sqrt(l).ToString("F2"); }
            return null;
        }
    }
}
