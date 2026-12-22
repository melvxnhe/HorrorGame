// IwWorldBuilder.LightmapScale.cs  -  where the lightmap texels go (graphics loop r1, ST-3 / LI-14; DECISIONS FR-182, replaces the flat
// 1.5 texels per metre and backdrop x0.35 of W8). Before: a third of a page lay on the field under the town, which nobody sees, and the road
// under the player's feet had 1.5 texels per metre. Now the density goes by what a mesh is and how far it lies from where the player walks.
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>Texels per metre by chunk: object or file name prefix, then the density within NearRoute / MidRoute metres of a walk route and beyond.
        /// First match wins.</summary>
        static readonly KeyValuePair<string, float[]>[] TexelTable =
        {
            Row("Streets_GroundBase", 0.15f, 0.15f, 0.15f),             // the field under everything: visible in slits only
            Row("Streets_Backdrop", 0.5f, 0.5f, 0.5f),
            Row("Bldg_Backdrop", 0.5f, 0.5f, 0.5f),
            Row("Streets_Railway", 1.5f, 0.75f, 0.4f),
            Row("Streets_Markings", 3f, 3f, 2f),                        // same light as the road under it: near its density
            Row("Streets_Roads_", 4f, 3f, 2f),
            Row("Streets_Edges", 3f, 2f, 1f),
            Row("Streets_Ground_Lots", 4f, 2f, 0.75f),
            Row("Nature_Ground", 3f, 1.5f, 0.75f),
            Row("Streets_Walls", 4f, 2.5f, 1f),
            Row("Nature_Mound", 2f, 1.5f, 1f),
            Row("Bldg_", 3f, 1.5f, 0.75f),
        };
        const float NearRoute = 12f, MidRoute = 30f;

        /// <summary>Overhead lines: a few black pixels each; one probe does. Leaf cards: they filled 40 % of the first page with charts of one texel
        /// (probe volumes: IwWorldBuilder.Plants.cs).</summary>
        static readonly string[] ProbeLitChunks = { "Streets_Wires", "Streets_Railway_Wires", "Nature_MoundTrees", "Nature_Weeds" };

        static KeyValuePair<string, float[]> Row(string prefix, float near, float mid, float far) { return new KeyValuePair<string, float[]>(prefix, new[] { near, mid, far }); }
        static List<List<Vector2>> routes;

        /// <summary>Sets receiver and density of every renderer of a lightmapped chunk. Called by SetStatic, so a chunk put back later gets the same.</summary>
        static void SetLightmapScale(GameObject chunk)
        {
            if (routes == null) { routes = new List<List<Vector2>>(); foreach (var r in IwLayout.Load().WalkRoutes()) routes.Add(r.Value); }
            foreach (var mr in chunk.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (Array.Exists(ProbeLitChunks, p => mr.name.StartsWith(p, StringComparison.Ordinal))) { mr.receiveGI = ReceiveGI.LightProbes; continue; }
                float t = TexelsPerMetre(mr.name, mr.bounds); if (t <= 0f) t = TexelsPerMetre(chunk.name, mr.bounds);        // buildings are named by their id
                if (t <= 0f) continue;
                var so = new SerializedObject(mr); so.FindProperty("m_ScaleInLightmap").floatValue = t / IwWorldConfig.LightmapResolution; so.ApplyModifiedPropertiesWithoutUndo();
            }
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
