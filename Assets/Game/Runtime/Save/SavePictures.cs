// SavePictures.cs  -  puts the picture of a save (320 x 180 PNG next to the save file) into a RawImage of the load page or the slot picker
// (DECISIONS FR-376). The file is read when a page opens, at most five small files; the texture belongs to the image and is destroyed when
// another picture takes its place or the image goes. A missing or damaged file leaves the dark plate behind the image.
using System;
using System.IO;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    public static class SavePictures
    {
        /// <summary>Shows the PNG at `path` in `image`; null or "" = no picture. True when a picture is shown.</summary>
        public static bool Show(RawImage image, string path)
        {
            if (image == null) return false;
            var old = image.texture as Texture2D;
            image.texture = null; image.enabled = false;
            if (old != null) { if (Application.isPlaying) UnityEngine.Object.Destroy(old); else UnityEngine.Object.DestroyImmediate(old); }
            if (string.IsNullOrEmpty(path)) return false;
            Texture2D t = null;
            try
            {
                t = new Texture2D(2, 2, TextureFormat.RGB24, false) { name = "SavePicture", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
                if (t.LoadImage(File.ReadAllBytes(path), true)) { image.texture = t; image.enabled = true; return true; }
            }
            catch (Exception e) { Debug.LogWarning("SavePictures: " + Path.GetFileName(path) + " not shown: " + e.Message); }
            if (t != null) { if (Application.isPlaying) UnityEngine.Object.Destroy(t); else UnityEngine.Object.DestroyImmediate(t); }
            return false;
        }

        /// <summary>Takes every picture of `images` away and frees its texture (the page closes).</summary>
        public static void Clear(RawImage[] images) { if (images != null) for (int i = 0; i < images.Length; i++) Show(images[i], null); }
    }
}
