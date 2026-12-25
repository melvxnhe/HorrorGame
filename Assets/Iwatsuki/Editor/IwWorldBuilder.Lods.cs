// IwWorldBuilder.Lods.cs  -  things with levels of detail inside a world chunk: poles, wall sections, road pieces (phase AQ; WORLD.md "Levels of detail in a chunk").
// THE RULE   one empty per thing, and under it only the meshes of this one thing (assetlib.lod_group makes it):
//              Streets_Poles_017                 empty, at the origin; the name begins with the name of the chunk, so that every table by prefix goes on working
//              Streets_Poles_017_LOD0            what one sees near: the only level that hides what is behind it and that light sources are read from
//              Streets_Poles_017_LOD1, _LOD2     fewer triangles, same place, same materials (fewer are welcome); none left out
//              Streets_Poles_017_COL             may be missing: a low, closed mesh that one bumps into. Its material says how a step on it sounds. Never drawn
//            A thing without levels may have a collider mesh too: X and X_COL beside each other.
// Here: the switch distances (LodRows, metres from the edge of the thing to the eye), the colliders, half the light texels per level. Every level has a lightmap of
// its own: Unity's baker lets a lower level see only itself of its own thing, so LOD0 throws no shadow on LOD1.
// Unity's importer makes one LODGroup per parent from the same names. If two things lie under one parent it would switch them together: that is a FAIL of the build.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string ColliderSuffix = "_COL";
        static readonly Regex LodName = new Regex(@"^(.+)_LOD(\d)$");

        /// <summary>First match by the beginning of the thing's name, then of the chunk's. to = metres from the edge of the thing (seen from above) where LOD1, LOD2, ... take over;
        /// end = where the thing leaves the picture, 0 = never. A family adds its row here.</summary>
        sealed class LodRow { public string name; public float[] to; public float end; }
        static readonly LodRow[] LodRows =
        {
            new LodRow { name = "Streets_Poles", to = new[] { 16f, 45f, 90f } },
            new LodRow { name = "Streets_Lamps", to = new[] { 16f, 45f, 90f } },
            new LodRow { name = "Streets_Walls", to = new[] { 12f, 35f, 80f } },
            new LodRow { name = "Streets_Roads", to = new[] { 10f, 28f, 70f } },
            new LodRow { name = "Streets_Edges", to = new[] { 10f, 28f, 70f }, end = EndsNearMetres },
            new LodRow { name = "", to = new[] { 14f, 40f, 90f } },
        };

        /// <summary>Level of detail that a mesh is by its name, -1 = it has none.</summary>
        public static int LodLevel(string mesh) { var m = LodName.Match(mesh); return m.Success ? m.Groups[2].Value[0] - '0' : -1; }
        /// <summary>LOD1 and lower: nobody reads light sources, ground heights or cloth from it.</summary>
        public static bool IsLowLevel(string mesh) { return LodLevel(mesh) > 0; }
        public static bool IsColliderMesh(string mesh) { return mesh.EndsWith(ColliderSuffix, StringComparison.Ordinal); }
        static string ThingOf(string mesh) { var m = LodName.Match(mesh); return m.Success ? m.Groups[1].Value : IsColliderMesh(mesh) ? mesh.Substring(0, mesh.Length - ColliderSuffix.Length) : mesh; }
        /// <summary>Texels per metre of a level, as a share of what the thing has near.</summary>
        static float LodTexels(string mesh) { return Mathf.Pow(0.5f, Mathf.Max(LodLevel(mesh), 0)); }

        /// <summary>Everything that has to be right about the levels of one chunk; empty = nothing to say. things = how many there are.</summary>
        public static List<string> LodProblems(Transform chunk, out int things)
        {
            var bad = new List<string>(); things = 0;
            foreach (var g in chunk.GetComponentsInChildren<MeshRenderer>(true).Where(r => LodLevel(r.name) >= 0).GroupBy(r => r.transform.parent))
            {
                things++;
                var names = g.Select(r => ThingOf(r.name)).Distinct().ToList(); var levels = g.Select(r => LodLevel(r.name)).OrderBy(i => i).ToList(); var lg = g.Key.GetComponent<LODGroup>();
                if (names.Count > 1) bad.Add(names[0] + " and " + (names.Count - 1) + " more things lie under one parent (" + g.Key.name + "): each needs an empty of its own");
                else if (!levels.SequenceEqual(Enumerable.Range(0, levels.Count)) || levels.Count < 2) bad.Add(names[0] + " has the levels " + string.Join(", ", levels.Select(i => i.ToString()).ToArray()) + ": 0, 1, ... each once, at least two");
                else if (lg == null || lg.lodCount != levels.Count || !lg.GetLODs().Select((l, i) => l.renderers.Length > 0 && l.renderers.All(r => r != null && LodLevel(r.name) == i || r != null && LodLevel(r.name) < 0)).All(q => q)) bad.Add(names[0] + " has no LODGroup with its levels");
            }
            foreach (var r in chunk.GetComponentsInChildren<MeshRenderer>(true)) if (IsColliderMesh(r.name)) bad.Add(r.name + " is drawn");
            return bad;
        }

        /// <summary>Switch distances of every thing with levels. Called by SetChunkPerf: in every world build and by PatchPerfBatch. Returns whether anything changed.</summary>
        static bool SetChunkLods(string chunk, GameObject inst)
        {
            bool changed = false;
            foreach (var g in inst.GetComponentsInChildren<MeshRenderer>(true).Where(r => LodLevel(r.name) >= 0).GroupBy(r => r.transform.parent).ToList())
            {
                var lg = g.Key.GetComponent<LODGroup>();
                var byLevel = g.OrderBy(r => LodLevel(r.name)).ToList(); int n = byLevel.Count;
                if (g.Select(r => ThingOf(r.name)).Distinct().Count() > 1 || n < 2 || !byLevel.Select(r => LodLevel(r.name)).SequenceEqual(Enumerable.Range(0, n)))
                {
                    if (lg != null) UnityEngine.Object.DestroyImmediate(lg);                       // LodProblems says it; until then the near level shows, alone
                    foreach (var r in byLevel) if (LodLevel(r.name) > 0 && r.enabled) { r.enabled = false; Record(r); }
                    changed = true; continue;
                }
                string thing = ThingOf(byLevel[0].name);
                var row = LodRows.First(q => thing.StartsWith(q.name, StringComparison.Ordinal) || chunk.StartsWith(q.name, StringComparison.Ordinal));
                bool fresh = lg == null; if (fresh) lg = g.Key.gameObject.AddComponent<LODGroup>();
                var old = lg.GetLODs();
                var now = byLevel.Select((r, i) => new LOD(0.5f / (i + 1), new Renderer[] { r })).ToArray();
                lg.SetLODs(now); lg.RecalculateBounds();
                var e = byLevel[0].bounds.extents; float reach = new Vector2(e.x, e.z).magnitude, last = 1f;
                for (int i = 0; i < n; i++)
                {
                    float metres = i == n - 1 ? row.end : row.to[Mathf.Min(i, row.to.Length - 1)];
                    float h = metres > 0f ? HeightAt(lg, metres + reach) : 0f;                      // the group measures from the middle of the thing
                    now[i].screenRelativeTransitionHeight = last = Mathf.Min(h, last * 0.97f);
                }
                lg.fadeMode = LODFadeMode.None; lg.SetLODs(now);
                if (fresh || old.Length != n || Enumerable.Range(0, n).Any(i => Mathf.Abs(old[i].screenRelativeTransitionHeight - now[i].screenRelativeTransitionHeight) > 0.001f || !old[i].renderers.SequenceEqual(now[i].renderers))) { Record(lg); changed = true; }
            }
            return changed;
        }

        static void AddCollider(Result res, MeshFilter mf, Dictionary<string, int> surfaces)
        {
            var mc = mf.GetComponent<MeshCollider>(); if (mc == null) mc = mf.gameObject.AddComponent<MeshCollider>();     // no "??": Unity fake-null
            mc.sharedMesh = mf.sharedMesh;
            string surface = SurfaceOf(res, mf);
            mc.sharedMaterial = SurfaceMaterial(surface);
            if (surfaces != null) { int c; surfaces.TryGetValue(surface, out c); surfaces[surface] = c + 1; }
            res.meshColliders++;
        }

        /// <summary>The meshes X_COL become colliders and are never drawn: their renderers go before the flags and the light texels are set.</summary>
        static void TakeColliderMeshes(Result res, GameObject inst, Dictionary<string, int> surfaces)
        {
            foreach (var mf in inst.GetComponentsInChildren<MeshFilter>(true).Where(mf => mf.sharedMesh != null && IsColliderMesh(mf.name) && mf.GetComponent<MeshRenderer>() != null).ToList())
            {
                AddCollider(res, mf, surfaces); UnityEngine.Object.DestroyImmediate(mf.GetComponent<MeshRenderer>());
            }
        }

        /// <summary>A collider for every other mesh of a chunk: not for wires and leaves, not for LOD1 and lower, not for a thing that has its X_COL. Footstep surface by material.</summary>
        static void SetChunkColliders(Result res, string chunk, GameObject inst, Dictionary<string, int> surfaces)
        {
            var all = inst.GetComponentsInChildren<MeshFilter>(true).Where(mf => mf.sharedMesh != null).ToList();
            Func<MeshFilter, string> place = mf => mf.transform.parent.GetInstanceID() + "/" + ThingOf(mf.name);
            var has = new HashSet<string>(all.Where(mf => IsColliderMesh(mf.name)).Select(place));
            foreach (var mf in all)
            {
                if (mf.GetComponent<MeshRenderer>() == null) continue;
                res.chunkRenderers++;
                if (IwEditorUtil.NameHasAny(mf.name, IwWorldConfig.NoColliderTokens) || IwEditorUtil.NameHasAny(chunk, IwWorldConfig.NoColliderTokens)) continue;
                if (!IsLowLevel(mf.name) && !has.Contains(place(mf))) AddCollider(res, mf, surfaces);
            }
        }

        /// <summary>One world chunk under its wrapper: materials, colliders, flags, light texels, levels.</summary>
        static GameObject PutChunk(Result res, string name, GameObject model, Transform wrap, Dictionary<string, int> surfaces)
        {
            var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap);
            AssignMaterials(res, inst);
            TakeColliderMeshes(res, inst, surfaces);
            SetStatic(inst, true, 1f);
            SetChunkPerf(name, inst);
            SetPlantLight(name, inst);
            SetChunkColliders(res, name, inst, surfaces);
            int things; var bad = LodProblems(inst.transform, out things);
            if (things > 0 || bad.Count > 0) Check(res, name + ": things with levels of detail", bad.Count == 0, things + " things" + (bad.Count > 0 ? "; " + string.Join("; ", bad.Take(6).ToArray()) : ""));
            return inst;
        }
    }
}
