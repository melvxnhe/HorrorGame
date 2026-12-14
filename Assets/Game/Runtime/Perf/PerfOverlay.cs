// PerfOverlay.cs  -  a small performance read-out (Living Iwatsuki M0). F3 shows / hides it in the Editor, development builds and
// GAME_DEV builds; the command-line flag -perfOverlay shows it in any build. Drawn with IMGUI in the top-right corner: crisp, outside
// the FtfLook picture (an overlay, like the dev console; not game UI). Numbers are averaged over 0.5 s; "worst" is the slowest
// frame of the last 2 s. Created at runtime by PerfBoot; never part of a scene.
using UnityEngine;
using UnityEngine.InputSystem;

namespace Game
{
    public sealed class PerfOverlay : MonoBehaviour
    {
        public bool visible;
        PerfProbe probe;
        const int Ring = 240;
        readonly float[] frameMs = new float[Ring];
        int head, count;
        float accT, accFrame, accMain, accRender, accTl;
        int accN;
        long lastGc, lastDraws, lastBatches, lastSetPass, lastTris;
        float showFps, showFrame, showMain, showRender, showTl, showWorst;
        readonly float[] showSlot = new float[Iwatsuki.IwPerf.SlotCount];
        GUIStyle style;
        Texture2D bg;
        string text = "";
        readonly System.Text.StringBuilder sb = new System.Text.StringBuilder(512);

        void OnEnable() { if (probe == null) probe = new PerfProbe(); }
        void OnDisable() { if (probe != null) { probe.Dispose(); probe = null; } }

        void Update()
        {
#if GAME_DEV || DEVELOPMENT_BUILD || UNITY_EDITOR
            var kb = Keyboard.current;
            if (kb != null && kb.f3Key.wasPressedThisFrame) visible = !visible;
#endif
            if (!visible || probe == null) return;
            var s = probe.Read();
            frameMs[head] = s.frameMs; head = (head + 1) % Ring; if (count < Ring) count++;
            accT += Time.unscaledDeltaTime; accFrame += s.frameMs; accMain += Mathf.Max(0f, s.mainMs); accRender += Mathf.Max(0f, s.renderMs);
            accTl += s.townLifeMs; accN++;
            showSlot[0] = Mathf.Max(showSlot[0] * 0.9f, s.trafficMs); showSlot[1] = Mathf.Max(showSlot[1] * 0.9f, s.trainsMs);
            showSlot[2] = Mathf.Max(showSlot[2] * 0.9f, s.beatsMs); showSlot[3] = Mathf.Max(showSlot[3] * 0.9f, s.phoneMs);
            lastGc = s.gcBytes; lastDraws = s.drawCalls; lastBatches = s.batches; lastSetPass = s.setPass; lastTris = s.triangles;
            if (accT >= 0.5f && accN > 0)
            {
                showFrame = accFrame / accN; showFps = showFrame > 0f ? 1000f / showFrame : 0f;
                showMain = accMain / accN; showRender = accRender / accN; showTl = accTl / accN;
                float worst = 0f; int n = Mathf.Min(count, 120);
                for (int i = 1; i <= n; i++) worst = Mathf.Max(worst, frameMs[(head - i + Ring) % Ring]);
                showWorst = worst;
                accT = accFrame = accMain = accRender = accTl = 0f; accN = 0;
                Compose();
            }
        }

        static string N(long v) { return v < 0 ? "n/a" : v.ToString(); }

        void Compose()
        {
            sb.Length = 0;
            sb.Append(showFps.ToString("0")).Append(" fps   ").Append(showFrame.ToString("0.0")).Append(" ms   worst ")
              .Append(showWorst.ToString("0.0")).Append('\n');
            sb.Append("main ").Append(showMain > 0f ? showMain.ToString("0.0") : "n/a").Append("   render ")
              .Append(showRender > 0f ? showRender.ToString("0.0") : "n/a").Append(" ms\n");
            sb.Append("draws ").Append(N(lastDraws)).Append("  batches ").Append(N(lastBatches)).Append("  setpass ").Append(N(lastSetPass))
              .Append("  tris ").Append(lastTris < 0 ? "n/a" : (lastTris / 1000).ToString() + "k").Append('\n');
            sb.Append("GC ").Append(lastGc < 0 ? "n/a" : lastGc.ToString()).Append(" B/frame\n");
            sb.Append("town life ").Append(showTl.ToString("0.00")).Append(" / ").Append(Iwatsuki.IwPerf.TotalBudgetMs.ToString("0.0")).Append(" ms");
            for (int i = 0; i < Iwatsuki.IwPerf.SlotCount; i++)
                sb.Append("\n  ").Append(Iwatsuki.IwPerf.Names[i].Substring(3)).Append(' ').Append(showSlot[i].ToString("0.00"))
                  .Append(" / ").Append(Iwatsuki.IwPerf.BudgetMs[i].ToString("0.00"));
            text = sb.ToString();
            content.text = text;
            sized = false;
        }

        // review M5: one GUIContent, sized once per new text (it was a new GUIContent per OnGUI call). IMGUI itself still allocates a
        // little while the overlay is shown; the perf walk measures with it hidden.
        readonly GUIContent content = new GUIContent("measuring...");
        Vector2 size; bool sized;

        void OnGUI()
        {
            if (!visible) return;
            if (style == null)
            {
                style = new GUIStyle(GUI.skin.label) { fontSize = Mathf.Max(13, Screen.height / 70), richText = false, wordWrap = false };
                style.normal.textColor = new Color(0.9f, 0.95f, 0.8f);
                bg = new Texture2D(1, 1); bg.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.6f)); bg.Apply();
            }
            if (!sized) { size = style.CalcSize(content); sized = true; }
            var r = new Rect(Screen.width - size.x - 18f, 10f, size.x + 12f, size.y + 8f);
            GUI.DrawTexture(r, bg);
            GUI.Label(new Rect(r.x + 6f, r.y + 4f, size.x, size.y), content, style);
        }
    }
}
