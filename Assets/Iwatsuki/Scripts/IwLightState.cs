// IwLightState.cs  -  a second set of baked light for a scene that is baked twice (package CN, DECISIONS FR-260): the same place with other
// lamps on. Holds the lightmap pages, the light probes and the pictures of the reflection probes that change; the first set stays the scene's
// own LightingData. Both bakes must have the same pages and the same place on them for every renderer (static batching writes that place into
// the vertices of a build): IwWorldBuilder.BakeStates makes the asset and compares; GameSceneChecks refuses a build whose scene was
// baked again without it (field bake). A picture that is the same in both sets is not stored twice (the entry points to the scene's own file).
// Written by code only: <scene folder>_<name>/<scene>_<name>.asset. Swapping costs no memory (the asset is loaded with its scene).
// Binary like LightingData.asset: as text the probes of the town are 54 MB. Binary means Git LFS (.gitattributes), or the line ends get broken.
using System;
using UnityEngine;

namespace Iwatsuki
{
    [PreferBinarySerialization]
    public sealed class IwLightState : ScriptableObject
    {
        [Serializable]
        public struct Page { public Texture2D color, dir, shadowMask; }

        public Page[] pages = new Page[0];
        public LightProbes probes;
        [Tooltip("Pictures of the reflection probes that change, in the order of the component that swaps them.")] public Texture[] reflections = new Texture[0];
        [Tooltip("The scene's own bake that this light fits (hash of its page files): after another bake of the scene alone, objects lie elsewhere on the pages.")] public string bake = "";
        [Tooltip("What the lamps of this state were made from (hash).")] public string source = "";

        /// <summary>The pages as LightmapSettings takes them.</summary>
        public LightmapData[] Maps()
        {
            var m = new LightmapData[pages.Length];
            for (int i = 0; i < m.Length; i++) m[i] = new LightmapData { lightmapColor = pages[i].color, lightmapDir = pages[i].dir, shadowMask = pages[i].shadowMask };
            return m;
        }
    }
}
