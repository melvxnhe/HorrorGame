// FtfTypewriterText.cs  -  types a TextMesh Pro text one character at a time through maxVisibleCharacters (§8.2: title cards
// 0.05 s/char, time captions 0.2 s/char). The timing itself is FtfUiMath.TypewriterVisibleCount (unit-tested outside Unity).
// Time is UNSCALED by default so a card still types while the game is paused.
using System;
using TMPro;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfTypewriterText : MonoBehaviour
{
    public TMP_Text text;
    [Tooltip("Seconds per character (§8.2: 0.05 title cards, 0.2 time captions).")]
    public float secondsPerChar = FtfUiStyle.TitleSecondsPerChar;
    public bool useUnscaledTime = true;
    [Tooltip("Largest delta time one frame may add (a load hitch must not skip the typing).")]
    public float maxFrameDelta = 0.25f;

    float elapsed;
    int total;
    bool playing;

    public bool IsPlaying { get { return playing; } }
    public int VisibleCharacters { get { return text != null ? text.maxVisibleCharacters : 0; } }
    /// <summary>Raised once when the last character has appeared (also after Skip()).</summary>
    public event Action Completed;

    void Reset() { text = GetComponent<TMP_Text>(); }

    /// <summary>Replaces the text and starts typing from the first character.</summary>
    public void Play(string content)
    {
        if (text == null) text = GetComponent<TMP_Text>();
        if (text == null) return;
        text.text = content ?? string.Empty;
        text.maxVisibleCharacters = 0;
        text.ForceMeshUpdate();
        total = text.textInfo.characterCount;
        elapsed = 0f;
        playing = true;
        Apply();
    }

    /// <summary>Shows the whole text now and fires Completed.</summary>
    public void Skip()
    {
        if (!playing) return;
        elapsed = FtfUiMath.TypewriterDuration(total, secondsPerChar) + 1f;
        Apply();
    }

    /// <summary>Stops typing and clears the text (no event).</summary>
    public void Clear()
    {
        playing = false;
        if (text == null) return;
        text.text = string.Empty;
        text.maxVisibleCharacters = 0;
    }

    void Update()
    {
        if (!playing) return;
        float dt = useUnscaledTime ? Time.unscaledDeltaTime : Time.deltaTime;
        elapsed += Mathf.Min(dt, maxFrameDelta);
        Apply();
    }

    void Apply()
    {
        int n = FtfUiMath.TypewriterVisibleCount(elapsed, secondsPerChar, total);
        text.maxVisibleCharacters = n;
        if (n >= total)
        {
            playing = false;
            text.maxVisibleCharacters = 99999;      // everything, incl. characters a later text edit would add
            var h = Completed;
            if (h != null) h();
        }
    }
}
