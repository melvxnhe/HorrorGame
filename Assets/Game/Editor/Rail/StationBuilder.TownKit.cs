// StationBuilder.TownKit.cs  -  things of the town that stand in the stations, too: the kits of Assets/Iwatsuki/Art/Kit (drinks machines, cars,
// bicycles, street trees) with the town's own materials (graphics round 3, critic 10 and 12; DECISIONS FR-483, FR-484). They bring their meshes
// and materials along, nothing is copied. Lit by the light probes like in the street, no lightmap; they throw their baked shadow.
// Needs the town's materials (IwMaterialBuilder) before the station is built: Tools/rebuild_all.sh has that order.
using System;
using System.Collections.Generic;
using System.Linq;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        static Transform s_kits;                                                    // Geometry/TownKits of the station that is being built

        /// <summary>A kit of the town with its foot at p; its front looks along local -z like every piece of furniture here. lod: -1 = all levels, 1 = the
        /// far version only. body: other material for the slot bodySlot. near / gone: metres up to which the near version is drawn and from which nothing is
        /// (0 = the town's switch heights): a station has no occlusion culling, so what stands behind the building is drawn, too.</summary>
        static GameObject TownKit(string kit, string name, Vector3 p, Quaternion r, int lod = -1, string bodySlot = null, string body = null, float scale = 1f, float near = 0f, float gone = 0f)
        {
            string path = IwWorldConfig.KitArtDir + "/" + kit + ".fbx"; var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (model == null) { Warn("no town kit " + path); return null; }
            var root = Anchor(s_kits, name, p, r); root.localScale = Vector3.one * scale;
            var wrap = Node(root, "Model").transform; wrap.localRotation = Quaternion.Euler(IwWorldConfig.AxisWrapperEuler);
            var inst = UnityEngine.Object.Instantiate(model, wrap, false); inst.name = kit;
            var group = inst.GetComponentInChildren<LODGroup>(true);
            if (group != null && lod >= 0)
            {
                UnityEngine.Object.DestroyImmediate(group); group = null;
                foreach (var x in inst.GetComponentsInChildren<Renderer>(true)) if (!x.name.EndsWith("_LOD" + lod, StringComparison.Ordinal)) UnityEngine.Object.DestroyImmediate(x.gameObject);
            }
            if (group != null || gone > 0f)
            {
                if (group == null) { group = inst.AddComponent<LODGroup>(); group.SetLODs(new[] { new LOD(0.1f, inst.GetComponentsInChildren<Renderer>(true)) }); }
                group.RecalculateBounds(); var l = group.GetLODs(); var ls = group.transform.lossyScale; float at1m = group.size * Mathf.Max(Mathf.Abs(ls.x), Mathf.Abs(ls.y), Mathf.Abs(ls.z)) / (2f * Mathf.Tan(30f * Mathf.Deg2Rad));      // screen height at 1 m, 60 degrees
                l[l.Length - 1].screenRelativeTransitionHeight = gone > 0f ? at1m / gone : IwWorldConfig.KitLodCullScreenHeight;
                if (l.Length > 1) l[0].screenRelativeTransitionHeight = Mathf.Clamp(near > 0f ? at1m / near : IwWorldConfig.KitLod0ScreenHeight, l[l.Length - 1].screenRelativeTransitionHeight + 0.01f, 0.95f);
                for (int i = 1; i < l.Length - 1; i++) l[i].screenRelativeTransitionHeight = l[0].screenRelativeTransitionHeight * Mathf.Pow(l[l.Length - 1].screenRelativeTransitionHeight / l[0].screenRelativeTransitionHeight, i / (l.Length - 1f));      // plants have up to four levels: even steps between the first and the last
                group.SetLODs(l);
            }
            foreach (var t in inst.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticFlags & ~StaticEditorFlags.OccluderStatic);
            int found = 0;
            foreach (var x in inst.GetComponentsInChildren<MeshRenderer>(true))
            {
                x.receiveGI = ReceiveGI.LightProbes;
                x.sharedMaterials = x.sharedMaterials.Select(m => { string n = m != null ? IwMaterialBuilder.CleanName(m.name) : ""; return TownMaterial(n == bodySlot ? body : n, kit); }).ToArray();
                found++; s_renderers++;
            }
            if (found == 0) Warn("town kit " + kit + ": no renderer left (LOD " + lod + ")");
            return root.gameObject;
        }

        /// <summary>The town's material, at night its twin where there is one (what glows is weaker then, FR-235).</summary>
        static Material TownMaterial(string name, string kit)
        {
            Material m = s_night ? AssetDatabase.LoadAssetAtPath<Material>(IwMaterialBuilder.MaterialPath(name + IwMaterialBuilder.NightSuffix)) : null;
            if (m == null) m = AssetDatabase.LoadAssetAtPath<Material>(IwMaterialBuilder.MaterialPath(name));
            if (m == null) Warn("town kit " + kit + ": no material " + name + " (run the material import first)");
            return m;
        }

        // ================================================================== parked bicycles (picture cards) and cars far away

        const float BikeGone = 26f;                                                  // a kit bicycle has 2,000 triangles and no far version
        const float BikeLen = 1.92f, BikeHigh = 1.15f;                              // cell of the picture BikeCards.png (Tools/world/station/bike_card.py)

        /// <summary>A bicycle of 30 triangles: the town's own one as a picture from the side, with a basket, handlebar and saddle that have width.
        /// p = the ground under its middle, front along local -z, kind 0 to 3 = colour.</summary>
        static void BikeCard(MB mb, Vector3 p, Quaternion r, int kind)
        {
            float u = (kind & 1) * 0.5f, w = kind < 2 ? 0.5f : 0f, h = BikeLen * 0.5f;
            foreach (float s in new[] { -1f, 1f })
                mb.QuadW(p + r * V3(s * 0.012f, 0f, -h), p + r * V3(s * 0.012f, BikeHigh, -h), p + r * V3(s * 0.012f, BikeHigh, h), p + r * V3(s * 0.012f, 0f, h),
                         new Vector2(u, w), new Vector2(u, w + 0.5f), new Vector2(u + 0.5f, w + 0.5f), new Vector2(u + 0.5f, w), r * V3(s, 0f, 0f), "Hi_BikeCard");
            LBox(mb, p, r, V3(0f, 0.985f, -0.66f), V3(0.32f, 0.21f, 0.27f), "Hi_BikeBasket", FXN | FXP | FZN | FZP);
            LBox(mb, p, r, V3(0f, 1.08f, -0.35f), V3(0.54f, 0.03f, 0.04f), "Hi_BikeDark", FYP | FZN | FZP);
            LBox(mb, p, r, V3(0f, 0.905f, 0.12f), V3(0.16f, 0.05f, 0.27f), "Hi_BikeDark", FNoBottom);
        }

        /// <summary>A parked car in the distance: body, cabin and glass band with slanted ends, round wheels (150 triangles). Front along +X.</summary>
        static void FarCar(MB mb, Vector3 c, Quaternion rot, float len, string body)
        {
            const float w = 0.84f, top = 1.47f; float h = len * 0.5f; Vector3 X = rot * Vector3.right, U = Vector3.up, Z = rot * Vector3.forward;
            mb.Prism(new[] { new Vector2(-h, 0.26f), new Vector2(h, 0.26f), new Vector2(h, 0.64f), new Vector2(h * 0.46f, 0.90f), new Vector2(-h * 0.95f, 0.94f) }, c, X, U, Z, -w, w, body);
            Vector2 a0 = new Vector2(-h * 0.93f, 0.92f), a1 = new Vector2(-h * 0.70f, top), b0 = new Vector2(h * 0.44f, 0.89f), b1 = new Vector2(h * 0.10f, top);
            mb.Prism(new[] { a0, b0, b1, a1 }, c, X, U, Z, -w + 0.07f, w - 0.07f, body);
            Vector2 e = new Vector2(0.015f, 0f);
            mb.Prism(new[] { Vector2.Lerp(a0, a1, 0.14f) - e, Vector2.Lerp(b0, b1, 0.14f) + e, Vector2.Lerp(b0, b1, 0.86f) + e, Vector2.Lerp(a0, a1, 0.86f) - e }, c, X, U, Z, -w + 0.055f, w - 0.055f, "Hi_CarGlass");
            var wheel = Enumerable.Range(0, 8).Select(i => new Vector2(Mathf.Cos((i + 0.5f) * Mathf.PI / 4f), Mathf.Sin((i + 0.5f) * Mathf.PI / 4f)) * 0.32f).ToArray();
            foreach (float sx in new[] { -0.62f, 0.62f }) foreach (float sz in new[] { -1f, 1f }) mb.Prism(wheel, c + X * (sx * h) + U * 0.30f, X, U, Z, sz * (w + 0.015f), sz * (w - 0.18f), "Hi_BikeDark");
            foreach (float sz in new[] { -0.62f, 0.62f })
            {
                mb.Box(c + X * (h * 0.985f) + U * 0.66f + Z * sz, V3(0.10f, 0.13f, 0.30f), rot, "SteelWhite", FXP | FYP | FZN | FZP); mb.Box(c - X * (h * 0.965f) + U * 0.80f + Z * sz, V3(0.08f, 0.15f, 0.24f), rot, "BellRed", FXN | FYP | FZN | FZP);
            }
        }

        static readonly string[] CarKits = { "Prop_Car_Hatch", "Prop_KeiCar", "Prop_KeiCar_Van", "Prop_Minivan" }, CarPaints = { "White", "Black", "Silver", "PinkBeige", "DarkBlue", "Red", "Grey", "PaleBlue" };

        /// <summary>A car of the town, nose along local -z. near = 0: the far version alone (2,000 triangles), else metres.</summary>
        static void KitCar(Transform cols, string name, Vector3 p, Quaternion r, int kit, int paint, float near = 0f, float gone = 60f)
        {
            TownKit(CarKits[kit], name, p, r, near > 0f ? -1 : 1, "IW_Car_Body", "IW_Car_Body_" + CarPaints[paint], 1f, near, gone);
            if (cols != null) Col(cols, name, p + Vector3.up * 0.85f, V3(1.75f, 1.7f, kit == 0 || kit == 3 ? 4.2f : 3.4f), r);
        }
    }
}
