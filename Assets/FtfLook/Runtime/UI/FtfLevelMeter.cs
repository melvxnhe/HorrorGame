// FtfLevelMeter.cs  -  the microphone level meter of the audio spec (recreation_spec S§8.5) [ours]: a slim VERTICAL bar at the right edge of the screen
// (visual report fig 12: "vertical mic-level meter" in Ep 2), Screen Space - Overlay, so it is crisp like every HUD element (§10.6 overlay rule, §10.12 check 3:
// overlay graphics carry no colour trail). 8 x 140 px at 1080p, fill white at alpha 0.77 (the notification panel alpha, FtfUiStyle.NotificationAlpha), track
// black at alpha 0.35, a 2 px tick at 0.714 (the -10 dBFS trigger level of the meter law). HIDDEN by default (Ep 1 computes its meter but never shows it).
// The component knows nothing about audio: the host feeds SetLevel(0..1) (in the Look Lab a persistent UnityEvent call from FtfMicInput.onMeter, so FtfLook.UI
// never references FtfAudio). The canvas is disabled while hidden: nothing is drawn and the picture is unchanged.
using UnityEngine;

[DisallowMultipleComponent]
public class FtfLevelMeter : MonoBehaviour
{
    [Tooltip("Overlay canvas of the meter: enabled only while the meter is visible.")]
    public Canvas canvas;
    [Tooltip("The fill: anchored to the bottom of the track, its top anchor follows the level.")]
    public RectTransform fill;
    [SerializeField] bool m_Visible = false;
    [SerializeField, Range(0f, 1f)] float m_Level = 0f;

    public bool Visible { get { return m_Visible; } }
    public float Level { get { return m_Level; } }

    /// <summary>Shows or hides the meter (hidden by default).</summary>
    public void SetVisible(bool on) { m_Visible = on; Apply(); }
    public void Toggle() { SetVisible(!m_Visible); }

    /// <summary>Meter value 0..1 (clamped). Target of FtfMicInput.onMeter.</summary>
    public void SetLevel(float level01)
    {
        float v = float.IsNaN(level01) ? 0f : Mathf.Clamp01(level01);
        if (v == m_Level) return;
        m_Level = v;
        ApplyLevel();
    }

    void Awake() { Apply(); }
    void OnValidate() { Apply(); }

    void Apply()
    {
        if (canvas != null) canvas.enabled = m_Visible;
        ApplyLevel();
    }

    void ApplyLevel()
    {
        if (fill == null) return;
        var a = fill.anchorMax;
        if (a.y != m_Level) { a.y = m_Level; fill.anchorMax = a; }
    }
}
