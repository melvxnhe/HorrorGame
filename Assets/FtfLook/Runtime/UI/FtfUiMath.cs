// FtfUiMath.cs  -  pure UI maths and timelines, NO UnityEngine dependency (unit-tested outside Unity by
// Tools/unity/tests/ui_timing). The behaviours call these; the numbers live in FtfUiStyle (report §8.2, §10.6).
using System;

public static class FtfUiMath
{
    // ---- typewriter (§8.2: title cards 0.05 s/char, time captions 0.2 s/char) -------------------------------------
    /// <summary>
    /// Characters visible after `elapsed` seconds when typing at `secondsPerChar`. Character k (1-based) appears at t = k * secondsPerChar,
    /// so a text of N characters is complete at N * secondsPerChar. secondsPerChar &lt;= 0 shows everything at once.
    /// </summary>
    public static int TypewriterVisibleCount(float elapsed, float secondsPerChar, int totalChars)
    {
        if (totalChars <= 0) return 0;
        if (secondsPerChar <= 0f) return totalChars;
        if (elapsed <= 0f) return 0;
        double n = Math.Floor(elapsed / (double)secondsPerChar + 1e-6);   // epsilon: 0.15 / 0.05 must be 3, not 2.9999
        return n >= totalChars ? totalChars : (int)n;
    }

    public static float TypewriterDuration(int totalChars, float secondsPerChar)
    {
        return totalChars <= 0 || secondsPerChar <= 0f ? 0f : totalChars * secondsPerChar;
    }

    // ---- subtitle (§8.2: instant on/off, default 3 s, no fade, no typewriter) ----------------------------------------
    public static bool SubtitleVisible(float elapsed, float seconds)
    {
        return elapsed >= 0f && elapsed < seconds;
    }

    // ---- notification (§8.2: slides in 1 s, holds 5 s, slides out 1 s) -------------------------------------------------
    public enum NotificationPhase { Idle, SlideIn, Hold, SlideOut, Done }

    public static NotificationPhase NotificationPhaseAt(float t, float slideIn, float hold, float slideOut)
    {
        if (t < 0f) return NotificationPhase.Idle;
        if (t < slideIn) return NotificationPhase.SlideIn;
        if (t < slideIn + hold) return NotificationPhase.Hold;
        if (t < slideIn + hold + slideOut) return NotificationPhase.SlideOut;
        return NotificationPhase.Done;
    }

    /// <summary>0 = fully off screen, 1 = fully shown. Smoothstep ease inside the slide phases (the report gives durations, not the curve).</summary>
    public static float NotificationShown(float t, float slideIn, float hold, float slideOut)
    {
        switch (NotificationPhaseAt(t, slideIn, hold, slideOut))
        {
            case NotificationPhase.SlideIn: return Smooth(slideIn <= 0f ? 1f : t / slideIn);
            case NotificationPhase.Hold: return 1f;
            case NotificationPhase.SlideOut: return 1f - Smooth(slideOut <= 0f ? 1f : (t - slideIn - hold) / slideOut);
            default: return 0f;
        }
    }

    public static float NotificationTotal(float slideIn, float hold, float slideOut) { return slideIn + hold + slideOut; }

    static float Smooth(float x) { x = x < 0f ? 0f : x > 1f ? 1f : x; return x * x * (3f - 2f * x); }

    // ---- Canvas Scaler maths (what Unity's CanvasScaler does in Scale With Screen Size; §8.2, §10.6 step 1) ----------
    /// <summary>MatchWidthOrHeight: scale = 2^lerp(log2(w/refW), log2(h/refH), match).  Match 0 = width, 1 = height.</summary>
    public static float ScaleMatch(float refW, float refH, float match, float screenW, float screenH)
    {
        double lw = Math.Log(screenW / refW, 2.0), lh = Math.Log(screenH / refH, 2.0);
        return (float)Math.Pow(2.0, lw + (lh - lw) * match);
    }

    /// <summary>Expand: the reference rectangle always fits inside the screen, scale = min(w/refW, h/refH).</summary>
    public static float ScaleExpand(float refW, float refH, float screenW, float screenH)
    {
        return Math.Min(screenW / refW, screenH / refH);
    }
}
