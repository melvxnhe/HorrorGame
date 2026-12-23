// IwMeshTrim.cs  -  static meshes of a player without the vertex data nobody reads (FR-426). Static batching copies every house and every prop of a town
// into batches, 260 MB per scene: more than half of what a town loads. Each corner carries a tangent (8 bytes), which only a normal map needs, and
// lightmap coordinates (8 bytes), which only a renderer with a lightmap needs. Nearly half of the corners have no use for the one, more than half none
// for the other. While a player is built, such a renderer gets a copy of its mesh without them; static batching comes after and leaves the copy out.
// Never in a scene file: a light bake needs both. IwWorldCapture -iwShadowMerge does it in the open scene, to compare pictures.
// A thing that finds no partner of its kind any more is not batched. It then takes its light probe where the Editor does, in the middle of the turned box of
// its mesh, and not of a box drawn round its corners: 3 cm that show at one van between light and dark (3 to 7 of 255).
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
        /// coordinates itself. A renderer with any other shader keeps all it has. IwWorldValidate reads the sources of these shaders again.</summary>
        public static readonly Dictionary<string, bool> Shaders = new Dictionary<string, bool>
        {
            { "Standard", true }, { "IW/Town", true }, { "IW/Interior", true }, { "Iwatsuki/Paint", true },
            { "IW/Foliage", false }, { "Iwatsuki/Window", false }, { "Iwatsuki/Clear Glass", false }, { "Iwatsuki/Shop Room", false }, { "Iwatsuki/Shop Pane", false },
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

        public static void Trim(Scene scene)
        {
            var copies = new Dictionary<(Mesh, Drop), Mesh>(); long corners = 0, bytes = 0; int n = 0;
            foreach (var r in scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(true)))
            {
                var d = Unused(r); var f = r.GetComponent<MeshFilter>(); if (f != null && f.sharedMesh != null) corners += f.sharedMesh.vertexCount;
                if (d == Drop.None) continue;
                Mesh c; if (!copies.TryGetValue((f.sharedMesh, d), out c)) copies[(f.sharedMesh, d)] = c = Copy(f.sharedMesh, d);
                bytes += c.vertexCount * (((d & Drop.Tangents) != 0 ? 8L : 0L) + ((d & Drop.Lightmap) != 0 ? 8L : 0L)); f.sharedMesh = c; n++;
                if ((d & Drop.Lightmap) != 0)                                                        // lit by probes, but it took part in the bake (index 65534): static batching would write empty coordinates for it
                {
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, GameObjectUtility.GetStaticEditorFlags(r.gameObject) & ~StaticEditorFlags.ContributeGI);
                    r.lightmapIndex = -1; r.realtimeLightmapIndex = -1; r.lightmapScaleOffset = r.realtimeLightmapScaleOffset = new Vector4(1f, 1f, 0f, 0f);
                }
            }
            if (n > 0) Debug.Log("FTF-BUILD mesh trim " + scene.name + ": " + n + " static renderers without unused tangents and lightmap coordinates, " + (bytes / 1e6f).ToString("0.0") + " MB less in the batches (" + corners / 1000 + "k corners)");
        }

        internal static Mesh Copy(Mesh m, Drop d)
        {
            var c = Object.Instantiate(m); c.name = m.name;
            if ((d & Drop.Tangents) != 0) c.tangents = null;
            if ((d & Drop.Lightmap) != 0) c.uv2 = null;
            return c;
        }
    }
}
