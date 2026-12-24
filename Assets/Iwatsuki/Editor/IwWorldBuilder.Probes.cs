// IwWorldBuilder.Probes.cs  -  where the light probes sit (report §10.3 step 9; graphics loop r1: GR-1, LI-8; DECISIONS FR-173).
// Kit props, plants, cars and people take their light from the probes only. Until now 1161 of 6247 probes were black: they had been placed at
// the middle of every prop, i.e. inside cars, trunks and walls, and in front of a lit shop there was none at all. Now:
//   - along every road at 0.1 / 0.5 / 2.5 / 6 m (8 m apart), and on the driving lanes every 4 m at 0.4 and 1.4 m (cars, bicycles, people);
//   - round every prop and trunk a ring outside it, never a point inside it; crowns get a ring outside the leaves;
//   - round every lamp two rings (1.5 and 4 m), a row along every lit window and in front of every machine: the light changes there;
//   - every candidate inside a solid (house, wall, car) or touching a surface is dropped;
//   - last, so that nothing above moves (FR-552): one probe over every patch of weeds in reach of a lamp, a porch light or a small lamp that has none
//     near it. A place among high leaves is dropped: the leaves shade it in the full bake.
// BlackProbes finds what is still wrong after a bake; Bake() fails on it, so the old state cannot come back.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        const float ProbeRingCell = 0.5f;                     // dense places: at most one probe per half metre
        const string ProbeGroupName = "LightProbes";
        const int ProbeBudget = 14500;                        // about 1.5 MB of coefficients per scene (FR-552)

        class ProbeSet
        {
            readonly HashSet<Vector3Int> fine = new HashSet<Vector3Int>(), coarse = new HashSet<Vector3Int>();
            public readonly List<Vector3> pts = new List<Vector3>();
            public int inside;

            static Vector3Int Cell(Vector3 p, float c) { return new Vector3Int(Mathf.RoundToInt(p.x / c), Mathf.RoundToInt(p.y / (c * 0.8f)), Mathf.RoundToInt(p.z / c)); }

            /// <summary>dense: rings and rows (0.5 m cells); else the road grid (2 m cells, and not where a dense probe is near).</summary>
            public void Add(Vector3 p, bool dense)
            {
                var c = Cell(p, dense ? ProbeRingCell : IwWorldConfig.ProbeDedupCell);
                if (dense ? fine.Contains(c) : coarse.Contains(c)) return;
                if (InSolid(p)) { inside++; return; }
                fine.Add(Cell(p, ProbeRingCell)); coarse.Add(Cell(p, IwWorldConfig.ProbeDedupCell));
                pts.Add(p);
            }
            public void Ring(Vector3 c, float r, int n, float phase, params float[] heights)
            {
                for (int i = 0; i < n; i++)
                {
                    float a = phase + i * Mathf.PI * 2f / n;
                    foreach (var h in heights) Add(new Vector3(c.x + Mathf.Sin(a) * r, c.y + h, c.z + Mathf.Cos(a) * r), true);
                }
            }
        }

        static readonly Vector3[] SolidRays = { new Vector3(0, 1, 0), new Vector3(1, 0.12f, 0.1f), new Vector3(-1, 0.12f, -0.1f), new Vector3(0.1f, 0.12f, 1), new Vector3(-0.1f, 0.12f, -1),
                                                new Vector3(0.7f, 0.15f, 0.7f), new Vector3(-0.7f, 0.15f, 0.7f), new Vector3(0.7f, 0.15f, -0.7f), new Vector3(-0.7f, 0.15f, -0.7f) };

        /// <summary>Inside a house, wall or prop, or closer than 0.1 m to a surface. Chunk colliders are open meshes, so "inside" = four of nine rays
        /// meet the back of a face first (the same ray, cast with and without back faces, ends earlier with them).</summary>
        public static bool InSolid(Vector3 p) { return Physics.CheckSphere(p, 0.1f, ~0, QueryTriggerInteraction.Ignore) || BackFaces(p) >= 4 || InSlit(p) || InCrown(p); }

        /// <summary>In the gap between two houses (less than 1.1 m): no light arrives there, and things standing in front of the gap must not take its black.</summary>
        static bool InSlit(Vector3 p)
        {
            foreach (var d in new[] { new Vector3(1, 0, 0), new Vector3(0, 0, 1), new Vector3(0.707f, 0, 0.707f), new Vector3(0.707f, 0, -0.707f) })
            {
                RaycastHit a, b;
                if (Physics.Raycast(p, d, out a, 1.1f, ~0, QueryTriggerInteraction.Ignore) && Physics.Raycast(p, -d, out b, 1.1f, ~0, QueryTriggerInteraction.Ignore) && a.distance + b.distance < 1.1f) return true;
            }
            return false;
        }

        /// <summary>Leaves have no colliders, but the light baker sees the backs of a thousand cards round a point inside a crown: black.</summary>
        static bool InCrown(Vector3 p) { foreach (var c in crowns) { var d = p - c.Key; if (d.x * d.x / (c.Value.x * c.Value.x) + d.z * d.z / (c.Value.x * c.Value.x) + d.y * d.y / (c.Value.y * c.Value.y) < 1f) return true; } return false; }
        static readonly List<KeyValuePair<Vector3, Vector2>> crowns = new List<KeyValuePair<Vector3, Vector2>>();     // centre, (radius, half height)

        static void FindCrowns(IwLayout L)
        {
            crowns.Clear();
            foreach (var v in L.vegetation)
                if (v.height > 2.5f && v.radius > 0.7f) crowns.Add(new KeyValuePair<Vector3, Vector2>(new Vector3(v.pos.x, SoilHeight(v.pos) + v.height * 0.62f, v.pos.y), new Vector2(v.radius * 0.9f, v.height * 0.36f)));
        }

        /// <summary>Height of the soil at a plant (the mound rises to 7 m; everything else is near 0).</summary>
        static float SoilHeight(Vector2 p)
        {
            float y = 0f;
            foreach (var h in Physics.RaycastAll(new Vector3(p.x, 60f, p.y), Vector3.down, 61f, ~0, QueryTriggerInteraction.Ignore))
                if (h.point.y > y && (h.collider.name.StartsWith("Nature_", StringComparison.Ordinal) || h.collider.name.StartsWith("Streets_Ground", StringComparison.Ordinal))) y = h.point.y;
            return y;
        }

        /// <summary>How many of the SolidRays meet the back of a face first.</summary>
        static int BackFaces(Vector3 p)
        {
            bool old = Physics.queriesHitBackfaces; int back = 0;
            try
            {
                foreach (var d in SolidRays)
                {
                    RaycastHit a, b;
                    Physics.queriesHitBackfaces = true;
                    if (!Physics.Raycast(p, d, out a, 60f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    Physics.queriesHitBackfaces = false;
                    float front = Physics.Raycast(p, d, out b, 60f, ~0, QueryTriggerInteraction.Ignore) ? b.distance : 1e9f;
                    if (a.distance < front - 0.002f) back++;
                }
            }
            finally { Physics.queriesHitBackfaces = old; }
            return back;
        }

        static void BuildProbes(Result res, IwTimeSet ts, IwLayout L)
        {
            var root = new GameObject(ProbesRootName).transform;
            var lpg = PlaceLightProbes(res, L, root);

            // reflection probes along the walk route and at every spawn; none where their intensity is 0 (evening, night): they add nothing to the
            // picture, but renderers under different probes cannot share a batch (FR-86)
            var refl = new List<Vector3>();
            if (ts.reflectionIntensity > 0f)
            foreach (var route in L.WalkRoutes())
                foreach (var s in IwLayout.Sample(route.Value, IwWorldConfig.ReflectionProbeSpacing)) refl.Add(new Vector3(s.Key.x, 2f, s.Key.y));
            if (ts.reflectionIntensity > 0f)
            foreach (var s in L.spawns) if (!refl.Any(p => Vector2.Distance(new Vector2(p.x, p.z), new Vector2(s.pos.x, s.pos.z)) < 15f)) refl.Add(new Vector3(s.pos.x, 2f, s.pos.z));
            int i = 0;
            foreach (var p in refl)
            {
                var go = new GameObject("ReflectionProbe_" + (i++).ToString("00")); go.transform.SetParent(root, false); go.transform.position = p;
                var rp = go.AddComponent<ReflectionProbe>();
                rp.mode = ReflectionProbeMode.Baked; rp.resolution = IwWorldConfig.ReflectionProbeResolution;
                rp.size = IwWorldConfig.ReflectionProbeSize; rp.center = new Vector3(0f, IwWorldConfig.ReflectionProbeSize.y * 0.5f - 2f, 0f);
                rp.boxProjection = false; rp.intensity = ts.reflectionIntensity; rp.importance = 1; rp.blendDistance = 5f;
                rp.hdr = true;
            }
            Debug.Log("FTF-BUILD probes: " + lpg.probePositions.Length + " light probes, " + refl.Count + " reflection probes (intensity " + F(ts.reflectionIntensity) + ")");
        }

        /// <summary>The light-probe group `LightProbes` under `root` (an old one is replaced). Works on the open scene: colliders decide what is air.</summary>
        static LightProbeGroup PlaceLightProbes(Result res, IwLayout L, Transform root)
        {
            var old = root.Find(ProbeGroupName); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            Physics.SyncTransforms(); FindCrowns(L);
            var set = new ProbeSet(); var log = new List<string>(); int last = 0;
            Action<string> note = n => { log.Add(n + " " + (set.pts.Count - last)); last = set.pts.Count; };
            var world = root.gameObject.scene.GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName);

            if (world != null) { SetMachineLights(world.transform); int trees = SetTreeLights(world.transform); if (trees > 0) Debug.Log("FTF-BUILD trees over a low light with a volume of their own: " + trees); }      // IwWorldBuilder.Plants.cs; here because the first asks the colliders too
            var lights = L.lamps.Select(l => new Vector2(l.pos.x, l.pos.z)).ToList();       // what throws a pool on the ground

            // 1. where the light changes: lamps, windows, machines
            foreach (var lp in L.lamps)
            {
                float reach = lp.kind == "security" ? 0.75f : lp.kind == "port_post" ? 0.6f : 1f;
                var foot = new Vector3(lp.pos.x, 0f, lp.pos.z); float ph = Hash01(lp.id) * 0.7f;
                set.Ring(foot, 1.5f * reach, 6, ph, 0.4f, 1.4f, 3f);
                set.Ring(foot, 4f * reach, 8, ph + 0.39f, 0.4f, 1.4f, 3f);
            }
            note("lamps");
            var sources = root.gameObject.scene.GetRootGameObjects().Where(g => g.name == LightsRootName).Select(g => g.transform.Find(SourcesRootName)).FirstOrDefault(t => t != null);
            if (sources != null)
                foreach (var l in sources.GetComponentsInChildren<Light>(true))
                {
                    var c = l.transform.position; if (c.y > 6f) continue;
                    if (l.type == LightType.Rectangle)
                    {
                        var n = Vector3.ProjectOnPlane(l.transform.forward, Vector3.up).normalized; var r = Vector3.Cross(Vector3.up, n);
                        bool sign = l.name.StartsWith("Src_Sign", StringComparison.Ordinal), vend = l.name.StartsWith("Src_Vending", StringComparison.Ordinal);
                        int k = Mathf.Max(1, Mathf.RoundToInt(l.areaSize.x / 2f));
                        for (int i = 0; i < k; i++)
                        {
                            var q = c + r * ((i + 0.5f) / k - 0.5f) * l.areaSize.x; q.y = 0f;
                            foreach (var o in sign ? new[] { 1.5f } : vend ? new[] { 0.6f, 1.8f } : new[] { 0.6f, 1.8f, 3.5f })
                                foreach (var h in new[] { 0.4f, 1.4f }) set.Add(q + n * o + Vector3.up * h, true);
                        }
                    }
                    else { set.Ring(new Vector3(c.x, 0f, c.z), 0.9f, 4, Hash01(l.name), 0.4f, 1.4f); lights.Add(new Vector2(c.x, c.z)); }
                }
            note("windows, machines, doors");

            // 2. round every prop, outside it (kit colliders give the real footprint)
            var kit = world != null ? world.transform.Find("Kit") : null;
            if (kit != null)
                foreach (Transform t in kit)
                {
                    var bc = t.GetComponent<BoxCollider>(); if (bc == null) continue;
                    Vector3 c = t.TransformPoint(bc.center - Vector3.up * bc.size.y * 0.5f), s = bc.size;
                    if (c.y > 1.5f || Mathf.Max(s.x, s.z) < 0.3f && s.y < 0.5f) continue;                     // wall plates, tiny things: the road grid is enough
                    foreach (var d in new[] { Vector3.forward, Vector3.back, Vector3.left, Vector3.right })
                    {
                        var o = t.TransformDirection(d) * ((Mathf.Abs(d.x) > 0f ? s.x : s.z) * 0.5f + 0.35f);
                        foreach (var h in s.y > 1.6f && Mathf.Max(s.x, s.z) > 0.6f ? new[] { 0.1f, 0.9f, 2.2f } : s.y > 0.6f ? new[] { 0.1f, 0.9f } : new[] { 0.3f }) set.Add(c + o + Vector3.up * h, true);
                    }
                }
            note("props");

            // 3. plants: round the trunk, and for trees outside the crown
            foreach (var v in L.vegetation)
            {
                var foot = new Vector3(v.pos.x, SoilHeight(v.pos), v.pos.y); float ph = Hash01(v.id) * 1.5f;
                if (v.kind == "weeds" || v.kind == "grass_patch" || v.kind == "crop_row") continue;                  // knee-high and everywhere: the grid and their neighbours do
                if (v.height < 1.6f) { set.Add(foot + Vector3.up * (v.height + 0.35f), false); set.Ring(foot, Mathf.Max(0.5f, v.radius + 0.2f), 2, ph, 0.3f); continue; }
                if (!L.core.Contains(v.pos)) continue;                                                  // the backdrop's trees: the road grid does
                if (foot.y > 1f) { set.Add(foot + Vector3.up * (v.height + 0.5f), false); continue; }   // the wood on the mound: crown in crown, air only above
                set.Ring(foot, 1f, 4, ph, 0.1f, 1.5f);
                set.Ring(foot, Mathf.Max(1f, v.radius * 1.05f), 4, ph + 0.78f, v.height * 0.35f, v.height * 0.75f);
                set.Add(foot + Vector3.up * (v.height + 0.5f), true);
            }
            foreach (var s in L.spawns) set.Add(s.pos + Vector3.up * s.eyeHeight, true);
            note("plants, spawns");

            // 4. the road grid
            foreach (var r in L.roads)
            {
                foreach (var s in IwLayout.Sample(r.polyline, IwWorldConfig.ProbeRoadSpacing))
                {
                    var n = new Vector2(s.Value.y, -s.Value.x);
                    foreach (float off in new[] { 0f, r.width * 0.5f + 2f, -(r.width * 0.5f + 2f) })
                        foreach (float h in IwWorldConfig.ProbeHeights) set.Add(new Vector3(s.Key.x + n.x * off, h, s.Key.y + n.y * off), false);
                }
                foreach (var s in IwLayout.Sample(r.polyline, 4f))
                {
                    if (!L.core.Contains(s.Key)) continue;                                  // nobody comes near the backdrop roads
                    var n = new Vector2(s.Value.y, -s.Value.x);
                    foreach (float off in r.width > 5.5f ? new[] { r.width * 0.25f, -r.width * 0.25f } : new[] { 0f })
                        foreach (float h in new[] { 0.4f, 1.4f }) set.Add(new Vector3(s.Key.x + n.x * off, h, s.Key.y + n.y * off), true);
                }
            }
            note("roads and lanes");

            // 5. over the weeds
            WeedProbes(set, Leaves(world != null ? world.transform.Find("Chunks") : null), lights);
            note("weeds");

            var lpg = new GameObject(ProbeGroupName).AddComponent<LightProbeGroup>();
            lpg.transform.SetParent(root, false);
            lpg.probePositions = set.pts.ToArray();
            Check(res, "light probes within the budget of " + ProbeBudget, set.pts.Count <= ProbeBudget, set.pts.Count + " (" + string.Join(", ", log.ToArray()) + "); " + set.inside + " places inside a solid dropped");
            PlaceShrineProbes(root);                                                    // IwWorldBuilder.Plants.cs
            return lpg;
        }

        const float WeedCell = 1.5f, WeedFree = 1f, WeedLampReach = 7f;

        /// <summary>One probe PlantLow above the ground over every patch of weeds (WeedCell) within WeedLampReach of a light, unless one stands within WeedFree. The
        /// rings go round the lamps, the weeds stand along the walls: between the two the light was guessed across the edge of the pool.</summary>
        static void WeedProbes(ProbeSet set, Dictionary<Vector2Int, float> leaves, List<Vector2> lights)
        {
            var have = set.pts.Where(p => p.y > 0.2f && p.y < 0.8f).Select(p => new Vector2(p.x, p.z)).ToList(); var grid = new Dictionary<Vector2Int, List<Vector2>>();
            Func<Vector2, Vector2Int> at = q => new Vector2Int(Mathf.FloorToInt(q.x / WeedFree), Mathf.FloorToInt(q.y / WeedFree));
            Action<Vector2> put = q => { List<Vector2> l; var c = at(q); if (!grid.TryGetValue(c, out l)) grid[c] = l = new List<Vector2>(); l.Add(q); };
            foreach (var q in have) put(q);
            Func<Vector2, bool> free = q => { var c = at(q); List<Vector2> l; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) if (grid.TryGetValue(c + new Vector2Int(x, y), out l) && l.Any(o => (o - q).sqrMagnitude < WeedFree * WeedFree)) return false; return true; };
            foreach (var patch in leaves.Keys.GroupBy(c => new Vector2Int(Mathf.FloorToInt((c.x + 0.5f) * LeafCell / WeedCell), Mathf.FloorToInt((c.y + 0.5f) * LeafCell / WeedCell))).OrderBy(g => g.Key.x).ThenBy(g => g.Key.y))
            {
                var m = Vector2.zero; int n = 0; foreach (var c in patch) { m += new Vector2(c.x + 0.5f, c.y + 0.5f) * LeafCell; n++; }
                m /= n; if (!lights.Any(l => (l - m).sqrMagnitude < WeedLampReach * WeedLampReach)) continue;
                foreach (var o in new[] { Vector2.zero, new Vector2(0.45f, 0f), new Vector2(-0.45f, 0f), new Vector2(0f, 0.45f), new Vector2(0f, -0.45f) })
                {
                    var q = m + o; var p = new Vector3(q.x, PlantLow, q.y); if (!free(q) || Among(leaves, p)) continue;
                    int before = set.pts.Count; set.Add(p, true); if (set.pts.Count > before) { put(q); break; }
                }
            }
        }

        const float LeafCell = 0.25f;
        /// <summary>Height of the leaves of the weeds and shrubs, in squares of LeafCell.</summary>
        static Dictionary<Vector2Int, float> Leaves(Transform chunks)
        {
            var top = new Dictionary<Vector2Int, float>(); if (chunks == null) return top;
            foreach (var mf in chunks.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!mf.name.StartsWith("Nature_Weeds", StringComparison.Ordinal) || IsFarPart(mf.name) || mf.sharedMesh == null) continue;
                var m = mf.transform.localToWorldMatrix; var v = mf.sharedMesh.vertices;
                foreach (var a in v) { var w = m.MultiplyPoint3x4(a); var c = new Vector2Int(Mathf.FloorToInt(w.x / LeafCell), Mathf.FloorToInt(w.z / LeafCell)); float y; if (!top.TryGetValue(c, out y) || w.y > y) top[c] = w.y; }
            }
            return top;
        }
        /// <summary>Do leaves beside `p` (its square and the eight round it) reach higher than `p`?</summary>
        static bool Among(Dictionary<Vector2Int, float> leaves, Vector3 p)
        {
            var c = new Vector2Int(Mathf.FloorToInt(p.x / LeafCell), Mathf.FloorToInt(p.z / LeafCell)); float y;
            for (int i = -1; i <= 1; i++) for (int k = -1; k <= 1; k++) if (leaves.TryGetValue(c + new Vector2Int(i, k), out y) && y > p.y) return true;
            return false;
        }

        // ------------------------------------------------------------------ after the bake

        /// <summary>Probes within `reach` of a road that hold next to nothing (below 5 % of the median probe of the scene): inside something, or in a
        /// place no light reaches. The town's own probes only: the cafe has a group of its own, and at night its lamps are run-time lights.</summary>
        public static List<Vector3> BlackProbes(IwLayout L, float reach, out int looked)
        {
            looked = 0; var bad = new List<Vector3>();
            var lp = LightmapSettings.lightProbes; if (lp == null) return bad;
            var pos = lp.positions; var sh = lp.bakedProbes;
            var dc = sh.Select(s => 0.299f * s[0, 0] + 0.587f * s[1, 0] + 0.114f * s[2, 0]).ToArray();
            var lines = L.roads.Select(r => new KeyValuePair<float, List<Vector2>>(r.width * 0.5f, IwLayout.Sample(r.polyline, 4f).Select(k => k.Key).ToList())).ToList();
            float black = 0.05f * dc.OrderBy(v => v).ElementAt(dc.Length / 2);
            var rooms = new List<Bounds>();                                       // of the other groups
            foreach (var g in UnityEngine.Object.FindObjectsByType<LightProbeGroup>(FindObjectsSortMode.None).Where(g => g.name != ProbeGroupName && g.probePositions.Length > 0))
            {
                var b = new Bounds(g.transform.TransformPoint(g.probePositions[0]), Vector3.one * 0.1f);
                foreach (var q in g.probePositions) b.Encapsulate(g.transform.TransformPoint(q));
                rooms.Add(b);
            }
            for (int i = 0; i < pos.Length; i++)
            {
                if (rooms.Any(b => b.Contains(pos[i]))) continue;
                var p = new Vector2(pos[i].x, pos[i].z);
                if (!lines.Any(k => k.Value.Any(q => (q - p).sqrMagnitude < (reach + k.Key) * (reach + k.Key)))) continue;
                if (pos[i].y > 3.2f) continue;                                   // above people, cars and small trees
                looked++; if (dc[i] < black) bad.Add(pos[i]);
            }
            return bad;
        }

        /// <summary>For the log: what stands round a black probe.</summary>
        static string AboutProbe(Vector3 p)
        {
            var near = Physics.OverlapSphere(p, 0.6f, ~0, QueryTriggerInteraction.Ignore).Select(c => c.name).Distinct().Take(3).ToArray(); RaycastHit h;
            return V(p) + " back " + BackFaces(p) + "/" + SolidRays.Length + " near [" + string.Join(" ", near) + "] up " + (Physics.Raycast(p, Vector3.up, out h, 60f) ? F(h.distance) + " " + h.collider.name : "sky");
        }
    }
}
