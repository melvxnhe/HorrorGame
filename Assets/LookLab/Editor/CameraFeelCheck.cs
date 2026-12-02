// CameraFeelCheck.cs  -  standing, deterministic check of the camera feel (§8.1, §4.2, §10.4) on the REAL components.
// Batch: -executeMethod LookLab.EditorTools.CameraFeelCheck.Run   (FTF-CHECK lines, FTF-RESULT, exit 0 = all PASS)
//   or  Tools/unity/run_method.sh LookLab.EditorTools.CameraFeelCheck.Run
// No play mode, no Game view, no input: it builds an empty scene, instantiates the rig prefabs (building them first when missing)
// and drives FtfHeadBob / FtfFovKick / FtfViewpointRig / FtfRigSwitcher by calling their step functions with fixed dt, exactly what
// their Update/LateUpdate do with Time.deltaTime. It measures the bob from the camera TRANSFORM (not from internal state).
//  1 bob at 1.5 m/s: vertical 1.38 Hz / 3.6 cm, lateral 0.69 Hz / 5 cm, roll 0.69 Hz / 0.25 deg  (+-2 %)
//  2 night lateral 3 cm; sprint 2 m/s: 1.67 / 0.835 Hz; EveryFrame mode and 144 fps frames give the same frequencies
//  3 standing still: exact zero, and the bob eases out to exact zero
//  4 FOV kick 60 -> 65 in 0.75 s and back; zoom Lerp(fov, target, 5 dt) bed 40 / sofa 30 / desk 25, none on walking/menu
//  5 look cone clamp, 0.1333 deg/count, frame-rate independent
//  6 per-rig presets (lit / dark) and the menu without PPv2
//  7 rig switch timeline 1 s / 0.5 s / 1 s with the swap at 1.5 s, one active rig at a time, re-entrancy, 3 s intro fade
using System;
using System.Collections.Generic;
using System.Globalization;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class CameraFeelCheck
    {
        static int fails, checks;

        static void Check(string name, bool pass, object actual)
        {
            checks++; if (!pass) fails++;
            Debug.Log("FTF-CHECK " + name + ": " + (pass ? "PASS " : "FAIL ") + Convert.ToString(actual, CultureInfo.InvariantCulture));
        }
        static string F(double v) { return v.ToString("0.####", CultureInfo.InvariantCulture); }

        public static void Run()
        {
            int code = 1;
            try
            {
                fails = 0; checks = 0;
                RunAll();
                Debug.Log("FTF-RESULT " + (fails == 0 ? "PASS" : "FAIL") + " (" + checks + " checks, " + fails + " failed)");
                code = fails == 0 ? 0 : 1;
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK exception: " + e); }
            EditorApplication.Exit(code);
        }

        // ---------------------------------------------------------------- signal analysis (on transform samples)

        // upward zero crossings with linear interpolation -> mean frequency over the whole record
        static double Frequency(List<double> s, double dt)
        {
            var cross = new List<double>();
            for (int i = 1; i < s.Count; i++)
                if (s[i - 1] < 0 && s[i] >= 0) cross.Add((i - 1 + (0 - s[i - 1]) / (s[i] - s[i - 1])) * dt);
            if (cross.Count < 3) return 0;
            return (cross.Count - 1) / (cross[cross.Count - 1] - cross[0]);
        }
        static double Peak(List<double> s) { double m = 0; foreach (var v in s) m = Math.Max(m, Math.Abs(v)); return m; }

        class Rec { public List<double> x = new List<double>(), y = new List<double>(), roll = new List<double>(); }

        // advance `seconds` in frames of frameDt; record (after `skip` seconds) the offset of the transform from its rest pose
        static Rec Record(FtfHeadBob bob, float frameDt, float seconds, float skip)
        {
            var t = bob.target != null ? bob.target : bob.transform;
            bob.ResetBob();                                                    // back to the rest pose, zero phase and weight
            Vector3 p0 = t.localPosition; Quaternion r0 = t.localRotation;
            var rec = new Rec();
            int frames = Mathf.RoundToInt(seconds / frameDt), skipFrames = Mathf.RoundToInt(skip / frameDt);
            for (int i = 0; i < frames; i++)
            {
                bob.Advance(frameDt);
                if (i < skipFrames) continue;
                Vector3 d = Quaternion.Inverse(r0) * (t.localPosition - p0);
                float z = (Quaternion.Inverse(r0) * t.localRotation).eulerAngles.z; if (z > 180f) z -= 360f;
                rec.x.Add(d.x); rec.y.Add(d.y); rec.roll.Add(-z);
            }
            return rec;
        }

        static bool Within(double v, double target, double relTol) { return Math.Abs(v - target) <= Math.Abs(target) * relTol; }

        // ---------------------------------------------------------------- scene

        static GameObject Make(string name)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfRigBuilder.RigPath(name));
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            return go;
        }

        static void RunAll()
        {
            bool missing = false;
            foreach (var s in FtfRigBuilder.Specs) if (AssetDatabase.LoadAssetAtPath<GameObject>(FtfRigBuilder.RigPath(s.Name)) == null) missing = true;
            if (missing) FtfRigBuilder.Build();

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var walk = Make("Walking").GetComponent<FtfViewpointRig>();
            var sofa = Make("Sofa").GetComponent<FtfViewpointRig>();
            var desk = Make("Desk").GetComponent<FtfViewpointRig>();
            var bed = Make("Bed").GetComponent<FtfViewpointRig>();
            var menu = Make("Menu").GetComponent<FtfViewpointRig>();
            var all = new[] { walk, sofa, desk, bed, menu };
            foreach (var r in all) { r.Cam.enabled = true; r.Activate(); }
            Check("Scene.5 rigs instantiated", all.Length == 5 && Array.TrueForAll(all, r => r != null), all.Length);

            // ---- 1/2/3 head bob, measured from the transform
            var bob = walk.GetComponent<FtfHeadBob>();
            bob.CaptureRest();
            bob.night = false; bob.bobEnabled = true; bob.stepMode = FtfStepMode.FixedStep50Hz;
            bob.SetMoveState(1.5f, false);
            var rw = Record(bob, 0.02f, 12f, 2f);
            Check("Bob.walk 1.5 m/s vertical freq 1.38 Hz +-2%", Within(Frequency(rw.y, 0.02), 1.38, 0.02), F(Frequency(rw.y, 0.02)));
            Check("Bob.walk vertical peak 3.6 cm +-2%", Within(Peak(rw.y), 0.036, 0.02), F(Peak(rw.y) * 100) + " cm");
            Check("Bob.walk lateral freq 0.69 Hz +-2%", Within(Frequency(rw.x, 0.02), 0.69, 0.02), F(Frequency(rw.x, 0.02)));
            Check("Bob.walk lateral peak 5 cm +-2%", Within(Peak(rw.x), 0.05, 0.02), F(Peak(rw.x) * 100) + " cm");
            Check("Bob.walk roll freq 0.69 Hz +-2%", Within(Frequency(rw.roll, 0.02), 0.69, 0.02), F(Frequency(rw.roll, 0.02)));
            Check("Bob.walk roll peak 0.25 deg +-2%", Within(Peak(rw.roll), 0.25, 0.02), F(Peak(rw.roll)) + " deg");

            bob.night = true;
            var rn = Record(bob, 0.02f, 12f, 2f);
            Check("Bob.night lateral peak 3 cm +-2%", Within(Peak(rn.x), 0.03, 0.02), F(Peak(rn.x) * 100) + " cm");
            Check("Bob.night vertical unchanged 3.6 cm", Within(Peak(rn.y), 0.036, 0.02), F(Peak(rn.y) * 100) + " cm");
            bob.night = false;

            bob.SetMoveState(2f, true);
            var rs = Record(bob, 0.02f, 12f, 2f);
            Check("Bob.sprint 2 m/s vertical freq 1.67 Hz +-2%", Within(Frequency(rs.y, 0.02), 1.67, 0.02), F(Frequency(rs.y, 0.02)));
            Check("Bob.sprint lateral freq 0.83 Hz +-2% (0.835 exact)", Within(Frequency(rs.x, 0.02), 0.83, 0.02), F(Frequency(rs.x, 0.02)));

            bob.stepMode = FtfStepMode.EveryFrame; bob.SetMoveState(1.5f, false);
            var re = Record(bob, 1f / 60f, 12f, 2f);
            Check("Bob.EveryFrame 60 fps vertical 1.38 Hz / 3.6 cm", Within(Frequency(re.y, 1.0 / 60), 1.38, 0.02) && Within(Peak(re.y), 0.036, 0.02), F(Frequency(re.y, 1.0 / 60)) + " Hz " + F(Peak(re.y) * 100) + " cm");
            bob.stepMode = FtfStepMode.FixedStep50Hz;
            var r144 = Record(bob, 1f / 144f, 12f, 2f);
            Check("Bob.FixedStep50Hz at 144 fps frames vertical 1.38 Hz", Within(Frequency(r144.y, 1.0 / 144), 1.38, 0.02), F(Frequency(r144.y, 1.0 / 144)));

            // standing still: exact zero, no idle sway, no noise
            bob.SetMoveState(0f, false);
            var r0 = Record(bob, 0.02f, 5f, 0f);
            double maxStill = Math.Max(Peak(r0.x), Math.Max(Peak(r0.y), Peak(r0.roll)));
            Check("Bob.standing from rest: transform offset exactly 0", maxStill == 0.0, maxStill);
            // walk, then stop: eases back, ends at exactly zero and stays there
            bob.SetMoveState(1.5f, false); bob.ResetBob(); bob.SetMoveState(1.5f, false);
            for (int i = 0; i < 100; i++) bob.Advance(0.02f);
            bob.SetMoveState(0f, false);
            int zeroAt = -1; bool stayed = true; bool nonZeroBeforeEnd = false;
            for (int i = 0; i < 150; i++)
            {
                bob.Advance(0.02f);
                bool zero = bob.Sample.x == 0f && bob.Sample.y == 0f && bob.Sample.rollDeg == 0f;
                if (i == 0 && !zero) nonZeroBeforeEnd = true;
                if (zero && zeroAt < 0) zeroAt = i;
                if (zeroAt >= 0 && !zero) stayed = false;
            }
            Check("Bob.stop: eases (still non-zero right after stop)", nonZeroBeforeEnd, nonZeroBeforeEnd);
            Check("Bob.stop: reaches exact 0 within 0.3 s and stays 0", zeroAt >= 0 && zeroAt * 0.02 <= 0.3 && stayed, "zero after " + F((zeroAt + 1) * 0.02) + " s, stayed=" + stayed);
            var tr = bob.transform;
            Check("Bob.stop: transform back at rest pose exactly", tr.localPosition.x == 0f && tr.localPosition.y == 0f && tr.localPosition.z == 0f, tr.localPosition.ToString("F6"));
            bob.bobEnabled = false; bob.SetMoveState(1.5f, false); for (int i = 0; i < 60; i++) bob.Advance(0.02f);
            Check("Bob.bobEnabled=false (fly mode): no offset", bob.Sample.y == 0f && tr.localPosition.y == 0f, bob.Sample.y);
            bob.bobEnabled = true; bob.ResetBob();

            // ---- 4 FOV kick
            var kick = walk.GetComponent<FtfFovKick>();
            var wcam = walk.Cam;
            kick.stepMode = FtfStepMode.FixedStep50Hz; kick.ResetKick(); walk.Activate();
            Check("Kick.base FOV 60", Math.Abs(wcam.fieldOfView - 60f) < 1e-4f, wcam.fieldOfView);
            kick.SetSprinting(true);
            float fov037 = 0, fov038 = 0, fov010 = 0;
            for (int i = 1; i <= 38; i++)
            {
                kick.Advance(0.02f); walk.Tick(0.02f);
                if (i == 10) fov010 = wcam.fieldOfView; if (i == 37) fov037 = wcam.fieldOfView; if (i == 38) fov038 = wcam.fieldOfView;
            }
            Check("Kick.sprint: 0.74 s still below 65", fov037 < 65f && fov037 > 64.9f, fov037);
            Check("Kick.sprint: reaches 65 at 0.76 s (0.75 s ease)", Math.Abs(fov038 - 65f) < 1e-4f, fov038);
            Check("Kick.sprint: eased (0.2 s: below the linear 61.33)", fov010 > 60.5f && fov010 < 61.2f, fov010);
            kick.SetSprinting(false);
            float back037 = 0, back038 = 0;
            for (int i = 1; i <= 38; i++) { kick.Advance(0.02f); walk.Tick(0.02f); if (i == 37) back037 = wcam.fieldOfView; if (i == 38) back038 = wcam.fieldOfView; }
            Check("Kick.release: back to 60 in 0.75 s", back037 > 60f && Math.Abs(back038 - 60f) < 1e-4f, back037 + " -> " + back038);
            kick.stepMode = FtfStepMode.EveryFrame; kick.ResetKick(); kick.SetSprinting(true);
            for (int i = 0; i < 45; i++) { kick.Advance(1f / 60f); walk.Tick(1f / 60f); }
            Check("Kick.EveryFrame 60 fps: 65 after 0.75 s", Math.Abs(wcam.fieldOfView - 65f) < 1e-3f, wcam.fieldOfView);
            kick.stepMode = FtfStepMode.FixedStep50Hz; kick.ResetKick();
            walk.ZoomHeld = true; for (int i = 0; i < 120; i++) walk.Tick(1f / 60f);
            Check("Zoom.walking: disabled (FOV stays 60)", Math.Abs(wcam.fieldOfView - 60f) < 1e-4f, wcam.fieldOfView);
            walk.ZoomHeld = false;

            // ---- zoom: Lerp(fov, target, 5 dt)
            var zoomTargets = new[] { new KeyValuePair<FtfViewpointRig, float>(bed, 40f), new KeyValuePair<FtfViewpointRig, float>(sofa, 30f), new KeyValuePair<FtfViewpointRig, float>(desk, 25f) };
            var baseFov = new[] { 60f, 55.4f, 55.4f };
            for (int k = 0; k < 3; k++)
            {
                var rig = zoomTargets[k].Key; float target = zoomTargets[k].Value, b = baseFov[k];
                rig.Activate();
                Check("Rig." + rig.rigName + " base FOV " + b, Math.Abs(rig.Cam.fieldOfView - b) < 1e-4f, rig.Cam.fieldOfView);
                rig.ZoomHeld = true; rig.Tick(1f / 60f);
                float expect = Mathf.Lerp(b, target, 5f / 60f);
                Check("Rig." + rig.rigName + " zoom first frame = Mathf.Lerp(fov, " + target + ", 5*dt)", Math.Abs(rig.Cam.fieldOfView - expect) < 1e-4f, rig.Cam.fieldOfView + " vs " + expect);
                // iterate with the report's formula in parallel
                float ref1 = expect;
                for (int i = 0; i < 99; i++) { rig.Tick(1f / 60f); ref1 = Mathf.Lerp(ref1, target, 5f / 60f); }
                Check("Rig." + rig.rigName + " zoom follows the Lerp for 100 frames", Math.Abs(rig.Cam.fieldOfView - ref1) < 1e-3f, rig.Cam.fieldOfView + " vs " + ref1);
                for (int i = 0; i < 200; i++) rig.Tick(1f / 60f);
                Check("Rig." + rig.rigName + " zoom reaches " + target, Math.Abs(rig.Cam.fieldOfView - target) < 0.01f, rig.Cam.fieldOfView);
                rig.ZoomHeld = false; for (int i = 0; i < 300; i++) rig.Tick(1f / 60f);
                Check("Rig." + rig.rigName + " release returns to " + b, Math.Abs(rig.Cam.fieldOfView - b) < 0.01f, rig.Cam.fieldOfView);
            }
            menu.Activate(); menu.ZoomHeld = true; for (int i = 0; i < 120; i++) menu.Tick(1f / 60f);
            Check("Rig.Menu FOV 47.3, no zoom", Math.Abs(menu.Cam.fieldOfView - 47.3f) < 1e-3f, menu.Cam.fieldOfView);

            // ---- 5 look cone
            sofa.Activate();
            Quaternion rest = sofa.transform.localRotation;
            sofa.LookDelta(new Vector2(60f, 0f)); sofa.Tick(1f / 60f);
            Check("Look.60 counts = 8.0 deg yaw (0.1333 deg/count)", Math.Abs(sofa.Yaw - 8f) < 1e-3f, sofa.Yaw);
            sofa.Activate();
            for (int i = 0; i < 3; i++) { sofa.LookDelta(new Vector2(20f, 0f)); sofa.Tick(1f / 144f); }
            Check("Look.same counts over 3 frames = same angle (frame-rate independent)", Math.Abs(sofa.Yaw - 8f) < 1e-3f, sofa.Yaw);
            sofa.LookDelta(new Vector2(100000f, 100000f)); sofa.Tick(0.016f);
            Check("Look.cone clamps yaw to +55 and pitch (mouse up) to -35", Math.Abs(sofa.Yaw - 55f) < 1e-3f && Math.Abs(sofa.Pitch + 35f) < 1e-3f, sofa.Yaw + "/" + sofa.Pitch);
            sofa.LookDelta(new Vector2(-1000000f, -1000000f)); sofa.Tick(0.016f);
            Check("Look.cone clamps the other side (-55 / +35)", Math.Abs(sofa.Yaw + 55f) < 1e-3f && Math.Abs(sofa.Pitch - 35f) < 1e-3f, sofa.Yaw + "/" + sofa.Pitch);
            float ang = Quaternion.Angle(rest, sofa.transform.localRotation);
            Check("Look.applied rotation stays inside the cone", ang <= Mathf.Sqrt(55f * 55f + 35f * 35f) + 0.1f && ang > 30f, ang);
            sofa.Activate();
            Check("Look.Activate returns to the rest orientation", Quaternion.Angle(rest, sofa.transform.localRotation) < 1e-3f, Quaternion.Angle(rest, sofa.transform.localRotation));
            walk.LookDelta(new Vector2(500f, 500f)); walk.Tick(0.016f);
            Check("Look.walking rig has no cone look", walk.Yaw == 0f && walk.Pitch == 0f, walk.Yaw + "/" + walk.Pitch);

            // ---- 6 presets per rig
            foreach (var r in all)
            {
                r.SetDark(false); r.Activate();
                var look = r.LookCamera.look;
                var p = r.preset.settings;
                Check("Preset." + r.rigName + " lit applied (gain " + p.brightness + ", grain " + p.grain + ")", Math.Abs(look.brightness - p.brightness) < 1e-5f && Math.Abs(look.grain - p.grain) < 1e-5f, look.brightness + "/" + look.grain);
                if (r.darkPreset != null)
                {
                    r.SetDark(true);
                    var d = r.darkPreset.settings;
                    Check("Preset." + r.rigName + " dark applied (gain " + d.brightness + ")", Math.Abs(look.brightness - d.brightness) < 1e-5f, look.brightness);
                    r.SetDark(false);
                }
            }
            walk.SetDark(true);
            Check("Walking dark: bob lateral 3 cm", Math.Abs(bob.LateralAmplitudeNow - 0.03f) < 1e-6f, bob.LateralAmplitudeNow);
            walk.SetDark(false);
            Check("Walking evening: bob lateral 5 cm", Math.Abs(bob.LateralAmplitudeNow - 0.05f) < 1e-6f, bob.LateralAmplitudeNow);
            menu.Activate();
            Check("Menu rig: PPv2 layer not wanted (§4.2)", !menu.LookCamera.PostProcessingWanted, menu.LookCamera.PostProcessingWanted);

            // ---- 7 rig switcher
            var swGo = new GameObject("RigSwitcher");
            var sw = swGo.AddComponent<FtfRigSwitcher>();
            sw.rigs.AddRange(all); sw.startIndex = 0;
            sw.Initialize();
            Check("Switcher.start: only the first rig is active", CountActive(all) == 1 && walk.gameObject.activeSelf && sw.Active == walk, CountActive(all));
            const float dt = 0.01f;
            bool ok = sw.SwitchTo(sofa);
            Check("Switcher.SwitchTo starts", ok && sw.IsSwitching, ok);
            Check("Switcher.re-entrant SwitchTo ignored while switching", !sw.SwitchTo(desk) && !sw.SwitchTo(sofa), "ignored");
            double t = 0, swapT = -1, a05 = -1, a10 = -1, a125 = -1, a20 = -1; bool oneActive = true; double endT = -1;
            for (int i = 1; i <= 400; i++)
            {
                sw.Tick(dt); t = i * dt;
                if (CountActive(all) != 1) oneActive = false;
                if (swapT < 0 && sw.Active == sofa) swapT = t;
                if (i == 50) a05 = sw.FadeAlpha; if (i == 100) a10 = sw.FadeAlpha; if (i == 125) a125 = sw.FadeAlpha; if (i == 200) a20 = sw.FadeAlpha;
                if (endT < 0 && !sw.IsSwitching) endT = t;
            }
            Check("Switcher.alpha at 0.5 s = 0.5 (linear fade out)", Math.Abs(a05 - 0.5) < 0.02, F(a05));
            Check("Switcher.alpha at 1.0 s = 1 (black)", Math.Abs(a10 - 1.0) < 0.02, F(a10));
            Check("Switcher.alpha at 1.25 s = 1 (hold)", Math.Abs(a125 - 1.0) < 1e-6, F(a125));
            Check("Switcher.swap at 1.5 s (end of hold)", swapT >= 1.49 && swapT <= 1.52, F(swapT));
            Check("Switcher.alpha at 2.0 s = 0.5 (linear fade in)", Math.Abs(a20 - 0.5) < 0.02, F(a20));
            Check("Switcher.sequence ends at 2.5 s, alpha 0", endT >= 2.49 && endT <= 2.52 && sw.FadeAlpha == 0f, F(endT));
            Check("Switcher.exactly one rig active during the whole switch", oneActive && sw.Active == sofa && sofa.gameObject.activeSelf && !walk.gameObject.activeSelf, oneActive);
            Check("Switcher.new rig applied its FOV/preset on activation", Math.Abs(sofa.Cam.fieldOfView - 55.4f) < 1e-3f, sofa.Cam.fieldOfView);
            Check("Switcher.same-rig SwitchTo ignored", !sw.SwitchTo(sofa), "ignored");
            sw.SwitchImmediate(bed);
            Check("Switcher.SwitchImmediate: bed active at once, no fade", sw.Active == bed && CountActive(all) == 1 && !sw.IsSwitching && sw.FadeAlpha == 0f, sw.Active.rigName);
            bool intro = sw.FadeInFromBlack();
            double i0 = sw.FadeAlpha, i15 = -1, introEnd = -1;
            bool switchIgnoredDuringIntro = !sw.SwitchTo(walk);
            for (int i = 1; i <= 400; i++)
            {
                sw.Tick(dt); t = i * dt;
                if (i == 150) i15 = sw.FadeAlpha;
                if (introEnd < 0 && !sw.IsSwitching) introEnd = t;
            }
            Check("Switcher.FadeInFromBlack starts black", intro && Math.Abs(i0 - 1.0) < 1e-6, F(i0));
            Check("Switcher.intro alpha at 1.5 s = 0.5, ends at 3.0 s", Math.Abs(i15 - 0.5) < 0.02 && introEnd >= 2.99 && introEnd <= 3.02, F(i15) + " end " + F(introEnd));
            Check("Switcher.intro: SwitchTo ignored while fading in; rig unchanged", switchIgnoredDuringIntro && sw.Active == bed, switchIgnoredDuringIntro);

            // cleanup (scene is not saved)
            foreach (var r in all) UnityEngine.Object.DestroyImmediate(r.gameObject);
            UnityEngine.Object.DestroyImmediate(swGo);
        }

        static int CountActive(FtfViewpointRig[] rigs) { int n = 0; foreach (var r in rigs) if (r.gameObject.activeSelf) n++; return n; }
    }
}
