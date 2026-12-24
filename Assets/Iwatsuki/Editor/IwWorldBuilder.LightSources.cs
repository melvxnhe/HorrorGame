// IwWorldBuilder.LightSources.cs  -  what glows also gives light (graphics loop r1: LI-5, ST-4, GR-13, ST-6; DECISIONS FR-171, FR-172).
// Lit shop windows, the convenience store, sign bands, vending machines, the phone box and the small lamps at doors were emissive pictures
// only: a window of 209 / 255 stood over a pavement of 47. This step looks at the finished chunks and kit pieces of the open scene, finds the
// glowing faces by their material, joins neighbouring faces to one panel and puts one Baked light in front of each:
//   panels (glass, signs, machine fronts) -> Rectangle area light, tilted a little down, colour = mean of the emission picture over the panel;
//   small lamps (door globes, gate lamps, phone box) -> Point, on the side away from the wall, outside the globe.
// Baked only (report §7, §10.3 step 5: baked area lights are its recipe for light from windows and tubes): no draw call and no run-time light.
// It reads the geometry, not the building list, so new shops and signs get their light by themselves; the strengths are the balance block of
// IwTimeSet (shopLight, signLight, vendingLight, boothLight, porchLight).
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string SourcesRootName = "Sources";
        public static string LightGenDir { get { return labAreas != null ? LabDir + "/Light_" + labName : IwWorldConfig.GeneratedDir + "/Light"; } }      // a lab (IwWorldLab.cs) keeps its meshes to itself

        enum SourceKind { Shop, Store, Civic, Sign, Vending, Porch, Booth }

        /// <summary>Emissive material (clean name without _Night) -> kind of light source. Lit house windows are left out on purpose: they are
        /// pictures of rooms behind curtains and give no visible light on the street (tried again in r2: 2 to 3 of 255 at most, less than the noise of a quick bake).</summary>
        static readonly KeyValuePair<string, SourceKind>[] SourceMaterials =
        {
            new KeyValuePair<string, SourceKind>("IW_Bldg_ShopGlassLit", SourceKind.Shop),
            new KeyValuePair<string, SourceKind>("IW_Bldg_StoreGlass", SourceKind.Store),
            new KeyValuePair<string, SourceKind>("IW_Bldg_CivicGlassLit", SourceKind.Civic),
            new KeyValuePair<string, SourceKind>("IW_Bldg_SignBandLit", SourceKind.Sign),
            new KeyValuePair<string, SourceKind>("IW_Sign_Store", SourceKind.Sign),
            new KeyValuePair<string, SourceKind>("IW_Vend_Front_", SourceKind.Vending),
            new KeyValuePair<string, SourceKind>("IW_Bldg_PorchLamp", SourceKind.Porch),
            new KeyValuePair<string, SourceKind>("IW_Fill_LampGlass", SourceKind.Porch),
            new KeyValuePair<string, SourceKind>("IW_Fill_BoothLight", SourceKind.Booth),
        };

        /// <summary>Lanes whose doors get light in the evening too (ST-6), and how far from them a door may be.</summary>
        static readonly string[] PorchRoads = { "lane_mound", "p6_cross", "lane_a", "lane_b", "rail_road" };
        const float PorchRoadReach = 16f, PorchRouteReach = 25f;

        /// <summary>Doors a picture needs: their lamp burns in the evening whatever the dice say (FR-577). By place, because a house lamp has no id of its own (x, z; within 1 m).</summary>
        static readonly KeyValuePair<string, Vector2>[] PinnedDoors =
        {
            new KeyValuePair<string, Vector2>("front door of b_p6l_04", new Vector2(73.46f, 102.73f)),             // the one warm light at the corner of the mound lane (st_lane_corner)
            new KeyValuePair<string, Vector2>("gate lamp of b_p2se_10", new Vector2(269.61f, -28.54f)),            // the first house on the right on the way to the station (st_pref2_long)
        };

        class Glow
        {
            public SourceKind kind; public Renderer renderer; public int slot; public Material mat; public string prop;
            public readonly List<Vector3[]> tris = new List<Vector3[]>(); public readonly List<Vector2[]> uvs = new List<Vector2[]>();
            public Vector3 normal; public float area, front = -1e9f; public Bounds bounds;
            public Color light = Color.white;                       // hue (max channel 1)
            public float luma = 1f;                                 // mean emission luma over the panel
        }

        static void BuildLightSources(Result res, IwTimeSet ts, IwLayout L, Transform root)
        {
            var parent = new GameObject(SourcesRootName).transform; parent.SetParent(root, false);
            if (!ts.lampsOn) { Debug.Log("FTF-BUILD light sources: none in the " + ts.name.ToLowerInvariant() + " (lamps off)"); return; }
            var world = root.gameObject.scene.GetRootGameObjects().FirstOrDefault(g => g.name == WorldRootName);
            if (world == null) { Warn(res, "light sources: no " + WorldRootName); return; }
            Physics.SyncTransforms();
            var panels = new List<Glow>(); var lamps = new List<Glow>();
            foreach (var g in CollectGlow(world.transform)) (g.kind == SourceKind.Porch || g.kind == SourceKind.Booth ? lamps : panels).Add(g);
            var texCache = new Dictionary<Texture, Color32[]>(); var texSize = new Dictionary<Texture, Vector2Int>();
            var count = new Dictionary<SourceKind, int>();

            // ---- panels: machines standing side by side are one row (GR-13)
            var vend = panels.Where(p => p.kind == SourceKind.Vending).ToList();
            panels.RemoveAll(p => p.kind == SourceKind.Vending);
            panels.AddRange(JoinRow(vend));
            int skippedSmall = 0, skippedFar = 0; var near = new Rect(L.core.x - 30f, L.core.y - 30f, L.core.width + 60f, L.core.height + 60f); var log = new List<string>();
            foreach (var p in panels.OrderBy(p => p.kind).ThenBy(p => p.bounds.center.x).ThenBy(p => p.bounds.center.z))
            {
                EmissionOf(p, texCache, texSize);
                Vector3 n = new Vector3(p.normal.x, 0f, p.normal.z);
                if (n.sqrMagnitude < 0.25f || p.luma < 0.02f) { skippedSmall++; continue; }          // a lying face, or a dark picture
                if (!near.Contains(new Vector2(p.bounds.center.x, p.bounds.center.z))) { skippedFar++; continue; }     // the backdrop: nobody sees its pavement
                n.Normalize();
                Vector3 right = Vector3.Cross(Vector3.up, n);
                float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f, d = -1e9f; Vector3 c = p.bounds.center;
                foreach (var t in p.tris) foreach (var v in t)
                    { float x = Vector3.Dot(v - c, right); x0 = Mathf.Min(x0, x); x1 = Mathf.Max(x1, x); y0 = Mathf.Min(y0, v.y); y1 = Mathf.Max(y1, v.y); d = Mathf.Max(d, Vector3.Dot(v - c, n)); }
                d = Mathf.Max(d, p.front); float w = x1 - x0, h = y1 - y0;
                if (w * h < 0.12f) { skippedSmall++; continue; }
                float scale, tilt, maxH;
                switch (p.kind)
                {
                    case SourceKind.Sign: scale = 0.9f * ts.signLight; tilt = 40f; maxH = 1.2f; break;
                    case SourceKind.Vending: scale = 1.7f * ts.vendingLight; tilt = 16f; maxH = 1.2f; break;
                    case SourceKind.Civic: scale = 1.8f * ts.shopLight; tilt = 20f; maxH = 2.6f; break;
                    case SourceKind.Store: scale = 1.5f * ts.shopLight; tilt = 26f; maxH = 1.7f; break;
                    default: scale = 1.3f * ts.shopLight; tilt = 26f; maxH = 1.7f; break;
                }
                // the lower part of a tall window lights the pavement; the light plane stays wholly in front of the glass
                float hh = Mathf.Min(h, maxH), cy = p.kind == SourceKind.Sign ? (y0 + y1) * 0.5f : Mathf.Min(y0 + 0.05f + hh * 0.5f, (y0 + y1) * 0.5f + (h - hh) * 0.5f);
                float outBy = 0.08f + 0.5f * hh * Mathf.Sin(tilt * Mathf.Deg2Rad);
                Vector3 mid = c + right * ((x0 + x1) * 0.5f) + n * (d + outBy); mid.y = cy;
                float strength = scale * Mathf.Clamp(Mathf.Sqrt(p.luma / 0.45f), 0.6f, 1.25f);
                var go = new GameObject("Src_" + p.kind + "_" + Next(count, p.kind)); go.transform.SetParent(parent, false);
                float a = tilt * Mathf.Deg2Rad;
                go.transform.SetPositionAndRotation(mid, Quaternion.LookRotation(n * Mathf.Cos(a) + Vector3.down * Mathf.Sin(a), Vector3.up));
                var l = go.AddComponent<Light>();
                l.type = LightType.Rectangle; l.lightmapBakeType = LightmapBakeType.Baked; l.shadows = LightShadows.Soft;
                l.areaSize = new Vector2(Mathf.Max(0.3f, w - 0.1f), Mathf.Max(0.15f, hh - 0.05f));
                log.Add(go.name + " " + V(mid) + " " + F(l.areaSize.x) + "x" + F(l.areaSize.y) + " I " + F(strength) + " (" + F(p.light.r) + "," + F(p.light.g) + "," + F(p.light.b) + ") " + p.renderer.name);
                l.color = p.light; l.intensity = strength; l.range = p.kind == SourceKind.Sign ? 9f : p.kind == SourceKind.Vending ? 8f : 14f;
                if (p.kind == SourceKind.Vending)                                                  // what the light in front throws back: the machines' own faces, the wall and the ground beside them
                {
                    var back = new GameObject("Fill"); back.transform.SetParent(go.transform, false); back.transform.position = mid + n * 0.45f + Vector3.up * 0.1f;
                    var fl = back.AddComponent<Light>(); fl.type = LightType.Point; fl.lightmapBakeType = LightmapBakeType.Baked; fl.shadows = LightShadows.Soft;
                    fl.color = p.light; fl.intensity = strength * 0.5f; fl.range = 4.5f;
                }
            }

            // ---- small lamps
            var walk = L.WalkRoutes().SelectMany(r => IwLayout.Sample(r.Value, 2f).Select(s => s.Key)).ToList();
            var porch = lamps.Where(p => p.kind == SourceKind.Porch).OrderBy(p => p.bounds.center.x).ThenBy(p => p.bounds.center.z).ToList();
            var evening = EveningDoors(porch, L);
            foreach (var pin in PinnedDoors)                                                        // after the dice, so that no other door changes
            {
                var d = porch.Where(p => Vector2.Distance(new Vector2(p.bounds.center.x, p.bounds.center.z), pin.Value) < 1f).ToList();
                foreach (var p in d) evening.Add(p);
                Check(res, "pinned door lamp: " + pin.Key, d.Count == 1, d.Count + " lamps with glass that can burn within 1 m of " + pin.Value);
            }
            int lit = 0; var shells = new List<Glow>(); var swaps = new List<Glow>();
            foreach (var p in porch)
            {
                bool on = ts.night || evening.Contains(p);
                if (!on) continue;
                lit++;
                bool cold = Hash01("door" + Key(p.bounds.center)) < 0.1f;                              // a tenth is cold white
                if (!ts.night) (p.prop != null ? swaps : shells).Add(p);
                var c2 = new Vector2(p.bounds.center.x, p.bounds.center.z);
                if (walk.Count > 0 && walk.Min(q => (q - c2).sqrMagnitude) > PorchRouteReach * PorchRouteReach && !evening.Contains(p)) continue;
                var go = new GameObject("Src_Porch_" + Next(count, SourceKind.Porch)); go.transform.SetParent(parent, false);
                go.transform.position = InFrontOfLamp(p.bounds, p.prop == null ? Vector3.zero : FrontOf(p.renderer.transform, p.prop, world.transform));
                var l = go.AddComponent<Light>();
                l.type = LightType.Point; l.lightmapBakeType = LightmapBakeType.Baked; l.shadows = LightShadows.Soft;
                l.color = cold ? new Color(0.86f, 0.93f, 1f) : new Color(1f, 0.62f, 0.36f);
                l.intensity = 2.0f * ts.porchLight * Mathf.Lerp(0.85f, 1.15f, Hash01("p" + Key(p.bounds.center))); l.range = ts.night ? DoorRange(go.transform.position, L) : 4.5f;
            }
            foreach (var p in lamps.Where(p => p.kind == SourceKind.Booth))                              // the phone box burns at dusk already
            {
                var go = new GameObject("Src_Booth_" + Next(count, SourceKind.Booth)); go.transform.SetParent(parent, false);
                go.transform.position = p.bounds.center + Vector3.down * 0.25f;
                var l = go.AddComponent<Light>();
                l.type = LightType.Point; l.lightmapBakeType = LightmapBakeType.Baked; l.shadows = LightShadows.Soft;
                l.color = new Color(0.86f, 0.95f, 0.92f); l.intensity = 2.0f * ts.boothLight; l.range = 6f;
                if (!ts.night) foreach (var r in p.renderer.transform.root.GetComponentsInChildren<Renderer>().Where(r => PropId(r.transform, world.transform) == p.prop))
                    for (int i = 0; i < r.sharedMaterials.Length; i++)
                        if (r.sharedMaterials[i] != null && r.sharedMaterials[i].name.StartsWith("IW_Fill_Booth", StringComparison.Ordinal)) WearNight(world, r, i);
            }
            if (!ts.night) LightDoors(res, ts, shells, swaps, parent, world);
            Debug.Log("FTF-BUILD light sources (" + ts.name + "): " + string.Join(", ", count.OrderBy(k => k.Key).Select(k => k.Value + " " + k.Key).ToArray()) + "; doors lit " + lit + " of " + porch.Count +
                      (ts.night ? "" : " (" + shells.Count + " on houses, " + swaps.Count + " props)") + "; " + skippedSmall + " small or lying and " + skippedFar + " far panels without a light");
            Debug.Log("FTF-BUILD light panels: " + string.Join("; ", log.ToArray()));
        }

        /// <summary>How far a door lamp shines at night: 4.5 m, less where a car is parked. A car takes one probe for its whole body, so a lamp that reached its middle painted it evenly orange,
        /// from roof to sill (FR-709); the light ends before that point.</summary>
        static float DoorRange(Vector3 at, IwLayout L)
        {
            float r = 4.5f;
            foreach (var p in L.props)
                if (p.kit == "Prop_KeiCar" || p.kit == "Prop_Minivan") r = Mathf.Min(r, Mathf.Max(2.4f, new Vector2(p.pos.x - at.x, p.pos.z - at.z).magnitude - 0.6f));
            return r;
        }

        static string Next(Dictionary<SourceKind, int> count, SourceKind k) { int c; count.TryGetValue(k, out c); count[k] = c + 1; return c.ToString("00"); }
        static string Key(Vector3 p) { return Mathf.RoundToInt(p.x * 2f) + "_" + Mathf.RoundToInt(p.z * 2f); }

        // ------------------------------------------------------------------ the glowing faces of the scene

        static bool SourceOf(Material m, out SourceKind kind)
        {
            kind = SourceKind.Shop;
            if (m == null) return false;
            string n = IwMaterialBuilder.CleanName(m.name);
            foreach (var kv in SourceMaterials) if (n.StartsWith(kv.Key, StringComparison.Ordinal)) { kind = kv.Value; return true; }
            return false;
        }

        /// <summary>One Glow per panel or lamp: the triangles of the source materials (world space), joined where they lie side by side in one
        /// plane (panels, gap up to 0.45 m) or close together (lamps, 0.35 m).</summary>
        static List<Glow> CollectGlow(Transform world)
        {
            var list = new List<Glow>();
            foreach (var mr in world.GetComponentsInChildren<MeshRenderer>())
            {
                if (mr.name.IndexOf("_LOD", StringComparison.Ordinal) >= 0 && !mr.name.EndsWith("_LOD0", StringComparison.Ordinal)) continue;
                var mats = mr.sharedMaterials; Iwatsuki_MeshTris data = null;
                for (int s = 0; s < mats.Length; s++)
                {
                    SourceKind kind;
                    if (!SourceOf(mats[s], out kind)) continue;
                    if (kind != SourceKind.Porch && kind != SourceKind.Booth && !mats[s].IsKeywordEnabled("_EMISSION")) continue;     // off at this hour (doors: see EveningDoors)
                    var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                    if (data == null) data = new Iwatsuki_MeshTris(mf.sharedMesh, mr.transform.localToWorldMatrix);
                    bool lamp = kind == SourceKind.Porch || kind == SourceKind.Booth;
                    list.AddRange(Join(data.Sub(s), data.uv, data.pos, lamp, mr, s, mats[s], kind, PropId(mr.transform, world)));
                }
            }
            return list;
        }

        static string PropId(Transform t, Transform world)
        {
            var kit = world.Find("Kit");
            while (t != null && t.parent != null) { if (t.parent == kit) return t.name; t = t.parent; }
            return null;
        }

        static IEnumerable<Glow> Join(int[] idx, Vector2[] uv, Vector3[] pos, bool lamp, Renderer r, int slot, Material mat, SourceKind kind, string prop)
        {
            int n = idx.Length / 3; var parent = Enumerable.Range(0, n).ToArray();
            Func<int, int> find = null; find = i => { while (parent[i] != i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
            var b = new Bounds[n]; var nr = new Vector3[n]; var ar = new float[n];
            for (int i = 0; i < n; i++)
            {
                Vector3 p0 = pos[idx[i * 3]], p1 = pos[idx[i * 3 + 1]], p2 = pos[idx[i * 3 + 2]];
                var c = Vector3.Cross(p1 - p0, p2 - p0); ar[i] = c.magnitude * 0.5f; nr[i] = c.normalized;
                b[i] = new Bounds(p0, Vector3.zero); b[i].Encapsulate(p1); b[i].Encapsulate(p2);
            }
            float gap = lamp ? 0.35f : 0.45f;
            var order = Enumerable.Range(0, n).OrderBy(i => b[i].min.x).ToArray();
            for (int a = 0; a < n; a++)
                for (int c = a + 1; c < n; c++)
                {
                    int i = order[a], j = order[c];
                    if (b[j].min.x > b[i].max.x + gap) break;                // sorted by min.x
                    var g = b[i]; g.Expand(gap * 2f);
                    if (!g.Intersects(b[j])) continue;
                    if (!lamp && (Vector3.Dot(nr[i], nr[j]) < 0.97f || Mathf.Abs(Vector3.Dot(b[i].center - b[j].center, nr[i])) > 0.35f)) continue;
                    parent[find(i)] = find(j);
                }
            foreach (var grp in Enumerable.Range(0, n).GroupBy(i => find(i)))
            {
                var g = new Glow { kind = kind, renderer = r, slot = slot, mat = mat, prop = prop }; bool any = false; Vector3 nn = Vector3.zero;
                foreach (int i in grp)
                {
                    g.tris.Add(new[] { pos[idx[i * 3]], pos[idx[i * 3 + 1]], pos[idx[i * 3 + 2]] });
                    g.uvs.Add(uv.Length > 0 ? new[] { uv[idx[i * 3]], uv[idx[i * 3 + 1]], uv[idx[i * 3 + 2]] } : new[] { Vector2.zero, Vector2.zero, Vector2.zero });
                    nn += nr[i] * ar[i]; g.area += ar[i];
                    if (!any) { g.bounds = b[i]; any = true; } else g.bounds.Encapsulate(b[i]);
                }
                g.normal = nn.normalized;
                yield return g;
            }
        }

        /// <summary>Vending machines side by side: one panel over the whole row (three machines are one glowing wall, not three times the light).</summary>
        static List<Glow> JoinRow(List<Glow> v)
        {
            var rows = new List<Glow>();
            foreach (var g in v.OrderBy(q => q.bounds.center.x).ThenBy(q => q.bounds.center.z))
            {
                var row = rows.FirstOrDefault(r => Vector3.Dot(r.normal, g.normal) > 0.95f && r.bounds.SqrDistance(g.bounds.center) < 1.3f * 1.3f);
                if (row == null) { rows.Add(g); continue; }
                row.tris.AddRange(g.tris); row.uvs.AddRange(g.uvs); row.area += g.area; row.bounds.Encapsulate(g.bounds);
            }
            // a machine has two glowing layers (the front plate and the goods behind the glass): the bigger one is the light, in front of both
            var keep = rows.Where(r => !rows.Any(o => o != r && o.area > r.area && o.bounds.SqrDistance(r.bounds.center) < 0.5f * 0.5f)).ToList();
            foreach (var r in rows.Where(r => !keep.Contains(r)))
            {
                var k = keep.OrderBy(o => o.bounds.SqrDistance(r.bounds.center)).First();
                k.front = Mathf.Max(k.front, r.tris.SelectMany(t => t).Max(v => Vector3.Dot(v - k.bounds.center, k.normal)));
            }
            return keep;
        }

        /// <summary>Mean emission over the panel: material colour x the emission picture at sample points of every triangle.</summary>
        static void EmissionOf(Glow g, Dictionary<Texture, Color32[]> cache, Dictionary<Texture, Vector2Int> size)
        {
            var e = g.mat.GetColor("_EmissionColor"); var tex = g.mat.GetTexture("_EmissionMap") as Texture2D;
            Vector3 sum = Vector3.zero; float w = 0f;
            if (tex == null) { sum = Vector3.one; w = 1f; }
            else
            {
                Color32[] px; if (!cache.TryGetValue(tex, out px)) { Vector2Int sz; px = Pixels(tex, out sz); cache[tex] = px; size[tex] = sz; }
                var s = size[tex]; Vector2 sc = g.mat.GetTextureScale("_MainTex"), of = g.mat.GetTextureOffset("_MainTex");
                for (int t = 0; t < g.tris.Count; t++)
                {
                    float a = Vector3.Cross(g.tris[t][1] - g.tris[t][0], g.tris[t][2] - g.tris[t][0]).magnitude;
                    for (int i = 0; i < 7; i++) for (int j = 0; i + j < 7; j++)
                    {
                        float u = (i + 0.33f) / 7f, v = (j + 0.33f) / 7f;
                        var q = Vector2.Scale(g.uvs[t][0] * (1f - u - v) + g.uvs[t][1] * u + g.uvs[t][2] * v, sc) + of;
                        int x = Mathf.Clamp((int)(Mathf.Repeat(q.x, 1f) * s.x), 0, s.x - 1), y = Mathf.Clamp((int)(Mathf.Repeat(q.y, 1f) * s.y), 0, s.y - 1);
                        var c = px[y * s.x + x]; sum += new Vector3(c.r, c.g, c.b) / 255f * a; w += a;
                    }
                }
            }
            sum /= Mathf.Max(w, 1e-6f);
            var col = new Color(sum.x * e.r, sum.y * e.g, sum.z * e.b);
            float max = Mathf.Max(col.r, col.g, col.b, 1e-4f);
            g.luma = 0.299f * col.r + 0.587f * col.g + 0.114f * col.b;
            // the hue a little stronger than the picture's mean: a mean over goods and shelves is greyer than the lamps behind them
            g.light = new Color(Mathf.Pow(col.r / max, 1.5f), Mathf.Pow(col.g / max, 1.5f), Mathf.Pow(col.b / max, 1.5f));
        }

        static Color32[] Pixels(Texture2D tex, out Vector2Int size)
        {
            int w = Mathf.Min(tex.width, 512), h = Mathf.Min(tex.height, 512); size = new Vector2Int(w, h);
            var rt = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32); var old = RenderTexture.active;
            Graphics.Blit(tex, rt); RenderTexture.active = rt;
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false); t.ReadPixels(new Rect(0, 0, w, h), 0, 0); t.Apply();
            RenderTexture.active = old; RenderTexture.ReleaseTemporary(rt);
            var px = t.GetPixels32(); UnityEngine.Object.DestroyImmediate(t);
            return px;
        }

        // ------------------------------------------------------------------ doors (ST-6)

        /// <summary>The doors whose lamp burns at 18:40 already: about half of those along the lanes, chosen by position, never three lit ones in a row.</summary>
        static HashSet<Glow> EveningDoors(List<Glow> porch, IwLayout L)
        {
            var set = new HashSet<Glow>();
            foreach (var road in L.roads.Where(r => PorchRoads.Contains(r.id)).OrderBy(r => r.id, StringComparer.Ordinal))
            {
                var line = IwLayout.Sample(road.polyline, 1f);
                if (line.Count == 0) continue;
                int run = 0;
                foreach (var d in porch.Select(p =>
                         {
                             var c = new Vector2(p.bounds.center.x, p.bounds.center.z); int best = 0; float bd = 1e9f;
                             for (int i = 0; i < line.Count; i++) { float q = (line[i].Key - c).sqrMagnitude; if (q < bd) { bd = q; best = i; } }
                             return new { p, s = best, d = Mathf.Sqrt(bd) };
                         }).Where(x => x.d < PorchRoadReach).OrderBy(x => x.s).ThenBy(x => x.d).ToList())
                {
                    bool on = set.Contains(d.p) || Hash01("eve" + Key(d.p.bounds.center)) < 0.5f && run < 2;
                    // the yard with the player's bicycle: home is lit (LI-6)
                    if (d.p.prop == "pr_entrancelight_022") on = true;
                    if (on) { set.Add(d.p); run++; } else run = 0;
                }
            }
            return set;
        }

        /// <summary>Where a prop looks (WORLD.md: a kit piece's front is the -Z of its root).</summary>
        static Vector3 FrontOf(Transform t, string prop, Transform world)
        {
            while (t.parent != null && t.parent != world && t.name != prop) t = t.parent;
            return t.name == prop ? Vector3.ProjectOnPlane(-t.forward, Vector3.up).normalized : Vector3.zero;
        }

        /// <summary>A point 0.25 m outside the globe, on the side away from the nearest wall and a little lower, in free air. A lamp on a post in the
        /// open has no such side: there it is the front (inside its own globe the light would reach nothing).</summary>
        static Vector3 InFrontOfLamp(Bounds b, Vector3 front)
        {
            Vector3 c = b.center, away = Vector3.zero; float r = Mathf.Max(b.extents.x, b.extents.z);
            for (int i = 0; i < 16; i++)
            {
                float a = i * Mathf.PI / 8f; var d = new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)); RaycastHit h;
                float free = Physics.Raycast(c + d * (r + 0.03f), d, out h, 1.5f, ~0, QueryTriggerInteraction.Ignore) ? h.distance : 1.5f;
                away += d * free;
            }
            away.y = 0f;
            if (away.sqrMagnitude < 0.5f) away = front.sqrMagnitude > 0.5f ? front : Vector3.back; else away.Normalize();
            var p = c + away * (r + 0.25f) + Vector3.down * 0.05f;
            for (int k = 0; k < 4 && Physics.CheckSphere(p, 0.05f, ~0, QueryTriggerInteraction.Ignore); k++) p = Vector3.Lerp(p, c + away * (r + 0.06f), 0.4f);
            return p;
        }

        /// <summary>Evening: the chosen door lamps glow. A house's lamp is part of its merged chunk, whose lamp material stays dark, so the lit
        /// ones get a thin glowing skin 4 mm outside the globe (one mesh for the town); a gate-light prop just wears the glowing material.</summary>
        static void LightDoors(Result res, IwTimeSet ts, List<Glow> houses, List<Glow> props, Transform parent, GameObject world)
        {
            foreach (var g in props) WearNight(world, g.renderer, g.slot);
            var glow = RegistryMaterial("IW_Bldg_PorchLamp" + IwMaterialBuilder.NightSuffix);
            if (houses.Count == 0 || glow == null) { if (glow == null) Warn(res, "door lamps: no material IW_Bldg_PorchLamp" + IwMaterialBuilder.NightSuffix); return; }
            var v = new List<Vector3>(); var nrm = new List<Vector3>(); var tri = new List<int>();
            foreach (var g in houses)
                foreach (var t in g.tris)
                {
                    var n = Vector3.Cross(t[1] - t[0], t[2] - t[0]).normalized;
                    foreach (var p in t) { tri.Add(v.Count); v.Add(p + ((p - g.bounds.center).normalized * 0.5f + n * 0.5f).normalized * 0.004f); nrm.Add(n); }
                }
            var mesh = new Mesh { name = "Iw_LitDoors", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            mesh.SetVertices(v); mesh.SetNormals(nrm); mesh.SetTriangles(tri, 0); mesh.RecalculateBounds();
            var go = new GameObject("LitDoors"); go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = SaveMesh(mesh, "LitDoors_" + ts.name);
            var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = glow; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off; r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
        }

        /// <summary>A slot of a night-only glowing material glows in the evening scene as well (also when the time of day is switched at run time).</summary>
        static void WearNight(GameObject world, Renderer r, int slot)
        {
            var mats = r.sharedMaterials;
            var lit = RegistryMaterial(IwMaterialBuilder.CleanName(mats[slot].name).Replace(IwMaterialBuilder.NightSuffix, "") + IwMaterialBuilder.NightSuffix);
            if (lit == null) return;
            mats[slot] = lit; r.sharedMaterials = mats;
            var em = world.GetComponent<Iwatsuki.IwNightEmissives>();
            if (em == null) return;
            for (int i = 0; i < em.slots.Count; i++)
                if (em.slots[i].renderer == r && em.slots[i].index == slot) { var s = em.slots[i]; s.evening = lit; em.slots[i] = s; }
        }

        /// <summary>Generated mesh as an asset in Generated/Light; an existing asset is overwritten in place, so scenes keep their reference.</summary>
        static Mesh SaveMesh(Mesh m, string name)
        {
            IwEditorUtil.EnsureFolder(LightGenDir);
            string path = LightGenDir + "/" + name + ".asset"; m.name = name;
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old == null) { AssetDatabase.CreateAsset(m, path); return m; }
            IwEditorUtil.CopyMesh(m, old); EditorUtility.SetDirty(old);
            UnityEngine.Object.DestroyImmediate(m);
            return old;
        }

        /// <summary>Positions (world), UVs and triangles of an imported mesh, readable or not.</summary>
        class Iwatsuki_MeshTris
        {
            public readonly Vector3[] pos; public readonly Vector2[] uv; readonly int[][] sub;
            public Iwatsuki_MeshTris(Mesh m, Matrix4x4 toWorld)
            {
                using (var arr = MeshUtility.AcquireReadOnlyMeshData(m))
                {
                    var d = arr[0]; int n = d.vertexCount;
                    using (var p = new Unity.Collections.NativeArray<Vector3>(n, Unity.Collections.Allocator.Temp))
                    { d.GetVertices(p); pos = p.ToArray(); }
                    uv = new Vector2[0];
                    if (d.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0))
                        using (var u = new Unity.Collections.NativeArray<Vector2>(n, Unity.Collections.Allocator.Temp)) { d.GetUVs(0, u); uv = u.ToArray(); }
                    sub = new int[d.subMeshCount][];
                    for (int s = 0; s < sub.Length; s++)
                    {
                        if (d.GetSubMesh(s).topology != MeshTopology.Triangles) { sub[s] = new int[0]; continue; }
                        using (var t = new Unity.Collections.NativeArray<int>(d.GetSubMesh(s).indexCount, Unity.Collections.Allocator.Temp)) { d.GetIndices(t, s); sub[s] = t.ToArray(); }
                    }
                }
                bool flip = toWorld.determinant < 0f;
                for (int i = 0; i < pos.Length; i++) pos[i] = toWorld.MultiplyPoint3x4(pos[i]);
                if (flip) foreach (var t in sub) for (int i = 0; i + 2 < t.Length; i += 3) { int q = t[i]; t[i] = t[i + 1]; t[i + 1] = q; }
            }
            public int[] Sub(int s) { return s < sub.Length ? sub[s] : new int[0]; }
        }
    }
}
