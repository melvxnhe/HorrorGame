// StationBuilder.cs  -  builds everything static of the Iwatsuki station scene (岩槻駅, TD-06) from code: tracks 1-3, the side platform
// P1 and the island, canopies, the 2F deck (free passage + paid concourse) with the gate line, machines, staff window and boards, the four
// stairways, the station front, the East-exit plaza with its props, fences, ground, distant silhouettes, lights for the bake and probes.
// Contract: Design/Train/CONTRACT.md "Helper 1: StationBuilder". All coordinates come from Game.RailLayout (never copied here).
// Real-station facts: research station_and_line.md §1 (2 platforms / 3 tracks, bridge building, one 2F gate line of ~7 lanes with a wide
// one, 3 ticket machines with a fare chart above, white walls with a black lower band and dark pitched roofs, blue columns with a green
// band, yellow tactile strip with an inner line, bus stops 1-3, taxi rank and police box at the East exit, multi-storey bike park).
// Engine rules: CLAUDE.md hard rule 1 (Built-in RP, Gamma, Forward, Standard shader, no fog), lighting rules (CLAUDE.md "Lighting",
// IwWorldConfig.CoolLamp for station fixtures, at most 4 overlapping Mixed lights). No Tobu logo, no business names, no story text.
//
// Conventions the runtime can rely on (StationNames holds the paths):
//   * Every Screen / Display / Lamp is a Unity built-in Quad: it is seen from the side its transform.forward points AWAY from
//     (forward points into the board / machine). Each has its own material asset (Materials/Station/Instances/).
//   * Machine roots (TicketMachines/Machine{i}, FareAdjust) and Seat / Spawn anchors: forward = the direction the player faces when
//     using / sitting / spawning.
//   * Gate flaps: Lane{i}/FlapIn and FlapOut are empties at the lane centre (identity rotation, station frame). Each holds PaddleL (the
//     -z cabinet's paddle) and PaddleR (+z cabinet); a paddle closes by moving along ITS OWN local +z by StationNames.PaddleTravel(i)
//     (built retracted = open). Blocker is enabled as built (the runtime opens it).
using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    /// <summary>Child paths under the "Station" root made by StationBuilder.BuildIwatsuki (use with Transform.Find on the Station root).</summary>
    public static partial class StationNames
    {
        public const string Root = "Station";
        public const string Geometry = "Geometry", Colliders = "Colliders", Signs = "Signs";

        public const string Gates = "Gates";
        public static string Lane(int i) { return Gates + "/Lane" + i; }
        public const string FlapIn = "FlapIn", FlapOut = "FlapOut", PaddleL = "PaddleL", PaddleR = "PaddleR";
        public const string ReaderIn = "ReaderIn", ReaderOut = "ReaderOut", DisplayIn = "DisplayIn", DisplayOut = "DisplayOut";
        public const string LampIn = "LampIn", LampOut = "LampOut", Blocker = "Blocker";
        /// <summary>Length of one gate paddle of lane i (m).</summary>
        public static float PaddleLength(int lane) { return Mathf.Min(RailLayout.GateLaneWidth[lane] * 0.5f, RailLayout.CabinetWidth - 0.01f); }
        /// <summary>How far a paddle moves along its own local +z from open (as built) to closed (m).</summary>
        public static float PaddleTravel(int lane) { return PaddleLength(lane) - PaddleShowOpen; }
        /// <summary>How much of a paddle shows in the lane while open (m).</summary>
        public const float PaddleShowOpen = 0.03f;

        public const string TicketMachines = "TicketMachines";
        public static string Machine(int i) { return TicketMachines + "/Machine" + i; }
        public const string FareAdjust = "FareAdjust", StaffWindow = "StaffWindow";
        public const string Screen = "Screen", Screen3 = "Screen3", Use = "Use", UsePaid = "UsePaid";

        public const string Boards = "Boards";
        public const string BoardFree = Boards + "/Free", BoardPaid = Boards + "/Paid";
        public static string BoardP1(int k) { return Boards + "/P1_" + k; }
        public static string BoardIsland(int k) { return Boards + "/Island_" + k; }

        public const string Benches = "Benches";
        public static string BenchP1(int k) { return Benches + "/P1_" + k; }
        public static string BenchIsland(int k) { return Benches + "/Island_" + k; }
        /// <summary>Seat = sitting anchor (seat surface height, facing the track: P1 faces track 1, island benches face track 3).
        /// Island benches are back-to-back pairs and also have Seat2 (facing track 2).</summary>
        public const string Seat = "Seat", Seat2 = "Seat2";

        public const string Speakers = "Speakers";
        public static string SpeakerP1(int k) { return Speakers + "/P1_" + k; }
        public static string SpeakerIsland(int k) { return Speakers + "/Island_" + k; }
        public static string SpeakerConcourse(int k) { return Speakers + "/Concourse_" + k; }

        public const string PlatformEdges = "PlatformEdges";
        /// <summary>Track 1, 2 or 3: the BoxCollider along that track's platform edge (on the platform, 1.2 m high, PlatformX0..X1).</summary>
        public static string PlatformEdge(int track) { return PlatformEdges + "/Track" + track; }

        public const string Spawns = "Spawns";
        public const string SpawnFromTown = Spawns + "/FromTown", SpawnP1 = Spawns + "/P1", SpawnIsland = Spawns + "/Island";
        public const string TownEdge = "TownEdge", WestEdge = "WestEdge";
        public const string Lights = "Lights", Probes = "Probes";
    }

    public static partial class StationBuilder
    {
        // ------------------------------------------------------------------ folders (CONTRACT "Folders": Helper 1 uses the Station/ sub-folders)
        public const string MeshDir = "Assets/Iwatsuki/Station/Meshes/Station";
        public const string MatDir = "Assets/Iwatsuki/Station/Materials/Station";
        public const string InstMatDir = MatDir + "/Instances";
        public const string TexDir = MatDir + "/Textures";
        public const string SignsDir = "Assets/Iwatsuki/Station/Signs";
        public const string SignsJson = SignsDir + "/signs.json";

        /// <summary>Tunables of the station build (the lead may change these; geometry positions come from RailLayout).</summary>
        public static class Cfg
        {
            // lighting (CLAUDE.md "Lighting"; station fixtures cool white = IwWorldConfig.CoolLamp)
            // platforms: as bright as before round 2 (measured in quick bakes, FR-486); at night half of the tubes are off and the others carry the platform
            public const float CanopyLightIntensity = 0.50f, HCanopyLightIntensity = 0.64f, CanopyNight = 1.5f, CanopyLightRange = 7.5f, CanopyLightStep = 5f;
            // CLAUDE.md: baked area lights 0.2. That is the report's flat; the light baker works in linear light, where 0.2 is 3 %, and the halls stayed near
            // black (IN-1). 1 = a panel gives as much light as it looks; the small station has less of it
            public const float ConcourseAreaIntensity = 1.0f, HConcourseAreaIntensity = 1.1f;
            /// <summary>World rectangle (x, z, width, depth) of the two wear maps: as in Tools/world/station/plaza_wear.py.</summary>
            public static readonly Vector4 WearRect = new Vector4(-32f, -94f, 64f, 48f), HWearRect = new Vector4(-20f, -48f, 92f, 128f);
            public const float PanelRange = 20f, GlowRange = 30f;                     // Baked rectangles: hall panels and their floor bounce, lit pictures (FR-671)
            public const float HallBounceIntensity = 0.10f;                            // floor back to the ceiling (HallBounce)
            public static readonly Vector2 ConcourseAreaSize = new Vector2(1.2f, 1.72f);   // CLAUDE.md 1.2 x 0.75-1.72 m
            public const float StairLightIntensity = 1.2f, StairLightRange = 5.0f;
            public const float MixedIntensity = 1.0f, MixedRange = 4.6f;              // CLAUDE.md mixed point lamps 3.2-4.6 m
            public const float GateSpotIntensity = 1.0f;                             // Mixed spots over the gates (IN-1, LI-9)
            public const float VendingGlow = 3.0f, PosterGlow = 0.35f, ScreenGlow = 0.5f, ShopGlow = 0.45f, FrontGlow = 1.1f;   // Baked rectangles in front of what glows
            public const float FloorLightmapScale = 2f;                               // hall floors: pools of light, shade at the gates
            // Mixed lamps work in display light (gamma), Baked ones in linear light: the same pool on the paving needs two numbers
            public const float PlazaLampMixed = 2.0f, PlazaLampBaked = 1.1f, PlazaLampRange = 16f, PlazaLampAngle = 125f;
            public const float StairLightmapScale = 3f;                               // a step of 17 cm needs more than one texel
            public const float SmallLightIntensity = 0.9f;
            public const int MaxMixedOverlap = 4;                                     // §10.3 step 6 (shadowmask channels)
            // night: every lamp and every emissive material x this (DECISIONS FR-20, the rule of R-17): the night picture has gain x2.0
            // against x1.3, so the same light would make the platforms brighter at night than at dusk. 1 = as in the evening.
            public const float NightLight = 1.3f / 2.0f;
            public const float ReflectionIntensity = 1.0f;
            public const int ReflectionResolution = 128, HallReflection = 256;         // halls: the ceiling lights lie in the polished floor
            // lightmap safety: scaleInLightmap is clamped so a renderer fits one 512 page at this assumed resolution
            public const float AssumedTexelsPerUnit = 5f;
            public const float LightmapTexelBudget = 512f * 0.85f / 1.4f;
            public const float TrackLightmapScale = 0.35f, GroundLightmapScale = 0.25f;
            // geometry
            public const float WallT = 0.25f;                                          // deck wall thickness (outside the floor rectangles)
            public const float DeckSlab = 0.9f;                                        // 2F slab: underside at ConcourseY - DeckSlab
            public const float CanopyClear = 3.5f;                                     // canopy underside above the platform
            public const float GroundY = -0.20f, FormationY = -0.40f;                  // ground outside the line / track formation
            public const float CorridorZ0 = -16f;                                      // line corridor south edge (north edge = RailLayout.NorthFenceZ)
            public const float Gauge = 1.067f;                                          // Tobu narrow gauge
            public const float SleeperPitch = 0.6f, TrackChunk = 100f;
            public const float CatenaryPitch = 50f, ContactWireY = 5.1f, MessengerY = 6.0f, PortalBeamY = 6.8f;
            public const float EdgeWallHeight = 1.2f, EdgeWallThick = 0.15f;            // CONTRACT PlatformEdges (thin: P1 keeps 0.9 m beside its stair)
            public const float StairWallT = 0.12f;                                     // platform-stair enclosure walls, INSIDE the RailLayout stair z range
            public const float CabinetColliderWidth = 0.10f;                           // gate cabinets collide on a 10 cm core only: a 0.55 m lane + 2 x 0.11 m
                                                                                        // = 0.77 m lets the 0.3 m-radius CharacterController through
            public const float WhiteBand = 0.12f, TactileFrom = 0.80f, TactileTo = 1.20f, CarStopFrom = 1.55f;
            public const float CanopyX0 = -52.5f, CanopyX1 = 52.5f, ColumnStep = 10f, ColumnX0 = -47.5f;
        }

        // ------------------------------------------------------------------ build state (reset per build)
        static List<string> s_log;
        static bool s_night;
        static Transform s_station;
        static Dictionary<string, Material> s_mats;
        static Dictionary<string, Texture2D> s_tex;
        static int s_renderers, s_colliders, s_vertices, s_materialsWritten, s_lights, s_mixed, s_warnings;

        static void Log(string line) { if (s_log != null) s_log.Add("StationBuilder: " + line); }
        static void Warn(string line) { s_warnings++; if (s_log != null) s_log.Add("StationBuilder: WARN " + line); Debug.LogWarning("StationBuilder: " + line); }

        /// <summary>Builds the static Iwatsuki station under one child "Station" of `parent` and returns it (CONTRACT "Helper 1").
        /// `night` only scales the lamps and the emissive materials (Cfg.NightLight). Deterministic.</summary>
        public static GameObject BuildIwatsuki(Transform parent, bool night, List<string> log)
        {
            s_log = log ?? new List<string>();
            s_night = night;
            s_mats = new Dictionary<string, Material>();
            s_tex = new Dictionary<string, Texture2D>();
            s_matTable = MatTable();
            s_renderers = s_colliders = s_vertices = s_materialsWritten = s_lights = s_mixed = s_warnings = 0;
            var sw = System.Diagnostics.Stopwatch.StartNew();

            foreach (var d in new[] { MeshDir, MatDir, InstMatDir, TexDir }) EnsureFolder(d);

            var existing = parent != null ? parent.Find(StationNames.Root) : null;
            if (existing != null) { UnityEngine.Object.DestroyImmediate(existing.gameObject); Log("old Station child removed"); }
            var root = new GameObject(StationNames.Root);
            if (parent != null) root.transform.SetParent(parent, false);
            s_station = root.transform;
            Log("build Iwatsuki (TD-06), " + (night ? "night" : "evening") + "; Unity " + Application.unityVersion);

            var geo = Node(s_station, StationNames.Geometry).transform;
            var cols = Node(s_station, StationNames.Colliders).transform;
            var signs = Node(s_station, StationNames.Signs).transform;
            s_kits = Node(geo, StationRoom.Kits).transform;                               // StationBuilder.TownKit.cs
            LoadSigns();

            BuildTracks(geo);                    // StationBuilder.Track.cs
            BuildPlatforms(geo, cols);
            BuildCanopies(geo, cols);
            BuildPlatformFurniture(geo, cols);
            BuildDeck(geo, cols);                // StationBuilder.Deck.cs
            BuildGates(geo, cols);
            BuildMachines(geo);
            BuildConcourseBoards(geo);
            BuildStairs(geo, cols);
            BuildFurniture(geo, cols);           // StationBuilder.Furniture.cs
            BuildPlaza(geo, cols);               // StationBuilder.Plaza.cs
            BuildSurroundings(geo, cols);
            BuildAnchors(cols);                  // StationBuilder.Lights.cs
            BuildLights();
            BuildProbes();
            EmitSigns(signs);                    // StationBuilder.Signs.cs

            AssetDatabase.SaveAssets();
            sw.Stop();
            Log("done in " + sw.Elapsed.TotalSeconds.ToString("F1", CultureInfo.InvariantCulture) + " s: " + s_renderers + " renderers, " + s_vertices + " vertices, " +
                s_colliders + " colliders, " + s_lights + " lights (" + s_mixed + " Mixed), " + s_materialsWritten + " new materials, " + s_warnings + " warnings");
            var result = root;
            s_station = null; s_mats = null; s_tex = null; s_matTable = null; s_signs = null; s_signBatches = null;
            s_log = null;
            return result;
        }

        // ------------------------------------------------------------------ derived layout (all from RailLayout)
        static float DeckY { get { return RailLayout.ConcourseY; } }
        static float CeilY { get { return RailLayout.ConcourseY + RailLayout.ConcourseCeiling; } }
        static float SlabBottom { get { return RailLayout.ConcourseY - Cfg.DeckSlab; } }
        static float PTop { get { return RailLayout.PlatformTopY; } }
        static float CanopyY { get { return RailLayout.PlatformTopY + Cfg.CanopyClear; } }
        static float P1Mid { get { return (RailLayout.P1Z.x + RailLayout.P1Z.y) * 0.5f; } }
        static float IslandMid { get { return (RailLayout.IslandZ.x + RailLayout.IslandZ.y) * 0.5f; } }
        static float StairBottomX { get { return RailLayout.StairTopX + RailLayout.StairRun; } }
        static float EastStairBottomZ { get { return RailLayout.EastStairTopZ - RailLayout.EastStairRun; } }
        static float WestStairBottomZ { get { return RailLayout.WestStairTopZ + RailLayout.WestStairRun; } }
        /// <summary>Street stairs width (x range), centred on the passage axis / the West exit edge.</summary>
        static Vector2 StreetStairX { get { return new Vector2(RailLayout.WestExitEdge.x - 3f, RailLayout.WestExitEdge.x + 3f); } }

        /// <summary>The three platform edges: track, edge z, inward direction (+1 / -1 along z, from the edge into the platform).</summary>
        struct Edge { public int track; public float z; public float inward; }
        static Edge[] Edges
        {
            get
            {
                return new[]
                {
                    new Edge { track = 1, z = RailLayout.P1Z.y, inward = -1f },
                    new Edge { track = 2, z = RailLayout.IslandZ.x, inward = +1f },
                    new Edge { track = 3, z = RailLayout.IslandZ.y, inward = -1f },
                };
            }
        }

        /// <summary>Whether x lies in the platform-stair footprint (with a margin), where canopy columns and lights are left out.</summary>
        static bool InStairZoneX(float x, float margin) { return x > RailLayout.StairTopX - margin && x < StairBottomX + margin; }
    }
}
