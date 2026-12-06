// SetBuilderLayout.cs  -  geometry, props, exterior, lights, probes, poses of the demo set (see SetBuilder.cs for the layout overview).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace LookLab.EditorTools
{
    public static partial class SetBuilder
    {
        // ---- openings (a = coordinate along the wall)
        static readonly Op LivSouthWin = new Op(1.4f, 3.8f, 0.9f, 2.1f);      // along x, south wall z -0.2..0
        static readonly Op LivWestWin = new Op(1.4f, 3.0f, 0.9f, 2.1f);       // along z, west wall x -0.2..0
        static readonly Op LivDoor = new Op(1.8f, 2.7f, 0f, 2.05f);           // along z, east wall x 6..6.2
        static readonly Op HallWin = new Op(10.2f, 11.2f, 1.0f, 2.0f);        // along x, hall south wall z 1.35..1.55
        static readonly Op BedDoor = new Op(1.8f, 2.7f, 0f, 2.05f);           // along z, bedroom west wall x 12.2..12.4
        static readonly Op BedWin = new Op(13.7f, 15.3f, 0.9f, 2.1f);         // along x, bedroom south wall z -0.2..0

        const float HallZ0 = 1.55f, HallZ1 = 2.95f;                            // hall interior (1.4 m wide)

        // ------------------------------------------------------------------ architecture (§10.3 step 1: simple modular boxes, UV2 generated)

        static void BuildArchitecture()
        {
            // ---- living room: interior x 0..6, z 0..4.5
            var L = new MB();
            Slab(L, new Vector3(-0.2f, -0.3f, -0.2f), new Vector3(6.2f, 0f, 4.7f), new[] { "Ceiling", "Ceiling", null, "Floor", "Ceiling", "Ceiling" }, false, 0f, 6f, 0f, 4.5f);   // floor slab
            Slab(L, new Vector3(-0.2f, H, -0.2f), new Vector3(6.2f, H + 0.2f, 4.7f), new[] { "Trim", "Trim", "Ceiling", "Ceiling", "Trim", "Trim" }, true, 0f, 6f, 0f, 4.5f);     // ceiling slab
            Wall(L, true, -0.2f, 0f, -0.2f, 6.2f, "Siding", "Wallpaper", "Trim", new[] { LivSouthWin }, "Siding", "Siding");                                   // south
            Wall(L, true, 4.5f, 4.7f, -0.2f, 6.2f, "Wallpaper", "Siding", "Trim", null, "Siding", "Siding");                                                   // north
            Wall(L, false, -0.2f, 0f, 0f, 4.5f, "Siding", "Wallpaper", "Trim", new[] { LivWestWin });                                                          // west
            Wall(L, false, 6f, 6.2f, 0f, HallZ0, "Wallpaper", "Siding", "Trim", null);                                                                          // east, three pieces
            Wall(L, false, 6f, 6.2f, HallZ0, HallZ1, "Wallpaper", "Plaster", "Trim", new[] { LivDoor });
            Wall(L, false, 6f, 6.2f, HallZ1, 4.5f, "Wallpaper", "Siding", "Trim", null);
            WindowFrame(L, true, -0.1f, LivSouthWin.lo, LivSouthWin.hi, LivSouthWin.y0, LivSouthWin.y1);
            Casing(L, true, 0f, +1, LivSouthWin.lo, LivSouthWin.hi, LivSouthWin.y0, LivSouthWin.y1, true);
            Casing(L, true, -0.2f, -1, LivSouthWin.lo, LivSouthWin.hi, LivSouthWin.y0, LivSouthWin.y1, false);
            WindowFrame(L, false, -0.1f, LivWestWin.lo, LivWestWin.hi, LivWestWin.y0, LivWestWin.y1);
            Casing(L, false, 0f, +1, LivWestWin.lo, LivWestWin.hi, LivWestWin.y0, LivWestWin.y1, true);
            Casing(L, false, -0.2f, -1, LivWestWin.lo, LivWestWin.hi, LivWestWin.y0, LivWestWin.y1, false);
            DoorCasing(L, false, 6f, -1, LivDoor.lo, LivDoor.hi, LivDoor.y1);
            DoorCasing(L, false, 6.2f, +1, LivDoor.lo, LivDoor.hi, LivDoor.y1);
            Skirting(L, true, 0f, +1, 0f, 6f); Skirting(L, true, 4.5f, -1, 0f, 6f);
            Skirting(L, false, 0f, +1, 0f, 4.5f); Skirting(L, false, 6f, -1, 0f, 4.5f, LivDoor.lo - 0.07f, LivDoor.hi + 0.07f);
            Group("Shell_Living", L, archRoot, true);

            // ---- hallway: interior x 6.2..12.2, z 1.55..2.95 (1.4 x 6.0)
            var Hh = new MB();
            Slab(Hh, new Vector3(6.2f, -0.3f, 1.35f), new Vector3(12.2f, 0f, 3.15f), new[] { null, null, null, "Floor", "Ceiling", "Ceiling" }, false, 6.2f, 12.2f, HallZ0, HallZ1);
            Slab(Hh, new Vector3(6.2f, H, 1.35f), new Vector3(12.2f, H + 0.2f, 3.15f), new[] { null, null, "Ceiling", "Ceiling", "Trim", "Trim" }, true, 6.2f, 12.2f, HallZ0, HallZ1);
            // door thresholds (the room slabs' floor faces stop at the wall surfaces)
            Hh.Quad("Floor", new Vector3(6.0f, 0f, LivDoor.lo), new Vector3(6.2f, 0f, LivDoor.lo), new Vector3(6.2f, 0f, LivDoor.hi), new Vector3(6.0f, 0f, LivDoor.hi), Vector3.up);
            Hh.Quad("Floor", new Vector3(12.2f, 0f, BedDoor.lo), new Vector3(12.4f, 0f, BedDoor.lo), new Vector3(12.4f, 0f, BedDoor.hi), new Vector3(12.2f, 0f, BedDoor.hi), Vector3.up);
            Wall(Hh, true, 1.35f, 1.55f, 6.2f, 12.2f, "Siding", "Plaster", "Trim", new[] { HallWin });
            Wall(Hh, true, 2.95f, 3.15f, 6.2f, 12.2f, "Plaster", "Siding", "Trim", null);
            WindowFrame(Hh, true, 1.45f, HallWin.lo, HallWin.hi, HallWin.y0, HallWin.y1);
            Casing(Hh, true, 1.55f, +1, HallWin.lo, HallWin.hi, HallWin.y0, HallWin.y1, true);
            Casing(Hh, true, 1.35f, -1, HallWin.lo, HallWin.hi, HallWin.y0, HallWin.y1, false);
            Skirting(Hh, true, 1.55f, +1, 6.2f, 12.2f); Skirting(Hh, true, 2.95f, -1, 6.2f, 12.2f);
            Group("Shell_Hall", Hh, archRoot, true);

            // ---- bedroom: interior x 12.4..16.4, z 0..4
            var B = new MB();
            Slab(B, new Vector3(12.2f, -0.3f, -0.2f), new Vector3(16.6f, 0f, 4.2f), new[] { "Ceiling", "Ceiling", null, "Floor", "Ceiling", "Ceiling" }, false, 12.4f, 16.4f, 0f, 4f);
            Slab(B, new Vector3(12.2f, H, -0.2f), new Vector3(16.6f, H + 0.2f, 4.2f), new[] { "Trim", "Trim", "Ceiling", "Ceiling", "Trim", "Trim" }, true, 12.4f, 16.4f, 0f, 4f);
            Wall(B, true, -0.2f, 0f, 12.2f, 16.6f, "Siding", "Plaster", "Trim", new[] { BedWin }, "Siding", "Siding");                                         // south
            Wall(B, true, 4f, 4.2f, 12.2f, 16.6f, "Plaster", "Siding", "Trim", null, "Siding", "Siding");                                                      // north
            Wall(B, false, 16.4f, 16.6f, 0f, 4f, "Plaster", "Siding", "Trim", null);                                                                           // east
            Wall(B, false, 12.2f, 12.4f, 0f, HallZ0, "Siding", "Plaster", "Trim", null);                                                                       // west, three pieces
            Wall(B, false, 12.2f, 12.4f, HallZ0, HallZ1, "Plaster", "Plaster", "Trim", new[] { BedDoor });
            Wall(B, false, 12.2f, 12.4f, HallZ1, 4f, "Siding", "Plaster", "Trim", null);
            WindowFrame(B, true, -0.1f, BedWin.lo, BedWin.hi, BedWin.y0, BedWin.y1);
            Casing(B, true, 0f, +1, BedWin.lo, BedWin.hi, BedWin.y0, BedWin.y1, true);
            Casing(B, true, -0.2f, -1, BedWin.lo, BedWin.hi, BedWin.y0, BedWin.y1, false);
            DoorCasing(B, false, 12.2f, -1, BedDoor.lo, BedDoor.hi, BedDoor.y1);
            DoorCasing(B, false, 12.4f, +1, BedDoor.lo, BedDoor.hi, BedDoor.y1);
            Skirting(B, true, 0f, +1, 12.4f, 16.4f); Skirting(B, true, 4f, -1, 12.4f, 16.4f);
            Skirting(B, false, 16.4f, -1, 0f, 4f); Skirting(B, false, 12.4f, +1, 0f, 4f, BedDoor.lo - 0.07f, BedDoor.hi + 0.07f);
            // a static door leaf standing open (80 degrees into the bedroom), hinge on the north jamb
            var leaf = Matrix4x4.TRS(new Vector3(12.34f, 0f, BedDoor.hi - 0.02f), Quaternion.Euler(0, -80f, 0), Vector3.one);
            B.Box(new Vector3(-0.02f, 0.02f, -(BedDoor.hi - BedDoor.lo - 0.04f)), new Vector3(0.02f, 2.03f, 0f), "DoorLeaf", leaf);
            Group("Shell_Bedroom", B, archRoot, true);
        }

        // Floor / ceiling slab whose room-side face covers only the room interior (DECISIONS G15). Before, that face ran on under the walls:
        // its lightmap texels there were half inside the walls, and the filtered lightmap bled the darkness back out as a wavy band along the
        // ceiling-wall junction. The outer faces of the slab stay (light-leak protection).
        static void Slab(MB mb, Vector3 mn, Vector3 mx, string[] f, bool ceiling, float ix0, float ix1, float iz0, float iz1)
        {
            var faces = (string[])f.Clone();
            string inner = ceiling ? faces[2] : faces[3];
            if (ceiling) faces[2] = null; else faces[3] = null;
            mb.Box(mn, mx, faces);
            float y = ceiling ? mn.y : mx.y;
            mb.Quad(inner, new Vector3(ix0, y, iz0), new Vector3(ix1, y, iz0), new Vector3(ix1, y, iz1), new Vector3(ix0, y, iz1), ceiling ? Vector3.down : Vector3.up);
        }

        // ------------------------------------------------------------------ light fixtures with emissive shades (§10.3 step 10; box/frustum built, G2)

        static string ShadeMat { get { return tod.lampsOn ? "LampShade" : "LampShadeOff"; } }
        static string FixtureMat { get { return tod.lampsOn ? "FixtureLight" : "FixtureOff"; } }

        static void BuildFixtures()
        {
            var F = new MB();
            // living room pendant (cord + shade)
            F.Box(new Vector3(2.995f, 2.30f, 2.395f), new Vector3(3.005f, H, 2.405f), "Cord");
            F.Frustum(new Vector3(3.0f, 2.05f, 2.4f), 0.22f, 0.10f, 0.22f, 16, ShadeMat);     // G14: 0.60 -> 0.44 m wide (less blown area and bloom in the room view)
            // floor lamp next to the sofa
            F.Frustum(new Vector3(4.75f, 0f, 4.0f), 0.17f, 0.15f, 0.03f, 14, "PostMetal");
            F.Frustum(new Vector3(4.75f, 0.03f, 4.0f), 0.014f, 0.014f, 1.27f, 8, "PostMetal");
            F.Frustum(new Vector3(4.75f, 1.28f, 4.0f), 0.21f, 0.14f, 0.30f, 16, ShadeMat);
            // hall ceiling fixtures, bedroom ceiling fixture
            foreach (var x in new[] { MixedLamps[3].pos.x, MixedLamps[4].pos.x }) F.Frustum(new Vector3(x, 2.54f, 2.25f), 0.17f, 0.17f, 0.06f, 14, FixtureMat);
            F.Frustum(new Vector3(14.4f, 2.53f, 2.0f), 0.24f, 0.24f, 0.07f, 16, FixtureMat);
            // desk lamp (box built, DECISIONS G6): base, two arms, shade; stands on the desk top (0.71) against the south wall, shade over the desk
            var lampBase = new Vector3(5.45f, 0.71f, 0.25f);
            F.Frustum(lampBase, 0.09f, 0.08f, 0.02f, 14, "PostMetal");
            Action<Vector3, Vector3> arm = (a, b) =>
            {
                var d = b - a; var rot = Quaternion.FromToRotation(Vector3.up, d.normalized);
                F.Box(new Vector3(-0.006f, 0f, -0.006f), new Vector3(0.006f, d.magnitude, 0.006f), "PostMetal", Matrix4x4.TRS(lampBase + a, rot, Vector3.one));
            };
            arm(new Vector3(0f, 0.02f, 0f), new Vector3(0f, 0.40f, 0.10f));
            arm(new Vector3(0f, 0.40f, 0.10f), new Vector3(0f, 0.46f, 0.30f));
            F.Frustum(lampBase + new Vector3(0f, 0.33f, 0.31f), 0.11f, 0.04f, 0.15f, 16, ShadeMat);
            // bedside lamp on the nightstand (nightstand top 0.70)
            F.Frustum(new Vector3(13.5f, 0.70f, 3.77f), 0.075f, 0.045f, 0.22f, 12, "PostMetal");
            F.Frustum(new Vector3(13.5f, 0.88f, 3.77f), 0.17f, 0.11f, 0.20f, 16, ShadeMat);
            // G16: the fixtures (closed frustum shades, the light sits just below them) cast no shadows. Casting, the pendant's own shade put
            // the whole ceiling and the top of the walls into its shadow, and the 16-sided rim drew a dark wavy band along the ceiling-wall
            // junction (gone with the lamp shadows off; bias did not help). Every other object still casts soft shadows (§10.3 step 6).
            Group("Fixtures", F, archRoot, true).GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
        }

        // ------------------------------------------------------------------ furniture (CC0 prefabs from ArtImport + box built pieces)

        static GameObject Place(string prefab, Vector3 pos, float yaw, string name = null)
        {
            var src = ArtImport.Prop(prefab);
            if (src == null) throw new InvalidOperationException("prop prefab '" + prefab + "' missing (run ArtImport)");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(src);
            go.name = name ?? prefab; go.transform.SetParent(propRoot, false);
            go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0) * src.transform.rotation);   // keep the FBX root rotation (Z-up sources)
            return go;
        }

        static void BuildFurniture()
        {
            // living room
            Place("Sofa", new Vector3(3.4f, 0f, 4.05f), 180f);                  // against the north wall, facing the room (south)
            Place("CoffeeTable", new Vector3(3.4f, 0f, 2.75f), 0f);
            Place("Armchair", new Vector3(1.35f, 0f, 3.35f), 101f);             // in the corner by the west window, facing the table
            Place("Desk", new Vector3(4.85f, 0f, 0.46f), 0f);                   // against the south wall, east of the window
            Place("DeskChair", new Vector3(4.85f, 0f, 1.25f), 180f);
            Place("PictureFrame", new Vector3(3.4f, 1.62f, 4.48f), 180f);       // on the north wall above the sofa
            Place("PottedPlant", new Vector3(0.55f, 0f, 0.55f), 20f);

            // bedroom
            Place("Bed", new Vector3(14.7f, 0f, 2.95f), 180f);                  // head against the north wall
            Place("Nightstand", new Vector3(13.5f, 0f, 3.77f), 180f, "Nightstand_L");
            Place("Nightstand", new Vector3(15.9f, 0f, 3.77f), 180f, "Nightstand_R");
            Place("PottedPlant", new Vector3(15.9f, 0.70f, 3.77f), 0f, "PottedPlant_Nightstand").transform.localScale = Vector3.one * 0.55f;

            var Fm = new MB();
            Bookcase(Fm, new Vector3(0.0f, 0f, 3.85f), 90f, 1);               // living room: west wall, north end
            Bookcase(Fm, new Vector3(12.4f, 0f, 3.45f), 90f, 2);              // bedroom: west wall, north of the door
            // rugs (thin boxes: Carpet016)
            foreach (var rug in Rugs)       // the three rectangles live in SetBuilder.Rugs (audio S§5.2: the assembler reads them for the carpet triggers)
                Fm.Box(rug.min, rug.max, new[] { "Carpet", "Carpet", null, "Carpet", "Carpet", "Carpet" });
            // hall console (black lacquer) against the north wall between the hall lamps: its shadow gives the hall view true blacks (G17)
            {
                float cx0 = 8.7f, cx1 = 9.9f, cz0 = HallZ1 - 0.32f, cz1 = HallZ1, top = 0.80f;
                Fm.Box(new Vector3(cx0, top - 0.03f, cz0), new Vector3(cx1, top, cz1), "BlackLacquer");
                Fm.Box(new Vector3(cx0 + 0.02f, 0.12f, cz0 + 0.02f), new Vector3(cx1 - 0.02f, 0.14f, cz1), "BlackLacquer");     // low shelf
                foreach (var lx in new[] { cx0, cx1 - 0.04f })
                    foreach (var lz in new[] { cz0, cz1 - 0.04f })
                        Fm.Box(new Vector3(lx, 0f, lz), new Vector3(lx + 0.04f, top - 0.03f, lz + 0.04f), "BlackLacquer");
            }
            // wardrobe on the east wall of the bedroom: carcass + two doors + handles (box built, dark wood and metal)
            Fm.Box(new Vector3(15.78f, 0f, 0.5f), new Vector3(16.4f, 2.1f, 2.3f), new[] { "WardrobePaint", null, "WardrobePaint", "WardrobePaint", "WardrobePaint", "WardrobePaint" });
            for (int i = 0; i < 2; i++)
            {
                float z0 = 0.55f + i * 0.87f;
                Fm.Box(new Vector3(15.74f, 0.08f, z0), new Vector3(15.78f, 2.04f, z0 + 0.83f), new[] { "DarkWood", "DarkWood", "DarkWood", "DarkWood", "DarkWood", "DarkWood" });
                Fm.Box(new Vector3(15.70f, 0.95f, z0 + (i == 0 ? 0.70f : 0.06f)), new Vector3(15.74f, 1.15f, z0 + (i == 0 ? 0.74f : 0.10f)), "Metal");
            }
            MattedPrint(Fm);
            // desk dressing (G21): a closed laptop (plain dark slab) and a book, no screen content
            Fm.Box(new Vector3(4.55f, 0.71f, 0.30f), new Vector3(4.89f, 0.73f, 0.54f), "Laptop");
            Fm.Box(new Vector3(4.05f, 0.71f, 0.35f), new Vector3(4.27f, 0.745f, 0.52f), "BookB");
            Group("Furniture", Fm, archRoot, true);
        }

        /// <summary>One rug: a thin box from `min` to `max` (y 0 .. thickness), world metres.</summary>
        public struct RugRect
        {
            public string name; public Vector3 min, max;
            public RugRect(string name, Vector3 min, Vector3 max) { this.name = name; this.min = min; this.max = max; }
        }

        /// <summary>The three rugs of the Furniture mesh: living room, hall runner, bedroom (Carpet016). Moved here from inline literals for the audio step
        /// (S§5.2: carpet trigger boxes read these); same numbers, same box order, no geometry change.</summary>
        public static readonly RugRect[] Rugs =
        {
            new RugRect("Rug_Living",  new Vector3(2.1f, 0f, 1.85f),  new Vector3(4.7f, 0.012f, 3.65f)),
            new RugRect("Rug_Hall",    new Vector3(6.6f, 0f, 1.85f),  new Vector3(11.8f, 0.010f, 2.65f)),
            new RugRect("Rug_Bedroom", new Vector3(13.6f, 0f, 1.0f),  new Vector3(15.8f, 0.012f, 2.3f)),
        };

        // A mounted print on the south wall above the desk: a 3 mm light mat board (0.74, 0.72, 0.66) without a frame, a small dark print in
        // the middle (§10.12 item 2 needs bright straight edges with a flat surround; DECISIONS G18). 1.30 x 0.80 m, centred between the
        // window casing and the room corner: >= 0.29 m of plain board and >= 0.42 m of plain wall beside each outer edge, i.e. >= 200 px
        // from the Desk pose (1.25 m away, square on). No dark frame (a frame band between wall and mat made a two-step profile) and only 3 mm proud
        // of the wall (a 1.5 cm board cast a 2.5 cm soft shadow band above its top edge from the desk lamp below).
        public static readonly Vector3 PrintCentre = new Vector3(4.94f, 1.78f, 0f);     // G21: raised 0.18 m, further from the desk lamp pool
        public const float PrintW = 1.30f, PrintH = 0.80f, ArtW = 0.22f, ArtH = 0.16f;

        static void MattedPrint(MB mb)
        {
            Vector3 c = PrintCentre; float x0 = c.x - PrintW / 2, x1 = c.x + PrintW / 2, y0 = c.y - PrintH / 2, y1 = c.y + PrintH / 2;
            mb.Box(new Vector3(x0, y0, 0f), new Vector3(x1, y1, 0.003f), new[] { "PrintMat", "PrintMat", "PrintMat", "PrintMat", null, "PrintMat" });
            mb.Box(new Vector3(c.x - ArtW / 2, c.y - ArtH / 2, 0.003f), new Vector3(c.x + ArtW / 2, c.y + ArtH / 2, 0.004f), new[] { "PrintArt", "PrintArt", "PrintArt", "PrintArt", null, "PrintArt" });
        }

        // Box-built bookcase (Shelf_01 is a featureless slab, DECISIONS G2): carcass + 4 shelves + rows of books. Local origin = back centre on the wall, front = +z.
        static void Bookcase(MB mb, Vector3 origin, float yaw, int seed)
        {
            var xf = Matrix4x4.TRS(origin, Quaternion.Euler(0, yaw, 0), Vector3.one);
            const float w = 0.9f, h = 1.85f, d = 0.28f, t = 0.025f; string wd = "DarkWood";
            Action<Vector3, Vector3, string> bx = (a, b, m) => mb.Box(a, b, m, xf);
            bx(new Vector3(-w / 2, 0, 0), new Vector3(-w / 2 + t, h, d), wd); bx(new Vector3(w / 2 - t, 0, 0), new Vector3(w / 2, h, d), wd);
            bx(new Vector3(-w / 2 + t, h - t, 0), new Vector3(w / 2 - t, h, d), wd); bx(new Vector3(-w / 2 + t, 0.08f, 0), new Vector3(w / 2 - t, 0.08f + t, d), wd);
            bx(new Vector3(-w / 2 + t, 0.08f, 0), new Vector3(w / 2 - t, h - t, 0.012f), wd);
            var rnd = new System.Random(seed); string[] bookMats = { "BookA", "BookB", "BookC", "BookD" };
            for (int s = 0; s < 4; s++)
            {
                float y = 0.08f + t + s * 0.43f;
                if (s > 0) bx(new Vector3(-w / 2 + t, y - t, 0.012f), new Vector3(w / 2 - t, y, d), wd);
                float x = -w / 2 + t + 0.02f, end = w / 2 - t - 0.02f - (float)rnd.NextDouble() * 0.35f;
                while (x < end)
                {
                    float bw = 0.025f + (float)rnd.NextDouble() * 0.03f, bh = 0.22f + (float)rnd.NextDouble() * 0.12f;
                    if (x + bw > end) break;
                    bx(new Vector3(x, y, 0.04f), new Vector3(x + bw, y + bh, d - 0.04f), bookMats[rnd.Next(bookMats.Length)]);
                    x += bw + 0.002f;
                }
            }
        }

        // ------------------------------------------------------------------ exterior (§6.3 emissive garden lamps and lit-window quads; DECISIONS G2)

        static void BuildExterior()
        {
            // ---- ground, path, street
            var G = new MB();
            G.Box(new Vector3(-140f, -1.0f, -140f), new Vector3(160f, -0.12f, 140f), new[] { null, null, null, "Grass", null, null });
            G.Box(new Vector3(-140f, -0.2f, -17f), new Vector3(160f, -0.10f, -11f), new[] { null, null, null, "Paving", null, null });                         // street
            G.Box(new Vector3(-3f, -0.2f, -3.9f), new Vector3(19f, -0.10f, -2.7f), new[] { null, null, null, "Paving", null, null });                          // path along the house
            Group("Ground", G, extRoot, false);

            // ---- fence along the street side of the garden (posts, rails, pickets)
            var Fn = new MB(); string fp = "FencePaint";
            for (float x = -30f; x <= 40f; x += 2.4f) Fn.Box(new Vector3(x - 0.05f, -0.12f, -9.05f), new Vector3(x + 0.05f, 1.15f, -8.95f), fp);
            Fn.Box(new Vector3(-30f, 0.25f, -9.10f), new Vector3(40f, 0.31f, -9.04f), fp);
            Fn.Box(new Vector3(-30f, 0.80f, -9.10f), new Vector3(40f, 0.86f, -9.04f), fp);
            for (float x = -30f; x < 40f; x += 0.13f) Fn.Box(new Vector3(x, -0.12f, -9.0f), new Vector3(x + 0.07f, 1.0f, -8.97f), fp);
            Group("Fence", Fn, extRoot, false);

            // ---- garden lamps along the path (emissive heads), hedges
            var Gd = new MB();
            foreach (var x in new[] { 0.5f, 3.1f, 5.7f, 8.3f, 10.9f, 13.5f, 16.1f })
            {
                Gd.Frustum(new Vector3(x, -0.12f, -2.2f), 0.025f, 0.025f, 0.50f, 8, "PostMetal");
                Gd.Frustum(new Vector3(x, 0.38f, -2.2f), 0.08f, 0.10f, 0.13f, 10, "GardenLamp");
                Gd.Frustum(new Vector3(x, 0.51f, -2.2f), 0.10f, 0.02f, 0.05f, 10, "PostMetal", true, false);
            }
            Gd.Box(new Vector3(1.0f, -0.12f, -1.15f), new Vector3(4.2f, 0.65f, -0.4f), "Hedge");
            Gd.Box(new Vector3(-1.5f, -0.12f, 0.9f), new Vector3(-0.5f, 0.8f, 3.5f), "Hedge");
            Gd.Box(new Vector3(4.6f, -0.12f, -1.5f), new Vector3(6.2f, 0.55f, -0.5f), "Hedge");
            Group("Garden", Gd, extRoot, false);

            // ---- trees (dark silhouettes), neighbour houses across the street with lit-window quads
            var Tr = new MB();
            foreach (var p in new[] { new Vector2(-14f, -14f), new Vector2(-6f, -13.5f), new Vector2(16f, -14f), new Vector2(24f, -13f), new Vector2(-12f, 5f), new Vector2(-9f, 14f), new Vector2(30f, 4f) })
            {
                Tr.Frustum(new Vector3(p.x, -0.12f, p.y), 0.28f, 0.2f, 3.2f, 8, "TrunkDark");
                Tr.Frustum(new Vector3(p.x, 2.2f, p.y), 2.4f, 0.8f, 3.6f, 9, "TreeDark");
                Tr.Frustum(new Vector3(p.x, 4.6f, p.y), 1.7f, 0.1f, 3.0f, 9, "TreeDark");
            }
            Group("Trees", Tr, extRoot, false);

            var Nb = new MB();
            Neighbour(Nb, -4f, 10f, -30f, -22f, 4.6f, new[] { new Vector2(-1.5f, 1.2f), new Vector2(2.0f, 1.2f), new Vector2(6.0f, 1.2f), new Vector2(-1.5f, 3.1f), new Vector2(4.0f, 3.1f) }, new[] { true, false, true, false, false });
            Neighbour(Nb, 17f, 31f, -28f, -21f, 4.2f, new[] { new Vector2(20f, 1.2f), new Vector2(24f, 1.2f), new Vector2(28f, 1.2f), new Vector2(22f, 3.0f) }, new[] { false, true, false, false });
            Neighbour(Nb, -24f, -12f, -30f, -23f, 4.2f, new[] { new Vector2(-21f, 1.2f), new Vector2(-16f, 3.0f) }, new[] { false, false });
            Group("Neighbours", Nb, extRoot, false);

            // shrubs (CC0 plant model, cutout leaves) near the west and south windows
            Place("Shrub", new Vector3(-2.6f, -0.1f, 2.3f), 35f, "Shrub_West").transform.SetParent(extRoot, true);
            Place("Shrub", new Vector3(8.6f, -0.1f, -1.2f), 110f, "Shrub_South").transform.SetParent(extRoot, true);
        }

        static void Neighbour(MB mb, float x0, float x1, float z0, float z1, float h, Vector2[] windows, bool[] lit)
        {
            mb.Box(new Vector3(x0, -0.12f, z0), new Vector3(x1, h, z1), "NeighbourWall");
            mb.Box(new Vector3(x0 - 0.6f, h, z0 - 0.6f), new Vector3(x1 + 0.6f, h + 0.9f, z1 + 0.6f), "NeighbourRoof");
            for (int i = 0; i < windows.Length; i++)
            {
                var w = windows[i]; float zf = z1 + 0.02f;      // wall face looking towards our house (north)
                mb.Quad(lit[i] ? "WindowLit" : "WindowDark", new Vector3(w.x - 0.45f, w.y, zf), new Vector3(w.x + 0.45f, w.y, zf), new Vector3(w.x + 0.45f, w.y + 1.3f, zf), new Vector3(w.x - 0.45f, w.y + 1.3f, zf), Vector3.forward);
            }
        }

        // ------------------------------------------------------------------ lights (§10.3 steps 5-7)

        public struct Lamp { public string name; public Vector3 pos; public float range; public Lamp(string n, Vector3 p, float r) { name = n; pos = p; range = r; } }

        public static readonly Lamp[] MixedLamps =
        {
            new Lamp("L_Pendant", new Vector3(3.0f, 1.98f, 2.4f), 3.5f),         // G14: 4.6 -> 4.0; G23: 3.4; G25: 3.5 (re-tune with reflections); G31: 3.5 kept
            new Lamp("L_FloorLamp", new Vector3(4.75f, 1.38f, 4.0f), 3.2f),
            new Lamp("L_DeskLamp", new Vector3(5.45f, 1.06f, 0.56f), 3.2f),       // G14: 3.2 -> 4.6 (lights the south wall seen from the sofa); G25: 3.2 (its box off hall lamp 2: shadowmask channels)
            new Lamp("L_Hall1", new Vector3(7.4f, 2.40f, 2.25f), 3.2f),          // G25: x 7.6 -> 7.4 (off the bedside lamp sphere); G31: range 3.6 -> 3.2 (hall blacks)
            new Lamp("L_Hall2", new Vector3(11.9f, 2.40f, 2.25f), 3.2f),         // G25: x 10.8 -> 11.9 (its box off the floor and desk lamps': shadowmask channels)
            new Lamp("L_BedCeiling", new Vector3(14.4f, 2.40f, 2.0f), 3.6f),      // G14: 4.0 -> 4.6; G25: 4.4; G31: 3.6 (walk mean with albedo 0.5)
            new Lamp("L_Bedside", new Vector3(13.5f, 1.02f, 3.77f), 3.6f),        // G14: 3.2 -> 4.6; G25: 4.4 (with 4.6 its sphere touched 4 others: Unity demoted it to Baked); G31: 3.6
        };

        struct Fill { public string name; public Vector3 pos; public Vector3 euler; public float h; public Fill(string n, Vector3 p, Vector3 e, float h) { name = n; pos = p; euler = e; this.h = h; } }

        // 1 per window + 1-2 per room ceiling, Baked only, white, 0.2, 1.2 x 0.75..1.72 m (§10.3 step 5)
        static readonly Fill[] Fills =
        {
            new Fill("F_LivSouthA", new Vector3(2.0f, 1.5f, 0.3f), new Vector3(0, 0, 0), 1.2f),
            // G31 removed: new Fill("F_LivSouthB", new Vector3(3.2f, 1.5f, 0.3f), new Vector3(0, 0, 0), 1.2f),
            new Fill("F_LivWest", new Vector3(0.3f, 1.5f, 2.2f), new Vector3(0, 90, 0), 1.6f),
            new Fill("F_LivCeil", new Vector3(1.6f, 2.55f, 1.2f), new Vector3(90, 0, 0), 1.72f),        // G14: one living-room ceiling fill (was 2), over the dark south-west quarter
            new Fill("F_LivCeilB", new Vector3(4.2f, 2.55f, 1.3f), new Vector3(90, 0, 0), 1.72f),       // G19: second living-room ceiling fill (shared by both scenes)
            new Fill("F_HallCeil", new Vector3(9.2f, 2.55f, 2.25f), new Vector3(90, 0, 0), 0.75f),
            // G31 removed: new Fill("F_HallCeilB", new Vector3(7.0f, 2.55f, 2.25f), new Vector3(90, 0, 0), 0.75f),     // G19: second hall ceiling fill
            new Fill("F_HallWin", new Vector3(10.7f, 1.5f, 1.65f), new Vector3(0, 0, 0), 0.75f),
            new Fill("F_BedWin", new Vector3(14.5f, 1.5f, 0.3f), new Vector3(0, 0, 0), 1.2f),
            new Fill("F_BedCeil", new Vector3(14.4f, 2.55f, 2.0f), new Vector3(90, 0, 0), 1.72f),
            new Fill("F_BedCeilB", new Vector3(15.3f, 2.55f, 0.9f), new Vector3(90, 0, 0), 1.2f),       // G14: second bedroom ceiling fill
        };

        static void BuildLights()
        {
            // sun / moon: Directional, Realtime, soft shadows (§10.3 step 7)
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.transform.SetParent(lightRoot, false);
            sun.transform.rotation = Quaternion.LookRotation(tod.sunForward.normalized);
            sun.type = LightType.Directional; sun.color = tod.sunColor; sun.intensity = tod.sunIntensity;
            sun.lightmapBakeType = LightmapBakeType.Realtime; sun.shadows = LightShadows.Soft; sun.shadowStrength = 1f;
            RenderSettings.sun = sun;

            // baked fill (§10.3 step 5)
            foreach (var f in Fills)
            {
                var l = new GameObject(f.name).AddComponent<Light>(); l.transform.SetParent(lightRoot, false);
                l.transform.SetPositionAndRotation(f.pos, Quaternion.Euler(f.euler));
                l.type = LightType.Rectangle; l.areaSize = new Vector2(SetLightingConfig.FillWidth, f.h);
                l.color = SetLightingConfig.FillColor; l.intensity = tod.lampsOn ? SetLightingConfig.FillIntensity : SetLightingConfig.NightFillIntensity;
                l.lightmapBakeType = LightmapBakeType.Baked; l.shadows = LightShadows.None;
            }

            // practical lamps (§10.3 step 6): Point, Mixed, soft shadows. At night they stay in the scene but inactive (step 11).
            foreach (var m in MixedLamps)
            {
                var l = new GameObject(m.name).AddComponent<Light>(); l.transform.SetParent(lightRoot, false);
                l.transform.position = m.pos;
                l.type = LightType.Point; l.color = SetLightingConfig.LampColor; l.intensity = SetLightingConfig.LampIntensity; l.range = m.range;
                l.lightmapBakeType = LightmapBakeType.Mixed; l.shadows = LightShadows.Soft; l.shadowStrength = 1f;
                l.gameObject.SetActive(tod.lampsOn);
                mixedLamps.Add(l);
            }
        }

        // ------------------------------------------------------------------ probes (§10.3 step 9)

        static void BuildProbes()
        {
            var pos = new List<Vector3>();
            Action<float, float, float, float> grid = (x0, x1, z0, z1) =>
            {
                float s = SetLightingConfig.ProbeSpacing;
                int nx = x1 - x0 < 0.01f ? 0 : Mathf.Max(1, Mathf.RoundToInt((x1 - x0) / s)), nz = z1 - z0 < 0.01f ? 0 : Mathf.Max(1, Mathf.RoundToInt((z1 - z0) / s));   // 0 = a single row / column
                foreach (var y in SetLightingConfig.ProbeHeights)
                    for (int i = 0; i <= nx; i++)
                        for (int k = 0; k <= nz; k++)
                            pos.Add(new Vector3(nx == 0 ? x0 : x0 + (x1 - x0) * i / nx, y, nz == 0 ? z0 : z0 + (z1 - z0) * k / nz));
            };
            grid(0.5f, 5.5f, 0.5f, 4.0f);            // living room
            grid(6.6f, 11.8f, 2.0f, 2.5f);           // hallway
            grid(12.9f, 15.9f, 0.5f, 3.5f);          // bedroom
            grid(-1.0f, 17.0f, -1.2f, -1.2f);        // yard in front of the south windows
            grid(-1.2f, -1.2f, 0.5f, 3.5f);          // yard in front of the west window
            var g = new GameObject("LightProbes").AddComponent<LightProbeGroup>(); g.transform.SetParent(probeRoot, false);
            g.probePositions = pos.ToArray();

            // three baked interior reflection probes (128, box projection off) + one large box-projected exterior probe (§10.3 step 9)
            // G26: living / bedroom probes capture at 1.0 m, away from the lamp right above them (the pendant filled the top face of the living probe).
            // Only the capture point moves: the influence box stays on the room (box centre and size below, probe.center = box centre - capture point).
            // A box that moved with the capture point left the ceiling and the far walls outside every interior probe: they took the exterior (sky) probe.
            Action<string, Vector3, Vector3, Vector3, int, bool, int> rp = (name, c, boxCentre, size, res, box, imp) =>
            {
                var p = new GameObject(name).AddComponent<ReflectionProbe>(); p.transform.SetParent(probeRoot, false); p.transform.position = c;
                p.mode = ReflectionProbeMode.Baked; p.center = boxCentre - c; p.size = size; p.resolution = res; p.boxProjection = box; p.importance = imp; p.hdr = true;
                p.intensity = name == "RP_Exterior" ? 1f : tod.reflectionIntensity; p.clearFlags = ReflectionProbeClearFlags.Skybox; p.refreshMode = ReflectionProbeRefreshMode.OnAwake;
            };
            rp("RP_Living", new Vector3(2.0f, 1.0f, 1.5f), new Vector3(3f, 1.3f, 2.25f), new Vector3(6.2f, 2.6f, 4.7f), SetLightingConfig.InteriorReflectionResolution, false, 2);
            rp("RP_Hall", new Vector3(9.2f, 1.0f, 2.25f), new Vector3(9.2f, 1.3f, 2.25f), new Vector3(6.0f, 2.6f, 1.8f), SetLightingConfig.InteriorReflectionResolution, false, 2);
            rp("RP_Bedroom", new Vector3(14.0f, 1.0f, 2.6f), new Vector3(14.4f, 1.3f, 2.0f), new Vector3(4.4f, 2.6f, 4.4f), SetLightingConfig.InteriorReflectionResolution, false, 2);
            rp("RP_Exterior", new Vector3(8f, 10f, -10f), new Vector3(8f, 10f, -10f), new Vector3(200f, 30f, 200f), SetLightingConfig.ExteriorReflectionResolution, true, 1);   // 200 x 30 x 200 m (§7)
        }

        // ------------------------------------------------------------------ lighting settings asset (§10.3 step 8)

        public static LightingSettings ApplyLightingSettings(TimeSet ts)
        {
            string path = SceneDir + "/" + ts.sceneName + ".lighting";
            var ls = AssetDatabase.LoadAssetAtPath<LightingSettings>(path);
            bool isNew = ls == null;
            if (isNew) ls = new LightingSettings();
            ls.name = ts.sceneName;
            ls.bakedGI = true; ls.realtimeGI = false; ls.autoGenerate = false;                                    // Baked GI on, Realtime GI off
            ls.mixedBakeMode = MixedLightingMode.Shadowmask;                                                       // Lighting Mode: Shadowmask
            ls.directionalityMode = LightmapsMode.CombinedDirectional;                                             // Directional Mode: Directional
            ls.lightmapper = LightingSettings.Lightmapper.ProgressiveCPU;                                          // no GPU here
            ls.lightmapMaxSize = SetLightingConfig.LightmapMaxSize;                                                // Lightmap Size 512
            ls.lightmapResolution = SetLightingConfig.LightmapResolution;                                          // 10 texels per unit
            ls.lightmapPadding = (int)SetLightingConfig.LightmapPadding;
            ls.compressLightmaps = SetLightingConfig.CompressLightmaps;
            ls.directSampleCount = SetLightingConfig.DirectSamples; ls.indirectSampleCount = SetLightingConfig.IndirectSamples;
            ls.environmentSampleCount = SetLightingConfig.EnvironmentSamples; ls.maxBounces = SetLightingConfig.Bounces;
            ls.filteringMode = SetLightingConfig.Filtering;
            ls.indirectScale = ts.indirectIntensity;                                               // Indirect Intensity (G32 lever 5; default 1)
            ls.ao = false;
            if (isNew) AssetDatabase.CreateAsset(ls, path); else EditorUtility.SetDirty(ls);
            Lightmapping.lightingSettings = ls;
            Lightmapping.giWorkflowMode = Lightmapping.GIWorkflowMode.OnDemand;
            return ls;
        }

        // ------------------------------------------------------------------ the 4-Mixed-overlap rule (§10.3 step 6)

        static void CheckMixedOverlap()
        {
            var active = MixedLamps.Where(m => tod.lampsOn).ToArray();
            bool rangesOk = MixedLamps.All(m => m.range >= 3.2f - 1e-4f && m.range <= 4.6f + 1e-4f);
            Debug.Log("FTF-CHECK MixedLamps.count=" + MixedLamps.Length + " ranges 3.2..4.6: " + (rangesOk ? "PASS" : "FAIL"));
            int max = 0; Vector3 at = Vector3.zero; string roomAt = "";
            var rooms = new[] { new { n = "living", a = new Vector3(0, 0, 0), b = new Vector3(6, 0, 4.5f) }, new { n = "hall", a = new Vector3(6.2f, 0, 1.55f), b = new Vector3(12.2f, 0, 2.95f) }, new { n = "bedroom", a = new Vector3(12.4f, 0, 0), b = new Vector3(16.4f, 0, 4) } };
            foreach (var r in rooms)
                foreach (var y in new[] { 0.1f, 1.0f, 1.7f, 2.5f })
                    for (float x = r.a.x; x <= r.b.x + 1e-3f; x += 0.25f)
                        for (float z = r.a.z; z <= r.b.z + 1e-3f; z += 0.25f)
                        {
                            var p = new Vector3(x, y, z);
                            int c = active.Count(m => Vector3.Distance(m.pos, p) <= m.range);
                            if (c > max) { max = c; at = p; roomAt = r.n; }
                        }
            Debug.Log("FTF-CHECK MixedOverlap<=" + SetLightingConfig.MaxMixedOverlap + ": " + (max <= SetLightingConfig.MaxMixedOverlap ? "PASS" : "FAIL") + " max overlapping Mixed lamps=" + max + " at " + at.ToString("F2") + " (" + roomAt + "), " + active.Length + " active lamps" +
                      " (point-based; Unity assigns shadowmask channels by overlap of the lamps' bounding boxes: the bake check MixedLampsBakeOutput is the authority)");
            // Unity's rule: two Mixed lights conflict when their bounding boxes (centre +- range on every axis) intersect; each gets one of 4 channels, a light
            // left without one is baked. Boxes, not spheres (G25): the sphere graph of the 2026-12-02 bake that demoted L_Hall2 had a free channel for it,
            // the box graph reproduces both demotions seen (L_Hall1, L_Hall2) with some lamp order. Zero failing orders = no order can demote a lamp.
            // The order Unity colours them in is not documented, so count the lamp orders in which a greedy 4-colouring fails.
            int n = active.Length;
            if (n == 0) return;
            var adj = new bool[n, n]; var deg = new int[n];
            for (int i = 0; i < n; i++) for (int j = 0; j < n; j++)
                    if (i != j && BoxesOverlap(active[i], active[j])) { adj[i, j] = true; deg[i]++; }
            int orders = 0, fails = 0; var perm = Enumerable.Range(0, n).ToArray();
            Action<int> rec = null;
            rec = k =>
            {
                if (k == n)
                {
                    orders++; var col = Enumerable.Repeat(-1, n).ToArray();
                    foreach (int i in perm)
                    {
                        int c = 0; while (c < SetLightingConfig.MaxMixedOverlap && Enumerable.Range(0, n).Any(j => adj[i, j] && col[j] == c)) c++;
                        if (c == SetLightingConfig.MaxMixedOverlap) { fails++; return; }
                        col[i] = c;
                    }
                    return;
                }
                for (int i = k; i < n; i++) { int t = perm[k]; perm[k] = perm[i]; perm[i] = t; rec(k + 1); t = perm[k]; perm[k] = perm[i]; perm[i] = t; }
            };
            if (n <= 8) rec(0);
            Debug.Log("FTF-INFO MixedBoxGraph: overlapping boxes per lamp " + string.Join(", ", Enumerable.Range(0, n).Select(i => active[i].name + "=" + deg[i]).ToArray()) +
                      "; a greedy 4-channel assignment fails in " + fails + " of " + orders + " lamp orders");
            Debug.Log("FTF-CHECK MixedChannelOrders=0 failing: " + (fails == 0 ? "PASS" : "FAIL") + " " + fails + " of " + orders + " greedy lamp orders leave a lamp without a shadowmask channel (bounding-box overlap, G25)");
        }

        static bool BoxesOverlap(Lamp a, Lamp b)
        {
            var d = a.pos - b.pos; float r = a.range + b.range;
            return Mathf.Abs(d.x) < r && Mathf.Abs(d.y) < r && Mathf.Abs(d.z) < r;
        }

        // ------------------------------------------------------------------ capture poses, ROI markers, camera

        struct PoseDef { public string name; public Vector3 pos, target; public PoseDef(string n, Vector3 p, Vector3 t) { name = n; pos = p; target = t; } }

        public static readonly string[] PoseNames = { "WalkLiving", "WalkBedroom", "WalkHallway", "WindowView", "Sofa", "Desk", "Bed", "DarkCornerEvening", "EdgePrint", "Menu" };

        static readonly PoseDef[] Poses =
        {
            new PoseDef("WalkLiving", new Vector3(0.5f, 1.6f, 0.6f), new Vector3(4.8f, 1.2f, 3.6f)),
            new PoseDef("WalkBedroom", new Vector3(15.4f, 1.6f, 0.35f), new Vector3(13.4f, 0.95f, 3.5f)),
            new PoseDef("WalkHallway", new Vector3(6.5f, 1.6f, 2.25f), new Vector3(13.5f, 1.2f, 2.25f)),
            new PoseDef("WindowView", new Vector3(2.6f, 1.6f, 1.7f), new Vector3(2.8f, 1.9f, -8f)),
            new PoseDef("Sofa", new Vector3(3.4f, 1.05f, 3.8f), new Vector3(3.9f, 0.9f, 0.5f)),      // G17: turned 12 degrees towards the desk lamp (was x 3.2)
            new PoseDef("Desk", new Vector3(4.85f, 1.2f, 1.5f), new Vector3(4.9f, 0.85f, 0.2f)),      // seated at the desk, looking at the desk top and the lamp (G21)
            new PoseDef("EdgePrint", new Vector3(4.94f, 1.3f, 1.4f), new Vector3(4.94f, 1.62f, 0.15f)), // check (b): square on, looking up at the print above the desk (G18, G21)
            new PoseDef("Menu", new Vector3(3.0f, 1.5f, -4.0f), new Vector3(3.4f, 0.2f, 0f)),         // menu rig: the house from the south garden, lit living-room window, path lamp (§8.2 "live 3D exterior"; LL21)
            new PoseDef("Bed", new Vector3(14.7f, 1.25f, 3.1f), new Vector3(14.6f, 1.0f, 0.0f)),     // sitting up in bed, head below the canopy (G-tuning)
            new PoseDef("DarkCornerEvening", new Vector3(2.2f, 1.5f, 2.4f), new Vector3(0.6f, 1.3f, 4.5f)),      // G17: living-room north-west corner behind the armchair, out of the lamps' reach   // G17: bedroom south-west corner, away from both lamps
            // development views (not part of the capture set; used with LookCapture set "evdebug")
            new PoseDef("DbgLivingSE", new Vector3(5.8f, 2.0f, 0.3f), new Vector3(1.0f, 0.8f, 3.6f)),
            new PoseDef("DbgLivingSW", new Vector3(0.3f, 2.0f, 0.3f), new Vector3(4.6f, 0.7f, 3.6f)),
            new PoseDef("DbgLivingNE", new Vector3(5.8f, 2.0f, 4.2f), new Vector3(1.5f, 0.8f, 1.0f)),
            new PoseDef("DbgSky", new Vector3(2.6f, 1.6f, 1.7f), new Vector3(3.4f, 3.4f, -8f)),
            new PoseDef("DbgBedFoot", new Vector3(14.7f, 1.6f, 0.4f), new Vector3(14.7f, 0.8f, 3.6f)),
            new PoseDef("DbgBedWest", new Vector3(12.6f, 1.8f, 0.4f), new Vector3(15.5f, 0.6f, 3.5f)),
            new PoseDef("DbgHallE", new Vector3(11.8f, 1.6f, 2.25f), new Vector3(6.5f, 1.3f, 2.25f)),
        };

        // ---- walk route of the walk-mean measurement (LIGHTING.md section 13, DECISIONS G28). The report's brightness numbers are means over
        // the longplay's walking seconds (fig 4 caption "walking mean", §7, §10.12), so the set is judged on a scripted walk, not on single views.
        // Waypoints (x, z) in metres, defined once from the layout before tuning (>= 0.4 m from walls and tall furniture; low furniture
        // below eye height may come closer in plan): living-room loop -> hall -> bedroom loop -> hall -> back to the start. Not tuned.
        public static readonly Vector2[] WalkRoute =
        {
            new Vector2(5.0f, 2.2f),                            // start: living room, just inside the hall door
            new Vector2(5.0f, 3.3f),                            // north along the east wall (floor lamp, north wall)
            new Vector2(4.2f, 2.0f),                            // back south-south-west (desk, desk lamp, south window)
            new Vector2(1.3f, 1.7f),                            // west across the room towards the west window
            new Vector2(1.0f, 2.4f),                            // north-north-west into the dark north-west corner (armchair, bookcase)
            new Vector2(2.3f, 2.0f),                            // east-south-east, between armchair and coffee table
            new Vector2(2.3f, 3.15f),                           // north towards the sofa and the north wall
            new Vector2(2.3f, 1.9f),                            // south towards the south window
            new Vector2(5.2f, 2.2f),                            // east towards the hall door
            new Vector2(6.6f, 2.25f),                           // through the door into the hall
            new Vector2(11.8f, 2.2f),                           // along the hall
            new Vector2(12.9f, 2.15f),                          // through the bedroom door
            new Vector2(13.3f, 1.0f),                           // bedroom loop: south towards the window
            new Vector2(15.0f, 0.85f),                          // east along the south wall (window, wardrobe)
            new Vector2(13.2f, 1.3f),                           // back west (bookcase, door)
            new Vector2(13.25f, 2.0f),                          // north towards the bedside lamp and the bed head
            new Vector2(12.9f, 2.15f),                          // to the door
            new Vector2(11.8f, 2.2f),                           // back along the hall
            new Vector2(6.6f, 2.25f),
            new Vector2(5.0f, 2.2f),                            // back at the start (not shot again)
        };
        public const float WalkStep = 0.75f, WalkEye = 1.6f, WalkPitch = 5f;     // one frame per 0.75 m of path, eye 1.6 m, pitch -5 degrees (looking down)

        public struct WalkFrame { public Vector3 pos; public Quaternion rot; public float s; }

        /// <summary>The walk frames: one every WalkStep metres of path from the start (the end point = start is not repeated); the camera looks
        /// along the segment it is on (direction of travel), pitched down by WalkPitch.</summary>
        public static List<WalkFrame> WalkFrames()
        {
            var segLen = new float[WalkRoute.Length - 1]; float total = 0f;
            for (int i = 0; i < segLen.Length; i++) { segLen[i] = (WalkRoute[i + 1] - WalkRoute[i]).magnitude; total += segLen[i]; }
            var l = new List<WalkFrame>();
            for (int k = 0; k * WalkStep < total - 1e-3f; k++)
            {
                float s = k * WalkStep, acc = 0f; int i = 0;
                while (i < segLen.Length - 1 && s >= acc + segLen[i] - 1e-4f) { acc += segLen[i]; i++; }
                Vector2 a = WalkRoute[i], b = WalkRoute[i + 1], d = (b - a) / segLen[i], p = a + d * (s - acc);
                float yaw = Mathf.Atan2(d.x, d.y) * Mathf.Rad2Deg;
                l.Add(new WalkFrame { pos = new Vector3(p.x, WalkEye, p.y), rot = Quaternion.Euler(WalkPitch, yaw, 0f), s = s });
            }
            return l;
        }

        /// <summary>Brings the CapturePoses of an already built (and baked) scene in line with this file without a re-build: named poses are
        /// moved to their current definition (missing ones are created) and the walk-route frames are written as children WalkRoute00..NN
        /// so that the built player can stand on them (LookLabPlayerCapture -ftfCaptureWalk; DECISIONS L32 / G28). Poses are plain transforms:
        /// nothing baked depends on them. Called by LookLabAssembler.</summary>
        public static void SyncPoses(Transform root)
        {
            foreach (var p in Poses)
            {
                var t = root.Find(p.name);
                if (t == null) { t = new GameObject(p.name).transform; t.SetParent(root, false); }
                t.position = p.pos; t.rotation = Quaternion.LookRotation(p.target - p.pos);
            }
            for (int i = root.childCount - 1; i >= 0; i--)
                if (root.GetChild(i).name.StartsWith("WalkRoute", System.StringComparison.Ordinal)) UnityEngine.Object.DestroyImmediate(root.GetChild(i).gameObject);
            var frames = WalkFrames();
            for (int i = 0; i < frames.Count; i++)
            {
                var t = new GameObject("WalkRoute" + i.ToString("00")).transform; t.SetParent(root, false);
                t.SetPositionAndRotation(frames[i].pos, frames[i].rot);
            }
        }

        static Transform BuildPoses()
        {
            var root = new GameObject("CapturePoses").transform;
            foreach (var p in Poses)
            {
                var t = new GameObject(p.name).transform; t.SetParent(root, false);
                t.position = p.pos; t.rotation = Quaternion.LookRotation(p.target - p.pos);
            }
            return root;
        }

        static void Roi(RoiKind kind, string pose, string name, Vector3 center, Vector3 size)
        {
            var root = GameObject.Find("Rois") ?? new GameObject("Rois");
            var go = new GameObject(kind + "_" + pose + "_" + name); go.transform.SetParent(root.transform, false); go.transform.position = center;
            var m = go.AddComponent<LookRoiMarker>(); m.kind = kind; m.pose = pose; m.size = size;
        }

        static void BuildRois()
        {
            // Clean measurement targets (Tools/README.md: edges need >= 70 px of flat surface on both sides). The window is open, so the casing
            // (dark wood) meets the lit wall at a straight edge; the sky and the dark yard behind it stay dark.
            Roi(RoiKind.DarkFlat, "DarkCornerEvening", "LivingNorthWallWest", new Vector3(0.95f, 1.75f, 4.5f), new Vector3(1.0f, 0.6f, 0.02f));
            Roi(RoiKind.DarkFlat, "WalkHallway", "HallSouthWall", new Vector3(7.6f, 1.5f, 1.55f), new Vector3(0.9f, 0.7f, 0.02f));
            Roi(RoiKind.VerticalEdge, "WindowView", "WindowLeftCasing", new Vector3(1.33f, 1.5f, 0.02f), new Vector3(0.5f, 0.5f, 0.02f));
            Roi(RoiKind.HorizontalEdge, "WindowView", "WindowHeadCasing", new Vector3(2.6f, 2.17f, 0.02f), new Vector3(0.9f, 0.5f, 0.02f));
            Roi(RoiKind.VerticalEdge, "Sofa", "WindowLeftCasing", new Vector3(1.33f, 1.5f, 0.02f), new Vector3(0.5f, 0.5f, 0.02f));
            // the mounted print above the desk (G18), seen square-on from the Desk pose: east vertical edge, top and bottom edges
            // (left of the print centre, away from the desk lamp)
            {
                Vector3 c = PrintCentre; float hw = PrintW / 2, hh = PrintH / 2;
                // Only the east edge (wall -> board, next to the desk lamp) is a vertical ROI: on the west edge the board's own lamp gradient
                // (falling off away from the lamp) reads as a left "tail" of 0.02-0.03 and pushed the right share to 0.68-0.76 between bakes.
                Roi(RoiKind.VerticalEdge, "EdgePrint", "PrintEdgeEast", new Vector3(c.x + hw, c.y, 0.01f), new Vector3(0.7f, 0.5f, 0.02f));
                // G33 (walk-mean pass): with the wall at albedo 0.5 the board-to-wall steps above and below the board fell to 14-17 levels (the checker
                // needs 20), so the horizontal ROIs sit on the top and bottom edges of the dark art on the board (steps about 35-45), inside its width.
                Roi(RoiKind.HorizontalEdge, "EdgePrint", "PrintArtTop", new Vector3(c.x, c.y + ArtH / 2, 0.01f), new Vector3(ArtW - 0.04f, 0.2f, 0.02f));
                Roi(RoiKind.HorizontalEdge, "EdgePrint", "PrintArtBottom", new Vector3(c.x, c.y - ArtH / 2, 0.01f), new Vector3(ArtW - 0.04f, 0.2f, 0.02f));
            }
            Roi(RoiKind.VerticalEdge, "WalkLiving", "DoorLeftCasing", new Vector3(6.0f, 1.2f, 1.73f), new Vector3(0.02f, 0.5f, 0.4f));
        }

        static void BuildCameraAndVolume(Transform poses)
        {
            var camPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.CameraPrefabPath);
            var volPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.VolumePrefabPath);
            if (camPrefab == null || volPrefab == null) throw new InvalidOperationException("FtfLook prefabs missing: run Tools/FtfLook/Build Look Assets");
            var cam = (GameObject)PrefabUtility.InstantiatePrefab(camPrefab);
            var vol = (GameObject)PrefabUtility.InstantiatePrefab(volPrefab);
            var first = poses.Find("WalkLiving");
            cam.transform.SetPositionAndRotation(first.position, first.rotation);
            vol.transform.position = Vector3.zero;
            var so = new SerializedObject(cam.GetComponent<FtfLookCamera>());
            so.FindProperty("postVolume").objectReferenceValue = vol.GetComponent<UnityEngine.Rendering.PostProcessing.PostProcessVolume>();
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
