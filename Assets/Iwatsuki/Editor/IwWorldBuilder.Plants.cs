// IwWorldBuilder.Plants.cs  -  light of the plants that are modelled into the world chunks (graphics loop GR-5; DECISIONS FR-191).
// The trees of the mound and the weeds are thousands of small cards. As lightmapped surfaces every card had a few texels of its own (noise, dark
// rims, and half of the lightmap pages of these chunks went into leaves). They now take light probes like the trees of the kit, but one probe value
// for a 60 m cell would be flat: a LightProbeProxyVolume per cell interpolates the probes on a grid of about 2 m, so weeds are bright under a lamp
// and dark between two, and a crown is brighter on the side of the lamp. Shadow and occlusion flags are not touched.
// The lowest points of a volume of weeds or shrubs stand PlantLow above the soil, where the probes of the lamps are, and what is lower takes the light
// of that height: a volume from root to tip had its lowest points in the ground, and a fifth of the plants in the lamp pools were too dark (FR-550).
// Boxes are automatic ones, made larger by an empty renderer: the engine (6000.3.29f1) reads a Custom box wrongly, the plants come out black (FR-551).
// Asset quality update (plants): BuildPlants puts the plants of Assets/Iwatsuki/Layout/plants/*.json into World/Plants; cells with the levels _near, _mid,
// _away share the volume of the near one. VariedPlants gives the plants of the layout the pieces and bearings of variants.json (no twins side by side).
// Levels, shadows and instancing: IwWorldBuilder.PlantLods.cs.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>Chunks that consist of leaf cards.</summary>
        static readonly string[] PlantChunks = { "Nature_MoundTrees", "Nature_Weeds", "Nature_WeedsVerge" };

        /// <summary>The shrine on the mound (FR-340): `Nature_Shrine` is lightmapped, `Nature_Shrine_detail` (rope, paper, lattice, twigs) has probes.</summary>
        const string ShrineChunk = "Nature_Shrine", ShrineDetail = "Nature_Shrine_detail", ShrineProbeGroup = "ShrineProbes";

        /// <summary>Probe light for one chunk instance, if it is a plant chunk. Called for every chunk by BuildChunks.</summary>
        static void SetPlantLight(string chunk, GameObject inst)
        {
            bool shrine = chunk == ShrineChunk;
            var all = inst.GetComponentsInChildren<MeshRenderer>(true);
            if (!shrine && Array.IndexOf(PlantChunks, chunk) < 0 && !all.Any(r => IsPlantLevel(r.name))) return;
            foreach (var r in all)
            {
                if (IsPlantLevel(r.name)) { SetLevelLight(r); continue; }
                if (shrine && !r.name.StartsWith(ShrineDetail, StringComparison.Ordinal)) continue;
                if (r.name == VolumeEnd) continue;
                if (IsFarPart(r.name))                                                   // the far version (IwWorldBuilder.Far.cs) reads the volume of the near one
                {
                    r.lightProbeUsage = LightProbeUsage.UseProxyVolume; r.lightProbeProxyVolumeOverride = r.transform.parent.gameObject; Record(r); continue;
                }
                r.receiveGI = ReceiveGI.LightProbes;                                     // still ContributeGI: it shades the ground in the bake
                if (shrine)                                                              // the light of the paper lantern (lamp_g2_shrine_hall) sits inside its paper, which the baker takes for a wall: with it in the bake the hall stayed dark
                    GameObjectUtility.SetStaticEditorFlags(r.gameObject, GameObjectUtility.GetStaticEditorFlags(r.gameObject) & ~StaticEditorFlags.ContributeGI);
                r.lightProbeUsage = LightProbeUsage.UseProxyVolume;
                var v = r.GetComponent<LightProbeProxyVolume>();
                if (v == null) v = r.gameObject.AddComponent<LightProbeProxyVolume>();   // no "??": Unity fake-null
                v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld;
                v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
                v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter;
                v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;             // nothing per frame: probes do not change
                if (chunk != "Nature_MoundTrees" && !shrine) { PlantBox(r, v); Record(r); Record(v); continue; }
                int up = shrine ? 16 : 8;                                                // shrine: 12 m of steps and hall with lamps between them, under a metre; wood on the mound: 20 m from the foot to the tops, the lanterns light the lowest 3
                v.gridResolutionX = 16; v.gridResolutionY = up; v.gridResolutionZ = 16;  // 1.9 m: the cells are 30 m wide
                Record(r); Record(v);
            }
        }

        /// <summary>The light of a cell with levels: the near mesh has the volume (two layers for what is low, eight for a wood), the others read it.</summary>
        static void SetLevelLight(MeshRenderer r)
        {
            r.receiveGI = ReceiveGI.LightProbes; r.lightProbeUsage = LightProbeUsage.UseProxyVolume;
            var near = PlantLevel(r.name) == 0 ? r : NearLevel(r);
            if (near != r) { r.lightProbeProxyVolumeOverride = near != null ? near.gameObject : null; Record(r); return; }
            r.lightProbeProxyVolumeOverride = null;
            var v = r.GetComponent<LightProbeProxyVolume>(); if (v == null) v = r.gameObject.AddComponent<LightProbeProxyVolume>();   // no "??": Unity fake-null
            v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld; v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
            v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter; v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;
            if (r.name.StartsWith("Nature_MoundTrees", StringComparison.Ordinal) || r.bounds.size.y > WoodHeight)
            { v.gridResolutionX = WeedPoints(r.bounds.size.x); v.gridResolutionY = 8; v.gridResolutionZ = WeedPoints(r.bounds.size.z); }
            else PlantBox(r, v);
            Record(r); Record(v);
        }
        const float WoodHeight = 6f;                                                      // a cell higher than this holds trees or lies on the slope of the mound

        const float PlantLow = 0.4f;                                                      // the lower height of the probes round lamps, windows and on the lanes (IwWorldBuilder.Probes.cs)
        const float WeedGrid = 1.9f;                                                      // metres between two points: 32 in a cell of 60 m (FR-236)
        const string VolumeEnd = "LightVolumeEnd";

        /// <summary>The volume of a cell of weeds or shrubs: two layers of points, the lower one PlantLow above the soil (the cells lie on level ground); across, a
        /// point every WeedGrid metres.</summary>
        static void PlantBox(MeshRenderer r, LightProbeProxyVolume v)
        {
            var b = r.bounds; float high = b.min.y + (PlantLow - b.min.y) * 4f;            // two points stand at a quarter and three quarters of the height
            StretchVolume(r, new Vector3(b.center.x, Mathf.Max(high, b.max.y), b.center.z));
            v.gridResolutionX = WeedPoints(b.size.x); v.gridResolutionY = 2; v.gridResolutionZ = WeedPoints(b.size.z);
        }
        static int WeedPoints(float metres) { return Mathf.Clamp(Mathf.NextPowerOfTwo(Mathf.CeilToInt(metres / WeedGrid - 0.02f)), 2, 32); }

        /// <summary>An automatic box holds every renderer from its object down that takes a volume: one of a millimetre without a material, so that nothing is
        /// drawn, makes the box of `r` reach to `end` (world).</summary>
        static void StretchVolume(MeshRenderer r, Vector3 end)
        {
            var t = r.transform.Find(VolumeEnd);
            if (t == null)
            {
                t = new GameObject(VolumeEnd, typeof(MeshFilter), typeof(MeshRenderer)).transform; t.SetParent(r.transform, false);
                t.GetComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            }
            t.position = end; t.localScale = Vector3.one * 0.001f; t.gameObject.layer = r.gameObject.layer;
            var e = t.GetComponent<MeshRenderer>(); e.sharedMaterials = new Material[0]; e.shadowCastingMode = ShadowCastingMode.Off; e.receiveShadows = false;
            e.lightProbeUsage = LightProbeUsage.UseProxyVolume; e.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }

        /// <summary>What is wrong with the light of a weed or shrub renderer; null = nothing, or no such renderer (IwWorldValidate, PatchPerf).</summary>
        public static string PlantLightProblem(MeshRenderer r)
        {
            if (PlantLevel(r.name) > 0)
            {
                if (!IsPlantLevel(r.name)) return null; var near = NearLevel(r);
                return near != null && near.GetComponent<LightProbeProxyVolume>() != null && r.lightProbeUsage == LightProbeUsage.UseProxyVolume && r.lightProbeProxyVolumeOverride == near.gameObject ? null : r.name + " does not read the volume of its near mesh";
            }
            if (!r.name.StartsWith("Nature_Weeds", StringComparison.Ordinal)) return null;
            var v = r.GetComponent<LightProbeProxyVolume>(); var end = r.transform.Find(VolumeEnd);
            if (v == null || r.lightProbeUsage != LightProbeUsage.UseProxyVolume) return r.name + " without a volume";
            if (v.boundingBoxMode != LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld) return r.name + " volume " + v.boundingBoxMode;
            float low = r.bounds.min.y, high = Mathf.Max(r.bounds.max.y, end != null ? end.position.y : low), first = low + (high - low) / v.gridResolutionY * 0.5f;
            return first > PlantLow - 0.02f && first < PlantLow + 0.35f ? null : r.name + " lowest points at " + F(first) + " m";
        }

        // ------------------------------------------------------------------ plants that the layout does not name

        public const string PlantsRootName = "Plants", PlantPlacesDir = IwWorldConfig.Root + "/Layout/plants";
        /// <summary>One plant of a places file (pl_common.write_places): layout axes x east, y up, z north; y null = on the ground; yaw = compass bearing of the front.</summary>
        public sealed class PlantPlace { public string family, piece; public Vector3 pos; public bool onGround; public float yaw, scale = 1f; }

        public static List<string> PlantPlaceFiles()
        {
            return Directory.Exists(PlantPlacesDir) ? Directory.GetFiles(PlantPlacesDir, "*.json").Select(f => f.Replace('\\', '/')).Where(f => !f.EndsWith("/" + VariantsName, StringComparison.Ordinal)).OrderBy(f => f, StringComparer.Ordinal).ToList() : new List<string>();
        }

        public const string VariantsName = "variants.json";
        /// <summary>What a plant of the layout takes instead of pieces[variant % n] and its own bearing, so that no two alike stand side by side.</summary>
        public sealed class PlantVariant { public string piece; public float yaw, scale = 1f; }

        /// <summary>variants.json (Tools/world/plants/variants.py): {"kinds": {kind: [pieces it was made with]}, "items": {id: [piece, degrees added to the facing, factor on the height]}}.</summary>
        public static Dictionary<string, PlantVariant> ReadVariants(string text, Dictionary<string, List<string>> madeWith)
        {
            var map = new Dictionary<string, PlantVariant>(StringComparer.Ordinal); var d = J.O(IwJson.Parse(text)); if (d == null) throw new FormatException("no JSON object");
            foreach (var kv in J.O(d, "kinds") ?? new Dictionary<string, object>()) madeWith[kv.Key] = (J.A(kv.Value) ?? new List<object>()).OfType<string>().ToList();
            foreach (var kv in J.O(d, "items") ?? new Dictionary<string, object>())
            {
                var row = J.A(kv.Value); if (row == null || row.Count < 3 || !(row[0] is string)) throw new FormatException(kv.Key + ": needs [piece, yaw, scale]");
                map[kv.Key] = new PlantVariant { piece = (string)row[0], yaw = J.F(row[1]), scale = J.F(row[2], 1f) };
            }
            return map;
        }

        /// <summary>The plants of the layout as BuildVegetation places them: copies with the piece (as `variant`), bearing and height of variants.json. The layout itself is not changed: it is used
        /// for several scenes. A plant the file does not know, or whose piece the kit does not have, stays as the layout says.</summary>
        static List<IwLayout.Veg> VariedPlants(Result res, IwLayout L, NatureKitMap nm)
        {
            string path = PlantPlacesDir + "/" + VariantsName; if (!File.Exists(path)) return L.vegetation;
            var madeWith = new Dictionary<string, List<string>>(StringComparer.Ordinal); Dictionary<string, PlantVariant> map;
            try { map = ReadVariants(File.ReadAllText(path), madeWith); } catch (Exception e) { Check(res, "variants of the plants " + path, false, e.Message); return L.vegetation; }
            var l = new List<IwLayout.Veg>(L.vegetation.Count); int turned = 0, lost = 0; var stale = new SortedSet<string>(StringComparer.Ordinal);
            foreach (var v in L.vegetation)
            {
                PlantVariant w; List<string> pieces, was; l.Add(v); if (!string.IsNullOrEmpty(v.kit) || !nm.pieces.TryGetValue(v.kind, out pieces)) continue;
                if (madeWith.TryGetValue(v.kind, out was) && !was.SequenceEqual(pieces)) stale.Add(v.kind);
                if (!map.TryGetValue(v.id, out w)) continue; int at = pieces.IndexOf(w.piece); if (at < 0) { lost++; continue; }
                l[l.Count - 1] = new IwLayout.Veg { id = v.id, kind = v.kind, kit = v.kit, pos = v.pos, radius = v.radius, variant = at, facing = Mathf.Repeat(v.facing + w.yaw, 360f), height = v.height * w.scale }; turned++;
            }
            if (stale.Count + lost > 0) Warn(res, "variants.json was made with other pieces of " + string.Join(", ", stale.ToArray()) + " (" + lost + " plants stay as the layout says): run Tools/world/plants/variants.py");
            Debug.Log("FTF-BUILD plant variants: " + turned + " of " + l.Count + " plants of the layout have a piece, bearing or size of their own"); return l;
        }

        /// <summary>{"family": "x", "pieces": [{"piece": "Plant_Y", "at": [[x, y or null, z, yaw, scale], ...]}]}</summary>
        public static List<PlantPlace> ReadPlaces(string text, string family)
        {
            var l = new List<PlantPlace>(); var d = J.O(IwJson.Parse(text)); if (d == null) throw new FormatException("no JSON object"); family = J.S(d, "family", family);
            foreach (var p in (J.A(d, "pieces") ?? new List<object>()).Select(o => J.O(o)))
            {
                string piece = J.S(p, "piece"); if (string.IsNullOrEmpty(piece)) throw new FormatException("an entry without \"piece\"");
                foreach (var row in (J.A(p, "at") ?? new List<object>()).Select(o => J.A(o)))
                {
                    if (row == null || row.Count < 3 || row[0] == null || row[2] == null) throw new FormatException(piece + ": a place needs [x, y or null, z, yaw, scale]");
                    l.Add(new PlantPlace { family = family, piece = piece, pos = new Vector3(J.F(row[0]), J.F(row[1]), J.F(row[2])), onGround = row[1] == null, yaw = row.Count > 3 ? J.F(row[3]) : 0f, scale = row.Count > 4 ? J.F(row[4], 1f) : 1f });
                }
            }
            return l;
        }

        /// <summary>Height of the ground under a plant. The town is level (SnapY: roads, lots, kerbs near 0); the mound stands on it, and the ground plate goes on underneath.</summary>
        static float PlantGround(float x, float z, out int state)
        {
            float? top = null;
            foreach (var h in Physics.RaycastAll(new Vector3(x, 14f, z), Vector3.down, 14.5f, ~0, QueryTriggerInteraction.Ignore))
                if (h.normal.y >= 0.5f && h.collider.name.StartsWith("Nature_Mound", StringComparison.Ordinal) && (chunksRoot == null || h.collider.transform.IsChildOf(chunksRoot)) && (top == null || h.point.y > top.Value)) top = h.point.y;
            if (top.HasValue && top.Value > IwWorldConfig.SnapUp) { state = 0; return top.Value; }
            return SnapY(new Vector3(x, 0f, z), out state);
        }

        /// <summary>World/Plants/&lt;family&gt;/&lt;piece&gt;_&lt;number&gt; from every file in PlantPlacesDir. A collider only where the kit entry asks for one: "trunk" (a post under the crown) or
        /// "box" (what is too dense to walk through); BuildVegetation gives the plants of the layout theirs by kind.</summary>
        static void BuildPlants(Result res, Transform world, IwLayout L, Dictionary<string, KitInfo> kits)
        {
            var files = PlantPlaceFiles(); if (files.Count == 0) return;
            var root = Group(PlantsRootName, world); var specs = PlantSpecs(); Physics.SyncTransforms();
            var missing = new HashSet<string>(); var lost = new List<string>(); int placed = 0, solid = 0;
            foreach (var f in files)
            {
                List<PlantPlace> places;
                try { places = ReadPlaces(File.ReadAllText(f), Path.GetFileNameWithoutExtension(f)); }
                catch (Exception e) { Check(res, "places of the plants " + f, false, e.Message); continue; }
                var group = Group(Path.GetFileNameWithoutExtension(f), root); var number = new Dictionary<string, int>();
                foreach (var p in places)
                {
                    int n; number.TryGetValue(p.piece, out n); number[p.piece] = n + 1; string id = p.piece + "_" + n.ToString("000");
                    KitInfo k; if (!kits.TryGetValue(p.piece, out k)) { missing.Add(p.piece); continue; }
                    int st = 0; float y = p.onGround ? PlantGround(p.pos.x, p.pos.z, out st) : p.pos.y; if (st == 1) lost.Add(id);
                    var go = Place(k, group, id, new Vector3(p.pos.x, y, p.pos.z), p.yaw, Vector3.one * p.scale);
                    PlantSpec s; if (specs.TryGetValue(p.piece, out s) && AddPlantCollider(go, s, k, p.scale)) solid++;
                    placed++;
                }
            }
            if (missing.Count > 0) Check(res, "kit prefabs of the placed plants", false, "no prefab for " + string.Join(", ", missing.OrderBy(x => x).ToArray()));
            if (lost.Count > 0) Warn(res, "plants without a ground under them (kept at 0): " + lost.Count + ": " + string.Join(", ", lost.Take(16).ToArray()));
            Debug.Log("FTF-BUILD plants: " + placed + " placed from " + files.Count + " files, " + solid + " with a collider");
        }

        static bool AddPlantCollider(GameObject go, PlantSpec s, KitInfo k, float scale)
        {
            if (s.collider == "trunk")
            {
                float by = Mathf.Max(scale, 1e-3f); var cap = go.AddComponent<CapsuleCollider>(); cap.direction = 1;      // sizes in metres of the world, as in BuildVegetation
                cap.radius = (s.trunk > 0f ? s.trunk * scale : 0.2f) / by; cap.height = 2.2f / by; cap.center = new Vector3(0f, 1.1f / by, 0f); return true;
            }
            if (s.collider != "box") return false;
            var bc = go.AddComponent<BoxCollider>(); bc.center = k.bounds.center; bc.size = k.bounds.size; return true;
        }

        /// <summary>A vending machine takes one light for its whole body, from its middle, where half of it is the light its own window throws in front: a back
        /// that people can see glowed like a second window (C4C-5). Those with BackFree metres of air behind them get two points in depth, a sixth of the depth
        /// before the middle and just behind the back; those at a wall stay as they are. Kit models look towards -z of their root (KitRootYaw).
        /// Returns how many were changed.</summary>
        static int SetMachineLights(Transform world)
        {
            int n = 0; foreach (var root in Machines(world)) if (BackIsFree(root) && !HasMachineLight(root)) { SetMachineLight(root); n++; }
            return n;
        }
        const float BackFree = 4f;
        public static List<GameObject> Machines(Transform world)
        {
            var kit = world != null ? world.Find("Kit") : null; var all = new List<GameObject>();
            if (kit != null) foreach (Transform t in kit) if (t.name.StartsWith("pr_vendingmachine", StringComparison.Ordinal)) all.Add(t.gameObject);
            return all;
        }
        public static bool BackIsFree(GameObject machine)
        {
            var bc = machine.GetComponent<BoxCollider>(); if (bc == null) return false; var t = machine.transform;
            var back = t.TransformPoint(new Vector3(bc.center.x, 0.9f, bc.center.z + bc.size.z * 0.5f + 0.1f));
            return !Physics.Raycast(back, t.forward, BackFree, ~0, QueryTriggerInteraction.Ignore);
        }
        static void SetMachineLight(GameObject root)
        {
            var pos = root.transform.position; var turn = root.transform.rotation; root.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true).Where(x => x.name != VolumeEnd).ToArray())
            {
                var b = r.bounds; var v = r.GetComponent<LightProbeProxyVolume>(); if (v == null) v = r.gameObject.AddComponent<LightProbeProxyVolume>();
                v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticLocal; v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
                v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter; v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;
                StretchVolume(r, new Vector3(b.center.x, b.center.y, b.min.z + (b.size.z + 0.05f) * 4f / 3f));
                var n = new int[3]; for (int a = 0; a < 3; a++) { var axis = Vector3.zero; axis[a] = 1f; n[a] = Mathf.Abs(r.transform.TransformDirection(axis).z) > 0.7f ? 2 : 1; }
                v.gridResolutionX = n[0]; v.gridResolutionY = n[1]; v.gridResolutionZ = n[2];
                r.lightProbeUsage = LightProbeUsage.UseProxyVolume; Record(r); Record(v);
            }
            root.transform.SetPositionAndRotation(pos, turn);
        }
        /// <summary>Has every renderer of a vending machine its own volume?</summary>
        public static bool HasMachineLight(GameObject root)
        {
            return root.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name != VolumeEnd).All(r => r.lightProbeUsage == LightProbeUsage.UseProxyVolume && r.GetComponent<LightProbeProxyVolume>() != null && r.transform.Find(VolumeEnd) != null);
        }

        /// <summary>A street tree has one light for its whole crown, the probe value of its middle. Beside a phone box or a drinks machine that is the light of the box: the
        /// crown was evenly green up to its top, 4 m over the only lamp (C6A-2, FR-650). Such a tree gets a volume of 4 x 8 x 4 points, filled once at load; its far version
        /// reads the same one. Two trees in the town; no other tree has a lit thing lower than its leaves within TreeLit metres. Returns how many were changed.</summary>
        static int SetTreeLights(Transform world)
        {
            int n = 0;
            foreach (var tree in TreesOverLight(world).Where(t => TreeLightProblem(t) != null))
            {
                var all = tree.GetComponentsInChildren<MeshRenderer>(true); var near = all[0];
                var v = near.GetComponent<LightProbeProxyVolume>(); if (v == null) v = near.gameObject.AddComponent<LightProbeProxyVolume>();
                v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld; v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
                v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter; v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;
                v.gridResolutionX = 4; v.gridResolutionY = 8; v.gridResolutionZ = 4; Record(v);
                foreach (var r in all) { r.lightProbeUsage = LightProbeUsage.UseProxyVolume; r.lightProbeProxyVolumeOverride = r == near ? null : near.gameObject; Record(r); }
                n++;
            }
            return n;
        }
        const float TreeLit = 4f;
        static readonly string[] LowLit = { "pr_phonebooth", "pr_vendingmachine" };
        /// <summary>The street trees whose trunk stands within TreeLit metres of a phone box or a drinks machine.</summary>
        public static List<GameObject> TreesOverLight(Transform world)
        {
            var kit = world != null ? world.Find("Kit") : null; var veg = world != null ? world.Find("Vegetation") : null; if (kit == null || veg == null) return new List<GameObject>();
            var low = kit.Cast<Transform>().Where(t => LowLit.Any(k => t.name.StartsWith(k, StringComparison.Ordinal))).Select(t => t.position).ToList();
            return veg.Cast<Transform>().Where(t => t.name.StartsWith("v_street_tree", StringComparison.Ordinal) && t.GetComponentInChildren<MeshRenderer>(true) != null &&
                                                    low.Any(p => new Vector2(p.x - t.position.x, p.z - t.position.z).magnitude < TreeLit)).Select(t => t.gameObject).ToList();
        }
        /// <summary>What is wrong with the light of a tree of TreesOverLight; null = nothing (IwWorldValidate).</summary>
        public static string TreeLightProblem(GameObject tree)
        {
            var v = tree.GetComponentInChildren<LightProbeProxyVolume>(true);
            return v != null && v.boundingBoxMode == LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld && v.gridResolutionY == 8 &&
                   tree.GetComponentsInChildren<MeshRenderer>(true).All(r => r.lightProbeUsage == LightProbeUsage.UseProxyVolume && (r.gameObject == v.gameObject || r.lightProbeProxyVolumeOverride == v.gameObject)) ? null : tree.name + " without a volume";
        }

        /// <summary>Probes over the steps, the forecourt and the ground beside them, in a group of its own. The road grid ends at the foot of the mound, so the
        /// rope, the paper and the ferns up there took the light of the lane. Places come from the colliders: every 1.1 m where the shrine or the mound
        /// lies under open air, three heights. Called at the end of PlaceLightProbes, so a relight does it too.</summary>
        static void PlaceShrineProbes(Transform root)
        {
            var old = root.Find(ShrineProbeGroup); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            var chunk = chunksRoot != null ? chunksRoot.Find(ShrineChunk) : null; if (chunk == null) return;
            var rs = chunk.GetComponentsInChildren<MeshRenderer>(true); if (rs.Length == 0) return;
            var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
            Physics.SyncTransforms();
            const float step = 1.1f; int nx = Mathf.CeilToInt(b.size.x / step), nz = Mathf.CeilToInt(b.size.z / step);
            var on = new bool[nx + 1, nz + 1]; var ground = new float[nx + 1, nz + 1];
            for (int i = 0; i <= nx; i++)
                for (int k = 0; k <= nz; k++)
                {
                    RaycastHit h; ground[i, k] = float.NaN;
                    if (!Physics.Raycast(new Vector3(b.min.x + i * step, b.max.y + 1f, b.min.z + k * step), Vector3.down, out h, b.size.y + 3f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    ground[i, k] = h.point.y; on[i, k] = h.collider.transform.IsChildOf(chunk) && h.point.y < b.min.y + 5.6f;     // not the roof
                }
            var pts = new System.Collections.Generic.List<Vector3>();
            for (int i = 0; i <= nx; i++)
                for (int k = 0; k <= nz; k++)
                {
                    bool near = false; for (int a = -2; a <= 2 && !near; a++) for (int c = -2; c <= 2 && !near; c++) near = i + a >= 0 && i + a <= nx && k + c >= 0 && k + c <= nz && on[i + a, k + c];
                    if (!near || float.IsNaN(ground[i, k])) continue;
                    foreach (float up in new[] { 0.3f, 1.2f, 2.6f })
                    {
                        var p = new Vector3(b.min.x + i * step, ground[i, k] + up, b.min.z + k * step);
                        if (!Physics.CheckSphere(p, 0.12f, ~0, QueryTriggerInteraction.Ignore)) pts.Add(p);
                    }
                }
            var g = new GameObject(ShrineProbeGroup).AddComponent<LightProbeGroup>(); g.transform.SetParent(root, false); g.probePositions = pts.ToArray();
            Debug.Log("FTF-BUILD shrine probes: " + pts.Count);
        }
    }
}
