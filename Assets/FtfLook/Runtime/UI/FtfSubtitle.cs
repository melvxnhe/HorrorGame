// FtfSubtitle.cs  -  narration subtitle: shown and hidden INSTANTLY (no fade, no typewriter), default 3 s (§8.2, §10.6 step 3).
// The look (serif font, #F4E352, no outline/shadow/box) lives on the TMP text of the prefab; this component only times it.
using TMPro;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfSubtitle : MonoBehaviour
{
    public TMP_Text text;
    public float defaultSeconds = FtfUiStyle.SubtitleDefaultSeconds;
    public bool useUnscaledTime = true;
    [Tooltip("Placeholder line used by the style sample (our own wording).")]
    public string sampleLine = "This is a placeholder subtitle line.";

    float elapsed, seconds;
    bool shown;

    public bool IsShown { get { return shown; } }

    void Reset() { text = GetComponent<TMP_Text>(); }
    void Awake() { if (text == null) text = GetComponent<TMP_Text>(); if (!shown) Hide(); }

    /// <summary>Shows `line` at once for `duration` seconds (default 3 s); a negative or zero duration uses defaultSeconds.</summary>
    public void Show(string line, float duration = -1f)
    {
        if (text == null) text = GetComponent<TMP_Text>();
        if (text == null) return;
        seconds = duration > 0f ? duration : defaultSeconds;
        elapsed = 0f;
        shown = true;
        text.text = line ?? string.Empty;
        text.maxVisibleCharacters = 99999;
        text.enabled = true;
    }

    public void ShowSample() { Show(sampleLine); }

    /// <summary>Hides at once.</summary>
    public void Hide()
    {
        shown = false;
        if (text != null) { text.enabled = false; text.text = string.Empty; }
    }

    void Update()
    {
        if (!shown) return;
        elapsed += useUnscaledTime ? Time.unscaledDeltaTime : Time.deltaTime;
        if (!FtfUiMath.SubtitleVisible(elapsed, seconds)) Hide();
    }
}
