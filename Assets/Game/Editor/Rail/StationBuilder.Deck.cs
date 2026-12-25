// StationBuilder.Deck.cs  -  the 2F bridge building: free passage (自由通路, PassageX x PassageZ) and paid concourse (PaidX x PaidZ) with
// floors, ceilings, walls with windows, pitched dark roofs; the gate line (7 lanes, the last one wide) with cabinets, readers, displays,
// lamps, paddles and blockers; 3 ticket machines with the fare chart above, the fare adjustment machine, the staff window booth, the two
// departure boards over the gates, signs; the two platform stairways and the East / West street stairways with invisible ramp colliders.
// Research station_and_line.md §1 "Building and free passage", "Gates, staff, machines"; CONTRACT "Helper 1".
using System.Collections.Generic;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== walls with openings

        struct Op
        {
            public float a0, a1, y0, y1; public bool glass;
            public Op(float a0, float a1, float y0, float y1, bool glass) { this.a0 = a0; this.a1 = a1; this.y0 = y0; this.y1 = y1; this.glass = glass; }
        }

        static void BoxAP(MB mb, bool alongX, float a0, float a1, float p0, float p1, float y0, float y1, string mat, int faces = FAll)
        {
            if (alongX) mb.BoxMM(V3(a0, y0, p0), V3(a1, y1, p1), mat, faces);
            else mb.BoxMM(V3(p0, y0, a0), V3(p1, y1, a1), mat, faces);
        }
        static void ColAP(Transform cols, string name, bool alongX, float a0, float a1, float p0, float p1, float y0, float y1)
        {
            if (cols == null || a1 - a0 < 1e-3f || y1 - y0 < 1e-3f) return;
            if (alongX) ColMM(cols, name, V3(a0, y0, p0), V3(a1, y1, p1)); else ColMM(cols, name, V3(p0, y0, a0), V3(p1, y1, a1));
        }

        /// <summary>A wall slab along x (a = x, p = z) or along z (a = z, p = x), p0..p1 thick, with openings: glass ones get a pane (and stay
        /// solid for collision), the others are walk-through holes. Colliders: solid parts merged per run of door-free intervals.</summary>
        static void Wall(MB mb, MB glass, Transform cols, string name, bool alongX, float p0, float p1, float a0, float a1, float y0, float y1, string mat, List<Op> ops, int room = 0)
        {
            // room: the side the hall lies on (+1 = the p1 face, -1 = the p0 face, 0 = no hall): panels, a plinth and window frames there
            ops = ops ?? new List<Op>();
            int roomBit = room == 0 ? 0 : alongX ? (room > 0 ? FZP : FZN) : (room > 0 ? FXP : FXN); float rp = room > 0 ? p1 : p0;
            System.Action<float, float, float, float> solid = (sa, sb, sy0, sy1) =>
            {
                BoxAP(mb, alongX, sa, sb, p0, p1, sy0, sy1, mat, FAll & ~roomBit);
                if (room == 0) return;
                BoxAP(mb, alongX, sa, sb, p0, p1, sy0, sy1, "WallInner", roomBit);
            };
            var cuts = new List<float> { a0, a1 };
            foreach (var o in ops) { cuts.Add(Mathf.Clamp(o.a0, a0, a1)); cuts.Add(Mathf.Clamp(o.a1, a0, a1)); }
            cuts.Sort();
            float colStart = float.NaN; int ci = 0;
            for (int i = 0; i + 1 < cuts.Count; i++)
            {
                float ca = cuts[i], cb = cuts[i + 1];
                if (cb - ca < 1e-3f) continue;
                float mid = (ca + cb) * 0.5f;
                var holes = ops.FindAll(o => o.a0 < mid && o.a1 > mid);
                holes.Sort((x, y) => x.y0.CompareTo(y.y0));
                float y = y0; bool door = false;
                foreach (var h in holes)
                {
                    float hy0 = Mathf.Max(h.y0, y0), hy1 = Mathf.Min(h.y1, y1);
                    if (hy0 > y + 1e-3f) solid(ca, cb, y, hy0);
                    if (h.glass && glass != null)
                    {
                        float pm = (p0 + p1) * 0.5f;
                        if (alongX) { glass.QuadN(V3(ca, hy0, pm), V3(ca, hy1, pm), V3(cb, hy1, pm), V3(cb, hy0, pm), Vector3.forward, "Glass"); glass.QuadN(V3(ca, hy0, pm), V3(ca, hy1, pm), V3(cb, hy1, pm), V3(cb, hy0, pm), Vector3.back, "Glass"); }
                        else { glass.QuadN(V3(pm, hy0, ca), V3(pm, hy1, ca), V3(pm, hy1, cb), V3(pm, hy0, cb), Vector3.right, "Glass"); glass.QuadN(V3(pm, hy0, ca), V3(pm, hy1, ca), V3(pm, hy1, cb), V3(pm, hy0, cb), Vector3.left, "Glass"); }
                        // reveals of the window opening
                        BoxAP(mb, alongX, ca, cb, p0, p1, hy0 - 0.001f, hy0, mat, FYP);
                        BoxAP(mb, alongX, ca, cb, p0, p1, hy1, hy1 + 0.001f, mat, FYN);
                        if (room != 0) WindowFrame(mb, alongX, ca, cb, hy0, hy1, pm, rp);
                    }
                    if (!h.glass)
                    {
                        door = true;
                        // collider parts of this interval around the door: below / above it
                        ColAP(cols, name + "_c" + (ci++), alongX, ca, cb, p0, p1, y0, hy0);
                        ColAP(cols, name + "_c" + (ci++), alongX, ca, cb, p0, p1, hy1, y1);
                    }
                    y = Mathf.Max(y, hy1);
                }
                if (y < y1 - 1e-3f) solid(ca, cb, y, y1);
                if (door)
                {
                    if (!float.IsNaN(colStart)) { ColAP(cols, name + "_c" + (ci++), alongX, colStart, ca, p0, p1, y0, y1); colStart = float.NaN; }
                }
                else if (float.IsNaN(colStart)) colStart = ca;
            }
            if (!float.IsNaN(colStart)) ColAP(cols, name + "_c" + (ci++), alongX, colStart, a1, p0, p1, y0, y1);
        }

        /// <summary>Aluminium frame with one mullion per metre and a half in a hall window; a sill towards the room.</summary>
        static void WindowFrame(MB mb, bool alongX, float a0, float a1, float y0, float y1, float pane, float room)
        {
            const float w = 0.045f; float q0 = pane - 0.03f, q1 = pane + 0.03f; int n = Mathf.Max(1, Mathf.RoundToInt((a1 - a0) / 1.5f));
            bool plus = room > pane;                       // only the faces that the hall sees
            int front = alongX ? (plus ? FZP : FZN) : (plus ? FXP : FXN), left = alongX ? FXN : FZN, right = alongX ? FXP : FZP;
            for (int i = 0; i <= n; i++) { float a = Mathf.Clamp(Mathf.Lerp(a0, a1, i / (float)n), a0 + w * 0.5f, a1 - w * 0.5f); BoxAP(mb, alongX, a - w * 0.5f, a + w * 0.5f, q0, q1, y0, y1, "WinFrame", front | (i > 0 ? left : 0) | (i < n ? right : 0)); }
            BoxAP(mb, alongX, a0, a1, q0, q1, y0, y0 + w, "WinFrame", front | FYP); BoxAP(mb, alongX, a0, a1, q0, q1, y1 - w, y1, "WinFrame", front | FYN);
            if (y0 > DeckY + 0.3f) BoxAP(mb, alongX, a0, a1, Mathf.Min(pane, room + Mathf.Sign(room - pane) * 0.05f), Mathf.Max(pane, room + Mathf.Sign(room - pane) * 0.05f), y0 - 0.03f, y0 + 0.002f, "WinFrame", front | FYP);
        }

        /// <summary>Window openings every `pitch` m between a0 and a1 (window `w` wide, sill / head heights), skipping the given ranges.</summary>
        static List<Op> Windows(float a0, float a1, float pitch, float w, float sill, float head, params Vector2[] skip)
        {
            var ops = new List<Op>();
            for (float a = a0 + (pitch - w) * 0.5f; a + w <= a1 + 1e-3f; a += pitch)
            {
                bool bad = false;
                foreach (var s in skip) if (a < s.y && a + w > s.x) bad = true;
                if (!bad) ops.Add(new Op(a, a + w, sill, head, true));
            }
            return ops;
        }

        // ================================================================== the deck shell

        /// <summary>Gate cabinet z ranges (8 cabinets around the 7 lanes), from GateLaneZ / GateLaneWidth / CabinetWidth.</summary>
        static Vector2[] Cabinets
        {
            get
            {
                var z = RailLayout.GateLaneZ; var w = RailLayout.GateLaneWidth; int n = z.Length;
                var c = new Vector2[n + 1];
                c[0] = new Vector2(z[0] - w[0] * 0.5f - RailLayout.CabinetWidth, z[0] - w[0] * 0.5f);
                for (int i = 1; i < n; i++) c[i] = new Vector2(z[i - 1] + w[i - 1] * 0.5f, z[i] - w[i] * 0.5f);
                c[n] = new Vector2(z[n - 1] + w[n - 1] * 0.5f, z[n - 1] + w[n - 1] * 0.5f + RailLayout.CabinetWidth);
                return c;
            }
        }
        static float BoothZ0 { get { return RailLayout.StaffWindow.z - 1.2f; } }    // booth z 2.4..5.0 (RailLayout comment)
        static float BoothZ1 { get { return RailLayout.StaffWindow.z + 1.4f; } }
        static Vector2 ShopZ { get { return new Vector2(-23.5f, -16.5f); } }           // unnamed shop on the passage's west side (research §1 "Shops")
        static Vector2 TouristZ { get { return new Vector2(8.2f, 11.8f); } }          // the (closed) tourist office shutter

        static void BuildDeck(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Deck").transform;
            var dc = Node(cols, "Deck").transform;
            float WT = Cfg.WallT;
            float PX0 = RailLayout.PassageX.x, PX1 = RailLayout.PassageX.y, PZ0 = RailLayout.PassageZ.x, PZ1 = RailLayout.PassageZ.y;
            float QX0 = RailLayout.PaidX.x, QX1 = RailLayout.PaidX.y, QZ0 = RailLayout.PaidZ.x, QZ1 = RailLayout.PaidZ.y;
            float top = CeilY + 0.6f;                                          // wall tops = eave line
            var shell = new MB("DeckShell");
            var inner = new MB("DeckInterior");
            var glass = new MB("DeckGlass");

            // floors (slab: tile top, concrete underside, fascia sides)
            shell.BoxMM(V3(PX0, SlabBottom, PZ0), V3(PX1, DeckY, PZ1), "DeckUnder", FAll & ~FYP);
            var floorFree = new MB("Floor_Passage"); var floorPaid = new MB("Floor_Paid");      // renderers of their own: each takes the reflection probe of its hall
            floorFree.BoxMM(V3(PX0, SlabBottom, PZ0), V3(PX1, DeckY, PZ1), "FloorTile", FYP);
            shell.BoxMM(V3(PX1, SlabBottom, QZ0), V3(QX1, DeckY, QZ1), "DeckUnder", FAll & ~FYP);
            floorPaid.BoxMM(V3(PX1, SlabBottom, QZ0), V3(QX1, DeckY, QZ1), "FloorTile", FYP);
            ColMM(dc, "Floor_Passage", V3(PX0, SlabBottom, PZ0), V3(PX1, DeckY, PZ1));
            ColMM(dc, "Floor_Paid", V3(PX1, SlabBottom, QZ0), V3(QX1, DeckY, QZ1));
            // ceilings + the slab above them (up to the eave line)
            inner.QuadN(V3(PX0, CeilY, PZ0), V3(PX0, CeilY, PZ1), V3(PX1, CeilY, PZ1), V3(PX1, CeilY, PZ0), Vector3.down, "Ceiling");
            inner.QuadN(V3(PX1, CeilY, QZ0), V3(PX1, CeilY, QZ1), V3(QX1, CeilY, QZ1), V3(QX1, CeilY, QZ0), Vector3.down, "Ceiling");
            shell.BoxMM(V3(PX0 - WT, CeilY, PZ0 - WT), V3(PX1 + WT, top, PZ1 + WT), "WallWhite", FYP);
            shell.BoxMM(V3(PX1, CeilY, QZ0 - WT), V3(QX1 + WT, top, QZ1 + WT), "WallWhite", FYP);

            // walls (from the slab underside, so stair openings have no lip); windows: sill DeckY + 0.9, head CeilY - 0.3
            float sill = DeckY + 0.9f, head = CeilY - 0.3f;
            var sx = StreetStairX;
            // passage west wall: windows, the shop front (glass to the floor), the tourist-office shutter
            var opsW = Windows(PZ0, PZ1, 3f, 2f, sill, head, ShopZ, TouristZ, HallWallZ);
            opsW.Add(new Op(ShopZ.x, ShopZ.y, DeckY, DeckY + 2.6f, true));
            Wall(shell, glass, dc, "Wall_PassageW", false, PX0 - WT, PX0, PZ0 - WT, PZ1 + WT, SlabBottom, top, "WallWhite", opsW, 1);
            // passage east wall (outside the paid concourse)
            Wall(shell, glass, dc, "Wall_PassageE_S", false, PX1, PX1 + WT, PZ0 - WT, QZ0 - WT, SlabBottom, top, "WallWhite", Windows(PZ0, QZ0 - WT, 3f, 2f, sill, head), -1);
            Wall(shell, glass, dc, "Wall_PassageE_N", false, PX1, PX1 + WT, QZ1 + WT, PZ1 + WT, SlabBottom, top, "WallWhite", Windows(QZ1 + WT, PZ1, 3f, 2f, sill, head), -1);
            // passage ends: East exit (stairs + escalator) and West exit openings
            Wall(shell, glass, dc, "Wall_PassageS", true, PZ0 - WT, PZ0, PX0, PX1, SlabBottom, top, "WallWhite",
                 new List<Op> { new Op(sx.x, PX1, SlabBottom, CeilY, false) }, 1);
            Wall(shell, glass, dc, "Wall_PassageN", true, PZ1, PZ1 + WT, PX0, PX1, SlabBottom, top, "WallWhite",
                 new List<Op> { new Op(sx.x, sx.y, SlabBottom, CeilY, false) }, -1);
            // paid concourse: south (toilet doors inside, windows east of them), north (lockers inside), east (the two stair openings)
            float gx1 = RailLayout.GateX1;
            Wall(shell, glass, dc, "Wall_PaidS", true, QZ0 - WT, QZ0, PX1, QX1, SlabBottom, top, "WallWhite", Windows(gx1 + 6f, QX1, 3f, 2f, sill, head), 1);
            Wall(shell, glass, dc, "Wall_PaidN", true, QZ1, QZ1 + WT, PX1, QX1, SlabBottom, top, "WallWhite", Windows(gx1 + 5f, QX1, 3f, 2f, sill, head), -1);
            Wall(shell, glass, dc, "Wall_PaidE", false, QX1, QX1 + WT, QZ0 - WT, QZ1 + WT, SlabBottom, top, "WallWhite", new List<Op>
            {
                new Op(RailLayout.StairP1Z.x, RailLayout.StairP1Z.y, SlabBottom, CeilY, false),
                new Op(RailLayout.StairIslandZ.x, RailLayout.StairIslandZ.y, SlabBottom, CeilY, false),
            }, -1);

            // pitched dark roofs (research §1 "Building look"): passage ridge along z, paid concourse ridge along x; white gables
            float pitch = Mathf.Tan(25f * Mathf.Deg2Rad);
            Roof(shell, true, PX0 - WT - 0.5f, PX1 + WT + 0.5f, PZ0 - WT - 0.5f, PZ1 + WT + 0.5f, top, pitch);
            Roof(shell, false, QZ0 - WT - 0.5f, QZ1 + WT + 0.5f, PX1 + WT, QX1 + WT + 0.5f, top, pitch);

            // station office block (machines on its west face, fare adjustment on its east face), booth, partition pieces
            var cab = Cabinets;
            float gx0 = RailLayout.GateLineX;
            SolidMM(inner, dc, "Office", V3(gx0, DeckY, QZ0), V3(gx1, CeilY, cab[0].x), "WallInner", FAll & ~FYN & ~FYP);
            SolidMM(inner, dc, "Partition_Booth_S", V3(gx0, DeckY, cab[cab.Length - 1].y), V3(gx1, CeilY, BoothZ0), "WallInner", FAll & ~FYN & ~FYP);
            SolidMM(inner, dc, "Partition_N", V3(gx0, DeckY, BoothZ1), V3(gx1, CeilY, QZ1), "WallInner", FAll & ~FYN & ~FYP);
            BuildBooth(inner, glass, dc);
            // skirting along the office faces
            inner.BoxMM(V3(gx0 - 0.01f, DeckY, QZ0), V3(gx0, DeckY + 0.1f, cab[0].x), "Skirting", FXN);
            inner.BoxMM(V3(gx1, DeckY, QZ0), V3(gx1 + 0.01f, DeckY + 0.1f, cab[0].x), "Skirting", FXP);

            // props: lockers (paid north wall), toilet doors (paid south wall), elevator doors (paid east wall), shop, tourist shutter
            float lx0 = gx1 + 1.5f;
            inner.BoxMM(V3(lx0, DeckY, QZ1 - 0.5f), V3(lx0 + 3.0f, DeckY + 1.8f, QZ1), "Locker");
            for (int i = 1; i < 6; i++) inner.BoxMM(V3(lx0 + i * 0.5f - 0.005f, DeckY + 0.05f, QZ1 - 0.505f), V3(lx0 + i * 0.5f + 0.005f, DeckY + 1.75f, QZ1 - 0.5f), "MachineDark", FZN);
            for (int j = 1; j < 4; j++) inner.BoxMM(V3(lx0 + 0.02f, DeckY + j * 0.45f - 0.005f, QZ1 - 0.505f), V3(lx0 + 2.98f, DeckY + j * 0.45f + 0.005f, QZ1 - 0.5f), "MachineDark", FZN);
            ColMM(dc, "Lockers", V3(lx0, DeckY, QZ1 - 0.5f), V3(lx0 + 3.0f, DeckY + 1.8f, QZ1));
            foreach (float tx in new[] { gx1 + 2.0f, gx1 + 4.0f })
            {
                inner.BoxMM(V3(tx - 0.05f, DeckY, QZ0), V3(tx + 1.05f, DeckY + 2.2f, QZ0 + 0.04f), "Skirting", FZP);
                inner.BoxMM(V3(tx, DeckY, QZ0), V3(tx + 1.0f, DeckY + 2.1f, QZ0 + 0.05f), "DoorPanel", FZP | FXN | FXP);
            }
            float ez = (RailLayout.StairP1Z.y + RailLayout.StairIslandZ.x) * 0.5f;
            inner.BoxMM(V3(QX1 - 0.04f, DeckY, ez - 0.75f), V3(QX1, DeckY + 2.25f, ez + 0.75f), "Skirting", FXN);
            inner.BoxMM(V3(QX1 - 0.05f, DeckY, ez - 0.65f), V3(QX1, DeckY + 2.1f, ez - 0.005f), "Stainless", FXN);
            inner.BoxMM(V3(QX1 - 0.05f, DeckY, ez + 0.005f), V3(QX1, DeckY + 2.1f, ez + 0.65f), "Stainless", FXN);
            // shop annex behind the glass front: lit back wall and shelves (no name, research §1 "Shops" / W§5a)
            float shx0 = PX0 - WT - 3.6f;
            shell.BoxMM(V3(shx0, SlabBottom, ShopZ.x - 0.6f), V3(PX0 - WT, top, ShopZ.y + 0.6f), "WallWhite", FAll & ~FXP);
            inner.QuadN(V3(shx0 + 0.3f, DeckY, ShopZ.x - 0.3f), V3(shx0 + 0.3f, DeckY, ShopZ.y + 0.3f), V3(PX0 - WT, DeckY, ShopZ.y + 0.3f), V3(PX0 - WT, DeckY, ShopZ.x - 0.3f), Vector3.up, "FloorTile");
            inner.QuadN(V3(shx0 + 0.3f, DeckY + 2.8f, ShopZ.x - 0.3f), V3(shx0 + 0.3f, DeckY + 2.8f, ShopZ.y + 0.3f), V3(PX0 - WT, DeckY + 2.8f, ShopZ.y + 0.3f), V3(PX0 - WT, DeckY + 2.8f, ShopZ.x - 0.3f), Vector3.down, "Ceiling");
            for (int s = 0; s < 2; s++) ArtQuad(inner, V3(shx0 + 0.3f, DeckY, Mathf.Lerp(ShopZ.x, ShopZ.y, 0.25f + 0.5f * s)), Yaw(-90f), V3(0f, 1.4f, 0f), "shop", "ArtLit", 3.8f, 2.8f);
            foreach (float z in new[] { -21.7f, -18.3f }) CeilingPanels(inner, new List<Panel> { new Panel { at = V3(shx0 + 1.9f, DeckY + 2.8f, z), on = true } });
            AddGlow("Shop", V3(PX0 - WT, DeckY, (ShopZ.x + ShopZ.y) * 0.5f), Yaw(-90f), V3(0f, 1.6f, -0.3f), 6f, 2.0f, Cfg.ShopGlow, 24f);           // the shop window lights the passage floor
            inner.QuadN(V3(shx0 + 0.3f, DeckY, ShopZ.x - 0.3f), V3(shx0 + 0.3f, DeckY + 2.8f, ShopZ.x - 0.3f), V3(PX0 - WT, DeckY + 2.8f, ShopZ.x - 0.3f), V3(PX0 - WT, DeckY, ShopZ.x - 0.3f), Vector3.forward, "WallInner");
            inner.QuadN(V3(shx0 + 0.3f, DeckY, ShopZ.y + 0.3f), V3(shx0 + 0.3f, DeckY + 2.8f, ShopZ.y + 0.3f), V3(PX0 - WT, DeckY + 2.8f, ShopZ.y + 0.3f), V3(PX0 - WT, DeckY, ShopZ.y + 0.3f), Vector3.back, "WallInner");
            for (int s = 0; s < 2; s++)
            {
                float rx = shx0 + 1.2f + s * 1.2f;
                inner.BoxMM(V3(rx, DeckY, ShopZ.x + 0.6f), V3(rx + 0.5f, DeckY + 1.5f, ShopZ.y - 0.6f), "MachineBody");
                for (int k = 1; k <= 3; k++) inner.BoxMM(V3(rx - 0.02f, DeckY + k * 0.4f, ShopZ.x + 0.6f), V3(rx + 0.52f, DeckY + k * 0.4f + 0.02f, ShopZ.y - 0.6f), "Skirting");
            }
            inner.BoxMM(V3(PX0, DeckY, TouristZ.x), V3(PX0 + 0.04f, DeckY + 2.5f, TouristZ.y), "Shutter", FXP);
            inner.BoxMM(V3(PX0, DeckY + 2.5f, TouristZ.x - 0.1f), V3(PX0 + 0.08f, DeckY + 2.9f, TouristZ.y + 0.1f), "SignPlate");

            // ceiling lights (StationBuilder.Furniture.cs; their area lights: StationBuilder.Lights.cs)
            CeilingPanels(inner, ConcoursePanels());
            // tactile guide line along the passage and to the wide gate lane
            float wz = RailLayout.GateLaneZ[RailLayout.GateLaneZ.Length - 1];
            GuideStrip(inner, V3(0f, DeckY + 0.003f, PZ0 + 0.6f), V3(0f, DeckY + 0.003f, PZ1 - 0.6f));
            GuideStrip(inner, V3(0.15f, DeckY + 0.0035f, wz), V3(gx0 - 0.4f, DeckY + 0.0035f, wz));

            // deck support columns outside the platforms (ground north of track 3, the area between the station front and the stairs)
            foreach (float z in new[] { PZ0 + 2.0f, PZ0 + 8.0f, RailLayout.NorthFenceZ - 1.2f, PZ1 - 1.5f })
            {
                float by = z > Cfg.CorridorZ0 && z < RailLayout.NorthFenceZ ? Cfg.FormationY : (z < Cfg.CorridorZ0 ? RailLayout.PlazaY : Cfg.GroundY);
                foreach (float x in new[] { PX0 + 0.7f, PX1 - 0.7f })
                    shell.BoxMM(V3(x - 0.35f, by, z - 0.35f), V3(x + 0.35f, SlabBottom, z + 0.35f), "DeckUnder", FXN | FXP | FZN | FZP);
            }

            // station front (south wall of the station building at ground level, StationFrontZ): white walls, black lower band, dark windows
            float fz0 = RailLayout.StationFrontZ, fz1 = Cfg.CorridorZ0 + 0.4f;
            shell.BoxMM(V3(-12f, Cfg.GroundY, fz0), V3(12f, SlabBottom, fz1), "WallWhite", FAll & ~FYN);
            shell.BoxMM(V3(-12.02f, Cfg.GroundY, fz0 - 0.02f), V3(12.02f, RailLayout.PlazaY + 1.2f, fz1), "WallBand", FXN | FXP | FZN);
            for (float x = -10.5f; x < 10.5f; x += 3f)
                shell.BoxMM(V3(x, 2.2f, fz0 - 0.03f), V3(x + 1.6f, 5.6f, fz0), "GlassDark", FZN | FXN | FXP | FYP | FYN);

            Emit(shell, parent); if (BlenderShell) Emit(new MB("StationFront"), parent);      // the front to the plaza is in the FBX alone
            Emit(inner, parent); Emit(floorFree, parent, Lit.Lightmap, Cfg.FloorLightmapScale); Emit(floorPaid, parent, Lit.Lightmap, Cfg.FloorLightmapScale);
            Emit(glass, parent, Lit.Probe);
            Log("deck: passage x " + F2(PX0) + ".." + F2(PX1) + " z " + F2(PZ0) + ".." + F2(PZ1) + ", paid x " + F2(QX0) + ".." + F2(QX1) + " z " + F2(QZ0) + ".." + F2(QZ1) +
                ", floor " + F2(DeckY) + ", ceiling " + F2(CeilY) + ", roofs to " + F2(top + (QZ1 - QZ0 + 2 * WT + 1f) * 0.5f * pitch));
        }

        /// <summary>A 0.3 m tactile guide strip from a to b (texture v along the walking direction, tactile_line tile).</summary>
        static void GuideStrip(MB mb, Vector3 a, Vector3 b)
        {
            var d = b - a; float len = d.magnitude; if (len < 0.01f) return;
            var f = d / len; var r = Vector3.Cross(Vector3.up, f) * 0.15f;
            float tile = Mathf.Max(0.01f, s_matTable["TactileLine"].tile), v1 = len / tile, u1 = 0.3f / tile;
            mb.QuadUV(a - r, b - r, b + r, a + r, new Vector2(0f, 0f), new Vector2(0f, v1), new Vector2(u1, v1), new Vector2(u1, 0f), "TactileLine");
        }

        /// <summary>Gable roof over [w0, w1] (across) x [l0, l1] (along the ridge); ridgeAlongZ: across = x. Dark tiles, white gables.</summary>
        static void Roof(MB mb, bool ridgeAlongZ, float w0, float w1, float l0, float l1, float baseY, float pitch)
        {
            float half = (w1 - w0) * 0.5f, rise = half * pitch, wc = (w0 + w1) * 0.5f;
            var poly = new List<Vector2> { new Vector2(-half, 0f), new Vector2(half, 0f), new Vector2(0f, rise) };
            Vector3 U = ridgeAlongZ ? Vector3.right : Vector3.forward, W = ridgeAlongZ ? Vector3.forward : Vector3.right;
            var o = ridgeAlongZ ? V3(wc, baseY, 0f) : V3(0f, baseY, wc);
            // slopes (and the soffit) in tiles, gables in white
            mb.Prism(poly, o, U, Vector3.up, W, l0, l1, "RoofTile", false);
            System.Func<Vector2, float, Vector3> P = (p, w) => o + U * p.x + Vector3.up * p.y + W * w;
            mb.TriN(P(poly[0], l0), P(poly[1], l0), P(poly[2], l0), -W, "WallWhite");
            mb.TriN(P(poly[0], l1), P(poly[1], l1), P(poly[2], l1), W, "WallWhite");
        }

        // ================================================================== staff window booth

        static void BuildBooth(MB inner, MB glass, Transform dc)
        {
            float gx0 = RailLayout.GateLineX, gx1 = RailLayout.GateX1, z0 = BoothZ0, z1 = BoothZ1, t = 0.12f;
            float g0 = DeckY + 1.0f, g1 = DeckY + 2.2f;
            var winOps = new List<Op> { new Op(z0 + 0.25f, z1 - 0.25f, g0, g1, true) };
            // walls of the booth get one collider (below), not one per piece
            Wall(inner, glass, null, "BoothW", false, gx0, gx0 + t, z0, z1, DeckY, CeilY, "WallInner", winOps);
            Wall(inner, glass, null, "BoothE", false, gx1 - t, gx1, z0, z1, DeckY, CeilY, "WallInner", winOps);
            inner.BoxMM(V3(gx0 + t, DeckY, z0), V3(gx1 - t, CeilY, z0 + t), "WallInner", FZP);
            inner.BoxMM(V3(gx0 + t, DeckY, z1 - t), V3(gx1 - t, CeilY, z1), "WallInner", FZN);
            inner.QuadN(V3(gx0 + t, DeckY + 2.6f, z0 + t), V3(gx0 + t, DeckY + 2.6f, z1 - t), V3(gx1 - t, DeckY + 2.6f, z1 - t), V3(gx1 - t, DeckY + 2.6f, z0 + t), Vector3.down, "Ceiling");
            // desks under both windows, counter ledges outside, bell buttons (CONTRACT "a bell button")
            inner.BoxMM(V3(gx0 + t, DeckY, z0 + t), V3(gx0 + t + 0.5f, DeckY + 0.75f, z1 - t), "Desk");
            inner.BoxMM(V3(gx1 - t - 0.5f, DeckY, z0 + t), V3(gx1 - t, DeckY + 0.75f, z1 - t), "Desk");
            inner.BoxMM(V3(gx0 - 0.18f, g0 - 0.04f, z0 + 0.25f), V3(gx0, g0, z1 - 0.25f), "Stainless");
            inner.BoxMM(V3(gx1, g0 - 0.04f, z0 + 0.25f), V3(gx1 + 0.18f, g0, z1 - 0.25f), "Stainless");
            inner.Cyl(V3(gx0 - 0.09f, g0, z1 - 0.4f), 0.03f, 0.025f, 10, "BellRed");
            inner.Cyl(V3(gx1 + 0.09f, g0, z1 - 0.4f), 0.03f, 0.025f, 10, "BellRed");
            ColMM(dc, "Booth", V3(gx0 - 0.18f, DeckY, z0), V3(gx1 + 0.18f, CeilY, z1));
        }

        // ================================================================== gates

        static void BuildGates(Transform geo, Transform cols)
        {
            var parent = Node(geo, "GateLine").transform;
            var gc = Node(cols, "Gates").transform;
            var gates = Node(s_station, StationNames.Gates).transform;
            var mb = new MB("GateCabinets");
            float gx0 = RailLayout.GateLineX, gx1 = RailLayout.GateX1, H = RailLayout.CabinetHeight;
            var cab = Cabinets;
            for (int c = 0; c < cab.Length; c++)
            {
                float z0 = cab[c].x, z1 = cab[c].y, zm = (z0 + z1) * 0.5f;
                GateCabinet(mb, gx0, gx1, z0, z1, H);
                float pw = Mathf.Min(0.15f, z1 - z0 - 0.04f);
                if (c < cab.Length - 1) mb.BoxMM(V3(gx0 + 0.22f, DeckY + H, zm - pw * 0.5f), V3(gx0 + 0.38f, DeckY + H + 0.012f, zm + pw * 0.5f), "GateReader", FNoBottom);   // ReaderIn pad of lane c
                if (c > 0) mb.BoxMM(V3(gx1 - 0.38f, DeckY + H, zm - pw * 0.5f), V3(gx1 - 0.22f, DeckY + H + 0.012f, zm + pw * 0.5f), "GateReader", FNoBottom);              // ReaderOut pad of lane c-1
                GateMarks(mb, gx0, gx1, zm, c < cab.Length - 1, c > 0);
                float hc = Cfg.CabinetColliderWidth * 0.5f;
                ColMM(gc, "Cabinet_" + c, V3(gx0 - 0.01f, DeckY, zm - hc), V3(gx1 + 0.01f, DeckY + H, zm + hc));
            }
            // paddle meshes (local: thin panel along local -z, 3 cm showing at local z 0..+0.03 while open)
            var paddleMesh = new Dictionary<int, Mesh>();
            int lanes = RailLayout.GateLaneZ.Length;
            float tilt = 30f * Mathf.Deg2Rad;
            for (int i = 0; i < lanes; i++)
            {
                float lz = RailLayout.GateLaneZ[i], w = RailLayout.GateLaneWidth[i];
                float zl = cab[i].y, zr = cab[i + 1].x;                             // cabinet faces of the lane (-z side, +z side)
                float zmL = (cab[i].x + cab[i].y) * 0.5f, zmR = (cab[i + 1].x + cab[i + 1].y) * 0.5f;
                var lane = Anchor(gates, "Lane" + i, V3((gx0 + gx1) * 0.5f, DeckY, lz), Quaternion.identity);
                float L = StationNames.PaddleLength(i);
                int key = Mathf.RoundToInt(L * 1000f);
                Mesh pm;
                if (!paddleMesh.TryGetValue(key, out pm))
                {
                    var pb = new MB("GatePaddle_" + key);
                    pb.BoxMM(V3(-0.008f, -0.18f, -(L - StationNames.PaddleShowOpen)), V3(0.008f, 0.18f, StationNames.PaddleShowOpen), "GateFlap");
                    pm = SaveMesh(pb.ToMesh("Station_GatePaddle_" + key, false), "Station_GatePaddle_" + key);
                    paddleMesh[key] = pm;
                }
                foreach (var f in new[] { new { n = StationNames.FlapIn, x = gx0 + 0.50f }, new { n = StationNames.FlapOut, x = gx1 - 0.50f } })
                {
                    var flap = Anchor(lane, f.n, V3(f.x, DeckY + 0.72f, lz), Quaternion.identity);
                    Paddle(flap, StationNames.PaddleL, V3(f.x, DeckY + 0.72f, zl), Quaternion.identity, pm);
                    Paddle(flap, StationNames.PaddleR, V3(f.x, DeckY + 0.72f, zr), Yaw(180f), pm);
                }
                // readers: IC pad on the cabinet to the walker's right (entering +x: the -z cabinet; leaving -x: the +z cabinet)
                Anchor(lane, StationNames.ReaderIn, V3(gx0 + 0.30f, DeckY + H + 0.012f, zmL), Quaternion.identity);
                Anchor(lane, StationNames.ReaderOut, V3(gx1 - 0.30f, DeckY + H + 0.012f, zmR), Quaternion.identity);
                // displays (0.16 x 0.06, tilted 30 deg up towards the walker) next to the readers, with a dark housing
                var fIn = new Vector3(Mathf.Cos(tilt), -Mathf.Sin(tilt), 0f); var fOut = new Vector3(-Mathf.Cos(tilt), -Mathf.Sin(tilt), 0f);
                var rIn = Quaternion.LookRotation(fIn, Vector3.up); var rOut = Quaternion.LookRotation(fOut, Vector3.up);
                var dIn = V3(gx0 + 0.58f, DeckY + H + 0.05f, zmL); var dOut = V3(gx1 - 0.58f, DeckY + H + 0.05f, zmR);
                mb.Box(dIn + fIn * 0.022f, V3(0.2f, 0.09f, 0.04f), rIn, "MachineDark");
                mb.Box(dOut + fOut * 0.022f, V3(0.2f, 0.09f, 0.04f), rOut, "MachineDark");
                mb.BoxMM(V3(dIn.x - 0.03f, DeckY + H, zmL - 0.03f), V3(dIn.x + 0.03f, dIn.y - 0.02f, zmL + 0.03f), "MachineDark");
                mb.BoxMM(V3(dOut.x - 0.03f, DeckY + H, zmR - 0.03f), V3(dOut.x + 0.03f, dOut.y - 0.02f, zmR + 0.03f), "MachineDark");
                ScreenQuad(lane, StationNames.DisplayIn, dIn, rIn, 0.16f, 0.06f, "Gate_Lane" + i + "_DisplayIn", new Color(0.02f, 0.02f, 0.03f), GateIdle);
                ScreenQuad(lane, StationNames.DisplayOut, dOut, rOut, 0.16f, 0.06f, "Gate_Lane" + i + "_DisplayOut", new Color(0.02f, 0.02f, 0.03f), GateIdle);
                // lamps on the cabinet end faces (In: west face of the -z cabinet; Out: east face of the +z cabinet)
                ScreenQuad(lane, StationNames.LampIn, V3(gx0 - 0.012f, DeckY + H - 0.08f, Mathf.Min(zmL + 0.06f, zl - 0.04f)), Quaternion.LookRotation(Vector3.right), 0.06f, 0.06f,
                           "Gate_Lane" + i + "_LampIn", new Color(0.25f, 0.25f, 0.27f), Color.black);
                ScreenQuad(lane, StationNames.LampOut, V3(gx1 + 0.012f, DeckY + H - 0.08f, Mathf.Max(zmR - 0.06f, zr + 0.04f)), Quaternion.LookRotation(Vector3.left), 0.06f, 0.06f,
                           "Gate_Lane" + i + "_LampOut", new Color(0.25f, 0.25f, 0.27f), Color.black);
                // the lane blocker (enabled as built; the runtime opens / closes it)
                Col(lane, StationNames.Blocker, V3((gx0 + gx1) * 0.5f, DeckY + 0.9f, (zl + zr) * 0.5f), V3(RailLayout.GateLength, 1.8f, (zr - zl) + 2f * (RailLayout.CabinetWidth * 0.5f - Cfg.CabinetColliderWidth * 0.5f) + 0.02f), Quaternion.identity);
            }
            Emit(mb, parent);
            Log("gate line x " + F2(gx0) + ".." + F2(gx1) + ": " + lanes + " lanes (Gates/Lane0.." + (lanes - 1) + "), " + cab.Length + " cabinets, paddle travel " +
                F2(StationNames.PaddleTravel(0)) + " / wide " + F2(StationNames.PaddleTravel(lanes - 1)) + " m");
        }

        static readonly Color GateIdle = new Color(0.03f, 0.07f, 0.15f);               // a display that waits: dark blue, not black (IN-8)

        /// <summary>What shows that a gate is switched on (IN-8): a green arrow on the end face the walker comes to and the ring round the card
        /// reader. atX0 / atX1: whether the cabinet serves a lane at that end (at both stations the lane on its +z side at gx0, on its -z side at gx1).</summary>
        static void GateMarks(MB mb, float gx0, float gx1, float zm, bool atX0, bool atX1)
        {
            float H = RailLayout.CabinetHeight; Quaternion west = Quaternion.LookRotation(Vector3.right), east = Quaternion.LookRotation(Vector3.left);
            if (atX0)
            {
                ArtQuad(mb, V3(gx0 - 0.004f, DeckY + H - 0.27f, zm), west, Vector3.zero, "gate_go");
                ArtQuad(mb, V3(gx0 + 0.30f, DeckY + H + 0.014f, zm), Quaternion.LookRotation(Vector3.down, Vector3.right), Vector3.zero, "gate_reader");
            }
            if (atX1)
            {
                ArtQuad(mb, V3(gx1 + 0.004f, DeckY + H - 0.27f, zm), east, Vector3.zero, "gate_go");
                ArtQuad(mb, V3(gx1 - 0.30f, DeckY + H + 0.014f, zm), Quaternion.LookRotation(Vector3.down, Vector3.left), Vector3.zero, "gate_reader");
            }
        }

        static void Paddle(Transform flap, string name, Vector3 pos, Quaternion rot, Mesh mesh)
        {
            var t = Anchor(flap, name, pos, rot);
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = t.gameObject.AddComponent<MeshRenderer>();
            r.sharedMaterial = M("GateFlap");
            r.receiveGI = ReceiveGI.LightProbes;
            UnityEditor.GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
            s_renderers++;
        }

        // ================================================================== ticket machines, fare adjustment, staff window anchors

        static void BuildMachines(Transform geo)
        {
            var parent = Node(geo, "Machines").transform;
            var mb = new MB("Machines");
            var tmRoot = Node(s_station, StationNames.TicketMachines).transform;
            float depth = RailLayout.GateLineX - RailLayout.TicketMachine0.x;          // front face to the office wall
            var rTm = Quaternion.LookRotation(Vector3.right);                          // the user faces +x (machine front faces -x)
            for (int i = 0; i < 3; i++)
            {
                var p = RailLayout.TicketMachine0 + V3(0f, 0f, i * RailLayout.TicketMachinePitch);
                var root = Anchor(tmRoot, "Machine" + i, p, rTm);
                MachineBody(mb, root, p, rTm, depth, "ticket_machine", "TicketMachine_" + i, i == 1 ? "tm_broken" : i == 2 ? "tm_sleep" : null);
            }
            // fare chart above the bank (research §1: "a fare chart hangs above")
            var fc = SignSize("fare_chart");
            float midZ = RailLayout.TicketMachine0.z + RailLayout.TicketMachinePitch;
            float fy = Mathf.Min(DeckY + 2.0f + fc.y * 0.5f, CeilY - 0.08f - fc.y * 0.5f);
            mb.BoxMM(V3(RailLayout.GateLineX - 0.03f, fy - fc.y * 0.5f - 0.04f, midZ - fc.x * 0.5f - 0.04f), V3(RailLayout.GateLineX, fy + fc.y * 0.5f + 0.04f, midZ + fc.x * 0.5f + 0.04f), "SignPlate", FXN | FYN | FYP | FZN | FZP);
            SignWall("fare_chart", V3(RailLayout.GateLineX - 0.032f, fy, midZ), Vector3.left);

            // fare adjustment machine (paid side, faces +x: the user faces -x)
            var rFa = Quaternion.LookRotation(Vector3.left);
            var faP = RailLayout.FareAdjust;
            var fa = Anchor(s_station, StationNames.FareAdjust, faP, rFa);
            MachineBody(mb, fa, faP, rFa, faP.x - RailLayout.GateX1, "fare_adjust", "FareAdjust");

            // staff window: Use on the free side, UsePaid on the paid side (in front of the booth glass), "staff" signs above
            var sw = Anchor(s_station, StationNames.StaffWindow, RailLayout.StaffWindow, Quaternion.identity);
            float cz = (BoothZ0 + BoothZ1) * 0.5f;
            var u = Anchor(sw, StationNames.Use, V3(RailLayout.GateLineX - 0.1f, DeckY + 1.5f, cz), Quaternion.LookRotation(Vector3.right)).gameObject.AddComponent<BoxCollider>();
            u.size = V3(BoothZ1 - BoothZ0 - 0.5f, 1.2f, 0.12f); s_colliders++;
            u = Anchor(sw, StationNames.UsePaid, V3(RailLayout.GateX1 + 0.1f, DeckY + 1.5f, cz), Quaternion.LookRotation(Vector3.left)).gameObject.AddComponent<BoxCollider>();
            u.size = V3(BoothZ1 - BoothZ0 - 0.5f, 1.2f, 0.12f); s_colliders++;
            if (HasSign("intercom"))
            {
                SignWall("intercom", V3(RailLayout.GateLineX - 0.003f, DeckY + 0.8f, BoothZ1 - 0.6f), Vector3.left);
                SignWall("intercom", V3(RailLayout.GateX1 + 0.003f, DeckY + 0.8f, BoothZ1 - 0.6f), Vector3.right);
            }
            SignWall("staff", V3(RailLayout.GateLineX - 0.002f, DeckY + 2.42f, cz), Vector3.left);
            SignWall("staff", V3(RailLayout.GateX1 + 0.002f, DeckY + 2.42f, cz), Vector3.right);
            Emit(mb, parent);
            Log("machines: 3 ticket machines from " + Vs(RailLayout.TicketMachine0) + " (pitch " + F2(RailLayout.TicketMachinePitch) + "), fare adjustment at " + Vs(faP) +
                ", staff window at " + Vs(RailLayout.StaffWindow));
        }

        /// <summary>Machine body in the root's frame (front face at local z 0, body to local z = depth), Screen 0.45 x 0.35, Use collider, label.
        /// `closed` = the page of a machine that nobody can use (tm_broken, tm_sleep): no Screen, no light, dead money panel (critic 20, FR-488).</summary>
        static void MachineBody(MB mb, Transform root, Vector3 p, Quaternion r, float depth, string labelId, string screenMat, string closed = null)
        {
            LBox(mb, p, r, V3(0f, 0.925f, depth * 0.5f), V3(0.95f, 1.85f, depth), "MachineBody");
            // a lit touch page round the game's own Screen, the slots for notes, coins and cards under it, a white shelf (IN-8)
            bool on = closed == null; string page = !on ? closed : labelId == "fare_adjust" ? "fa_page" : "tm_page"; var ps = ArtSize(page);
            LBox(mb, p, r, V3(0f, 1.102f, -0.008f), V3(ps.x + 0.06f, ps.y + 0.06f, 0.016f), "MachineDark", FAll & ~FZP);
            ArtQuad(mb, p, r, V3(0f, 1.102f, -0.018f), page);
            ArtQuad(mb, p, r, V3(0f, 0.60f, -0.004f), on ? "tm_money" : "tm_money_off");
            MachineFront(mb, p, r, ps); RBox(mb, p, r, V3(0f, 0.775f, -0.05f), V3(0.84f, 0.028f, 0.10f), 0.008f, "EdgeWhite", FAll & ~FZP);
            if (on) AddGlow(root.name, p, r, V3(0f, 1.10f, -0.07f), ps.x, ps.y, Cfg.ScreenGlow, 20f);
            LBox(mb, p, r, V3(0f, 1.72f, -0.008f), V3(0.92f, 0.26f, 0.016f), "SignPlate");          // header
            if (on) ScreenQuad(root, StationNames.Screen, p + r * V3(0f, 1.12f, -0.022f), r, 0.45f, 0.35f, screenMat, new Color(0.03f, 0.05f, 0.08f), new Color(0.03f, 0.08f, 0.18f));
            SignWall(labelId, p + r * V3(0f, 1.72f, -0.018f), r * Vector3.back);
            var use = Anchor(root, StationNames.Use, p + r * V3(0f, 0.925f, depth * 0.5f), r).gameObject.AddComponent<BoxCollider>();
            use.size = V3(0.95f, 1.85f, depth); s_colliders++;
        }

        // ================================================================== departure boards over the gates + concourse signs

        static void BuildConcourseBoards(Transform geo)
        {
            var parent = Node(geo, "ConcourseBoards").transform;
            var mb = new MB("ConcourseBoards");
            var boards = s_station.Find(StationNames.Boards);
            var rF = Quaternion.LookRotation(Vector3.right); var rP = Quaternion.LookRotation(Vector3.left);
            var bf = Anchor(boards, "Free", RailLayout.DepartureBoardFree, rF);
            BoardHousing(mb, RailLayout.DepartureBoardFree, rF, 0.15f, CeilY);
            ScreenQuad(bf, StationNames.Screen, RailLayout.DepartureBoardFree + rF * V3(0f, 0f, -0.004f), rF, 1.6f, 0.48f, "Board_Free");
            var bp = Anchor(boards, "Paid", RailLayout.DepartureBoardPaid, rP);
            BoardHousing(mb, RailLayout.DepartureBoardPaid, rP, 0.15f, CeilY);
            ScreenQuad(bp, StationNames.Screen, RailLayout.DepartureBoardPaid + rP * V3(0f, 0f, -0.004f), rP, 1.6f, 0.48f, "Board_Paid");

            // signs: gates (free side), exits (paid side, over the gates), stairs to the tracks, track signs over the stair heads, exits in the passage
            float hy = CeilY - 0.45f;
            float bz = RailLayout.DepartureBoardFree.z;
            HangingSign(mb, "gates", V3(RailLayout.GateLineX - 0.15f, hy, bz + 2.6f), Vector3.left, CeilY);
            HangingSign(mb, "exit_east", V3(RailLayout.GateX1 + 0.15f, hy, RailLayout.DepartureBoardPaid.z - 2.6f), Vector3.right, CeilY);
            HangingSign(mb, "exit_west", V3(RailLayout.GateX1 + 0.15f, hy, RailLayout.DepartureBoardPaid.z + 2.6f), Vector3.right, CeilY);
            // after the gates (readers walk +x, so -z is on their right): platform 1 stairs to the right (-z), island stairs to the left (+z).
            // signs.json's combined stairs_to_tracks has track 1 on the LEFT, so the per-stair signs are used side by side instead.
            string s1 = SignOr("stairs_track_1", "track_1"), s23 = SignOr("stairs_track_23", "track_2");
            float gsx = RailLayout.GateX1 + 4.5f, half = Mathf.Max(SignSize(s1).x, SignSize(s23).x) * 0.5f + 0.06f;
            HangingSign(mb, s1, V3(gsx, hy, RailLayout.DepartureBoardPaid.z - half), Vector3.left, CeilY);
            HangingSign(mb, s23, V3(gsx, hy, RailLayout.DepartureBoardPaid.z + half), Vector3.left, CeilY);
            float hx = RailLayout.StairTopX - 1.0f;
            float p1z = (RailLayout.StairP1Z.x + RailLayout.StairP1Z.y) * 0.5f, isz = (RailLayout.StairIslandZ.x + RailLayout.StairIslandZ.y) * 0.5f;
            HangingSign(mb, s1, V3(hx, hy, p1z), Vector3.left, CeilY);
            if (HasSign("stairs_track_23")) HangingSign(mb, "stairs_track_23", V3(hx, hy, isz), Vector3.left, CeilY);
            else { HangingSign(mb, "track_2", V3(hx, hy, isz - 0.85f), Vector3.left, CeilY); HangingSign(mb, "track_3", V3(hx, hy, isz + 0.85f), Vector3.left, CeilY); }
            foreach (float z in new[] { -16f, 8f })
                HangingPair(mb, "exit_east", "exit_west", V3(0f, hy, z), Vector3.forward, CeilY);
            Emit(mb, parent);
        }

        // ================================================================== stairs (steps visual only; one ramp collider per flight)

        /// <summary>One flight descending along `dir` from the top-edge centre `top` (a = 0) over `run`, dropping `drop` with n risers.
        /// Tread k spans a in [k t, (k+1) t] at top.y - (k+1) r (the last tread is the lower floor). Ramp collider through the tread centres.
        /// For the lightmap the steps are unrolled into one strip: chart by chart a 30 cm tread had less than one texel (black and grey bands).
        /// `sides`: the outer faces of the steps, only where no wall stands against them.</summary>
        static void Flight(MB mb, Transform cols, string name, Vector3 top, Vector3 dir, float width, float run, float drop, int n, string treadMat, bool sides)
        {
            var side = Vector3.Cross(Vector3.up, dir).normalized;
            float t = run / n, r = drop / n, hw = width * 0.5f;
            System.Func<float, float, float, Vector3> P = (a, s, y) => new Vector3(top.x, y, top.z) + dir * a + side * s;
            System.Func<float, float> under = a => top.y - 0.35f - drop * a / run;
            float far = 200f * ++mb.strips;                                              // each strip lies on its own, off the station
            System.Action<int, System.Func<float, float, float>> unroll = (from, len) =>
            {
                for (int i = from; i < mb.v.Count; i++)
                {
                    var q = mb.v[i] - top; float a = Vector3.Dot(q, dir);
                    mb.unrolled[i] = V3(far, 0f, 0f) + dir * len(a, q.y) + side * Vector3.Dot(q, side);
                }
            };
            for (int k = 0; k < n; k++)
            {
                float a0 = k * t, a1 = (k + 1) * t, h = top.y - (k + 1) * r, l0 = k * (t + r), hy = -(k + 1) * r; int v0 = mb.v.Count;
                mb.QuadN(P(a0, -hw, h), P(a0, hw, h), P(a1, hw, h), P(a1, -hw, h), Vector3.up, treadMat);
                mb.QuadN(P(a0, -hw, h + 0.0025f), P(a0, hw, h + 0.0025f), P(a0 + 0.05f, hw, h + 0.0025f), P(a0 + 0.05f, -hw, h + 0.0025f), Vector3.up, "Skirting");   // nosing
                unroll(v0, (a, y) => l0 + r + a - a0); v0 = mb.v.Count;
                mb.QuadN(P(a0, -hw, h), P(a0, -hw, h + r), P(a0, hw, h + r), P(a0, hw, h), dir, treadMat);
                unroll(v0, (a, y) => l0 + hy + r - y);
                if (!sides) continue;
                mb.QuadN(P(a0, -hw, under(a0)), P(a0, -hw, h), P(a1, -hw, h), P(a1, -hw, under(a1)), -side, "WallWhite");
                mb.QuadN(P(a0, hw, under(a0)), P(a0, hw, h), P(a1, hw, h), P(a1, hw, under(a1)), side, "WallWhite");
            }
            mb.QuadN(P(0f, -hw, under(0f)), P(0f, hw, under(0f)), P(run, hw, under(run)), P(run, -hw, under(run)), Vector3.down, "DeckUnder");
            // ramp: top surface on y(a) = top.y - r/2 - a * drop / run, extended 0.2 m past both ends
            var slope = (dir * run + Vector3.down * drop).normalized;
            var rot = Quaternion.LookRotation(slope, Vector3.up);
            var mid = new Vector3(top.x, top.y - r * 0.5f - drop * 0.5f, top.z) + dir * (run * 0.5f);
            float len = Mathf.Sqrt(run * run + drop * drop) + 0.4f;
            Col(cols, name + "_Ramp", mid - (rot * Vector3.up) * 0.15f, V3(width, 0.3f, len), rot);
            // tactile warning strips at the top and the bottom
            TactilePad(mb, P(-0.6f, -hw, top.y), P(-0.3f, hw, top.y), top.y + 0.004f);
            TactilePad(mb, P(run + 0.3f, -hw, top.y - drop), P(run + 0.6f, hw, top.y - drop), top.y - drop + 0.004f);
        }

        static void TactilePad(MB mb, Vector3 a, Vector3 b, float y)
        {
            float x0 = Mathf.Min(a.x, b.x), x1 = Mathf.Max(a.x, b.x), z0 = Mathf.Min(a.z, b.z), z1 = Mathf.Max(a.z, b.z);
            mb.QuadN(V3(x0, y, z0), V3(x0, y, z1), V3(x1, y, z1), V3(x1, y, z0), Vector3.up, "Tactile");
        }

        /// <summary>Two flights with a landing between; returns the landing height. Handrails on both sides (+ centre rail if wide: solid,
        /// with a thin collider down to the steps, FR 06-11; the side rails sit at the walls and need none).</summary>
        static float StairSet(MB mb, Transform cols, string name, Vector3 top, Vector3 dir, float width, float run, float drop, float landing, float riser, string treadMat, bool sides = true)
        {
            float fr = (run - landing) * 0.5f, fd = drop * 0.5f;
            int n = Mathf.Max(2, Mathf.RoundToInt(fd / riser));
            Flight(mb, cols, name + "_F1", top, dir, width, fr, fd, n, treadMat, sides);
            float ly = top.y - fd;
            var side = Vector3.Cross(Vector3.up, dir).normalized;
            var l0 = new Vector3(top.x, ly, top.z) + dir * fr; var l1 = l0 + dir * landing;
            var c = (l0 + l1) * 0.5f; var sz = new Vector3(Mathf.Abs(dir.x) * landing + Mathf.Abs(side.x) * width, 0.35f, Mathf.Abs(dir.z) * landing + Mathf.Abs(side.z) * width);
            mb.BoxMM(c - new Vector3(sz.x * 0.5f, 0.35f, sz.z * 0.5f), c + new Vector3(sz.x * 0.5f, 0f, sz.z * 0.5f), treadMat, FYP);
            mb.BoxMM(c - new Vector3(sz.x * 0.5f, 0.35f, sz.z * 0.5f), c + new Vector3(sz.x * 0.5f, 0f, sz.z * 0.5f), "DeckUnder", FAll & ~FYP);
            ColMM(cols, name + "_Landing", c - new Vector3(sz.x * 0.5f, 0.35f, sz.z * 0.5f), c + new Vector3(sz.x * 0.5f, 0f, sz.z * 0.5f));
            Flight(mb, cols, name + "_F2", new Vector3(l1.x, ly, l1.z), dir, width, fr, fd, n, treadMat, sides);
            // handrails (0.85 m above the nosing line), wall-mounted at the sides, on posts in the middle when wide
            float r = fd / n;
            var rails = new List<float> { -width * 0.5f + 0.07f, width * 0.5f - 0.07f };
            if (width >= 4f) rails.Add(0f);
            foreach (float s in rails)
            {
                for (int f = 0; f < 2; f++)
                {
                    var a = new Vector3(top.x, top.y - f * fd + 0.85f - r * 0.5f, top.z) + dir * (f * (fr + landing)) + side * s;
                    var b = a + dir * fr + Vector3.down * fd;
                    mb.Beam(a, b, 0.04f, 0.04f, "Stainless");
                    if (Mathf.Abs(s) < 0.01f)
                    {
                        for (float q = 0.6f; q < fr; q += 1.5f)
                        {
                            var pt = a + (b - a) * (q / fr);
                            mb.BoxMM(V3(pt.x - 0.02f, pt.y - 0.85f, pt.z - 0.02f), V3(pt.x + 0.02f, pt.y, pt.z + 0.02f), "Stainless");
                        }
                        float rl = (b - a).magnitude;                       // 0 .. 0.95 m above the ramp, measured upright (h / cos of the slope)
                        Col(cols, name + "_Rail_F" + (f + 1), (a + b) * 0.5f + Vector3.down * 0.375f, V3(0.08f, 0.95f * fr / rl, rl), Quaternion.LookRotation((b - a) / rl, Vector3.up));
                    }
                }
                var la = new Vector3(top.x, ly + 0.85f, top.z) + dir * fr + side * s;
                mb.Beam(la, la + dir * landing, 0.04f, 0.04f, "Stainless");
                if (Mathf.Abs(s) < 0.01f) Col(cols, name + "_Rail_Landing", la + dir * (landing * 0.5f) + Vector3.down * 0.375f, V3(0.08f, 0.95f, landing), Quaternion.LookRotation(dir, Vector3.up));
            }
            return ly;
        }

        static void BuildStairs(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Stairs").transform;
            var sc = Node(cols, "Stairs").transform;
            float run = RailLayout.StairRun, drop = DeckY - PTop;
            int posters = 0;

            // ---- platform stairs: top at StairTopX on the paid concourse, running +x down to the platform (two flights, a landing)
            foreach (bool p1 in new[] { true, false })
            {
                var sz = StairZFor(p1); string nm = p1 ? "Stair_P1" : "Stair_Island";
                float zc = (sz.x + sz.y) * 0.5f, wt = Cfg.StairWallT, w = sz.y - sz.x - 2f * wt, x0 = RailLayout.StairTopX, x1 = StairBottomX;
                var mb = new MB(nm);
                StairSet(mb, sc, nm, V3(x0, DeckY, zc), Vector3.right, w, run, drop, 1.6f, 0.16f, "FloorTile", false); StairDado(mb, V3(x0, DeckY, zc), Vector3.right, w, run, drop, 1.6f);
                // enclosure: side walls from the platform up to a roof line CeilY (top) .. CanopyY (bottom), roof slab, closed underside
                var wallPoly = new List<Vector2> { new Vector2(0f, PTop), new Vector2(run, PTop), new Vector2(run, CanopyY + 0.25f), new Vector2(0f, CeilY + 0.25f) };
                foreach (float s in new[] { -1f, 1f })
                {
                    float zo = s < 0 ? sz.x : sz.y, zi = zo - s * wt;                  // zo = outer face (the RailLayout stair edge)
                    mb.Prism(wallPoly, V3(x0, 0f, 0f), Vector3.right, Vector3.up, Vector3.forward, Mathf.Min(zi, zo), Mathf.Max(zi, zo), "WallWhite");
                    ColMM(sc, nm + "_Wall" + (s < 0 ? "S" : "N"), V3(x0, PTop, Mathf.Min(zi, zo)), V3(x1, CeilY, Mathf.Max(zi, zo)));
                    // "no rushing" poster on the outside face near the bottom
                    SignWall("no_rush", V3(x0 + run - 3f, PTop + 1.5f, zo + s * 0.003f), V3(0f, 0f, s));
                    posters++;
                }
                var rs = (Vector3.right * run + Vector3.down * (CeilY - CanopyY)).normalized;
                var rc = new Vector3(x0 + run * 0.5f, (CeilY + CanopyY) * 0.5f + 0.125f, zc);
                var rr = Quaternion.LookRotation(rs, Vector3.up);
                float rl = Mathf.Sqrt(run * run + (CeilY - CanopyY) * (CeilY - CanopyY));
                mb.Box(rc, V3(w + 2f * wt + 0.3f, 0.25f, rl), rr, "SteelWhite", FAll & ~FYN);
                mb.Box(rc, V3(w + 2f * wt + 0.3f, 0.25f, rl), rr, "Ceiling", FYN);
                mb.BoxMM(V3(x0 - 0.2f, PTop, sz.x), V3(x0, SlabBottom, sz.y), "WallWhite", FXN);
                ColMM(sc, nm + "_Under", V3(x0 - 0.2f, PTop, sz.x), V3(x0 + 0.3f, SlabBottom, sz.y));
                Emit(mb, parent, Lit.Lightmap, Cfg.StairLightmapScale);
            }

            // ---- East exit stairs: from the passage's south end (EastStairTopZ) down -z to the plaza; escalator beside them
            var sx = StreetStairX; float sw = sx.y - sx.x, xc = (sx.x + sx.y) * 0.5f;
            float PX0 = RailLayout.PassageX.x, PX1 = RailLayout.PassageX.y;
            {
                var mb = new MB("Stair_East");
                var eg = new MB("Stair_East_Glass");
                float zt = RailLayout.EastStairTopZ, zb = EastStairBottomZ, rn = RailLayout.EastStairRun, dr = DeckY - RailLayout.PlazaY;
                StairSet(mb, sc, "Stair_East", V3(xc, DeckY, zt), Vector3.back, sw, rn, dr, 1.8f, 0.17f, "FloorTile"); StairDado(mb, V3(xc, DeckY, zt), Vector3.back, sw, rn, dr, 1.8f);
                StreetStairShell(mb, sc, "Stair_East", zt, zb, PX0 - Cfg.WallT, sx.x, sx.y, PX1 + Cfg.WallT);
                StationFront(mb, xc, zb);
                // escalator (visual; blocked by a collider): x sx.y .. PX1, one straight run with flat plates at both ends
                float ex0 = sx.y + 0.2f, ex1 = PX1 - 0.05f, exc = (ex0 + ex1) * 0.5f;
                mb.BoxMM(V3(ex0, DeckY - 0.1f, zt - 1.0f), V3(ex1, DeckY + 0.005f, zt), "EscalatorSteel", FYP);
                mb.BoxMM(V3(ex0, RailLayout.PlazaY - 0.1f, zb), V3(ex1, RailLayout.PlazaY + 0.005f, zb + 1.0f), "EscalatorSteel", FYP);
                var ea = V3(exc, DeckY, zt - 1.0f); var eb = V3(exc, RailLayout.PlazaY, zb + 1.0f);
                var ed = (eb - ea); var er = Quaternion.LookRotation(ed.normalized, Vector3.up);
                mb.Box((ea + eb) * 0.5f + er * V3(0f, -0.4f, 0f), V3(ex1 - ex0, 0.8f, ed.magnitude), er, "EscalatorSteel");
                foreach (float bx in new[] { ex0 + 0.05f, ex1 - 0.05f })
                {
                    var ga = V3(bx, ea.y, ea.z); var gb = V3(bx, eb.y, eb.z);
                    eg.QuadN(ga, ga + Vector3.up * 0.9f, gb + Vector3.up * 0.9f, gb, Vector3.right, "Glass");
                    eg.QuadN(ga, ga + Vector3.up * 0.9f, gb + Vector3.up * 0.9f, gb, Vector3.left, "Glass");
                    mb.Beam(ga + Vector3.up * 0.95f, gb + Vector3.up * 0.95f, 0.08f, 0.05f, "HandrailBlack");
                }
                ColMM(sc, "Escalator_Block", V3(sx.y, RailLayout.PlazaY, zb), V3(PX1 + Cfg.WallT, CeilY, zt));
                Emit(mb, parent, Lit.Lightmap, Cfg.StairLightmapScale);
                Emit(eg, parent, Lit.Probe);
            }
            // ---- West exit stairs: from the passage's north end (WestStairTopZ) down +z to street level (WestExitEdge)
            {
                var mb = new MB("Stair_West");
                float zt = RailLayout.WestStairTopZ, zb = WestStairBottomZ, rn = RailLayout.WestStairRun, dr = DeckY - RailLayout.WestExitEdge.y;
                StairSet(mb, sc, "Stair_West", V3(xc, DeckY, zt), Vector3.forward, sw, rn, dr, 1.8f, 0.17f, "FloorTile"); StairDado(mb, V3(xc, DeckY, zt), Vector3.forward, sw, rn, dr, 1.8f);
                StreetStairShell(mb, sc, "Stair_West", zt, zb, PX0 - Cfg.WallT, sx.x, sx.y, PX1 + Cfg.WallT);
                // landing pad at the bottom and the walls around it (the WestEdge trigger sits here, StationBuilder.Lights.cs)
                float ly = RailLayout.WestExitEdge.y;
                SolidMM(mb, sc, "West_Pad", V3(sx.x - 1.0f, Cfg.GroundY, zb), V3(sx.y + 1.0f, ly, zb + 3.0f), "Paving", FAll & ~FYN);
                ColMM(sc, "West_Bound_N", V3(sx.x - 1.0f, ly, zb + 2.6f), V3(sx.y + 1.0f, ly + 3f, zb + 3.0f));
                ColMM(sc, "West_Bound_W", V3(sx.x - 1.0f, ly, zb), V3(sx.x - 0.6f, ly + 3f, zb + 3.0f));
                ColMM(sc, "West_Bound_E", V3(sx.y + 0.6f, ly, zb), V3(sx.y + 1.0f, ly + 3f, zb + 3.0f));
                Emit(mb, parent, Lit.Lightmap, Cfg.StairLightmapScale);
            }
            Log("stairs: platform stairs x " + F2(RailLayout.StairTopX) + ".." + F2(StairBottomX) + " (P1 z " + F2(RailLayout.StairP1Z.x) + ".." + F2(RailLayout.StairP1Z.y) +
                ", island z " + F2(RailLayout.StairIslandZ.x) + ".." + F2(RailLayout.StairIslandZ.y) + "), East exit z " + F2(RailLayout.EastStairTopZ) + ".." + F2(EastStairBottomZ) +
                " (+ escalator), West exit z " + F2(RailLayout.WestStairTopZ) + ".." + F2(WestStairBottomZ) + "; ramp colliders under every flight; " + posters + " posters");
        }

        /// <summary>The station's name over the East stairs, read from the forecourt (FR 06-13, DECISIONS FR-23): a lit box sign in front of
        /// the roof's low edge on two struts, and a small warm lamp under the eave (its light: "Entrance" in StationBuilder.Lights.cs).</summary>
        static void StationFront(MB mb, float xc, float zb, string sign = "front_iwatsuki", float o = -1f, float lampY = 3.40f, string lamp = "WindowLit")
        {
            var sz = SignSize(sign); var n = V3(0f, 0f, o); System.Action<Vector3, Vector3, string> box = (a, b, mat) => mb.BoxMM(Vector3.Min(a, b), Vector3.Max(a, b), mat);
            float hw = sz.x * 0.5f + 0.06f, y0 = RailLayout.PlazaY + 3.5f, y1 = y0 + sz.y + 0.12f, zf = zb + o * 0.86f;      // the roof ends 0.7 m (Higashi: 0.6 m) past the stair
            box(V3(xc - hw, y0, zf), V3(xc + hw, y1, zf - o * 0.12f), "SignPlate");
            SignWall(sign, V3(xc, (y0 + y1) * 0.5f, zf + o * 0.003f), n);
            AddGlow("Front", V3(xc, (y0 + y1) * 0.5f, zf + o * 0.05f), Quaternion.LookRotation(-n), Vector3.zero, sz.x, sz.y, Cfg.FrontGlow, 40f);
            float zr = zb - o * 0.9f, yr = RailLayout.PlazaY + 3.65f + (CeilY - RailLayout.PlazaY - 3.4f) / RailLayout.EastStairRun * 0.9f + 0.2f;   // into the roof slab
            foreach (float s in new[] { -1f, 1f })
                mb.Beam(V3(xc + s * (hw - 0.5f), y1 - 0.3f, zf - o * 0.1f), V3(xc + s * (hw - 0.5f), yr, zr), 0.07f, 0.07f, "Steel");
            box(V3(xc - 0.3f, RailLayout.PlazaY + lampY, zb + o * 0.42f), V3(xc + 0.3f, RailLayout.PlazaY + lampY + 0.18f, zb + o * 0.18f), lamp);
        }

        /// <summary>Walls and roof of a street stairway between zt (top, at the passage end) and zb (bottom): solid blocks outside the stair
        /// width up to the outer faces (o0 / o1), the roof sloping from the passage ceiling to 3.4 m above the street.</summary>
        static void StreetStairShell(MB mb, Transform sc, string nm, float zt, float zb, float o0, float s0, float s1, float o1)
        {
            float g = Cfg.GroundY, lowTop = RailLayout.PlazaY + 3.4f;
            float za = Mathf.Min(zt, zb), zz = Mathf.Max(zt, zb);
            // side walls as prisms in the (z, y) plane: polygon from the street up to the roof line
            float run = zz - za;
            bool down = zb < zt;                                                 // East: runs -z
            var poly = new List<Vector2>
            {
                new Vector2(0f, g), new Vector2(run, g),
                new Vector2(run, down ? CeilY + 0.25f : lowTop + 0.25f), new Vector2(0f, down ? lowTop + 0.25f : CeilY + 0.25f)
            };
            foreach (var w in new[] { new Vector2(s0 - 0.2f, s0), new Vector2(s1, s1 + 0.2f) })
            {
                mb.Prism(poly, V3(0f, 0f, za), Vector3.forward, Vector3.up, Vector3.right, w.x, w.y, "WallWhite");
                ColMM(sc, nm + "_Wall_" + F2(w.x), V3(w.x, g, za), V3(w.y, CeilY, zz));
            }
            // outer blocks beyond the walls (west block on both stairs; the East stair's escalator side keeps only an outer wall)
            mb.Prism(poly, V3(0f, 0f, za), Vector3.forward, Vector3.up, Vector3.right, o0, s0 - 0.2f, "WallWhite");
            ColMM(sc, nm + "_Block_W", V3(o0, g, za), V3(s0 - 0.2f, CeilY, zz));
            mb.Prism(poly, V3(0f, 0f, za), Vector3.forward, Vector3.up, Vector3.right, o1 - 0.2f, o1, "WallWhite");
            if (!down)
            {
                mb.Prism(poly, V3(0f, 0f, za), Vector3.forward, Vector3.up, Vector3.right, s1 + 0.2f, o1 - 0.2f, "WallWhite");
                ColMM(sc, nm + "_Block_E", V3(s1 + 0.2f, g, za), V3(o1, CeilY, zz));
            }
            // closure under the top of the flight (the void under the stairs is not open towards the area under the passage)
            float ze = down ? zt : zt - 0.2f;
            mb.BoxMM(V3(s0, g, ze), V3(s1, SlabBottom, ze + 0.2f), "WallWhite", down ? FZP : FZN);
            // black lower band on the outer faces (research §1 "Building look")
            mb.BoxMM(V3(o0 - 0.02f, g, za), V3(o0, RailLayout.PlazaY + 1.0f, zz), "WallBand", FXN);
            mb.BoxMM(V3(o1, g, za), V3(o1 + 0.02f, RailLayout.PlazaY + 1.0f, zz), "WallBand", FXP);
            // roof: sloped slab over the whole width, on the walls' own slope and 0.6 m past them (a flatter one left a wedge of sky, FR 06-12)
            float yTop = CeilY + 0.25f, yLow = lowTop + 0.25f;
            var aTop = V3((o0 + o1) * 0.5f, yTop, zt); var aLow = V3((o0 + o1) * 0.5f, yLow - (yTop - yLow) / run * 0.6f, zb + (down ? -0.6f : 0.6f));
            var d = aLow - aTop; var rr = Quaternion.LookRotation(d.normalized, Vector3.up);
            mb.Box((aTop + aLow) * 0.5f + rr * V3(0f, 0.12f, 0f), V3(o1 - o0 + 0.4f, 0.25f, d.magnitude), rr, "RoofTile", FAll & ~FYN);
            mb.Box((aTop + aLow) * 0.5f + rr * V3(0f, 0.12f, 0f), V3(o1 - o0 + 0.4f, 0.25f, d.magnitude), rr, "Ceiling", FYN);
        }
    }
}
