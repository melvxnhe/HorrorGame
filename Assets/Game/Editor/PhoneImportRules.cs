// PhoneImportRules.cs  -  import settings of the phone's art (PLAN C3 / C7), so a fresh import gives the same result every time:
//   Assets/Game/Art/Phone/Icons  white sprites, 9-slice borders on the rounded panels (make_icons.py sizes), no mipmaps;
//   Assets/Game/Art/Phone/Feed   540x960 stills: no mipmaps, max 1024, high-quality compression, clamp;
//   Assets/Game/Art/Map          3300x1260 map pictures at 4 px/m: max 4096, uncompressed (thin lines and kana must stay sharp),
//                                mipmaps on (the map is shown at 0.275x / 0.55x / 1.1x), trilinear, clamp.
// The Noto Sans CJK JP subset (Assets/Game/UI/Fonts/Resources) keeps Unity's default font import (dynamic, used by GameFonts).
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public sealed class PhoneImportRules : AssetPostprocessor
    {
        const string Icons = "Assets/Game/Art/Phone/Icons/", Feed = "Assets/Game/Art/Phone/Feed/", Map = "Assets/Game/Art/Map/";

        /// <summary>9-slice border (px, all sides) of an icon file, 0 for plain icons. Matches Tools/game/clips/make_icons.py.</summary>
        public static int BorderOf(string fileName)
        {
            switch (fileName)
            {
                case "ph_round22": return 24;
                case "ph_round12": return 14;
                case "ph_body": return 60;
                case "ph_screen": return 48;
                default: return 0;
            }
        }

        void OnPreprocessTexture()
        {
            var ti = (TextureImporter)assetImporter;
            string p = assetPath.Replace('\\', '/');
            if (p.StartsWith(Icons))
            {
                ti.textureType = TextureImporterType.Sprite;
                ti.spriteImportMode = SpriteImportMode.Single;
                ti.mipmapEnabled = false;
                ti.alphaIsTransparency = true;
                ti.wrapMode = TextureWrapMode.Clamp;
                ti.filterMode = FilterMode.Bilinear;
                ti.textureCompression = TextureImporterCompression.Uncompressed;
                int b = BorderOf(System.IO.Path.GetFileNameWithoutExtension(p));
                var s = new TextureImporterSettings(); ti.ReadTextureSettings(s);
                s.spriteMeshType = SpriteMeshType.FullRect;
                s.spriteBorder = new Vector4(b, b, b, b);
                s.spritePixelsPerUnit = 100f;
                ti.SetTextureSettings(s);
            }
            else if (p.StartsWith(Feed))
            {
                ti.textureType = TextureImporterType.Default;
                ti.mipmapEnabled = false;
                ti.maxTextureSize = 1024;
                ti.wrapMode = TextureWrapMode.Clamp;
                ti.textureCompression = TextureImporterCompression.CompressedHQ;
                ti.npotScale = TextureImporterNPOTScale.None;
            }
            else if (p.StartsWith(Map))
            {
                ti.textureType = TextureImporterType.Default;
                ti.mipmapEnabled = true;
                ti.maxTextureSize = 4096;
                ti.wrapMode = TextureWrapMode.Clamp;
                ti.filterMode = FilterMode.Trilinear;
                ti.alphaSource = TextureImporterAlphaSource.None;                 // about 22 MB with mipmaps (Direct3D 11 has no 24-bit format: 4 bytes a pixel); a scene holds only its own picture
                ti.textureCompression = TextureImporterCompression.Uncompressed;
                ti.npotScale = TextureImporterNPOTScale.None;
            }
        }
    }
}
