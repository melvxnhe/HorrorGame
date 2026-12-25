// IwWorldBuilder.Kit.cs  -  kit prefabs (one per Assets/Iwatsuki/Art/Kit/<piece>.fbx), layout.props (+ Prop_Instances.json FBX variants and material
// swaps per prop id), layout.vegetation (nature_baked_ids.json: baked ids skipped, kind_to_kit pieces, model heights), boundaries, night emissives.
// Kit prefab = root (yaw of the instance) -> "Model" (axis wrapper, WORLD.md) -> the FBX model; materials replaced by the registry ones; static,
// probe-lit (receive GI from light probes, contribute GI); Prop_* get one BoxCollider around the ground-level footprint (Prop_Colliders.json). Prefabs live in Assets/Iwatsuki/Generated/Kit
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

        /// <summary>One entry of Prop_Colliders.json (streets owner): box in kit-root space (Unity axes after the axis wrapper: x, y up, z), or none.</summary>
        public class ColliderSpec { public Vector3 center, size; public bool none; }

        /// <summary>Prop_Colliders.json -> {"colliders": {"Prop_X": {"center": [x,y,z], "size": [x,y,z]} | null}}. Missing file = empty map.</summary>
        static Dictionary<string, ColliderSpec> LoadColliderSpecs(Result res)
        {
            var map = new Dictionary<string, ColliderSpec>(StringComparer.Ordinal);
            if (!File.Exists(IwWorldConfig.PropCollidersPath)) { Warn(res, IwWorldConfig.PropCollidersPath + " missing: prop colliders = bounds clipped to the lowest " + F(IwWorldConfig.PropColliderMaxHeight) + " m"); return map; }
            Dictionary<string, object> cols;
            try { cols = J.O(J.O(IwJson.Parse(File.ReadAllText(IwWorldConfig.PropCollidersPath))), "colliders"); }
            catch (Exception e) { Warn(res, IwWorldConfig.PropCollidersPath + " unreadable: " + e.Message); return map; }
            if (cols == null) return map;
            foreach (var kv in cols)
            {
                var d = J.O(kv.Value);
                if (d == null) { map[kv.Key] = new ColliderSpec { none = true }; continue; }
                var c = J.V3(J.Get(d, "center")); var z = J.V3(J.Get(d, "size"));
                if (c == null || z == null) continue;
                map[kv.Key] = new ColliderSpec { center = c.Value, size = z.Value };
            }
            return map;
        }

        static Dictionary<string, KitInfo> BuildKitPrefabs(Result res)
        {
            var info = new Dictionary<string, KitInfo>(StringComparer.Ordinal);
            var specs = LoadColliderSpecs(res); var noSpec = new List<string>();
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
                SetKitLods(inst);
                var b = LocalBounds(root);
                SetKitLayer(root);
                SetLowAnchor(root, kit, b);
                if (kit.StartsWith("Prop_", StringComparison.Ordinal) && b.size.sqrMagnitude > 1e-6f)
                {
                    // ground-level footprint only (fix 2026-12-09): a box around the whole model put invisible walls under signal arms,
                    // mirror heads, sign heads and raised barrier arms over the lanes
                    ColliderSpec cs; Bounds cb;
                    if (specs.TryGetValue(kit, out cs)) { if (cs.none) cb = new Bounds(); else cb = new Bounds(cs.center, cs.size); }
                    else
                    {
                        noSpec.Add(kit);
                        float top = Mathf.Min(b.max.y, b.min.y + IwWorldConfig.PropColliderMaxHeight);
                        cb = new Bounds(new Vector3(b.center.x, (b.min.y + top) * 0.5f, b.center.z), new Vector3(b.size.x, top - b.min.y, b.size.z));
                    }
                    if (cb.size.sqrMagnitude > 1e-6f)
                    {
                        var bc = root.AddComponent<BoxCollider>();
                        bc.center = cb.center; bc.size = Vector3.Max(cb.size, new Vector3(0.05f, 0.05f, 0.05f));
                    }
                }
                if (IsPlantPiece(kit)) PlantPrefab(root);                                // levels, shadows, instancing (IwWorldBuilder.PlantLods.cs)
                var prefab = PrefabUtility.SaveAsPrefabAsset(root, KitPrefabPath(kit));
                UnityEngine.Object.DestroyImmediate(root);
                if (prefab == null) { Warn(res, "kit prefab not saved: " + KitPrefabPath(kit)); continue; }
                info[kit] = new KitInfo { name = kit, prefab = prefab, bounds = b };
            }
            if (noSpec.Count > 0) Warn(res, "kits without a Prop_Colliders.json entry (bounds clipped to " + F(IwWorldConfig.PropColliderMaxHeight) + " m used; overhead parts may still block): " + string.Join(", ", noSpec.ToArray()));
            Debug.Log("FTF-BUILD kit prefabs: " + info.Count + " in " + IwWorldConfig.KitPrefabDir + "; prop colliders from " + IwWorldConfig.PropCollidersPath + ": " + specs.Count + " specs");
            return info;
        }

        const float LowCentre = 0.3f, LowAnchor = 0.45f;

        /// <summary>A flat prop takes its light LowAnchor above its foot. Its own centre lies under the lowest light probes: Unity then takes the three corners of a
        /// triangle on the underside of the whole probe cloud, for the wheel stops of the hall's car park probes 100 and 220 m away (blue tubes at night, black in the evening; FR-710).</summary>
        static void SetLowAnchor(GameObject root, string kit, Bounds b)
        {
            if (!kit.StartsWith("Prop_", StringComparison.Ordinal) || b.center.y > LowCentre || Mathf.Min(b.size.x, b.size.z) < 0.05f) return;     // thin ones hang on a wall
            var a = new GameObject("LightAnchor").transform; a.SetParent(root.transform, false); a.localPosition = new Vector3(b.center.x, LowAnchor, b.center.z);
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true)) r.probeAnchor = a;
        }

        /// <summary>U1 asset upgrade: kit FBX with *_LOD0 / *_LOD1 meshes get an LODGroup from the importer; set its switch heights here
        /// (LOD0 down to IwWorldConfig.KitLod0ScreenHeight of the screen, the last LOD down to KitLodCullScreenHeight).</summary>
        static void SetKitLods(GameObject inst)
        {
            var g = inst.GetComponentInChildren<LODGroup>(true);
            if (g == null) return;
            var lods = g.GetLODs();
            if (lods.Length < 2) return;
            for (int i = 0; i < lods.Length; i++)
            {
                float t = (float)i / (lods.Length - 1);
                lods[i].screenRelativeTransitionHeight = i == lods.Length - 1 ? IwWorldConfig.KitLodCullScreenHeight
                    : Mathf.Lerp(IwWorldConfig.KitLod0ScreenHeight, IwWorldConfig.KitLodCullScreenHeight * 2f, t);
            }
            g.SetLODs(lods);
            g.RecalculateBounds();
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

        // ------------------------------------------------------------------ ground snap (IwWorldConfig.SnapUp / SnapDown)

        static Transform chunksRoot;

        /// <summary>Layout y snapped to the highest upward-facing chunk collider surface within [y - SnapDown, y + SnapUp] under (x, z).
        /// `state`: 0 snapped (or nothing to do), 1 no chunk surface in the window (layout y kept).</summary>
        static float SnapY(Vector3 pos, out int state)
        {
            state = 0;
            if (chunksRoot == null || pos.y > IwWorldConfig.SnapMaxLayoutY) return pos.y;
            float top = pos.y + IwWorldConfig.SnapUp, bottom = pos.y - IwWorldConfig.SnapDown;
            float? best = null;
            foreach (var h in Physics.RaycastAll(new Vector3(pos.x, top + 0.01f, pos.z), Vector3.down, top - bottom + 0.02f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (h.normal.y < 0.5f || !h.collider.transform.IsChildOf(chunksRoot)) continue;
                if (best == null || h.point.y > best.Value) best = h.point.y;
            }
            if (best == null) { state = 1; return pos.y; }
            return best.Value;
        }

        // ------------------------------------------------------------------ 3. props

        /// <summary>One entry of Prop_Instances.json (streets owner): the FBX to use instead of `kit` and material swaps {slot: replacement}.</summary>
        public class PropOverride { public string kit, fbx; public readonly Dictionary<string, string> materials = new Dictionary<string, string>(StringComparer.Ordinal); }

        /// <summary>Prop_Instances.json -> overrides by layout prop id. Missing / unreadable file = no overrides (every prop keeps its default model).</summary>
        static Dictionary<string, PropOverride> LoadPropInstances(Result res)
        {
            var map = new Dictionary<string, PropOverride>(StringComparer.Ordinal);
            if (!File.Exists(IwWorldConfig.PropInstancesPath)) { Warn(res, IwWorldConfig.PropInstancesPath + " missing: every prop uses <kit>.fbx with its own materials"); return map; }
            Dictionary<string, object> inst;
            try { inst = J.O(J.O(IwJson.Parse(File.ReadAllText(IwWorldConfig.PropInstancesPath))), "instances"); }
            catch (Exception e) { Warn(res, IwWorldConfig.PropInstancesPath + " unreadable: " + e.Message); return map; }
            if (inst == null) return map;
            foreach (var kv in inst)
            {
                var d = J.O(kv.Value); if (d == null) continue;
                var o = new PropOverride { kit = J.S(d, "kit"), fbx = J.S(d, "fbx") };
                var m = J.O(d, "materials");
                if (m != null) foreach (var mk in m) { var r = mk.Value as string; if (!string.IsNullOrEmpty(r)) o.materials[mk.Key] = r; }
                map[kv.Key] = o;
            }
            return map;
        }

        /// <summary>Replaces every slot of `go` named `from` (registry name) by the registry material `to`. Returns the number of slots changed;
        /// slots not on the model go to `unmatched`, replacements missing from the registry to res.missingMaterials.</summary>
        static int SwapMaterials(Result res, GameObject go, Dictionary<string, string> swaps, HashSet<string> unmatched)
        {
            int n = 0; var hit = new HashSet<string>(StringComparer.Ordinal);
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    string cur = IwMaterialBuilder.CleanName(mats[i].name), to;
                    if (!swaps.TryGetValue(cur, out to)) continue;
                    hit.Add(cur);
                    var m = RegistryMaterial(to);
                    if (m == null) { res.missingMaterials.Add(to); continue; }
                    if (mats[i] != m) { mats[i] = m; changed = true; n++; }
                }
                if (changed) r.sharedMaterials = mats;
            }
            foreach (var k in swaps.Keys) if (!hit.Contains(k)) unmatched.Add(go.name + ":" + k);
            return n;
        }

        static void BuildKit(Result res, Transform world, IwLayout L, Dictionary<string, KitInfo> kits)
        {
            var root = new GameObject("Kit").transform; root.SetParent(world, false);
            var overrides = LoadPropInstances(res);
            Physics.SyncTransforms();
            int fbxSwaps = 0, matSlots = 0, withOverride = 0, snapped = 0, crossingSignals = 0; var unsnapped = new List<string>();
            var badFbx = new HashSet<string>(); var unmatched = new HashSet<string>();
            foreach (var p in L.props)
            {
                PropOverride ov; overrides.TryGetValue(p.id, out ov);
                KitInfo k = null;
                if (ov != null && !string.IsNullOrEmpty(ov.fbx))
                {
                    string piece = Path.GetFileNameWithoutExtension(ov.fbx);
                    if (!kits.TryGetValue(piece, out k)) badFbx.Add(p.id + " -> " + ov.fbx);       // fall back to the default kit below
                    else if (piece != p.kit) fbxSwaps++;
                }
                if (k == null) k = FindKit(kits, p.kit, p.variant);
                if (k == null) { res.missingKits.Add(p.kit); continue; }
                int st; float y = SnapY(p.pos, out st);
                if (st == 1) unsnapped.Add(p.id); else if (Mathf.Abs(y - p.pos.y) > 1e-3f) snapped++;
                var go = Place(k, root, p.id, new Vector3(p.pos.x, y, p.pos.z), p.facing, Vector3.one);
                if (ov != null)
                {
                    withOverride++;
                    if (ov.materials.Count > 0) matSlots += SwapMaterials(res, go, ov.materials, unmatched);
                }
                if (AddCrossingSignal(go)) crossingSignals++;
                res.kitInstances++;
            }
            int distinct = L.props.Select(p => p.kit).Distinct().Count();
            if (badFbx.Count > 0) Warn(res, "Prop_Instances.json names an FBX without a kit prefab (default kit used) for " + badFbx.Count + " props: " + string.Join(", ", badFbx.OrderBy(x => x).Take(12).ToArray()));
            if (unmatched.Count > 0) Warn(res, "Prop_Instances.json material swaps whose slot is not on the model: " + unmatched.Count + ": " + string.Join(", ", unmatched.OrderBy(x => x).Take(12).ToArray()));
            int orphan = overrides.Keys.Count(id => !L.props.Any(p => p.id == id));
            if (orphan > 0) Warn(res, "Prop_Instances.json lists " + orphan + " ids that are not layout props (ignored)");
            if (unsnapped.Count > 0) Warn(res, "props without a chunk surface within -" + F(IwWorldConfig.SnapDown) + "/+" + F(IwWorldConfig.SnapUp) + " m of layout y (kept at layout y; inside a building step or wall?): " + unsnapped.Count + ": " + string.Join(", ", unsnapped.Take(16).ToArray()));
            Debug.Log("FTF-BUILD props: " + res.kitInstances + " of " + L.props.Count + " placed; " + res.missingKits.Distinct().Count() + " of " + distinct + " kit names have no FBX yet; " +
                      "Prop_Instances.json: " + withOverride + " props overridden (" + fbxSwaps + " FBX variants, " + matSlots + " material slots swapped); " + snapped + " snapped to the ground; " +
                      crossingSignals + " level-crossing lamp sets with IwCrossingSignal (off at start)");
        }

        /// <summary>Level-crossing lamps (fix 2026-12-09): every slot named IW_Crossing_Lamp{L|R}_{On|Off} is set to _Off and listed in an
        /// IwCrossingSignal on the instance (alternate flashing when a script calls SetActive(true); off at start, story-neutral).</summary>
        static bool AddCrossingSignal(GameObject go)
        {
            var slots = new List<Iwatsuki.IwCrossingSignal.Slot>();
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials; bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    string n = IwMaterialBuilder.CleanName(mats[i].name);
                    if (!n.StartsWith("IW_Crossing_Lamp", StringComparison.Ordinal)) continue;
                    string side = n.Substring("IW_Crossing_Lamp".Length, 1);
                    var on = RegistryMaterial("IW_Crossing_Lamp" + side + "_On"); var off = RegistryMaterial("IW_Crossing_Lamp" + side + "_Off");
                    if (on == null || off == null) continue;
                    slots.Add(new Iwatsuki.IwCrossingSignal.Slot { renderer = r, index = i, left = side == "L", on = on, off = off });
                    if (mats[i] != off) { mats[i] = off; changed = true; }
                }
                if (changed) r.sharedMaterials = mats;
            }
            if (slots.Count == 0) return false;
            var sig = go.AddComponent<Iwatsuki.IwCrossingSignal>();
            sig.slots = slots;
            return true;
        }

        // ------------------------------------------------------------------ 4. vegetation

        /// <summary>nature_baked_ids.json (nature owner): `baked_ids` (modelled inside Nature_MoundTrees, never instanced), `kind_to_kit`
        /// (piece = pieces[variant mod n], optional scale_clamp) and `kit` (model_height per piece). Missing file = empty map.</summary>
        public class NatureKitMap
        {
            public readonly HashSet<string> baked = new HashSet<string>(StringComparer.Ordinal);
            public readonly Dictionary<string, List<string>> pieces = new Dictionary<string, List<string>>(StringComparer.Ordinal);
            public readonly Dictionary<string, Vector2> clamp = new Dictionary<string, Vector2>(StringComparer.Ordinal);
            public readonly Dictionary<string, float> modelHeight = new Dictionary<string, float>(StringComparer.Ordinal);
            /// <summary>baked_trunks: one capsule per baked mound tree (pos [x, z], ground_y, trunk_radius, collider_height).</summary>
            public readonly List<Trunk> trunks = new List<Trunk>();
        }
        public class Trunk { public string id, kind; public Vector2 pos; public float groundY, radius, height; }

        static NatureKitMap LoadNatureKitMap(Result res)
        {
            var nm = new NatureKitMap();
            if (!File.Exists(IwWorldConfig.NatureBakedIdsPath)) { Warn(res, IwWorldConfig.NatureBakedIdsPath + " missing: no vegetation skipped, kits found by keyword"); return nm; }
            Dictionary<string, object> root;
            try { root = J.O(IwJson.Parse(File.ReadAllText(IwWorldConfig.NatureBakedIdsPath))); }
            catch (Exception e) { Warn(res, IwWorldConfig.NatureBakedIdsPath + " unreadable: " + e.Message); return nm; }
            foreach (var o in J.A(root, "baked_ids") ?? new List<object>()) { var id = o as string; if (!string.IsNullOrEmpty(id)) nm.baked.Add(id); }
            var k2k = J.O(root, "kind_to_kit");
            if (k2k != null)
                foreach (var kv in k2k)
                {
                    var d = J.O(kv.Value); if (d == null) continue;
                    var list = (J.A(d, "pieces") ?? new List<object>()).OfType<string>().ToList();
                    if (list.Count > 0) nm.pieces[kv.Key] = list;
                    var c = J.V2(J.Get(d, "scale_clamp")); if (c.HasValue) nm.clamp[kv.Key] = c.Value;
                }
            foreach (var o in J.A(root, "baked_trunks") ?? new List<object>())
            {
                var d = J.O(o); var p = J.V2(J.Get(d, "pos")); if (d == null || p == null) continue;
                nm.trunks.Add(new Trunk { id = J.S(d, "id", "trunk" + nm.trunks.Count), kind = J.S(d, "kind", ""), pos = p.Value, groundY = J.F(d, "ground_y", 0f),
                                          radius = J.F(d, "trunk_radius", 0.25f), height = J.F(d, "collider_height", 2.4f) });
            }
            var kit = J.O(root, "kit");
            if (kit != null)
                foreach (var kv in kit) { float h = J.F(J.O(kv.Value), "model_height", 0f); if (h > 0f) nm.modelHeight[kv.Key] = h; }
            return nm;
        }

        static string Norm(string s) { return (s ?? "").ToLowerInvariant().Replace("_", "").Replace("-", ""); }

        /// <summary>Fallback for a kind missing from kind_to_kit: keyword match on the Tree_* kit names.</summary>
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

        static int Mod(int a, int n) { return ((a % n) + n) % n; }          // Python's variant % len (nature_README.md)

        static void BuildVegetation(Result res, Transform world, IwLayout L, Dictionary<string, KitInfo> kits)
        {
            var root = new GameObject("Vegetation").transform; root.SetParent(world, false);
            var nm = LoadNatureKitMap(res);
            var missingKinds = new HashSet<string>();
            int mapped = 0; var unsnapped = new List<string>();
            foreach (var v in VariedPlants(res, L, nm))                                         // no twins side by side (IwWorldBuilder.Plants.cs)
            {
                if (nm.baked.Contains(v.id)) { res.vegSkipped++; continue; }
                KitInfo k = null; float sy, sxz;
                List<string> pieces;
                if (string.IsNullOrEmpty(v.kit) && nm.pieces.TryGetValue(v.kind, out pieces))
                {
                    // nature contract: piece = pieces[variant % n], uniform scale = height / model_height, clamped to scale_clamp
                    string piece = pieces[Mod(v.variant, pieces.Count)];
                    if (!kits.TryGetValue(piece, out k)) { missingKinds.Add(v.kind + " (" + piece + ")"); continue; }
                    float mh; if (!nm.modelHeight.TryGetValue(piece, out mh)) mh = Mathf.Max(k.bounds.size.y, 0.01f);
                    float s = v.height > 0f ? v.height / mh : 1f;
                    Vector2 c; if (nm.clamp.TryGetValue(v.kind, out c)) s = Mathf.Clamp(s, c.x, c.y);
                    sy = sxz = s; mapped++;
                }
                else
                {
                    k = FindTree(kits, v);
                    if (k == null) { missingKinds.Add(v.kind); continue; }
                    // fallback: scale = layout height / model height; spread kinds also match 2 x radius in x / z
                    float mh = Mathf.Max(k.bounds.size.y, 0.01f), mw = Mathf.Max(Mathf.Max(k.bounds.size.x, k.bounds.size.z), 0.01f);
                    sy = v.height > 0f ? v.height / mh : 1f;
                    sxz = IwWorldConfig.SpreadKinds.Contains(v.kind) && v.radius > 0f ? 2f * v.radius / mw : sy;
                }
                int st; float y = SnapY(new Vector3(v.pos.x, 0f, v.pos.y), out st);
                if (st == 1) unsnapped.Add(v.id);
                var go = Place(k, root, v.id, new Vector3(v.pos.x, y, v.pos.y), v.facing, new Vector3(sxz, sy, sxz));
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
            // baked mound trees (Nature_MoundTrees has no collider by name): one trunk capsule each at the mound surface (fix 2026-12-09)
            var trunks = new GameObject("MoundTrunks").transform; trunks.SetParent(root, false);
            foreach (var t in nm.trunks)
            {
                var g = new GameObject(t.id + "_trunk"); g.transform.SetParent(trunks, false);
                float h = Mathf.Max(t.height, 2f * t.radius + 0.01f);
                g.transform.position = new Vector3(t.pos.x, t.groundY - 0.1f, t.pos.y);
                var cap = g.AddComponent<CapsuleCollider>(); cap.direction = 1; cap.radius = t.radius; cap.height = h + 0.1f; cap.center = new Vector3(0f, (h + 0.1f) * 0.5f, 0f);
                GameObjectUtility.SetStaticEditorFlags(g, StaticEditorFlags.BatchingStatic);
            }
            if (nm.trunks.Count == 0 && nm.baked.Count > 0) Warn(res, "nature_baked_ids.json has baked_ids but no baked_trunks: the mound trees have no colliders (re-run nature_build.py)");
            if (unsnapped.Count > 0) Warn(res, "vegetation without a chunk surface within -" + F(IwWorldConfig.SnapDown) + "/+" + F(IwWorldConfig.SnapUp) + " m of y 0 (kept at 0): " + unsnapped.Count + ": " + string.Join(", ", unsnapped.Take(16).ToArray()));
            if (missingKinds.Count > 0) Warn(res, "no Tree_* kit for vegetation kinds: " + string.Join(", ", missingKinds.OrderBy(x => x).ToArray()));
            Debug.Log("FTF-BUILD vegetation: " + res.vegInstances + " placed (" + mapped + " via kind_to_kit), " + res.vegSkipped + " skipped (baked_ids of nature_baked_ids.json; " + nm.trunks.Count + " trunk capsules), " +
                      (L.vegetation.Count - res.vegInstances - res.vegSkipped) + " without a kit");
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
