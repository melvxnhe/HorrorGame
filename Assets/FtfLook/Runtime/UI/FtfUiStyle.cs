// FtfUiStyle.cs  -  the measured UI style constants in one place (report §8.2 "UI and HUD", §10.6). Pure data, no logic.
// Sizes are in CANVAS UNITS of the 800 x 600 reference canvas matched to width (scale 2.4 at 1920 px wide), i.e. the same
// units the original's TextMesh Pro sizes use. "px at 1920" values are given as their canvas-unit equivalent.
using UnityEngine;

public static class FtfUiStyle
{
    // ---- canvas set-ups (§8.2 "Canvas setup", §10.6 step 1) ------------------------------------------------------------
    public static readonly Vector2 HudReference = new Vector2(800f, 600f);       // subtitles, crosshair, intro / title cards, menu
    public const float HudMatch = 0f;                                             // Match = 0 (width)
    public static readonly Vector2 PhoneReference = new Vector2(1024f, 768f);    // texting window
    public const float PhoneMatch = 0.956f;
    public static readonly Vector2 NotificationReference = new Vector2(1024f, 768f); // Expand mode
    public const float ReferenceScaleAt1920 = 2.4f;                               // 1920 / 800
    public const float MenuPlaneBeyondNear = 0.04f;                               // 0.34 vs near 0.3 (§8.2, §10.6 step 2)

    // ---- subtitles (§8.2 "Narration subtitles", §10.6 step 3) ---------------------------------------------------------
    public static readonly Color32 SubtitleColor = new Color32(0xF4, 0xE3, 0x52, 0xFF); // #F4E352
    public const float SubtitleReportPixelsAt1920 = 37f;                              // §8.2, nominal size of the original face
    public const float SubtitlePixelsAt1920 = 33f;                                    // Libre Baskerville matched to the original line width (DECISIONS U3)
    public const float SubtitleSize = SubtitlePixelsAt1920 / ReferenceScaleAt1920;      // 13.75 canvas units
    public const float SubtitleDefaultSeconds = 3f;                                   // instant on/off, no typewriter

    // ---- title cards and time captions (§8.2) -------------------------------------------------------------------------
    public const float TitleCardSize = 69.5f;
    public const float TitleSecondsPerChar = 0.05f;
    public const float TimeCaptionSize = 23.4f;
    public const float TimeCaptionSecondsPerChar = 0.2f;
    /// <summary>VT323 advances 0.4 em, the original mono face about 0.6 em: +20 (hundredths of an em) restores the width (our deviation, DECISIONS U3).</summary>
    public const float TitleCharacterSpacing = 20f;

    // ---- crosshair (§8.2) ---------------------------------------------------------------------------------------------
    public const float CrosshairRingPixelsAt1920 = 24f;
    public const float CrosshairRingSize = CrosshairRingPixelsAt1920 / ReferenceScaleAt1920; // 10 units
    public const float CrosshairDotPixelsAt1920 = 7f;                                  // fig 7: "a 7 px dot for interactables"
    public const float CrosshairDotSize = CrosshairDotPixelsAt1920 / ReferenceScaleAt1920;
    public static readonly Color CrosshairRingColor = Color.white;
    public static readonly Color CrosshairDotColor = new Color(0.62f, 0.62f, 0.62f, 1f); // grey

    // ---- notification (§8.2) ------------------------------------------------------------------------------------------
    public const float NotificationSlideIn = 1f;
    public const float NotificationHold = 5f;
    public const float NotificationSlideOut = 1f;
    public const float NotificationAlpha = 0.77f;

    // ---- microphone level meter (audio spec recreation_spec S§8.5, ours; fig 12 "vertical mic-level meter") ---------------------------------
    // Units of its own 1920 x 1080 canvas matched to HEIGHT, i.e. pixels at 1080p.
    public static readonly Vector2 MeterReference = new Vector2(1920f, 1080f);
    public const float MeterMatch = 1f;                                               // match height: "8 x 140 px at 1080p"
    public const float MeterWidth = 8f, MeterHeight = 140f;
    public const float MeterRightMargin = 24f;                                        // ours: distance of the bar from the right edge, vertically centred
    public const float MeterFillAlpha = NotificationAlpha;                            // white at 0.77, the notification panel alpha
    public const float MeterTrackAlpha = 0.35f;                                       // black track
    public const float MeterTickLevel = 1f - 10f / 35f;                               // 0.714: the -10 dBFS trigger on the meter law clamp01(1 + dBFS/35)
    public const float MeterTickHeight = 2f, MeterTickWidth = 12f;                    // 2 px tick, 2 px wider than the bar on each side (ours: readable over the fill)

    // ---- texting window backdrop (§5, §8.2: GrabPass blur, tint 0.557) -----------------------------------------------------
    public const float BackdropTint = 0.557f;

    // ---- our own palette (NOT the original's; rule 5) -----------------------------------------------------------------
    public static readonly Color Accent = new Color32(0x3E, 0x7C, 0x6D, 0xFF);       // muted teal: sent bubbles, icon
    public static readonly Color AccentText = new Color32(0xF3, 0xF1, 0xEA, 0xFF);   // light text on accent
    public static readonly Color Neutral = new Color32(0xE9, 0xE6, 0xDE, 0xFF);      // received bubbles
    public static readonly Color NeutralText = new Color32(0x2A, 0x2A, 0x28, 0xFF);  // dark text on neutral
    public static readonly Color InkDark = new Color32(0x2A, 0x2A, 0x28, 0xFF);
    public static readonly Color InkSoft = new Color32(0x5A, 0x58, 0x53, 0xFF);
    public static readonly Color PromptColor = Color.white;
}
