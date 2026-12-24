// StationBuilder.Higashi.Deck.cs  -  Higashi-Iwatsuki (TD-07): the 2F bridge building (paid concourse WEST of the gate line over the island
// and track 2, the free passage from the North exit across track 2 and the island, the east wing over track 1, the south deck), floors,
// ceilings, walls with windows (glass on the south side), a low gabled main roof with gold edges, white walls with thin gold trim lines,
// the closed back rooms and the 1F blocks; the gate line (5 lanes, mirrored: paid side -x), the station office with the 2 ticket machines
// and the fare chart on the free side north of the gates, the fare adjustment machine on the paid side, the staff window booth, the two
// departure boards over the gates, signs; the escalator group, the elevator and stairs B down to the island; the North and South exit
// stairs with escalators. Research higashi_iwatsuki.md §2 (building, gates, exits), §3 (stairs / escalator / elevator), "Proposed game
// layout" (2F tables). CONTRACT "Helper 1" anchors (StationNames, StationNames.Higashi).
using System.Collections.Generic;
using UnityEngine;
using HL = Game.RailLayout.Higashi;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        /// <summary>Gate cabinet z ranges around the Higashi lanes (from RailLayout.Higashi.GateLaneZ / GateLaneWidth, CabinetWidth).</summary>
        static Vector2[] HCabinets
        {
            get
            {
                var z = HL.GateLaneZ; var w = HL.GateLaneWidth; int n = z.Length;
                var c = new Vector2[n + 1];
                c[0] = new Vector2(z[0] - w[0] * 0.5f - RailLayout.CabinetWidth, z[0] - w[0] * 0.5f);
                for (int i = 1; i < n; i++) c[i] = new Vector2(z[i - 1] + w[i - 1] * 0.5f, z[i] - w[i] * 0.5f);
                c[n] = new Vector2(z[n - 1] + w[n - 1] * 0.5f, z[n - 1] + w[n - 1] * 0.5f + RailLayout.CabinetWidth);
                return c;
            }
        }

        /// <summary>The station office on the free side north of the gates (research §2: office and ticket machines just north of the
        /// gate): its south face carries the ticket machines (front faces at TicketMachine0.z, bodies MachineDepth deep).</summary>
        static HRect HOffice { get { float z0 = HL.TicketMachine0.z + HCfg.MachineDepth; return new HRect(HL.PassageX.x, HCfg.OfficeX1, z0, z0 + HCfg.OfficeDepth); } }
        static HRect HElevatorRect { get { return new HRect(HL.ElevatorX.x, HL.ElevatorX.y, HL.ElevatorZ.x, HL.ElevatorZ.y); } }

        /// <summary>Thin gold trim line on an outer wall face (research §2 "Look": white panels with thin gold / orange trim lines).</summary>
        static void HTrim(MB mb, bool alongX, float face, float outward, float a0, float a1, float y)
        {
            float p0 = face, p1 = face + outward * 0.03f;
            BoxAP(mb, alongX, a0, a1, Mathf.Min(p0, p1), Mathf.Max(p0, p1), y, y + 0.06f, "Hi_TrimGold");
        }

        // ================================================================== the bridge building shell

        static void HBuildDeck(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Deck").transform;
            var dc = Node(cols, "Deck").transform;
            float WT = Cfg.WallT, top = CeilY + 0.6f, sill = DeckY + 0.9f, head = CeilY - 0.3f;
            var P = HPaid; var S = HPassage; var E = HEastWing; var D = HSouthDeck;
            float bz0 = HL.StairBZ.x, bz1 = HL.StairBZ.y;
            var shell = new MB("Hi_DeckShell");
            var inner = new MB("Hi_DeckInterior");
            var glass = new MB("Hi_DeckGlass");

            // ---- floors (tile top, concrete underside); the paid floor has the well over stairs B (HWellX0..HWellX1)
            var floors = new List<HRect>
            {
                new HRect(P.x0, HWellX0, P.z0, P.z1), new HRect(HWellX0, HWellX1, P.z0, bz0), new HRect(HWellX0, HWellX1, bz1, P.z1),
                new HRect(HWellX1, P.x1, P.z0, P.z1), S, E, D,
            };
            string[] floorNames = { "Paid_W", "Paid_WellS", "Paid_WellN", "Paid_E", "Passage", "EastWing", "SouthDeck" };
            // one floor renderer per hall: each takes the reflection probe of its hall
            MB fPaid = new MB("Hi_Floor_Paid"), fPass = new MB("Hi_Floor_Passage"), fWing = new MB("Hi_Floor_EastWing"), fDeck = new MB("Hi_Floor_SouthDeck"); var floorOf = new[] { fPaid, fPaid, fPaid, fPaid, fPass, fWing, fDeck };
            for (int i = 0; i < floors.Count; i++)
            {
                var f = floors[i];
                shell.BoxMM(V3(f.x0, SlabBottom, f.z0), V3(f.x1, DeckY, f.z1), "DeckUnder", FYN);
                floorOf[i].BoxMM(V3(f.x0, SlabBottom, f.z0), V3(f.x1, DeckY, f.z1), "FloorTile", FYP);
                ColMM(dc, "Floor_" + floorNames[i], V3(f.x0, SlabBottom, f.z0), V3(f.x1, DeckY, f.z1));
            }
            // slab edges around the well (seen from the stairs)
            inner.QuadN(V3(HWellX0, SlabBottom, bz0), V3(HWellX0, DeckY, bz0), V3(HWellX1, DeckY, bz0), V3(HWellX1, SlabBottom, bz0), Vector3.forward, "DeckUnder");
            inner.QuadN(V3(HWellX0, SlabBottom, bz1), V3(HWellX0, DeckY, bz1), V3(HWellX1, DeckY, bz1), V3(HWellX1, SlabBottom, bz1), Vector3.back, "DeckUnder");
            inner.QuadN(V3(HWellX1, SlabBottom, bz0), V3(HWellX1, DeckY, bz0), V3(HWellX1, DeckY, bz1), V3(HWellX1, SlabBottom, bz1), Vector3.left, "DeckUnder");

            // ---- ceilings, flat roof slabs (up to the eave line) and the low gabled roof over the main block
            foreach (var c in new[] { P, S, E, D })
            {
                inner.QuadN(V3(c.x0, CeilY, c.z0), V3(c.x0, CeilY, c.z1), V3(c.x1, CeilY, c.z1), V3(c.x1, CeilY, c.z0), Vector3.down, "Ceiling");
                shell.BoxMM(V3(c.x0 - WT, CeilY, c.z0 - WT), V3(c.x1 + WT, top, c.z1 + WT), "WallWhite", FYP);
            }
            float pitch = Mathf.Tan(15f * Mathf.Deg2Rad);
            float rw0 = P.z0 - WT - 0.5f, rw1 = HCfg.MainBlockZ1 + 0.5f, rl0 = P.x0 - WT - 0.5f, rl1 = S.x1 + WT + 0.5f;
            Roof(shell, false, rw0, rw1, rl0, rl1, top, pitch);
            shell.BoxMM(V3(rl0, top - 0.02f, rw0 - 0.06f), V3(rl1, top + 0.12f, rw0), "Hi_TrimGold");          // gold eaves (research §2 "Look")
            shell.BoxMM(V3(rl0, top - 0.02f, rw1), V3(rl1, top + 0.12f, rw1 + 0.06f), "Hi_TrimGold");

            // ---- walls (from the slab underside; windows: sill DeckY + 0.9, head CeilY - 0.3; the south side is glass)
            var opsPW = Windows(P.z0, P.z1, 3f, 2f, sill, head, new Vector2(HEscZ0 - 0.4f, HEscZ1 + 0.4f));
            opsPW.Add(new Op(HEscZ0, HEscZ1, SlabBottom, CeilY, false));                                   // escalator group head
            Wall(shell, glass, dc, "Wall_PaidW", false, P.x0 - WT, P.x0, P.z0 - WT, P.z1 + WT, SlabBottom, top, "WallWhite", opsPW, 1);
            Wall(shell, glass, dc, "Wall_PaidS", true, P.z0 - WT, P.z0, P.x0 - WT, S.x0, SlabBottom, top, "WallWhite", Windows(P.x0, HL.GateLineX - 1f, 3f, 2f, sill, head), 1);
            Wall(shell, glass, dc, "Wall_PaidN", true, P.z1, P.z1 + WT, P.x0 - WT, S.x0, SlabBottom, top, "WallWhite", null, -1);
            Wall(shell, glass, dc, "Wall_PassageW_S", false, S.x0 - WT, S.x0, S.z0 - WT, P.z0 - WT, SlabBottom, top, "WallWhite", Windows(S.z0, P.z0 - WT, 3f, 2f, sill, head), 1);
            Wall(shell, glass, dc, "Wall_PassageW_N", false, S.x0 - WT, S.x0, P.z1, S.z1 + WT, SlabBottom, top, "WallWhite", null, 1);
            Wall(shell, glass, dc, "Wall_PassageE", false, S.x1, S.x1 + WT, E.z1, S.z1 + WT, SlabBottom, top, "WallWhite", Windows(E.z1 + WT, S.z1, 3f, 2f, sill, head), -1);
            Wall(shell, glass, dc, "Wall_PassageN", true, S.z1, S.z1 + WT, S.x0 - WT, S.x1 + WT, SlabBottom, top, "WallWhite",
                 new List<Op> { new Op(HL.NorthStairX.x, HL.NorthStairX.y, SlabBottom, CeilY, false) }, -1);
            Wall(shell, glass, dc, "Wall_WingS", true, S.z0 - WT, S.z0, S.x0 - WT, D.x0 - WT, SlabBottom, top, "WallWhite",
                 Windows(S.x0, D.x0 - WT, 2.5f, 2.2f, DeckY + 0.25f, CeilY - 0.2f), 1);
            Wall(shell, glass, dc, "Wall_WingN", true, E.z1, E.z1 + WT, S.x1, E.x1 + WT, SlabBottom, top, "WallWhite", Windows(S.x1 + WT, E.x1, 3f, 2f, sill, head), -1);
            Wall(shell, glass, dc, "Wall_East", false, E.x1, E.x1 + WT, D.z0 - WT, E.z1 + WT, SlabBottom, top, "WallWhite", Windows(D.z0, E.z1, 3f, 2f, sill, head), -1);
            Wall(shell, glass, dc, "Wall_DeckW", false, D.x0 - WT, D.x0, D.z0 - WT, S.z0, SlabBottom, top, "WallWhite",
                 Windows(D.z0, S.z0 - WT, 2.5f, 2.2f, DeckY + 0.25f, CeilY - 0.2f), 1);
            Wall(shell, glass, dc, "Wall_DeckS", true, D.z0 - WT, D.z0, D.x0, D.x1, SlabBottom, top, "WallWhite",
                 new List<Op> { new Op(HL.SouthStairX.x, HL.SouthStairX.y, SlabBottom, CeilY, false) }, 1);

            // ---- closed back rooms (office, toilets; research "Proposed game layout": main block / north annex) and the 1F blocks
            float bx0 = HCfg.BackRoomsX0;
            shell.BoxMM(V3(bx0, SlabBottom, P.z1 + WT), V3(S.x0 - WT, top, S.z1 + WT), "WallWhite", FXN | FZP | FYP);
            shell.BoxMM(V3(bx0, SlabBottom, P.z1 + WT), V3(S.x0 - WT, top, HCfg.Ground1FZ0), "DeckUnder", FYN);
            for (float x = bx0 + 1.5f; x + 1.6f < S.x0; x += 3.5f) FacadeWindow(shell, x, x + 1.6f, sill, head, S.z1 + WT);      // staff rooms, some with light
            var g1 = new HRect(bx0, S.x1 + WT, HCfg.Ground1FZ0, S.z1 + WT);
            shell.BoxMM(V3(g1.x0, Cfg.GroundY, g1.z0), V3(g1.x1, SlabBottom, g1.z1), "WallWhite", FXN | FXP | FZN | FZP);
            for (float x = g1.x0 + 1.2f; x + 2f < HL.NorthStairX.x - 2.5f; x += 4f)
                FacadeWindow(shell, x, x + 2f, 1.0f, 2.6f, g1.z1);
            var g2 = new HRect(D.x0, D.x1 + WT, D.z0 - WT, HCfg.SouthBlockZ1);                               // public toilets under the south deck
            SolidMM(shell, dc, "SouthBlock", V3(g2.x0, Cfg.GroundY, g2.z0), V3(g2.x1, SlabBottom, g2.z1), "WallWhite", FXN | FXP | FZN | FZP);
            foreach (float z in new[] { g2.z0 + 1.5f, g2.z0 + 3.4f })
            {
                shell.BoxMM(V3(g2.x0 - 0.04f, RailLayout.PlazaY, z - 0.05f), V3(g2.x0, RailLayout.PlazaY + 2.2f, z + 1.05f), "Skirting", FXN);
                shell.BoxMM(V3(g2.x0 - 0.05f, RailLayout.PlazaY, z), V3(g2.x0, RailLayout.PlazaY + 2.1f, z + 1.0f), "DoorPanel", FXN | FZN | FZP);
            }
            // pilotis under the south deck north of the block, deck support columns at ground level (outside the line fences)
            var pil = new List<Vector2> { new Vector2(D.x0 + 0.4f, -11.0f), new Vector2(D.x1 - 0.2f, -11.0f) };
            foreach (float x in new[] { 25.5f, 31f, 38f, 44f }) pil.Add(new Vector2(x, S.z0 + 0.05f));
            foreach (var p in pil)
                SolidMM(shell, dc, "Pillar_" + F2(p.x) + "_" + F2(p.y), V3(p.x - 0.35f, Cfg.GroundY, p.y - 0.35f), V3(p.x + 0.35f, SlabBottom, p.y + 0.35f), "DeckUnder", FXN | FXP | FZN | FZP);
            shell.BoxMM(V3(P.x0 + 0.2f, Cfg.GroundY, HL.FenceZ + 0.1f), V3(P.x0 + 0.9f, SlabBottom, HL.FenceZ + 0.8f), "DeckUnder", FXN | FXP | FZN | FZP);
            // elevator towers of the two exits (research §2: stairs + escalator + elevator at each exit)
            var elevs = new[] { new HRect(HL.NorthStairX.x - 2.6f, HL.NorthStairX.x - 0.25f, S.z1 + WT, S.z1 + WT + 2.4f),
                                new HRect(HL.SouthStairX.y + 0.25f, D.x1 + WT, D.z0 - WT - 2.2f, D.z0 - WT) };
            for (int i = 0; i < elevs.Length; i++)
            {
                var r = elevs[i];
                SolidMM(shell, dc, "ExitElevator_" + i, V3(r.x0, Cfg.GroundY, r.z0), V3(r.x1, top, r.z1), "WallWhite", FNoBottom);
                float dzF = i == 0 ? r.z1 : r.z0, dir = i == 0 ? 1f : -1f;
                shell.BoxMM(V3(r.Cx - 0.55f, RailLayout.PlazaY, Mathf.Min(dzF, dzF + dir * 0.04f)), V3(r.Cx + 0.55f, RailLayout.PlazaY + 2.1f, Mathf.Max(dzF, dzF + dir * 0.04f)), "Stainless", i == 0 ? FZP : FZN);
            }

            // ---- gold trim lines on the outer faces
            var trims = new[]
            {
                new { ax = false, f = P.x0 - WT, o = -1f, a0 = P.z0 - WT, a1 = P.z1 + WT }, new { ax = true, f = P.z0 - WT, o = -1f, a0 = P.x0 - WT, a1 = S.x0 },
                new { ax = true, f = S.z0 - WT, o = -1f, a0 = S.x0 - WT, a1 = D.x0 - WT }, new { ax = false, f = D.x0 - WT, o = -1f, a0 = D.z0 - WT, a1 = S.z0 - WT },
                new { ax = true, f = D.z0 - WT, o = -1f, a0 = D.x0 - WT, a1 = D.x1 + WT }, new { ax = false, f = E.x1 + WT, o = 1f, a0 = D.z0 - WT, a1 = E.z1 + WT },
                new { ax = true, f = E.z1 + WT, o = 1f, a0 = S.x1 + WT, a1 = E.x1 + WT }, new { ax = false, f = S.x1 + WT, o = 1f, a0 = E.z1 + WT, a1 = S.z1 + WT },
                new { ax = true, f = S.z1 + WT, o = 1f, a0 = bx0, a1 = S.x1 + WT }, new { ax = false, f = bx0, o = -1f, a0 = P.z1 + WT, a1 = S.z1 + WT },
                new { ax = true, f = P.z1 + WT, o = 1f, a0 = P.x0 - WT, a1 = bx0 },
            };
            foreach (var t in trims) foreach (float y in new[] { SlabBottom + 0.35f, top - 0.35f }) HTrim(shell, t.ax, t.f, t.o, t.a0, t.a1, y);

            // ---- gate-line partitions (paid side -x), the staff window booth
            var cab = HCabinets;
            float gx0 = HL.GateLineX, gx1 = HL.GateX1;
            SolidMM(inner, dc, "Partition_S", V3(gx0, DeckY, P.z0), V3(gx1, CeilY, cab[0].x), "WallInner", FAll & ~FYN & ~FYP);
            SolidMM(inner, dc, "Partition_Booth_S", V3(gx0, DeckY, cab[cab.Length - 1].y), V3(gx1, CeilY, HBoothZ0), "WallInner", FAll & ~FYN & ~FYP);
            SolidMM(inner, dc, "Partition_N", V3(gx0, DeckY, HBoothZ1), V3(gx1, CeilY, P.z1), "WallInner", FAll & ~FYN & ~FYP);
            HBuildBooth(inner, glass, dc);
            inner.BoxMM(V3(gx0 - 0.01f, DeckY, P.z0), V3(gx0, DeckY + 0.1f, cab[0].x), "Skirting", FXN);
            inner.BoxMM(V3(gx1, DeckY, P.z0), V3(gx1 + 0.01f, DeckY + 0.1f, cab[0].x), "Skirting", FXP);
            inner.BoxMM(V3(gx0 - 0.01f, DeckY, HBoothZ1), V3(gx0, DeckY + 0.1f, P.z1), "Skirting", FXN);
            inner.BoxMM(V3(gx1, DeckY, HBoothZ1), V3(gx1 + 0.01f, DeckY + 0.1f, P.z1), "Skirting", FXP);

            // ---- the station office (free side, north of the gates; the ticket machines stand on its south face, StationBuilder.HBuildMachines)
            var off = HOffice;
            SolidMM(inner, dc, "Office", V3(off.x0, DeckY, off.z0), V3(off.x1, CeilY, off.z1), "WallInner", FZN | FXP | FZP);
            inner.BoxMM(V3(off.x1, DeckY + 1.0f, off.z0 + 0.5f), V3(off.x1 + 0.02f, DeckY + 2.2f, off.z1 - 0.5f), "GlassDark", FXP);
            inner.BoxMM(V3(off.x0 + 1.0f, DeckY, off.z1), V3(off.x0 + 2.0f, DeckY + 2.1f, off.z1 + 0.04f), "DoorPanel", FZP | FXN | FXP);
            inner.BoxMM(V3(off.x0, DeckY, off.z0 - 0.01f), V3(off.x1, DeckY + 0.1f, off.z0), "Skirting", FZN);

            // ---- paid-side props: toilet doors and coin lockers on the north wall (research §2: toilets inside the gates, coin lockers)
            foreach (float tx in new[] { P.x0 + 2.0f, P.x0 + 4.2f, P.x0 + 6.4f })
            {
                inner.BoxMM(V3(tx - 0.05f, DeckY, P.z1 - 0.04f), V3(tx + 1.05f, DeckY + 2.2f, P.z1), "Skirting", FZN);
                inner.BoxMM(V3(tx, DeckY, P.z1 - 0.05f), V3(tx + 1.0f, DeckY + 2.1f, P.z1), "DoorPanel", FZN | FXN | FXP);
            }
            float lx0 = P.x0 + 13f;
            inner.BoxMM(V3(lx0, DeckY, P.z1 - 0.5f), V3(lx0 + 3.0f, DeckY + 1.8f, P.z1), "Locker");
            for (int i = 1; i < 6; i++) inner.BoxMM(V3(lx0 + i * 0.5f - 0.005f, DeckY + 0.05f, P.z1 - 0.505f), V3(lx0 + i * 0.5f + 0.005f, DeckY + 1.75f, P.z1 - 0.5f), "MachineDark", FZN);
            for (int j = 1; j < 4; j++) inner.BoxMM(V3(lx0 + 0.02f, DeckY + j * 0.45f - 0.005f, P.z1 - 0.505f), V3(lx0 + 2.98f, DeckY + j * 0.45f + 0.005f, P.z1 - 0.5f), "MachineDark", FZN);
            ColMM(dc, "Lockers", V3(lx0, DeckY, P.z1 - 0.5f), V3(lx0 + 3.0f, DeckY + 1.8f, P.z1));

            // ---- the elevator shaft on 2F (doors face +x, research "Proposed game layout"); the platform part is in HBuildStairs
            var el = HElevatorRect;
            SolidMM(inner, dc, "Elevator_2F", V3(el.x0, DeckY, el.z0), V3(el.x1, CeilY, el.z1), "WallInner", FAll & ~FYN & ~FYP);
            inner.BoxMM(V3(el.x1, DeckY, el.Cz - 0.65f), V3(el.x1 + 0.03f, DeckY + 2.25f, el.Cz + 0.65f), "Skirting", FXP);
            inner.BoxMM(V3(el.x1, DeckY, el.Cz - 0.55f), V3(el.x1 + 0.04f, DeckY + 2.1f, el.Cz - 0.005f), "Stainless", FXP);
            inner.BoxMM(V3(el.x1, DeckY, el.Cz + 0.005f), V3(el.x1 + 0.04f, DeckY + 2.1f, el.Cz + 0.55f), "Stainless", FXP);

            // ---- glass balustrade round the well over stairs B (open towards the stair top at HWellX0)
            float bh = 1.1f;
            foreach (var side in new[] { new { z = bz0 - 0.03f, n = Vector3.back }, new { z = bz1 + 0.03f, n = Vector3.forward } })
            {
                glass.QuadN(V3(HWellX0, DeckY, side.z), V3(HWellX0, DeckY + bh, side.z), V3(HWellX1, DeckY + bh, side.z), V3(HWellX1, DeckY, side.z), side.n, "Glass");
                glass.QuadN(V3(HWellX0, DeckY, side.z), V3(HWellX0, DeckY + bh, side.z), V3(HWellX1, DeckY + bh, side.z), V3(HWellX1, DeckY, side.z), -side.n, "Glass");
                inner.BoxMM(V3(HWellX0, DeckY + bh, side.z - 0.03f), V3(HWellX1 + 0.03f, DeckY + bh + 0.05f, side.z + 0.03f), "Stainless");
                inner.BoxMM(V3(HWellX0, DeckY, side.z - 0.04f), V3(HWellX1, DeckY + 0.1f, side.z + 0.04f), "Skirting");
                ColMM(dc, "WellRail_" + (side.z < 0f ? "S" : "N"), V3(HWellX0, DeckY, side.z - 0.05f), V3(HWellX1 + 0.05f, DeckY + 1.2f, side.z + 0.05f));
            }
            {
                float x = HWellX1 + 0.03f;
                glass.QuadN(V3(x, DeckY, bz0), V3(x, DeckY + bh, bz0), V3(x, DeckY + bh, bz1), V3(x, DeckY, bz1), Vector3.right, "Glass");
                glass.QuadN(V3(x, DeckY, bz0), V3(x, DeckY + bh, bz0), V3(x, DeckY + bh, bz1), V3(x, DeckY, bz1), Vector3.left, "Glass");
                inner.BoxMM(V3(x - 0.03f, DeckY + bh, bz0 - 0.03f), V3(x + 0.03f, DeckY + bh + 0.05f, bz1 + 0.03f), "Stainless");
                ColMM(dc, "WellRail_E", V3(x - 0.05f, DeckY, bz0 - 0.05f), V3(x + 0.05f, DeckY + 1.2f, bz1 + 0.05f));
            }

            // ---- ceiling lights (StationBuilder.Furniture.cs; their area lights: HBuildLights)
            CeilingPanels(inner, HConcoursePanels());

            // ---- tactile guide lines: North exit - passage - east wing - South exit, and to the wide gate lane, on to the elevator
            float gyd = DeckY + 0.003f, wz = HL.GateLaneZ[HL.GateLaneZ.Length - 1], gx = HCfg.GuideX;
            GuideStrip(inner, V3(gx, gyd, S.z1 - 0.6f), V3(gx, gyd, E.Cz));
            GuideStrip(inner, V3(gx, gyd + 0.0005f, E.Cz), V3(D.Cx, gyd + 0.0005f, E.Cz));
            GuideStrip(inner, V3(D.Cx, gyd, E.Cz), V3(D.Cx, gyd, D.z0 + 0.6f));
            GuideStrip(inner, V3(gx, gyd + 0.0005f, wz), V3(gx1 + 0.4f, gyd + 0.0005f, wz));
            GuideStrip(inner, V3(gx0 - 0.4f, gyd, wz), V3(el.x1 + 0.6f, gyd, wz));

            Emit(shell, parent);
            Emit(inner, parent);
            foreach (var m in new[] { fPaid, fPass, fWing, fDeck }) Emit(m, parent, Lit.Lightmap, Cfg.FloorLightmapScale);
            Emit(glass, parent, Lit.Probe);
            Log("deck: paid x " + F2(P.x0) + ".." + F2(P.x1) + " z " + F2(P.z0) + ".." + F2(P.z1) + " (well x " + F2(HWellX0) + ".." + F2(HWellX1) + "), passage x " + F2(S.x0) + ".." + F2(S.x1) +
                " z " + F2(S.z0) + ".." + F2(S.z1) + ", east wing x " + F2(E.x0) + ".." + F2(E.x1) + ", south deck z " + F2(D.z0) + ".." + F2(D.z1) + "; floor " + F2(DeckY) + ", ceiling " + F2(CeilY));
        }

        // ================================================================== staff window booth (same as Iwatsuki's, Higashi positions)

        static void HBuildBooth(MB inner, MB glass, Transform dc)
        {
            float gx0 = HL.GateLineX, gx1 = HL.GateX1, z0 = HBoothZ0, z1 = HBoothZ1, t = 0.12f;
            float g0 = DeckY + 1.0f, g1 = DeckY + 2.2f;
            var winOps = new List<Op> { new Op(z0 + 0.25f, z1 - 0.25f, g0, g1, true) };
            Wall(inner, glass, null, "BoothW", false, gx0, gx0 + t, z0, z1, DeckY, CeilY, "WallInner", winOps);
            Wall(inner, glass, null, "BoothE", false, gx1 - t, gx1, z0, z1, DeckY, CeilY, "WallInner", winOps);
            inner.BoxMM(V3(gx0 + t, DeckY, z0), V3(gx1 - t, CeilY, z0 + t), "WallInner", FZP);
            inner.BoxMM(V3(gx0 + t, DeckY, z1 - t), V3(gx1 - t, CeilY, z1), "WallInner", FZN);
            inner.QuadN(V3(gx0 + t, DeckY + 2.6f, z0 + t), V3(gx0 + t, DeckY + 2.6f, z1 - t), V3(gx1 - t, DeckY + 2.6f, z1 - t), V3(gx1 - t, DeckY + 2.6f, z0 + t), Vector3.down, "Ceiling");
            inner.BoxMM(V3(gx0 + t, DeckY, z0 + t), V3(gx0 + t + 0.5f, DeckY + 0.75f, z1 - t), "Desk");
            inner.BoxMM(V3(gx1 - t - 0.5f, DeckY, z0 + t), V3(gx1 - t, DeckY + 0.75f, z1 - t), "Desk");
            inner.BoxMM(V3(gx0 - 0.18f, g0 - 0.04f, z0 + 0.25f), V3(gx0, g0, z1 - 0.25f), "Stainless");
            inner.BoxMM(V3(gx1, g0 - 0.04f, z0 + 0.25f), V3(gx1 + 0.18f, g0, z1 - 0.25f), "Stainless");
            inner.Cyl(V3(gx0 - 0.09f, g0, z1 - 0.4f), 0.03f, 0.025f, 10, "BellRed");
            inner.Cyl(V3(gx1 + 0.09f, g0, z1 - 0.4f), 0.03f, 0.025f, 10, "BellRed");
            ColMM(dc, "Booth", V3(gx0 - 0.18f, DeckY, z0), V3(gx1 + 0.18f, CeilY, z1));
        }

        // ================================================================== gates (mirrored: the paid side is -x, "In" = entry at the FREE end +x)

        static void HBuildGates(Transform geo, Transform cols)
        {
            var parent = Node(geo, "GateLine").transform;
            var gc = Node(cols, "Gates").transform;
            var gates = Node(s_station, StationNames.Gates).transform;
            var mb = new MB("Hi_GateCabinets");
            float gx0 = HL.GateLineX, gx1 = HL.GateX1, H = RailLayout.CabinetHeight;
            var cab = HCabinets;
            for (int c = 0; c < cab.Length; c++)
            {
                float z0 = cab[c].x, z1 = cab[c].y, zm = (z0 + z1) * 0.5f;
                GateCabinet(mb, gx0, gx1, z0, z1, H);
                float pw = Mathf.Min(0.15f, z1 - z0 - 0.04f);
                if (c > 0) mb.BoxMM(V3(gx1 - 0.38f, DeckY + H, zm - pw * 0.5f), V3(gx1 - 0.22f, DeckY + H + 0.012f, zm + pw * 0.5f), "GateReader", FNoBottom);            // ReaderIn pad of lane c-1 (+z cabinet)
                if (c < cab.Length - 1) mb.BoxMM(V3(gx0 + 0.22f, DeckY + H, zm - pw * 0.5f), V3(gx0 + 0.38f, DeckY + H + 0.012f, zm + pw * 0.5f), "GateReader", FNoBottom); // ReaderOut pad of lane c (-z cabinet)
                GateMarks(mb, gx0, gx1, zm, c < cab.Length - 1, c > 0);
                float hc = Cfg.CabinetColliderWidth * 0.5f;
                ColMM(gc, "Cabinet_" + c, V3(gx0 - 0.01f, DeckY, zm - hc), V3(gx1 + 0.01f, DeckY + H, zm + hc));
            }
            var paddleMesh = new Dictionary<int, Mesh>();
            int lanes = HL.GateLaneZ.Length;
            float tilt = 30f * Mathf.Deg2Rad;
            for (int i = 0; i < lanes; i++)
            {
                float lz = HL.GateLaneZ[i];
                float zl = cab[i].y, zr = cab[i + 1].x;
                float zmL = (cab[i].x + cab[i].y) * 0.5f, zmR = (cab[i + 1].x + cab[i + 1].y) * 0.5f;
                var lane = Anchor(gates, "Lane" + i, V3((gx0 + gx1) * 0.5f, DeckY, lz), Quaternion.identity);
                float L = StationNames.Higashi.PaddleLength(i);
                int key = Mathf.RoundToInt(L * 1000f);
                Mesh pm;
                if (!paddleMesh.TryGetValue(key, out pm))
                {
                    var pb = new MB("Hi_GatePaddle_" + key);
                    pb.BoxMM(V3(-0.008f, -0.18f, -(L - StationNames.PaddleShowOpen)), V3(0.008f, 0.18f, StationNames.PaddleShowOpen), "GateFlap");
                    pm = SaveMesh(pb.ToMesh("Station_Hi_GatePaddle_" + key, false), "Station_Hi_GatePaddle_" + key);
                    paddleMesh[key] = pm;
                }
                foreach (var f in new[] { new { n = StationNames.FlapIn, x = gx1 - 0.50f }, new { n = StationNames.FlapOut, x = gx0 + 0.50f } })
                {
                    var flap = Anchor(lane, f.n, V3(f.x, DeckY + 0.72f, lz), Quaternion.identity);
                    Paddle(flap, StationNames.PaddleL, V3(f.x, DeckY + 0.72f, zl), Quaternion.identity, pm);
                    Paddle(flap, StationNames.PaddleR, V3(f.x, DeckY + 0.72f, zr), Yaw(180f), pm);
                }
                // readers on the walker's right: entering (-x) -> the +z cabinet at the free end; leaving (+x) -> the -z cabinet at the paid end
                Anchor(lane, StationNames.ReaderIn, V3(gx1 - 0.30f, DeckY + H + 0.012f, zmR), Quaternion.identity);
                Anchor(lane, StationNames.ReaderOut, V3(gx0 + 0.30f, DeckY + H + 0.012f, zmL), Quaternion.identity);
                // displays (0.16 x 0.06, tilted 30 deg up towards the walker): In seen from +x, Out seen from -x
                var fIn = new Vector3(-Mathf.Cos(tilt), -Mathf.Sin(tilt), 0f); var fOut = new Vector3(Mathf.Cos(tilt), -Mathf.Sin(tilt), 0f);
                var rIn = Quaternion.LookRotation(fIn, Vector3.up); var rOut = Quaternion.LookRotation(fOut, Vector3.up);
                var dIn = V3(gx1 - 0.58f, DeckY + H + 0.05f, zmR); var dOut = V3(gx0 + 0.58f, DeckY + H + 0.05f, zmL);
                mb.Box(dIn + fIn * 0.022f, V3(0.2f, 0.09f, 0.04f), rIn, "MachineDark");
                mb.Box(dOut + fOut * 0.022f, V3(0.2f, 0.09f, 0.04f), rOut, "MachineDark");
                mb.BoxMM(V3(dIn.x - 0.03f, DeckY + H, zmR - 0.03f), V3(dIn.x + 0.03f, dIn.y - 0.02f, zmR + 0.03f), "MachineDark");
                mb.BoxMM(V3(dOut.x - 0.03f, DeckY + H, zmL - 0.03f), V3(dOut.x + 0.03f, dOut.y - 0.02f, zmL + 0.03f), "MachineDark");
                ScreenQuad(lane, StationNames.DisplayIn, dIn, rIn, 0.16f, 0.06f, "Hi_Gate_Lane" + i + "_DisplayIn", new Color(0.02f, 0.02f, 0.03f), GateIdle);
                ScreenQuad(lane, StationNames.DisplayOut, dOut, rOut, 0.16f, 0.06f, "Hi_Gate_Lane" + i + "_DisplayOut", new Color(0.02f, 0.02f, 0.03f), GateIdle);
                // lamps on the cabinet end faces (In: east face of the +z cabinet; Out: west face of the -z cabinet)
                ScreenQuad(lane, StationNames.LampIn, V3(gx1 + 0.012f, DeckY + H - 0.08f, Mathf.Max(zmR - 0.06f, zr + 0.04f)), Quaternion.LookRotation(Vector3.left), 0.06f, 0.06f,
                           "Hi_Gate_Lane" + i + "_LampIn", new Color(0.25f, 0.25f, 0.27f), Color.black);
                ScreenQuad(lane, StationNames.LampOut, V3(gx0 - 0.012f, DeckY + H - 0.08f, Mathf.Min(zmL + 0.06f, zl - 0.04f)), Quaternion.LookRotation(Vector3.right), 0.06f, 0.06f,
                           "Hi_Gate_Lane" + i + "_LampOut", new Color(0.25f, 0.25f, 0.27f), Color.black);
                Col(lane, StationNames.Blocker, V3((gx0 + gx1) * 0.5f, DeckY + 0.9f, (zl + zr) * 0.5f), V3(RailLayout.GateLength, 1.8f, (zr - zl) + 2f * (RailLayout.CabinetWidth * 0.5f - Cfg.CabinetColliderWidth * 0.5f) + 0.02f), Quaternion.identity);
            }
            Emit(mb, parent);
            Log("gate line x " + F2(gx0) + ".." + F2(gx1) + " (paid side -x): " + lanes + " lanes (Gates/Lane0.." + (lanes - 1) + "), " + cab.Length + " cabinets, paddle travel " +
                F2(StationNames.Higashi.PaddleTravel(0)) + " / wide " + F2(StationNames.Higashi.PaddleTravel(lanes - 1)) + " m");
        }

        // ================================================================== ticket machines, fare adjustment, staff window anchors

        static void HBuildMachines(Transform geo)
        {
            var parent = Node(geo, "Machines").transform;
            var mb = new MB("Hi_Machines");
            var tmRoot = Node(s_station, StationNames.TicketMachines).transform;
            var rTm = Quaternion.identity;                                             // the user faces +z (machine fronts face -z)
            int n = StationNames.Higashi.MachineCount;
            for (int i = 0; i < n; i++)
            {
                var p = HL.TicketMachine0 + V3(i * HL.TicketMachinePitch, 0f, 0f);
                var root = Anchor(tmRoot, "Machine" + i, p, rTm);
                MachineBody(mb, root, p, rTm, HCfg.MachineDepth, "ticket_machine", "Hi_TicketMachine_" + i, i == 1 ? "tm_sleep" : null);
            }
            // fare chart from Higashi-Iwatsuki above the machines, on the office face
            var fc = SignSize("h_fare_chart");
            float fz = HOffice.z0, midX = HL.TicketMachine0.x + HL.TicketMachinePitch * (n - 1) * 0.5f;
            float fy = Mathf.Min(DeckY + 2.0f + fc.y * 0.5f, CeilY - 0.08f - fc.y * 0.5f);
            mb.BoxMM(V3(midX - fc.x * 0.5f - 0.04f, fy - fc.y * 0.5f - 0.04f, fz - 0.03f), V3(midX + fc.x * 0.5f + 0.04f, fy + fc.y * 0.5f + 0.04f, fz), "SignPlate", FZN | FYN | FYP | FXN | FXP);
            SignWall("h_fare_chart", V3(midX, fy, fz - 0.032f), Vector3.back);

            // fare adjustment machine (paid side, front faces -x: the user faces +x)
            var rFa = Quaternion.LookRotation(Vector3.right);
            var faP = HL.FareAdjust;
            var fa = Anchor(s_station, StationNames.FareAdjust, faP, rFa);
            MachineBody(mb, fa, faP, rFa, HL.GateLineX - faP.x, "fare_adjust", "Hi_FareAdjust");

            // staff window: Use on the free side (+x, the user faces -x), UsePaid on the paid side (-x, the user faces +x)
            var sw = Anchor(s_station, StationNames.StaffWindow, HL.StaffWindow, Quaternion.identity);
            float cz = (HBoothZ0 + HBoothZ1) * 0.5f;
            var u = Anchor(sw, StationNames.Use, V3(HL.GateX1 + 0.1f, DeckY + 1.5f, cz), Quaternion.LookRotation(Vector3.left)).gameObject.AddComponent<BoxCollider>();
            u.size = V3(HBoothZ1 - HBoothZ0 - 0.5f, 1.2f, 0.12f); s_colliders++;
            u = Anchor(sw, StationNames.UsePaid, V3(HL.GateLineX - 0.1f, DeckY + 1.5f, cz), Quaternion.LookRotation(Vector3.right)).gameObject.AddComponent<BoxCollider>();
            u.size = V3(HBoothZ1 - HBoothZ0 - 0.5f, 1.2f, 0.12f); s_colliders++;
            if (HasSign("intercom"))
            {
                SignWall("intercom", V3(HL.GateX1 + 0.003f, DeckY + 0.8f, HBoothZ1 - 0.6f), Vector3.right);
                SignWall("intercom", V3(HL.GateLineX - 0.003f, DeckY + 0.8f, HBoothZ1 - 0.6f), Vector3.left);
            }
            SignWall("staff", V3(HL.GateX1 + 0.002f, DeckY + 2.42f, cz), Vector3.right);
            SignWall("staff", V3(HL.GateLineX - 0.002f, DeckY + 2.42f, cz), Vector3.left);
            Emit(mb, parent);
            Log("machines: " + n + " ticket machines from " + Vs(HL.TicketMachine0) + " (pitch " + F2(HL.TicketMachinePitch) + ", user faces +z), fare adjustment at " + Vs(faP) +
                " (user faces +x), staff window at " + Vs(HL.StaffWindow));
        }

        // ================================================================== departure boards over the gates + concourse signs

        static void HBuildConcourseBoards(Transform geo)
        {
            var parent = Node(geo, "ConcourseBoards").transform;
            var mb = new MB("Hi_ConcourseBoards");
            var boards = HBoardsRoot();
            var rF = Quaternion.LookRotation(Vector3.left); var rP = Quaternion.LookRotation(Vector3.right);   // Free seen from +x, Paid from -x
            var bf = Anchor(boards, "Free", HL.DepartureBoardFree, rF);
            BoardHousing(mb, HL.DepartureBoardFree, rF, 0.15f, CeilY);
            ScreenQuad(bf, StationNames.Screen, HL.DepartureBoardFree + rF * V3(0f, 0f, -0.004f), rF, 1.6f, 0.48f, "Hi_Board_Free");
            var bp = Anchor(boards, "Paid", HL.DepartureBoardPaid, rP);
            BoardHousing(mb, HL.DepartureBoardPaid, rP, 0.15f, CeilY);
            ScreenQuad(bp, StationNames.Screen, HL.DepartureBoardPaid + rP * V3(0f, 0f, -0.004f), rP, 1.6f, 0.48f, "Hi_Board_Paid");

            float hy = CeilY - 0.45f, bz = HL.DepartureBoardFree.z;
            // free side: the gates sign beside the board (readers in the passage face -x)
            HangingSign(mb, "gates", V3(HL.GateX1 + 0.15f, hy, bz + 2.6f), Vector3.right, CeilY);
            // paid side over the gates (readers leaving walk +x: north on their left = +z)
            HangingSign(mb, "exit_north", V3(HL.GateLineX - 0.15f, hy, HL.DepartureBoardPaid.z + 2.6f), Vector3.left, CeilY);
            HangingSign(mb, "exit_south", V3(HL.GateLineX - 0.15f, hy, HL.DepartureBoardPaid.z - 2.6f), Vector3.left, CeilY);
            // after the gates (readers walk -x): both tracks via every stair (all three lead to the one island)
            float half = Mathf.Max(SignSize("h_track_1").x, SignSize("h_track_2").x) * 0.5f + 0.06f;
            float gsx = HL.GateLineX - 3.0f;
            HangingSign(mb, "h_track_1", V3(gsx, hy, HL.DepartureBoardPaid.z - half), Vector3.right, CeilY);
            HangingSign(mb, "h_track_2", V3(gsx, hy, HL.DepartureBoardPaid.z + half), Vector3.right, CeilY);
            // over the escalator head (readers walk -x into it) and at the stairs-B top (readers walk +x down)
            float ex = HL.EscStairTopX + 1.6f, ez = HIslandMid;
            HangingSign(mb, "h_track_1", V3(ex, hy, ez - half), Vector3.right, CeilY);
            HangingSign(mb, "h_track_2", V3(ex, hy, ez + half), Vector3.right, CeilY);
            float sbx = HL.StairBTopX - 1.2f;
            HangingSign(mb, "h_track_1", V3(sbx, hy, ez - half), Vector3.left, CeilY);     // readers face +x: track 1 (south) on their right
            HangingSign(mb, "h_track_2", V3(sbx, hy, ez + half), Vector3.left, CeilY);
            // the free passage: North / South exit signs both ways (N-S leg and east wing)
            var S = HPassage; var E = HEastWing;
            float px = (HOffice.x1 + S.x1) * 0.5f;
            HangingPair(mb, "exit_south", "exit_north", V3(px, hy, 17f), Vector3.forward, CeilY);
            HangingPair(mb, "exit_south", "exit_north", V3(S.Cx, hy, -6f), Vector3.forward, CeilY);
            HangingPair(mb, "exit_north", "exit_south", V3(E.Cx, hy, E.Cz), Vector3.right, CeilY);
            Emit(mb, parent);
        }

        // ================================================================== stairs (steps visual only; one ramp collider per flight)

        static void HBuildStairs(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Stairs").transform;
            var sc = Node(cols, "Stairs").transform;
            float drop = HDrop, wt = HCfg.StairWallT;
            int posters = 0;

            // ---- escalator group: escalator (up in the evening, research §3) + stairs beside it; top at EscStairTopX on the paid floor
            {
                var mb = new MB("Hi_Stair_Esc");
                var eg = new MB("Hi_Stair_Esc_Glass");
                float xt = HL.EscStairTopX, xb = HL.EscStairBottomX, run = HEscRun, dirX = Mathf.Sign(xb - xt);
                var dir = V3(dirX, 0f, 0f);
                float sz0 = HL.EscStairZ.x, sz1 = HL.EscStairZ.y, szc = (sz0 + sz1) * 0.5f;
                StairSet(mb, sc, "Hi_Stair_Esc", V3(xt, DeckY, szc), dir, sz1 - sz0, run, drop, 1.6f, 0.16f, "FloorTile"); StairDado(mb, V3(xt, DeckY, szc), dir, sz1 - sz0, run, drop, 1.6f, dirX > 0f, dirX < 0f);        // the wall at sz1
                // escalator (visual; blocked by a collider): flat plates at both ends, inclined truss, glass balustrades, black handrails
                float ez0 = HL.EscalatorZ.x, ez1 = HL.EscalatorZ.y, ezc = (ez0 + ez1) * 0.5f;
                float xTopPlate = xt + dirX * 1.0f, xBotPlate = xb - dirX * 1.0f;
                mb.BoxMM(V3(Mathf.Min(xt, xTopPlate), DeckY - 0.1f, ez0), V3(Mathf.Max(xt, xTopPlate), DeckY + 0.005f, ez1), "EscalatorSteel", FYP);
                mb.BoxMM(V3(Mathf.Min(xb, xBotPlate), PTop - 0.1f, ez0), V3(Mathf.Max(xb, xBotPlate), PTop + 0.005f, ez1), "EscalatorSteel", FYP);
                var ea = V3(xTopPlate, DeckY, ezc); var eb = V3(xBotPlate, PTop, ezc);
                var ed = eb - ea; var er = Quaternion.LookRotation(ed.normalized, Vector3.up);
                mb.Box((ea + eb) * 0.5f + er * V3(0f, -0.4f, 0f), V3(ez1 - ez0, 0.8f, ed.magnitude), er, "EscalatorSteel");
                foreach (float bzz in new[] { ez0 + 0.05f, ez1 - 0.05f })
                {
                    var ga = V3(xt, DeckY, bzz); var gb = V3(xb, PTop, bzz);
                    var gm0 = V3(ea.x, ea.y, bzz); var gm1 = V3(eb.x, eb.y, bzz);
                    eg.QuadN(gm0, gm0 + Vector3.up * 0.9f, gm1 + Vector3.up * 0.9f, gm1, Vector3.forward, "Glass");
                    eg.QuadN(gm0, gm0 + Vector3.up * 0.9f, gm1 + Vector3.up * 0.9f, gm1, Vector3.back, "Glass");
                    mb.Beam(ga + Vector3.up * 0.95f, gm0 + Vector3.up * 0.95f, 0.05f, 0.08f, "HandrailBlack");
                    mb.Beam(gm0 + Vector3.up * 0.95f, gm1 + Vector3.up * 0.95f, 0.05f, 0.08f, "HandrailBlack");
                    mb.Beam(gm1 + Vector3.up * 0.95f, gb + Vector3.up * 0.95f, 0.05f, 0.08f, "HandrailBlack");
                }
                // divider between escalator and stairs (low wall along the slope)
                mb.Beam(V3(xt, DeckY + 0.45f, (ez1 + sz0) * 0.5f), V3(xb, PTop + 0.45f, (ez1 + sz0) * 0.5f), sz0 - ez1, 0.9f, "WallWhite");
                ColMM(sc, "Escalator_Block", V3(Mathf.Min(xt, xb), PTop, ez0), V3(Mathf.Max(xt, xb), CeilY, sz0));
                // enclosure: side walls from the platform up to the roof line (CeilY at the top .. CanopyY at the foot), roof, closed high end
                float x0 = Mathf.Min(xt, xb);
                var wallPoly = dirX < 0f
                    ? new List<Vector2> { new Vector2(0f, PTop), new Vector2(run, PTop), new Vector2(run, CeilY + 0.25f), new Vector2(0f, CanopyY + 0.25f) }
                    : new List<Vector2> { new Vector2(0f, PTop), new Vector2(run, PTop), new Vector2(run, CanopyY + 0.25f), new Vector2(0f, CeilY + 0.25f) };
                foreach (var w in new[] { new Vector2(HEscZ0, ez0), new Vector2(sz1, HEscZ1) })
                {
                    mb.Prism(wallPoly, V3(x0, 0f, 0f), Vector3.right, Vector3.up, Vector3.forward, w.x, w.y, "WallWhite");
                    ColMM(sc, "Hi_Stair_Esc_Wall_" + F2(w.x), V3(x0, PTop, w.x), V3(x0 + run, CeilY, w.y));
                    float zo = w.x < 0f ? w.x : w.y, sgn = w.x < 0f ? -1f : 1f;
                    SignWall("no_rush", V3(xb - dirX * 3f, PTop + 1.5f, zo + sgn * 0.003f), V3(0f, 0f, sgn));
                    posters++;
                }
                float rise = CeilY - CanopyY, zc = (HEscZ0 + HEscZ1) * 0.5f, ww = HEscZ1 - HEscZ0;
                var rs = (dir * run + Vector3.down * rise).normalized;
                var rc = new Vector3((xt + xb) * 0.5f, (CeilY + CanopyY) * 0.5f + 0.125f, zc);
                var rr = Quaternion.LookRotation(rs, Vector3.up);
                float rl = Mathf.Sqrt(run * run + rise * rise);
                mb.Box(rc, V3(ww + 0.6f, 0.25f, rl), rr, "SteelWhite", FAll & ~FYN);
                mb.Box(rc, V3(ww + 0.6f, 0.25f, rl), rr, "Ceiling", FYN);
                float xe0 = Mathf.Min(xt, xt - dirX * 0.2f), xe1 = Mathf.Max(xt, xt - dirX * 0.2f);
                mb.BoxMM(V3(xe0, PTop, HEscZ0), V3(xe1, SlabBottom, HEscZ1), "WallWhite", dirX < 0f ? FXP : FXN);
                ColMM(sc, "Hi_Stair_Esc_Under", V3(xe0, PTop, HEscZ0), V3(xe1, SlabBottom, HEscZ1));
                Emit(mb, parent, Lit.Lightmap, Cfg.StairLightmapScale);
                Emit(eg, parent, Lit.Probe);
            }

            // ---- stairs B: two flights + landing, top at StairBTopX (in the well of the paid floor), under the 2F slab beyond the well
            {
                var mb = new MB("Hi_Stair_B");
                float xt = HL.StairBTopX, xb = HL.StairBBottomX, run = HStairBRun, dirX = HStairBDir;
                float z0 = HL.StairBZ.x, z1 = HL.StairBZ.y, zc = (z0 + z1) * 0.5f, w = z1 - z0 - 2f * wt;
                StairSet(mb, sc, "Hi_Stair_B", V3(xt, DeckY, zc), V3(dirX, 0f, 0f), w, run, drop, 1.6f, 0.16f, "FloorTile", false); StairDado(mb, V3(xt, DeckY, zc), V3(dirX, 0f, 0f), w, run, drop, 1.6f, true, true, DeckY - 0.02f);      // the walls of the well end at the deck
                float x0 = Mathf.Min(xt, xb), x1 = Mathf.Max(xt, xb);
                foreach (var ws in new[] { new Vector2(z0, z0 + wt), new Vector2(z1 - wt, z1) })
                {
                    mb.BoxMM(V3(x0, PTop, ws.x), V3(x1, SlabBottom, ws.y), "WallWhite", FXN | FXP | FZN | FZP);
                    ColMM(sc, "Hi_Stair_B_Wall_" + F2(ws.x), V3(x0, PTop, ws.x), V3(x1, SlabBottom, ws.y));
                    // beside the well the wall goes on up to the deck: between the slab's edge and the tiles was a slot of 12 cm with nothing at its bottom (FR-681)
                    float xw = xt + dirX * HCfg.StairBWellRun; mb.BoxMM(V3(Mathf.Min(xt, xw), SlabBottom, ws.x), V3(Mathf.Max(xt, xw), DeckY, ws.y), "WallWhite", FYP | (ws.x < 0f ? FZP : FZN));
                    float zo = ws.x < 0f ? ws.x : ws.y, sgn = ws.x < 0f ? -1f : 1f;
                    SignWall("no_rush", V3(xb - dirX * 3f, PTop + 1.5f, zo + sgn * 0.003f), V3(0f, 0f, sgn));
                    posters++;
                }
                float xe0 = Mathf.Min(xt, xt - dirX * 0.2f), xe1 = Mathf.Max(xt, xt - dirX * 0.2f);
                mb.BoxMM(V3(xe0, PTop, z0), V3(xe1, SlabBottom, z1), "WallWhite", FAll & ~FYP & ~FYN);
                ColMM(sc, "Hi_Stair_B_Under", V3(xe0, PTop, z0), V3(xe1, SlabBottom, z1));
                Emit(mb, parent, Lit.Lightmap, Cfg.StairLightmapScale);
            }

            // ---- the elevator shaft on the island (doors face -x, research "Proposed game layout")
            {
                var mb = new MB("Hi_Elevator");
                var el = HElevatorRect;
                SolidMM(mb, sc, "Elevator_Platform", V3(el.x0, PTop, el.z0), V3(el.x1, SlabBottom, el.z1), "WallWhite", FAll & ~FYN & ~FYP);
                mb.BoxMM(V3(el.x0 - 0.03f, PTop, el.Cz - 0.65f), V3(el.x0, PTop + 2.25f, el.Cz + 0.65f), "Skirting", FXN);
                mb.BoxMM(V3(el.x0 - 0.04f, PTop, el.Cz - 0.55f), V3(el.x0, PTop + 2.1f, el.Cz - 0.005f), "Stainless", FXN);
                mb.BoxMM(V3(el.x0 - 0.04f, PTop, el.Cz + 0.005f), V3(el.x0, PTop + 2.1f, el.Cz + 0.55f), "Stainless", FXN);
                mb.BoxMM(V3(el.x0 - 0.06f, PTop + 2.4f, el.z0 + 0.2f), V3(el.x0, PTop + 2.7f, el.z1 - 0.2f), "GlassDark", FXN);
                Emit(mb, parent);
            }

            // ---- the exit stairs down to street level (stairs + escalator; the elevators are towers in HBuildDeck)
            HStreetStairs(parent, sc, "Hi_Stair_North", HL.NorthStairTopZ, HL.NorthStairBottomZ, HL.NorthStairX.x, HL.NorthStairX.x + HCfg.NorthStairsW, HL.NorthStairX.y);
            HStreetStairs(parent, sc, "Hi_Stair_South", HL.SouthStairTopZ, HL.SouthStairBottomZ, HL.SouthStairX.x, HL.SouthStairX.x + HCfg.SouthStairsW, HL.SouthStairX.y);
            Log("stairs: escalator group x " + F2(HL.EscStairBottomX) + ".." + F2(HL.EscStairTopX) + " (stairs z " + F2(HL.EscStairZ.x) + ".." + F2(HL.EscStairZ.y) + ", escalator blocked), stairs B x " +
                F2(HL.StairBTopX) + ".." + F2(HL.StairBBottomX) + ", elevator x " + F2(HL.ElevatorX.x) + ".." + F2(HL.ElevatorX.y) + "; North exit z " + F2(HL.NorthStairTopZ) + ".." + F2(HL.NorthStairBottomZ) +
                ", South exit z " + F2(HL.SouthStairTopZ) + ".." + F2(HL.SouthStairBottomZ) + "; ramp colliders under every flight; " + posters + " posters");
        }

        /// <summary>A street stairway along z from the 2F (zt) down to the plaza (zb): stairs x s0..s1 (two flights, landing), escalator
        /// s1..e1 (visual, blocked), side walls outside s0 and e1, a roof sloping from the 2F ceiling to 3.4 m above the street.</summary>
        static void HStreetStairs(Transform parent, Transform sc, string name, float zt, float zb, float s0, float s1, float e1)
        {
            var mb = new MB(name);
            var eg = new MB(name + "_Glass");
            float dirZ = Mathf.Sign(zb - zt), run = Mathf.Abs(zb - zt), Y = RailLayout.PlazaY, dropS = DeckY - Y, g = Cfg.GroundY;
            var dir = V3(0f, 0f, dirZ);
            float xc = (s0 + s1) * 0.5f;
            StairSet(mb, sc, name, V3(xc, DeckY, zt), dir, s1 - s0, run, dropS, 1.8f, 0.17f, "FloorTile"); StairDado(mb, V3(xc, DeckY, zt), dir, s1 - s0, run, dropS, 1.8f, dirZ > 0f, dirZ < 0f);        // the wall at s0
            // escalator: plates, truss, glass balustrades, handrails; a divider wall between it and the stairs
            float ex0 = s1 + 0.2f, ex1 = e1 - 0.05f, exc = (ex0 + ex1) * 0.5f;
            float zTopPlate = zt + dirZ * 1.0f, zBotPlate = zb - dirZ * 1.0f;
            mb.BoxMM(V3(ex0, DeckY - 0.1f, Mathf.Min(zt, zTopPlate)), V3(ex1, DeckY + 0.005f, Mathf.Max(zt, zTopPlate)), "EscalatorSteel", FYP);
            mb.BoxMM(V3(ex0, Y - 0.1f, Mathf.Min(zb, zBotPlate)), V3(ex1, Y + 0.005f, Mathf.Max(zb, zBotPlate)), "EscalatorSteel", FYP);
            var ea = V3(exc, DeckY, zTopPlate); var eb = V3(exc, Y, zBotPlate);
            var ed = eb - ea; var er = Quaternion.LookRotation(ed.normalized, Vector3.up);
            mb.Box((ea + eb) * 0.5f + er * V3(0f, -0.4f, 0f), V3(ex1 - ex0, 0.8f, ed.magnitude), er, "EscalatorSteel");
            foreach (float bx in new[] { ex0 + 0.05f, ex1 - 0.05f })
            {
                var ga = V3(bx, ea.y, ea.z); var gb = V3(bx, eb.y, eb.z);
                eg.QuadN(ga, ga + Vector3.up * 0.9f, gb + Vector3.up * 0.9f, gb, Vector3.right, "Glass");
                eg.QuadN(ga, ga + Vector3.up * 0.9f, gb + Vector3.up * 0.9f, gb, Vector3.left, "Glass");
                mb.Beam(ga + Vector3.up * 0.95f, gb + Vector3.up * 0.95f, 0.08f, 0.05f, "HandrailBlack");
            }
            mb.Beam(V3((s1 + ex0) * 0.5f, DeckY + 0.45f, zt), V3((s1 + ex0) * 0.5f, Y + 0.45f, zb), ex0 - s1, 0.9f, "WallWhite");
            ColMM(sc, name + "_EscalatorBlock", V3(s1, Y, Mathf.Min(zt, zb)), V3(e1 + 0.2f, CeilY, Mathf.Max(zt, zb)));
            // side walls (prisms in the (along, y) plane from the street to the roof line), gold trim, roof
            float lowTop = Y + 3.4f, za = Mathf.Min(zt, zb), zz = Mathf.Max(zt, zb);
            var poly = dirZ > 0f
                ? new List<Vector2> { new Vector2(0f, g), new Vector2(run, g), new Vector2(run, lowTop + 0.25f), new Vector2(0f, CeilY + 0.25f) }
                : new List<Vector2> { new Vector2(0f, g), new Vector2(run, g), new Vector2(run, CeilY + 0.25f), new Vector2(0f, lowTop + 0.25f) };
            foreach (var w in new[] { new Vector2(s0 - 0.2f, s0), new Vector2(e1, e1 + 0.2f) })
            {
                mb.Prism(poly, V3(0f, 0f, za), Vector3.forward, Vector3.up, Vector3.right, w.x, w.y, "WallWhite");
                ColMM(sc, name + "_Wall_" + F2(w.x), V3(w.x, g, za), V3(w.y, CeilY, zz));
                float face = w.x < s0 ? w.x : w.y, o = w.x < s0 ? -1f : 1f;
                HTrim(mb, false, face, o, za, zz, Y + 2.6f);
            }
            float yTop = CeilY + 0.25f, yLow = lowTop + 0.25f;
            var aTop = V3((s0 + e1) * 0.5f, yTop, zt); var aLow = V3((s0 + e1) * 0.5f, yLow - (yTop - yLow) / run * 0.6f, zb + dirZ * 0.6f);   // on the walls' slope (FR 06-12)
            var d = aLow - aTop; var rr = Quaternion.LookRotation(d.normalized, Vector3.up);
            mb.Box((aTop + aLow) * 0.5f + rr * V3(0f, 0.12f, 0f), V3(e1 - s0 + 0.8f, 0.25f, d.magnitude), rr, "RoofTile", FAll & ~FYN);
            mb.Box((aTop + aLow) * 0.5f + rr * V3(0f, 0.12f, 0f), V3(e1 - s0 + 0.8f, 0.25f, d.magnitude), rr, "Ceiling", FYN);
            // gutter along the eave: without it the last sun (6 degrees) comes in between the roofs opposite and the eave as a bright line 8 cm high across wall and steps
            { float yE = aLow.y, z0 = zb + dirZ * 0.60f, z1 = zb + dirZ * 0.74f; mb.BoxMM(V3(s0 - 0.4f, yE - 0.20f, Mathf.Min(z0, z1)), V3(e1 + 0.4f, yE + 0.10f, Mathf.Max(z0, z1)), "RoofTile"); }
            StationFront(mb, (s0 + e1) * 0.5f, zb, "front_higashi", dirZ, HCfg.EntranceLampY, mb.Night ? "LampWeak" : "WindowLit");      // under the gutter, or nobody sees where the light comes from (FR-683)
            foreach (float lx in new[] { -0.2f, 0.2f }) mb.BoxMM(V3((s0 + e1) * 0.5f + lx - 0.012f, Y + HCfg.EntranceLampY + 0.18f, zb + dirZ * 0.3f - 0.012f), V3((s0 + e1) * 0.5f + lx + 0.012f, aLow.y - 0.02f, zb + dirZ * 0.3f + 0.012f), "Steel", FXN | FXP | FZN | FZP);
            Emit(mb, parent, Lit.Lightmap, Cfg.StairLightmapScale);
            Emit(eg, parent, Lit.Probe);
        }
    }
}
