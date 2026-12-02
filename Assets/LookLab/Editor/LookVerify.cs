// LookVerify.cs  -  standing image-based verification of the PPv2 interplay and of the 8 presets (§4.1, §4.2, §10.5).
// Batch: -executeMethod LookLab.EditorTools.LookVerify.Run   (FTF-VERIFY lines, exit 0 = every check PASS)
// Renders the GreyBox scene through the real chain (LookCapture.Render: HDR camera -> PPv2 -> FtfRecipeLook) at 960 x 540
// with the fixed clock and measures differences between renders that differ in exactly one switch:
//  1  PPv2 runs BEFORE our chain and is visible: AO on/off and bloom on/off change the image, and the change is scaled by
//     our final gain (x2.0 vs x1.3 on the same pre-gain picture), which is only possible if PPv2 feeds FtfRecipeLook.
//     "Directly to Camera Target" stays off on the layer after every preset.
//  2  gain of every preset on an unlit 0.25 card (x1.3 / x2.0 / x1.3 / x1.0 / x1.3 / x2.0 / x1.3 / x1.36)
//  3  corner CA only on seated and bed states, only in the corners (centre unchanged)
//  4  BlurHole + dream only on the drowsy states
//  5  grain amount 0.020 (WalkingLit) : 0.016 (others) : 0.033 (Menu) from the brightest grain cell on a dark card
//  6  bleed 2.5 in the menu vs 2.0: centroid of the bleed's trail right of a bar edge scales by 1.25
//  7  menu: PPv2 layer off; switching AO/bloom changes nothing (bit-exact)
// Difference images of 1 are written to Captures/verify/ (x8 amplified).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using S = FtfRecipeLook.CameraState;

namespace LookLab.EditorTools
{
    public static class LookVerify
    {
        const int W = 960, H = 540;
        static int fails, checks;
        static LookCapture.Rig rig;
        static string outDir = "Captures/verify";

        static readonly Dictionary<S, float> Gain = new Dictionary<S, float> {
            { S.WalkingLit, 1.3f }, { S.WalkingDark, 2f }, { S.SeatedLit, 1.3f }, { S.SeatedDarkNoGain, 1f },
            { S.DrowsyBedLit, 1.3f }, { S.DrowsyBedDark, 2f }, { S.AwakeBed, 1.3f }, { S.Menu, 1.36f } };
        static readonly Dictionary<S, float> Grain = new Dictionary<S, float> {
            { S.WalkingLit, 0.020f }, { S.WalkingDark, 0.016f }, { S.SeatedLit, 0.016f }, { S.SeatedDarkNoGain, 0.016f },
            { S.DrowsyBedLit, 0.016f }, { S.DrowsyBedDark, 0.016f }, { S.AwakeBed, 0.016f }, { S.Menu, 0.033f } };
        static bool HasCA(S s) { return s == S.SeatedLit || s == S.SeatedDarkNoGain || s == S.DrowsyBedLit || s == S.DrowsyBedDark; }
        static bool IsDrowsy(S s) { return s == S.DrowsyBedLit || s == S.DrowsyBedDark; }

        public static void Run()
        {
            int code = 1;
            try
            {
                fails = 0; checks = 0;
                Directory.CreateDirectory(outDir);
                var scene = EditorSceneManager.OpenScene(GreyBoxBuilder.ScenePath, OpenSceneMode.Single);
                rig = new LookCapture.Rig(scene);
                rig.SetSize(W, H);
                PostProcessing();
                Gains();
                CornerCaAndDrowsy();
                GrainAmounts();
                BleedScale();
                Menu();
                rig.Dispose();
                Log("RESULT " + (fails == 0 ? "PASS" : "FAIL") + " (" + (checks - fails) + "/" + checks + " checks)");
                code = fails == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-VERIFY exception: " + e); }
            EditorApplication.Exit(code);
        }

        // ------------------------------------------------------------------ helpers

        static void Log(string s) { Debug.Log("FTF-VERIFY " + s); }
        static string N(double v) { return v.ToString("0.####", CultureInfo.InvariantCulture); }
        static void Check(string name, bool ok, string detail)
        {
            checks++; if (!ok) fails++;
            Log((ok ? "PASS " : "FAIL ") + name + "  " + detail);
        }

        // pp = false switches the PPv2 layer off for the shot: PPv2's dither changes on every render (§4.1 row 3), so
        // comparisons of one look switch must run without it to be bit-exact.
        static Color32[] Shot(string pose, S state, string tod, FtfLayers layers, bool ao = true, bool bloom = true, bool pp = true)
        {
            var e = new CaptureEntry { scenePath = GreyBoxBuilder.ScenePath, scene = "GreyBox", pose = pose, state = state, timeOfDay = tod, layers = layers, ao = ao, bloom = bloom };
            rig.lookCam.PostProcessingEnabled = pp;
            var tex = LookCapture.Render(rig, e, rig.poses.Find(pose), W, H, 1000, 1000f / 60f, true);
            rig.lookCam.PostProcessingEnabled = true;
            var px = tex.GetPixels32();
            UnityEngine.Object.DestroyImmediate(tex);
            return px;
        }

        static double L(Color32 c) { return 0.299 * c.r + 0.587 * c.g + 0.114 * c.b; }

        // mean luma over a centred box (fractions of the frame)
        static double MeanBox(Color32[] p, float fx0, float fy0, float fx1, float fy1)
        {
            double s = 0; int n = 0;
            for (int y = (int)(fy0 * H); y < (int)(fy1 * H); y++)
                for (int x = (int)(fx0 * W); x < (int)(fx1 * W); x++) { s += L(p[y * W + x]); n++; }
            return s / n;
        }

        static double AbsDiffBox(Color32[] a, Color32[] b, float fx0, float fy0, float fx1, float fy1)
        {
            double s = 0; int n = 0;
            for (int y = (int)(fy0 * H); y < (int)(fy1 * H); y++)
                for (int x = (int)(fx0 * W); x < (int)(fx1 * W); x++)
                {
                    int i = y * W + x;
                    s += Math.Abs(a[i].r - b[i].r) + Math.Abs(a[i].g - b[i].g) + Math.Abs(a[i].b - b[i].b); n += 3;
                }
            return s / n;
        }

        static double AbsDiff(Color32[] a, Color32[] b) { return AbsDiffBox(a, b, 0, 0, 1, 1); }

        static double CornerDiff(Color32[] a, Color32[] b)
        {
            return (AbsDiffBox(a, b, 0, 0, 0.1f, 0.1f) + AbsDiffBox(a, b, 0.9f, 0, 1, 0.1f) + AbsDiffBox(a, b, 0, 0.9f, 0.1f, 1) + AbsDiffBox(a, b, 0.9f, 0.9f, 1, 1)) / 4;
        }

        static void SaveDiff(Color32[] a, Color32[] b, string name)
        {
            var t = new Texture2D(W, H, TextureFormat.RGBA32, false, true);
            var o = new Color32[a.Length];
            for (int i = 0; i < a.Length; i++)
                o[i] = new Color32((byte)Mathf.Min(255, 8 * Math.Abs(a[i].r - b[i].r)), (byte)Mathf.Min(255, 8 * Math.Abs(a[i].g - b[i].g)),
                                   (byte)Mathf.Min(255, 8 * Math.Abs(a[i].b - b[i].b)), 255);
            t.SetPixels32(o); t.Apply();
            File.WriteAllBytes(Path.Combine(outDir, name + ".png"), t.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(t);
        }

        // Signed sum of (a - b) luma over pixels below clipping in all four images (the gain acts linearly there; PPv2's
        // zero-mean dither cancels in the sum).
        static double UnclippedDiff(Color32[] a, Color32[] b, Color32[] c, Color32[] d)
        {
            double s = 0;
            for (int i = 0; i < a.Length; i++)
            {
                if (L(a[i]) > 245 || L(b[i]) > 245 || L(c[i]) > 245 || L(d[i]) > 245) continue;
                s += L(a[i]) - L(b[i]);
            }
            return s;
        }

        // ------------------------------------------------------------------ 1 PPv2 before the chain

        static void PostProcessing()
        {
            // Gain-only chain (no grain/bleed/jitter/tears): output = gain x the 8-bit picture PPv2 handed over.
            var gainOnly = FtfLayers.Gain;
            var litAoOn = Shot("LampEdge", S.WalkingLit, "evening", gainOnly);
            var litAoOff = Shot("LampEdge", S.WalkingLit, "evening", gainOnly, ao: false);
            var drkAoOn = Shot("LampEdge", S.WalkingDark, "evening", gainOnly);
            var drkAoOff = Shot("LampEdge", S.WalkingDark, "evening", gainOnly, ao: false);
            var litBlOff = Shot("LampEdge", S.WalkingLit, "evening", gainOnly, bloom: false);
            var drkBlOff = Shot("LampEdge", S.WalkingDark, "evening", gainOnly, bloom: false);
            double aoD = AbsDiff(litAoOn, litAoOff), blD = AbsDiff(litAoOn, litBlOff);
            Check("PPv2 AO visible", aoD > 0.05 && MeanBox(litAoOn, 0, 0, 1, 1) < MeanBox(litAoOff, 0, 0, 1, 1),
                  "mean |AO on - AO off| = " + N(aoD) + " levels, AO on darker: " + N(MeanBox(litAoOn, 0, 0, 1, 1)) + " < " + N(MeanBox(litAoOff, 0, 0, 1, 1)));
            Check("PPv2 bloom visible", blD > 0.05 && MeanBox(litAoOn, 0, 0, 1, 1) > MeanBox(litBlOff, 0, 0, 1, 1),
                  "mean |bloom on - bloom off| = " + N(blD) + " levels, bloom on brighter");
            double rAo = UnclippedDiff(drkAoOn, drkAoOff, litAoOn, litAoOff) / UnclippedDiff(litAoOn, litAoOff, drkAoOn, drkAoOff);
            double rBl = UnclippedDiff(drkAoOn, drkBlOff, litAoOn, litBlOff) / UnclippedDiff(litAoOn, litBlOff, drkAoOn, drkBlOff);
            // x2.0 / x1.3 = 1.538: PPv2's change passes through our gain; ~1.0 would mean PPv2 acted after our chain.
            Check("PPv2 AO before FtfRecipeLook", Math.Abs(rAo - 2.0 / 1.3) < 0.12, "AO difference x2.0 / x1.3 = " + N(rAo) + " (expect 1.538)");
            Check("PPv2 bloom before FtfRecipeLook", Math.Abs(rBl - 2.0 / 1.3) < 0.12, "bloom difference x2.0 / x1.3 = " + N(rBl) + " (expect 1.538)");
            SaveDiff(litAoOn, litAoOff, "ppv2_ao_on_minus_off_x8");
            SaveDiff(litAoOn, litBlOff, "ppv2_bloom_on_minus_off_x8");
            var pl = rig.cam.GetComponent<UnityEngine.Rendering.PostProcessing.PostProcessLayer>();
            bool directOff = true;
            foreach (S s in FtfLookPreset.BuiltInStates)
            {
                Shot("ChartMidGrey", s, "evening", FtfLayers.All);
                directOff &= pl != null && !pl.finalBlitToCameraTarget;
            }
            Check("Directly to Camera Target off", directOff, "PostProcessLayer.finalBlitToCameraTarget false after every preset (§10.5 step 2)");
        }

        // ------------------------------------------------------------------ 2 gains

        static void Gains()
        {
            var pre = Shot("ChartMidGrey", S.WalkingLit, "evening", FtfLayers.None);
            double m0 = MeanBox(pre, 0.3f, 0.3f, 0.7f, 0.7f);
            foreach (S s in FtfLookPreset.BuiltInStates)
            {
                var p = Shot("ChartMidGrey", s, "evening", FtfLayers.Gain);
                double g = MeanBox(p, 0.3f, 0.3f, 0.7f, 0.7f) / m0;
                Check("gain " + s, Math.Abs(g - Gain[s]) < 0.02, "measured x" + N(g) + " (expect x" + N(Gain[s]) + ", card " + N(m0) + "/255 before the gain)");
            }
        }

        // ------------------------------------------------------------------ 3, 4 corner CA, blur + dream

        static void CornerCaAndDrowsy()
        {
            foreach (S s in FtfLookPreset.BuiltInStates)
            {
                string tod = s == S.WalkingDark || s == S.SeatedDarkNoGain || s == S.DrowsyBedDark ? "night" : "evening";
                var all = Shot("RoomWide", s, tod, FtfLayers.All, pp: false);
                var noCa = Shot("RoomWide", s, tod, FtfLayers.All & ~FtfLayers.CornerCA, pp: false);
                double corner = CornerDiff(all, noCa), centre = AbsDiffBox(all, noCa, 0.4f, 0.4f, 0.6f, 0.6f);
                // With CA the picture makes one more trip through a bilinear-sampled FP16 target; that is not bit-exact on
                // every rasteriser (sample positions a hair off the texel centre), so the centre may change by a stray level.
                bool okCa = HasCA(s) ? corner > 0.05 && centre < 0.02 && corner > 20 * centre : corner == 0 && centre == 0;
                Check("corner CA " + s, okCa, "corner diff " + N(corner) + ", centre diff " + N(centre) + (HasCA(s) ? " (expect corners only: corner > 20 x centre, centre < 0.02)" : " (expect none, exactly)"));
                var noBd = Shot("RoomWide", s, tod, FtfLayers.All & ~(FtfLayers.BlurHole | FtfLayers.Dream), pp: false);
                double bd = AbsDiff(all, noBd);
                Check("blur+dream " + s, IsDrowsy(s) ? bd > 0.5 : bd == 0, "mean |with - without BlurHole+Dream| = " + N(bd) + (IsDrowsy(s) ? " (expect > 0)" : " (expect 0)"));
            }
        }

        // ------------------------------------------------------------------ 5 grain amounts

        // Pre-gain (gain layer off), PPv2 off: the output is the 8-bit RT of pass A. On a flat 0.03 card the brightest grain
        // cell lifts R by round(7.65 + 255 x amount x 1.0002) - round(7.65) levels (h^3 of the brightest of ~10^4 cells ~ 1;
        // §4.1 row 4: "at most about +4/255 before the gain" for 0.016).
        static void GrainAmounts()
        {
            var lift = new Dictionary<S, double>();
            foreach (S s in FtfLookPreset.BuiltInStates)
            {
                var on = Shot("ChartDarkFlat", s, "evening", FtfLayers.Grain, pp: false);
                var off = Shot("ChartDarkFlat", s, "evening", FtfLayers.None, pp: false);
                int maxOn = 0, maxOff = 0;
                for (int y = (int)(0.2f * H); y < (int)(0.8f * H); y++)
                    for (int x = (int)(0.2f * W); x < (int)(0.8f * W); x++) { maxOn = Math.Max(maxOn, on[y * W + x].r); maxOff = Math.Max(maxOff, off[y * W + x].r); }
                lift[s] = maxOn - maxOff;
                double expect = Math.Round(7.65 + 255.0 * Grain[s] * 1.0002) - Math.Round(7.65);
                Check("grain " + s, Math.Abs(lift[s] - expect) <= 1, "brightest grain cell +" + N(lift[s]) + " levels (R, before the gain; expect +" + N(expect) + " for amount " + N(Grain[s]) + ")");
            }
            Check("grain WalkingLit > WalkingDark", lift[S.WalkingLit] > lift[S.WalkingDark], "+" + N(lift[S.WalkingLit]) + " vs +" + N(lift[S.WalkingDark]) + " (0.020 vs 0.016)");
            Check("grain Menu ~2x WalkingDark", Math.Abs(lift[S.Menu] / lift[S.WalkingDark] - 2.06) < 0.35, N(lift[S.Menu] / lift[S.WalkingDark]) + " (expect 0.033 / 0.016 = 2.06 within 8-bit rounding)");
        }

        // ------------------------------------------------------------------ 6 bleed 2.5 vs 2.0

        // Centroid (px) of |bleed on - bleed off| to the right of the right edge of vertical bar 0 on the bars chart.
        static double TrailCentroid(S s)
        {
            var on = Shot("ChartBars", s, "evening", FtfLayers.Bleed, pp: false);
            var off = Shot("ChartBars", s, "evening", FtfLayers.None, pp: false);
            // right edge of the left-most bright vertical bar on the middle row of the lower half
            int y0 = (int)(0.30 * H), y1 = (int)(0.42 * H), row = (y0 + y1) / 2, edge = -1;
            for (int x = 1; x < W / 2; x++) if (L(off[row * W + x - 1]) > 60 && L(off[row * W + x]) < 20) { edge = x; break; }
            if (edge < 0) return double.NaN;
            double s1 = 0, s0 = 0;
            for (int y = y0; y < y1; y++)
                for (int d = 0; d < 60; d++)          // the next bar starts ~65 px further right
                {
                    int i = y * W + edge + d;
                    double v = Math.Abs(on[i].r - off[i].r) + Math.Abs(on[i].g - off[i].g) + Math.Abs(on[i].b - off[i].b);
                    s1 += v * d; s0 += v;
                }
            return s1 / Math.Max(s0, 1e-6);
        }

        static void BleedScale()
        {
            double walk = TrailCentroid(S.WalkingLit), menu = TrailCentroid(S.Menu);
            Check("bleed Menu 2.5 vs 2.0", Math.Abs(menu / walk - 1.25) < 0.06, "trail centroid " + N(menu) + " px vs " + N(walk) + " px, ratio " + N(menu / walk) + " (expect 2.5 / 2.0 = 1.25)");
        }

        // ------------------------------------------------------------------ 7 menu without PPv2

        static void Menu()
        {
            var pl = rig.cam.GetComponent<UnityEngine.Rendering.PostProcessing.PostProcessLayer>();
            foreach (S s in FtfLookPreset.BuiltInStates)
            {
                Shot("ChartMidGrey", s, "evening", FtfLayers.All);
                bool want = s != S.Menu;
                Check("PPv2 layer " + s, pl != null && pl.enabled == want, "PostProcessLayer.enabled = " + (pl != null && pl.enabled) + " (expect " + want + ")");
            }
            var a = Shot("LampEdge", S.Menu, "menu", FtfLayers.All);
            var b = Shot("LampEdge", S.Menu, "menu", FtfLayers.All, ao: false, bloom: false);
            Check("menu has no AO/bloom", AbsDiff(a, b) == 0, "mean |menu - menu with AO and bloom switched off| = " + N(AbsDiff(a, b)) + " (expect exactly 0)");
        }
    }
}
