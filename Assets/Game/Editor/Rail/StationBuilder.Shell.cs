// StationBuilder.Shell.cs  -  the buildings of the two stations as they are modelled in Blender: Tools/world/station/shell_iwatsuki.py and shell_higashi.py write
// Assets/Iwatsuki/Station/Shell/Shell_<station>.fbx (one object per batch, in station space) and shell_materials.json.
// Emit() hands every batch to ShellSwap before it becomes a mesh: the walls, roofs, floors, ceilings, columns and platform roofs of the boxes built in C# go, the
// faces of the FBX object with the batch's name come in. Renderers, object names, colliders, anchors, lights, probes, signs, gates and furniture stay those of the
// other parts of this class; Tools/world/station/shell_check.py compares the new faces with the clearances of RailLayout.cs.
// BlenderShell = false (or no FBX): the shells of before, unchanged.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        /// <summary>true: the shells of Tools/world/station/shell_*.py. false: the shells made of boxes (StationBuilder.Deck.cs, .Track.cs, .Higashi.*.cs).</summary>
        public static readonly bool BlenderShell = true;

        public const string ShellDir = "Assets/Iwatsuki/Station/Shell";

        /// <summary>Batches that are the FBX alone. The power line N stood where the front of the real building stands; no collider belongs to it.</summary>
        static readonly HashSet<string> ShellWhole = new HashSet<string>
        {
            "DeckShell", "DeckGlass", "DeckColumns", "Floor_Passage", "Floor_Paid", "Sign_front_iwatsuki", "PlazaPower_N", "PlazaWires_N",
            "Hi_DeckShell", "Hi_DeckGlass", "Hi_DeckColumns", "Hi_Floor_Paid", "Hi_Floor_Passage", "Hi_Floor_EastWing", "Hi_Floor_SouthDeck", "Hi_Sign_front_higashi",
        };

        /// <summary>What the boxes of a wall, roof, floor, ceiling or column are made of. The same list as SHELL_MATS and SHELL_KEYS of shell_lab.py.</summary>
        static readonly HashSet<string> ShellKeys = new HashSet<string>
        {
            "WallWhite", "WallInner", "RoofTile", "Ceiling", "RoofFlat", "DeckUnder", "CanopyUnder", "FloorTile",
            "WallBand", "SteelWhite", "WinFrame", "Skirting", "SignPlate", "ColumnGreen", "ColumnBlue", "Hi_ColumnLightBlue", "Hi_TrimGold",
        };

        /// <summary>Whether a triangle of an old batch stays (key = its material, c = its middle, lo / hi = its bounds, t = the middle of its UVs).</summary>
        static bool ShellKeeps(string batch, string key, Vector3 c, Vector3 lo, Vector3 hi, Vector2 t)
        {
            if (ShellWhole.Contains(batch)) return false;
            bool shell = ShellKeys.Contains(key), hi_ = batch.StartsWith("Hi_", StringComparison.Ordinal); string b = hi_ ? batch.Substring(3) : batch;
            if (b == "DeckInterior")
            {
                if (shell) return key == "SignPlate";                               // rods and frames of the hanging signs
                return hi_ || !(key == "ArtLit" || key == "ArtFlat") || !s_art["led"].uv.Contains(t);      // Iwatsuki: round lamps in a dark ceiling instead of light panels
            }
            if (b == "Elevator") return !shell;
            if (b.StartsWith("Stair_", StringComparison.Ordinal)) return !shell || key == "FloorTile";      // the steps are the walk surface
            if (batch == "Canopy_P1" || batch == "Canopy_Island" || batch == "Hi_Canopy")
                return !shell || key == "SteelWhite" && c.y > CanopyY - 0.16f && c.y < CanopyY + 0.005f && hi.x - lo.x < 1.4f && hi.z - lo.z < 0.2f;      // the bodies of the tubes
            if (batch == "PlazaProps")                                              // the police box is part of the front now, its red lamp stays
            {
                var k = KobanX; float z = RailLayout.PlazaZ.y; bool box = lo.x > k.x - 0.6f && hi.x < k.y + 0.6f && lo.z > z - 5f && hi.z < z + 0.5f + 5f;
                bool lamp = Mathf.Abs(c.x - (k.x + k.y) * 0.5f + 0.1f) < 0.35f && hi.y < 3.45f && lo.y > 2.75f && c.z < z;
                return !box || lamp;
            }
            return true;
        }

        static Dictionary<string, MB> s_shell; static string s_shellOf;

        /// <summary>Takes the old shell out of a batch and puts the modelled one in. Cut letters are lit by the probes: their edges are finer than a texel.</summary>
        static void ShellSwap(MB mb, ref Lit lit)
        {
            if (!BlenderShell || mb == null) return;
            var fbx = ShellBatches(mb.name.StartsWith("Hi_", StringComparison.Ordinal) ? "Shell_Higashi" : "Shell_Iwatsuki"); if (fbx == null) return;
            MB add; fbx.TryGetValue(mb.name, out add);
            if (!mb.Empty && (add != null || ShellWhole.Contains(mb.name) || mb.name == "PlazaProps")) ShellCut(mb);
            if (add == null) return;
            foreach (var k in add.Keys)
            {
                int at = mb.v.Count; var map = new Dictionary<int, int>(); var to = mb.Tris(k);
                foreach (int i in add.Tris(k))
                {
                    int j; if (!map.TryGetValue(i, out j)) { j = at + map.Count; map[i] = j; mb.v.Add(add.v[i]); mb.n.Add(add.n[i]); mb.uv.Add(add.uv[i]); }
                    to.Add(j);
                }
            }
            if (mb.name.Contains("Sign_")) lit = Lit.Probe;
        }

        /// <summary>Rebuilds a batch from the triangles that stay; the steps keep their layout for the lightmap (MB.unrolled).</summary>
        static void ShellCut(MB mb)
        {
            var old = new MB(mb.name); old.v.AddRange(mb.v); old.n.AddRange(mb.n); old.uv.AddRange(mb.uv); foreach (var q in mb.unrolled) old.unrolled[q.Key] = q.Value;
            foreach (var k in mb.Keys) old.Tris(k).AddRange(mb.Tris(k));
            mb.Clear(); var map = new Dictionary<int, int>();
            foreach (var k in old.Keys)
            {
                var t = old.Tris(k);
                for (int i = 0; i + 2 < t.Count; i += 3)
                {
                    Vector3 a = old.v[t[i]], b = old.v[t[i + 1]], c = old.v[t[i + 2]];
                    if (!ShellKeeps(mb.name, k, (a + b + c) / 3f, Vector3.Min(a, Vector3.Min(b, c)), Vector3.Max(a, Vector3.Max(b, c)), (old.uv[t[i]] + old.uv[t[i + 1]] + old.uv[t[i + 2]]) / 3f)) continue;
                    var to = mb.Tris(k);
                    for (int e = 0; e < 3; e++)
                    {
                        int o = t[i + e], j;
                        if (!map.TryGetValue(o, out j))
                        {
                            j = mb.v.Count; map[o] = j; mb.v.Add(old.v[o]); mb.n.Add(old.n[o]); mb.uv.Add(old.uv[o]);
                            Vector3 flat; if (old.unrolled.TryGetValue(o, out flat)) mb.unrolled[j] = flat;
                        }
                        to.Add(j);
                    }
                }
            }
        }

        /// <summary>The objects of a shell file in station space, by batch name; null when there is no file (the old shell stays then).</summary>
        static Dictionary<string, MB> ShellBatches(string file)
        {
            if (s_shellOf == file) return s_shell;
            s_shellOf = file; s_shell = null; string path = ShellDir + "/" + file + ".fbx"; var model = ShellModel(path);
            if (model == null) { Warn("no " + path + " (Tools/world/station/shell_*.py): the shell made of boxes stays"); return null; }
            var d = new Dictionary<string, MB>(); int tris = 0; var turn = Matrix4x4.Rotate(Quaternion.Euler(IwWorldConfig.AxisWrapperEuler));
            foreach (var mf in model.GetComponentsInChildren<MeshFilter>(true))
            {
                var m = mf.sharedMesh; var r = mf.GetComponent<MeshRenderer>(); if (m == null || r == null) continue;
                var w = turn * mf.transform.localToWorldMatrix; var v = m.vertices; var n = m.normals; var uv = m.uv; var mats = r.sharedMaterials; var mb = new MB(mf.name);
                for (int i = 0; i < v.Length; i++) { mb.v.Add(w.MultiplyPoint3x4(v[i])); mb.n.Add(w.MultiplyVector(n[i]).normalized); mb.uv.Add(uv[i]); }
                for (int s = 0; s < m.subMeshCount; s++)
                {
                    string key = s < mats.Length && mats[s] != null ? IwMaterialBuilder.CleanName(mats[s].name) : ""; if (!s_matTable.ContainsKey(key)) Warn(file + "/" + mf.name + ": no material '" + key + "' in the table");
                    var t = m.GetTriangles(s); var to = mb.Tris(key); tris += t.Length / 3;
                    for (int i = 0; i + 2 < t.Length; i += 3)
                    {
                        Vector3 a = mb.v[t[i]], b = mb.v[t[i + 1]], c = mb.v[t[i + 2]]; bool back = Vector3.Dot(Vector3.Cross(b - a, c - a), mb.n[t[i]] + mb.n[t[i + 1]] + mb.n[t[i + 2]]) < 0f;
                        to.Add(t[i]); to.Add(back ? t[i + 2] : t[i + 1]); to.Add(back ? t[i + 1] : t[i + 2]);
                    }
                }
                d[mf.name] = mb;
            }
            Log("shell " + path + ": " + d.Count + " batches, " + tris + " triangles"); return s_shell = d;
        }

        /// <summary>The model with the import settings this needs (its folder is outside IwImportRules'): readable, normals of the file, one unit = 1 m.</summary>
        static GameObject ShellModel(string path)
        {
            var mi = AssetImporter.GetAtPath(path) as ModelImporter; if (mi == null) return null;
            if (!mi.isReadable || mi.generateSecondaryUV || mi.importNormals != ModelImporterNormals.Import || mi.importTangents != ModelImporterTangents.None || mi.bakeAxisConversion ||
                mi.meshCompression != ModelImporterMeshCompression.Off || mi.materialImportMode != ModelImporterMaterialImportMode.ImportViaMaterialDescription)
            {
                IwImportRules.ApplyModel(mi, true); mi.generateSecondaryUV = false; mi.importTangents = ModelImporterTangents.None; mi.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<GameObject>(path);
        }

        /// <summary>The materials of the shells, from the table the generator writes (shell_kit.MATS): the UVs are metres and stand on the right floor already.</summary>
        static void ShellMaterials(Dictionary<string, MatSpec> t)
        {
            s_shellOf = null; string path = ShellDir + "/shell_materials.json"; if (!BlenderShell || !File.Exists(path)) return;
            foreach (var q in IwJson.O(IwJson.Parse(File.ReadAllText(path))))
            {
                var o = IwJson.O(q.Value); var c = IwJson.A(o, "color"); var s = S(IwJson.F(c[0]), IwJson.F(c[1]), IwJson.F(c[2]), IwJson.F(o, "smooth", 0.3f), IwJson.F(o, "metal")).Art(IwJson.S(o, "tex"), IwJson.F(o, "tile", 1f), IwJson.S(o, "normal"), IwJson.S(o, "gloss"), IwJson.F(o, "bump", 1f));
                s.glossAlpha = IwJson.B(o, "alpha_smooth"); var e = IwJson.A(o, "emission");
                if (e != null) { s.emissive = true; s.emission = new Color(IwJson.F(e[0]), IwJson.F(e[1]), IwJson.F(e[2])); s.texAsset = ArtTex(IwJson.S(o, "tex")); s.glow = ArtTex(IwJson.S(o, "glow")); }      // lamps hang next to all that glows: nothing of it goes into the bake
                t[q.Key] = s;
            }
        }

        /// <summary>The windows on the bare walls of the modelled Higashi-Iwatsuki, for the rust and soot under their sills (StationBuilder.Higashi.Wear.cs): left end, width, height of
        /// the sill. shell_higashi.py under(): `up`, `lo` on the north wall, `hw` on the west wall.</summary>
        static readonly Vector3[] HShellNorth =
        {
            new Vector3(3.2f, 0.95f, 8.55f), new Vector3(5.2f, 0.95f, 8.55f), new Vector3(7.4f, 1.6f, 8.5f), new Vector3(14.6f, 0.75f, 8.75f), new Vector3(19.4f, 0.75f, 8.75f),
            new Vector3(3.4f, 1.1f, 4.6f), new Vector3(8.6f, 1.1f, 4.6f), new Vector3(16.2f, 1.1f, 4.6f), new Vector3(19.6f, 1.1f, 4.6f),
            new Vector3(3.2f, 1.6f, 1.35f), new Vector3(8.2f, 1.6f, 1.35f), new Vector3(14.6f, 1.6f, 1.35f),
        };
        static readonly Vector3[] HShellWest =
        {
            new Vector3(14.9f, 1f, 4.5f), new Vector3(14.9f, 1f, 8.5f), new Vector3(18.4f, 1f, 4.5f), new Vector3(18.4f, 1f, 8.5f), new Vector3(22.7f, 1f, 4.5f), new Vector3(22.7f, 1f, 8.5f),
        };

        static void HShellSills(float north, float west)
        {
            uint n = 700u;
            foreach (var w in HShellNorth) SillMarks(true, north, 1f, w.x, w.x + w.y, w.z - 0.05f, n++);
            foreach (var w in HShellWest) SillMarks(false, west, -1f, w.x, w.x + w.y, w.z - 0.05f, n++);
        }
    }
}
