// StationBuilder.Higashi.Wear.cs  -  Higashi-Iwatsuki (TD-07): what makes the end of the line look left alone (critics' round 7, FR-686 to
// FR-689). Weeds at the fences, behind the station and where the platform ends; soot, rust, lime and ivy on the bare walls; downpipes, vents
// and air conditioners; a telephone box and a drinks machine without power; one lamp over the empty level crossing. Everything is made of
// pictures, materials and kits that the town has. No story, no words that are not in the town already.
// Lighting: the green reads light probes at a place named here (LightFrom), the marks have light texels of their own like the wall under them.
using System.Collections.Generic;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using HL = Game.RailLayout.Higashi;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== green

        /// <summary>Cards of the town's weed picture (IW_Nature_WeedAtlas, shader IW/Foliage: one quad shows both sides; vertex colour R open, G 1 - wind, B 1 - yellow).</summary>
        sealed class Green
        {
            public readonly string name; public int clumps;
            public readonly List<Vector3> v = new List<Vector3>(), n = new List<Vector3>(); public readonly List<Vector2> uv = new List<Vector2>(); public readonly List<Color32> c = new List<Color32>(); public readonly List<int> t = new List<int>();
            public Green(string name) { this.name = name; }
        }

        /// <summary>One plant of the picture: its box in pixels of the 2048 x 1024 page (y from above).</summary>
        struct Weed { public float x0, x1, y0, y1; public Weed(float a, float b, float c, float d) { x0 = a; x1 = b; y0 = c; y1 = d; } public float Aspect { get { return (x1 - x0) / (y1 - y0); } } }
        static readonly Weed WGrass = new Weed(0f, 477f, 19f, 511f), WSeed = new Weed(546f, 982f, 1f, 511f), WDaisy = new Weed(1140f, 1404f, 14f, 511f), WMugwort = new Weed(1697f, 1942f, 98f, 511f), WLow = new Weed(1f, 488f, 777f, 1023f), WDry = new Weed(1538f, 2046f, 547f, 1023f);

        /// <summary>A clump: two crossed cards with their foot 4 cm in the ground.</summary>
        static void Clump(Green g, Vector3 p, float h, Weed w, Rng r)
        {
            float half = h * w.Aspect * 0.5f, yaw = r.Range(0f, 180f); var dry = (byte)Mathf.RoundToInt(255f * r.Range(0.35f, 1f)); var sway = (byte)Mathf.RoundToInt(255f * (1f - 0.55f * Mathf.Min(1f, h))); g.clumps++;
            for (int k = 0; k < 2; k++)
            {
                var side = Yaw(yaw + k * r.Range(70f, 110f)) * Vector3.right; var lean = V3(r.Range(-0.10f, 0.10f), 0f, r.Range(-0.10f, 0.10f)) * h; bool flip = r.Next() < 0.5f; int b = g.v.Count;
                foreach (float s in new[] { -1f, 1f })
                    foreach (float up in new[] { 0f, 1f })
                    {
                        g.v.Add(p + side * (s * half) + lean * up + Vector3.up * (up * h - 0.04f)); g.n.Add((Vector3.up + side * (s * 0.5f)).normalized);
                        g.uv.Add(new Vector2((s < 0f != flip ? w.x0 : w.x1) / 2048f, 1f - (up > 0f ? w.y0 : w.y1) / 1024f)); g.c.Add(up > 0f ? new Color32(255, sway, dry, 255) : new Color32(90, 255, dry, 255));
                    }
                g.t.AddRange(new[] { b, b + 1, b + 3, b, b + 3, b + 2 });
            }
        }

        /// <summary>`tries` places in a rectangle, kept where a slow pattern says so (weeds stand in groups, not in rows). tall: 0 low and fresh .. 1 high and dry.</summary>
        static void Weeds(Green g, float x0, float x1, float z0, float z1, float y, int tries, float hMin, float hMax, float tall, uint seed, float bare = 0.35f)
        {
            var r = new Rng(unchecked(seed * 2654435761u + 11u));
            for (int i = 0; i < tries; i++)
            {
                float x = r.Range(x0, x1), z = r.Range(z0, z1), q = r.Next(), big = r.Next(); var own = new Rng(unchecked((seed * 1024u + (uint)i + 1u) * 2654435761u));
                float thick = 0.5f + 0.25f * Mathf.Sin(x * 0.83f + seed % 7) + 0.25f * Mathf.Sin(z * 1.07f + x * 0.31f + seed % 5); if (thick < bare) continue;
                float h = Mathf.Lerp(hMin, hMax, Mathf.Pow(big, 1.4f) * Mathf.Min(1f, 0.45f + thick));
                var w = h < 0.26f ? (q < 0.45f ? WLow : WGrass) : q < tall * 0.55f && h > 0.55f ? WDry : q < 0.62f ? WGrass : q < 0.86f ? WSeed : q < 0.95f ? WMugwort : WDaisy;
                if (h < 0.26f && q < 0.45f) h *= 0.6f;                              // the low leaves are twice as wide as high
                Clump(g, V3(x, y, z), h, w, own);
            }
        }

        static void EmitGreen(Green g, Transform parent, Vector3 lightAt)
        {
            if (g.v.Count == 0) return;
            var m = new Mesh { name = "Station_" + g.name }; if (g.v.Count > 65000) m.indexFormat = IndexFormat.UInt32;
            m.SetVertices(g.v); m.SetNormals(g.n); m.SetUVs(0, g.uv); m.SetColors(g.c); m.subMeshCount = 1; m.SetTriangles(g.t, 0, true); m.RecalculateBounds();
            var mesh = SaveMesh(m, "Station_" + g.name); var go = new GameObject(g.name); go.transform.SetParent(parent, false); StationSpace(go.transform);
            go.AddComponent<MeshFilter>().sharedMesh = mesh; var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = TownMaterial("IW_Nature_WeedAtlas", g.name);
            r.shadowCastingMode = ShadowCastingMode.Off;                            // a card throws the shadow of a board into 5 texels per metre
            GameObjectUtility.SetStaticEditorFlags(go, StaticFlags & ~StaticEditorFlags.OccluderStatic); r.receiveGI = ReceiveGI.LightProbes; LightFrom(go, lightAt);
            s_renderers++; s_vertices += g.v.Count; Log("  green " + g.name + ": " + g.clumps + " clumps, " + g.t.Count / 3 + " triangles");
        }

        // ================================================================== marks on walls

        /// <summary>Marks of the town's page Bldg_WallMarks (IW_Bldg_WallMarks, blended), 8 mm in front of their wall. Drawn into a batch of its own (HBuildWear).</summary>
        static MB s_marks;
        static readonly Dictionary<string, Rect> MarkUV = new Dictionary<string, Rect>              // Bldg_WallMarks_index.json
        {
            { "soot", Rect.MinMaxRect(0.501f, 0.354f, 0.577f, 0.662f) }, { "rust", Rect.MinMaxRect(0.4385f, 0.354f, 0.499f, 0.662f) }, { "lime", Rect.MinMaxRect(0.5791f, 0.416f, 0.6396f, 0.662f) },
            { "crack", Rect.MinMaxRect(0.6416f, 0.354f, 0.7177f, 0.662f) }, { "ivy", Rect.MinMaxRect(0.751f, 0.166f, 0.999f, 0.662f) },
            { "grey", Rect.MinMaxRect(0.001f, 0.416f, 0.124f, 0.662f) }, { "pale", Rect.MinMaxRect(0.126f, 0.416f, 0.249f, 0.662f) }, { "long", Rect.MinMaxRect(0.251f, 0.541f, 0.4365f, 0.662f) },
        };
        /// <summary>One mark on the wall plane `face` (alongX: z = face, else x = face) that looks to `o`: middle `a` along the wall, upper edge y, w wide, h high.</summary>
        static void Mark(string id, bool alongX, float face, float o, float a, float y, float w, float h, bool flip = false, float off = 0.008f)
        {
            if (s_marks == null) return; var u = MarkUV[id]; float p = face + o * off, l = flip ? u.xMax : u.xMin, r = flip ? u.xMin : u.xMax;
            System.Func<float, float, Vector3> P = (t, q) => alongX ? V3(a + t * w, q, p) : V3(p, q, a + t * w);
            s_marks.QuadW(P(-0.5f, y - h), P(-0.5f, y), P(0.5f, y), P(0.5f, y - h), new Vector2(l, u.yMin), new Vector2(l, u.yMax), new Vector2(r, u.yMax), new Vector2(r, u.yMin), alongX ? V3(0f, 0f, o) : V3(o, 0f, 0f), "Glass");
        }

        /// <summary>What runs down from a window sill: rust from both ends, soot from the middle; not from every one.</summary>
        static void SillMarks(bool alongX, float face, float o, float a0, float a1, float y, uint seed)
        {
            var r = new Rng(unchecked(seed * 2654435761u + 97u));
            foreach (float a in new[] { a0 - 0.02f, a1 + 0.02f }) if (r.Next() < 0.6f) Mark("rust", alongX, face, o, a, y, r.Range(0.16f, 0.28f), r.Range(0.6f, 1.5f), r.Next() < 0.5f);
            if (r.Next() < 0.7f) Mark("soot", alongX, face, o, Mathf.Lerp(a0, a1, r.Range(0.3f, 0.7f)), y, (a1 - a0) * r.Range(0.5f, 0.8f), r.Range(0.7f, 1.4f), r.Next() < 0.5f, 0.011f);
        }

        /// <summary>A rain pipe on a wall that looks to n: from y1 down to y0, a bracket every 2.4 m, rust under each second one.</summary>
        static void Downpipe(MB mb, Vector3 wall, Vector3 n, float y0, float y1, uint seed)
        {
            var c = wall + n * 0.09f; mb.Cyl(V3(c.x, y0, c.z), 0.05f, y1 - y0, 6, "PoleGrey", false); bool alongX = Mathf.Abs(n.z) > 0.5f; int k = 0;
            for (float y = y0 + 1.1f; y < y1 - 0.2f; y += 2.4f, k++)
            {
                var a = V3(wall.x, y - 0.025f, wall.z) - (alongX ? V3(0.08f, 0f, 0f) : V3(0f, 0f, 0.08f)); var b = V3(wall.x, y + 0.025f, wall.z) + (alongX ? V3(0.08f, 0f, 0f) : V3(0f, 0f, 0.08f)) + n * 0.15f;
                mb.BoxMM(Vector3.Min(a, b), Vector3.Max(a, b), "Steel");
                if ((k + seed) % 2 == 0) Mark("rust", alongX, alongX ? wall.z : wall.x, alongX ? n.z : n.x, alongX ? wall.x : wall.z, y - 0.02f, 0.26f, 0.9f, k % 4 == 0);
            }
        }

        /// <summary>A vent in a blind wall: frame, five slats before a dark hole.</summary>
        static void Vent(MB mb, bool alongX, float face, float o, float a, float y, float w, float h)
        {
            System.Action<float, float, float, float, float, float, string, int> box = (a0, a1, y0, y1, d0, d1, mat, f) => BoxAP(mb, alongX, a0, a1, Mathf.Min(face + o * d0, face + o * d1), Mathf.Max(face + o * d0, face + o * d1), y0, y1, mat, f);
            int front = alongX ? (o < 0f ? FZN : FZP) : (o < 0f ? FXN : FXP);
            box(a - w * 0.5f - 0.05f, a + w * 0.5f + 0.05f, y - 0.05f, y + h + 0.05f, 0f, 0.05f, "WinFrame", FAll); box(a - w * 0.5f, a + w * 0.5f, y, y + h, 0.05f, 0.054f, "GlassDark", front);
            for (int i = 0; i < 5; i++) box(a - w * 0.5f, a + w * 0.5f, y + h * (i + 0.25f) / 5f, y + h * (i + 0.80f) / 5f, 0.054f, 0.075f, "WinFrame", front | FYN);
            Mark("rust", alongX, face, o, a - w * 0.4f, y - 0.05f, 0.24f, 1.5f); Mark("soot", alongX, face, o, a + w * 0.12f, y - 0.05f, w * 0.7f, 1.9f, true, 0.011f);
        }

        // ================================================================== rooms with a light on

        static readonly int[] OfficeCells = { 9, 9, 10, 14, 15 }, HomeCells = { 0, 1, 4, 5, 5, 6, 7, 8, 9, 10, 12, 13, 13, 15, 3 };      // of the town's page Bldg_WinLit (4 x 4 windows): 9 blind, 10 half frosted, 14, 15 patterned glass; 3 is a television

        /// <summary>A window with somebody's light in it, a picture of the town (curtain, blind, lamp), on the plane p that looks to `o`.</summary>
        static void LitWindow(MB mb, bool alongX, float p, float o, float a0, float a1, float y0, float y1, int cell, string key)
        {
            float u0 = cell % 4 * 0.25f + 0.004f, u1 = u0 + 0.242f, v0 = 1f - (cell / 4 + 1) * 0.25f + 0.004f, v1 = v0 + 0.242f; System.Func<float, float, Vector3> P = (a, y) => alongX ? V3(a, y, p) : V3(p, y, a);
            mb.QuadW(P(a0, y0), P(a0, y1), P(a1, y1), P(a1, y0), new Vector2(u0, v0), new Vector2(u0, v1), new Vector2(u1, v1), new Vector2(u1, v0), alongX ? V3(0f, 0f, o) : V3(o, 0f, 0f), key);
        }

        // ================================================================== lamps that are out (used by HPole, HBuildLights, HBikePark)

        /// <summary>One lamp of each plaza is out for good, at both times of day: beside the police box and in the far corner of the south plaza.</summary>
        static bool HLampOut(int pole) { return pole == 3; }
        static bool HLampOut(Vector2 p) { return p == HNorthPoles[3] || p == HSouthPoles[3]; }

        /// <summary>The head of a lamp pole without light: PoleHead (StationBuilder.Lights.cs) with a grey pane.</summary>
        static void HDeadHead(MB props, Vector2 p, float centreX, float top, string key)
        {
            var own = new MB("Dead"); PoleHead(own, p, centreX, top, key); own.Recolour("LampHead", "LedOff", Vector2.zero);
            foreach (var k in own.Keys) { var t = own.Tris(k); for (int i = 0; i < t.Count; i += 3) props.TriN(own.v[t[i]], own.v[t[i + 1]], own.v[t[i + 2]], own.n[t[i]], k); }
        }

        /// <summary>Lamps of the two bicycle roofs: x, z and whether it burns. At night one of two is off.</summary>
        static Vector3[] HBikeLamps
        {
            get
            {
                float nz = (HCfg.NBikeZ.x + HCfg.NBikeZ.y) * 0.5f, sx = (HL.SouthBikeX.x + HL.SouthBikeX.y) * 0.5f, dim = s_night ? 0f : 1f;
                return new[] { new Vector3(HCfg.NBikeX.x + 6f, nz, 1f), new Vector3(HCfg.NBikeX.y - 6f, nz, dim), new Vector3(sx, HCfg.SBikeZ.x + 6f, dim), new Vector3(sx, HCfg.SBikeZ.y - 6f, 1f) };
            }
        }

        // ================================================================== all of it

        static void HBuildWear(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Wear").transform; var pc = Node(cols, "Wear").transform; var things = new MB("Hi_WearThings");
            float gy = Cfg.GroundY, Y = RailLayout.PlazaY, fz = HL.FenceZ, bx0 = HCfg.BackRoomsX0, face = HPassage.z1 + Cfg.WallT, top = CeilY + 0.6f, g0 = HCfg.Ground1FZ0; var N = HNorthPlaza; var S = HSouthPlaza;

            // ---- the bare walls of the station: north side (seen from the plaza), west side (from the train and the platform), the side of the north stairs
            if (BlenderShell) HShellSills(face, bx0);
            else for (float x = bx0 + 1.5f; x + 1.6f < HPassage.x0; x += 3.5f) SillMarks(true, face, 1f, x, x + 1.6f, DeckY + 0.9f - 0.11f, (uint)(x * 10f));
            if (!BlenderShell) for (float x = bx0 + 1.2f; x + 2f < HL.NorthStairX.x - 2.5f; x += 4f) SillMarks(true, face, 1f, x, x + 2f, 0.89f, (uint)(x * 10f) + 500u);
            var r = new Rng(0x4A51u);
            foreach (float x in new[] { 3.0f, 6.4f, 9.1f, 13.6f, 16.9f, 19.8f }) Mark("soot", true, face, 1f, x + r.Range(-0.4f, 0.4f), top, r.Range(0.9f, 1.8f), r.Range(1.6f, 3.0f), r.Next() < 0.5f, 0.012f);
            foreach (float x in new[] { 5.2f, 12.3f, 18.4f }) Mark("lime", true, face, 1f, x, SlabBottom, r.Range(0.5f, 0.9f), r.Range(1.2f, 2.2f), r.Next() < 0.5f);
            Mark("long", true, face, 1f, 14.6f, 5.9f, 2.2f, 0.85f); Mark("crack", true, face, 1f, 11.0f, 5.6f, 0.9f, 2.0f);
            foreach (float z in new[] { g0 + 1.6f, g0 + 4.9f, g0 + 8.2f, g0 + 12.6f, g0 + 15.7f }) Mark("soot", false, bx0, -1f, z + r.Range(-0.4f, 0.4f), top, r.Range(1.0f, 2.0f), r.Range(2.0f, 3.6f), r.Next() < 0.5f, 0.012f);
            foreach (float z in new[] { g0 + 3.1f, g0 + 9.6f, g0 + 14.0f }) Mark("lime", false, bx0, -1f, z, SlabBottom, r.Range(0.5f, 0.9f), r.Range(1.4f, 2.6f), r.Next() < 0.5f);
            Mark("grey", false, bx0, -1f, g0 + 6.4f, 5.2f, 1.7f, 1.9f); Mark("pale", false, bx0, -1f, g0 + 11.2f, 3.0f, 1.5f, 1.7f, true); Mark("crack", false, bx0, -1f, g0 + 10.2f, 6.3f, 1.0f, 2.2f, true);
            foreach (float z in new[] { g0 + 2.6f, g0 + 7.8f, g0 + 13.0f }) Vent(things, false, bx0, -1f, z, 3.3f, 1.2f, 0.7f);
            foreach (float z in new[] { 31.4f, 35.2f, 39.0f }) Mark("soot", false, HL.NorthStairX.x - 0.2f, -1f, z, Y + 2.58f, r.Range(0.7f, 1.2f), r.Range(1.2f, 2.0f), z > 36f);      // under the gold line
            Downpipe(things, V3(bx0 + 0.45f, 0f, face), Vector3.forward, gy, top, 0u); Downpipe(things, V3(13.6f, 0f, face), Vector3.forward, gy, top, 1u); Downpipe(things, V3(bx0, 0f, g0 + 0.5f), Vector3.left, gy, top, 1u);
            // ivy: from the ground at the corner that nobody passes, round it on both walls
            foreach (var i in new[] { new Vector3(3.7f, 3.3f, 3.6f), new Vector3(5.9f, 2.9f, 2.6f), new Vector3(8.0f, 2.4f, 1.7f) }) Mark("ivy", true, face, 1f, i.x, gy + i.z, i.y, i.z, i.x > 5f && i.x < 7f, 0.015f + 0.001f * i.x);
            foreach (var i in new[] { new Vector3(face - 1.6f, 3.2f, 4.4f), new Vector3(face - 4.0f, 3.0f, 3.0f), new Vector3(g0 + 5.3f, 2.6f, 2.0f) }) Mark("ivy", false, bx0, -1f, i.x, gy + i.z, i.y, i.z, i.x < face - 3f, 0.015f + 0.0005f * i.x);
            TownKit("Tree_VineWall", "Vine_0", V3(bx0 + 1.5f, gy, face + 0.05f), Yaw(180f), gone: 45f); TownKit("Tree_VineWall", "Vine_1", V3(bx0 - 0.05f, gy, face - 1.4f), Yaw(90f), gone: 45f);
            for (int i = 0; i < 3; i++) TownKit("Prop_ACUnit", "AC_" + i, V3(bx0 - 0.40f, gy, g0 + 6.6f + i * 1.25f), Yaw(90f), near: 9f, gone: 45f);

            // ---- the bridge over the tracks: soot and lime down the wall that looks at the platform
            foreach (float x in new[] { 5.4f, 9.0f, 13.7f, 18.2f, 22.9f, 27.6f }) Mark(x % 2f < 1f ? "lime" : "soot", true, g0, -1f, x, SlabBottom - 0.02f, r.Range(0.7f, 1.4f), r.Range(1.6f, 3.2f), r.Next() < 0.5f, 0.012f);

            // ---- green: behind the station, at the fences, round the beds, where the platform ends
            var strip = new Green("Hi_Green_Strip"); Weeds(strip, 2.4f, 21.0f, face + 0.35f, N.z0 - 0.7f, gy, 380, 0.32f, 1.2f, 0.7f, 0x51u, 0.30f); Weeds(strip, 0.35f, 1.75f, g0, N.z0 - 0.7f, gy, 110, 0.28f, 1.0f, 0.6f, 0x52u, 0.30f); Weeds(strip, N.x0 + 0.5f, -0.4f, HCfg.NCarParkZ.y + 0.2f, N.z0 - 0.5f, gy, 100, 0.3f, 0.9f, 0.6f, 0x53u);
            EmitGreen(strip, parent, V3(5f, 1.6f, N.z0 + 1.5f));
            foreach (float o in new[] { -1f, 1f })
            {
                var g = new Green("Hi_Green_Fence_" + (o < 0f ? "S" : "N")); uint k = o < 0f ? 0x61u : 0x71u;
                foreach (var sp in new[] { new Vector2(-72f, -36f), new Vector2(-36f, 0f), new Vector2(0f, 36f), new Vector2(36f, 72f) })
                {
                    k++; float za = o * (fz - 0.45f), zb = o * (fz - 0.10f), zc = o * (fz + 0.36f), zd = o * (fz + 0.62f); bool wall = o > 0f && sp.x >= 0f && sp.x < 36f;      // the building stands 0.6 m behind this fence
                    Weeds(g, sp.x, sp.y, Mathf.Min(za, zb), Mathf.Max(za, zb), Cfg.FormationY, 40, 0.25f, 0.85f, 0.6f, k); if (!wall) Weeds(g, sp.x, sp.y, Mathf.Min(zc, zd), Mathf.Max(zc, zd), gy, 62, 0.25f, 0.95f, 0.6f, k + 40u);
                }
                EmitGreen(g, parent, V3(-3f, 1.6f, o * 6f));
            }
            var ends = new Green("Hi_Green_Ends"); Weeds(ends, HL.PlatformX0 - 15f, HL.PlatformX0 - 0.6f, -3.0f, 3.0f, Cfg.FormationY, 75, 0.25f, 1.05f, 0.9f, 0x81u, 0.25f); Weeds(ends, HL.PlatformX1 + 0.6f, HL.PlatformX1 + 15f, -3.0f, 3.0f, Cfg.FormationY, 75, 0.25f, 1.05f, 0.9f, 0x82u, 0.25f);
            EmitGreen(ends, parent, HFarLight(1f, 1f));
            foreach (bool north in new[] { true, false })
            {
                var ix = north ? HCfg.NIslandX : HCfg.SIslandX; var iz = north ? HCfg.NIslandZ : HCfg.SIslandZ; var g = new Green(north ? "Hi_Green_Beds_N" : "Hi_Green_Beds_S");
                Weeds(g, ix.x + 0.4f, ix.y - 0.4f, iz.x + 0.4f, iz.y - 0.4f, Y + 0.27f, 80, 0.30f, 0.75f, 0.5f, north ? 0x91u : 0x92u);
                if (north) { Weeds(g, N.x0 + 4.3f, N.x0 + 6.7f, N.z0 + 2.3f, N.z0 + 3.7f, Y + 0.52f, 14, 0.2f, 0.45f, 0.3f, 0x93u, 0f); Weeds(g, HCfg.NLoopX.y + 4.3f, HCfg.NLoopX.y + 5.7f, HCfg.NLoopZ.x + 4.3f, HCfg.NLoopZ.y - 4.3f, Y + 0.52f, 26, 0.2f, 0.45f, 0.3f, 0x94u, 0f); }
                EmitGreen(g, parent, V3((ix.x + ix.y) * 0.5f, 1.6f, iz.x - 3f));
            }
            // low ones in the corners where people walk: never higher than 0.25 m; in front of the shops only along the closed ones, in the joint at the wall (FR-744)
            var foot = new Green("Hi_Green_Feet"); uint f = 0xA0u;
            foreach (var c in new[] { new Vector4(HL.NorthStairX.x - 1.0f, HL.NorthStairX.x - 0.25f, N.z0 + 0.1f, N.z0 + 1.6f), new Vector4(HL.NorthStairX.y + 0.25f, HL.NorthStairX.y + 0.75f, N.z0 + 0.1f, N.z0 + 1.7f), new Vector4(3.5f, 12.6f, N.z1 - 0.16f, N.z1 - 0.05f), new Vector4(14f, 24f, N.z1 - 0.16f, N.z1 - 0.10f), new Vector4(30.6f, N.x1 - 0.2f, N.z1 - 0.16f, N.z1 - 0.05f),
                                      new Vector4(-9f, 20f, N.z0 + 0.10f, N.z0 + 0.35f) })
                Weeds(foot, c.x, c.y, c.z, c.w, Y, Mathf.Clamp(Mathf.RoundToInt((c.y - c.x) * 1.6f), 4, 30), 0.10f, 0.24f, 0f, f++);
            foreach (var p in HNorthPoles) if (!(p.x > HCfg.NIslandX.x && p.x < HCfg.NIslandX.y && p.y > HCfg.NIslandZ.x && p.y < HCfg.NIslandZ.y)) Weeds(foot, p.x - 0.32f, p.x + 0.32f, p.y - 0.32f, p.y + 0.32f, Y, 4, 0.10f, 0.22f, 0f, f++, 0f);
            EmitGreen(foot, parent, V3(5f, 1.6f, N.z0 + 1.5f));

            // ---- two things of the town: the telephone box on the empty side of the north plaza, a drinks machine that is off for good between two closed shops
            {
                var p = V3(N.x0 + 1.05f, Y, N.z0 + 8.4f); BoothGlow(TownKit("Prop_PhoneBooth", "PhoneBox", p, Yaw(-90f), gone: 70f)); ColMM(pc, "PhoneBox", p - V3(0.5f, 0f, 0.5f), p + V3(0.5f, 2.15f, 0.5f));
                var q = V3(13.22f, Y, N.z1 - 0.42f); var dead = TownKit(VendKits[1], "Machine_Off", q, Quaternion.identity, gone: 60f); ColMM(pc, "Machine_Off", q - V3(0.52f, 0f, 0.42f), q + V3(0.52f, 1.87f, 0.42f));
                if (dead != null) foreach (var x in dead.GetComponentsInChildren<MeshRenderer>(true)) { var m = x.sharedMaterials; for (int i = 0; i < m.Length; i++) if (m[i] != null) { if (m[i].name.StartsWith("IW_Vend_Front") || m[i].name.StartsWith("IW_Vend_Kit")) m[i] = M("Hi_VendOff"); else if (m[i].name.StartsWith("IW_Vend_Glass")) m[i] = M("Hi_VendPane"); } x.sharedMaterials = m; }
            }

            // ---- the level crossing, 50 m beyond the platform: one lamp over the road, nobody under it. The road under the lamp has light texels (HBuildSurroundings)
            {
                var p = HCrossingLamp; things.Cyl(V3(p.x - 1.6f, gy, p.z), 0.08f, p.y - gy + 0.1f, 8, "PoleGrey"); things.BoxMM(V3(p.x - 1.6f, p.y + 0.04f, p.z - 0.04f), V3(p.x - 0.3f, p.y + 0.10f, p.z + 0.04f), "PoleGrey", FAll & ~(FXP | FXN));
                things.BoxMM(V3(p.x - 0.35f, p.y, p.z - 0.18f), V3(p.x + 0.35f, p.y + 0.14f, p.z + 0.18f), "PoleGrey", FAll & ~FYN); things.BoxMM(V3(p.x - 0.30f, p.y - 0.09f, p.z - 0.15f), V3(p.x + 0.30f, p.y, p.z + 0.15f), "LampHead", FAll & ~FYP);      // a bowl: from 50 m away one sees its side
            }

            Emit(things, parent);
            var go = Emit(s_marks, parent); s_marks = null;
            if (go == null) return;
            var page = TownMaterial("IW_Bldg_WallMarks", "Hi_Marks"); if (page == null) { Object.DestroyImmediate(go); return; }      // without the page: no marks (TownMaterial warned)
            var mr = go.GetComponent<MeshRenderer>(); mr.sharedMaterial = page; mr.shadowCastingMode = ShadowCastingMode.Off;
        }

        /// <summary>The lamp over the level crossing south of the tracks (its pane), and the piece of road it lights.</summary>
        static Vector3 HCrossingLamp { get { return V3(HL.LevelCrossingX0 + 1.2f, 6.2f, -HL.FenceZ - 6.5f); } }
        static Vector2 HCrossingRoadZ { get { return new Vector2(-HL.FenceZ - 17f, -HL.FenceZ - 0.3f); } }
    }
}
