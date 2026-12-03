// FtfNotificationBanner.cs  -  banner that slides in over 1 s, holds 5 s and slides out over 1 s (§8.2 "Notification").
// Slides from the top-right: the banner moves along `hiddenOffset` (canvas units) between "off screen" and its resting position.
// The banner's own look (white rounded panel at alpha 0.77, blurred shadow, 14 x 14 point-filtered icon) is on the prefab.
using TMPro;
using UnityEngine;

[DisallowMultipleComponent]
public class FtfNotificationBanner : MonoBehaviour
{
    public RectTransform banner;
    public TMP_Text titleText, bodyText;
    [Tooltip("Resting position; captured from the RectTransform in Awake when left at zero and 'captureRest' is on.")]
    public Vector2 restPosition;
    public bool captureRest = true;
    [Tooltip("Where the banner sits when hidden, relative to the resting position (canvas units): right and a little up.")]
    public Vector2 hiddenOffset = new Vector2(420f, 40f);
    public float slideIn = FtfUiStyle.NotificationSlideIn, hold = FtfUiStyle.NotificationHold, slideOut = FtfUiStyle.NotificationSlideOut;
    public bool useUnscaledTime = true;

    float t = -1f;
    bool inited;

    public bool IsShowing { get { return t >= 0f; } }
    public float ShownAmount { get; private set; }

    void Awake() { Init(); SetShown(0f); }

    void Init()
    {
        if (inited) return;
        inited = true;
        if (banner == null) banner = (RectTransform)transform;
        if (captureRest) restPosition = banner.anchoredPosition;
    }

    /// <summary>Starts the 1 / 5 / 1 s sequence with the given texts (a running one restarts).</summary>
    public void Show(string title, string body)
    {
        Init();
        if (titleText != null) titleText.text = title ?? string.Empty;
        if (bodyText != null) bodyText.text = body ?? string.Empty;
        t = 0f;
        SetActive(true);
        SetShown(FtfUiMath.NotificationShown(0f, slideIn, hold, slideOut));
    }

    /// <summary>Cancels at once (off screen).</summary>
    public void Hide() { t = -1f; Init(); SetShown(0f); }

    void Update()
    {
        if (t < 0f) return;
        t += useUnscaledTime ? Time.unscaledDeltaTime : Time.deltaTime;
        if (FtfUiMath.NotificationPhaseAt(t, slideIn, hold, slideOut) == FtfUiMath.NotificationPhase.Done) { Hide(); return; }
        SetShown(FtfUiMath.NotificationShown(t, slideIn, hold, slideOut));
    }

    void SetShown(float amount)
    {
        ShownAmount = amount;
        banner.anchoredPosition = restPosition + hiddenOffset * (1f - amount);
        SetActive(amount > 0f || t >= 0f);
    }

    // Never deactivate our own GameObject (it would stop Update).
    void SetActive(bool on) { if (banner.gameObject != gameObject) banner.gameObject.SetActive(on); }
}
