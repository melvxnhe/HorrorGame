// StationBuilder.PlazaLife.cs  -  what makes Iwatsuki's plaza a place and not a test scene (critics' round 7, C7D-4; DECISIONS FR-674, FR-676):
// the two ways from the rotary to the road, gutter and tactile path, bicycles in the racks, street trees, two parked cars, telephone box and
// post box, the area map, guard pipes, power poles with their wires, weeds where nobody treads. All of it things the town has, too (kits and
// pictures of Assets/Iwatsuki/Art); no new words, no persons. Tools/world/station/plaza_wear.py paints the ground for this layout: change both.
using System.Linq;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        /// <summary>The rotary's ways to the road (x range, through the south walk): in on the west side, out on the east side, traffic keeps left.</summary>
        static readonly Vector2 WayIn = new Vector2(-18f, -11f), WayOut = new Vector2(11f, 18f);
        static readonly Vector3 PhoneBoxAt = new Vector3(-21.5f, RailLayout.PlazaY, -48.4f);

        /// <summary>South walk in three pieces with the two ways between them, kerb stones round the openings, the gutter along the rotary's kerb, tactile path.</summary>
        static void PlazaWays(MB ground, Transform pc, System.Action<string, Vector3, Vector3> walk)
        {
            float X0 = RailLayout.PlazaX.x, X1 = RailLayout.PlazaX.y, Z0 = RailLayout.PlazaZ.x, Y = RailLayout.PlazaY, ay = Y - 0.15f, zr = RotaryZ.x; var rx = RotaryX; var rz = RotaryZ;
            walk("Walk_S_W", V3(X0, Y - 0.2f, Z0), V3(WayIn.x, Y, zr)); walk("Walk_S", V3(WayIn.y, Y - 0.2f, Z0), V3(WayOut.x, Y, zr)); walk("Walk_S_E", V3(WayOut.y, Y - 0.2f, Z0), V3(X1, Y, zr));
            foreach (var w in new[] { WayIn, WayOut })
            {
                ground.BoxMM(V3(w.x, ay - 0.15f, Z0), V3(w.y, ay, zr), "Asphalt", FYP);
                ColMM(pc, w.x < 0f ? "Way_In" : "Way_Out", V3(w.x, ay - 0.15f, Z0), V3(w.y, ay, zr));
                Flat(ground, w.x - 0.18f, w.x, Z0, zr - 0.18f, Y + 0.002f, "Kerb"); Flat(ground, w.y, w.y + 0.18f, Z0, zr - 0.18f, Y + 0.002f, "Kerb");      // kerb stones along the opening
                Flat(ground, w.x, w.x + 0.30f, Z0, zr, ay + 0.0025f, "Gutter"); Flat(ground, w.y - 0.30f, w.y, Z0, zr, ay + 0.0025f, "Gutter");
            }
            foreach (var s in new[] { new Vector2(rx.x, WayIn.x), new Vector2(WayIn.y, WayOut.x), new Vector2(WayOut.y, rx.y) })
            {
                Flat(ground, s.x, s.y, zr - 0.18f, zr, Y + 0.002f, "Kerb"); Flat(ground, s.x, s.y, zr, zr + 0.30f, ay + 0.0025f, "Gutter");
                Flat(ground, Mathf.Max(s.x, rx.x + 0.3f), Mathf.Min(s.y, rx.y - 0.3f), zr + 0.3f, zr + 0.45f, ay + 0.002f, "RoadLine");
            }
            Flat(ground, rx.x, rx.y, rz.y - 0.30f, rz.y, ay + 0.0025f, "Gutter"); Flat(ground, rx.x, rx.x + 0.30f, zr + 0.30f, rz.y - 0.30f, ay + 0.0025f, "Gutter"); Flat(ground, rx.y - 0.30f, rx.y, zr + 0.30f, rz.y - 0.30f, ay + 0.0025f, "Gutter");
            Flat(ground, WayOut.x + 0.45f, WayOut.y - 0.45f, Z0 + 0.9f, Z0 + 1.3f, ay + 0.002f, "RoadLine");                                                  // stop line before the road

            // tactile path from the crossing to the pad at the stair foot (z -47.6), pads before every kerb of the crossing
            float ix = IslandGap - 0.2f; var iz = IslandZR;
            foreach (float z in new[] { zr - 0.48f, iz.x + 0.12f, iz.y - 0.42f, rz.y + 0.20f }) Flat(ground, -ix, ix, z, z + 0.30f, z > iz.x && z < iz.y ? ay + 0.006f : Y + 0.004f, "Tactile");
            GuideStrip(ground, V3(-1.2f, Y + 0.004f, rz.y + 0.50f), V3(-1.2f, Y + 0.004f, EastStairBottomZ - 0.6f));
            GuideStrip(ground, V3(-1.2f, ay + 0.006f, iz.x + 0.42f), V3(-1.2f, ay + 0.006f, iz.y - 0.42f));
            GuideStrip(ground, V3(-1.2f, Y + 0.004f, Z0 + 0.6f), V3(-1.2f, Y + 0.004f, zr - 0.48f));

            foreach (var m in new[] { V3(-3.6f, ay, -57.9f), V3(5.4f, ay, -69.0f), V3(-14.6f, ay, -77.6f), V3(9.6f, Y, -50.3f) }) Manhole(ground, m + V3(0f, 0.004f, 0f), 0.32f);
        }

        static void Flat(MB mb, float x0, float x1, float z0, float z1, float y, string mat)
        {
            if (x1 - x0 > 1e-3f && z1 - z0 > 1e-3f) mb.QuadN(V3(x0, y, z0), V3(x0, y, z1), V3(x1, y, z1), V3(x1, y, z0), Vector3.up, mat);
        }

        /// <summary>Round sewer lid (the lower left quarter of the town's picture of lids), 12 corners.</summary>
        static void Manhole(MB mb, Vector3 c, float r)
        {
            System.Func<int, Vector2> d = i => new Vector2(Mathf.Cos(i * Mathf.PI / 6f), Mathf.Sin(i * Mathf.PI / 6f));
            System.Func<int, Vector3> p = i => c + V3(d(i).x, 0f, d(i).y) * r; System.Func<int, Vector2> t = i => new Vector2(0.25f, 0.25f) + d(i) * 0.243f;
            for (int i = 1; i + 2 < 12; i += 2) mb.QuadW(p(0), p(i), p(i + 1), p(i + 2), t(0), t(i), t(i + 1), t(i + 2), Vector3.up, "Lid");
        }

        static void PlazaLife(Transform parent, Transform pc)
        {
            float Y = RailLayout.PlazaY, ay = Y - 0.15f, Z1 = RailLayout.PlazaZ.y;

            // ---- bicycles: the racks of the bike park, nose first, a third of the places empty; two left beside the map
            var bikes = new MB("PlazaBikes"); var rg = new Rng(7919u); int n = 0;
            for (int row = 0; row < 2; row++)
                for (float x = BikeParkX.x + 0.8f; x < BikeParkX.y - 0.8f; x += 0.7f)
                {
                    float a = rg.Next(), b = rg.Next(), c = rg.Range(-0.12f, 0.12f), d = rg.Range(-7f, 7f), e = rg.Range(-6f, 6f), k = rg.Next(); if (a < 0.31f) continue;
                    BikeCard(bikes, V3(x + 0.17f, Y, Z1 + 2.5f + row * 3f - 0.55f + c), Yaw((b < 0.12f ? 0f : 180f) + d) * Quaternion.Euler(0f, 0f, e), (int)(k * 4f) % 4); n++;
                }
            for (int i = 0; i < 2; i++) BikeCard(bikes, V3(8.35f + i * 0.2f, Y, Z1 - 0.45f - i * 0.58f), Yaw(90f + (i == 0 ? 3f : -4f)) * Quaternion.Euler(0f, 0f, i == 0 ? 5f : 3f), 1 + i * 2);
            ColMM(pc, "Bikes_Left", V3(7.35f, Y, Z1 - 1.38f), V3(9.60f, Y + 1.1f, Z1));
            Emit(bikes, parent, Lit.Lightmap, 0.8f);

            // ---- trees of the town's streets: two before the station, clear of the way in and of the view of its name; one in every planter at the sides
            Tree(pc, "Tree_StreetTree_D", "Tree_Station_W", V3(-5.9f, Y, -53.0f), 25f, 1.10f, true); Tree(pc, "Tree_StreetTree_D", "Tree_Station_E", V3(6.2f, Y, -53.2f), 160f, 1.22f, true);
            Tree(pc, "Tree_StreetTree_C", "Tree_Planter_E", V3(24f, Y + 0.48f, -59.8f), 70f, 0.90f, false); Tree(pc, "Tree_StreetTree_B", "Tree_Planter_W", V3(-24f, Y + 0.48f, -61.4f), 200f, 0.88f, false);
            Tree(pc, "Tree_StreetTree_C", "Tree_Planter_SE", V3(21.4f, Y + 0.48f, -76f), 310f, 0.80f, false); Tree(pc, "Tree_StreetTree_B", "Tree_Planter_SW", V3(-21.4f, Y + 0.48f, -76f), 120f, 0.78f, false);

            // ---- two parked cars (nobody in them: a waiting taxi or bus would ask to be used), nose with the traffic round the rotary
            KitCar(pc, "Car_Kerb_E", V3(18.95f, ay, -58.7f), Quaternion.identity, 2, 2, 7f, 48f); KitCar(pc, "Car_Kerb_W", V3(-18.95f, ay, -63.25f), Yaw(180f), 0, 4, 7f, 48f);      // 48 m: the whole plaza, not the platforms behind the building

            // ---- telephone box and post box; the box glows in the evening like in the night (its lamp: Lights.cs)
            BoothGlow(TownKit("Prop_PhoneBooth", "PhoneBox", PhoneBoxAt, Quaternion.identity)); Col(pc, "PhoneBox", PhoneBoxAt + Vector3.up * 1.08f, V3(0.96f, 2.16f, 0.96f), Quaternion.identity);
            var post = V3(-10.1f, Y, Z1 - 0.5f); TownKit("Prop_PostBox", "PostBox", post, Quaternion.identity, -1, null, null, 1f, 0f, 35f); Col(pc, "PostBox", post + Vector3.up * 0.67f, V3(0.54f, 1.34f, 0.50f), Quaternion.identity);

            var things = new MB("PlazaThings");
            StandingCase(things, pc, "Map_Plaza", V3(6.0f, Y, Z1 - 1.3f), Quaternion.identity, "areamap", null, "ArtLitDim");
            GuardPipe(things, pc, "Guard_W", -6.4f, -2.7f, RotaryZ.y + 0.42f); GuardPipe(things, pc, "Guard_E", 2.7f, 6.4f, RotaryZ.y + 0.42f);
            Emit(things, parent);

            Utility(parent); Weeds(parent);
            Log("plaza life: " + (n + 2) + " bicycles, 6 trees, 2 cars, telephone box, post box, map, guard pipes, power poles, weeds");
        }

        /// <summary>A street tree of the town; one on the walk brings its own grate and gets a collider round the trunk, in a planter the grate sinks under the soil.</summary>
        static void Tree(Transform pc, string kit, string name, Vector3 p, float yaw, float scale, bool solid)
        {
            TownKit(kit, name, p, Yaw(yaw), -1, null, null, scale, 12f, 50f);
            if (solid) ColMM(pc, name, p + V3(-0.20f, 0f, -0.20f), p + V3(0.20f, 2.4f, 0.20f));
        }

        /// <summary>The parts of the telephone box that glow take the material of the night: by day the town keeps its lamp dark.</summary>
        static void BoothGlow(GameObject kit)
        {
            if (kit == null) return;
            foreach (var r in kit.GetComponentsInChildren<MeshRenderer>(true))
                r.sharedMaterials = r.sharedMaterials.Select(m =>
                {
                    if (m == null || m.name.EndsWith(IwMaterialBuilder.NightSuffix, System.StringComparison.Ordinal)) return m;
                    var t = AssetDatabase.LoadAssetAtPath<Material>(IwMaterialBuilder.MaterialPath(m.name + IwMaterialBuilder.NightSuffix)); return t != null ? t : m;
                }).ToArray();
        }

        /// <summary>White guard pipe along the kerb beside the crossing: posts, two rails, a collider.</summary>
        static void GuardPipe(MB mb, Transform pc, string name, float x0, float x1, float z)
        {
            float Y = RailLayout.PlazaY; int n = Mathf.Max(1, Mathf.RoundToInt((x1 - x0) / 1.85f));
            for (int i = 0; i <= n; i++) { float x = Mathf.Lerp(x0, x1, i / (float)n); mb.Cyl(V3(x, Y, z), 0.035f, i % n == 0 ? 0.83f : 0.79f, 6, "SteelWhite", i % n == 0); }
            foreach (float y in new[] { 0.42f, 0.79f }) mb.Beam(V3(x0, Y + y, z), V3(x1, Y + y, z), 0.045f, 0.045f, "SteelWhite");
            ColMM(pc, name, V3(x0 - 0.05f, Y, z - 0.05f), V3(x1 + 0.05f, Y + 0.9f, z + 0.05f));
        }

        // ================================================================== power poles and wires

        /// <summary>One line round the plaza behind its edge and one along the far walk of the road: concrete poles, crossarms, three wires to a span.</summary>
        static void Utility(Transform parent)
        {
            const float zn = -45.8f, zs = -91.2f, xe = 29.6f;
            Line(parent, "N", new[] { V3(-xe, 0f, zs), V3(-xe, 0f, zn), V3(-19.2f, 0f, zn), V3(-9.3f, 0f, zn), V3(8.6f, 0f, zn), V3(xe, 0f, zn), V3(xe, 0f, zs) }, 1, 5, 2);
            Line(parent, "S", new[] { V3(-54f, 0f, zs), V3(-xe, 0f, zs), V3(-9.5f, 0f, zs), V3(11f, 0f, zs), V3(xe, 0f, zs), V3(54f, 0f, zs) }, 0, 5, 3);
        }

        /// <summary>Wires along p; poles at p[first] to p[last] (the other ends are poles of the other line), a transformer on pole `can`.</summary>
        static void Line(Transform parent, string name, Vector3[] p, int first, int last, int can)
        {
            var poles = new MB("PlazaPower_" + name); var wires = new MB("PlazaWires_" + name);
            const float top = 11.2f; var side = new Vector3[p.Length];
            for (int i = 0; i < p.Length; i++)
            {
                var d = (i > 0 ? (p[i] - p[i - 1]).normalized : Vector3.zero) + (i + 1 < p.Length ? (p[i + 1] - p[i]).normalized : Vector3.zero); side[i] = Vector3.Cross(Vector3.up, d.normalized);
                if (i < first || i > last) continue;
                poles.Cyl(V3(p[i].x, Cfg.GroundY, p[i].z), 0.15f, top - Cfg.GroundY, 7, "PoleConcrete", false);
                var c = p[i] + Vector3.up * (top - 0.45f); poles.Box(c, V3(1.7f, 0.09f, 0.09f), Quaternion.LookRotation(Vector3.Cross(side[i], Vector3.up)), "Steel", FNoBottom | FYN);
                foreach (float s in new[] { -0.72f, 0.72f }) poles.Cyl(c + side[i] * s + Vector3.up * 0.04f, 0.045f, 0.16f, 3, "SteelWhite", false);      // insulators
                if (i == can) { var t = p[i] + side[i] * 0.42f + Vector3.up * (top - 2.0f); poles.Cyl(t, 0.24f, 0.85f, 8, "PoleGrey"); poles.BoxMM(t + V3(-0.2f, -0.02f, -0.2f), t + V3(0.2f, 0f, 0.2f), "PoleGrey", FYN); }
            }
            System.Func<int, float> hold = i => i < first || i > last ? 0.15f : 1f;                                        // at a pole of the other line the wires end at its shaft
            for (int i = 0; i + 1 < p.Length; i++)
            {
                float len = Vector3.Distance(p[i], p[i + 1]), sag = 0.015f * len + 0.00025f * len * len;
                foreach (var k in new[] { V3(-0.72f, top - 0.24f, 0.030f), V3(0.72f, top - 0.24f, 0.030f), V3(-0.19f, top - 2.1f, 0.050f) })
                    Wire(wires, p[i] + side[i] * (k.x * hold(i)) + Vector3.up * k.y, p[i + 1] + side[i + 1] * (k.x * hold(i + 1)) + Vector3.up * k.y, k.x < 0f && k.y < top - 1f ? sag * 1.5f : sag, k.z);
            }
            Emit(poles, parent, Lit.Lightmap, 0.6f);
            var w = Emit(wires, parent, Lit.Probe); if (w != null) w.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        /// <summary>A hanging wire: an upright strip seen from both sides, 4 pieces.</summary>
        static void Wire(MB mb, Vector3 a, Vector3 b, float sag, float thick)
        {
            const int seg = 4; var h = Vector3.up * (thick * 0.5f); var n = Vector3.Cross(Vector3.up, b - a).normalized;
            System.Func<int, Vector3> at = i => { float t = i / (float)seg; return Vector3.Lerp(a, b, t) + Vector3.down * (sag * 4f * t * (1f - t)); };
            for (int i = 0; i < seg; i++) { Vector3 p = at(i), q = at(i + 1); mb.QuadN(p - h, p + h, q + h, q - h, n, "Cable"); mb.QuadN(p - h, p + h, q + h, q - h, -n, "Cable"); }
        }

        // ================================================================== weeds

        /// <summary>Weeds in the joints where nobody treads: in the gutter against the kerb, at the feet of planters, poles and walls. Low enough to step over (0.27 m).</summary>
        static void Weeds(Transform parent)
        {
            float Y = RailLayout.PlazaY, ay = Y - 0.15f; var rx = RotaryX; var rz = RotaryZ; var iz = IslandZR; var mb = new MB("PlazaWeeds"); var r = new Rng(4447u);
            System.Action<float, float, float, float, float, int> along = (x0, z0, x1, z1, y, n) =>
            {
                for (int i = 0; i < n; i++) { float t = (i + r.Range(0.15f, 0.85f)) / n; WeedCard(mb, V3(Mathf.Lerp(x0, x1, t), y, Mathf.Lerp(z0, z1, t)), r.Range(0f, 180f), r.Range(0.13f, 0.27f), new[] { 0, 1, 2, 3, 4, 7, 0, 7 }[(int)(r.Next() * 8f) % 8]); }
            };
            along(rx.x + 0.08f, rz.x + 1.0f, rx.x + 0.08f, rz.y - 1.5f, ay, 4); along(rx.y - 0.08f, rz.x + 1.0f, rx.y - 0.08f, rz.y - 1.5f, ay, 3);       // rotary kerbs, west and east
            along(WayIn.y + 0.6f, rz.x + 0.07f, -3f, rz.x + 0.07f, ay, 2); along(3f, rz.x + 0.07f, WayOut.x - 0.6f, rz.x + 0.07f, ay, 2);
            along(IslandXR.x + 0.4f, iz.x - 0.06f, -IslandGap - 0.5f, iz.x - 0.06f, ay, 4); along(IslandGap + 0.5f, iz.x - 0.06f, IslandXR.y - 0.4f, iz.x - 0.06f, ay, 4);
            for (int i = 0; i < 12; i++) r.Next();                                        // three tufts on the way through the island are gone: black scratches on the brightest paving of the view (FR-744); the others keep their places
            along(-22.93f, rz.x + 3.4f, -22.93f, rz.y - 3.4f, Y, 2); along(22.93f, rz.x + 3.4f, 22.93f, rz.y - 3.4f, Y, 3);                               // side planters
            along(-27.9f, -78f, -27.9f, -49f, Y, 4); along(27.9f, -78f, 27.9f, -49f, Y, 5);                                                               // hedges
            along(KobanX.x + 0.1f, RailLayout.PlazaZ.y - 0.05f, KobanX.x + 1.2f, RailLayout.PlazaZ.y - 0.05f, Y, 1); along(-20.9f, -48.8f, -20.9f, -47.9f, Y, 1);
            foreach (var p in PlazaPoles) if (Mathf.Abs(p.x) > 5f && Mathf.Abs(p.x) < 10f) along(p.x + 0.2f, p.y - 0.12f, p.x + 0.2f, p.y + 0.12f, Y, 1);
            Emit(mb, parent, Lit.Lightmap, 1.5f);      // 11 m2 of page in all: a tuft must not read the light of its neighbour
        }

        /// <summary>A tuft from the town's weed picture: two crossed cards, both sides. cell 0-7 of 4 x 2 (5 and 6 are seen from above: not for cards).</summary>
        static void WeedCard(MB mb, Vector3 p, float yaw, float h, int cell)
        {
            float u = (cell % 4) * 0.25f, v = cell < 4 ? 0.5f : 0f;
            for (int k = 0; k < 2; k++)
            {
                var a = Yaw(yaw + k * 90f) * Vector3.right * (h * 0.5f); var n = Vector3.Cross(a, Vector3.up); var up = Vector3.up * h; var lo = p + Vector3.down * (h * 0.04f);
                foreach (float s in new[] { -1f, 1f })
                    mb.QuadW(lo - a, lo - a + up, lo + a + up, lo + a, new Vector2(u + 0.004f, v + 0.008f), new Vector2(u + 0.004f, v + 0.492f), new Vector2(u + 0.246f, v + 0.492f), new Vector2(u + 0.246f, v + 0.008f), n * s, "Weeds");
            }
        }
    }
}
