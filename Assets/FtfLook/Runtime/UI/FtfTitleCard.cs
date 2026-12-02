// FtfTitleCard.cs  -  full black screen with typed white mono text (§8.2 "Title and date cards", "Time captions"; §10.6 step 4).
// Play(lines) types the lines at 0.05 s/char (size 69.5); PlayTimeCaption(text) types a small caption at 0.2 s/char (size 23.4).
// The look (font, size, colour) is on the prefab; the original game's texts are NOT used (rule 5): callers pass their own lines.
using System;
using TMPro;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfTitleCard : MonoBehaviour
{
    [Tooltip("Child holding the black image and the texts; hidden when no card is showing.")]
    public GameObject content;
    public FtfTypewriterText title;
    public FtfTypewriterText caption;

    public bool IsShowing { get { return content != null && content.activeSelf; } }
    /// <summary>Raised when the typed text of the current card is complete.</summary>
    public event Action Completed;

    void Awake() { Hide(); }

    /// <summary>Black screen + title lines typed at title.secondsPerChar (0.05).</summary>
    public void Play(string[] lines)
    {
        Begin(title, caption);
        title.Play(lines == null ? string.Empty : string.Join("\n", lines));
    }

    /// <summary>Black screen + one small caption typed at caption.secondsPerChar (0.2).</summary>
    public void PlayTimeCaption(string line)
    {
        Begin(caption, title);
        caption.Play(line ?? string.Empty);
    }

    /// <summary>Shows the whole current text now.</summary>
    public void Skip() { if (title != null) title.Skip(); if (caption != null) caption.Skip(); }

    public void Hide()
    {
        if (title != null) { title.Completed -= OnDone; title.Clear(); }
        if (caption != null) { caption.Completed -= OnDone; caption.Clear(); }
        if (content != null) content.SetActive(false);
    }

    void Begin(FtfTypewriterText active, FtfTypewriterText other)
    {
        if (content != null) content.SetActive(true);
        if (other != null) { other.Completed -= OnDone; other.Clear(); }
        active.Completed -= OnDone;
        active.Completed += OnDone;
    }

    void OnDone() { var h = Completed; if (h != null) h(); }
}
