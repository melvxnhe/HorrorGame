// FtfUiSpriteDraw.cs  -  our OWN procedurally drawn UI sprites (rule 5: nothing from the game). Pure maths on RGBA byte arrays,
// NO UnityEngine dependency, so the shapes can be unit-tested and dumped outside Unity (Tools/unity/tests/ui_timing).
// Every shape is an analytic signed-distance function with 1 px of anti-aliasing; the pixel icon is hand-placed pixels.
using System;

namespace FtfLook.EditorTools
{
    public static class FtfUiSpriteDraw
    {
        /// <summary>RGBA, row 0 = BOTTOM row (Unity Texture2D order). Straight (non-premultiplied) alpha.</summary>
        public sealed class Image
        {
            public int w, h; public byte[] rgba;
            public Image(int w, int h) { this.w = w; this.h = h; rgba = new byte[w * h * 4]; }
            public void Set(int x, int y, float r, float g, float b, float a)
            {
                int i = (y * w + x) * 4;
                rgba[i] = B(r); rgba[i + 1] = B(g); rgba[i + 2] = B(b); rgba[i + 3] = B(a);
            }
            static byte B(float v) { return (byte)Math.Max(0, Math.Min(255, (int)Math.Round(v * 255f))); }
        }

        static float Cover(float signedDist) { return Math.Max(0f, Math.Min(1f, 0.5f - signedDist)); }   // 1 px AA band
        static float RoundRect(float px, float py, float hx, float hy, float r)
        {
            float qx = Math.Abs(px) - hx + r, qy = Math.Abs(py) - hy + r;
            float ox = Math.Max(qx, 0f), oy = Math.Max(qy, 0f);
            return (float)Math.Sqrt(ox * ox + oy * oy) + Math.Min(Math.Max(qx, qy), 0f) - r;
        }

        /// <summary>White ring (crosshair). Outer radius ~47 % of the size, thickness `thick` of the size.</summary>
        public static Image Ring(int size, float thick = 0.07f)
        {
            var im = new Image(size, size); float c = (size - 1) * 0.5f, ro = size * 0.47f, ri = ro - size * thick;
            for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
            {
                float d = (float)Math.Sqrt((x - c) * (x - c) + (y - c) * (y - c));
                float a = Math.Min(Cover(d - ro), Cover(ri - d));
                im.Set(x, y, 1, 1, 1, a);
            }
            return im;
        }

        /// <summary>White filled disc (dot).</summary>
        public static Image Dot(int size)
        {
            var im = new Image(size, size); float c = (size - 1) * 0.5f, r = size * 0.47f;
            for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
                im.Set(x, y, 1, 1, 1, Cover((float)Math.Sqrt((x - c) * (x - c) + (y - c) * (y - c)) - r));
            return im;
        }

        /// <summary>White rounded rectangle filling the image, corner radius `radius` px: 9-slice with border = radius + 2.</summary>
        public static Image RoundedRect(int size, float radius)
        {
            var im = new Image(size, size); float c = (size - 1) * 0.5f, half = size * 0.5f - 0.5f;
            for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
                im.Set(x, y, 1, 1, 1, Cover(RoundRect(x - c, y - c, half, half, radius)));
            return im;
        }

        /// <summary>Soft drop shadow (black, alpha falls off smoothly): a rounded rect of `inset` px margin, blurred over `spread` px.</summary>
        public static Image SoftShadow(int size, float inset, float radius, float spread)
        {
            var im = new Image(size, size); float c = (size - 1) * 0.5f, half = size * 0.5f - inset;
            for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
            {
                float d = RoundRect(x - c, y - c, half, half, radius);
                float t = Math.Max(0f, Math.Min(1f, 0.5f - d / (2f * spread)));
                float a = t * t * (3f - 2f * t);       // smoothstep across +-spread
                im.Set(x, y, 0, 0, 0, a);
            }
            return im;
        }

        /// <summary>Round avatar: white disc with a mid-grey head-and-shoulders silhouette (tinted by Image.color).</summary>
        public static Image Avatar(int size)
        {
            var im = new Image(size, size); float c = (size - 1) * 0.5f, R = size * 0.48f;
            for (int y = 0; y < size; y++) for (int x = 0; x < size; x++)
            {
                float px = x - c, py = y - c;
                float disc = Cover((float)Math.Sqrt(px * px + py * py) - R);
                // head: circle above centre; shoulders: ellipse below, both clipped by the disc
                float head = Cover((float)Math.Sqrt(px * px + (py - size * 0.12f) * (py - size * 0.12f)) - size * 0.17f);
                float ex = px / (size * 0.34f), ey = (py + size * 0.40f) / (size * 0.30f);
                float body = Cover(((float)Math.Sqrt(ex * ex + ey * ey) - 1f) * size * 0.30f);
                float sil = Math.Max(head, body);
                float g = 1f - 0.28f * sil;
                im.Set(x, y, g, g, g, disc);
            }
            return im;
        }

        /// <summary>
        /// 14 x 14 pixel-art "message" icon of our own design: a teal rounded square with a white envelope (§8.2: the only deliberately
        /// pixelated drawn element; imported POINT filtered). T = accent teal, W = white, '.' = transparent.
        /// </summary>
        public static readonly string[] MessageIconRows =
        {   // top row first
            "..TTTTTTTTTT..",
            ".TTTTTTTTTTTT.",
            "TTTTTTTTTTTTTT",
            "TTWWWWWWWWWWTT",
            "TTWTWWWWWWTWTT",
            "TTWWTWWWWTWWTT",
            "TTWWWTWWTWWWTT",
            "TTWWWWTTWWWWTT",
            "TTWWWWWWWWWWTT",
            "TTWWWWWWWWWWTT",
            "TTWWWWWWWWWWTT",
            "TTTTTTTTTTTTTT",
            ".TTTTTTTTTTTT.",
            "..TTTTTTTTTT..",
        };

        public static Image MessageIcon(float tr, float tg, float tb)
        {
            var im = new Image(14, 14);
            for (int row = 0; row < 14; row++)
            {
                string s = MessageIconRows[row]; int y = 13 - row;
                for (int x = 0; x < 14; x++)
                {
                    char ch = s[x];
                    if (ch == 'T') im.Set(x, y, tr, tg, tb, 1f);
                    else if (ch == 'W') im.Set(x, y, 1f, 1f, 1f, 1f);
                    else im.Set(x, y, 0, 0, 0, 0);
                }
            }
            return im;
        }
    }
}
