// IwMeshTrim.cs  -  static meshes of a player without the vertex data nobody reads (FR-426). Static batching copies every house and every prop of a town
// into batches, 260 MB per scene: more than half of what a town loads. Each corner carries a tangent (8 bytes), which only a normal map needs, and
// lightmap coordinates (8 bytes), which only a renderer with a lightmap needs. Nearly half of the corners have no use for the one, more than half none
// for the other. While a player is built, such a renderer gets a copy of its mesh without them; static batching comes after and leaves the copy out.
// Never in a scene file: a light bake needs both. IwWorldCapture -iwShadowMerge does it in the open scene, to compare pictures.
// A thing that finds no partner of its kind any more is not batched. It then takes its light probe where the Editor does, in the middle of the turned box of
// its mesh, and not of a box drawn round its corners: 3 cm that show at one van between light and dark (3 to 7 of 255).
// The player also keeps texture coordinates in 16 bits (ProjectSettings, vertex compression): steps of 25 cm from 256 m on, and the streets count in metres
// from the town's origin (R4B-2). Whole repeats of the texture are taken off the coordinates of every connected piece of such a mesh (FR-502), so they lie
// near 0, where a step is a centimetre and less. Same picture, no byte more; full precision would cost 25 MB per town.
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Iwatsuki.EditorTools
{
    public static class IwMeshTrim
    {
        /// <summary>The shaders of static things and whether they read tangents: true = only with one of the Keywords, false = never. None of them reads the lightmap
        /// coordinates itself. A renderer with any other shader keeps all it has (Iwatsuki/Window turns its panes in tangent space without a keyword, R4B-1).
        /// IwWorldValidate reads the sources of these shaders again.</summary>
        public static readonly Dictionary<string, bool> Shaders = new Dictionary<string, bool>
        {
            { "Standard", true }, { "IW/Town", true }, { "IW/Interior", true }, { "Iwatsuki/Paint", true }, { "Iwatsuki/House Wall", true },
            { "IW/Foliage", false }, { "Iwatsuki/Clear Glass", false }, { "Iwatsuki/Shop Room", false }, { "Iwatsuki/Shop Pane", false }, { "Iwatsuki/WallMark", false },
            { "Iwatsuki/House Part", false }, { "Iwatsuki/Far Town", false },
        };
        static readonly string[] Keywords = { "_NORMALMAP", "_PARALLAXMAP", "_DETAIL_MULX2" };
        const int BatchLimit = 64000;                                                             // corners of a static batch: a larger mesh stays an asset of its own

        [System.Flags] public enum Drop { None = 0, Tangents = 1, Lightmap = 2 }

        /// <summary>What the mesh of this renderer has and nobody reads.</summary>
        public static Drop Unused(MeshRenderer r)
        {
            var f = r.GetComponent<MeshFilter>(); var m = f != null ? f.sharedMesh : null; var flags = GameObjectUtility.GetStaticEditorFlags(r.gameObject);
            if (m == null || m.vertexCount > BatchLimit || (flags & StaticEditorFlags.BatchingStatic) == 0 || r.sharedMaterials.Any(x => x == null || !Shaders.ContainsKey(x.shader.name))) return Drop.None;
            bool lit = r.lightmapIndex >= 0 && r.lightmapIndex < 65534 || (flags & StaticEditorFlags.ContributeGI) != 0 && r.receiveGI == ReceiveGI.Lightmaps;
            var d = Drop.None;
            if (m.HasVertexAttribute(VertexAttribute.Tangent) && !r.sharedMaterials.Any(x => Shaders[x.shader.name] && Keywords.Any(x.IsKeywordEnabled))) d |= Drop.Tangents;
            if (m.HasVertexAttribute(VertexAttribute.TexCoord1) && !lit) d |= Drop.Lightmap;
            return d;
        }

        // ------------------------------------------------------------------ texture coordinates near 0

        /// <summary>Shaders that use the coordinates for nothing but reading textures that repeat (IwWorldValidate looks). Not Iwatsuki/Window (cells of an atlas), not Iwatsuki/Paint (number plates at u + 1).</summary>
        public static readonly string[] Repeating = { "Standard", "IW/Town", "IW/Interior" };
        static readonly string[] Textures = { "_MainTex", "_BumpMap", "_EmissionMap", "_MetallicGlossMap", "_OcclusionMap", "_ParallaxMap", "_SpecGlossMap" };
        public const float Near = 8f;                                                              // up to here a 16-bit step is 4 mm or less
        const int LongestStep = 64;

        /// <summary>By how much u and v may be moved (and by any multiple of it) without a change of the picture; 0 = not at all.</summary>
        public static Vector2Int Step(Material m)
        {
            if (m == null || !Repeating.Contains(m.shader.name) || m.IsKeywordEnabled("_DETAIL_MULX2")) return Vector2Int.zero;
            var s = m.mainTextureScale; var step = new Vector2Int(Step(s.x), Step(s.y));
            foreach (var n in Textures)
            {
                var t = m.HasProperty(n) ? m.GetTexture(n) : null; if (t == null) continue;
                if (t.wrapModeU != TextureWrapMode.Repeat) step.x = 0;
                if (t.wrapModeV != TextureWrapMode.Repeat) step.y = 0;
            }
            return step;
        }
        /// <summary>The least whole number of coordinate units that holds a whole number of repeats: 5 for a scale of 0.4. Exact to 4 thousandths of a repeat 500 units away.</summary>
        static int Step(float scale)
        {
            for (int p = 1; p <= LongestStep; p++) { double r = System.Math.Round((double)p * scale); if (r != 0 && System.Math.Abs(p * (double)scale - r) * 500 / p < 0.004) return p; }
            return 0;
        }

        /// <summary>The steps of the materials of a renderer whose static mesh has coordinates far from 0, in one word; "" = nothing to do.</summary>
        internal static string Steps(MeshRenderer r, Dictionary<Mesh, bool> far = null)
        {
            var f = r.GetComponent<MeshFilter>(); var m = f != null ? f.sharedMesh : null; bool is_;
            if (m == null || m.vertexCount > BatchLimit || (GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.BatchingStatic) == 0) return "";
            if (far == null || !far.TryGetValue(m, out is_)) { is_ = m.uv.Any(c => Mathf.Abs(c.x) > Near || Mathf.Abs(c.y) > Near); if (far != null) far[m] = is_; }
            if (!is_) return "";
            var steps = r.sharedMaterials.Select(Step).ToArray(); return steps.Any(s => s != Vector2Int.zero) ? string.Join(" ", steps.Select(s => s.x + "," + s.y)) : "";
        }

        /// <summary>The coordinates of the mesh with whole repeats taken off each connected piece that lies far from 0. No corner is doubled: all corners of a piece move together.</summary>
        internal static Vector2[] Rebased(Mesh m, Material[] mats)
        {
            var uv = m.uv; var up = Enumerable.Range(0, uv.Length).ToArray(); int subs = m.subMeshCount;
            System.Func<int, int> root = i => { while (up[i] != i) i = up[i] = up[up[i]]; return i; };
            var tris = Enumerable.Range(0, subs).Select(s => m.GetTopology(s) == MeshTopology.Triangles ? m.GetTriangles(s) : new int[0]).ToArray();
            foreach (var t in tris) for (int i = 0; i + 2 < t.Length; i += 3) { int a = root(t[i]); up[root(t[i + 1])] = a; up[root(t[i + 2])] = a; }
            var lo = Enumerable.Repeat(Vector2.positiveInfinity, uv.Length).ToArray(); var hi = Enumerable.Repeat(Vector2.negativeInfinity, uv.Length).ToArray(); var step = Enumerable.Repeat(Vector2Int.one, uv.Length).ToArray();
            for (int i = 0; i < uv.Length; i++) { int k = root(i); lo[k] = Vector2.Min(lo[k], uv[i]); hi[k] = Vector2.Max(hi[k], uv[i]); }
            for (int x = 0; x < mats.Length; x++)
            {
                var one = Step(mats[x]); int last = -1;                                             // a material beyond the last part draws the last part once more
                foreach (int c in tris[Mathf.Min(x, subs - 1)]) { int k = root(c); if (k == last) continue; last = k; step[k] = new Vector2Int(Both(step[k].x, one.x), Both(step[k].y, one.y)); }
            }
            for (int i = 0; i < uv.Length; i++) { int k = root(i); uv[i] -= new Vector2(Off(lo[k].x, hi[k].x, step[k].x), Off(lo[k].y, hi[k].y, step[k].y)); }
            return uv;
        }
        static int Both(int a, int b) { if (a == 0 || b == 0) return 0; int x = a, y = b; while (y != 0) { int t = x % y; x = y; y = t; } int l = a / x * b; return l <= LongestStep ? l : 0; }
        static float Off(float lo, float hi, int step) { return step == 0 || Mathf.Max(-lo, hi) <= Near ? 0f : Mathf.Round((lo + hi) * 0.5f / step) * step; }

        /// <summary>For pictures: the coordinates as a player has them, in 16 bits.</summary>
        static Vector2[] Rounded(Vector2[] uv) { return uv.Select(c => new Vector2(Mathf.HalfToFloat(Mathf.FloatToHalf(c.x)), Mathf.HalfToFloat(Mathf.FloatToHalf(c.y)))).ToArray(); }

        // ------------------------------------------------------------------ a scene

        /// <summary>round: also cut the coordinates to 16 bits, as Unity does in a player after this (IwWorldCapture -iwShadowMerge).</summary>
        public static void Trim(Scene scene, bool round = false)
        {
            var copies = new Dictionary<(Mesh, Drop, string), Mesh>(); var far = new Dictionary<Mesh, bool>(); long corners = 0, bytes = 0; int n = 0, moved = 0; float worst = 0f, left = 0f;
            foreach (var r in scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(true)))
            {
                var d = Unused(r); var f = r.GetComponent<MeshFilter>(); if (f != null && f.sharedMesh != null) corners += f.sharedMesh.vertexCount;
                string steps = Steps(r, far); bool cut = round && f != null && f.sharedMesh != null && (GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.BatchingStatic) != 0 && f.sharedMesh.vertexCount <= BatchLimit;
                if (d == Drop.None && steps.Length == 0 && !cut) continue;
                Mesh c; if (!copies.TryGetValue((f.sharedMesh, d, steps), out c))
                {
                    copies[(f.sharedMesh, d, steps)] = c = Copy(f.sharedMesh, d);
                    if (steps.Length > 0) { var old = c.uv; var uv = Rebased(f.sharedMesh, r.sharedMaterials); worst = Mathf.Max(worst, Error(old)); left = Mathf.Max(left, Error(uv)); c.uv = uv; moved++; }
                    if (cut) c.uv = Rounded(c.uv);
                }
                bytes += c.vertexCount * (((d & Drop.Tangents) != 0 ? 8L : 0L) + ((d & Drop.Lightmap) != 0 ? 8L : 0L)); f.sharedMesh = c; if (d != Drop.None) n++;
                if ((d & Drop.Lightmap) != 0)                                                        // lit by probes, but it took part in the bake (index 65534): static batching would write empty coordinates for it
                {
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, GameObjectUtility.GetStaticEditorFlags(r.gameObject) & ~StaticEditorFlags.ContributeGI);
                    r.lightmapIndex = -1; r.realtimeLightmapIndex = -1; r.lightmapScaleOffset = r.realtimeLightmapScaleOffset = new Vector4(1f, 1f, 0f, 0f);
                }
            }
            if (n + moved > 0) Debug.Log("FTF-BUILD mesh trim " + scene.name + ": " + n + " static renderers without unused tangents and lightmap coordinates, " + (bytes / 1e6f).ToString("0.0") + " MB less in the batches (" + corners / 1000 + "k corners); texture coordinates of " + moved + " meshes brought near 0, largest 16-bit error " + worst.ToString("0.000") + " -> " + left.ToString("0.000"));
        }

        /// <summary>The largest error that 16 bits make in these coordinates.</summary>
        internal static float Error(Vector2[] uv) { float e = 0f; var h = Rounded(uv); for (int i = 0; i < uv.Length; i++) e = Mathf.Max(e, Mathf.Max(Mathf.Abs(uv[i].x - h[i].x), Mathf.Abs(uv[i].y - h[i].y))); return e; }

        internal static Mesh Copy(Mesh m, Drop d)
        {
            var c = Object.Instantiate(m); c.name = m.name;
            if ((d & Drop.Tangents) != 0) c.tangents = null;
            if ((d & Drop.Lightmap) != 0) c.uv2 = null;
            return c;
        }
    }
}
