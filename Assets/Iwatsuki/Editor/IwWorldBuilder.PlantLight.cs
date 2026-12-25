// IwWorldBuilder.PlantLight.cs  -  which plants need more than one light (asset quality update, plants; research/craft.md 4.12, results/unity.md "Light volumes").
// A kit piece takes one light probe value, read at its LightAnchor, for all of itself. Beside a lamp, under a lit window or half under an eave that is wrong: a crown is as green at its top as
// over the drinks machine (C6A-2, FR-650), a hanging curtain of leaves as bright at the bottom as at the porch lamp. The measure is the light itself, not the distance to a lamp: of the plants of
// the evening with uneven light only one in three stands within 6 m of a street lamp, the others stand at windows, doors and machines. So, whenever the probes of the scene are baked,
//   a plant of BigPlant metres whose light changes by UnevenLight levels inside it gets a LightProbeProxyVolume: 2 x 2 x 2 points for a green curtain or a planter, 4 x 8 x 4 for a tree. Every
//     level reads the same one. It costs draws (no batch, no instancing for this plant), so at most MaxVolumes of a scene, the most uneven first;
//   any other plant whose anchor stands where the light is not the usual one of the plant (behind a wall, in the beam of a door) gets the anchor moved inside itself. That costs nothing.
// Called when the probes are placed (IwWorldBuilder.Probes.cs), after every bake (IwPlantBake.cs), by PatchPerf and by the plant stage. Without baked probes only the trees of TreesOverLight get theirs.
// The volume is filled once at load. Boxes are automatic ones, made larger by an empty renderer, as for the weeds (FR-551); the lowest points stand PlantLow over the ground (FR-550).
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
        public const float BigPlant = 1.5f, UnevenLight = 10f, WrongLevel = 6f;           // metres; levels of 0 to 255 of the probe light as the picture gets it (gamma)
        public const int MaxVolumes = 80;

        sealed class PlantLight { public GameObject root; public MeshRenderer owner; public Bounds box; public int[] grid; public float level, mean, spread; public bool volume; public Vector3 anchor; }

        /// <summary>Points of a volume along x, y, z for a plant of this size: about one per 1.6 m across and 0.8 m up.</summary>
        public static int[] LightGrid(Vector3 size)
        {
            return new[] { size.x > 2.4f ? 4 : 2, size.y > 3.2f ? 8 : size.y > 1.6f ? 4 : 2, size.z > 2.4f ? 4 : 2 };
        }

        /// <summary>The middle points of the cells of a volume, as the engine reads the probes, without the layers over the top of the plant.</summary>
        public static List<Vector3> LightPoints(Vector3 lo, Vector3 hi, int[] grid, float top)
        {
            var l = new List<Vector3>(); var s = hi - lo;
            for (int y = 0; y < grid[1]; y++)
            {
                float h = lo.y + s.y * (y + 0.5f) / grid[1]; if (y > 0 && h > top) break;
                for (int x = 0; x < grid[0]; x++) for (int z = 0; z < grid[2]; z++) l.Add(new Vector3(lo.x + s.x * (x + 0.5f) / grid[0], h, lo.z + s.z * (z + 0.5f) / grid[2]));
            }
            return l;
        }

        /// <summary>How high the box of a volume has to be so that its lowest points stand PlantLow over the ground.</summary>
        public static float LightTop(float bottom, float top, float ground, int layers) { return Mathf.Max(top, bottom + (ground + PlantLow - bottom) * 2f * layers); }

        static bool ProbesKnown() { var p = LightmapSettings.lightProbes; return p != null && p.count > 4; }
        static float LightLevel(Vector3 at)
        {
            SphericalHarmonicsL2 sh; LightProbes.GetInterpolatedProbe(at, null, out sh);
            return 255f * Mathf.LinearToGammaSpace(Mathf.Max(0f, sh[0, 0] * 0.30f + sh[1, 0] * 0.59f + sh[2, 0] * 0.11f));
        }

        /// <summary>The single plants of a town: World/Vegetation and World/Plants/&lt;family&gt;.</summary>
        static IEnumerable<GameObject> PlantPieces(Transform world)
        {
            var veg = world != null ? world.Find("Vegetation") : null; if (veg != null) foreach (Transform t in veg) yield return t.gameObject;
            var own = world != null ? world.Find(PlantsRootName) : null; if (own != null) foreach (Transform f in own) foreach (Transform t in f) yield return t.gameObject;
        }
        static MeshRenderer[] PlantRenderers(GameObject root) { return root.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name != VolumeEnd).ToArray(); }

        /// <summary>The light of one plant: its box, the points of its volume and what the probes say there.</summary>
        static PlantLight JudgeLight(GameObject root, bool known)
        {
            var near = PlantRenderers(root).Where(r => LodOf(r.name) == 0).ToArray(); if (near.Length == 0) return null;
            var p = new PlantLight { root = root, owner = near.OrderByDescending(r => r.bounds.size.sqrMagnitude).First() }; var b = near[0].bounds; foreach (var r in near) b.Encapsulate(r.bounds);
            var a = root.transform.Find(PlantAnchor); var home = a != null ? PrefabUtility.GetCorrespondingObjectFromSource(a) : null;
            p.anchor = a == null ? b.center : home != null ? root.transform.TransformPoint(home.localPosition) : a.position; p.grid = LightGrid(b.size); p.box = b; if (!known) return p;
            int st; float ground = PlantGround(b.center.x, b.center.z, out st); p.box.SetMinMax(b.min, new Vector3(b.max.x, LightTop(b.min.y, b.max.y, ground, p.grid[1]), b.max.z));
            var points = LightPoints(p.box.min, p.box.max, p.grid, b.max.y); var levels = points.Select(LightLevel).ToArray();
            p.level = LightLevel(p.anchor); p.mean = levels.Average(); p.spread = Mathf.Sqrt(levels.Average(v => (v - p.mean) * (v - p.mean))); p.volume = Mathf.Max(b.size.x, Mathf.Max(b.size.y, b.size.z)) >= BigPlant && p.spread >= UnevenLight;
            if (!p.volume && a != null && Mathf.Abs(p.level - p.mean) >= WrongLevel) p.anchor = points[Enumerable.Range(0, points.Count).OrderBy(i => Mathf.Abs(levels[i] - p.mean)).First()];
            return p;
        }

        /// <summary>Volumes and anchors for all plants, see the head of this file. Returns how many plants were changed.</summary>
        static int SetTreeLights(Transform world) { string said; int n = PlantLights(world, true, out said); if (said.Length > 0) Debug.Log("FTF-BUILD " + said); return n; }

        /// <summary>change = false only counts what is not as it should be (PlantSceneProblems).</summary>
        static int PlantLights(Transform world, bool change, out string said)
        {
            var must = new HashSet<GameObject>(TreesOverLight(world)); bool known = ProbesKnown(); int n = 0, volumes = 0, moved = 0; var worst = new List<string>();
            var all = PlantPieces(world).Where(g => known || must.Contains(g)).Select(g => JudgeLight(g, known)).Where(p => p != null).ToList();
            var chosen = new HashSet<PlantLight>(all.Where(p => p.volume && !must.Contains(p.root)).OrderByDescending(p => p.spread).ThenBy(p => p.root.name, StringComparer.Ordinal).Take(MaxVolumes)); int over = all.Count(p => p.volume && !must.Contains(p.root)) - chosen.Count;
            foreach (var p in all)
            {
                bool volume = must.Contains(p.root) || chosen.Contains(p), wrong = volume ? SetPlantVolume(p, change) : DropPlantVolume(p.root, change); if (volume) { volumes++; if (known) worst.Add(p.root.name + " " + F(p.spread)); }
                var a = p.root.transform.Find(PlantAnchor);
                if (a != null && known)
                {
                    var home = PrefabUtility.GetCorrespondingObjectFromSource(a); if (home != null && (p.root.transform.TransformPoint(home.localPosition) - p.anchor).sqrMagnitude > 1e-6f) moved++;
                    if ((a.position - p.anchor).sqrMagnitude > 1e-6f) { wrong = true; if (change) { a.position = p.anchor; Record(a); } }
                }
                if (wrong) n++;
            }
            said = !known && volumes == 0 ? "" : "light of the plants: " + volumes + " with a volume of their own" + (over > 0 ? " (" + over + " more are uneven, the limit is " + MaxVolumes + ")" : "") + ", " + moved + " take their light from another point of the plant" + (known ? "" : " (no baked probes yet: only the trees beside phone boxes and machines)") +
                   (worst.Count > 0 ? "; most uneven, in levels of 255: " + string.Join(", ", all.Where(p => must.Contains(p.root) || chosen.Contains(p)).OrderByDescending(p => p.spread).Take(8).Select(p => p.root.name + " " + F(p.spread)).ToArray()) : "");
            return n;
        }

        /// <summary>One volume for all levels of a plant, on the largest mesh of level 0. Returns whether something was (or, without `change`, would be) changed.</summary>
        static bool SetPlantVolume(PlantLight p, bool change)
        {
            var v = p.owner.GetComponent<LightProbeProxyVolume>(); var end = p.owner.transform.Find(VolumeEnd); bool high = p.box.max.y > p.owner.bounds.max.y + 0.01f;
            bool right = TreeLightProblem(p.root) == null && v != null && v.gridResolutionX == p.grid[0] && v.gridResolutionY == p.grid[1] && v.gridResolutionZ == p.grid[2] && high == (end != null) && (!high || Mathf.Abs(end.position.y - p.box.max.y) < 0.01f);
            if (right) return false; if (!change) return true;
            foreach (var o in p.root.GetComponentsInChildren<LightProbeProxyVolume>(true)) if (o != v) UnityEngine.Object.DestroyImmediate(o);
            if (v == null) v = p.owner.gameObject.AddComponent<LightProbeProxyVolume>();                   // no "??": Unity fake-null
            v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld; v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
            v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter; v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;
            v.gridResolutionX = p.grid[0]; v.gridResolutionY = p.grid[1]; v.gridResolutionZ = p.grid[2]; Record(v);
            foreach (var r in PlantRenderers(p.root)) { r.lightProbeUsage = LightProbeUsage.UseProxyVolume; r.lightProbeProxyVolumeOverride = r == p.owner ? null : p.owner.gameObject; Record(r); }
            if (high) StretchVolume(p.owner, new Vector3(p.box.center.x, p.box.max.y, p.box.center.z)); else if (end != null) UnityEngine.Object.DestroyImmediate(end.gameObject);
            return true;
        }
        static bool DropPlantVolume(GameObject root, bool change)
        {
            var all = root.GetComponentsInChildren<LightProbeProxyVolume>(true); if (all.Length == 0) return false; if (!change) return true;
            foreach (var r in PlantRenderers(root)) { r.lightProbeUsage = LightProbeUsage.BlendProbes; r.lightProbeProxyVolumeOverride = null; Record(r); var end = r.transform.Find(VolumeEnd); if (end != null) UnityEngine.Object.DestroyImmediate(end.gameObject); }
            foreach (var v in all) UnityEngine.Object.DestroyImmediate(v); return true;
        }

        const float TreeLit = 4f;
        static readonly string[] LowLit = { "pr_phonebooth", "pr_vendingmachine" };
        /// <summary>The street trees whose trunk stands within TreeLit metres of a phone box or a drinks machine: lit from below at every hour, they always have a volume (FR-650).</summary>
        public static List<GameObject> TreesOverLight(Transform world)
        {
            var kit = world != null ? world.Find("Kit") : null; var veg = world != null ? world.Find("Vegetation") : null; if (kit == null || veg == null) return new List<GameObject>();
            var low = kit.Cast<Transform>().Where(t => LowLit.Any(k => t.name.StartsWith(k, StringComparison.Ordinal))).Select(t => t.position).ToList();
            return veg.Cast<Transform>().Where(t => t.name.StartsWith("v_street_tree", StringComparison.Ordinal) && t.GetComponentInChildren<MeshRenderer>(true) != null &&
                                                    low.Any(p => new Vector2(p.x - t.position.x, p.z - t.position.z).magnitude < TreeLit)).Select(t => t.gameObject).ToList();
        }
        /// <summary>What is wrong with the volume of a plant that should have one; null = nothing (IwWorldValidate, for the trees of TreesOverLight).</summary>
        public static string TreeLightProblem(GameObject tree)
        {
            var v = tree.GetComponentInChildren<LightProbeProxyVolume>(true);
            return v != null && v.boundingBoxMode == LightProbeProxyVolume.BoundingBoxMode.AutomaticWorld && v.gridResolutionY >= 2 &&
                   PlantRenderers(tree).All(r => r.lightProbeUsage == LightProbeUsage.UseProxyVolume && (r.gameObject == v.gameObject || r.lightProbeProxyVolumeOverride == v.gameObject)) ? null : tree.name + " without a volume";
        }
    }
}
