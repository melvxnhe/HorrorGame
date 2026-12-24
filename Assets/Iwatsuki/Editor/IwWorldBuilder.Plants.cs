// IwWorldBuilder.Plants.cs  -  light of the plants that are modelled into the world chunks (graphics loop GR-5; DECISIONS FR-191).
// The trees of the mound and the weeds are thousands of small cards. As lightmapped surfaces every card had a few texels of its own (noise, dark
// rims, and half of the lightmap pages of these chunks went into leaves). They now take light probes like the trees of the kit, but one probe value
// for a 60 m cell would be flat: a LightProbeProxyVolume per cell interpolates the probes on a grid of about 2 m, so weeds are bright under a lamp
// and dark between two, and a crown is brighter on the side of the lamp. Shadow and occlusion flags are not touched.
// The lowest points of a volume of weeds or shrubs stand PlantLow above the soil, where the probes of the lamps are, and what is lower takes the light
// of that height: a volume from root to tip had its lowest points in the ground, and a fifth of the plants in the lamp pools were too dark (FR-550).
// Boxes are automatic ones, made larger by an empty renderer: the engine (6000.3.29f1) reads a Custom box wrongly, the plants come out black (FR-551).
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
        /// <summary>Chunks that consist of leaf cards.</summary>
        static readonly string[] PlantChunks = { "Nature_MoundTrees", "Nature_Weeds", "Nature_WeedsVerge" };

        /// <summary>The shrine on the mound (FR-340): `Nature_Shrine` is lightmapped, `Nature_Shrine_detail` (rope, paper, lattice, twigs) has probes.</summary>
        const string ShrineChunk = "Nature_Shrine", ShrineDetail = "Nature_Shrine_detail", ShrineProbeGroup = "ShrineProbes";

        /// <summary>Probe light for one chunk instance, if it is a plant chunk. Called for every chunk by BuildChunks.</summary>
        static void SetPlantLight(string chunk, GameObject inst)
        {
            bool shrine = chunk == ShrineChunk;
            if (!shrine && Array.IndexOf(PlantChunks, chunk) < 0) return;
            foreach (var r in inst.GetComponentsInChildren<MeshRenderer>(true))
            {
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
            if (!r.name.StartsWith("Nature_Weeds", StringComparison.Ordinal)) return null;
            var v = r.GetComponent<LightProbeProxyVolume>(); var end = r.transform.Find(VolumeEnd);
            if (v == null || r.lightProbeUsage != LightProbeUsage.UseProxyVolume) return r.name + " without a volume";
            if (v.boundingBoxMode != LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld) return r.name + " volume " + v.boundingBoxMode;
            float low = r.bounds.min.y, high = Mathf.Max(r.bounds.max.y, end != null ? end.position.y : low), first = low + (high - low) / v.gridResolutionY * 0.5f;
            return first > PlantLow - 0.02f && first < PlantLow + 0.35f ? null : r.name + " lowest points at " + F(first) + " m";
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
