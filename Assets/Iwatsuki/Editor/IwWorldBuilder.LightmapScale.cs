// IwWorldBuilder.LightmapScale.cs  -  where the lightmap texels go (graphics loop r1, ST-3 / LI-14; DECISIONS FR-182, replaces the flat
// 1.5 texels per metre and backdrop x0.35 of W8). Before: a third of a page lay on the field under the town, which nobody sees, and the road
// under the player's feet had 1.5 texels per metre. Now the density goes by what a mesh is and how far it lies from where the player walks.
using System;
using System.Collections.Generic;
using Unity.Collections;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>Texels per metre by chunk: object or file name prefix, then the density within NearRoute / MidRoute metres of a walk route and beyond.
        /// First match wins. These are true densities on the face of a wall or road (PageFactor).</summary>
        static readonly KeyValuePair<string, float[]>[] TexelTable =
        {
            Row("Streets_GroundBase", 0.15f, 0.15f, 0.15f),             // the field under everything; where it shows beside a street, Streets_Ground_Lots_strip lies on it
            Row("Streets_Backdrop", 0.5f, 0.5f, 0.5f),
            Row("Bldg_Backdrop", 0.4f, 0.4f, 0.4f),
            Row("Streets_Railway", 1.5f, 0.75f, 0.4f),
            Row("Streets_Markings", 2.5f, 2.5f, 1.5f),                  // same light as the road under it: near its density
            Row("Streets_Roads_", 3.5f, 2.5f, 1.5f),
            Row("Streets_Edges", 2.5f, 1.5f, 0.75f),
            Row("Streets_Ground_Lots_strip", 2.5f, 2f, 2f),             // 0.5-2 m between pavement and house, where the shop light falls (FR-230): never under one texel per strip
            Row("Streets_Ground_Lots", 3.5f, 1.75f, 0.6f),
            Row("Nature_Ground", 2.5f, 1.25f, 0.6f),
            Row("Streets_Walls", 3f, 2f, 0.75f),
            Row("Streets_Poles", 1.5f, 1.5f, 0.75f),                    // shafts: tall, thin charts with wide gaps between them; without a row nothing made up for the gaps and a shaft got one texel per 2 m (FR-648)
            Row("Streets_Lamps", 1.5f, 1.5f, 0.75f),
            Row("Nature_Shrine", 10f, 10f, 10f),                        // steps, stones, hall: 150 m2 that are looked at from a metre away (FR-340)
            Row("Nature_Mound", 3f, 2f, 0.75f),
            Row("Bldg_", 2.5f, 1.25f, 0.6f),
        };
        const float NearRoute = 12f, MidRoute = 30f;

        /// <summary>Overhead lines: a few black pixels each; one probe does. Leaf cards: they filled 40 % of the first page with charts of one texel
        /// (probe volumes: IwWorldBuilder.Plants.cs).</summary>
        static readonly string[] ProbeLitChunks = { "Streets_Wires", "Streets_Railway_Wires", "Nature_MoundTrees", "Nature_Weeds" };

        static KeyValuePair<string, float[]> Row(string prefix, float near, float mid, float far) { return new KeyValuePair<string, float[]>(prefix, new[] { near, mid, far }); }
        static List<List<Vector2>> routes;

        const string FittingsChunk = "Light_Fittings";                                // the small lamps of FR-292

        /// <summary>The light of a small lamp sits inside its own fitting, and that is no part of the bake: with shadow casting off alone the baker still stops the light at the paper.</summary>
        static void OutOfTheBake(MeshRenderer mr)
        {
            mr.receiveGI = ReceiveGI.LightProbes; mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            GameObjectUtility.SetStaticEditorFlags(mr.gameObject, GameObjectUtility.GetStaticEditorFlags(mr.gameObject) & ~StaticEditorFlags.ContributeGI);
        }

        /// <summary>Sets receiver and density of every renderer of a lightmapped chunk. Called by SetStatic, so a chunk put back later gets the same.</summary>
        static void SetLightmapScale(GameObject chunk)
        {
            if (routes == null) { routes = new List<List<Vector2>>(); foreach (var r in IwLayout.Load().WalkRoutes()) routes.Add(r.Value); }
            double sum = 0;
            foreach (var mr in chunk.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (Array.Exists(ProbeLitChunks, p => mr.name.StartsWith(p, StringComparison.Ordinal))) { mr.receiveGI = ReceiveGI.LightProbes; continue; }
                if (mr.name.StartsWith(FittingsChunk, StringComparison.Ordinal)) { OutOfTheBake(mr); continue; }
                float t = TexelsPerMetre(mr.name, mr.bounds); if (t <= 0f) t = TexelsPerMetre(chunk.name, mr.bounds);        // buildings are named by their id
                if (t <= 0f && IsLowLevel(mr.name)) t = IwWorldConfig.LightmapResolution;
                if (t <= 0f) continue;
                t *= LodTexels(mr.name);                                                  // LOD1 half, LOD2 a quarter of the texels per metre (IwWorldBuilder.Lods.cs)
                float metres; t *= PageFactor(mr, out metres); sum += t * t * metres;
                var so = new SerializedObject(mr); so.FindProperty("m_ScaleInLightmap").floatValue = t / IwWorldConfig.LightmapResolution; so.ApplyModifiedPropertiesWithoutUndo();
            }
            if (sum > 0) Debug.Log("FTF-BUILD lightmap density " + chunk.name + ": " + (sum / 1000).ToString("F0") + " k texels wanted");
        }

        /// <summary>The baker gives a renderer as many texels as its surface has square metres, and stretches its UV rectangle over them: gaps, thin parts
        /// without texels and charts at half scale all lower the density. This is the factor that brings it back: sqrt(rectangle / surface).</summary>
        static float PageFactor(MeshRenderer mr, out float metres)
        {
            metres = 0f; var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) return 1f;
            using (var all = MeshUtility.AcquireReadOnlyMeshData(mf.sharedMesh))
            {
                var d = all[0]; if (!d.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord1)) return 1f;
                var p = new NativeArray<Vector3>(d.vertexCount, Allocator.Temp); d.GetVertices(p); var uv = new NativeArray<Vector2>(d.vertexCount, Allocator.Temp); d.GetUVs(1, uv);
                var m = mr.transform.localToWorldMatrix; Vector2 lo = Vector2.one * 1e9f, hi = -lo; var faces = new List<Vector2>();       // m2 per UV square, m2
                for (int s = 0; s < d.subMeshCount; s++)
                {
                    var ix = new NativeArray<int>(d.GetSubMesh(s).indexCount, Allocator.Temp); d.GetIndices(ix, s);
                    for (int i = 0; i + 2 < ix.Length; i += 3)
                    {
                        Vector3 a = p[ix[i]]; float w = Vector3.Cross(m.MultiplyVector(p[ix[i + 1]] - a), m.MultiplyVector(p[ix[i + 2]] - a)).magnitude * 0.5f; metres += w;
                        Vector2 q = uv[ix[i]], e = uv[ix[i + 1]] - q, g = uv[ix[i + 2]] - q; float u = Mathf.Abs(e.x * g.y - e.y * g.x) * 0.5f;
                        lo = Vector2.Min(lo, Vector2.Min(q, Vector2.Min(uv[ix[i + 1]], uv[ix[i + 2]]))); hi = Vector2.Max(hi, Vector2.Max(q, Vector2.Max(uv[ix[i + 1]], uv[ix[i + 2]])));
                        if (u > 1e-9f && w > 0.01f) faces.Add(new Vector2(w / u, w));
                    }
                    ix.Dispose();
                }
                p.Dispose(); uv.Dispose(); if (faces.Count == 0 || metres <= 0f) return 1f;
                // charts at full scale have the fewest square metres per UV square; roofs and slopes have more
                faces.Sort((x, y) => x.x.CompareTo(y.x)); float total = 0f, run = 0f, unit = faces[0].x; foreach (var f in faces) total += f.y;
                foreach (var f in faces) { run += f.y; unit = f.x; if (run > 0.1f * total) break; }
                return Mathf.Clamp(Mathf.Sqrt(unit * (hi.x - lo.x) * (hi.y - lo.y) / metres), 0.25f, 4f);
            }
        }

        /// <summary>Texels per metre of a file beside a walk route; IwLightmapUv takes the gap between two charts from it.</summary>
        public static float NearDensity(string file)
        {
            foreach (var row in TexelTable) if (file.StartsWith(row.Key, StringComparison.Ordinal)) return row.Value[0];
            return IwWorldConfig.LightmapResolution;
        }

        /// <summary>0 = not in the table (the scene's resolution holds).</summary>
        public static float TexelsPerMetre(string name, Bounds b)
        {
            foreach (var row in TexelTable)
            {
                if (!name.StartsWith(row.Key, StringComparison.Ordinal)) continue;
                float d = float.MaxValue;
                foreach (var r in routes) for (int i = 1; i < r.Count; i++) d = Mathf.Min(d, DistanceToBounds(r[i - 1], r[i], b));
                return row.Value[d <= NearRoute ? 0 : d <= MidRoute ? 1 : 2];
            }
            return 0f;
        }

        /// <summary>Smallest distance of a route segment (walked in 2 m steps) to the plan rectangle of a renderer.</summary>
        static float DistanceToBounds(Vector2 a, Vector2 c, Bounds b)
        {
            float best = float.MaxValue; int n = Mathf.Max(1, Mathf.CeilToInt((c - a).magnitude / 2f));
            for (int i = 0; i <= n; i++)
            {
                var p = Vector2.Lerp(a, c, i / (float)n);
                float dx = Mathf.Max(b.min.x - p.x, 0f, p.x - b.max.x), dz = Mathf.Max(b.min.z - p.y, 0f, p.y - b.max.z);
                best = Mathf.Min(best, Mathf.Sqrt(dx * dx + dz * dz));
            }
            return best;
        }

        /// <summary>Baked ambient occlusion: the shade in corners and under eaves (FR-183). Called by ApplyLightingSettings.</summary>
        static void SetBakedOcclusion(LightingSettings ls)
        {
            ls.ao = IwWorldConfig.BakedAO; ls.aoMaxDistance = 1.5f; ls.aoExponentIndirect = 1.2f; ls.aoExponentDirect = 0.4f;
        }
    }
}
