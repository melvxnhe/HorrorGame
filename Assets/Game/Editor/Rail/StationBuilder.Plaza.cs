// StationBuilder.Plaza.cs  -  the East-exit plaza (PlazaX x PlazaZ, street level): paving, a bus / taxi rotary with kerbs and a planted
// island (split in the middle: the crossing from the town side straight to the entrance, FR 06-13), bus stops 1-3 with shelters, the taxi
// rank pole and shelter, an unnamed police-box facade with its red lamp, the multi-storey bike park front, two vending machines, planters,
// green lamp poles, the road at the plaza's far side and the station road beyond it; then the surroundings: ground, line-side fences,
// paving under the passage, and low distant building silhouettes (some lit windows).
// Research station_and_line.md §1 "Exits, buses, taxis, bikes" (bus stops 1-3, taxi pool, KOBAN in the ground floor, curved bus
// shelters, green lamp posts, multi-storey bike park). No operator or business names (W§5a), no text but the sign PNGs.
using System.Collections.Generic;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // plaza sub-areas (derived from RailLayout.PlazaX / PlazaZ)
        static Vector2 RotaryX { get { return new Vector2(RailLayout.PlazaX.x + 8f, RailLayout.PlazaX.y - 8f); } }
        static Vector2 RotaryZ { get { return new Vector2(RailLayout.PlazaZ.x + 9f, RailLayout.PlazaZ.y - 8f); } }
        static Vector2 IslandXR { get { return new Vector2(-9f, 9f); } }
        static Vector2 IslandZR { get { return new Vector2(RotaryZ.x + 5f, RotaryZ.y - 5f); } }
        const float IslandGap = 2.2f;                    // half width of the way through the island
        const float RoadWidth = 9f;
        /// <summary>Green lamp poles on the plaza (x, z); the two nearest the town-side spawn get Mixed lights (StationBuilder.Lights.cs).</summary>
        static Vector2[] PlazaPoles
        {
            get
            {
                float zs = RailLayout.PlazaZ.x + 4f, zn = RailLayout.PlazaZ.y - 4f, xw = RailLayout.PlazaX.x + 4f, xe = RailLayout.PlazaX.y - 4f;
                float zm = (IslandZR.x + IslandZR.y) * 0.5f;
                return new[] { new Vector2(-8f, zs), new Vector2(8f, zs), new Vector2(xw, zs), new Vector2(xe, zs), new Vector2(xw, zn), new Vector2(xe, zn),
                               new Vector2(IslandGap + 1.2f, zm) };      // on the island beside the crossing, clear of the view of the station name
            }
        }
        static readonly float[] BusShelterX = { -17f, -10f, 11f };
        static float ShelterZ { get { return RotaryZ.y + 2.0f; } }
        static Vector2 TaxiShelterX { get { return new Vector2(15.5f, 19.5f); } }
        static Vector2 KobanX { get { return new Vector2(-16f, -11f); } }
        /// <summary>Tubes under the ceilings of the bike park (x, ceiling y, z, w = light): two are dead, at night only the ground floor and every second one above burn.</summary>
        static List<Vector4> BikeParkTubes(bool night)
        {
            var l = new List<Vector4>(); const float fh = 2.7f;
            for (int row = 0; row < 2; row++) for (int f = 0; f < 3; f++) for (int i = 0; i < 4; i++)                      // the second row, 4 m further in, lights the rear wall: the front alone left a black hole behind it
                {
                    bool on = !(f == 1 && i == 2 && row == 0) && !(f == 2 && i == 0 && row == 1) && (!night || f == 0 || (f + i + row) % 2 == 0);
                    l.Add(new Vector4(BikeParkX.x + 2.1f + i * 4f, (f + 1) * fh - 0.25f, RailLayout.PlazaZ.y + 2.6f + row * 4f, on ? 1f : 0f));
                }
            return l;
        }
        static Vector2 BikeParkX { get { return new Vector2(10f, RailLayout.PlazaX.y - 1f); } }
        static readonly float[] VendingX = { -6.3f, -7.34f };

        static void BuildPlaza(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Plaza").transform;
            var pc = Node(cols, "Plaza").transform;
            float X0 = RailLayout.PlazaX.x, X1 = RailLayout.PlazaX.y, Z0 = RailLayout.PlazaZ.x, Z1 = RailLayout.PlazaZ.y, Y = RailLayout.PlazaY;
            var rx = RotaryX; var rz = RotaryZ; float ay = Y - 0.15f;
            var ground = new MB("PlazaGround");
            var props = new MB("PlazaProps"); var shafts = new MB("PlazaPoles");
            var pglass = new MB("PlazaGlass");

            // ---- paving bands around the rotary (kerb faces towards the asphalt), the asphalt, the planted island
            System.Action<string, Vector3, Vector3> walk = (n, a, b) => { ground.BoxMM(a, b, "Paving", FYP); ground.BoxMM(a, b, "Kerb", FXN | FXP | FZN | FZP); ColMM(pc, n, a, b); };
            PlazaWays(ground, pc, walk);                                             // south walk with the ways to the road, gutter, tactile path (StationBuilder.PlazaLife.cs)
            walk("Walk_N", V3(X0, Y - 0.2f, rz.y), V3(X1, Y, Z1));
            walk("Walk_W", V3(X0, Y - 0.2f, rz.x), V3(rx.x, Y, rz.y));
            walk("Walk_E", V3(rx.y, Y - 0.2f, rz.x), V3(X1, Y, rz.y));
            // kerb stones along the rotary edge (a lighter strip on the walk)
            foreach (var k in new[] { new Vector4(rx.x, rz.y, rx.y, rz.y + 0.18f), new Vector4(rx.x - 0.18f, rz.x, rx.x, rz.y), new Vector4(rx.y, rz.x, rx.y + 0.18f, rz.y) })
                ground.QuadN(V3(k.x, Y + 0.002f, k.y), V3(k.x, Y + 0.002f, k.w), V3(k.z, Y + 0.002f, k.w), V3(k.z, Y + 0.002f, k.y), Vector3.up, "Kerb");
            ground.BoxMM(V3(rx.x, ay - 0.15f, rz.x), V3(rx.y, ay, rz.y), "Asphalt", FYP);
            ColMM(pc, "Rotary", V3(rx.x, ay - 0.15f, rz.x), V3(rx.y, ay, rz.y));
            // lane markings: a white edge line inside the kerb, stop bars at the bus berths
            ground.QuadN(V3(rx.x + 0.3f, ay + 0.002f, rz.y - 0.45f), V3(rx.x + 0.3f, ay + 0.002f, rz.y - 0.3f), V3(rx.y - 0.3f, ay + 0.002f, rz.y - 0.3f), V3(rx.y - 0.3f, ay + 0.002f, rz.y - 0.45f), Vector3.up, "RoadLine");
            foreach (float bx in BusShelterX)
                ground.QuadN(V3(bx - 3.3f, ay + 0.002f, rz.y - 3.2f), V3(bx - 3.3f, ay + 0.002f, rz.y - 0.45f), V3(bx - 3.15f, ay + 0.002f, rz.y - 0.45f), V3(bx - 3.15f, ay + 0.002f, rz.y - 3.2f), Vector3.up, "RoadLine");
            var ix = IslandXR; var iz = IslandZR;
            foreach (var h in new[] { new Vector2(ix.x, -IslandGap), new Vector2(IslandGap, ix.y) })
            {
                props.BoxMM(V3(h.x, ay, iz.x), V3(h.y, Y + 0.35f, iz.y), "Kerb", FNoBottom);
                props.BoxMM(V3(h.x + 0.2f, Y + 0.35f, iz.x + 0.2f), V3(h.y - 0.2f, Y + 0.37f, iz.y - 0.2f), "Soil", FYP);
                Shrubs(props, h.x + 0.6f, h.y - 0.6f, iz.x + 0.6f, iz.y - 0.6f, Y + 0.37f, h.x < 0f ? 101 : 102);
                ColMM(pc, h.x < 0f ? "Island_W" : "Island_E", V3(h.x, ay, iz.x), V3(h.y, Y + 0.9f, iz.y));
            }
            // the way through it: paving between the halves, a zebra crossing over the lane on either side (as on the road outside)
            ground.QuadN(V3(-IslandGap, ay + 0.003f, iz.x), V3(-IslandGap, ay + 0.003f, iz.y), V3(IslandGap, ay + 0.003f, iz.y), V3(IslandGap, ay + 0.003f, iz.x), Vector3.up, "Paving");
            foreach (float zc in new[] { (rz.x + iz.x) * 0.5f, (iz.y + rz.y) * 0.5f })
                for (int k = 0; k < 4; k++)
                {
                    float z = zc - 1.575f + k * 0.9f;
                    ground.QuadN(V3(-2f, ay + 0.003f, z), V3(-2f, ay + 0.003f, z + 0.45f), V3(2f, ay + 0.003f, z + 0.45f), V3(2f, ay + 0.003f, z), Vector3.up, "RoadLine");
                }

            // ---- bus stops 1-3: curved-roof shelters facing the rotary, pole with the round のりば plate (bus_stop_{n}), timetable box
            for (int i = 0; i < BusShelterX.Length; i++)
            {
                float bsx = BusShelterX[i], z0 = ShelterZ - 0.9f, z1 = ShelterZ + 0.9f;
                Shelter(props, pglass, pc, "BusShelter_" + (i + 1), bsx - 2.5f, bsx + 2.5f, z0, z1, true);
                var pole = V3(bsx - 3.0f, Y, rz.y + 0.45f);
                props.Cyl(pole, 0.045f, 2.55f, 10, "PoleGrey");
                props.Disc(pole + V3(0f, 2.3f, 0f), Vector3.forward, 0.24f, 0.03f, 16, "SignPlate");
                SignWall("bus_stop_" + (i + 1), pole + V3(0f, 2.3f, -0.017f), Vector3.back);
                SignWall("bus_stop_" + (i + 1), pole + V3(0f, 2.3f, 0.017f), Vector3.forward);
                props.BoxMM(pole + V3(0.05f, 1.05f, -0.03f), pole + V3(0.45f, 1.6f, 0.03f), "SignPlate");
                props.BoxMM(pole + V3(-0.15f, 0f, -0.15f), pole + V3(0.15f, 0.08f, 0.15f), "Kerb");
                ColMM(pc, "BusPole_" + (i + 1), pole - V3(0.15f, 0f, 0.15f), pole + V3(0.15f, 2.5f, 0.15f));
            }
            // ---- taxi rank: pole with the タクシーのりば plate and a small flat-roof shelter
            {
                var tx = TaxiShelterX;
                Shelter(props, pglass, pc, "TaxiShelter", tx.x, tx.y, ShelterZ - 0.9f, ShelterZ + 0.9f, false);
                var pole = V3(tx.x - 0.6f, Y, rz.y + 0.45f);
                props.Cyl(pole, 0.045f, 2.6f, 10, "PoleGrey");
                var ts = SignSize("taxi");
                props.BoxMM(pole + V3(-ts.x * 0.5f - 0.03f, 2.2f - ts.y * 0.5f - 0.03f, -0.015f), pole + V3(ts.x * 0.5f + 0.03f, 2.2f + ts.y * 0.5f + 0.03f, 0.015f), "SignPlate");
                SignWall("taxi", pole + V3(0f, 2.2f, -0.017f), Vector3.back);
                SignWall("taxi", pole + V3(0f, 2.2f, 0.017f), Vector3.forward);
                ColMM(pc, "TaxiPole", pole - V3(0.15f, 0f, 0.15f), pole + V3(0.15f, 2.5f, 0.15f));
            }

            // ---- police box (交番) facade: small two-storey box, no name, red lamp over the door (koban_lamp)
            {
                var kx = KobanX; float kz0 = Z1, kz1 = Z1 + 5f, kh = 6.6f;
                props.BoxMM(V3(kx.x, Y, kz0), V3(kx.y, kh, kz1), "KobanWall", FNoBottom);
                props.BoxMM(V3(kx.x - 0.1f, kh, kz0 - 0.1f), V3(kx.y + 0.1f, kh + 0.5f, kz1 + 0.1f), "WallWhite", FNoBottom);   // parapet
                float kc = (kx.x + kx.y) * 0.5f;
                props.BoxMM(V3(kc - 0.8f, Y, kz0 - 0.03f), V3(kc + 0.6f, Y + 2.3f, kz0), "GlassDark", FZN | FXN | FXP | FYP);          // door
                WindowFrame(props, kc - 0.8f, kc + 0.6f, Y, Y + 2.3f, kz0, false); WindowFrame(props, kx.x + 0.4f, kc - 1.2f, Y + 0.9f, Y + 2.2f, kz0, true);
                props.BoxMM(V3(kx.x + 0.4f, Y + 0.9f, kz0 - 0.03f), V3(kc - 1.2f, Y + 2.2f, kz0), "WindowCool", FZN);              // lit ground-floor window
                for (int w = 0; w < 2; w++)
                {
                    props.BoxMM(V3(kx.x + 0.6f + w * 2.3f, 3.9f, kz0 - 0.03f), V3(kx.x + 2.0f + w * 2.3f, 5.5f, kz0), "GlassDark", FZN | FXN | FXP | FYP | FYN);
                    WindowFrame(props, kx.x + 0.6f + w * 2.3f, kx.x + 2.0f + w * 2.3f, 3.9f, 5.5f, kz0, true);
                }
                props.BoxMM(V3(kc - 1.3f, Y + 2.6f, kz0 - 1.0f), V3(kc + 1.1f, Y + 2.72f, kz0), "SteelWhite");                      // canopy over the door
                var lamp = V3(kc - 0.1f, Y + 3.15f, kz0 - 0.32f);
                props.BoxMM(lamp - V3(0.04f, 0f, -0.04f), lamp + V3(0.04f, 0.04f, 0.32f), "Steel");                                     // bracket
                props.Box(lamp, V3(0.32f, 0.32f, 0.32f), Quaternion.identity, "KobanRed");
                SignWall("koban_lamp", lamp + V3(0f, 0f, -0.162f), Vector3.back);
                ColMM(pc, "Koban", V3(kx.x, Y, kz0), V3(kx.y, kh, kz1));
            }

            // ---- multi-storey bike park front (3 open floors, railings, racks on the ground floor)
            {
                var bx = BikeParkX; float bz0 = Z1, bz1 = Z1 + 9f, fh = 2.7f;
                for (int f = 1; f <= 3; f++) props.BoxMM(V3(bx.x, f * fh - 0.25f, bz0), V3(bx.y, f * fh, bz1), "Kerb");
                props.BoxMM(V3(bx.x, Y, bz1 - 0.2f), V3(bx.y, 3 * fh, bz1), "WallWhite");
                props.BoxMM(V3(bx.x, Y, bz0), V3(bx.x + 0.25f, 3 * fh, bz1), "WallWhite");
                props.BoxMM(V3(bx.y - 0.25f, Y, bz0), V3(bx.y, 3 * fh, bz1), "WallWhite");
                for (float x = bx.x + 4f; x < bx.y - 1f; x += 4f) props.BoxMM(V3(x - 0.2f, Y, bz0), V3(x + 0.2f, 3 * fh, bz0 + 0.4f), "Kerb");
                for (int f = 1; f < 3; f++)
                {
                    float fy = f * fh;
                    props.BoxMM(V3(bx.x, fy + 1.05f, bz0 - 0.03f), V3(bx.y, fy + 1.1f, bz0 + 0.03f), "FenceGrey");
                    props.QuadN(V3(bx.x, fy, bz0), V3(bx.x, fy + 1.05f, bz0), V3(bx.y, fy + 1.05f, bz0), V3(bx.y, fy, bz0), Vector3.back, "FenceMesh");
                    props.QuadN(V3(bx.x, fy, bz0), V3(bx.x, fy + 1.05f, bz0), V3(bx.y, fy + 1.05f, bz0), V3(bx.y, fy, bz0), Vector3.forward, "FenceMesh");
                }
                for (int row = 0; row < 2; row++)
                    for (float x = bx.x + 0.8f; x < bx.y - 0.8f; x += 0.7f)
                    {
                        float z = bz0 + 2.5f + row * 3.0f;
                        props.BoxMM(V3(x - 0.015f, Y, z - 0.3f), V3(x + 0.015f, Y + 0.75f, z - 0.27f), "Stainless", FXN | FXP | FZN);
                        props.BoxMM(V3(x - 0.015f, Y, z + 0.27f), V3(x + 0.015f, Y + 0.75f, z + 0.3f), "Stainless", FXN | FXP);
                        props.BoxMM(V3(x - 0.015f, Y + 0.72f, z - 0.3f), V3(x + 0.015f, Y + 0.75f, z + 0.3f), "Stainless", FXN | FXP);
                    }
                foreach (var t in BikeParkTubes(props.Night))
                    if (t.z < Z1 + 4f) TubeFitting(props, t.x, t.z, t.y, t.w > 0f);
                    else { props.BoxMM(V3(t.x - 0.62f, t.y - 0.06f, t.z - 0.10f), V3(t.x + 0.62f, t.y, t.z + 0.10f), "SteelWhite", FYN | FZN); props.BoxMM(V3(t.x - 0.60f, t.y - 0.097f, t.z - 0.045f), V3(t.x + 0.60f, t.y - 0.0601f, t.z + 0.045f), t.w > 0f ? "LedPanel" : "LedOff", FYN | FZN); }      // deep inside: nobody comes under them
                props.QuadN(V3(bx.x, Y + 0.003f, bz0), V3(bx.x, Y + 0.003f, bz1), V3(bx.y, Y + 0.003f, bz1), V3(bx.y, Y + 0.003f, bz0), Vector3.up, "Asphalt");
                ColMM(pc, "BikePark", V3(bx.x, Y, bz0), V3(bx.y, 3 * fh, bz1));
            }

            // ---- two vending machines by the stair foot (backlit fronts)
            for (int i = 0; i < VendingX.Length; i++)
            {
                float vx = VendingX[i], fz = Z1 - 0.8f;
                VendingMachine(pc, "Vending_" + i, V3(vx, Y, fz), Quaternion.identity, i);
            }
            Bins(props, pc, "Bins_Plaza", V3(VendingX[1] - 1.25f, Y, Z1 - 0.6f), Quaternion.identity, false);

            // ---- planters on the side and south walks
            var greenW = new MB("PlazaGreen_W"); var greenE = new MB("PlazaGreen_E"); var greenS = new MB("PlazaGreen_S"); var hedgeW = new MB("PlazaHedge_W"); var hedgeE = new MB("PlazaHedge_E");      // of their own: from most places most of them are out of the picture
            foreach (var pl in new[] { new Vector4(X0 + 3f, rz.x + 3f, X0 + 5f, rz.y - 3f), new Vector4(X1 - 5f, rz.x + 3f, X1 - 3f, rz.y - 3f),
                                       new Vector4(-23.5f, Z0 + 3f, -20.5f, Z0 + 5f), new Vector4(20.5f, Z0 + 3f, 23.5f, Z0 + 5f) })
            {
                var g = pl.y < rz.x ? greenS : pl.x < 0f ? greenW : greenE;
                g.BoxMM(V3(pl.x, Y, pl.y), V3(pl.z, Y + 0.5f, pl.w), "Kerb", FNoBottom);
                g.BoxMM(V3(pl.x + 0.12f, Y + 0.5f, pl.y + 0.12f), V3(pl.z - 0.12f, Y + 0.52f, pl.w - 0.12f), "Soil", FYP);
                Shrubs(g, pl.x + 0.3f, pl.z - 0.3f, pl.y + 0.3f, pl.w - 0.3f, Y + 0.52f, (int)(pl.x * 13 + pl.y * 7));
                ColMM(pc, "Planter_" + F2(pl.x) + "_" + F2(pl.y), V3(pl.x, Y, pl.y), V3(pl.z, Y + 1.0f, pl.w));
            }

            // ---- green lamp poles (research §1 "Building look": green lamp posts); lights in StationBuilder.Lights.cs
            foreach (var p in PlazaPoles)
            {
                float by = (p.x > IslandXR.x && p.x < IslandXR.y && p.y > IslandZR.x && p.y < IslandZR.y) ? Y + 0.37f : Y;
                shafts.Cyl(V3(p.x, by, p.y), 0.09f, 6.0f - (by - Y), 10, "PoleGreen", false);
                shafts.BoxMM(V3(p.x - 0.14f, by, p.y - 0.14f), V3(p.x + 0.14f, by + 0.6f, p.y + 0.14f), "PoleGreen");
                PoleHead(props, p, 0f, Y + 6f, "PoleGreen");
                ColMM(pc, "Pole_" + F2(p.x) + "_" + F2(p.y), V3(p.x - 0.15f, by, p.y - 0.15f), V3(p.x + 0.15f, 3f, p.y + 0.15f));
            }

            // ---- low hedges along the plaza's sides (the invisible boundary sits just inside them)
            foreach (float hx in new[] { X0 - 0.9f, X1 + 0.1f })
                Hedge(hx < 0f ? hedgeW : hedgeE, V3(hx, Y - 0.2f, Z0 + 1.5f), V3(hx + 0.8f, Y + 0.9f, Z1 - 0.5f));

            // ---- invisible boundary (the town edge band at the far side is a trigger, StationBuilder.Lights.cs)
            var sx = StreetStairX;
            ColMM(pc, "Bound_S", V3(X0 - 1f, Y, Z0 - 0.6f), V3(X1 + 1f, Y + 4f, Z0 - 0.3f));
            ColMM(pc, "Bound_W", V3(X0 - 0.3f, Y, Z0 - 0.6f), V3(X0, Y + 4f, Z1 + 0.3f));
            ColMM(pc, "Bound_E", V3(X1, Y, Z0 - 0.6f), V3(X1 + 0.3f, Y + 4f, Z1 + 0.3f));
            ColMM(pc, "Bound_N_W", V3(X0, Y, Z1), V3(sx.x - 0.2f, Y + 4f, Z1 + 0.3f));
            ColMM(pc, "Bound_N_E", V3(sx.y + 0.2f, Y, Z1), V3(X1, Y + 4f, Z1 + 0.3f));

            Emit(ground, parent);
            Emit(props, parent); EmitShafts(shafts, parent);
            Emit(pglass, parent, Lit.Probe);
            foreach (var g in new[] { greenW, greenE, greenS, hedgeW, hedgeE }) Emit(g, parent);
            PlazaLife(parent, pc);
            Log("plaza x " + F2(X0) + ".." + F2(X1) + " z " + F2(Z0) + ".." + F2(Z1) + ": rotary, island, bus stops 1-3, taxi rank, police box, bike park, 2 vending machines, " +
                PlazaPoles.Length + " lamp poles, boundary");
        }

        /// <summary>Aluminium frame (6 cm) round a pane that stands 3 cm out of a wall facing -z; middle = a mullion.</summary>
        static void WindowFrame(MB mb, float x0, float x1, float y0, float y1, float z, bool middle)
        {
            const float w = 0.06f; mb.BoxMM(V3(x0 - w, y0 - (middle ? w : 0f), z - 0.02f), V3(x1 + w, y1 + w, z), "WinFrame", FZN | FXN | FXP | FYP | FYN);
            mb.BoxMM(V3((x0 + x1) * 0.5f - 0.025f, y0, z - 0.045f), V3((x0 + x1) * 0.5f + 0.025f, y1, z - 0.03f), "WinFrame", FZN | FXN | FXP);
            if (middle) mb.BoxMM(V3(x0 - w - 0.03f, y0 - w - 0.03f, z - 0.09f), V3(x1 + w + 0.03f, y0 - w, z), "WinFrame", FAll & ~FZP);       // sill
        }

        /// <summary>Bus / taxi shelter between x0..x1, z0 (front, rotary side) .. z1 (back): posts at the back, glass back panel, roof
        /// (curved in 4 segments for bus shelters, flat for the taxi one), a bench.</summary>
        static void Shelter(MB mb, MB glass, Transform pc, string name, float x0, float x1, float z0, float z1, bool curved)
        {
            float Y = RailLayout.PlazaY, h = 2.55f;
            foreach (float x in new[] { x0 + 0.15f, x1 - 0.15f })
                mb.BoxMM(V3(x - 0.05f, Y, z1 - 0.15f), V3(x + 0.05f, Y + h + 0.2f, z1 - 0.05f), "PoleGrey");
            glass.QuadN(V3(x0 + 0.2f, Y + 0.15f, z1 - 0.1f), V3(x0 + 0.2f, Y + 2.1f, z1 - 0.1f), V3(x1 - 0.2f, Y + 2.1f, z1 - 0.1f), V3(x1 - 0.2f, Y + 0.15f, z1 - 0.1f), Vector3.back, "Glass");
            glass.QuadN(V3(x0 + 0.2f, Y + 0.15f, z1 - 0.1f), V3(x0 + 0.2f, Y + 2.1f, z1 - 0.1f), V3(x1 - 0.2f, Y + 2.1f, z1 - 0.1f), V3(x1 - 0.2f, Y + 0.15f, z1 - 0.1f), Vector3.forward, "Glass");
            if (curved)
            {
                int seg = 4;
                for (int s = 0; s < seg; s++)
                {
                    float a0 = s / (float)seg, a1 = (s + 1) / (float)seg;
                    float za = Mathf.Lerp(z1 + 0.1f, z0 - 0.3f, a0), zb = Mathf.Lerp(z1 + 0.1f, z0 - 0.3f, a1);
                    float ya = Y + h + 0.25f * Mathf.Sin(a0 * Mathf.PI), yb = Y + h + 0.25f * Mathf.Sin(a1 * Mathf.PI);
                    mb.Beam(V3((x0 + x1) * 0.5f, ya, za), V3((x0 + x1) * 0.5f, yb, zb), x1 - x0, 0.05f, "ShelterRoof");
                }
            }
            else mb.BoxMM(V3(x0, Y + h, z0 - 0.3f), V3(x1, Y + h + 0.08f, z1 + 0.1f), "ShelterRoof");
            // the fitting under the roof: bright over the taxi queue, one short tube at the bus stops
            float cx = (x0 + x1) * 0.5f, lz = (z0 + z1) * 0.5f, half = curved ? 0.6f : 1.2f, ly = Y + h + (curved ? 0.17f : -0.01f);
            mb.BoxMM(V3(cx - half - 0.04f, ly - 0.03f, lz - 0.07f), V3(cx + half + 0.04f, ly + 0.03f, lz + 0.07f), "PoleGrey", FNoBottom);
            mb.BoxMM(V3(cx - half, ly - 0.055f, lz - 0.05f), V3(cx + half, ly - 0.03f, lz + 0.05f), curved ? "LampWeak" : "LampHead", FAll & ~FYP);
            mb.BoxMM(V3(x0 + 0.6f, Y + 0.42f, z1 - 0.55f), V3(x1 - 0.6f, Y + 0.46f, z1 - 0.15f), "Stainless");
            foreach (float x in new[] { x0 + 0.8f, x1 - 0.8f }) mb.BoxMM(V3(x - 0.03f, Y, z1 - 0.5f), V3(x + 0.03f, Y + 0.42f, z1 - 0.2f), "Stainless");
            ColMM(pc, name + "_Back", V3(x0, Y, z1 - 0.15f), V3(x1, Y + 2.2f, z1 - 0.05f));
            ColMM(pc, name + "_Bench", V3(x0 + 0.6f, Y, z1 - 0.55f), V3(x1 - 0.6f, Y + 0.46f, z1 - 0.15f));
        }

        /// <summary>A few low shrub blocks in a rectangle (deterministic).</summary>
        static void Shrubs(MB mb, float x0, float x1, float z0, float z1, float y, int seed)
        {
            var r = new Rng((uint)(seed * 2654435761u + 17u));
            int n = Mathf.Clamp(Mathf.RoundToInt((x1 - x0) * (z1 - z0) / 1.2f), 2, 40);
            for (int i = 0; i < n; i++)
            {
                float cx = r.Range(x0, x1), cz = r.Range(z0, z1), s = r.Range(0.5f, 0.9f), hh = r.Range(0.35f, 0.7f);
                float ax = Mathf.Max(x0, cx - s * 0.5f), bx = Mathf.Min(x1, cx + s * 0.5f), az = Mathf.Max(z0, cz - s * 0.5f), bz = Mathf.Min(z1, cz + s * 0.5f);
                Bush(mb, V3((ax + bx) * 0.5f, y - 0.02f, (az + bz) * 0.5f), V3(bx - ax, hh * 1.05f, bz - az) * 1.12f, r.Range(0f, 45f), seed * 31 + i);
            }
        }

        // ================================================================== surroundings

        static void BuildSurroundings(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Surroundings").transform;
            float Y = RailLayout.PlazaY, Z0 = RailLayout.PlazaZ.x;

            // ---- the road at the plaza's far side, its far walk, a zebra crossing, and the station road running south
            var road = new MB("Roads");
            float rz1 = Z0, rz0 = Z0 - RoadWidth, rxL = -150f, rxR = 150f, ry = Y - 0.15f;
            road.BoxMM(V3(rxL, ry - 0.15f, rz0), V3(rxR, ry, rz1), "Asphalt", FYP);
            for (float x = rxL; x < rxR; x += 6f) road.QuadN(V3(x, ry + 0.002f, (rz0 + rz1) * 0.5f - 0.075f), V3(x, ry + 0.002f, (rz0 + rz1) * 0.5f + 0.075f), V3(x + 3f, ry + 0.002f, (rz0 + rz1) * 0.5f + 0.075f), V3(x + 3f, ry + 0.002f, (rz0 + rz1) * 0.5f - 0.075f), Vector3.up, "RoadLine");
            foreach (var s in new[] { V3(rxL, rz0 + 0.25f, rxR), V3(rxL, rz1 - 0.4f, WayIn.x), V3(WayIn.y, rz1 - 0.4f, WayOut.x), V3(WayOut.y, rz1 - 0.4f, rxR) })      // edge lines, open where the rotary's ways come out
                Flat(road, s.x, s.z, s.y, s.y + 0.15f, ry + 0.002f, "RoadLine");
            for (float z = rz0 + 0.6f; z < rz1 - 0.6f; z += 0.9f)
                road.QuadN(V3(-2f, ry + 0.003f, z), V3(-2f, ry + 0.003f, z + 0.45f), V3(2f, ry + 0.003f, z + 0.45f), V3(2f, ry + 0.003f, z), Vector3.up, "RoadLine");
            float wz0 = rz0 - 3f;
            road.BoxMM(V3(rxL, Cfg.GroundY, wz0), V3(-4.5f, Y, rz0), "Paving", FYP | FZP);
            road.BoxMM(V3(4.5f, Cfg.GroundY, wz0), V3(rxR, Y, rz0), "Paving", FYP | FZP);
            road.BoxMM(V3(-4.5f, ry - 0.15f, -250f), V3(4.5f, ry, rz0), "Asphalt", FYP);
            road.BoxMM(V3(-7f, Cfg.GroundY, -250f), V3(-4.5f, Y, wz0), "Paving", FYP | FXP);
            road.BoxMM(V3(4.5f, Cfg.GroundY, -250f), V3(7f, Y, wz0), "Paving", FYP | FXN);
            for (float z = -248f; z < wz0 - 2f; z += 6f) road.QuadN(V3(-0.075f, ry + 0.002f, z), V3(-0.075f, ry + 0.002f, z + 3f), V3(0.075f, ry + 0.002f, z + 3f), V3(0.075f, ry + 0.002f, z), Vector3.up, "RoadLine");
            // paving between the plaza and the station front (under the passage and the East stairs; not walkable)
            road.BoxMM(V3(RailLayout.PlazaX.x - 2f, Cfg.GroundY, RailLayout.PlazaZ.y), V3(RailLayout.PlazaX.y + 2f, Y, Cfg.CorridorZ0 - 0.3f), "Paving", FYP | FXN | FXP | FZP);
            Emit(road, parent);

            // ---- ground: lightmapped tiles near the station, probe-lit beyond; the line corridor (formation) is left open for |x| <= LineX1
            var gNear = new MB("Ground_Near"); var gFar = new MB("Ground_Far");
            float gy = Cfg.GroundY, tile = 50f;
            var bandsIn = new[] { new Vector2(-400f, Cfg.CorridorZ0 - 0.3f), new Vector2(RailLayout.NorthFenceZ + 0.3f, 400f) };
            var bandsOut = new[] { new Vector2(-400f, 400f) };
            for (float x = -600f; x < 600f - 1e-3f; x += tile)
            {
                bool lineHere = x + tile > RailLayout.LineX0 + 1e-3f && x < RailLayout.LineX1 - 1e-3f;
                foreach (var band in lineHere ? bandsIn : bandsOut)
                {
                    float far0 = band.x;                                             // far tiles are lit by one probe anyway: one strip to a run of them (736 triangles -> 116)
                    System.Action<float> strip = z => { if (z > far0 + 1e-3f) gFar.QuadN(V3(x, gy, far0), V3(x, gy, z), V3(x + tile, gy, z), V3(x + tile, gy, far0), Vector3.up, "Ground"); };
                    for (float z = band.x; z < band.y - 1e-3f; z += tile)
                    {
                        float z1 = Mathf.Min(z + tile, band.y);
                        if (!(x >= -100f && x + tile <= 100f && z >= -150f && z1 <= 100f)) continue;
                        strip(z); far0 = z1; gNear.QuadN(V3(x, gy, z), V3(x, gy, z1), V3(x + tile, gy, z1), V3(x + tile, gy, z), Vector3.up, "Ground");
                    }
                    strip(band.y);
                }
            }
            Emit(gNear, parent, Lit.Lightmap, Cfg.GroundLightmapScale);
            Emit(gFar, parent, Lit.Probe);

            // ---- line-side fences (chain-link) along both corridor edges
            var fences = new[] { new MB("LineFences_W"), new MB("LineFences"), new MB("LineFences_E") };                    // in three parts: a view from the plaza needs one of them
            foreach (float fz in new[] { Cfg.CorridorZ0, RailLayout.NorthFenceZ })
            {
                float fx0 = -200f, fx1 = 200f, cut = 60f;
                var spans = fz < 0f ? new[] { new Vector2(fx0, -cut), new Vector2(-cut, -12.5f), new Vector2(12.5f, cut), new Vector2(cut, fx1) } : new[] { new Vector2(fx0, -cut), new Vector2(-cut, cut), new Vector2(cut, fx1) };
                foreach (var sp in spans)
                {
                    var fence = fences[sp.y <= -cut + 0.1f ? 0 : sp.x >= cut - 0.1f ? 2 : 1]; bool last = sp.y > fx1 - 0.1f || sp.y < 0f && sp.y > -13f;
                    for (float x = sp.x; x <= sp.y - (last ? 0f : 1.25f) + 1e-3f; x += 2.5f) fence.BoxMM(V3(x - 0.03f, gy, fz - 0.03f), V3(x + 0.03f, gy + 1.77f, fz + 0.03f), "FenceGrey", fence == fences[1] ? FXN | FXP | FZN | FZP : FZN | FZP);      // no lids: they end inside the rail; far away only the broad sides
                    fence.BoxMM(V3(sp.x, gy + 1.75f, fz - 0.032f), V3(sp.y, gy + 1.8f, fz + 0.032f), "FenceGrey");
                    fence.QuadN(V3(sp.x, gy + 0.05f, fz), V3(sp.x, gy + 1.75f, fz), V3(sp.y, gy + 1.75f, fz), V3(sp.y, gy + 0.05f, fz), Vector3.forward, "FenceMesh");
                    fence.QuadN(V3(sp.x, gy + 0.05f, fz), V3(sp.x, gy + 1.75f, fz), V3(sp.y, gy + 1.75f, fz), V3(sp.y, gy + 0.05f, fz), Vector3.back, "FenceMesh");
                }
            }
            foreach (var f in fences) Emit(f, parent, Lit.Probe);

            // ---- distant silhouettes: low houses and blocks on a jittered grid, kept off the line, the plaza, the roads and the west stair
            var silKeys = new[] { "NW", "NE", "SW", "SE" };
            var sil = new Dictionary<string, MB>();
            foreach (var k in silKeys) sil[k] = new MB("Silhouettes_" + k);
            var seen = Rect.MinMaxRect(-100f, RailLayout.PlazaZ.x - RoadWidth - 25f, 100f, WestStairBottomZ + 30f);
            var rng = new Rng(0xC0FFEEu);
            int buildings = 0;
            const float cell = 16f;
            for (float gx = -280f; gx <= 280f; gx += cell)
                for (float gz = -280f; gz <= 240f; gz += cell)
                {
                    float px = gx + rng.Range(-3f, 3f), pz = gz + rng.Range(-3f, 3f);
                    float w = rng.Range(7f, 13f), d = rng.Range(7f, 12f);
                    float dist = Mathf.Sqrt(px * px + pz * pz);
                    float h = dist < 90f ? rng.Range(5f, 10f) : rng.Range(6f, 18f);
                    bool gable = rng.Next() < 0.4f && h < 10f;
                    bool keep = rng.Next() < 0.78f;
                    rng.Next(); rng.Next();
                    if (!keep || dist < 36f) continue;
                    if (!SilhouetteFree(px - w * 0.5f, px + w * 0.5f, pz - d * 0.5f, pz + d * 0.5f)) continue;
                    var mb = sil[(pz >= 0f ? "N" : "S") + (px >= 0f ? "E" : "W")];
                    TownHouse(mb, px, pz, w, d, gy, h, gable, ++buildings, seen);
                }
            foreach (var k in silKeys) Emit(sil[k], parent, Lit.Probe);
            Log("surroundings: road z " + F2(rz0) + ".." + F2(rz1) + " + station road south, ground tiles, line fences, " + buildings + " houses");
        }

        /// <summary>Whether a silhouette footprint stays clear of the line corridor, the station / plaza / roads and the west stair.</summary>
        static bool SilhouetteFree(float x0, float x1, float z0, float z1)
        {
            System.Func<float, float, float, float, bool> hit = (ax, bx, az, bz) => x1 > ax && x0 < bx && z1 > az && z0 < bz;
            if (hit(-1000f, 1000f, Cfg.CorridorZ0 - 4f, RailLayout.NorthFenceZ + 4f)) return false;                    // line corridor
            if (hit(RailLayout.PlazaX.x - 4f, RailLayout.PlazaX.y + 4f, RailLayout.PlazaZ.x - RoadWidth - 6f, RailLayout.NorthFenceZ + 4f)) return false;   // plaza + station
            if (hit(-1000f, 1000f, RailLayout.PlazaZ.x - RoadWidth - 5f, RailLayout.PlazaZ.x + 1f)) return false;         // the road + far walk
            if (hit(-10f, 10f, -1000f, RailLayout.PlazaZ.x)) return false;                                                 // station road
            if (hit(-14f, 14f, RailLayout.NorthFenceZ, WestStairBottomZ + 10f)) return false;                                // west stair + its landing
            return true;
        }
    }
}
