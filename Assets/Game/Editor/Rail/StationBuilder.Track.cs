// StationBuilder.Track.cs  -  tracks 1-3 (ballast, concrete sleepers, rails, catenary) over LineX0..LineX1, the side platform P1 and the
// island (edge white band, yellow tactile strip with inner line, car-stop marks for a 6-car train stopped centred), canopies on blue
// columns with a green band, LED fixtures, benches, hanging departure boards, station-name boards and track signs, platform fences, and
// the invisible platform-edge walls (CONTRACT "PlatformEdges"). Research station_and_line.md §1 "Platforms".
using System.Collections.Generic;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== tracks

        static void BuildTracks(Transform geo)
        {
            var parent = Node(geo, "Track").transform;
            float x0All = RailLayout.LineX0, x1All = RailLayout.LineX1;
            int chunks = Mathf.CeilToInt((x1All - x0All) / Cfg.TrackChunk - 1e-4f);
            float railOff = Cfg.Gauge * 0.5f + 0.0325f;                       // rail centre from the track centre
            var ballast = new List<Vector2> { new Vector2(-1.95f, Cfg.FormationY), new Vector2(-1.40f, -0.22f), new Vector2(1.40f, -0.22f), new Vector2(1.95f, Cfg.FormationY) };
            int sleepers = 0, portals = 0;
            for (int c = 0; c < chunks; c++)
            {
                float x0 = x0All + c * Cfg.TrackChunk, x1 = Mathf.Min(x0 + Cfg.TrackChunk, x1All);
                var mb = new MB("Track_" + c.ToString("00"));
                // formation strip between the corridor edges, with its retaining faces up to the outside ground
                mb.BoxMM(V3(x0, Cfg.FormationY - 0.1f, Cfg.CorridorZ0), V3(x1, Cfg.FormationY, RailLayout.NorthFenceZ), "Formation", FYP);
                mb.BoxMM(V3(x0, Cfg.FormationY, Cfg.CorridorZ0 - 0.3f), V3(x1, Cfg.GroundY, Cfg.CorridorZ0), "PlatformFace", FZP | FYP);
                mb.BoxMM(V3(x0, Cfg.FormationY, RailLayout.NorthFenceZ), V3(x1, Cfg.GroundY, RailLayout.NorthFenceZ + 0.3f), "PlatformFace", FZN | FYP);
                for (int t = 1; t <= 3; t++)
                {
                    float z = RailLayout.TrackZ(t);
                    mb.Prism(ballast, V3(0f, 0f, z), Vector3.forward, Vector3.up, Vector3.right, x0, x1, "Ballast", false);
                    int k0 = Mathf.CeilToInt((x0 - x0All) / Cfg.SleeperPitch - 0.5f), k1 = Mathf.CeilToInt((x1 - x0All) / Cfg.SleeperPitch - 0.5f);
                    for (int k = k0; k < k1; k++)
                    {
                        float x = x0All + (k + 0.5f) * Cfg.SleeperPitch;
                        mb.BoxMM(V3(x - 0.12f, -0.32f, z - 1.0f), V3(x + 0.12f, -0.153f, z + 1.0f), "Sleeper", FNoBottom);
                        sleepers++;
                    }
                    for (int s = -1; s <= 1; s += 2)
                    {
                        float zc = z + s * railOff;
                        mb.BoxMM(V3(x0, -0.153f, zc - 0.065f), V3(x1, -0.123f, zc + 0.065f), "Rail", FYP | FZN | FZP);       // foot
                        mb.BoxMM(V3(x0, -0.123f, zc - 0.008f), V3(x1, -0.040f, zc + 0.008f), "Rail", FZN | FZP);             // web
                        mb.BoxMM(V3(x0, -0.040f, zc - 0.0325f), V3(x1, 0f, zc + 0.0325f), "Rail", FZN | FZP);               // head sides
                        mb.BoxMM(V3(x0, -0.040f, zc - 0.0325f), V3(x1, 0f, zc + 0.0325f), "RailHead", FYP);                 // running surface
                    }
                    // contact wire + messenger (simple: no stagger, no droppers between portals)
                    mb.BoxMM(V3(x0, Cfg.ContactWireY - 0.008f, z - 0.008f), V3(x1, Cfg.ContactWireY + 0.008f, z + 0.008f), "Wire", FAll & ~(FXN | FXP));
                    mb.BoxMM(V3(x0, Cfg.MessengerY - 0.01f, z - 0.01f), V3(x1, Cfg.MessengerY + 0.01f, z + 0.01f), "Wire", FAll & ~(FXN | FXP));
                }
                // catenary portals every CatenaryPitch, left out where the deck and the platform stairs stand
                float zA = Cfg.CorridorZ0 + 1.0f, zB = RailLayout.NorthFenceZ - 1.2f;
                for (float px = x0All; px < x1 - 1e-3f; px += Cfg.CatenaryPitch)
                {
                    if (px < x0 - 1e-3f) continue;
                    if (px > RailLayout.PassageX.x - 5f && px < StairBottomX + 2f) continue;
                    foreach (float pz in new[] { zA, zB })
                        mb.BoxMM(V3(px - 0.15f, Cfg.FormationY, pz - 0.15f), V3(px + 0.15f, Cfg.PortalBeamY + 0.3f, pz + 0.15f), "Steel");
                    mb.BoxMM(V3(px - 0.12f, Cfg.PortalBeamY - 0.15f, zA), V3(px + 0.12f, Cfg.PortalBeamY + 0.15f, zB), "Steel");
                    for (int t = 1; t <= 3; t++)
                    {
                        float z = RailLayout.TrackZ(t);
                        mb.BoxMM(V3(px - 0.02f, Cfg.ContactWireY, z - 0.02f), V3(px + 0.02f, Cfg.PortalBeamY - 0.15f, z + 0.02f), "Steel");
                    }
                    portals++;
                }
                bool near = Mathf.Max(Mathf.Abs(x0), Mathf.Abs(x1)) <= RailLayout.PlatformX1 + Cfg.TrackChunk * 0.5f;
                Emit(mb, parent, near ? Lit.Lightmap : Lit.Probe, Cfg.TrackLightmapScale);
            }
            Log("tracks 1-3 over x " + F2(x0All) + ".." + F2(x1All) + ": " + chunks + " chunks, " + sleepers + " sleepers, " + portals + " catenary portals");
        }

        // ================================================================== platforms, marks, edge walls, fences

        static void BuildPlatforms(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Platforms").transform;
            var pc = Node(cols, "Platforms").transform;
            float X0 = RailLayout.PlatformX0, X1 = RailLayout.PlatformX1;
            var mb = new MB("Platforms");
            var marks = new MB("PlatformMarks");
            var fence = new MB("PlatformFences");
            foreach (var p in new[] { new { n = "P1", z = RailLayout.P1Z }, new { n = "Island", z = RailLayout.IslandZ } })
            {
                var min = V3(X0, Cfg.FormationY, p.z.x); var max = V3(X1, PTop, p.z.y);
                mb.BoxMM(min, max, "PlatformTop", FYP);
                mb.BoxMM(min, max, "PlatformFace", FXN | FXP | FZN | FZP);
                // coping lip along both long sides (2 cm proud of the face, a shadow line under the edge)
                mb.BoxMM(V3(X0, PTop - 0.18f, p.z.x - 0.02f), V3(X1, PTop, p.z.x), "PlatformTop", FZN | FYN);
                mb.BoxMM(V3(X0, PTop - 0.18f, p.z.y), V3(X1, PTop, p.z.y + 0.02f), "PlatformTop", FZP | FYN);
                ColMM(pc, "Platform_" + p.n, min, max);
                // invisible walls at the platform ends
                ColMM(pc, "End_" + p.n + "_W", V3(X0 - 0.3f, PTop, p.z.x - 0.3f), V3(X0, PTop + 3f, p.z.y + 0.3f));
                ColMM(pc, "End_" + p.n + "_E", V3(X1, PTop, p.z.x - 0.3f), V3(X1 + 0.3f, PTop + 3f, p.z.y + 0.3f));
                // end railings (stainless)
                foreach (float ex in new[] { X0 + 0.05f, X1 - 0.05f })
                {
                    for (float z = p.z.x + 0.1f; z <= p.z.y - 0.05f; z += 1.2f) fence.BoxMM(V3(ex - 0.025f, PTop, z - 0.025f), V3(ex + 0.025f, PTop + 1.1f, z + 0.025f), "Stainless");
                    fence.BoxMM(V3(ex - 0.025f, PTop + 1.05f, p.z.x + 0.05f), V3(ex + 0.025f, PTop + 1.1f, p.z.y - 0.05f), "Stainless");
                    fence.BoxMM(V3(ex - 0.015f, PTop + 0.55f, p.z.x + 0.05f), V3(ex + 0.015f, PTop + 0.58f, p.z.y - 0.05f), "Stainless");
                }
            }
            // P1 back fence (1.2 m posts, rails and chain-link panel) + an invisible wall
            float zb = RailLayout.P1Z.x + 0.04f;
            for (float x = X0; x <= X1 + 1e-3f; x += 2.5f) fence.BoxMM(V3(x - 0.03f, PTop, zb - 0.03f), V3(x + 0.03f, PTop + 1.2f, zb + 0.03f), "FenceGrey");
            fence.BoxMM(V3(X0, PTop + 1.15f, zb - 0.025f), V3(X1, PTop + 1.2f, zb + 0.025f), "FenceGrey");
            fence.BoxMM(V3(X0, PTop + 0.05f, zb - 0.02f), V3(X1, PTop + 0.1f, zb + 0.02f), "FenceGrey");
            fence.QuadN(V3(X0, PTop + 0.1f, zb), V3(X0, PTop + 1.15f, zb), V3(X1, PTop + 1.15f, zb), V3(X1, PTop + 0.1f, zb), Vector3.forward, "FenceMesh");
            fence.QuadN(V3(X0, PTop + 0.1f, zb), V3(X0, PTop + 1.15f, zb), V3(X1, PTop + 1.15f, zb), V3(X1, PTop + 0.1f, zb), Vector3.back, "FenceMesh");
            ColMM(pc, "P1_Back", V3(X0, PTop, RailLayout.P1Z.x - 0.3f), V3(X1, PTop + 3f, RailLayout.P1Z.x + 0.02f));

            // edge marks: white band at the edge, yellow tactile strip with inner line (research §1 "Platforms"), car-stop marks
            int carMarks = 0;
            foreach (var e in Edges)
            {
                float zw = e.z + e.inward * Cfg.WhiteBand;
                float zt0 = e.z + e.inward * Cfg.TactileFrom, zt1 = e.z + e.inward * Cfg.TactileTo;
                marks.QuadN(V3(X0, PTop + 0.003f, e.z), V3(X0, PTop + 0.003f, zw), V3(X1, PTop + 0.003f, zw), V3(X1, PTop + 0.003f, e.z), Vector3.up, "EdgeWhite");
                marks.QuadN(V3(X0, PTop + 0.004f, zt0), V3(X0, PTop + 0.004f, zt1), V3(X1, PTop + 0.004f, zt1), V3(X1, PTop + 0.004f, zt0), Vector3.up, "Tactile");
                for (int i = 0; i < RailLayout.CarsPerTrain; i++)
                    foreach (float dx in RailLayout.DoorX)
                    {
                        float x = RailLayout.CarCenterX(i) + dx;
                        if (x < X0 + 0.5f || x > X1 - 0.5f) continue;
                        if (e.track == 1 && x > RailLayout.StairTopX && x < StairBottomX) continue;          // under the P1 stair enclosure
                        string id = "car_stop_" + (i + 1);
                        var sz = SignSize(id);
                        SignFloor(id, V3(x, PTop + 0.005f, e.z + e.inward * (Cfg.CarStopFrom + sz.y * 0.5f)), V3(0f, 0f, -e.inward));
                        carMarks++;
                    }
            }
            Emit(mb, parent);
            Emit(marks, parent);
            Emit(fence, parent);

            // platform-edge walls (CONTRACT: one BoxCollider per edge, 1.2 m high, PlatformX0..X1, on the platform; the runtime cuts door gaps)
            var pe = Node(s_station, StationNames.PlatformEdges).transform;
            foreach (var e in Edges)
                Col(pe, "Track" + e.track, V3((X0 + X1) * 0.5f, PTop + Cfg.EdgeWallHeight * 0.5f, e.z + e.inward * Cfg.EdgeWallThick * 0.5f),
                    V3(X1 - X0, Cfg.EdgeWallHeight, Cfg.EdgeWallThick), Quaternion.identity);
            Log("platforms P1 z " + F2(RailLayout.P1Z.x) + ".." + F2(RailLayout.P1Z.y) + ", island z " + F2(RailLayout.IslandZ.x) + ".." + F2(RailLayout.IslandZ.y) +
                ", x " + F2(X0) + ".." + F2(X1) + "; " + carMarks + " car-stop marks; PlatformEdges/Track1..3");
        }

        // ================================================================== canopies (with a hole over each platform stair)

        static Vector2 StairZFor(bool p1) { return p1 ? RailLayout.StairP1Z : RailLayout.StairIslandZ; }

        static void BuildCanopies(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Canopies").transform;
            var cc = Node(cols, "Canopies").transform;
            int columns = 0, fixtures = 0;
            foreach (bool p1 in new[] { true, false })
            {
                var pz = p1 ? RailLayout.P1Z : RailLayout.IslandZ;
                float mid = p1 ? P1Mid : IslandMid;
                float cz0 = pz.x - (p1 ? 0.1f : 0.3f), cz1 = pz.y + 0.3f;
                var sz = StairZFor(p1); float sz0 = sz.x - 0.25f, sz1 = sz.y + 0.25f;
                float sx0 = RailLayout.StairTopX, sx1 = StairBottomX;
                var mb = new MB(p1 ? "Canopy_P1" : "Canopy_Island");
                float y0 = CanopyY, y1 = CanopyY + 0.2f;
                System.Action<float, float, float, float> slab = (ax, bx, az, bz) =>
                {
                    if (bx - ax < 0.01f || bz - az < 0.01f) return;
                    mb.BoxMM(V3(ax, y0, az), V3(bx, y1, bz), "SteelWhite", FAll & ~FYN);
                    mb.BoxMM(V3(ax, y0, az), V3(bx, y1, bz), "CanopyUnder", FYN);
                };
                slab(Cfg.CanopyX0, sx0, cz0, cz1);
                slab(sx1, Cfg.CanopyX1, cz0, cz1);
                slab(sx0, sx1, cz0, sz0);
                slab(sx0, sx1, sz1, cz1);
                // fascia along both long edges, centre beam on the column line (broken by the stair)
                mb.BoxMM(V3(Cfg.CanopyX0, y0 - 0.15f, cz0 - 0.06f), V3(Cfg.CanopyX1, y1 + 0.15f, cz0), "SteelWhite");
                mb.BoxMM(V3(Cfg.CanopyX0, y0 - 0.15f, cz1), V3(Cfg.CanopyX1, y1 + 0.15f, cz1 + 0.06f), "SteelWhite");
                mb.BoxMM(V3(Cfg.CanopyX0, y0 - 0.35f, mid - 0.15f), V3(sx0 - 0.3f, y0, mid + 0.15f), "SteelWhite");
                mb.BoxMM(V3(sx1 + 0.3f, y0 - 0.35f, mid - 0.15f), V3(Cfg.CanopyX1, y0, mid + 0.15f), "SteelWhite");
                // columns: blue foot, green band, white shaft (research §1 "Platforms", Commons photo 2017)
                for (float x = Cfg.ColumnX0; x <= Cfg.CanopyX1 + 1e-3f; x += Cfg.ColumnStep)
                {
                    if (InStairZoneX(x, 1.5f)) continue;
                    float h = 0.175f;
                    mb.BoxMM(V3(x - h, PTop, mid - h), V3(x + h, PTop + 1.0f, mid + h), "ColumnBlue", FNoBottom);
                    mb.BoxMM(V3(x - h, PTop + 1.0f, mid - h), V3(x + h, PTop + 1.25f, mid + h), "ColumnGreen", FXN | FXP | FZN | FZP);
                    mb.BoxMM(V3(x - h, PTop + 1.25f, mid - h), V3(x + h, y0 - 0.35f, mid + h), "SteelWhite", FXN | FXP | FZN | FZP);
                    ColMM(cc, (p1 ? "P1" : "Island") + "_Col_" + columns, V3(x - h, PTop, mid - h), V3(x + h, y0, mid + h));
                    columns++;
                }
                // LED fixtures: two rows, every 2.5 m (lights every CanopyLightStep, StationBuilder.Lights.cs)
                float off = (cz1 - cz0) * 0.25f;
                for (float x = Cfg.CanopyX0 + 1.25f; x < Cfg.CanopyX1; x += 2.5f)
                    foreach (float z in new[] { mid - off, mid + off })
                    {
                        if (InStairZoneX(x, 0.8f) && z > sz0 - 0.3f && z < sz1 + 0.3f) continue;
                        mb.BoxMM(V3(x - 0.6f, y0 - 0.06f, z - 0.07f), V3(x + 0.6f, y0, z + 0.07f), "SteelWhite", FXN | FXP | FZN | FZP);
                        mb.BoxMM(V3(x - 0.58f, y0 - 0.065f, z - 0.05f), V3(x + 0.58f, y0 - 0.06f, z + 0.05f), "LedPanel", FYN);
                        fixtures++;
                    }
                Emit(mb, parent);
            }
            // deck columns standing on the platforms (the 2F slab is above both platforms)
            var dc = new MB("DeckColumns");
            foreach (float x in DeckColumnX)
                foreach (float z in new[] { P1Mid, IslandMid })
                {
                    dc.BoxMM(V3(x - 0.3f, PTop, z - 0.3f), V3(x + 0.3f, SlabBottom, z + 0.3f), "DeckUnder", FXN | FXP | FZN | FZP);
                    dc.BoxMM(V3(x - 0.31f, PTop, z - 0.31f), V3(x + 0.31f, PTop + 1.0f, z + 0.31f), "WallBand", FXN | FXP | FZN | FZP);
                    ColMM(cc, "DeckCol_" + F2(x) + "_" + F2(z), V3(x - 0.31f, PTop, z - 0.31f), V3(x + 0.31f, SlabBottom, z + 0.31f));
                }
            Emit(dc, parent);
            Log("canopies x " + F2(Cfg.CanopyX0) + ".." + F2(Cfg.CanopyX1) + " at " + F2(CanopyY) + ": " + columns + " columns, " + fixtures + " LED fixtures, holes over the platform stairs");
        }

        /// <summary>x of the deck's columns on the platforms (clear of canopy columns, benches, boards and the island spawn).</summary>
        static float[] DeckColumnX { get { return new[] { RailLayout.PassageX.x + 1.0f, RailLayout.GateX1 + 1.2f, RailLayout.StairTopX - 2.5f }; } }

        // ================================================================== benches, boards, name boards, track signs

        static void LBox(MB mb, Vector3 pos, Quaternion rot, Vector3 lc, Vector3 size, string mat, int faces = FAll)
        {
            mb.Box(pos + rot * lc, size, rot, mat, faces);
        }

        static void BuildPlatformFurniture(Transform geo, Transform cols)
        {
            var parent = Node(geo, "PlatformFurniture").transform;
            var mb = new MB("PlatformFurniture");

            // ---- benches (CONTRACT Benches/P1_{k}, Island_{k}: Seat at seat height facing the track, Use collider)
            var benches = Node(s_station, StationNames.Benches).transform;
            for (int k = 0; k < RailLayout.BenchX.Length; k++)
            {
                float bx = RailLayout.BenchX[k];
                // P1: against the back fence, facing track 1 (+z)
                var p = V3(bx, PTop, RailLayout.P1Z.x + 0.55f); var r = Quaternion.identity;
                var root = Anchor(benches, "P1_" + k, p, r);
                BenchHalf(mb, p, r, 0f);
                Anchor(root, StationNames.Seat, p + V3(0f, 0.47f, 0.02f), r);
                var use = Anchor(root, StationNames.Use, p + V3(0f, 0.45f, -0.05f), r).gameObject.AddComponent<BoxCollider>();
                use.size = V3(1.8f, 0.9f, 0.6f); s_colliders++;
                // island: back-to-back pair on the centre line, Seat faces track 3 (+z), Seat2 faces track 2 (-z)
                p = V3(bx, PTop, IslandMid);
                root = Anchor(benches, "Island_" + k, p, r);
                BenchHalf(mb, p, r, 0.3f);
                BenchHalf(mb, p, Yaw(180f), 0.3f);
                Anchor(root, StationNames.Seat, p + V3(0f, 0.47f, 0.32f), r);
                Anchor(root, StationNames.Seat2, p + V3(0f, 0.47f, -0.32f), Yaw(180f));
                use = Anchor(root, StationNames.Use, p + V3(0f, 0.45f, 0f), r).gameObject.AddComponent<BoxCollider>();
                use.size = V3(1.8f, 0.9f, 1.2f); s_colliders++;
            }

            // ---- hanging departure boards (CONTRACT Boards/P1_{k}, Island_{k}; Screen faces its track's half of the platform)
            var boards = Node(s_station, StationNames.Boards).transform;
            float by = CanopyY - 0.35f - 0.1f - 0.35f;                         // under the centre beam: top 10 cm below it
            for (int k = 0; k < RailLayout.PlatformBoardX.Length; k++)
            {
                float bx = RailLayout.PlatformBoardX[k];
                // P1: Screen normal +z (towards track 1): transform.forward = -z
                var rp = Quaternion.LookRotation(Vector3.back);
                var pp = V3(bx, by, P1Mid);
                var b = Anchor(boards, "P1_" + k, pp, rp);
                BoardHousing(mb, pp, rp, 0.2f, CanopyY - 0.35f);
                ScreenQuad(b, StationNames.Screen, pp + rp * V3(0f, 0f, -0.004f), rp, 1.6f, 0.48f, "Board_P1_" + k);
                // island: Screen normal -z (track 2 side), Screen3 normal +z (track 3 side)
                var ri = Quaternion.LookRotation(Vector3.forward);
                var pi = V3(bx, by, IslandMid - 0.1f);
                b = Anchor(boards, "Island_" + k, pi, ri);
                BoardHousing(mb, pi, ri, 0.2f, CanopyY - 0.35f);
                ScreenQuad(b, StationNames.Screen, pi + ri * V3(0f, 0f, -0.004f), ri, 1.6f, 0.48f, "Board_Island_" + k);
                ScreenQuad(b, StationNames.Screen3, pi + ri * V3(0f, 0f, 0.204f), Quaternion.LookRotation(Vector3.back), 1.6f, 0.48f, "Board_Island_" + k + "_T3");
            }

            // ---- station-name boards (駅名標, sign id name_iwatsuki): P1 at the back facing track 1, island double-sided on the centre line
            var nameXs = new[] { -42.5f, -22.5f, 5.0f, 47.5f };
            var nsz = Vector2.Max(SignSize("name_iwatsuki"), SignSize("name_iwatsuki_r"));
            foreach (float x in nameXs)
            {
                NameBoard(mb, cols, V3(x, PTop, RailLayout.P1Z.x + 0.35f), nsz, false);
                NameBoard(mb, cols, V3(x, PTop, IslandMid), nsz, true);
            }

            // ---- track signs hanging from the canopies (pairs facing both ways along the platform)
            float sy = CanopyY - 0.75f;
            foreach (float x in new[] { StairBottomX + 3f, -30f })
            {
                HangingPair(mb, "track_1", "track_1", V3(x, sy, P1Mid), Vector3.right, CanopyY - 0.35f);
                HangingPair(mb, "track_2", "track_2", V3(x, sy, IslandMid - 2.2f), Vector3.right, CanopyY);
                HangingPair(mb, "track_3", "track_3", V3(x, sy, IslandMid + 2.2f), Vector3.right, CanopyY);
            }
            // "exit / to the concourse" signs pointing towards the stair foot (west part: readers walk +x; east part: readers walk -x)
            if (HasSign("platform_exit"))
                foreach (float pz in new[] { P1Mid, IslandMid })
                {
                    HangingSign(mb, "platform_exit", V3(-12.5f, sy, pz), Vector3.left, CanopyY - 0.35f);
                    HangingSign(mb, "platform_exit", V3(StairBottomX + 13.5f, sy, pz), Vector3.right, CanopyY - 0.35f);
                }
            Emit(mb, parent);
            Log("platform furniture: " + RailLayout.BenchX.Length * 2 + " benches, " + RailLayout.PlatformBoardX.Length * 2 + " platform boards, " + nameXs.Length * 2 + " name boards, track signs");
        }

        /// <summary>One bench seat facing local +z, its seat centre `off` m in front of the root along local z.</summary>
        static void BenchHalf(MB mb, Vector3 p, Quaternion r, float off)
        {
            LBox(mb, p, r, V3(0f, 0.445f, off), V3(1.8f, 0.05f, 0.42f), "BenchSeat");
            LBox(mb, p, r, V3(0f, 0.72f, off - 0.2f), V3(1.8f, 0.42f, 0.04f), "BenchSeat");
            foreach (float lx in new[] { -0.75f, 0.75f })
            {
                LBox(mb, p, r, V3(lx, 0.21f, off), V3(0.05f, 0.42f, 0.36f), "Stainless", FAll & ~FYN);
                LBox(mb, p, r, V3(lx, 0.68f, off - 0.23f), V3(0.04f, 0.5f, 0.04f), "Stainless");
            }
        }

        /// <summary>Dark board box behind a Screen: local z 0..depth (forward = into the board), rods up to `ceilingY`.</summary>
        static void BoardHousing(MB mb, Vector3 p, Quaternion r, float depth, float ceilingY)
        {
            LBox(mb, p, r, V3(0f, 0f, depth * 0.5f), V3(1.9f, 0.7f, depth), "BoardBox");
            foreach (float lx in new[] { -0.7f, 0.7f })
            {
                var a = p + r * V3(lx, 0.35f, depth * 0.5f);
                if (ceilingY > a.y + 0.01f) mb.BoxMM(a - V3(0.015f, 0f, 0.015f), V3(a.x + 0.015f, ceilingY, a.z + 0.015f), "Steel");
            }
        }

        /// <summary>Runtime-driven quad: built-in Quad mesh, its own material asset, no static flags (CONTRACT "own material instance").</summary>
        static Transform ScreenQuad(Transform parent, string name, Vector3 pos, Quaternion rot, float w, float h, string matName)
        {
            return ScreenQuad(parent, name, pos, rot, w, h, matName, new Color(0.02f, 0.02f, 0.025f), new Color(0.01f, 0.01f, 0.012f));
        }
        static Transform ScreenQuad(Transform parent, string name, Vector3 pos, Quaternion rot, float w, float h, string matName, Color albedo, Color emission)
        {
            var t = Anchor(parent, name, pos, rot);
            t.localScale = V3(w, h, 1f);
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            var r = t.gameObject.AddComponent<MeshRenderer>();
            r.sharedMaterial = InstanceMaterial(matName, albedo, emission);
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveGI = ReceiveGI.LightProbes;
            UnityEditor.GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
            s_renderers++;
            return t;
        }

        /// <summary>Standing 駅名標 on two posts; sign centre 1.75 m above the floor. Double = quads on both faces (island).</summary>
        static void NameBoard(MB mb, Transform cols, Vector3 basePos, Vector2 sz, bool dbl)
        {
            float cy = basePos.y + 1.75f, half = sz.x * 0.5f + 0.06f;
            foreach (float s in new[] { -1f, 1f })
            {
                float px = basePos.x + s * half;
                mb.BoxMM(V3(px - 0.04f, basePos.y, basePos.z - 0.04f), V3(px + 0.04f, cy + sz.y * 0.5f + 0.06f, basePos.z + 0.04f), "Steel");
            }
            mb.BoxMM(V3(basePos.x - half + 0.04f, cy - sz.y * 0.5f - 0.05f, basePos.z - 0.03f), V3(basePos.x + half - 0.04f, cy + sz.y * 0.5f + 0.05f, basePos.z + 0.03f), "SignPlate");
            // signs.json: "_r" = Omiya-side neighbour on the right. Omiya is -x: a reader of a +z-facing board looks -z and has -x on the right
            SignWall(SignOr("name_iwatsuki_r", "name_iwatsuki"), V3(basePos.x, cy, basePos.z + 0.032f), Vector3.forward);
            if (dbl) SignWall("name_iwatsuki", V3(basePos.x, cy, basePos.z - 0.032f), Vector3.back);
            ColMM(cols, "NameBoard_" + F2(basePos.x) + "_" + F2(basePos.z), V3(basePos.x - half - 0.05f, basePos.y, basePos.z - 0.06f), V3(basePos.x + half + 0.05f, cy + sz.y * 0.5f, basePos.z + 0.06f));
        }

        /// <summary>Two signs back to back (normal +n with idA, -n with idB), a plate between them and rods up to `ceilingY`.</summary>
        static void HangingPair(MB mb, string idA, string idB, Vector3 c, Vector3 n, float ceilingY)
        {
            var sa = SignSize(idA); var sb = SignSize(idB);
            float w = Mathf.Max(sa.x, sb.x) + 0.06f, h = Mathf.Max(sa.y, sb.y) + 0.06f;
            var rot = Quaternion.LookRotation(n);
            mb.Box(c, V3(w, h, 0.05f), rot, "SignPlate");
            SignWall(idA, c + n * 0.027f, n);
            SignWall(idB, c - n * 0.027f, -n);
            var right = Vector3.Cross(Vector3.up, n).normalized;
            foreach (float s in new[] { -0.35f, 0.35f })
            {
                var a = c + right * (w * s) + Vector3.up * (h * 0.5f);
                if (ceilingY > a.y + 0.01f) mb.BoxMM(a - V3(0.012f, 0f, 0.012f), V3(a.x + 0.012f, ceilingY, a.z + 0.012f), "Steel");
            }
        }

        /// <summary>One hanging sign (single face) with plate and rods.</summary>
        static void HangingSign(MB mb, string id, Vector3 c, Vector3 n, float ceilingY)
        {
            var s = SignSize(id);
            var rot = Quaternion.LookRotation(n);
            mb.Box(c - n * 0.025f, V3(s.x + 0.06f, s.y + 0.06f, 0.05f), rot, "SignPlate");
            SignWall(id, c + n * 0.002f, n);
            var right = Vector3.Cross(Vector3.up, n).normalized;
            foreach (float k in new[] { -0.35f, 0.35f })
            {
                var a = c - n * 0.025f + right * (s.x * k) + Vector3.up * (s.y * 0.5f + 0.03f);
                if (ceilingY > a.y + 0.01f) mb.BoxMM(a - V3(0.012f, 0f, 0.012f), V3(a.x + 0.012f, ceilingY, a.z + 0.012f), "Steel");
            }
        }
    }
}
