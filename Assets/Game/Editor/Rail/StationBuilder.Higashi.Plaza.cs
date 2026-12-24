// StationBuilder.Higashi.Plaza.cs  -  Higashi-Iwatsuki (TD-07) at street level: the North plaza (small one-way loop road round a planted
// island, community-bus stop and taxi pole on its west side, a police-box facade north of the exit, small 2-storey shop fronts, the car
// park north of track 2 west of the building, bike parking east of it) and the South plaza (car loop round a planted island, drop-off bays,
// a parked van, covered bike parking, shop fronts); then the surroundings: ground, line fences, streets, the level crossing at the east end
// and the footbridge at the west end as scenery, apartment blocks and the long estate blocks (団地) to the south, low house silhouettes.
// Plazas end at invisible walls (no exit leads elsewhere, R6). Research higashi_iwatsuki.md §2 "Exits", §4 "What you see from the
// platform", "Proposed game layout" (exits and plazas). No business names, no text but the sign PNGs (W§5a).
using System.Collections.Generic;
using UnityEngine;
using HL = Game.RailLayout.Higashi;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== small props shared by both plazas

        /// <summary>Paving slab (kerb sides) with a collider.</summary>
        static void HWalk(MB ground, Transform pc, string name, float x0, float x1, float z0, float z1)
        {
            if (x1 - x0 < 0.01f || z1 - z0 < 0.01f) return;
            float Y = RailLayout.PlazaY;
            var a = V3(x0, Y - 0.2f, z0); var b = V3(x1, Y, z1);
            ground.BoxMM(a, b, "Paving", FYP);
            ground.BoxMM(a, b, "Kerb", FXN | FXP | FZN | FZP);
            ColMM(pc, name, a, b);
        }

        /// <summary>Planted island inside a car loop: kerb, soil, shrubs, two street trees (FR-484); collider.</summary>
        static void HPlantedIsland(MB props, Transform pc, string name, float x0, float x1, float z0, float z1, int seed)
        {
            float Y = RailLayout.PlazaY, ay = Y - 0.15f;
            props.BoxMM(V3(x0, ay, z0), V3(x1, Y + 0.25f, z1), "Kerb", FNoBottom);
            props.BoxMM(V3(x0 + 0.2f, Y + 0.25f, z0 + 0.2f), V3(x1 - 0.2f, Y + 0.27f, z1 - 0.2f), "Soil", FYP);
            Shrubs(props, x0 + 0.6f, x1 - 0.6f, z0 + 0.6f, z1 - 0.6f, Y + 0.27f, seed);
            var r = new Rng((uint)(seed * 7919 + 3)); float half = (x1 - x0) * 0.5f;
            for (int i = 0; i < 2; i++)                                             // two young street trees of the town, one to each side of the lamp pole
                TownKit("Tree_StreetTree_B", name + "_Tree_" + i, V3(x0 + i * half + r.Range(1.6f, half - 1.6f), Y + 0.23f, r.Range(z0 + 1.6f, z1 - 1.6f)), Yaw(r.Range(0f, 360f)), -1, null, null, i == 0 ? r.Range(1.0f, 1.12f) : r.Range(0.78f, 0.9f), 18f);
            ColMM(pc, name, V3(x0, ay, z0), V3(x1, Y + 0.9f, z1));
        }

        /// <summary>Lamp pole (grey) with a down-facing lamp head at 6 m; returns the lamp position (lights: HBuildLights).</summary>
        static float HPoleCentre(Vector2 p) { return p.y > 0f ? HNorthPlaza.Cx : HSouthPlaza.Cx; }
        static void HPole(MB props, MB shafts, Transform pc, Vector2 p, float baseY)
        {
            float Y = RailLayout.PlazaY;
            shafts.Cyl(V3(p.x, baseY, p.y), 0.09f, 6.0f - (baseY - Y), 10, "PoleGrey");
            shafts.BoxMM(V3(p.x - 0.14f, baseY, p.y - 0.14f), V3(p.x + 0.14f, baseY + 0.6f, p.y + 0.14f), "PoleGrey");
            if (HLampOut(p)) HDeadHead(props, p, HPoleCentre(p), Y + 6f, "PoleGrey"); else PoleHead(props, p, HPoleCentre(p), Y + 6f, "PoleGrey");
            if (pc != null) ColMM(pc, "Pole_" + F2(p.x) + "_" + F2(p.y), V3(p.x - 0.15f, baseY, p.y - 0.15f), V3(p.x + 0.15f, baseY + 3f, p.y + 0.15f));
        }

        /// <summary>Vending machine (StationBuilder.Furniture.cs) with its back at `back`, front facing `n` (a horizontal axis).</summary>
        static void HVending(Transform pc, string name, Vector3 back, Vector3 n, int kind)
        {
            VendingMachine(pc, name, back + n * 0.76f, Quaternion.LookRotation(-n), kind);
        }

        /// <summary>Small shop / house block (no names): footprint r, front facing `n` (±x or ±z), `kind` 0 a shop with its lights on, 1 shutter down with a
        /// poster on it, 2 dark window with a room behind it + door, 3 house (dark windows, one lit), 4 a café (lit in the evening, closed at night);
        /// 2-storey windows when tall; optional gable roof. Kinds 0, 2 and 4 have a real room behind the glass (rooms, glass; FR-484).</summary>
        static void HShop(MB mb, MB rooms, MB glass, HRect r, Vector3 n, float h, string wallMat, int kind, bool gable, int seed)
        {
            float Y = RailLayout.PlazaY; bool room = kind == 0 || kind == 2 || kind == 4;
            bool alongX = Mathf.Abs(n.z) > 0.5f;
            mb.BoxMM(V3(r.x0, Cfg.GroundY, r.z0), V3(r.x1, Y + h, r.z1), wallMat, FNoBottom & ~(!room ? 0 : alongX ? (n.z < 0f ? FZN : FZP) : (n.x < 0f ? FXN : FXP)));
            float face = alongX ? (n.z < 0f ? r.z0 : r.z1) : (n.x < 0f ? r.x0 : r.x1);
            float a0 = alongX ? r.x0 : r.z0, a1 = alongX ? r.x1 : r.z1;
            float o = alongX ? n.z : n.x;
            System.Action<float, float, float, float, string, float> panel = (b0, b1, y0, y1, mat, depth) =>
            {
                float p0 = face, p1 = face + o * depth;
                BoxAP(mb, alongX, b0, b1, Mathf.Min(p0, p1), Mathf.Max(p0, p1), y0, y1, mat, alongX ? (o < 0f ? FZN : FZP) | FXN | FXP | FYP | FYN : (o < 0f ? FXN : FXP) | FZN | FZP | FYP | FYN);
            };
            var rg = new Rng((uint)(seed * 2654435761u + 11u));
            // the frame of the front: origin on the pavement in its middle, local x to the right of somebody who looks in, local z into the house
            var fp = alongX ? V3((a0 + a1) * 0.5f, Y, face) : V3(face, Y, (a0 + a1) * 0.5f); var fr = Quaternion.LookRotation(-n); float hw = (a1 - a0) * 0.5f;
            if (room)
            {
                float g = kind == 2 ? (alongX == (o < 0f) ? 1f : -1f) : 0f, w0 = -hw + 0.5f, w1 = hw - 0.5f, sill = kind == 2 ? 0.45f : 0.12f; const float head = 2.55f;      // kind 2: 1.5 m less on the side of the door
                if (g > 0f) w1 = hw - 2.0f; else if (g < 0f) w0 = -hw + 2.0f;
                System.Action<float, float, float, float> wall = (x0, x1, y0, y1) => mb.QuadN(fp + fr * V3(x0, y0, 0f), fp + fr * V3(x0, y1, 0f), fp + fr * V3(x1, y1, 0f), fp + fr * V3(x1, y0, 0f), n, wallMat);
                wall(-hw, w0, Cfg.GroundY - Y, head); wall(w1, hw, Cfg.GroundY - Y, head); wall(w0, w1, Cfg.GroundY - Y, sill); wall(-hw, hw, head, h);
                HRoom(rooms, fp, fr, w0, w1, sill, head, kind, seed);
                // the pane, 6 cm deep in its frame: posts every 1.5 to 2 m, sill and head
                int cnt = Mathf.Max(1, Mathf.RoundToInt((w1 - w0) / 1.8f));
                for (int i = 0; i <= cnt; i++) LBox(rooms, fp, fr, V3(Mathf.Lerp(w0, w1, i / (float)cnt), (sill + head) * 0.5f, 0.03f), V3(0.06f, head - sill, 0.10f), "WinFrame", FXN | FXP | FZN);
                foreach (float y in new[] { sill + 0.03f, head - 0.04f }) LBox(rooms, fp, fr, V3((w0 + w1) * 0.5f, y, 0.03f), V3(w1 - w0, 0.08f, 0.10f), "WinFrame", FYN | FYP | FZN);
                glass.QuadN(fp + fr * V3(w0, sill, 0.06f), fp + fr * V3(w0, head, 0.06f), fp + fr * V3(w1, head, 0.06f), fp + fr * V3(w1, sill, 0.06f), n, "Glass");
                if (kind == 2) panel(a1 - 1.7f, a1 - 0.6f, Y, Y + 2.2f, "DoorPanel", 0.04f);
            }
            else if (kind == 1)
            {
                panel(a0 + 0.5f, a1 - 0.5f, Y, Y + 2.5f, "Shutter", 0.04f); panel(a0 + 0.42f, a1 - 0.42f, Y + 2.5f, Y + 2.68f, "WinFrame", 0.14f);      // the box the shutter rolls into
                foreach (float x in new[] { a0 + 0.46f, (a0 + a1) * 0.5f, a1 - 0.46f }) panel(x - 0.05f, x + 0.05f, Y, Y + 2.5f, "WinFrame", 0.07f);
                ArtQuad(mb, fp, fr, V3(-hw * 0.42f, 1.45f, -0.045f), "poster_festival", "ArtFlat"); LBox(mb, fp, fr, V3(hw * 0.38f, 1.42f, -0.043f), V3(0.42f, 0.30f, 0.005f), "WallWhite", FZN);      // a poster and a small notice, too small to read
                for (int i = 0; i < 3; i++) LBox(mb, fp, fr, V3(hw * 0.38f, 1.49f - i * 0.06f, -0.048f), V3(0.30f - i * 0.06f, 0.018f, 0.002f), "MachineDark", FZN);
            }
            else
            {
                panel((a0 + a1) * 0.5f - 0.5f, (a0 + a1) * 0.5f + 0.5f, Y, Y + 2.0f, "DoorPanel", 0.04f);
                panel(a0 + 0.8f, a0 + 2.2f, Y + 0.9f, Y + 2.1f, rg.Next() < 0.4f ? "WindowLit" : "GlassDark", 0.02f);
            }
            if (kind != 3) panel(a0 + 0.2f, a1 - 0.2f, Y + 2.72f, Y + 2.82f, "SteelWhite", 0.9f);           // awning
            if (h > 5f)
                for (float a = a0 + 1.0f; a + 1.4f < a1 - 0.6f; a += 2.6f)
                {
                    string pane = rg.Next() < 0.3f ? "WindowLit" : (rg.Next() < 0.2f ? "WindowCool" : "GlassDark"); if (mb.Night && Hash(Mathf.RoundToInt(a * 10f), seed, 41) < 0.6f) pane = "GlassDark";      // at night two of three are dark (FR-687)
                    if (pane == "GlassDark") panel(a, a + 1.4f, Y + 3.9f, Y + 5.3f, pane, 0.02f); else LitWindow(mb, alongX, face + o * 0.02f, o, a, a + 1.4f, Y + 3.9f, Y + 5.3f, HomeCells[Mathf.FloorToInt(Hash(Mathf.RoundToInt(a * 10f), seed, 42) * HomeCells.Length)], pane == "WindowLit" ? "Hi_WinWarm" : "Hi_WinCool");
                    SillMarks(alongX, face, o, a, a + 1.4f, Y + 3.82f, (uint)(seed * 100 + Mathf.RoundToInt(a)));
                    panel(a - 0.08f, a + 1.48f, Y + 3.82f, Y + 3.9f, "WinFrame", 0.10f); panel(a - 0.06f, a + 1.46f, Y + 5.3f, Y + 5.36f, "WinFrame", 0.05f);      // sill, head, middle post, rail
                    panel(a + 0.67f, a + 0.73f, Y + 3.9f, Y + 5.3f, "WinFrame", 0.05f); panel(a, a + 1.4f, Y + 4.40f, Y + 4.44f, "WinFrame", 0.05f);
                }
            if (gable)
            {
                float pitch = Mathf.Tan(30f * Mathf.Deg2Rad);
                if (alongX) Roof(mb, true, r.x0 - 0.3f, r.x1 + 0.3f, r.z0 - 0.3f, r.z1 + 0.3f, Y + h, pitch);   // ridge along z: gable faces the street
                else Roof(mb, false, r.z0 - 0.3f, r.z1 + 0.3f, r.x0 - 0.3f, r.x1 + 0.3f, Y + h, pitch);
            }
            else mb.BoxMM(V3(r.x0 - 0.05f, Y + h, r.z0 - 0.05f), V3(r.x1 + 0.05f, Y + h + 0.3f, r.z1 + 0.05f), "WallWhite", FNoBottom);   // parapet
        }

        /// <summary>What one sees behind a shop window: a room between x0 and x1 of the front's frame, floor, walls, ceiling and what stands in it; its lamp is a Baked
        /// rectangle under the ceiling (AddGlow). kind 0 shop, 2 closed and dark, 4 café (at night the chairs are on the tables and the lamp is off).</summary>
        static void HRoom(MB mb, Vector3 p, Quaternion r, float x0, float x1, float sill, float head, int kind, int seed)
        {
            bool shut = kind == 4 && mb.Night; float D = kind == 2 ? 2.6f : kind == 0 ? 4.8f : 5.4f, H = head + 0.12f, xm = (x0 + x1) * 0.5f, W = x1 - x0; var rg = new Rng((uint)(seed * 6151 + 5));
            string floor = kind == 0 ? "FloorTile" : kind == 4 ? "Desk" : "DeckUnder", wall = kind == 4 ? "Hi_CafeWall" : kind == 0 ? "WallInner" : "Hi_ShopWall", ceil = kind == 4 ? "Hi_CafeWall" : "Ceiling";
            System.Action<Vector3, Vector3, Vector3, Vector3, Vector3, string> q = (a, b, c, d, want, mat) => mb.QuadN(p + r * a, p + r * b, p + r * c, p + r * d, r * want, mat);
            const float f = 0.03f, z0 = 0.08f;
            q(V3(x0, f, z0), V3(x0, f, D), V3(x1, f, D), V3(x1, f, z0), Vector3.up, floor); q(V3(x0, H, z0), V3(x0, H, D), V3(x1, H, D), V3(x1, H, z0), Vector3.down, ceil);
            q(V3(x0, f, D), V3(x0, H, D), V3(x1, H, D), V3(x1, f, D), Vector3.back, wall);
            q(V3(x0, f, z0), V3(x0, H, z0), V3(x0, H, D), V3(x0, f, D), Vector3.right, wall); q(V3(x1, f, z0), V3(x1, H, z0), V3(x1, H, D), V3(x1, f, D), Vector3.left, wall);
            if (kind == 0)
            {
                // shelves along the back wall and two rows in the room (the goods of the picture "shop"), a counter with a register, two rows of ceiling lamps, posters in the window
                int cnt = Mathf.Max(1, Mathf.RoundToInt((W - 2.4f) / 3.5f)); float w = (W - 2.4f) / cnt;
                for (int i = 0; i < cnt; i++) { float x = x0 + 0.1f + (i + 0.5f) * w; LBox(mb, p, r, V3(x, 1.10f, D - 0.2f), V3(w - 0.04f, 2.2f, 0.4f), "WallWhite", FXN | FXP | FYP); ArtQuad(mb, p, r, V3(x, 1.12f, D - 0.41f), "shop", "Hi_Goods", w - 0.06f, 2.16f); }
                for (int row = 0; row < 2; row++)
                {
                    float z = 1.55f + row * 1.45f, l = (W - 2.6f - 0.9f) * 0.5f;
                    for (int i = 0; i < 2; i++)
                    {
                        float x = x0 + 0.55f + l * 0.5f + i * (l + 0.9f) + row * 0.25f; LBox(mb, p, r, V3(x, 0.66f, z + 0.25f), V3(l, 1.32f, 0.5f), "WallWhite", FXN | FXP | FYP | FZP);
                        ArtPart(mb, p, r, V3(x, 0.68f, z - 0.005f), "shop", new Rect((row * 0.13f + i * 0.21f) % 0.3f, 0f, Mathf.Min(0.7f, l / 3.5f), 0.50f), "Hi_Goods", l, 1.26f);
                        for (int k = 0; k < 6; k++) LBox(mb, p, r, V3(x - l * 0.5f + (k + 0.5f) * l / 6f, 1.38f, z + 0.2f), V3(0.26f, rg.Range(0.08f, 0.2f), 0.2f), k % 3 == 0 ? "Hi_Carton" : k % 3 == 1 ? "BellRed" : "SteelWhite", FNoBottom & ~FZP);
                    }
                }
                LBox(mb, p, r, V3(x1 - 1.0f, 0.5f, 2.4f), V3(0.7f, 1.0f, 2.8f), "SteelWhite", FNoBottom & ~FXP); LBox(mb, p, r, V3(x1 - 1.0f, 1.03f, 2.4f), V3(0.76f, 0.05f, 2.86f), "Desk");
                LBox(mb, p, r, V3(x1 - 0.95f, 1.22f, 1.7f), V3(0.34f, 0.34f, 0.36f), "MachineDark", FNoBottom); LBox(mb, p, r, V3(x1 - 0.95f, 1.28f, 3.0f), V3(0.42f, 0.45f, 0.7f), "Stainless", FNoBottom);
                foreach (float z in new[] { 1.1f, 3.0f }) LBox(mb, p, r, V3(xm, H - 0.03f, z), V3(W - 1.0f, 0.05f, 0.16f), "LedPanel", FYN | FZN | FZP);
                ArtQuad(mb, p, r, V3(x0 + 0.65f, 1.5f, 0.075f), "poster_heat", "Hi_Goods"); ArtQuad(mb, p, r, V3(x1 - 0.65f, 1.5f, 0.075f), "poster_festival", "Hi_Goods");
                AddGlow("Shop", p, r, V3(xm, H - 0.08f, D * 0.48f), W - 1.0f, 2.2f, 2.0f, 90f);
            }
            else if (kind == 4)
            {
                // counter with a shelf behind it, a door frame, three tables under three lamps, one picture
                LBox(mb, p, r, V3(xm + 0.8f, 0.52f, D - 1.35f), V3(W * 0.55f, 1.04f, 0.55f), "Hi_CafeWood", FNoBottom); LBox(mb, p, r, V3(xm + 0.8f, 1.06f, D - 1.35f), V3(W * 0.55f + 0.08f, 0.05f, 0.64f), "MachineDark");
                foreach (float y in new[] { 1.45f, 1.85f })
                {
                    LBox(mb, p, r, V3(xm + 0.8f, y, D - 0.13f), V3(W * 0.5f, 0.035f, 0.24f), "Hi_CafeWood", FNoBottom | FYN);
                    for (int k = 0; k < 9; k++) { float bh = rg.Range(0.10f, 0.27f); LBox(mb, p, r, V3(xm + 0.8f + (k - 4) * W * 0.053f, y + 0.02f + bh * 0.5f, D - 0.13f), V3(0.10f, bh, 0.10f), k % 3 == 0 ? "SteelWhite" : k % 3 == 1 ? "MachineDark" : "Hi_Carton", FNoBottom & ~FZP); }
                }
                LBox(mb, p, r, V3(xm + 1.9f, 1.27f, D - 1.35f), V3(0.5f, 0.38f, 0.42f), "Stainless", FNoBottom);
                Frame(mb, "Cafe", p + r * V3(x0 + 1.2f, 0f, D), r, 1.55f, "poster_dolls", false);
                for (int i = 0; i < 3; i++)
                {
                    var t = V3(Mathf.Lerp(x0, x1, 0.2f + 0.3f * i), 0f, i == 1 ? 2.2f : 1.15f);
                    LBox(mb, p, r, t + V3(0f, 0.72f, 0f), V3(0.72f, 0.035f, 0.72f), "Hi_CafeWood"); LBox(mb, p, r, t + V3(0f, 0.36f, 0f), V3(0.07f, 0.70f, 0.07f), "MachineDark", FXN | FXP | FZN | FZP); LBox(mb, p, r, t + V3(0f, 0.045f, 0f), V3(0.42f, 0.03f, 0.42f), "MachineDark", FNoBottom);
                    foreach (float s in new[] { -1f, 1f }) HChair(mb, p + r * (t + (shut ? V3(s * 0.16f, 1.19f, 0f) : V3(s * 0.62f, f, rg.Range(-0.08f, 0.08f)))), r * Yaw(s * 90f + rg.Range(-14f, 14f)) * (shut ? Quaternion.Euler(180f, 0f, 0f) : Quaternion.identity), "Hi_CafeWood");
                    LBox(mb, p, r, t + V3(0f, (H + 1.75f) * 0.5f, 0f), V3(0.012f, H - 1.75f, 0.012f), "HandrailBlack", FXN | FXP | FZN | FZP); LBox(mb, p, r, t + V3(0f, 1.68f, 0f), V3(0.20f, 0.15f, 0.20f), shut ? "LedOff" : "WindowLit");
                }
                if (!shut) AddGlow("Cafe", p, r, V3(xm, H - 0.08f, D * 0.45f), W - 1.5f, 2.4f, 1.5f, 90f, new Color(1f, 0.72f, 0.44f));
            }
            else
            {
                // closed for good: a chair and two cartons behind the pane, a blind half down, a shelf without goods
                HChair(mb, p + r * V3(xm - 0.35f, f, 0.75f), r * Yaw(200f), "Hi_CafeWood"); LBox(mb, p, r, V3(xm + 0.55f, f + 0.17f, 0.8f), V3(0.48f, 0.34f, 0.36f), "Hi_Carton", FNoBottom); LBox(mb, p, r * Yaw(12f), V3(xm + 0.42f, f + 0.46f, 0.92f), V3(0.38f, 0.24f, 0.30f), "Hi_Carton", FNoBottom);
                for (int k = 0; k < 9; k++) LBox(mb, p, r, V3(Mathf.Lerp(x0, x1, 0.27f), head - 0.10f - k * 0.10f, 0.16f), V3(W * 0.5f, 0.085f, 0.012f), "SteelWhite", FZN | FYP | FYN);
                for (int k = 0; k < 4; k++) LBox(mb, p, r, V3(x1 - 0.9f, 0.35f + k * 0.45f, D - 0.22f), V3(1.5f, 0.03f, 0.40f), "SteelWhite", FNoBottom | FYN);
                foreach (float x in new[] { x1 - 1.64f, x1 - 0.16f }) LBox(mb, p, r, V3(x, 0.9f, D - 0.22f), V3(0.04f, 1.8f, 0.40f), "SteelWhite", FXN | FXP | FZN | FYP);
                AddGlow("Closed", p, r, V3(xm, H - 0.08f, D * 0.4f), W - 1.0f, 1.2f, 0.4f, 90f);      // what falls in from the street: enough to see the chair
            }
        }

        /// <summary>A plain chair (54 triangles), the sitter looks along local -z.</summary>
        static void HChair(MB mb, Vector3 p, Quaternion r, string mat)
        {
            LBox(mb, p, r, V3(0f, 0.44f, 0f), V3(0.40f, 0.035f, 0.40f), mat); LBox(mb, p, r, V3(0f, 0.72f, 0.19f), V3(0.38f, 0.20f, 0.025f), mat);
            foreach (float x in new[] { -0.18f, 0.18f }) { LBox(mb, p, r, V3(x, 0.41f, 0.18f), V3(0.03f, 0.82f, 0.03f), mat, FXN | FXP | FZN | FZP); LBox(mb, p, r, V3(x, 0.22f, -0.18f), V3(0.03f, 0.44f, 0.03f), mat, FXN | FXP | FZN | FZP); }
        }

        /// <summary>Covered bike parking: posts, a light roof, rows of racks and bicycles as pictures (BikeCard; deterministic gaps, no two alike in place, lean and turn).</summary>
        static void HBikePark(MB mb, MB bikes, HRect r, int seed)
        {
            float Y = RailLayout.PlazaY, rh = 2.4f;
            bool alongX = r.x1 - r.x0 >= r.z1 - r.z0;
            float a0 = alongX ? r.x0 : r.z0, a1 = alongX ? r.x1 : r.z1, p0 = alongX ? r.z0 : r.x0, p1 = alongX ? r.z1 : r.x1;
            for (float a = a0 + 0.3f; a <= a1 - 0.2f; a += 5f)
                foreach (float p in new[] { p0 + 0.3f, p1 - 0.3f })
                    BoxAP(mb, alongX, a - 0.05f, a + 0.05f, p - 0.05f, p + 0.05f, Y, Y + rh, "PoleGrey", FNoBottom);
            BoxAP(mb, alongX, a0, a1, p0, p1, Y + rh, Y + rh + 0.06f, "ShelterRoof");
            foreach (var l in HBikeLamps) if (r.Contains(l.x, l.y, 0f)) { bool on = mb.Night ? l.z > 0f : true; mb.BoxMM(V3(l.x - 0.62f, Y + rh - 0.07f, l.y - 0.06f), V3(l.x + 0.62f, Y + rh, l.y + 0.06f), on ? "LedPanel" : "LedOff", FAll & ~FYP); }      // the tubes over the lamps of HBuildLights
            mb.QuadN(V3(r.x0, Y + 0.003f, r.z0), V3(r.x0, Y + 0.003f, r.z1), V3(r.x1, Y + 0.003f, r.z1), V3(r.x1, Y + 0.003f, r.z0), Vector3.up, "Asphalt");
            var rg = new Rng((uint)(seed * 40503u + 7u));
            int rows = Mathf.Max(1, Mathf.FloorToInt((p1 - p0 - 0.6f) / 2.6f));
            for (int row = 0; row < rows; row++)
            {
                float pc = p0 + 0.3f + 1.3f + row * 2.6f;
                BoxAP(mb, alongX, a0 + 0.3f, a1 - 0.3f, pc - 0.02f, pc + 0.02f, Y + 0.25f, Y + 0.3f, "Stainless");
                for (float a = a0 + 0.6f; a < a1 - 0.6f; a += 0.6f)
                {
                    if (rg.Next() < Mathf.Lerp(0.30f, 0.95f, (alongX ? a - a0 : a1 - a) / (a1 - a0))) continue;      // full at the station end, nearly empty at the other (FR-687)
                    // across the rack, most of them nose first; the rack holds the front wheel, so the rear ends stand unevenly
                    bool back = rg.Next() < 0.12f; float off = rg.Range(-0.10f, 0.14f); var at = alongX ? V3(a, Y, pc + off) : V3(pc + off, Y, a);
                    BikeCard(bikes, at, Yaw((alongX ? 0f : 90f) + (back ? 180f : 0f) + rg.Range(-7f, 7f)) * Quaternion.Euler(0f, 0f, rg.Range(-7f, 7f)), (int)(rg.Next() * 4f) % 4);
                }
            }
        }

        // ================================================================== North plaza

        static void HBuildNorthPlaza(Transform geo, Transform cols)
        {
            var parent = Node(geo, "NorthPlaza").transform;
            var pc = Node(cols, "NorthPlaza").transform;
            var R = HNorthPlaza; float Y = RailLayout.PlazaY, ay = Y - 0.15f;
            Vector2 lx = HCfg.NLoopX, lz = HCfg.NLoopZ, acc = HCfg.NAccessZ;
            var ground = new MB("Hi_NorthGround");
            var props = new MB("Hi_NorthProps"); var shafts = new MB("Hi_NorthPoles");
            var shops = new MB("Hi_NorthShops"); var rooms = new MB("Hi_NorthRooms"); var panes = new MB("Hi_NorthPanes"); var bikes = new MB("Hi_NorthBikes");

            // ---- paving round the loop, the one-way loop road and its way out west, the planted island
            HWalk(ground, pc, "Walk_S", R.x0, R.x1, R.z0, lz.x);
            HWalk(ground, pc, "Walk_N", R.x0, R.x1, lz.y, R.z1);
            HWalk(ground, pc, "Walk_W", R.x0, lx.x, lz.x, acc.x);
            HWalk(ground, pc, "Walk_E", lx.y, R.x1, lz.x, lz.y);
            ground.BoxMM(V3(lx.x, ay - 0.15f, lz.x), V3(lx.y, ay, lz.y), "Asphalt", FYP);
            ground.BoxMM(V3(R.x0, ay - 0.15f, acc.x), V3(lx.x, ay, acc.y), "Asphalt", FYP);
            ColMM(pc, "Loop", V3(lx.x, ay - 0.15f, lz.x), V3(lx.y, ay, lz.y));
            ColMM(pc, "Access", V3(R.x0, ay - 0.15f, acc.x), V3(lx.x, ay, acc.y));
            float lw = 0.15f;
            foreach (var k in new[] { new Vector4(lx.x + 0.3f, lz.x + 0.3f, lx.y - 0.3f, lz.x + 0.3f + lw), new Vector4(lx.x + 0.3f, lz.y - 0.3f - lw, lx.y - 0.3f, lz.y - 0.3f),
                                      new Vector4(lx.y - 0.3f - lw, lz.x + 0.3f, lx.y - 0.3f, lz.y - 0.3f) })
                ground.QuadN(V3(k.x, ay + 0.002f, k.y), V3(k.x, ay + 0.002f, k.w), V3(k.z, ay + 0.002f, k.w), V3(k.z, ay + 0.002f, k.y), Vector3.up, "RoadLine");
            // one-way arrows (white bars) on the loop: anticlockwise seen from above
            for (int i = 0; i < 3; i++)
            {
                float ax = lx.x + 5f + i * 7f, azS = (lz.x + HCfg.NIslandZ.x) * 0.5f;
                ground.QuadN(V3(ax, ay + 0.003f, azS - 0.1f), V3(ax, ay + 0.003f, azS + 0.1f), V3(ax + 2.2f, ay + 0.003f, azS + 0.1f), V3(ax + 2.2f, ay + 0.003f, azS - 0.1f), Vector3.up, "RoadLine");
                ground.TriN(V3(ax + 2.2f, ay + 0.003f, azS - 0.45f), V3(ax + 2.2f, ay + 0.003f, azS + 0.45f), V3(ax + 3.0f, ay + 0.003f, azS), Vector3.up, "RoadLine");
            }
            var ix = HCfg.NIslandX; var iz = HCfg.NIslandZ;
            HPlantedIsland(props, pc, "Island", ix.x, ix.y, iz.x, iz.y, 211);

            // ---- community-bus stop and taxi pole on the loop's west side (research §2 / Tobu map), a bench
            {
                var pole = V3(lx.x - 0.5f, Y, (lz.x + acc.x) * 0.5f + 2f);
                props.Cyl(pole, 0.045f, 2.55f, 10, "PoleGrey");
                props.Disc(pole + V3(0f, 2.3f, 0f), Vector3.right, 0.24f, 0.03f, 20, "SignPlate");
                SignWall("bus_stop_1", pole + V3(0.017f, 2.3f, 0f), Vector3.right);
                SignWall("bus_stop_1", pole + V3(-0.017f, 2.3f, 0f), Vector3.left);
                props.BoxMM(pole + V3(-0.03f, 1.05f, 0.05f), pole + V3(0.03f, 1.6f, 0.45f), "SignPlate");
                props.BoxMM(pole + V3(-0.15f, 0f, -0.15f), pole + V3(0.15f, 0.08f, 0.15f), "Kerb");
                ColMM(pc, "BusPole", pole - V3(0.15f, 0f, 0.15f), pole + V3(0.15f, 2.5f, 0.15f));
                var tp = V3(lx.x - 0.5f, Y, lz.x + 2.5f);
                props.Cyl(tp, 0.045f, 2.6f, 10, "PoleGrey");
                var ts = SignSize("taxi");
                props.BoxMM(tp + V3(-0.015f, 2.2f - ts.y * 0.5f - 0.03f, -ts.x * 0.5f - 0.03f), tp + V3(0.015f, 2.2f + ts.y * 0.5f + 0.03f, ts.x * 0.5f + 0.03f), "SignPlate");
                SignWall("taxi", tp + V3(0.017f, 2.2f, 0f), Vector3.right);
                SignWall("taxi", tp + V3(-0.017f, 2.2f, 0f), Vector3.left);
                ColMM(pc, "TaxiPole", tp - V3(0.15f, 0f, 0.15f), tp + V3(0.15f, 2.5f, 0.15f));
                float bx = R.x0 + 1.2f, bz = pole.z - 3f;
                props.BoxMM(V3(bx - 0.25f, Y + 0.42f, bz - 0.9f), V3(bx + 0.25f, Y + 0.46f, bz + 0.9f), "Stainless");
                foreach (float z in new[] { bz - 0.7f, bz + 0.7f }) props.BoxMM(V3(bx - 0.2f, Y, z - 0.03f), V3(bx + 0.2f, Y + 0.42f, z + 0.03f), "Stainless");
                ColMM(pc, "Bench", V3(bx - 0.25f, Y, bz - 0.9f), V3(bx + 0.25f, Y + 0.46f, bz + 0.9f));
            }

            // ---- police box (交番) facade north of the exit: no name, red lamp over the door (koban_lamp)
            {
                var kx = HCfg.KobanX; float kz0 = R.z1, kz1 = R.z1 + 5f, kh = 6.6f;
                props.BoxMM(V3(kx.x, Cfg.GroundY, kz0), V3(kx.y, kh, kz1), "KobanWall", FNoBottom);
                props.BoxMM(V3(kx.x - 0.1f, kh, kz0 - 0.1f), V3(kx.y + 0.1f, kh + 0.5f, kz1 + 0.1f), "WallWhite", FNoBottom);
                float kc = (kx.x + kx.y) * 0.5f;
                props.BoxMM(V3(kc - 0.8f, Y, kz0 - 0.03f), V3(kc + 0.6f, Y + 2.3f, kz0), "GlassDark", FZN | FXN | FXP | FYP);
                LitWindow(props, true, kz0 - 0.03f, -1f, kx.x + 0.4f, kc - 1.2f, Y + 0.9f, Y + 2.2f, 10, "Hi_WinCool");
                for (int w = 0; w < 2; w++)
                    props.BoxMM(V3(kx.x + 0.6f + w * 2.3f, 3.9f, kz0 - 0.03f), V3(kx.x + 2.0f + w * 2.3f, 5.5f, kz0), "GlassDark", FZN | FXN | FXP | FYP | FYN);
                props.BoxMM(V3(kc - 1.3f, Y + 2.6f, kz0 - 1.0f), V3(kc + 1.1f, Y + 2.72f, kz0), "SteelWhite");
                var lamp = V3(kc - 0.1f, Y + 3.15f, kz0 - 0.32f);
                props.BoxMM(lamp - V3(0.04f, 0f, -0.04f), lamp + V3(0.04f, 0.04f, 0.32f), "Steel");
                props.Box(lamp, V3(0.32f, 0.32f, 0.32f), Quaternion.identity, "KobanRed");
                SignWall("koban_lamp", lamp + V3(0f, 0f, -0.162f), Vector3.back);
            }

            // ---- shop fronts round the plaza (research §2: convenience store, a café in a dark-blue gabled house, a bank, a 2-storey shop
            // building; no names). North edge (fronts face -z), west side across the west street (fronts face +x)
            var north = new[]
            {
                new { r = new HRect(R.x0, R.x0 + 10f, R.z1, R.z1 + 10f), h = 6.8f, mat = "Hi_CafeBlue", k = 4, g = true },
                new { r = new HRect(R.x0 + 10.5f, R.x0 + 20f, R.z1, R.z1 + 12f), h = 4.2f, mat = "Hi_ShopWall", k = 0, g = false },
                new { r = new HRect(R.x0 + 20.5f, R.x0 + 30f, R.z1, R.z1 + 11f), h = 7.0f, mat = "Hi_ShopWall", k = 2, g = false },
                new { r = new HRect(R.x0 + 30.5f, HCfg.KobanX.x - 0.5f, R.z1, R.z1 + 10f), h = 7.0f, mat = "WallWhite", k = 1, g = false },
                new { r = new HRect(HCfg.KobanX.y + 0.5f, HCfg.KobanX.y + 13f, R.z1, R.z1 + 10f), h = 7.2f, mat = "Hi_ShopWall", k = 2, g = false },
            };
            for (int i = 0; i < north.Length; i++) HShop(shops, rooms, panes, north[i].r, Vector3.back, north[i].h, north[i].mat, north[i].k, north[i].g, 300 + i);
            float wx1 = HCfg.NWestStreetX.x - 2f;
            var west = new[] { new Vector2(R.z0 + 1f, R.z0 + 9f), new Vector2(R.z0 + 10f, R.z0 + 18f), new Vector2(R.z0 + 19.5f, R.z0 + 27.5f), new Vector2(R.z0 + 29f, R.z1 + 1f) };
            var fromPlaza = Rect.MinMaxRect(wx1 + 1f, -40f, 110f, R.z1 + 25f);
            for (int i = 0; i < west.Length; i++)                                      // houses across the west street with the town's facades (FR-363)
                TownHouse(shops, wx1 - 5f - (i % 2) * 0.8f, (west[i].x + west[i].y) * 0.5f, 10f, west[i].y - west[i].x, Cfg.GroundY, i == 1 ? 9f : 6.2f, i % 2 == 0, 900 + i, fromPlaza);

            // ---- bicycles: two of the town's own at the railing, one fallen, three in front of the café (FR-484)
            TownKit("Prop_Bicycle", "Bike_0", V3(-1.3f, Y, R.z0 + 1.05f), Yaw(8f) * Quaternion.Euler(0f, 0f, 4f), gone: BikeGone); TownKit("Prop_Bicycle", "Bike_1", V3(-0.4f, Y, R.z0 + 1.0f), Yaw(-11f) * Quaternion.Euler(0f, 0f, 5f), -1, "IW_Bike_Frame", "IW_Bike_Frame_3", gone: BikeGone);
            TownKit("Prop_Bicycle", "Bike_Fallen", V3(1.0f, Y + 0.02f, R.z0 + 1.35f), Yaw(38f) * Quaternion.Euler(0f, 0f, 72f), -1, "IW_Bike_Frame", "IW_Bike_Frame_1", gone: BikeGone);
            ColMM(pc, "Bikes", V3(-1.7f, Y, R.z0 + 0.1f), V3(0f, Y + 1.1f, R.z0 + 2.0f)); ColMM(pc, "Bike_Fallen", V3(-0.2f, Y, R.z0 + 0.7f), V3(1.6f, Y + 0.45f, R.z0 + 2.1f));
            for (int i = 0; i < 3; i++) BikeCard(bikes, V3(R.x0 + 1.6f + i * 0.7f, Y, R.z1 - 1.05f), Yaw(170f + i * 11f) * Quaternion.Euler(0f, 0f, 5f), i + 1);
            ColMM(pc, "Bikes_Cafe", V3(R.x0 + 1.3f, Y, R.z1 - 2.05f), V3(R.x0 + 3.35f, Y + 1.1f, R.z1));                      // up to the boundary: nobody squeezes in behind them (FR-525)

            // ---- lamp poles, vending machines at the stair foot, planters
            foreach (var p in HNorthPoles) HPole(props, shafts, pc, p, (p.x > HCfg.NIslandX.x && p.x < HCfg.NIslandX.y && p.y > HCfg.NIslandZ.x && p.y < HCfg.NIslandZ.y) ? Y + 0.27f : Y);
            HVending(pc, "Vending_0", V3(HL.NorthStairX.x - 2.9f, Y, R.z0 + 0.05f), Vector3.forward, 0);
            HVending(pc, "Vending_1", V3(HL.NorthStairX.x - 1.8f, Y, R.z0 + 0.05f), Vector3.forward, 1);
            foreach (var pl in new[] { new Vector4(R.x0 + 4f, R.z0 + 2f, R.x0 + 7f, R.z0 + 4f), new Vector4(lx.y + 4f, lz.x + 4f, lx.y + 6f, lz.y - 4f) })
            {
                props.BoxMM(V3(pl.x, Y, pl.y), V3(pl.z, Y + 0.5f, pl.w), "Kerb", FNoBottom);
                props.BoxMM(V3(pl.x + 0.12f, Y + 0.5f, pl.y + 0.12f), V3(pl.z - 0.12f, Y + 0.52f, pl.w - 0.12f), "Soil", FYP);
                Shrubs(props, pl.x + 0.3f, pl.z - 0.3f, pl.y + 0.3f, pl.w - 0.3f, Y + 0.52f, (int)(pl.x * 13 + pl.y * 7));
                ColMM(pc, "Planter_" + F2(pl.x) + "_" + F2(pl.y), V3(pl.x, Y, pl.y), V3(pl.z, Y + 1.0f, pl.w));
            }

            // ---- railing along the plaza's south edge (car park, building and bike parking beyond), hedge on the east edge
            float sx0 = HL.NorthStairX.x - 0.2f, sx1 = HL.NorthStairX.y + 0.2f;
            foreach (var sp in new[] { new Vector2(R.x0, sx0 - 3.2f), new Vector2(sx1, R.x1) })
            {
                if (sp.y - sp.x < 0.1f) continue;
                for (float x = sp.x; x <= sp.y + 1e-3f; x += 2f) props.BoxMM(V3(x - 0.03f, Y, R.z0 - 0.03f), V3(x + 0.03f, Y + 1.1f, R.z0 + 0.03f), "FenceGrey", FNoBottom);
                props.BoxMM(V3(sp.x, Y + 1.05f, R.z0 - 0.03f), V3(sp.y, Y + 1.1f, R.z0 + 0.03f), "FenceGrey");
                props.BoxMM(V3(sp.x, Y + 0.5f, R.z0 - 0.02f), V3(sp.y, Y + 0.54f, R.z0 + 0.02f), "FenceGrey");
            }
            Hedge(props, V3(R.x1 + 0.1f, Y - 0.2f, R.z0 + 0.5f), V3(R.x1 + 0.9f, Y + 0.9f, R.z1 - 0.5f));

            // ---- invisible boundary (no exits: the plaza ends here)
            ColMM(pc, "Bound_W", V3(R.x0 - 0.3f, Y - 0.2f, R.z0 - 0.3f), V3(R.x0, Y + 4f, R.z1 + 0.3f));
            ColMM(pc, "Bound_E", V3(R.x1, Y - 0.2f, R.z0 - 0.3f), V3(R.x1 + 0.3f, Y + 4f, R.z1 + 0.3f));
            ColMM(pc, "Bound_N", V3(R.x0, Y - 0.2f, R.z1 - 0.3f), V3(R.x1, Y + 4f, R.z1));
            ColMM(pc, "Bound_S_W", V3(R.x0, Y - 0.2f, R.z0 - 0.3f), V3(sx0, Y + 4f, R.z0));
            ColMM(pc, "Bound_S_E", V3(sx1, Y - 0.2f, R.z0 - 0.3f), V3(R.x1, Y + 4f, R.z0));

            // ---- beyond the plaza: car park north of track 2 west of the building, bike parking east of it (research §4)
            var crng = new Rng(0x5EEDu);
            string[] bodies = { "Hi_CarBody0", "Hi_CarBody1", "Hi_CarBody2", "Hi_CarBody3" }; int parked = 0;
            foreach (var cx in new[] { HCfg.NCarParkX, HCfg.NCarPark2X })
            {
                var cp = new HRect(cx.x, cx.y, HCfg.NCarParkZ.x, HCfg.NCarParkZ.y);
                ground.BoxMM(V3(cp.x0, ay - 0.15f, cp.z0), V3(cp.x1, ay, cp.z1), "Asphalt", FYP);
                foreach (float rowZ in new[] { cp.z0 + 3.2f, cp.z1 - 3.2f })
                    for (float x = cp.x0 + 1.5f; x + 2.5f < cp.x1; x += 2.5f)
                    {
                        ground.QuadN(V3(x, ay + 0.002f, rowZ - 2.5f), V3(x, ay + 0.002f, rowZ + 2.5f), V3(x + 0.12f, ay + 0.002f, rowZ + 2.5f), V3(x + 0.12f, ay + 0.002f, rowZ - 2.5f), Vector3.up, "RoadLine");
                        float pr = crng.Next(), bi = crng.Next();
                        if (pr >= 0.55f) continue; int k = (int)(bi * 64f); var way = Yaw(k % 3 == 0 ? 180f : 0f);
                        // the row at the plaza's railing: cars of the town (their far version); the others are pictures from the train and the platform
                        if (cx.y > R.x0 && rowZ > cp.z0 + 5f) KitCar(null, "Parked_" + parked++, V3(x + 1.25f, ay, rowZ), way, k % 4, k / 4 % 8); else FarCar(props, V3(x + 1.25f, ay, rowZ), way * Yaw(90f), 3.5f + k % 5 * 0.2f, bodies[k % 4]);
                    }
            }
            HBikePark(props, bikes, new HRect(HCfg.NBikeX.x, HCfg.NBikeX.y, HCfg.NBikeZ.x, HCfg.NBikeZ.y), 401);

            Emit(ground, parent);
            Emit(props, parent); EmitShafts(shafts, parent);
            Emit(shops, parent); Emit(rooms, parent, Lit.Lightmap, HCfg.RoomLightmapScale); Emit(panes, parent, Lit.Probe); Emit(bikes, parent, Lit.Lightmap, 0.35f);
            Log("north plaza x " + F2(R.x0) + ".." + F2(R.x1) + " z " + F2(R.z0) + ".." + F2(R.z1) + ": loop road, island, bus stop, taxi pole, police box, " + (north.Length + west.Length) +
                " shop fronts, car park, bike parking, boundary");
        }

        /// <summary>North plaza lamp poles; the first one (nearest the stair foot) gets a Mixed light.</summary>
        static Vector2[] HNorthPoles
        {
            get
            {
                var R = HNorthPlaza;
                return new[] { new Vector2(HL.NorthStairX.x - 5f, R.z0 + 4f), new Vector2(R.x0 + 3f, R.z0 + 4f), new Vector2(R.x0 + 3f, R.z1 - 3f), new Vector2(HL.NorthStairX.y - 4f, R.z1 - 3f),
                               new Vector2((HCfg.NIslandX.x + HCfg.NIslandX.y) * 0.5f, (HCfg.NIslandZ.x + HCfg.NIslandZ.y) * 0.5f), new Vector2(R.x1 - 1.5f, (HCfg.NLoopZ.x + HCfg.NLoopZ.y) * 0.5f) };
            }
        }

        // ================================================================== South plaza

        static void HBuildSouthPlaza(Transform geo, Transform cols)
        {
            var parent = Node(geo, "SouthPlaza").transform;
            var pc = Node(cols, "SouthPlaza").transform;
            var R = HSouthPlaza; float Y = RailLayout.PlazaY, ay = Y - 0.15f;
            Vector2 lx = HL.SouthLoopX, lz = HL.SouthLoopZ;
            var ground = new MB("Hi_SouthGround");
            var props = new MB("Hi_SouthProps"); var shafts = new MB("Hi_SouthPoles");
            var shops = new MB("Hi_SouthShops"); var rooms = new MB("Hi_SouthRooms"); var panes = new MB("Hi_SouthPanes"); var bikes = new MB("Hi_SouthBikes");

            HWalk(ground, pc, "Walk_N", R.x0, R.x1, lz.y, R.z1);
            HWalk(ground, pc, "Walk_S", R.x0, R.x1, R.z0, lz.x);
            HWalk(ground, pc, "Walk_W", R.x0, lx.x, lz.x, lz.y);
            HWalk(ground, pc, "Walk_E", lx.y, R.x1, lz.x, lz.y);
            ground.BoxMM(V3(lx.x, ay - 0.15f, lz.x), V3(lx.y, ay, lz.y), "Asphalt", FYP);
            ColMM(pc, "Loop", V3(lx.x, ay - 0.15f, lz.x), V3(lx.y, ay, lz.y));
            // edge lines, drop-off bays on the north side (research "Proposed game layout")
            float lw = 0.15f;
            foreach (var k in new[] { new Vector4(lx.x + 0.3f, lz.x + 0.3f, lx.y - 0.3f, lz.x + 0.3f + lw), new Vector4(lx.x + 0.3f, lz.x + 0.3f, lx.x + 0.3f + lw, lz.y - 0.3f),
                                      new Vector4(lx.y - 0.3f - lw, lz.x + 0.3f, lx.y - 0.3f, lz.y - 0.3f) })
                ground.QuadN(V3(k.x, ay + 0.002f, k.y), V3(k.x, ay + 0.002f, k.w), V3(k.z, ay + 0.002f, k.w), V3(k.z, ay + 0.002f, k.y), Vector3.up, "RoadLine");
            float bay0 = lz.y - 2.6f;
            ground.QuadN(V3(lx.x + 3f, ay + 0.002f, bay0 - lw), V3(lx.x + 3f, ay + 0.002f, bay0), V3(lx.y - 3f, ay + 0.002f, bay0), V3(lx.y - 3f, ay + 0.002f, bay0 - lw), Vector3.up, "RoadLine");
            for (float x = lx.x + 3f; x <= lx.y - 3f + 1e-3f; x += 6f)
                ground.QuadN(V3(x, ay + 0.002f, bay0), V3(x, ay + 0.002f, lz.y - 0.3f), V3(x + lw, ay + 0.002f, lz.y - 0.3f), V3(x + lw, ay + 0.002f, bay0), Vector3.up, "RoadLine");
            var ix = HCfg.SIslandX; var iz = HCfg.SIslandZ;
            HPlantedIsland(props, pc, "Island", ix.x, ix.y, iz.x, iz.y, 233);
            // one white van-like vehicle in a drop-off bay (research §2, aerial), one more car
            KitCar(pc, "Van", V3(lx.x + 9f + 3f, ay, bay0 + 1.3f), Yaw(90f), 2, 0, 8f); KitCar(pc, "Car", V3(lx.x + 21f + 3f, ay, bay0 + 1.3f), Yaw(-90f), 0, 6, 8f);      // the near version (13,000 triangles) only up to 8 m
            TownKit("Prop_Bicycle", "Bike_0", V3(R.x1 - 1.1f, Y, R.z0 + 2.2f), Yaw(-90f) * Quaternion.Euler(0f, 0f, 4f), gone: BikeGone); TownKit("Prop_Bicycle", "Bike_1", V3(R.x1 - 1.0f, Y, R.z0 + 3.1f), Yaw(-81f) * Quaternion.Euler(0f, 0f, 5f), -1, "IW_Bike_Frame", "IW_Bike_Frame_2", gone: BikeGone);
            ColMM(pc, "Bikes", V3(R.x1 - 2.1f, Y, R.z0 + 1.8f), V3(R.x1, Y + 1.1f, R.z0 + 3.5f));

            // ---- covered bike parking east of the plaza (beyond its boundary), shop fronts west of it
            HBikePark(props, bikes, new HRect(HL.SouthBikeX.x, HL.SouthBikeX.y, HCfg.SBikeZ.x, HCfg.SBikeZ.y), 431);
            float fx = R.x0 - 1.0f;
            HShop(shops, rooms, panes, new HRect(fx - 10f, fx, R.z0 + 2f, R.z0 + 12f), Vector3.right, 7.0f, "Hi_ShopWall", 0, false, 500);
            HShop(shops, rooms, panes, new HRect(fx - 10f, fx, R.z0 + 13f, R.z0 + 25f), Vector3.right, 6.8f, "WallWhite", 1, false, 501);

            // ---- lamp poles, vending machines by the stair foot, a bench on the forecourt
            foreach (var p in HSouthPoles) HPole(props, shafts, pc, p, (p.x > ix.x && p.x < ix.y && p.y > iz.x && p.y < iz.y) ? Y + 0.27f : Y);
            float vx = HL.SouthStairX.y + 1.4f, vz = HL.SouthStairBottomZ - 1.2f;
            HVending(pc, "Vending_0", V3(vx + 0.85f, Y, vz), Vector3.left, 0);
            HVending(pc, "Vending_1", V3(vx + 0.85f, Y, vz - 1.1f), Vector3.left, 1);
            {
                float bx = HL.SouthStairX.x - 2.5f, bz = HL.SouthStairBottomZ - 3f;
                props.BoxMM(V3(bx - 0.9f, Y + 0.42f, bz - 0.25f), V3(bx + 0.9f, Y + 0.46f, bz + 0.25f), "Stainless");
                foreach (float x in new[] { bx - 0.7f, bx + 0.7f }) props.BoxMM(V3(x - 0.03f, Y, bz - 0.2f), V3(x + 0.03f, Y + 0.42f, bz + 0.2f), "Stainless");
                ColMM(pc, "Bench", V3(bx - 0.9f, Y, bz - 0.25f), V3(bx + 0.9f, Y + 0.46f, bz + 0.25f));
            }
            // low hedge along the west and south edges, railing along the line fence side
            Hedge(props, V3(R.x0 - 0.9f, Y - 0.2f, R.z0 + 0.5f), V3(R.x0 - 0.1f, Y + 0.9f, R.z1 - 0.5f));
            Hedge(props, V3(R.x0 + 0.5f, Y - 0.2f, R.z0 - 0.9f), V3(R.x1 - 0.5f, Y + 0.9f, R.z0 - 0.1f));

            // ---- invisible boundary (no exits)
            ColMM(pc, "Bound_W", V3(R.x0 - 0.3f, Y - 0.2f, R.z0 - 0.3f), V3(R.x0, Y + 4f, R.z1 + 0.3f));
            ColMM(pc, "Bound_E", V3(R.x1, Y - 0.2f, R.z0 - 0.3f), V3(R.x1 + 0.3f, Y + 4f, R.z1 + 0.3f));
            ColMM(pc, "Bound_S", V3(R.x0, Y - 0.2f, R.z0 - 0.3f), V3(R.x1, Y + 4f, R.z0));
            ColMM(pc, "Bound_N", V3(R.x0, Y - 0.2f, R.z1), V3(R.x1, Y + 4f, R.z1 + 0.3f));

            Emit(ground, parent);
            Emit(props, parent); EmitShafts(shafts, parent);
            Emit(shops, parent); Emit(rooms, parent, Lit.Lightmap, HCfg.RoomLightmapScale); Emit(panes, parent, Lit.Probe); Emit(bikes, parent, Lit.Lightmap, 0.35f);
            Log("south plaza x " + F2(R.x0) + ".." + F2(R.x1) + " z " + F2(R.z0) + ".." + F2(R.z1) + ": car loop, planted island, drop-off bays, van, covered bike parking, 2 shop fronts, boundary");
        }

        /// <summary>South plaza lamp poles; the first one (by the South spawn) gets a Mixed light.</summary>
        static Vector2[] HSouthPoles
        {
            get
            {
                var R = HSouthPlaza;
                return new[] { new Vector2(HL.SouthStairX.x - 5f, HL.SouthStairBottomZ - 5f), new Vector2(R.x0 + 1f, R.z1 - 2f), new Vector2(HL.SouthLoopX.y - 2f, R.z1 - 2f),
                               new Vector2(R.x0 + 1f, R.z0 + 1f), new Vector2((HCfg.SIslandX.x + HCfg.SIslandX.y) * 0.5f, (HCfg.SIslandZ.x + HCfg.SIslandZ.y) * 0.5f),
                               new Vector2(R.x1 - 1.5f, HL.SouthStairTopZ - 6f) };
            }
        }

        // ================================================================== surroundings

        /// <summary>A place far out on the line, where only the sky gives light: what stands beyond the station reads its light there (FR-680).</summary>
        static Vector3 HFarLight(float sx, float sz) { return V3(sx * 150f, 3.8f, sz * 6f); }

        /// <summary>A probe-lit mesh reads the light probes at `at` and not at the centre of its bounds (large meshes: that centre can be anywhere).</summary>
        static void LightFrom(GameObject go, Vector3 at)
        {
            if (go == null) return;
            go.GetComponent<MeshRenderer>().probeAnchor = Anchor(go.transform, "LightAnchor", at, Quaternion.identity);
        }

        static void HBuildSurroundings(Transform geo, Transform cols)
        {
            var parent = Node(geo, "Surroundings").transform;
            float Y = RailLayout.PlazaY, gy = Cfg.GroundY, ry = Y - 0.15f, fz = HL.FenceZ;
            float lc0 = HL.LevelCrossingX0, lc1 = HL.LevelCrossingX1;

            // ---- streets: the west street on the north side (with the loop's way out), the narrow street along track 1 west of the south
            // plaza, the arterial road over the level crossing at the east end (research §4)
            var road = new MB("Hi_Roads");
            System.Action<float, float, float, float> asphalt = (x0, x1, z0, z1) => road.BoxMM(V3(x0, ry - 0.15f, z0), V3(x1, ry, z1), "Asphalt", FYP);
            System.Action<float, float, float, float> walk = (x0, x1, z0, z1) => road.BoxMM(V3(x0, gy, z0), V3(x1, Y, z1), "Paving", FYP | FXN | FXP | FZN | FZP);
            System.Action<float, float, float, bool> dashes = (a0, a1, p, alongX) =>
            {
                for (float a = a0; a < a1 - 3f; a += 6f)
                    if (alongX) road.QuadN(V3(a, ry + 0.002f, p - 0.075f), V3(a, ry + 0.002f, p + 0.075f), V3(a + 3f, ry + 0.002f, p + 0.075f), V3(a + 3f, ry + 0.002f, p - 0.075f), Vector3.up, "RoadLine");
                    else road.QuadN(V3(p - 0.075f, ry + 0.002f, a), V3(p - 0.075f, ry + 0.002f, a + 3f), V3(p + 0.075f, ry + 0.002f, a + 3f), V3(p + 0.075f, ry + 0.002f, a), Vector3.up, "RoadLine");
            };
            var ws = HCfg.NWestStreetX; var acc = HCfg.NAccessZ; float nTop = 260f;
            asphalt(ws.x, ws.y, fz + 1.5f, nTop);
            asphalt(ws.y, HNorthPlaza.x0, acc.x, acc.y);
            dashes(fz + 2f, nTop, (ws.x + ws.y) * 0.5f, false);
            walk(ws.y, HNorthPlaza.x0, fz + 1.5f, acc.x); walk(ws.y, HNorthPlaza.x0, acc.y, nTop);
            walk(ws.x - 2f, ws.x, fz + 1.5f, nTop);
            var ss = HCfg.SouthStreetZ; float sx1 = HCfg.SouthStreetX1, sLeft = -260f;
            asphalt(sLeft, sx1, ss.x, ss.y);
            dashes(sLeft, sx1, (ss.x + ss.y) * 0.5f, true);
            walk(sLeft, sx1 - 1f, ss.x - 2f, ss.x);
            var lit = HCrossingRoadZ; asphalt(lc0, lc1, -260f, lit.x);
            var pool = new MB("Hi_CrossingRoad"); pool.BoxMM(V3(lc0, ry - 0.15f, lit.x), V3(lc1, ry, lit.y), "Asphalt", FYP); Emit(pool, parent);      // under the only lamp out there: texels of its own (FR-687)
            asphalt(lc0, lc1, fz + 0.3f, 260f);
            road.BoxMM(V3(lc0, Cfg.FormationY, -fz - 0.3f), V3(lc1, -0.03f, fz + 0.3f), "Asphalt", FYP | FXN | FXP);     // crossing deck between the rails' heads
            dashes(-258f, 258f, (lc0 + lc1) * 0.5f, false);
            walk(lc0 - 3f, lc0, -260f, -fz - 0.3f); walk(lc0 - 3f, lc0, fz + 0.3f, 260f);
            walk(lc1, lc1 + 3f, -260f, -fz - 0.3f); walk(lc1, lc1 + 3f, fz + 0.3f, 260f);
            foreach (float z in new[] { -fz - 1.2f, fz + 0.8f })                                                         // stop lines
                road.QuadN(V3(lc0 + 0.3f, ry + 0.003f, z), V3(lc0 + 0.3f, ry + 0.003f, z + 0.4f), V3(lc1 - 0.3f, ry + 0.003f, z + 0.4f), V3(lc1 - 0.3f, ry + 0.003f, z), Vector3.up, "RoadLine");
            LightFrom(Emit(road, parent, Lit.Probe), V3(-16f, 1.6f, 59f));                                             // its centre lies on the lit island: the street shone like a lamp at night (FR-680)

            // ---- ground: lightmapped tiles near the station, probe-lit beyond; the line corridor (formation) is left open over the line
            var gNear = new MB("Hi_Ground_Near"); var gFar = new MB("Hi_Ground_Far");
            float tile = 50f;
            var bandsIn = new[] { new Vector2(-400f, -fz - 0.3f), new Vector2(fz + 0.3f, 400f) };
            var bandsOut = new[] { new Vector2(-400f, 400f) };
            for (float x = -600f; x < 600f - 1e-3f; x += tile)
            {
                bool lineHere = x + tile > RailLayout.LineX0 + 1e-3f && x < RailLayout.LineX1 - 1e-3f;
                foreach (var band in lineHere ? bandsIn : bandsOut)
                    for (float z = band.x; z < band.y - 1e-3f; z += tile)
                    {
                        float z1 = Mathf.Min(z + tile, band.y);
                        bool near = x >= -100f && x + tile <= 100f && z >= -100f && z1 <= 100f;
                        (near ? gNear : gFar).QuadN(V3(x, gy, z), V3(x, gy, z1), V3(x + tile, gy, z1), V3(x + tile, gy, z), Vector3.up, "Ground");
                    }
            }
            Emit(gNear, parent, Lit.Lightmap, Cfg.GroundLightmapScale);
            LightFrom(Emit(gFar, parent, Lit.Probe), HFarLight(-1f, 1f));

            // ---- line fences (chain-link) at ±FenceZ, open at the level crossing
            // three meshes and not one of 520 m: a probe-lit mesh reads one spot, and theirs was the lit island (FR-680)
            foreach (float z in new[] { -fz, fz })
            {
                const float nx = 75f; float o = Mathf.Sign(z);
                var far = new MB("Hi_LineFences_" + (z < 0f ? "S" : "N") + "_Far"); var near = new MB("Hi_LineFences_" + (z < 0f ? "S" : "N"));
                foreach (var sp in new[] { new Vector3(-260f, -nx, 0f), new Vector3(-nx, nx, 1f), new Vector3(nx, lc0 - 1f, 0f), new Vector3(lc1 + 1f, 260f, 0f) })
                {
                    var fence = sp.z > 0f ? near : far;
                    for (float x = sp.x; x <= sp.y + 1e-3f; x += 2.5f) if (sp.z > 0f || Mathf.Abs(x) > nx + 1f) fence.BoxMM(V3(x - 0.03f, gy, z - 0.03f), V3(x + 0.03f, gy + 1.8f, z + 0.03f), "FenceGrey", FNoBottom);
                    fence.BoxMM(V3(sp.x, gy + 1.75f, z - 0.02f), V3(sp.y, gy + 1.8f, z + 0.02f), "FenceGrey");
                    fence.QuadN(V3(sp.x, gy + 0.05f, z), V3(sp.x, gy + 1.75f, z), V3(sp.y, gy + 1.75f, z), V3(sp.y, gy + 0.05f, z), Vector3.forward, "FenceMesh");
                    fence.QuadN(V3(sp.x, gy + 0.05f, z), V3(sp.x, gy + 1.75f, z), V3(sp.y, gy + 1.75f, z), V3(sp.y, gy + 0.05f, z), Vector3.back, "FenceMesh");
                }
                LightFrom(Emit(near, parent, Lit.Probe), V3(-3f, 1.6f, o * 6f)); LightFrom(Emit(far, parent, Lit.Probe), HFarLight(-1f, o));
            }

            // ---- the level crossing (scenery, idle): posts with crossbucks and unlit lamps, barrier arms raised
            var lcx = new MB("Hi_LevelCrossing");
            foreach (var c in new[] { V3(lc0 - 0.8f, Y, -fz - 1.0f), V3(lc1 + 0.8f, Y, -fz - 1.0f), V3(lc0 - 0.8f, Y, fz + 1.0f), V3(lc1 + 0.8f, Y, fz + 1.0f) })
            {
                for (int s = 0; s < 8; s++) lcx.BoxMM(c + V3(-0.07f, s * 0.45f, -0.07f), c + V3(0.07f, (s + 1) * 0.45f, 0.07f), s % 2 == 0 ? "Hi_CrossBlack" : "Hi_CrossYellow", FXN | FXP | FZN | FZP | FYP);
                foreach (float a in new[] { 35f, -35f })
                    lcx.Box(c + V3(0f, 3.75f, 0f), V3(0.05f, 0.18f, 1.2f), Quaternion.Euler(a, 0f, 0f), "Hi_CrossYellow");
                foreach (float dz in new[] { -0.3f, 0.3f })
                {
                    lcx.BoxMM(c + V3(-0.12f, 2.85f, dz - 0.12f), c + V3(0.12f, 3.1f, dz + 0.12f), "Hi_CrossBlack");
                    lcx.Disc(c + V3(0f, 2.975f, dz), Vector3.right, 0.1f, 0.26f, 12, "Hi_CrossLamp");
                }
                float side = c.x < (lc0 + lc1) * 0.5f ? 1f : -1f;                                                     // the raised arm stands beside the post
                for (int s = 0; s < 8; s++) lcx.BoxMM(c + V3(side * 0.35f - 0.04f, 1.0f + s * 0.6f, -0.04f), c + V3(side * 0.35f + 0.04f, 1.0f + (s + 1) * 0.6f, 0.04f), s % 2 == 0 ? "Hi_CrossYellow" : "Hi_CrossBlack");
                lcx.BoxMM(c + V3(side * 0.35f - 0.2f, 0.6f, -0.2f), c + V3(side * 0.35f + 0.2f, 1.05f, 0.2f), "Hi_CrossYellow");
            }
            Emit(lcx, parent, Lit.Probe);

            // ---- the pedestrian footbridge at the west end (research §4: steps down on the south side; north steps too)
            var fb = new MB("Hi_Footbridge");
            {
                float x = HL.FootbridgeX, hw = 1.25f, dy = 6.8f, dz = fz + 4f;
                fb.BoxMM(V3(x - hw, dy, -dz), V3(x + hw, dy + 0.3f, dz), "Steel");
                foreach (float s in new[] { -1f, 1f })
                {
                    fb.BoxMM(V3(x + s * hw - 0.05f, dy + 0.3f, -dz), V3(x + s * hw + 0.05f, dy + 1.5f, dz), "FenceGrey");
                    foreach (float z in new[] { -dz + 1f, dz - 1f }) fb.BoxMM(V3(x + s * (hw - 0.2f) - 0.2f, gy, z - 0.2f), V3(x + s * (hw - 0.2f) + 0.2f, dy, z + 0.2f), "Steel", FXN | FXP | FZN | FZP);
                }
                foreach (float s in new[] { -1f, 1f })
                {
                    var a = V3(x, dy + 0.15f, s * dz); var b = V3(x, Y + 0.15f, s * (dz + 16f));
                    fb.Beam(a, b, 2 * hw, 0.3f, "Steel");
                    fb.Beam(a + V3(-hw, 0.75f, 0f), b + V3(-hw, 0.75f, 0f), 0.08f, 1.2f, "FenceGrey");
                    fb.Beam(a + V3(hw, 0.75f, 0f), b + V3(hw, 0.75f, 0f), 0.08f, 1.2f, "FenceGrey");
                }
            }
            Emit(fb, parent, Lit.Probe);

            // ---- apartment blocks south-east and the long estate blocks (団地) further south (research §2, §4), lit windows on the north faces
            var blocks = new MB("Hi_Estate");
            var bwin = new MB("Hi_Estate_Windows");
            var blk = new List<KeyValuePair<HRect, float>>
            {
                new KeyValuePair<HRect, float>(new HRect(75f, 100f, -45f, -33f), 18f), new KeyValuePair<HRect, float>(new HRect(75f, 100f, -28f, -16f), 15f),
                new KeyValuePair<HRect, float>(new HRect(-30f, 25f, -66f, -56f), 14f), new KeyValuePair<HRect, float>(new HRect(32f, 92f, -66f, -56f), 14f),
                new KeyValuePair<HRect, float>(new HRect(-30f, 25f, -86f, -76f), 14f), new KeyValuePair<HRect, float>(new HRect(32f, 92f, -86f, -76f), 14f),
                new KeyValuePair<HRect, float>(new HRect(-30f, 25f, -106f, -96f), 11f), new KeyValuePair<HRect, float>(new HRect(32f, 92f, -106f, -96f), 11f),
            };
            int bwn = 0;
            for (int b = 0; b < blk.Count; b++)
            {
                var r = blk[b].Key; float h = blk[b].Value;
                blocks.BoxMM(V3(r.x0, gy, r.z0), V3(r.x1, Y + h, r.z1), "Hi_Estate", FNoBottom);
                blocks.BoxMM(V3(r.x0 - 0.1f, Y + h, r.z0 - 0.1f), V3(r.x1 + 0.1f, Y + h + 0.5f, r.z1 + 0.1f), "Silhouette2", FNoBottom);
                for (float fy = Y + 2.9f; fy < Y + h - 1f; fy += 2.9f)
                    blocks.BoxMM(V3(r.x0 + 0.5f, fy - 0.1f, r.z1), V3(r.x1 - 0.5f, fy + 0.05f, r.z1 + 1.0f), "Kerb", FAll & ~FZN);   // balcony slabs
                for (float fy = Y + 0.9f; fy + 1.4f < Y + h - 0.5f; fy += 2.9f)
                    for (float wx = r.x0 + 1.2f; wx + 1.6f < r.x1 - 0.8f; wx += 3.4f)
                    {
                        float hv = Hash(Mathf.RoundToInt(wx * 10f), Mathf.RoundToInt(fy * 10f), 600 + b);
                        if (hv > (bwin.Night ? 0.14f : 0.38f)) continue;                      // at night one window in seven (FR-687)
                        LitWindow(bwin, true, r.z1 + 0.02f, 1f, wx, wx + 1.6f, fy, fy + 1.4f, HomeCells[Mathf.FloorToInt(Hash(Mathf.RoundToInt(wx * 10f), Mathf.RoundToInt(fy * 10f), 640 + b) * HomeCells.Length)], Hash(Mathf.RoundToInt(fy * 10f), Mathf.RoundToInt(wx * 10f), 660 + b) < 0.7f ? "Hi_WinWarm" : "Hi_WinCool");
                        bwn++;
                    }
            }
            Emit(blocks, parent, Lit.Probe);
            Emit(bwin, parent, Lit.Probe);

            // ---- low house silhouettes on a jittered grid, kept off the line, the plazas, the streets and the structures above
            var silKeys = new[] { "NW", "NE", "SW", "SE" };
            var sil = new Dictionary<string, MB>();
            foreach (var k in silKeys) sil[k] = new MB("Hi_Silhouettes_" + k);
            var seen = Rect.MinMaxRect(-110f, HSouthPlaza.z0 - 25f, 110f, HNorthPlaza.z1 + 25f);
            var rng = new Rng(0xB16A5u);
            int buildings = 0;
            const float cell = 15f;
            for (float gx = -280f; gx <= 280f; gx += cell)
                for (float gz = -260f; gz <= 260f; gz += cell)
                {
                    float px = gx + rng.Range(-2.5f, 2.5f), pz = gz + rng.Range(-2.5f, 2.5f);
                    float w = rng.Range(7f, 11f), d = rng.Range(7f, 10f);
                    float dist = Mathf.Sqrt(px * px + pz * pz);
                    float h = dist < 120f ? rng.Range(5f, 8.5f) : rng.Range(5.5f, 13f);
                    bool gable = rng.Next() < 0.55f && h < 9f;
                    bool keep = rng.Next() < 0.8f;
                    rng.Next(); rng.Next();
                    if (!keep) continue;
                    if (!HSilhouetteFree(px - w * 0.5f, px + w * 0.5f, pz - d * 0.5f, pz + d * 0.5f)) continue;
                    var mb = sil[(pz >= 0f ? "N" : "S") + (px >= 0f ? "E" : "W")];
                    TownHouse(mb, px, pz, w, d, gy, h, gable, ++buildings, seen);
                }
            foreach (var k in silKeys) LightFrom(Emit(sil[k], parent, Lit.Probe), HFarLight(k[1] == 'E' ? 1f : -1f, k[0] == 'N' ? 1f : -1f));      // their centres lie outside the probes: the lamps of the plaza's corner reached 200 m (FR-680)
            Log("surroundings: west / south streets, arterial road over the level crossing x " + F2(lc0) + ".." + F2(lc1) + ", footbridge at x " + F2(HL.FootbridgeX) + ", line fences at ±" + F2(fz) +
                ", " + blk.Count + " apartment / estate blocks (" + bwn + " lit windows), " + buildings + " houses");
        }

        /// <summary>Whether a silhouette footprint stays clear of the line, the plazas and what stands round them, streets and structures.</summary>
        static bool HSilhouetteFree(float x0, float x1, float z0, float z1)
        {
            System.Func<float, float, float, float, bool> hit = (ax, bx, az, bz) => x1 > ax && x0 < bx && z1 > az && z0 < bz;
            float fz = HL.FenceZ;
            if (hit(-1000f, 1000f, -fz - 4f, fz + 4f)) return false;                                                     // line corridor
            if (hit(HCfg.NWestStreetX.x - 14f, HCfg.NBikeX.y + 4f, fz, HNorthPlaza.z1 + 14f)) return false;               // north side: plaza, shops, building
            if (hit(HCfg.NCarPark2X.x - 4f, HCfg.NWestStreetX.x, fz, HCfg.NCarParkZ.y + 4f)) return false;                // car park west of the street
            if (hit(HCfg.NWestStreetX.x - 3f, HCfg.NWestStreetX.y + 3f, fz, 1000f)) return false;                       // west street
            if (hit(HSouthPlaza.x0 - 16f, 104f, -110f, -fz)) return false;                                             // south plaza, bikes, apartments, estate
            if (hit(-1000f, HCfg.SouthStreetX1, HCfg.SouthStreetZ.x - 5f, HCfg.SouthStreetZ.y + 2f)) return false;       // south street
            if (hit(HL.LevelCrossingX0 - 8f, HL.LevelCrossingX1 + 8f, -1000f, 1000f)) return false;                     // arterial road
            if (hit(HL.FootbridgeX - 6f, HL.FootbridgeX + 6f, -fz - 26f, fz + 26f)) return false;                       // footbridge and its steps
            return true;
        }
    }
}
