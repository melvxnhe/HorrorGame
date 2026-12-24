// StationBuilder.Higashi.cs  -  builds everything static of the Higashi-Iwatsuki station scene (東岩槻駅, TD-07) from code, reusing the
// Iwatsuki builder's kit (MB batches, Emit, the material table, signs, Wall / Windows / Roof / StairSet / BoardHousing / ScreenQuad /
// MachineBody / HangingSign / Shelter ...): tracks 1-2 over LineX0..LineX1, the island platform with its canopy, the escalator with the
// stairs beside it, the elevator and stairs B, the 2F bridge building (paid concourse WEST of the gate line, the free passage from the North
// exit across track 2 and the island, the east wing over track 1, the south deck), the North and South exit stairs and plazas, line fences,
// the level crossing and the footbridge as scenery, low town silhouettes and apartment blocks, lights for the bake, light / reflection probes.
// Contract: Design/Train/CONTRACT.md "Helper 1" (the Iwatsuki anchor set, adapted: no P1, no TownEdge / WestEdge; StationNames.Higashi).
// Coordinates: Game.RailLayout.Higashi only (never copied). Research: /mnt/project-files/travel/train/research_notes/higashi_iwatsuki.md
// (§1 platforms and tracks, §2 building, gates and exits, §3 stairs / canopy / no platform doors, §4 surroundings, "Proposed game layout").
// Engine rules as StationBuilder.cs: CLAUDE.md hard rule 1 (Built-in RP, Gamma, Forward, Standard shader, no fog), lighting rules (baked
// area lights 0.2, station fixtures cool white = IwWorldConfig.CoolLamp, at most 4 overlapping Mixed). No Tobu logo, no business names
// (W§5a: the police box, shops, bank and café have no names), no story text.
//
// Asset names: every batch here is named "Hi_..." (mesh asset Station_Hi_<name>.asset) and the sign batches are emitted as "Hi_Sign_<id>",
// so building Higashi never overwrites an Iwatsuki mesh. Shared material keys stay shared (same specs, same assets); runtime-driven quads
// get their own instances named Hi_... (Materials/Station/Instances/).
// Conventions for the runtime: as StationBuilder.cs (Screen / Display / Lamp quads are seen from the side their forward points away from;
// machine, seat and spawn anchors face the way the player faces). Gate direction is mirrored: see StationNames.Higashi.
using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using HL = Game.RailLayout.Higashi;

namespace Game.EditorTools
{
    public static partial class StationNames
    {
        /// <summary>Higashi-Iwatsuki (StationBuilder.BuildHigashi). These shared paths apply unchanged: Gates/Lane{i} with FlapIn, FlapOut,
        /// PaddleL, PaddleR, ReaderIn, ReaderOut, DisplayIn, DisplayOut, LampIn, LampOut, Blocker; TicketMachines/Machine{i} with Screen, Use;
        /// FareAdjust with Screen, Use; StaffWindow with Use (free side) and UsePaid; Boards/Free, Boards/Paid, Boards/Island_{k} (Screen);
        /// Benches/Island_{k} with Seat, Seat2, Use; Speakers/Island_{k}, Speakers/Concourse_{k}; PlatformEdges/Track1, Track2; Spawns/Island;
        /// Lights; Probes. Not built here: anything P1_*, Spawns/FromTown, TownEdge, WestEdge (the plazas end at invisible walls).</summary>
        public static class Higashi
        {
            /// <summary>Gate lanes i = 0 .. LaneCount-1 over RailLayout.Higashi.GateLaneZ. The paid side is WEST (x &lt; GateLineX): entering
            /// = walking -x. "In" keeps its meaning (entry): FlapIn, ReaderIn, DisplayIn, LampIn sit at the FREE end (+x, x near GateX1);
            /// FlapOut, ReaderOut, DisplayOut, LampOut at the paid end (-x, x near GateLineX). Readers are on the walker's right: ReaderIn on
            /// the lane's +z cabinet, ReaderOut on its -z cabinet. Paddles: as Iwatsuki (PaddleL = -z cabinet, PaddleR = +z cabinet, close
            /// along their own local +z by PaddleTravel(i)).</summary>
            public static int LaneCount { get { return RailLayout.Higashi.GateLaneZ.Length; } }
            /// <summary>Length of one gate paddle of Higashi lane i (m).</summary>
            public static float PaddleLength(int lane) { return Mathf.Min(RailLayout.Higashi.GateLaneWidth[lane] * 0.5f, RailLayout.CabinetWidth - 0.01f); }
            /// <summary>How far a paddle of Higashi lane i moves along its own local +z from open (as built) to closed (m).</summary>
            public static float PaddleTravel(int lane) { return PaddleLength(lane) - PaddleShowOpen; }
            /// <summary>Ticket machines Machine0 .. MachineCount-1, side by side along +x from RailLayout.Higashi.TicketMachine0; the user faces +z.</summary>
            public static int MachineCount { get { return RailLayout.Higashi.TicketMachineCount; } }
            /// <summary>Island boards Boards/Island_{k}: child Screen = the board for track 1 (it hangs over the walkway on the track-1 side of
            /// the stairs), Screen2 = the board for track 2 (track-2 side). Each faces its own track across the walkway (Screen: readable side
            /// towards -z, Screen2: towards +z), so RailWiring.FacingTrack gives track 1 / track 2 (|normal.z| >= 0.3) (research §3: "an LED
            /// departure board for each track hanging above [the stairs]").
            /// Island benches Benches/Island_{k} are back-to-back on the centre line: Seat faces track 2 (+z), Seat2 faces track 1 (-z).</summary>
            public const string Screen2 = "Screen2";
            public const string SpawnNorth = Spawns + "/North", SpawnSouth = Spawns + "/South", SpawnIsland = Spawns + "/Island";
            /// <summary>Sign ids this station uses that signs.json does not have yet (built as grey placeholders of the right size).</summary>
            public static readonly string[] PendingSignIds = { "exit_north", "exit_south", "h_fare_chart" };
        }
    }

    public static partial class StationBuilder
    {
        /// <summary>Layout choices of the Higashi build (positions come from RailLayout.Higashi; these fill what the research leaves open).</summary>
        public static class HCfg
        {
            public const float StairWallT = 0.12f;                 // platform stair enclosure walls
            public const float StairBWellRun = 7f;                 // 2F floor opening over stairs B from its top (headroom >= 2.1 m beyond it)
            public const float BackRoomsX0 = 2f;                   // closed back rooms (office, toilets) north of the paid concourse: x 2 .. the passage
                                                                   // (research "Proposed game layout": main block / north annex x +2 .. +34)
            public const float Ground1FZ0 = 10.6f;                 // 1F block under the north part of the building (z .. the north stair top)
            public const float SouthBlockZ1 = -13f;                // 1F block (public toilets, research §2) under the south deck: SouthDeckZ.x .. this
            public const float MachineDepth = 0.35f;               // ticket machine front face to the machine bank face
            public const float NorthStairsW = 6.2f, SouthStairsW = 4.2f;   // walkable street stairs width; the escalator fills the rest of the X range
            public const float CanopyLightStep = 5f, ColumnStep = 10f;
            public const float GuideX = 30f;                       // tactile guide line along the free passage (clear of the machine bank)
            public const float OfficeX1 = 28.6f, OfficeDepth = 3.4f;   // station office on the free side north of the gates (x PassageX.x .. this),
                                                                       // its south face carries the ticket machines (research §2, Tobu map)
            public const float MainBlockZ1 = 18.6f;                // north edge of the main block under the low gabled roof (research: main block z -3..18.6)
            // north plaza (research §2 / "Proposed game layout": small one-way loop road, taxi bay and bus stop on its west side, police box
            // north of the exit, 2-storey shops around; car park north of track 2 west of the building, bike parking east of it)
            public static readonly Vector2 NLoopX = new Vector2(-11f, 15f), NLoopZ = new Vector2(50f, 70f);
            public static readonly Vector2 NIslandX = new Vector2(-4f, 8f), NIslandZ = new Vector2(56f, 64f);
            public static readonly Vector2 NAccessZ = new Vector2(64f, 70f);              // the loop's way out to the west street
            public static readonly Vector2 NWestStreetX = new Vector2(-27f, -19f);
            public static readonly Vector2 KobanX = new Vector2(25f, 30f);                // police-box facade beyond the plaza's north edge
            public static readonly Vector2 NCarParkX = new Vector2(-16f, 0f), NCarPark2X = new Vector2(-60f, -30f), NCarParkZ = new Vector2(11.5f, 38f);
            public static readonly Vector2 NBikeX = new Vector2(35f, 62f), NBikeZ = new Vector2(12f, 34f);
            // south plaza: car loop round a planted island (about 12 m), drop-off bays on its north side; covered bike parking east of it
            public static readonly Vector2 SIslandX = new Vector2(16f, 28f), SIslandZ = new Vector2(-36f, -24f);
            public static readonly Vector2 SBikeZ = new Vector2(-42f, -13f);
            public static readonly Vector2 SouthStreetZ = new Vector2(-19f, -12f);        // narrow street along track 1 west of the plaza
            public const float SouthStreetX1 = 4f;
            public const float EntranceLampY = 2.96f, EntranceNight = 0.5f;      // fitting under the gutter of the stair roof (its lower edge: 3.14); at night half as bright and cold (FR-683)
            public const float RoomLightmapScale = 1.6f;           // shop rooms: 8 texels per metre, a shelf front is 6 to 10 texels high (FR-682)
        }

        /// <summary>Axis-aligned rectangle in plan (x0..x1, z0..z1).</summary>
        struct HRect
        {
            public float x0, x1, z0, z1;
            public HRect(float x0, float x1, float z0, float z1) { this.x0 = x0; this.x1 = x1; this.z0 = z0; this.z1 = z1; }
            public bool Contains(float x, float z, float m) { return x > x0 - m && x < x1 + m && z > z0 - m && z < z1 + m; }
            public float Cx { get { return (x0 + x1) * 0.5f; } }
            public float Cz { get { return (z0 + z1) * 0.5f; } }
        }

        // ------------------------------------------------------------------ derived layout (all from RailLayout.Higashi)
        static float HIslandMid { get { return (HL.IslandZ.x + HL.IslandZ.y) * 0.5f; } }
        static float HEscRun { get { return Mathf.Abs(HL.EscStairTopX - HL.EscStairBottomX); } }
        static float HStairBRun { get { return Mathf.Abs(HL.StairBBottomX - HL.StairBTopX); } }
        static float HEscZ0 { get { return HL.EscalatorZ.x - HCfg.StairWallT; } }         // outer faces of the escalator-group enclosure
        static float HEscZ1 { get { return HL.EscStairZ.y + HCfg.StairWallT; } }
        static float HStairBDir { get { return Mathf.Sign(HL.StairBBottomX - HL.StairBTopX); } }
        static float HWellX0 { get { return Mathf.Min(HL.StairBTopX, HL.StairBTopX + HStairBDir * HCfg.StairBWellRun); } }
        static float HWellX1 { get { return Mathf.Max(HL.StairBTopX, HL.StairBTopX + HStairBDir * HCfg.StairBWellRun); } }
        static float HBoothZ0 { get { return HL.StaffWindow.z - 1.2f; } }    // booth z 3.8 .. 6.4 (as Iwatsuki: window z -1.2 .. +1.4)
        static float HBoothZ1 { get { return HL.StaffWindow.z + 1.4f; } }
        static float HDrop { get { return RailLayout.ConcourseY - RailLayout.PlatformTopY; } }
        static float HStreetDrop { get { return RailLayout.ConcourseY - RailLayout.PlazaY; } }

        /// <summary>The 2F floor regions: paid concourse + gate strip, the free passage (its N-S leg, carried south to the east wing's south
        /// edge so the turn east over track 1 is full width), the east wing over track 1, the south deck.</summary>
        static HRect HPaid { get { return new HRect(HL.PaidX.x, HL.GateX1, HL.PaidZ.x, HL.PaidZ.y); } }
        static HRect HPassage { get { return new HRect(HL.PassageX.x, HL.PassageX.y, HL.EastWingZ.x, HL.PassageZ.y); } }
        static HRect HEastWing { get { return new HRect(HL.EastWingX.x, HL.EastWingX.y, HL.EastWingZ.x, HL.EastWingZ.y); } }
        static HRect HSouthDeck { get { return new HRect(HL.SouthDeckX.x, HL.SouthDeckX.y, HL.SouthDeckZ.x, HL.SouthDeckZ.y); } }
        static HRect HNorthPlaza { get { return new HRect(HL.NorthPlazaX.x, HL.NorthPlazaX.y, HL.NorthPlazaZ.x, HL.NorthPlazaZ.y); } }
        static HRect HSouthPlaza { get { return new HRect(HL.SouthPlazaX.x, HL.SouthPlazaX.y, HL.SouthPlazaZ.x, HL.SouthPlazaZ.y); } }

        /// <summary>Platform footprints of the escalator group, the elevator and stairs B (enclosure outer faces).</summary>
        static HRect[] HStairFoot
        {
            get
            {
                return new[]
                {
                    new HRect(Mathf.Min(HL.EscStairBottomX, HL.EscStairTopX), Mathf.Max(HL.EscStairBottomX, HL.EscStairTopX), HEscZ0, HEscZ1),
                    new HRect(HL.ElevatorX.x, HL.ElevatorX.y, HL.ElevatorZ.x, HL.ElevatorZ.y),
                    new HRect(Mathf.Min(HL.StairBTopX, HL.StairBBottomX), Mathf.Max(HL.StairBTopX, HL.StairBBottomX), HL.StairBZ.x, HL.StairBZ.y),
                };
            }
        }
        static bool HInStairFoot(float x, float z, float m) { foreach (var r in HStairFoot) if (r.Contains(x, z, m)) return true; return false; }
        static bool HInStairX(float x, float m) { foreach (var r in HStairFoot) if (x > r.x0 - m && x < r.x1 + m) return true; return false; }

        /// <summary>The two platform edges: track 1 on the island's south edge (inward +z), track 2 on its north edge (inward -z).</summary>
        static Edge[] HEdges
        {
            get
            {
                return new[]
                {
                    new Edge { track = 1, z = HL.IslandZ.x, inward = +1f },
                    new Edge { track = 2, z = HL.IslandZ.y, inward = -1f },
                };
            }
        }

        /// <summary>Sign ids still missing from signs.json and the existing id whose size their grey placeholder takes.</summary>
        static readonly string[][] HPendingSigns = { new[] { "exit_north", "exit_east" }, new[] { "exit_south", "exit_west" }, new[] { "h_fare_chart", "fare_chart" } };

        // ================================================================== entry

        /// <summary>Builds the static Higashi-Iwatsuki station under one child "Station" of `parent` and returns it (CONTRACT "Helper 1",
        /// anchors as StationNames / StationNames.Higashi). `night` only scales the lamps and the emissive materials (Cfg.NightLight). Deterministic.</summary>
        public static GameObject BuildHigashi(Transform parent, bool night, List<string> log)
        {
            s_log = log ?? new List<string>();
            s_night = night;
            s_mats = new Dictionary<string, Material>();
            s_tex = new Dictionary<string, Texture2D>();
            s_matTable = MatTable();
            HAddMaterials();
            s_renderers = s_colliders = s_vertices = s_materialsWritten = s_lights = s_mixed = s_warnings = 0;
            var sw = System.Diagnostics.Stopwatch.StartNew();

            foreach (var d in new[] { MeshDir, MatDir, InstMatDir, TexDir }) EnsureFolder(d);

            var existing = parent != null ? parent.Find(StationNames.Root) : null;
            if (existing != null) { Object.DestroyImmediate(existing.gameObject); Log("old Station child removed"); }
            var root = new GameObject(StationNames.Root);
            if (parent != null) root.transform.SetParent(parent, false);
            s_station = root.transform;
            Log("build Higashi-Iwatsuki (TD-07), " + (night ? "night" : "evening") + "; Unity " + Application.unityVersion);

            var geo = Node(s_station, StationNames.Geometry).transform;
            var cols = Node(s_station, StationNames.Colliders).transform;
            var signs = Node(s_station, StationNames.Signs).transform;
            s_kits = Node(geo, StationRoom.Kits).transform;                               // StationBuilder.TownKit.cs
            LoadSigns();
            HRegisterPendingSigns();

            HBuildTracks(geo);                   // StationBuilder.Higashi.Platform.cs
            HBuildPlatform(geo, cols);
            HBuildCanopy(geo, cols);
            HBuildPlatformFurniture(geo, cols);
            s_marks = new MB("Hi_Marks");
            HBuildDeck(geo, cols);               // StationBuilder.Higashi.Deck.cs
            HBuildGates(geo, cols);
            HBuildMachines(geo);
            HBuildConcourseBoards(geo);
            HBuildStairs(geo, cols);
            HBuildFurniture(geo, cols);          // StationBuilder.Furniture.cs
            HBuildNorthPlaza(geo, cols);         // StationBuilder.Higashi.Plaza.cs
            HBuildSouthPlaza(geo, cols);
            HBuildSurroundings(geo, cols);
            HBuildWear(geo, cols);               // StationBuilder.Higashi.Wear.cs
            HBuildAnchors();                     // StationBuilder.Higashi.Lights.cs
            HBuildLights();
            HBuildProbes();
            HEmitSigns(signs);

            AssetDatabase.SaveAssets();
            sw.Stop();
            Log("done in " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s: " + s_renderers + " renderers, " + s_vertices + " vertices, " +
                s_colliders + " colliders, " + s_lights + " lights (" + s_mixed + " Mixed), " + s_materialsWritten + " new materials, " + s_warnings + " warnings");
            var result = root;
            s_station = null; s_mats = null; s_tex = null; s_matTable = null; s_signs = null; s_signBatches = null;
            s_log = null;
            return result;
        }

        /// <summary>Materials only this station uses (added to the shared table for this build; Standard shader like the rest).</summary>
        static void HAddMaterials()
        {
            var t = s_matTable;
            t["Hi_ColumnLightBlue"] = S(0.36f, 0.62f, 0.86f, 0.35f, 0.1f);      // research §3 (2008 photo): blue column foot with a light-blue band
            t["Hi_TrimGold"] = S(0.76f, 0.58f, 0.27f, 0.45f, 0.2f);           // research §2 "Look": white panels with thin gold / orange trim lines
            t["Hi_CrossYellow"] = S(0.90f, 0.72f, 0.08f, 0.35f);
            t["Hi_CrossBlack"] = S(0.05f, 0.05f, 0.05f, 0.3f);
            t["Hi_CrossLamp"] = S(0.32f, 0.04f, 0.03f, 0.7f);                  // crossing lamps, unlit (the crossing is scenery)
            t["Hi_CarBody0"] = S(0.78f, 0.78f, 0.77f, 0.6f, 0.3f);
            t["Hi_CarBody1"] = S(0.12f, 0.13f, 0.15f, 0.6f, 0.3f);
            t["Hi_CarBody2"] = S(0.50f, 0.10f, 0.09f, 0.6f, 0.3f);
            t["Hi_CarBody3"] = S(0.30f, 0.34f, 0.40f, 0.6f, 0.3f);
            t["Hi_CarGlass"] = S(0.05f, 0.06f, 0.07f, 0.85f, 0.1f);
            t["Hi_BikeDark"] = S(0.10f, 0.10f, 0.11f, 0.4f, 0.15f);
            t["Hi_BikeCard"] = new MatSpec { color = Color.white, smooth = 0.25f, texAsset = ArtTex("BikeCards"), cutout = true };   // Tools/world/station/bike_card.py
            t["Hi_BikeBasket"] = new MatSpec { color = new Color(0.55f, 0.56f, 0.57f), smooth = 0.3f, metal = 0.15f, tex = "Mesh", tile = 0.16f, cutout = true };
            t["Hi_CafeWall"] = S(0.60f, 0.49f, 0.37f, 0.12f, 0f, "Concrete", 3f); t["Hi_CafeWood"] = S(0.34f, 0.21f, 0.12f, 0.35f); t["Hi_Carton"] = S(0.55f, 0.42f, 0.27f, 0.12f);
            t["Hi_CafeBlue"] = S(0.12f, 0.17f, 0.30f, 0.2f, 0f, "Concrete", 3f);  // research §2: café in a dark-blue gabled house (no name)
            t["Hi_ShopWall"] = S(0.74f, 0.72f, 0.67f, 0.15f, 0f, "Concrete", 3f);
            t["Hi_WinWarm"] = new MatSpec { color = new Color(0.5f, 0.5f, 0.5f), smooth = 0.6f, texAsset = TownTex("Bldg_WinLit", "Color"), glow = TownTex("Bldg_WinLit", "Emission"), emissive = true, emission = new Color(0.95f, 0.88f, 0.76f) };      // the town's rooms with a light on (FR-689)
            t["Hi_WinCool"] = new MatSpec { color = new Color(0.45f, 0.48f, 0.5f), smooth = 0.6f, texAsset = TownTex("Bldg_WinLit", "Color"), glow = TownTex("Bldg_WinLit", "Emission"), emissive = true, emission = new Color(0.62f, 0.80f, 0.98f) };
            t["Hi_VendOff"] = new MatSpec { color = new Color(0.6f, 0.6f, 0.6f), smooth = 0.4f, texAsset = TownTex("Streets_Vend_Kit", "Color") };      // the drinks machine that is off for good: the town's picture of goods and buttons without its light, behind a pane that is dull with dust (FR-746)
            t["Hi_VendPane"] = new MatSpec { color = new Color(0.42f, 0.41f, 0.38f), smooth = 0.4f, alpha = 0.22f };
            t["Hi_Goods"] = new MatSpec { color = new Color(0.68f, 0.68f, 0.68f), smooth = 0.35f, texAsset = ArtTex("StationArt"), emissive = true, emission = Color.white * 0.26f, glow = ArtTex("StationArt") };      // the goods and posters of a shop with its lights on: the lamp under the ceiling passes the upright fronts (FR-685)
            t["Hi_Estate"] = S(0.46f, 0.45f, 0.42f, 0.1f, 0f, "Concrete", 6f);     // long estate blocks (団地), lighter than the far silhouettes
        }

        /// <summary>Registers the pending sign ids (StationNames.Higashi.PendingSignIds) that signs.json lacks, at the size of a similar
        /// existing sign, so every use below gets one grey placeholder quad of a sensible size and one warning.</summary>
        static void HRegisterPendingSigns()
        {
            foreach (var p in HPendingSigns)
            {
                if (HasSign(p[0])) continue;
                var sz = SignSize(p[1]);
                SignInfo si;
                if (!s_signs.TryGetValue(p[0], out si) || si.w < 0.01f || si.h < 0.01f) s_signs[p[0]] = new SignInfo { id = p[0], w = sz.x, h = sz.y };
                if (s_signWarned.Add(p[0]))
                    Warn("sign '" + p[0] + "' not in signs.json yet (sign helper): grey placeholder " + F2(SignSize(p[0]).x) + " x " + F2(SignSize(p[0]).y) + " m");
            }
        }

        /// <summary>As EmitSigns, but each sign batch is re-named "Hi_Sign_&lt;id&gt;" (own mesh asset; the GameObject keeps "Sign_&lt;id&gt;").</summary>
        static void HEmitSigns(Transform parent)
        {
            int quads = 0;
            foreach (var kv in s_signBatches)
            {
                var src = kv.Value; var mb = new MB("Hi_Sign_" + kv.Key);
                mb.v.AddRange(src.v); mb.n.AddRange(src.n); mb.uv.AddRange(src.uv);
                foreach (var k in src.Keys) mb.Tris(k).AddRange(src.Tris(k));
                quads += mb.v.Count / 4;
                Unmirrored(Emit(mb, parent, Lit.Lightmap, 1f, "Sign_" + kv.Key), kv.Key);
            }
            Log("signs: " + s_signBatches.Count + " sign ids, " + quads + " quads (" + s_signWarned.Count + " as grey placeholders)");
        }
    }
}
