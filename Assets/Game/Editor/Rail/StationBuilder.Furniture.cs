// StationBuilder.Furniture.cs  -  what stands in the halls and on the platforms of both stations (graphics loop r1, IN-1, IN-8, IN-16): ceiling
// lights, vending machines, lit poster frames and maps, the clock, bins, the closed kiosk, and one Baked light for everything that glows.
// Frame of every piece: (p, r) = foot on the floor, front at local z = 0 facing local -z (the reader looks along local +z), body behind it.
// Pictures: StationBuilder.Art.cs. Nothing here is used by the game; colliders are plain boxes, clear of the walking lanes.
using System.Collections.Generic;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== what glows gives light

        struct Glow { public string name; public Vector3 at; public Quaternion rot; public Vector2 size; public float strength; public Color color; }
        static List<Glow> s_glows;

        /// <summary>A Baked rectangle light in front of a lit picture (centre lc in the piece's frame), tilted down by `tilt` degrees.</summary>
        static void AddGlow(string name, Vector3 p, Quaternion r, Vector3 lc, float w, float h, float strength, float tilt = 14f)
        {
            string own = "Glow_" + name; for (int i = 2; s_glows.Exists(g => g.name == own); i++) own = "Glow_" + name + "_" + i;      // both plazas have a machine 0: RailTests compares the lamps by name
            s_glows.Add(new Glow { name = own, at = p + r * lc, rot = r * Quaternion.Euler(tilt, 180f, 0f), size = new Vector2(w, h), strength = strength, color = Iwatsuki.EditorTools.IwWorldConfig.CoolLamp });
        }

        static int GlowLights(Transform root)
        {
            foreach (var g in s_glows) MakeLight(root, g.name, LightType.Rectangle, g.at, g.rot, g.color, g.strength, 0f, LightmapBakeType.Baked).areaSize = g.size;
            return s_glows.Count;
        }

        // ================================================================== ceiling lights of the halls (IN-1, LI-9)

        /// <summary>One ceiling light: a visible panel of 0.6 x 1.72 m and, while it burns, the Baked area light of 1.2 x 1.72 m under it.</summary>
        struct Panel { public Vector3 at; public bool alongX, on; }

        const float PanelW = 0.6f, PanelL = 1.72f;

        /// <summary>Two rows along the free passage, four across the paid concourse. Three lights at the passage's south end and two in the far
        /// corner behind the gates are out: the hall is brightest at the gates.</summary>
        static List<Panel> ConcoursePanels()
        {
            var l = new List<Panel>(); int i = 0;
            for (float z = RailLayout.PassageZ.x + 1.2f; z < RailLayout.PassageZ.y - 0.8f; z += 2.2f, i++)
                foreach (float x in new[] { -2.2f, 2.2f }) l.Add(new Panel { at = V3(x, CeilY, z), on = !(x < 0f ? i == 3 || i == 20 : i == 1 || i == 6) });
            for (int row = 0; row < 4; row++)
                for (int k = 0; k < 6; k++)
                    l.Add(new Panel { at = V3(RailLayout.GateX1 + 1.3f + k * 2.25f, CeilY, Mathf.Lerp(RailLayout.PaidZ.x, RailLayout.PaidZ.y, (row + 0.5f) / 4f)), alongX = true, on = !(row == 0 && k == 1 || row == 3 && k == 4) });
            return l;
        }

        static void CeilingPanels(MB mb, List<Panel> panels)
        {
            foreach (var p in panels)
            {
                var r = Quaternion.LookRotation(Vector3.up, p.alongX ? Vector3.right : Vector3.forward);
                ArtQuad(mb, p.at, r, V3(0f, 0f, -0.012f), "led", p.on ? "ArtLit" : "ArtFlat", PanelW + 0.02f, PanelL + 0.02f);
            }
        }

        static int PanelLights(Transform root, List<Panel> panels, float intensity)
        {
            int n = 0;
            foreach (var p in panels)
            {
                if (!p.on) continue;
                var l = MakeLight(root, "Area_" + F2(p.at.x) + "_" + F2(p.at.z), LightType.Rectangle, p.at + V3(0f, -0.05f, 0f), Quaternion.Euler(90f, p.alongX ? 90f : 0f, 0f),
                                  Iwatsuki.EditorTools.IwWorldConfig.CoolLamp, intensity, 0f, LightmapBakeType.Baked);
                l.areaSize = Cfg.ConcourseAreaSize; n++;
            }
            return n;
        }

        /// <summary>The Mixed lamp over one side of the gates: a spot straight down from the ceiling light nearest to `at` (a point lamp 0.4 m under
        /// the ceiling burned one white blot into it, LI-9).</summary>
        static Light GateSpot(Transform root, string name, Vector3 at, List<Panel> panels)
        {
            var best = panels[0]; foreach (var p in panels) if (p.on && (p.at - at).sqrMagnitude < (best.at - at).sqrMagnitude) best = p;
            var l = MakeLight(root, name, LightType.Spot, best.at + V3(0f, -0.06f, 0f), Quaternion.LookRotation(Vector3.down, Vector3.forward), Iwatsuki.EditorTools.IwWorldConfig.CoolLamp,
                              Cfg.GateSpotIntensity, Cfg.MixedRange, LightmapBakeType.Mixed);
            l.spotAngle = 125f; l.innerSpotAngle = 60f;
            return l;
        }

        // ================================================================== vending machines

        static readonly string[] s_vendBody = { "VendBlue", "VendRed", "VendWhite" };

        /// <summary>A drinks machine, 1.0 x 1.83 x 0.72 m; kind 0 blue, 1 red, 2 white. Its window throws light on the ground in front.</summary>
        static void VendingMachine(MB mb, Transform cols, string name, Vector3 p, Quaternion r, int kind)
        {
            LBox(mb, p, r, V3(0f, 0.94f, 0.37f), V3(1.0f, 1.78f, 0.70f), s_vendBody[kind], FAll & ~FZN);
            LBox(mb, p, r, V3(0f, 0.03f, 0.40f), V3(0.94f, 0.06f, 0.60f), "MachineDark", FAll & ~FYN & ~FYP);
            ArtQuad(mb, p, r, V3(0f, 0.94f, 0.02f), "vend_" + "abc"[kind], "ArtLit", 1.0f, 1.78f);
            LBox(mb, p, r, V3(0f, 1.80f, 0.0f), V3(0.98f, 0.05f, 0.05f), s_vendBody[kind], FAll & ~FZP);                       // lip over the window
            LBox(mb, p, r, V3(0f, 0.70f, 0.0f), V3(0.90f, 0.03f, 0.05f), "MachineDark", FAll & ~FZP);
            BoxAround(cols, name, p, r, V3(0f, 0.915f, 0.36f), V3(1.0f, 1.83f, 0.72f));
            AddGlow(name, p, r, V3(0f, 1.22f, -0.05f), 0.86f, 0.95f, Cfg.VendingGlow);
        }

        /// <summary>Collider of a piece whose rotation is a multiple of 90 degrees.</summary>
        static void BoxAround(Transform cols, string name, Vector3 p, Quaternion r, Vector3 lc, Vector3 size)
        {
            if (cols != null) Col(cols, name, p + r * lc, size, r);
        }

        // ================================================================== frames and boards

        /// <summary>A frame of 3 cm round a picture, hanging with its back on the plane through p (centre height lc.y); lit frames also give light.</summary>
        static void Frame(MB mb, string name, Vector3 p, Quaternion r, float centreY, string id, bool lit = true, float glow = -1f)
        {
            var s = ArtSize(id); float d = lit ? 0.07f : 0.035f;
            LBox(mb, p, r, V3(0f, centreY, -d * 0.5f), V3(s.x + 0.07f, s.y + 0.07f, d), "FrameSteel", FAll & ~FZP & ~FYN);
            ArtQuad(mb, p, r, V3(0f, centreY, -d - 0.002f), id, lit ? "ArtLit" : "ArtFlat");
            if (!lit) return;
            if (glow < 0f) glow = Cfg.PosterGlow;
            if (glow > 0f) AddGlow(name, p, r, V3(0f, centreY, -d - 0.05f), s.x, s.y, glow, 8f);
        }

        /// <summary>A lit case on two posts, one picture on each side.</summary>
        static void StandingCase(MB mb, Transform cols, string name, Vector3 p, Quaternion r, string front, string back)
        {
            var s = ArtSize(front); float cy = 0.72f + s.y * 0.5f, w = s.x + 0.1f;
            foreach (float x in new[] { -w * 0.5f, w * 0.5f }) LBox(mb, p, r, V3(x, (cy + s.y * 0.5f + 0.1f) * 0.5f, 0f), V3(0.06f, cy + s.y * 0.5f + 0.1f, 0.08f), "PoleGrey", FNoBottom);
            LBox(mb, p, r, V3(0f, cy, 0f), V3(w - 0.05f, s.y + 0.08f, 0.10f), "FrameSteel");
            LBox(mb, p, r, V3(0f, cy + s.y * 0.5f + 0.07f, 0f), V3(w + 0.1f, 0.04f, 0.18f), "FrameSteel");
            var rb = r * Yaw(180f);
            ArtQuad(mb, p, r, V3(0f, cy, -0.053f), front); AddGlow(name + "_F", p, r, V3(0f, cy, -0.10f), s.x, s.y, Cfg.PosterGlow, 8f);
            if (back != null) { ArtQuad(mb, p, rb, V3(0f, cy, -0.053f), back, "ArtLit", s.x, s.y); AddGlow(name + "_B", p, rb, V3(0f, cy, -0.10f), s.x, s.y, Cfg.PosterGlow, 8f); }
            BoxAround(cols, name, p, r, V3(0f, 1.1f, 0f), V3(w + 0.06f, 2.2f, 0.16f));
        }

        // ================================================================== clock

        /// <summary>Round clock with two faces under a ceiling at ceilingY; the hands follow the game's clock (Game.StationClock).</summary>
        static void HangingClock(MB mb, string name, Vector3 c, float yaw, float ceilingY)
        {
            var r = Yaw(yaw); const float R = 0.30f, T = 0.12f; const int sides = 16;
            var poly = new List<Vector2>(); for (int i = 0; i < sides; i++) { float a = i * Mathf.PI * 2f / sides; poly.Add(new Vector2(Mathf.Cos(a) * R, Mathf.Sin(a) * R)); }
            mb.Prism(poly, c, r * Vector3.right, Vector3.up, r * Vector3.forward, -T * 0.5f, T * 0.5f, "BoardBox", false);
            mb.BoxMM(c + V3(-0.02f, R - 0.01f, -0.02f), V3(c.x + 0.02f, ceilingY, c.z + 0.02f), "Steel");
            var holder = s_station.Find("Clocks"); if (holder == null) holder = Node(s_station, "Clocks").transform;
            var go = Anchor(holder, name, c, r).gameObject; var clock = go.AddComponent<StationClock>(); clock.hour = new Transform[2]; clock.minute = new Transform[2];
            var face = s_art["clock"].uv;
            for (int f = 0; f < 2; f++)
            {
                var fr = f == 0 ? r : r * Yaw(180f); Vector3 o = c + fr * V3(0f, 0f, -T * 0.5f - 0.001f), n = fr * Vector3.back;
                for (int i = 0; i < sides; i++)
                {
                    Vector2 a = poly[i] / R, b = poly[(i + 1) % sides] / R; System.Func<Vector2, Vector3> P = q => o + fr * V3(q.x * R, q.y * R, 0f); System.Func<Vector2, Vector2> U = q => new Vector2(face.center.x + q.x * 0.5f * face.width, face.center.y + q.y * 0.5f * face.height);
                    int k = mb.v.Count; foreach (var q in new[] { Vector2.zero, b, a }) { mb.v.Add(P(q)); mb.n.Add(n); mb.uv.Add(U(q)); }
                    mb.Tris("ArtLit").AddRange(new[] { k, k + 1, k + 2 });
                }
                var side = Anchor(go.transform, "Face" + f, o + n * 0.006f, fr);
                clock.hour[f] = Hand(side, "Hour", 0.16f, 0.024f, 0f); clock.minute[f] = Hand(side, "Minute", 0.235f, 0.015f, -0.006f);
            }
            clock.Show(s_night ? 23f * 60f + 30f : 18f * 60f + 50f);
        }
        static Transform Hand(Transform face, string name, float length, float width, float z)
        {
            var pivot = Node(face, name).transform; var g = Node(pivot, "Bar").transform;
            g.localPosition = V3(0f, length * 0.5f - 0.035f, z); g.localScale = V3(width, length, 0.004f);
            g.gameObject.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
            var mr = g.gameObject.AddComponent<MeshRenderer>(); mr.sharedMaterial = M("HandrailBlack"); mr.receiveGI = ReceiveGI.LightProbes; mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            s_renderers++; return pivot;
        }

        // ================================================================== small pieces

        /// <summary>Bins for three kinds of rubbish, 1.2 x 0.95 x 0.45 m.</summary>
        static void Bins(MB mb, Transform cols, string name, Vector3 p, Quaternion r, bool bothSides)
        {
            float d = bothSides ? 0.6f : 0.45f;
            LBox(mb, p, r, V3(0f, 0.475f, d * 0.5f), V3(1.2f, 0.95f, d), "BinSteel", FXN | FXP | FYP | (bothSides ? 0 : FZP));
            ArtQuad(mb, p, r, V3(0f, 0.475f, 0f), "bins", "ArtFlat");
            if (bothSides) ArtQuad(mb, p + r * V3(0f, 0f, d), r * Yaw(180f), V3(0f, 0.475f, 0f), "bins", "ArtFlat");
            BoxAround(cols, name, p, r, V3(0f, 0.475f, d * 0.5f), V3(1.2f, 0.95f, d));
        }

        /// <summary>Fire extinguisher box on a wall or a column.</summary>
        static void Extinguisher(MB mb, Vector3 p, Quaternion r)
        {
            LBox(mb, p, r, V3(0f, 0.75f, -0.09f), V3(0.36f, 0.71f, 0.18f), "BellRed", FAll & ~FZN & ~FZP);
            ArtQuad(mb, p, r, V3(0f, 0.75f, -0.18f), "extinguisher", "ArtFlat", 0.36f, 0.71f);
        }

        /// <summary>The platform kiosk, closed for the day: 2.4 x 2.3 x depth m, shutter and weakly lit header in front (and at the back).</summary>
        static void Kiosk(MB mb, Transform cols, string name, Vector3 p, Quaternion r, float depth, bool bothSides)
        {
            LBox(mb, p, r, V3(0f, 1.13f, depth * 0.5f), V3(2.5f, 2.26f, depth), "KioskWall", FXN | FXP | (bothSides ? 0 : FZP));
            LBox(mb, p, r, V3(0f, 2.29f, depth * 0.5f), V3(2.7f, 0.08f, depth + 0.3f), "SteelWhite");
            for (int f = 0; f < (bothSides ? 2 : 1); f++)
            {
                var q = f == 0 ? p : p + r * V3(0f, 0f, depth); var qr = f == 0 ? r : r * Yaw(180f);
                LBox(mb, q, qr, V3(0f, 0.08f, 0.0f), V3(2.5f, 0.16f, 0.02f), "Skirting", FZN | FYP);
                foreach (float x in new[] { -1.225f, 1.225f }) LBox(mb, q, qr, V3(x, 1.13f, -0.01f), V3(0.05f, 2.26f, 0.03f), "FrameSteel", FAll & ~FZP);
                ArtQuad(mb, q, qr, V3(0f, 1.2f, -0.002f), "kiosk", "ArtLit", 2.4f, 2.1f);
            }
            BoxAround(cols, name, p, r, V3(0f, 1.15f, depth * 0.5f), V3(2.5f, 2.3f, depth));
        }

        /// <summary>Umbrella stand with three umbrellas somebody left.</summary>
        static void UmbrellaStand(MB mb, Transform cols, string name, Vector3 p, Quaternion r)
        {
            LBox(mb, p, r, V3(0f, 0.245f, 0.13f), V3(0.6f, 0.43f, 0.26f), "BinSteel", FXN | FXP | FYP | FZP);
            ArtQuad(mb, p, r, V3(0f, 0.245f, 0f), "umbrella", "ArtFlat", 0.6f, 0.43f);
            string[] cloth = { "HandrailBlack", "ColumnBlue", "KioskWall" }; float[] at = { -0.2f, 0.03f, 0.21f }, lean = { 6f, -9f, 4f };
            for (int i = 0; i < 3; i++)
            {
                Vector3 a = p + r * V3(at[i], 0.30f, 0.13f), up = r * Quaternion.Euler(lean[i], 0f, lean[i]) * Vector3.up;
                mb.Beam(a, a + up * 0.42f, 0.05f, 0.05f, cloth[i], r * Vector3.right); mb.Beam(a + up * 0.42f, a + up * 0.60f, 0.018f, 0.018f, "HandrailBlack", r * Vector3.right);
                mb.Beam(a + up * 0.60f, a + up * 0.60f + r * V3(0.07f, 0f, 0f), 0.018f, 0.018f, "HandrailBlack");
            }
            BoxAround(cols, name, p, r, V3(0f, 0.45f, 0.13f), V3(0.6f, 0.9f, 0.26f));
        }

        /// <summary>Leaflet rack against a wall.</summary>
        static void LeafletRack(MB mb, Transform cols, string name, Vector3 p, Quaternion r)
        {
            LBox(mb, p, r, V3(0f, 0.80f, -0.10f), V3(0.72f, 1.60f, 0.20f), "MachineDark", FAll & ~FZP & ~FYN);
            ArtQuad(mb, p, r, V3(0f, 0.97f, -0.202f), "leaflets", "ArtFlat");
            BoxAround(cols, name, p, r, V3(0f, 0.80f, -0.10f), V3(0.72f, 1.60f, 0.20f));
        }

        // ================================================================== Iwatsuki

        static void BuildFurniture(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Furniture").transform; var fc = Node(cols, "Furniture").transform;
            var plat = new MB("Furniture_Platforms"); var hall = new MB("Furniture_Hall");
            Quaternion fN = Yaw(180f), fS = Quaternion.identity, fE = Yaw(-90f), fW = Yaw(90f);      // front faces +z / -z / +x / -x
            float bz = RailLayout.P1Z.x, im = IslandMid;

            // ---- platform 1: everything against the back fence, facing the track
            VendingMachine(plat, fc, "Vending_P1_0", V3(-15.9f, PTop, bz + 0.80f), fN, 0); VendingMachine(plat, fc, "Vending_P1_1", V3(-17.0f, PTop, bz + 0.80f), fN, 1);
            Bins(plat, fc, "Bins_P1", V3(-18.3f, PTop, bz + 0.55f), fN, false);
            Kiosk(plat, fc, "Kiosk_P1", V3(10.0f, PTop, bz + 1.45f), fN, 1.35f, false);
            int k = 0;
            foreach (float x in new[] { -27.5f, -8.6f, 0.6f, 15.5f }) Frame(plat, "Poster_P1_" + k, V3(x, PTop, bz + 0.13f), fN, 1.55f, new[] { "poster_festival", "poster_manners", "poster_dolls", "poster_lost" }[k++]);
            StandingCase(plat, fc, "Case_P1", V3(-5.6f, PTop, bz + 0.55f), fN, "timetable", null);
            HangingClock(plat, "P1", V3(-15.0f, CanopyY - 0.80f, P1Mid), 90f, CanopyY - 0.35f);
            Extinguisher(plat, V3(-7.5f + 0.175f, PTop, P1Mid), fE);

            // ---- island: on the centre line, one front to each track
            VendingMachine(plat, fc, "Vending_Island_0", V3(-15.0f, PTop, im - 0.74f), fS, 2); VendingMachine(plat, fc, "Vending_Island_1", V3(-15.0f, PTop, im + 0.74f), fN, 0);
            Bins(plat, fc, "Bins_Island", V3(-16.4f, PTop, im - 0.3f), fS, true);
            Kiosk(plat, fc, "Kiosk_Island", V3(14.9f, PTop, im - 0.7f), fS, 1.4f, true);
            StandingCase(plat, fc, "Case_Island", V3(-9.8f, PTop, im), fS, "timetable", "timetable");
            HangingClock(plat, "Island", V3(-13.2f, CanopyY - 0.80f, im), 90f, CanopyY - 0.35f);
            Extinguisher(plat, V3(-7.5f + 0.175f, PTop, im), fE);
            // lit frames on the stair walls: the island's two long blank sides, the front of platform 1's
            foreach (float x in new[] { 22.4f, 24.2f })
            {
                bool a = x < 23f;
                Frame(plat, "Poster_StairS_" + F2(x), V3(x, PTop, RailLayout.StairIslandZ.x), fS, 1.6f, a ? "poster_walk" : "poster_heat");
                Frame(plat, "Poster_StairN_" + F2(x), V3(x, PTop, RailLayout.StairIslandZ.y), fN, 1.6f, a ? "poster_queue" : "poster_festival");
                Frame(plat, "Poster_StairP1_" + F2(x), V3(x, PTop, RailLayout.StairP1Z.y), fN, 1.6f, a ? "poster_heat" : "poster_walk");
            }

            // ---- free passage: the wall opposite the gates (no windows there, HallWallZ), a stand for umbrellas, the shop's shelves
            float wx = RailLayout.PassageX.x;
            k = 0; foreach (float z in new[] { -5.7f, -4.6f, -3.5f, 2.9f }) Frame(hall, "Poster_Hall_" + k, V3(wx, DeckY, z), fE, 1.55f, new[] { "poster_dolls", "poster_festival", "poster_manners", "poster_heat" }[k++]);
            Frame(hall, "Map_Hall", V3(wx, DeckY, -1.9f), fE, 1.55f, "areamap");
            LeafletRack(hall, fc, "Leaflets", V3(wx, DeckY, -0.6f), fE);
            Frame(hall, "Notice_Hall", V3(wx, DeckY, 1.2f), fE, 1.55f, "notice", false);
            UmbrellaStand(hall, fc, "Umbrellas", V3(RailLayout.GateLineX - 0.32f, DeckY, 5.65f), fW);
            VendingMachine(hall, fc, "Vending_Hall", V3(wx + 0.75f, DeckY, -7.4f), fE, 2);
            Extinguisher(hall, V3(RailLayout.GateLineX, DeckY, -6.1f), fW);
            // ---- paid concourse: line map and timetable between the stairs, posters on the side walls
            float ex = RailLayout.PaidX.y, sz0 = RailLayout.PaidZ.x, nz1 = RailLayout.PaidZ.y, gx1 = RailLayout.GateX1;
            Frame(hall, "Routemap", V3(ex, DeckY, -7.4f), fW, 1.75f, "routemap"); Frame(hall, "Timetable", V3(ex, DeckY, -1.9f), fW, 1.55f, "timetable"); Frame(hall, "Poster_Paid_0", V3(ex, DeckY, -0.5f), fW, 1.55f, "poster_walk");
            Frame(hall, "Poster_Paid_1", V3(gx1, DeckY, -7.7f), fE, 1.55f, "poster_touch"); Frame(hall, "Poster_Paid_2", V3(gx1, DeckY, -8.8f), fE, 1.55f, "poster_lost");
            Bins(hall, fc, "Bins_Hall", V3(gx1 + 0.46f, DeckY, -10.6f), fE, false);
            HangingClock(hall, "Hall", V3(RailLayout.GateX1 + 2.6f, CeilY - 0.52f, RailLayout.DepartureBoardPaid.z + 4.4f), 90f, CeilY);
            Emit(plat, parent, Lit.Lightmap, 1.5f); Emit(hall, parent, Lit.Lightmap, 1.5f);
            Log("furniture: 5 vending machines, 2 closed kiosks, 3 clocks, " + s_glows.Count + " glowing pieces with a Baked light each so far");
        }

        // ================================================================== Higashi-Iwatsuki: fewer lights, fewer things

        /// <summary>Two rows over the paid concourse and in front of the gates, one row along the rest of the passage, the wing and the south deck; away from the gates every third is out.</summary>
        static List<Panel> HConcoursePanels()
        {
            var l = new List<Panel>(); var P = HPaid; var S = HPassage; var E = HEastWing; var D = HSouthDeck; var off = HOffice; var el = HElevatorRect; int i = 0;
            for (float x = P.x0 + 1.5f; x < RailLayout.Higashi.GateLineX - 0.6f; x += 2.5f, i++)
                foreach (float z in new[] { P.z0 + 3.0f, P.z0 + 9.2f }) if (!el.Contains(x, z, 1.0f)) l.Add(new Panel { at = V3(x, CeilY, z), alongX = true, on = x > 14f || (i + (z > 3f ? 1 : 0)) % 3 != 1 });
            i = 0; for (float z = S.z0 + 1.6f; z < S.z1 - 0.8f; z += 2.5f, i++)
                if (z > -3.5f && z < off.z0 - 1f) foreach (float dx in new[] { -2.1f, 2.1f }) l.Add(new Panel { at = V3(S.Cx + dx, CeilY, z), on = true });
                else l.Add(new Panel { at = V3(off.Contains(S.Cx, z, 1.0f) ? (off.x1 + S.x1) * 0.5f : S.Cx, CeilY, z), on = z > -2f && z < 11f || i % 3 != 1 });
            i = 0; for (float x = E.x0 + 1.6f; x < E.x1 - 1f; x += 2.6f, i++) l.Add(new Panel { at = V3(x, CeilY, E.Cz), alongX = true, on = i % 3 != 1 });
            i = 0; for (float z = D.z0 + 1.6f; z < D.z1 - 0.5f; z += 2.6f, i++) l.Add(new Panel { at = V3(D.Cx, CeilY, z), on = i % 3 != 2 });
            return l;
        }

        static void HBuildFurniture(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Furniture").transform; var fc = Node(cols, "Furniture").transform;
            var plat = new MB("Hi_Furniture_Platform"); var hall = new MB("Hi_Furniture_Hall");
            Quaternion fN = Yaw(180f), fS = Quaternion.identity, fE = Yaw(-90f); float mid = HIslandMid;
            // ---- island
            VendingMachine(plat, fc, "Vending_Island_0", V3(31.35f, PTop, mid - 0.74f), fS, 1); VendingMachine(plat, fc, "Vending_Island_1", V3(31.35f, PTop, mid + 0.74f), fN, 0);
            Bins(plat, fc, "Bins_Island", V3(46.5f, PTop, mid - 0.3f), fS, true);
            StandingCase(plat, fc, "Case_Island", V3(28.3f, PTop, mid), fS, "timetable", "timetable");
            HangingClock(plat, "Island", V3(34.9f, CanopyY - 0.80f, mid), 90f, CanopyY - 0.35f);
            int k = 0;
            foreach (float x in new[] { 13.2f, 19.0f })
            {
                Frame(plat, "Poster_StairB_S" + k, V3(x, PTop, RailLayout.Higashi.StairBZ.x), fS, 1.55f, k == 0 ? "poster_manners" : "poster_festival");
                Frame(plat, "Poster_StairB_N" + k, V3(x, PTop, RailLayout.Higashi.StairBZ.y), fN, 1.55f, k == 0 ? "poster_heat" : "poster_queue"); k++;
            }
            Frame(plat, "Poster_Esc_S", V3(-8.5f, PTop, HEscZ0), fS, 1.55f, "poster_lost"); Frame(plat, "Poster_Esc_N", V3(-8.5f, PTop, HEscZ1), fN, 1.55f, "poster_dolls");
            // ---- halls: the closed wall of the passage, the wall beside the staff window, the north wall behind the gates
            float gx1 = RailLayout.Higashi.GateX1, wx = HPassage.x0, nz = HPaid.z1;
            Frame(hall, "Timetable", V3(gx1, DeckY, 7.6f), fE, 1.55f, "timetable"); Frame(hall, "Poster_Touch", V3(gx1, DeckY, 8.75f), fE, 1.55f, "poster_touch");
            Frame(hall, "Map_Hall", V3(wx, DeckY, 17.6f), fE, 1.55f, "areamap"); Frame(hall, "Poster_Hall_0", V3(wx, DeckY, 19.0f), fE, 1.55f, "poster_dolls"); Frame(hall, "Poster_Hall_1", V3(wx, DeckY, 20.1f), fE, 1.55f, "poster_festival");
            Frame(hall, "Notice_Hall", V3(wx, DeckY, 22.0f), fE, 1.55f, "notice", false); LeafletRack(hall, fc, "Leaflets", V3(wx, DeckY, 16.3f), fE);
            VendingMachine(hall, fc, "Vending_Hall", V3(wx + 0.75f, DeckY, 24.6f), fE, 2);
            Frame(hall, "Routemap", V3(17.4f, DeckY, nz), fS, 1.75f, "routemap"); Frame(hall, "Poster_Paid_0", V3(8.6f, DeckY, nz), fS, 1.55f, "poster_heat");
            Extinguisher(hall, V3(6.6f, DeckY, nz), fS); Bins(hall, fc, "Bins_Hall", V3(20.4f, DeckY, nz - 0.46f), fS, false);
            Emit(plat, parent, Lit.Lightmap, 1.5f); Emit(hall, parent, Lit.Lightmap, 1.5f);
            Log("furniture: 3 vending machines, 1 clock, " + s_glows.Count + " glowing pieces with a Baked light each so far");
        }

        /// <summary>The part of the passage's west wall without windows: posters, map and notice board opposite the gates.</summary>
        static Vector2 HallWallZ { get { return new Vector2(-6.4f, 3.6f); } }
    }
}
