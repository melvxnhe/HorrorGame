// Standing shader/render check (batch: LookLab.EditorTools.FtfShaderCheck.Run). Compiles every pass of the FtfLook shaders for D3D11, GLCore and
// Vulkan through Unity's own shader compiler, then renders a test scene through FtfRecipeLook and checks pixels.
using System; using System.IO; using System.Reflection; using System.Linq;
using UnityEditor; using UnityEditor.Rendering; using UnityEngine; using UnityEngine.Rendering;

namespace LookLab.EditorTools
{
public static class FtfShaderCheck
{
    static int fails;
    static void Log(string s) { Debug.Log("FTF-CHECK " + s); }
    static void Fail(string s) { fails++; Debug.Log("FTF-CHECK FAIL " + s); }

    public static void Run()
    {
        fails = 0;
        UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene, UnityEditor.SceneManagement.NewSceneMode.Single);
        try { if (Environment.GetCommandLineArgs().Contains("-ftfSkipCompile")) Log("compile skipped"); else Compile(); Render(); } catch (Exception e) { Fail(e.ToString()); }
        Log("DONE fails=" + fails);
        Log("RESULT " + (fails == 0 ? "PASS" : "FAIL"));
        EditorApplication.Exit(fails == 0 ? 0 : 1);
    }

    static void Compile()
    {
        var targets = new[] {
            (ShaderCompilerPlatform.D3D, BuildTarget.StandaloneWindows64),          // Direct3D 11 (§2, D9)
            (ShaderCompilerPlatform.OpenGLCore, BuildTarget.StandaloneLinux64),
            (ShaderCompilerPlatform.Vulkan, BuildTarget.StandaloneLinux64) };
        foreach (var name in new[] { "Hidden/FtfRecipe/Look", "Hidden/FtfRecipe/Extras" })
        {
            var sh = Shader.Find(name);
            if (!sh) { Fail("missing shader " + name); continue; }
            foreach (var m in ShaderUtil.GetShaderMessages(sh)) Fail($"{name} import message {m.severity}: {m.message} ({m.file}:{m.line})");
            Log($"{name} supported={sh.isSupported} passes={sh.passCount}");
            var data = ShaderUtil.GetShaderData(sh);
            var ss = data.GetSerializedSubshader(0);
            for (int p = 0; p < ss.PassCount; p++)
                foreach (var (plat, bt) in targets)
                    foreach (var st in new[] { ShaderType.Vertex, ShaderType.Fragment })
                    {
                        var info = ss.GetPass(p).CompileVariant(st, new string[0], plat, bt);
                        string msgs = string.Join(" | ", info.Messages.Select(m => $"{m.severity}: {m.message} line {m.line}"));
                        if (!info.Success) Fail($"{name} pass {p} {st} {plat}/{bt}: {msgs}");
                        else Log($"ok {name} pass {p} {st} {plat}/{bt} bytes={info.ShaderData.Length}" + (msgs.Length > 0 ? " msgs: " + msgs : ""));
                    }
        }
    }

    // ------------------------------------------------------------------ render test
    const int W = 640, H = 360;
    static Camera cam; static FtfRecipeLook look; static RenderTexture target;

    static void Render()
    {
        Log("graphics device: " + SystemInfo.graphicsDeviceType + " uvTop=" + SystemInfo.graphicsUVStartsAtTop);
        if (SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null) { Log("no graphics device: render test skipped"); return; }
        var go = new GameObject("FtfTestCam");
        cam = go.AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black;
        cam.allowHDR = true; cam.allowMSAA = false; cam.orthographic = true; cam.orthographicSize = 1f;
        cam.transform.position = new Vector3(0, 0, -5); cam.nearClipPlane = 0.1f; cam.farClipPlane = 20f;
        look = go.AddComponent<FtfRecipeLook>();
        var t = typeof(FtfRecipeLook);
        t.GetField("shader", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(look, Shader.Find("Hidden/FtfRecipe/Look"));
        t.GetField("extrasShader", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(look, Shader.Find("Hidden/FtfRecipe/Extras"));
        look.SetFixedClock(1000, 12.5f);
        // white vertical bar (x in [-0.1, 0.1] world -> about pixels 302..338), in the upper 3/4 only
        var bar = GameObject.CreatePrimitive(PrimitiveType.Quad);
        bar.transform.position = new Vector3(0, 0.25f, 0); bar.transform.localScale = new Vector3(0.2f, 1.5f, 1);
        var m = new Material(Shader.Find("Unlit/Color")); m.color = Color.white; bar.GetComponent<Renderer>().sharedMaterial = m;
        target = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);

        look.ApplyState(FtfRecipeLook.CameraState.WalkingLit);
        var full = Shot("walkinglit");
        int row = H / 2;
        // bar edges in the source: find them in a bleed-off shot
        look.debugLayers = FtfLayers.All & ~FtfLayers.Bleed & ~FtfLayers.Grain & ~FtfLayers.Jitter & ~FtfLayers.Tears;
        var clean = Shot("walkinglit_nobleed_nograin");
        int l = -1, r = -1;
        for (int x = 0; x < W; x++) if (clean[row * W + x].r > 0.5f) { if (l < 0) l = x; r = x; }
        Log($"bar spans x={l}..{r} on row {row}; value inside {clean[row * W + (l + r) / 2]}");
        if (l < 0) { Fail("bar not found"); return; }
        // identity checks: outside the bar must be exactly 0 with bleed/grain off
        if (clean[row * W + 10].maxColorComponent != 0f || clean[row * W + r + 5].maxColorComponent != 0f) Fail("bleed/grain off is not exact black outside the bar");
        // bleed direction: energy right of the bar vs left of it
        float right = 0, left = 0;
        for (int d = 2; d < 40; d++) { right += Sum(full[row * W + r + d]); left += Sum(full[row * W + l - d]); }
        Log($"bleed energy right={right:F3} left={left:F3}");
        if (!(right > 5 * left + 0.05f)) Fail("bleed is not to the right");
        // orientation: bar must be in the upper part of the picture (ReadPixels row 0 = bottom)
        float top = Sum(clean[(H * 7 / 8) * W + (l + r) / 2]), bottom = Sum(clean[(H / 16) * W + (l + r) / 2]);
        Log($"orientation: top={top:F2} bottom={bottom:F2}");
        if (!(top > 1 && bottom == 0)) Fail("picture upside down");
        // grain: black area with grain only, values brighten-only, cell size = H/240 = 1.5 px rows
        look.debugLayers = FtfLayers.Grain | FtfLayers.Gain;
        var g = Shot("grain_only");
        float gmax = 0, gmin = 1; for (int i = 0; i < W * 40; i++) { gmax = Mathf.Max(gmax, g[i].r); gmin = Mathf.Min(gmin, g[i].r); }
        Log($"grain only (x1.3) in black band: min={gmin * 255:F1} max={gmax * 255:F1} /255");
        if (gmin < 0 || gmax <= 0) Fail("grain not brighten-only / absent");
        look.debugLayers = FtfLayers.All;

        foreach (FtfRecipeLook.CameraState s in FtfLookPreset.BuiltInStates)
        {
            look.ApplyState(s);
            var px = Shot("state_" + s);
            Log($"state {s}: mean luma {MeanLuma(px) * 255:F2}/255");
        }
        look.ApplyState(FtfRecipeLook.CameraState.Menu);
        look.debugLayers = FtfLayers.All & ~(FtfLayers.TapeNoise | FtfLayers.LineNoise | FtfLayers.SignalNoise | FtfLayers.FloatingLines);
        var menuQuiet = Shot("menu_nonoise");
        look.debugLayers = FtfLayers.All;
        var menuNoise = Shot("menu_noise");
        Log($"menu mean luma: noise off {MeanLuma(menuQuiet) * 255:F2}, noise on {MeanLuma(menuNoise) * 255:F2} /255");
        // death stack (perspective camera so depth exists)
        cam.orthographic = false; cam.fieldOfView = 60;
        look.ApplyState(FtfRecipeLook.CameraState.WalkingDark);
        // depth texture is rendered with the ShadowCaster pass: give the bar a Standard (emissive) material for this shot
        var std = new Material(Shader.Find("Standard")); std.color = Color.black; std.EnableKeyword("_EMISSION"); std.SetColor("_EmissionColor", Color.white);
        GameObject.Find("Quad").GetComponent<Renderer>().sharedMaterial = std;
        cam.gameObject.AddComponent<DepthProbe>();
        var cube = GameObject.CreatePrimitive(PrimitiveType.Cube); cube.transform.position = new Vector3(-1.5f, -0.5f, 0); Log("cube shader " + cube.GetComponent<Renderer>().sharedMaterial.shader.name);
        look.DeathActive = true;
        foreach (var dd in new[]{false,true}) { look.death.ghost = dd; look.death.anomaly = dd; look.death.lowResVhs = false; look.death.focus=false; look.death.filmGrain=false; var px2 = Shot("death_parts_depth" + dd);
            float red = 0; for (int y = H/2-20; y < H/2+20; y++) for (int x = 200; x < 240; x++) red += px2[y*W+x].r - px2[y*W+x].b; Log($"cube px {px2[(H/2 - 40)*W + W/2 - 150]} centre px {px2[(H/2)*W+W/2]} corner {px2[10*W+10]}"); Log($"death ghost/anomaly={dd}: red excess right of cube {red:F2}"); }
        look.death = new FtfDeathSettings();
        Log("depthTextureMode with death: " + cam.depthTextureMode);
        var death = Shot("death");
        Log($"death mean luma {MeanLuma(death) * 255:F2}/255");
        look.DeathActive = false;
        Log("depthTextureMode after death: " + cam.depthTextureMode);
        for (int k = 0; k < 4; k++) { look.StepFixedClock(); Shot("walkingdark_step" + k); }
    }

    static float Sum(Color c) { return c.r + c.g + c.b; }
    static float MeanLuma(Color[] px) { double s = 0; foreach (var c in px) s += 0.299 * c.r + 0.587 * c.g + 0.114 * c.b; return (float)(s / px.Length); }

    static Color[] Shot(string name)
    {
        cam.targetTexture = target; cam.Render();
        var prev = RenderTexture.active; RenderTexture.active = target;
        var tex = new Texture2D(W, H, TextureFormat.RGBA32, false, true);
        tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
        RenderTexture.active = prev; cam.targetTexture = null;
        Directory.CreateDirectory("Logs/FtfCheckOut");
        File.WriteAllBytes("Logs/FtfCheckOut/" + name + ".png", tex.EncodeToPNG());
        var px = tex.GetPixels(); UnityEngine.Object.DestroyImmediate(tex); return px;
    }
}
}
