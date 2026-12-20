// StationBuilder.Higashi.Platform.cs  -  Higashi-Iwatsuki (TD-07): tracks 1-2 over LineX0..LineX1 (ballast, concrete sleepers, rails,
// catenary portals), the island platform (white edge band, yellow tactile strip, car-stop marks for a centred 6-car train), the invisible
// platform-edge walls (CONTRACT "PlatformEdges"), the canopy on white columns with a blue foot and a light-blue band (holes where the
// escalator group, the elevator and stairs B rise through it), deck columns on the island, benches, the island departure boards, station
// name boards (name_higashi) and track signs (h_track_1 / h_track_2). Research higashi_iwatsuki.md §1 (one island, track 1 south to Omiya,
// track 2 north to Kasukabe / Kashiwa), §3 (canopy, column colours, boards hanging by the stairs, no platform doors).
using System.Collections.Generic;
using UnityEngine;
using HL = Game.RailLayout.Higashi;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== tracks

        static void HBuildTracks(Transform geo)
        {
            var parent = Node(geo, "Track").transform;
            float x0All = RailLayout.LineX0, x1All = RailLayout.LineX1, zS = -HL.FenceZ, zN = HL.FenceZ;
            int chunks = Mathf.CeilToInt((x1All - x0All) / Cfg.TrackChunk - 1e-4f);
            float railOff = Cfg.Gauge * 0.5f + 0.0325f;
            var ballast = new List<Vector2> { new Vector2(-1.95f, Cfg.FormationY), new Vector2(-1.40f, -0.22f), new Vector2(1.40f, -0.22f), new Vector2(1.95f, Cfg.FormationY) };
            int sleepers = 0, portals = 0;
            for (int c = 0; c < chunks; c++)
            {
                float x0 = x0All + c * Cfg.TrackChunk, x1 = Mathf.Min(x0 + Cfg.TrackChunk, x1All);
                var mb = new MB("Hi_Track_" + c.ToString("00"));
                // formation between the line fences, retaining faces up to the outside ground
                mb.BoxMM(V3(x0, Cfg.FormationY - 0.1f, zS), V3(x1, Cfg.FormationY, zN), "Formation", FYP);
                mb.BoxMM(V3(x0, Cfg.FormationY, zS - 0.3f), V3(x1, Cfg.GroundY, zS), "PlatformFace", FZP | FYP);
                mb.BoxMM(V3(x0, Cfg.FormationY, zN), V3(x1, Cfg.GroundY, zN + 0.3f), "PlatformFace", FZN | FYP);
                for (int t = 1; t <= 2; t++)
                {
                    float z = HL.TrackZ(t);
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
                        mb.BoxMM(V3(x0, -0.153f, zc - 0.065f), V3(x1, -0.123f, zc + 0.065f), "Rail", FYP | FZN | FZP);
                        mb.BoxMM(V3(x0, -0.123f, zc - 0.008f), V3(x1, -0.040f, zc + 0.008f), "Rail", FZN | FZP);
                        mb.BoxMM(V3(x0, -0.040f, zc - 0.0325f), V3(x1, 0f, zc + 0.0325f), "Rail", FZN | FZP);
                        mb.BoxMM(V3(x0, -0.040f, zc - 0.0325f), V3(x1, 0f, zc + 0.0325f), "RailHead", FYP);
                    }
                    mb.BoxMM(V3(x0, Cfg.ContactWireY - 0.008f, z - 0.008f), V3(x1, Cfg.ContactWireY + 0.008f, z + 0.008f), "Wire", FAll & ~(FXN | FXP));
                    mb.BoxMM(V3(x0, Cfg.MessengerY - 0.01f, z - 0.01f), V3(x1, Cfg.MessengerY + 0.01f, z + 0.01f), "Wire", FAll & ~(FXN | FXP));
                }
                // catenary portals every CatenaryPitch, left out under the bridge building and over the level-crossing road
                float zA = zS + 1.0f, zB = zN - 1.0f;
                for (float px = x0All; px < x1 - 1e-3f; px += Cfg.CatenaryPitch)
                {
                    if (px < x0 - 1e-3f) continue;
                    if (px > HL.EscStairBottomX - 3f && px < HL.EastWingX.y + 3f) continue;
                    if (px > HL.LevelCrossingX0 - 2f && px < HL.LevelCrossingX1 + 2f) continue;
                    foreach (float pz in new[] { zA, zB })
                        mb.BoxMM(V3(px - 0.15f, Cfg.FormationY, pz - 0.15f), V3(px + 0.15f, Cfg.PortalBeamY + 0.3f, pz + 0.15f), "Steel");
                    mb.BoxMM(V3(px - 0.12f, Cfg.PortalBeamY - 0.15f, zA), V3(px + 0.12f, Cfg.PortalBeamY + 0.15f, zB), "Steel");
                    for (int t = 1; t <= 2; t++)
                    {
                        float z = HL.TrackZ(t);
                        mb.BoxMM(V3(px - 0.02f, Cfg.ContactWireY, z - 0.02f), V3(px + 0.02f, Cfg.PortalBeamY - 0.15f, z + 0.02f), "Steel");
                    }
                    portals++;
                }
                bool near = Mathf.Max(Mathf.Abs(x0), Mathf.Abs(x1)) <= HL.PlatformX1 + Cfg.TrackChunk * 0.5f;
                Emit(mb, parent, near ? Lit.Lightmap : Lit.Probe, Cfg.TrackLightmapScale);
            }
            Log("tracks 1-2 (z " + F2(HL.Track1Z) + " / " + F2(HL.Track2Z) + ") over x " + F2(x0All) + ".." + F2(x1All) + ": " + chunks + " chunks, " + sleepers + " sleepers, " +
                portals + " catenary portals");
        }

        // ================================================================== the island platform, marks, edge walls

        static void HBuildPlatform(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Platforms").transform;
            var pc = Node(cols, "Platforms").transform;
            float X0 = HL.PlatformX0, X1 = HL.PlatformX1; var iz = HL.IslandZ;
            var mb = new MB("Hi_Platforms");
            var marks = new MB("Hi_PlatformMarks");
            var fence = new MB("Hi_PlatformFences");
            var min = V3(X0, Cfg.FormationY, iz.x); var max = V3(X1, PTop, iz.y);
            mb.BoxMM(min, max, "PlatformTop", FYP);
            mb.BoxMM(min, max, "PlatformFace", FXN | FXP | FZN | FZP);
            mb.BoxMM(V3(X0, PTop - 0.18f, iz.x - 0.02f), V3(X1, PTop, iz.x), "PlatformTop", FZN | FYN);       // coping lips
            mb.BoxMM(V3(X0, PTop - 0.18f, iz.y), V3(X1, PTop, iz.y + 0.02f), "PlatformTop", FZP | FYN);
            ColMM(pc, "Platform_Island", min, max);
            ColMM(pc, "End_Island_W", V3(X0 - 0.3f, PTop, iz.x - 0.3f), V3(X0, PTop + 3f, iz.y + 0.3f));
            ColMM(pc, "End_Island_E", V3(X1, PTop, iz.x - 0.3f), V3(X1 + 0.3f, PTop + 3f, iz.y + 0.3f));
            foreach (float ex in new[] { X0 + 0.05f, X1 - 0.05f })
            {
                for (float z = iz.x + 0.1f; z <= iz.y - 0.05f; z += 1.2f) fence.BoxMM(V3(ex - 0.025f, PTop, z - 0.025f), V3(ex + 0.025f, PTop + 1.1f, z + 0.025f), "Stainless");
                fence.BoxMM(V3(ex - 0.025f, PTop + 1.05f, iz.x + 0.05f), V3(ex + 0.025f, PTop + 1.1f, iz.y - 0.05f), "Stainless");
                fence.BoxMM(V3(ex - 0.015f, PTop + 0.55f, iz.x + 0.05f), V3(ex + 0.015f, PTop + 0.58f, iz.y - 0.05f), "Stainless");
            }
            // ramps down at the platform ends are not built (staff only); the end railings close them

            // edge marks: white band, yellow tactile strip (research §3: "a yellow tactile strip along the edge"), car-stop marks
            int carMarks = 0;
            foreach (var e in HEdges)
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
                        string id = "car_stop_" + (i + 1);
                        var sz = SignSize(id);
                        float z = e.z + e.inward * (Cfg.CarStopFrom + sz.y * 0.5f);
                        if (HInStairFoot(x, z, 0.3f)) continue;
                        SignFloor(id, V3(x, PTop + 0.005f, z), V3(0f, 0f, -e.inward));
                        carMarks++;
                    }
            }
            Emit(mb, parent);
            Emit(marks, parent);
            Emit(fence, parent);

            // platform-edge walls (CONTRACT: one BoxCollider per edge, 1.2 m high, PlatformX0..X1, on the platform side; the runtime cuts door gaps)
            var pe = Node(s_station, StationNames.PlatformEdges).transform;
            foreach (var e in HEdges)
                Col(pe, "Track" + e.track, V3((X0 + X1) * 0.5f, PTop + Cfg.EdgeWallHeight * 0.5f, e.z + e.inward * Cfg.EdgeWallThick * 0.5f),
                    V3(X1 - X0, Cfg.EdgeWallHeight, Cfg.EdgeWallThick), Quaternion.identity);
            Log("island z " + F2(iz.x) + ".." + F2(iz.y) + ", x " + F2(X0) + ".." + F2(X1) + "; " + carMarks + " car-stop marks; PlatformEdges/Track1 (z " + F2(iz.x) + "), Track2 (z " + F2(iz.y) + ")");
        }

        // ================================================================== canopy

        /// <summary>Canopy column x positions on the island centre line (every ColumnStep, clear of the stairs, benches and name boards).</summary>
        static List<float> HColumnX()
        {
            var l = new List<float>();
            for (float x = HL.CanopyX0 + 5f; x <= HL.CanopyX1 - 2f + 1e-3f; x += HCfg.ColumnStep)
            {
                if (HInStairX(x, 1.5f)) continue;
                bool bad = false;
                foreach (float b in HL.BenchX) if (Mathf.Abs(b - x) < 1.4f) bad = true;
                foreach (float b in HNameBoardX) if (Mathf.Abs(b - x) < 1.6f) bad = true;
                foreach (float b in HDeckColumnX) if (Mathf.Abs(b - x) < 2.0f) bad = true;
                if (!bad) l.Add(x);
            }
            return l;
        }
        /// <summary>Deck columns on the island centre line (the 2F slab spans the island at x -2 .. 32).</summary>
        static float[] HDeckColumnX { get { return new[] { HL.PaidX.x + 2f, (HL.ElevatorX.y + HL.StairBTopX) * 0.5f, HL.PassageX.x + 2.7f, HL.PassageX.y - 2f }; } }
        /// <summary>Deck columns under the east wing on the island (south half; the wing spans z -10.6 .. -1).</summary>
        static float[] HWingColumnX { get { return new[] { 38f, 48f, 57f }; } }
        const float HWingColumnZ = -1.9f;
        static float[] HNameBoardX { get { return new[] { -50f, -21f, 33f, 62f }; } }

        static void HBuildCanopy(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Canopies").transform;
            var cc = Node(cols, "Canopies").transform;
            float mid = HIslandMid, cz0 = HL.IslandZ.x - 0.3f, cz1 = HL.IslandZ.y + 0.3f, X0 = HL.CanopyX0, X1 = HL.CanopyX1;
            float y0 = CanopyY, y1 = CanopyY + 0.2f;
            var mb = new MB("Hi_Canopy");
            System.Action<float, float, float, float> slab = (ax, bx, az, bz) =>
            {
                if (bx - ax < 0.01f || bz - az < 0.01f) return;
                mb.BoxMM(V3(ax, y0, az), V3(bx, y1, bz), "SteelWhite", FAll & ~FYN);
                mb.BoxMM(V3(ax, y0, az), V3(bx, y1, bz), "CanopyUnder", FYN);
            };
            // slab with a hole over every stair footprint (they are ordered along x and do not overlap)
            var holes = new List<HRect>();
            foreach (var r in HStairFoot) holes.Add(new HRect(r.x0 - 0.25f, r.x1 + 0.25f, r.z0 - 0.25f, r.z1 + 0.25f));
            holes.Sort((a, b) => a.x0.CompareTo(b.x0));
            float xa = X0;
            foreach (var h in holes)
            {
                slab(xa, h.x0, cz0, cz1);
                slab(h.x0, h.x1, cz0, h.z0);
                slab(h.x0, h.x1, h.z1, cz1);
                xa = h.x1;
            }
            slab(xa, X1, cz0, cz1);
            // fascia along both long edges; the centre beam on the column line, broken at the holes
            mb.BoxMM(V3(X0, y0 - 0.15f, cz0 - 0.06f), V3(X1, y1 + 0.15f, cz0), "SteelWhite");
            mb.BoxMM(V3(X0, y0 - 0.15f, cz1), V3(X1, y1 + 0.15f, cz1 + 0.06f), "SteelWhite");
            xa = X0;
            foreach (var h in holes) { if (h.x0 - 0.3f > xa) mb.BoxMM(V3(xa, y0 - 0.35f, mid - 0.15f), V3(h.x0 - 0.3f, y0, mid + 0.15f), "SteelWhite"); xa = h.x1 + 0.3f; }
            mb.BoxMM(V3(xa, y0 - 0.35f, mid - 0.15f), V3(X1, y0, mid + 0.15f), "SteelWhite");
            // cross beams every 5 m (exposed steel, research §3 photo 2008)
            for (float x = X0 + 2.5f; x < X1; x += 5f)
            {
                if (HInStairX(x, 0.4f)) continue;
                mb.BoxMM(V3(x - 0.08f, y0 - 0.25f, cz0), V3(x + 0.08f, y0, cz1), "SteelWhite", FAll & ~FYP);
            }
            // columns: blue foot, light-blue band, white shaft (research §3)
            int columns = 0;
            foreach (float x in HColumnX())
            {
                float h = 0.175f;
                mb.BoxMM(V3(x - h, PTop, mid - h), V3(x + h, PTop + 1.0f, mid + h), "ColumnBlue", FNoBottom);
                mb.BoxMM(V3(x - h, PTop + 1.0f, mid - h), V3(x + h, PTop + 1.2f, mid + h), "Hi_ColumnLightBlue", FXN | FXP | FZN | FZP);
                mb.BoxMM(V3(x - h, PTop + 1.2f, mid - h), V3(x + h, y0 - 0.35f, mid + h), "SteelWhite", FXN | FXP | FZN | FZP);
                ColMM(cc, "Island_Col_" + columns, V3(x - h, PTop, mid - h), V3(x + h, y0, mid + h));
                columns++;
            }
            // LED fixtures: two rows every 2.5 m (lights: StationBuilder.Higashi.Lights.cs)
            int fixtures = 0;
            float off = (cz1 - cz0) * 0.25f;
            for (float x = X0 + 1.25f; x < X1; x += 2.5f)
                foreach (float z in new[] { mid - off, mid + off })
                {
                    if (HInStairFoot(x, z, 0.8f)) continue;
                    mb.BoxMM(V3(x - 0.6f, y0 - 0.06f, z - 0.07f), V3(x + 0.6f, y0, z + 0.07f), "SteelWhite", FXN | FXP | FZN | FZP);
                    mb.BoxMM(V3(x - 0.58f, y0 - 0.065f, z - 0.05f), V3(x + 0.58f, y0 - 0.06f, z + 0.05f), "LedPanel", FYN);
                    fixtures++;
                }
            Emit(mb, parent);

            // deck columns standing on the island (2F slab above): centre line under the main block, south half under the east wing
            var dc = new MB("Hi_DeckColumns");
            var dcs = new List<Vector2>();
            foreach (float x in HDeckColumnX) dcs.Add(new Vector2(x, mid));
            foreach (float x in HWingColumnX) dcs.Add(new Vector2(x, HWingColumnZ));
            foreach (var p in dcs)
            {
                dc.BoxMM(V3(p.x - 0.3f, PTop, p.y - 0.3f), V3(p.x + 0.3f, SlabBottom, p.y + 0.3f), "SteelWhite", FXN | FXP | FZN | FZP);
                dc.BoxMM(V3(p.x - 0.31f, PTop, p.y - 0.31f), V3(p.x + 0.31f, PTop + 1.0f, p.y + 0.31f), "ColumnBlue", FXN | FXP | FZN | FZP);
                dc.BoxMM(V3(p.x - 0.31f, PTop + 1.0f, p.y - 0.31f), V3(p.x + 0.31f, PTop + 1.2f, p.y + 0.31f), "Hi_ColumnLightBlue", FXN | FXP | FZN | FZP);
                ColMM(cc, "DeckCol_" + F2(p.x) + "_" + F2(p.y), V3(p.x - 0.31f, PTop, p.y - 0.31f), V3(p.x + 0.31f, SlabBottom, p.y + 0.31f));
            }
            Emit(dc, parent);
            Log("canopy x " + F2(X0) + ".." + F2(X1) + " at " + F2(CanopyY) + ": " + columns + " columns, " + fixtures + " LED fixtures, " + holes.Count + " holes; " + dcs.Count + " deck columns");
        }

        // ================================================================== benches, boards, name boards, track signs

        static void HBuildPlatformFurniture(Transform geo, Transform cols)
        {
            var parent = Node(geo, "PlatformFurniture").transform;
            var mb = new MB("Hi_PlatformFurniture");
            float mid = HIslandMid;

            // ---- benches: back-to-back pairs on the centre line (research §3: rows of blue plastic seats); Seat faces track 2 (+z), Seat2 track 1
            var benches = Node(s_station, StationNames.Benches).transform;
            for (int k = 0; k < HL.BenchX.Length; k++)
            {
                var p = V3(HL.BenchX[k], PTop, mid); var r = Quaternion.identity;
                var root = Anchor(benches, "Island_" + k, p, r);
                BenchHalf(mb, p, r, 0.3f);
                BenchHalf(mb, p, Yaw(180f), 0.3f);
                Anchor(root, StationNames.Seat, p + V3(0f, 0.47f, 0.32f), r);
                Anchor(root, StationNames.Seat2, p + V3(0f, 0.47f, -0.32f), Yaw(180f));
                var use = Anchor(root, StationNames.Use, p + V3(0f, 0.45f, 0f), r).gameObject.AddComponent<BoxCollider>();
                use.size = V3(1.8f, 0.9f, 1.2f); s_colliders++;
            }

            // ---- departure boards hanging by the stairs (research §3: "an LED departure board for each track hanging above [the stairs]").
            // Screen = track-1 board over the track-1 walkway, facing track 1 (-z); Screen2 = track-2 board, facing track 2 (+z): RailWiring
            // gives each screen the track its visible side faces (FacingTrack needs |normal.z| >= 0.3).
            var boards = HBoardsRoot();
            float by = CanopyY - 0.15f - 0.35f;
            for (int k = 0; k < HL.PlatformBoardX.Length; k++)
            {
                float bx = HL.PlatformBoardX[k];
                float z0 = mid - 0.1f, z1 = mid + 0.1f;
                foreach (var r in HStairFoot) if (bx > r.x0 && bx < r.x1) { z0 = r.z0; z1 = r.z1; }
                var root = Anchor(boards, "Island_" + k, V3(bx, by, mid), Quaternion.identity);
                var r1 = Quaternion.LookRotation(Vector3.forward);                // visible side -z (track 1)
                var p1 = V3(bx, by, z0 - 0.45f);
                BoardHousing(mb, p1, r1, 0.2f, CanopyY);
                ScreenQuad(root, StationNames.Screen, p1 + r1 * V3(0f, 0f, -0.004f), r1, 1.6f, 0.48f, "Hi_Board_Island_" + k + "_T1");
                var r2 = Quaternion.LookRotation(Vector3.back);                   // visible side +z (track 2)
                var p2 = V3(bx, by, z1 + 0.45f);
                BoardHousing(mb, p2, r2, 0.2f, CanopyY);
                ScreenQuad(root, StationNames.Higashi.Screen2, p2 + r2 * V3(0f, 0f, -0.004f), r2, 1.6f, 0.48f, "Hi_Board_Island_" + k + "_T2");
            }

            // ---- station-name boards (駅名標 name_higashi), double-sided on the centre line (research §3)
            var nsz = Vector2.Max(SignSize("name_higashi"), SignSize("name_higashi_r"));
            foreach (float x in HNameBoardX) HNameBoard(mb, cols, V3(x, PTop, mid), nsz);

            // ---- track signs hanging from the canopy, pairs facing both ways along the platform
            float sy = CanopyY - 0.75f;
            foreach (float x in new[] { -34f, 44f })
            {
                HangingPair(mb, "h_track_1", "h_track_1", V3(x, sy, mid - 2.2f), Vector3.right, CanopyY);
                HangingPair(mb, "h_track_2", "h_track_2", V3(x, sy, mid + 2.2f), Vector3.right, CanopyY);
            }
            // "exit / gates" signs towards the stair feet (west part: readers walk +x to the escalator foot; east part: -x to stairs B)
            if (HasSign("platform_exit"))
            {
                HangingSign(mb, "platform_exit", V3(HL.EscStairBottomX - 7f, sy, mid), Vector3.left, CanopyY - 0.35f);
                HangingSign(mb, "platform_exit", V3(HL.StairBBottomX + 15f, sy, mid), Vector3.right, CanopyY - 0.35f);
            }
            // emergency-stop button posts (red / white, research §3), unlit props
            foreach (var ep in new[] { V3(-46f, PTop, mid + 0.9f), V3(-24f, PTop, mid + 1.5f), V3(50f, PTop, mid - 0.9f) })
            {
                mb.BoxMM(ep - V3(0.08f, 0f, 0.08f), ep + V3(0.08f, 1.3f, 0.08f), "WallInner");
                mb.BoxMM(ep + V3(-0.1f, 1.3f, -0.1f), ep + V3(0.1f, 1.55f, 0.1f), "BellRed");
                ColMM(cols, "EStop_" + F2(ep.x), ep - V3(0.1f, 0f, 0.1f), ep + V3(0.1f, 1.55f, 0.1f));
            }
            Emit(mb, parent);
            Log("platform furniture: " + HL.BenchX.Length + " bench pairs, " + HL.PlatformBoardX.Length + " island boards (Screen = track 1, Screen2 = track 2), " +
                HNameBoardX.Length + " name boards, track signs");
        }

        static Transform HBoardsRoot()
        {
            var b = s_station.Find(StationNames.Boards);
            return b != null ? b : Node(s_station, StationNames.Boards).transform;
        }

        /// <summary>Standing double-sided 駅名標 (name_higashi) on two posts; sign centre 1.75 m above the floor.</summary>
        static void HNameBoard(MB mb, Transform cols, Vector3 basePos, Vector2 sz)
        {
            float cy = basePos.y + 1.75f, half = sz.x * 0.5f + 0.06f;
            foreach (float s in new[] { -1f, 1f })
            {
                float px = basePos.x + s * half;
                mb.BoxMM(V3(px - 0.04f, basePos.y, basePos.z - 0.04f), V3(px + 0.04f, cy + sz.y * 0.5f + 0.06f, basePos.z + 0.04f), "Steel");
            }
            mb.BoxMM(V3(basePos.x - half + 0.04f, cy - sz.y * 0.5f - 0.05f, basePos.z - 0.03f), V3(basePos.x + half - 0.04f, cy + sz.y * 0.5f + 0.05f, basePos.z + 0.03f), "SignPlate");
            // signs.json: "_r" = Omiya-side neighbour on the right. Omiya is -x: a reader of the +z face looks -z and has -x on the right
            SignWall(SignOr("name_higashi_r", "name_higashi"), V3(basePos.x, cy, basePos.z + 0.032f), Vector3.forward);
            SignWall("name_higashi", V3(basePos.x, cy, basePos.z - 0.032f), Vector3.back);
            ColMM(cols, "NameBoard_" + F2(basePos.x), V3(basePos.x - half - 0.05f, basePos.y, basePos.z - 0.06f), V3(basePos.x + half + 0.05f, cy + sz.y * 0.5f, basePos.z + 0.06f));
        }
    }
}
