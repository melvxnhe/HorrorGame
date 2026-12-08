// IwWorldBuilder.Kit.cs  -  kit prefabs (one per Assets/Iwatsuki/Art/Kit/<piece>.fbx), layout.props, layout.vegetation, boundaries, night emissives.
// Kit prefab = root (yaw of the instance) -> "Model" (axis wrapper, WORLD.md) -> the FBX model; materials replaced by the registry ones; static,
// probe-lit (receive GI from light probes, contribute GI); Prop_* get a BoxCollider from their bounds. Prefabs live in Assets/Iwatsuki/Generated/Kit
// and are rewritten on every build (GUIDs kept). Instance root yaw = facing - 180, so the model's total yaw = facing (kit front = Blender -Y).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public class KitInfo { public string name; public GameObject prefab; public Bounds bounds; }

        static string KitPrefabPath(string kit) { return IwWorldConfig.KitPrefabDir + "/" + kit + ".prefab"; }

        static Dictionary<string, KitInfo> BuildKitPrefabs(Result res)
        {
            var info = new Dictionary<string, KitInfo>(StringComparer.Ordinal);
            foreach (var f in Fbxs(IwWorldConfig.KitArtDir))
            {
                string kit = Path.GetFileNameWithoutExtension(f);
                if (kit == Path.GetFileNameWithoutExtension(IwWorldConfig.AxisProbePath)) continue;
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(f);
                if (model == null) { Warn(res, "kit " + f + " did not import"); continue; }
                var root = new GameObject(kit);
                var wrap = Wrapper("Model", root.transform);
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap);
                AssignMaterials(res, inst);
                SetStatic(root, false, 1f);
                var b = LocalBounds(root);
                if (kit.StartsWith("Prop_", StringComparison.Ordinal) && b.size.sqrMagnitude > 1e-6f)
                {
                    var bc = root.AddComponent<BoxCollider>();
                    bc.center = b.center; bc.size = Vector3.Max(b.size, new Vector3(0.05f, 0.05f, 0.05f));
                }
                var prefab = PrefabUtility.SaveAsPrefabAsset(root, KitPrefabPath(kit));
                UnityEngine.Object.DestroyImmediate(root);
                if (prefab == null) { Warn(res, "kit prefab not saved: " + KitPrefabPath(kit)); continue; }
                info[kit] = new KitInfo { name = kit, prefab = prefab, bounds = b };
            }
            Debug.Log("FTF-BUILD kit prefabs: " + info.Count + " in " + IwWorldConfig.KitPrefabDir);
            return info;
        }

        /// <summary>Bounds of every renderer under `root`, in root space (root at the origin, unrotated, while this runs).</summary>
        static Bounds LocalBounds(GameObject root)
        {
            var rs = root.GetComponentsInChildren<Renderer>(true);
            if (rs.Length == 0) return new Bounds(Vector3.zero, Vector3.zero);
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            var m = root.transform.worldToLocalMatrix;
            var lb = new Bounds(m.MultiplyPoint3x4(b.center), Vector3.zero);
            foreach (var c in Corners(b)) lb.Encapsulate(m.MultiplyPoint3x4(c));
            return lb;
        }

        static IEnumerable<Vector3> Corners(Bounds b)
        {
            for (int i = 0; i < 8; i++)
                yield return new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z);
        }

        /// <summary>Kit for a name: exact <name>, else variants <name>_* chosen by variant index.</summary>
        static KitInfo FindKit(Dictionary<string, KitInfo> kits, string name, int variant)
        {
            KitInfo k;
            if (kits.TryGetValue(name, out k)) return k;
            var vars = kits.Keys.Where(n => n.StartsWith(name + "_", StringComparison.Ordinal)).OrderBy(n => n, StringComparer.Ordinal).ToList();
            return vars.Count > 0 ? kits[vars[Math.Abs(variant) % vars.Count]] : null;
        }

        static GameObject Place(KitInfo k, Transform parent, string id, Vector3 pos, float facing, Vector3 scale)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(k.prefab, parent);
            go.name = id;
            go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, IwWorldConfig.KitRootYaw(facing), 0f));
            go.transform.localScale = scale;
            return go;
        }

        // ------------------------------------------------------------------ 3. props

        static void BuildKit(Result res, Transform world, IwLayout L, Dictionary<string, KitInfo> kits)
        {
            var root = new GameObject("Kit").transform; root.SetParent(world, false);
            foreach (var p in L.props)
            {
                var k = FindKit(kits, p.kit, p.variant);
                if (k == null) { res.missingKits.Add(p.kit); continue; }
                Place(k, root, p.id, p.pos, p.facing, Vector3.one);
                res.kitInstances++;
            }
            int distinct = L.props.Select(p => p.kit).Distinct().Count();
            Debug.Log("FTF-BUILD props: " + res.kitInstances + " of " + L.props.Count + " placed; " + res.missingKits.Distinct().Count() + " of " + distinct + " kit names have no FBX yet");
        }

        // ------------------------------------------------------------------ 4. vegetation

        /// <summary>Every string anywhere in nature_baked_ids.json (keys and values): the format is the nature owner's; ids are unique (layout).</summary>
        static HashSet<string> BakedVegetationIds()
        {
            var set = new HashSet<string>(StringComparer.Ordinal);
            if (!File.Exists(IwWorldConfig.NatureBakedIdsPath)) return set;
            Action<object> walk = null;
            walk = o =>
            {
                if (o is string) set.Add((string)o);
                else if (o is List<object>) foreach (var x in (List<object>)o) walk(x);
                else if (o is Dictionary<string, object>) foreach (var kv in (Dictionary<string, object>)o) { set.Add(kv.Key); walk(kv.Value); }
            };
            try { walk(IwJson.Parse(File.ReadAllText(IwWorldConfig.NatureBakedIdsPath))); }
            catch (Exception e) { Debug.LogWarning("FTF-CHECK WARN " + IwWorldConfig.NatureBakedIdsPath + " unreadable: " + e.Message); }
            return set;
        }

        static string Norm(string s) { return (s ?? "").ToLowerInvariant().Replace("_", "").Replace("-", ""); }

        static KitInfo FindTree(Dictionary<string, KitInfo> kits, IwLayout.Veg v)
        {
            if (!string.IsNullOrEmpty(v.kit)) { var k = FindKit(kits, v.kit, v.variant); if (k != null) return k; }
            var trees = kits.Keys.Where(n => n.StartsWith("Tree_", StringComparison.Ordinal)).OrderBy(n => n, StringComparer.Ordinal).ToList();
            var row = IwWorldConfig.VegetationKeywords.FirstOrDefault(r => r[0] == v.kind);
            var keys = row != null ? row.Skip(1) : new[] { Norm(v.kind) };
            foreach (var key in keys)
            {
                var hits = trees.Where(n => Norm(n.Substring(5)).Contains(Norm(key))).ToList();
                if (hits.Count > 0) return kits[hits[Math.Abs(v.variant) % hits.Count]];
            }
            return null;
        }

        static void BuildVegetation(Result res, Transform world, IwLayout L, Dictionary<string, KitInfo> kits)
        {
            var root = new GameObject("Vegetation").transform; root.SetParent(world, false);
            var baked = BakedVegetationIds();
            var missingKinds = new HashSet<string>();
            foreach (var v in L.vegetation)
            {
                if (baked.Contains(v.id)) { res.vegSkipped++; continue; }
                var k = FindTree(kits, v);
                if (k == null) { missingKinds.Add(v.kind); continue; }
                // scale = layout height / model height (nature_README.md); spread kinds also match 2 x radius in x / z
                float mh = Mathf.Max(k.bounds.size.y, 0.01f), mw = Mathf.Max(Mathf.Max(k.bounds.size.x, k.bounds.size.z), 0.01f);
                float sy = v.height > 0f ? v.height / mh : 1f;
                float sxz = IwWorldConfig.SpreadKinds.Contains(v.kind) && v.radius > 0f ? 2f * v.radius / mw : sy;
                var go = Place(k, root, v.id, new Vector3(v.pos.x, 0f, v.pos.y), v.facing, new Vector3(sxz, sy, sxz));
                if (!IwWorldConfig.NoColliderKinds.Contains(v.kind))
                {
                    if (IwWorldConfig.TrunkKinds.Contains(v.kind))
                    {   // trunk only: walk under the crown. Collider sizes are in world metres: undo the instance scale.
                        var cap = go.AddComponent<CapsuleCollider>();
                        cap.radius = 0.2f / Mathf.Max(sxz, 1e-3f); cap.height = 2.2f / Mathf.Max(sy, 1e-3f); cap.center = new Vector3(0f, 1.1f / Mathf.Max(sy, 1e-3f), 0f);
                        cap.direction = 1;
                    }
                    else
                    {
                        var bc = go.AddComponent<BoxCollider>(); bc.center = k.bounds.center; bc.size = k.bounds.size;
                    }
                }
                res.vegInstances++;
            }
            if (missingKinds.Count > 0) Warn(res, "no Tree_* kit for vegetation kinds: " + string.Join(", ", missingKinds.OrderBy(x => x).ToArray()));
            Debug.Log("FTF-BUILD vegetation: " + res.vegInstances + " placed, " + res.vegSkipped + " skipped (nature_baked_ids.json), " + (L.vegetation.Count - res.vegInstances - res.vegSkipped) + " without a kit");
        }

        // ------------------------------------------------------------------ 5. boundaries + safety floor

        public const float BoundaryThickness = 0.3f;

        static void BuildBoundaries(Result res, Transform world, IwLayout L)
        {
            var root = new GameObject("Boundaries").transform; root.SetParent(world, false);
            foreach (var b in L.boundaries)
            {
                var g = new GameObject(b.id + "_" + b.kind).transform; g.SetParent(root, false);
                float h = Mathf.Max(b.height, 1.8f);                       // never lower than a person (the rail fence note asks for 1.8 m)
                for (int i = 1; i < b.polyline.Count; i++)
                {
                    Vector2 a = b.polyline[i - 1], c = b.polyline[i]; float len = Vector2.Distance(a, c); if (len < 0.05f) continue;
                    var seg = new GameObject("Seg" + i.ToString("000"));
                    seg.transform.SetParent(g, false);
                    seg.transform.SetPositionAndRotation(new Vector3((a.x + c.x) * 0.5f, h * 0.5f, (a.y + c.y) * 0.5f), Quaternion.Euler(0f, Mathf.Atan2(c.x - a.x, c.y - a.y) * Mathf.Rad2Deg, 0f));
                    var bc = seg.AddComponent<BoxCollider>(); bc.size = new Vector3(BoundaryThickness, h, len + BoundaryThickness);
                    res.boundarySegments++;
                }
            }
            // safety floor: catches the walker where a chunk has a gap or is not delivered yet (W§1: the world is flat)
            var floor = new GameObject("SafetyGround"); floor.transform.SetParent(root, false);
            var w = L.world; var fc = floor.AddComponent<BoxCollider>();
            floor.transform.position = new Vector3(w.center.x, IwWorldConfig.SafetyGroundTop - 0.5f, w.center.y);
            fc.size = new Vector3(w.width, 1f, w.height);
            fc.sharedMaterial = SurfaceMaterial(IwWorldConfig.DefaultSurface);
            Debug.Log("FTF-BUILD boundaries: " + L.boundaries.Count + " polylines, " + res.boundarySegments + " box segments; safety floor " + F(w.width) + " x " + F(w.height) + " m, top y " + F(IwWorldConfig.SafetyGroundTop));
        }

        // ------------------------------------------------------------------ 7. night-only emissives

        static Iwatsuki.IwNightEmissives BuildNightEmissives(Result res, Transform world, IwTimeSet ts)
        {
            var em = world.gameObject.AddComponent<Iwatsuki.IwNightEmissives>();
            foreach (var r in world.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    string n = IwMaterialBuilder.CleanName(mats[i].name);
                    if (n.EndsWith(IwMaterialBuilder.NightSuffix, StringComparison.Ordinal)) n = n.Substring(0, n.Length - IwMaterialBuilder.NightSuffix.Length);
                    var night = RegistryMaterial(n + IwMaterialBuilder.NightSuffix); if (night == null) continue;
                    var eve = RegistryMaterial(n); if (eve == null) continue;
                    em.slots.Add(new Iwatsuki.IwNightEmissives.Slot { renderer = r, index = i, evening = eve, night = night });
                    var want = ts.night ? night : eve;
                    if (mats[i] != want) { mats[i] = want; changed = true; }
                }
                if (changed) r.sharedMaterials = mats;
            }
            Debug.Log("FTF-BUILD night-only emissive slots: " + em.slots.Count + " (" + (ts.night ? "night materials" : "evening materials") + " assigned)");
            return em;
        }
    }
}
