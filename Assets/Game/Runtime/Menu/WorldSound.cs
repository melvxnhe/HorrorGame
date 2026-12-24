// WorldSound.cs  -  the level of the world while a scene is left or loaded (full review round 3, R3A-5; DECISIONS FR-414). Before, a train
// trip or a load cut the sound at full level when the old scene went, and "Return to title" from the pause menu played the old street
// again on the black screen. Now the world goes down with the picture, stays silent on the black and behind the loading card, and comes
// back over OpenSeconds when play begins. One factor for the four world parents of the mixer (AmbienceVol, FoleyVol, VoiceVol,
// StingersVol), written by MenuSettingsApplier with the player's volumes; menu sounds and music are not touched. It is the level of the
// picture's fade, no sound of its own (S§15 leaves out sounds ON fades).
// Static, like the mixer's values: the level outlives the scene that is left. The fades of a ride (getting in, skipping) keep their sound:
// doors and belts are heard on that black on purpose.
using UnityEngine;

namespace Game
{
    public static class WorldSound
    {
        public const float OpenSeconds = 1.5f, FloorDb = -40f;             // linear in dB from -40, like the bed's fade-in (S§4.2)

        /// <summary>0 silent, 1 full.</summary>
        public static float Level { get; private set; } = 1f;
        public static float Db { get { return Level <= 0f ? -80f : Mathf.Lerp(FloorDb, 0f, Level); } }
        /// <summary>True for the MenuSettingsApplier.MixerParams that belong to the world: ambience, foley, voice, stingers.</summary>
        public static bool IsWorld(int param) { return param >= 1 && param <= 4; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        public static void Open() { Level = 1f; }

        /// <summary>One frame. leaving: a scene is left or loaded, black = how far the picture is gone (0..1): never louder than the picture is
        /// bright, and not back up behind the loading card. hold: menu, boot, pause.</summary>
        public static float Step(float level, bool leaving, float black, bool hold, float dt)
        {
            if (leaving) return Mathf.Min(level, 1f - Mathf.Clamp01(black));
            return hold ? level : Mathf.MoveTowards(level, 1f, Mathf.Min(dt, 0.1f) / OpenSeconds);
        }

        public static void Tick(float dt)
        {
            var g = GameRoot.I; var menus = g != null ? g.Menus as MenuController : null;
            var mode = g != null ? g.Mode : GameMode.Playing;
            Level = Step(Level, GameSession.IsLoading || mode == GameMode.Loading, Mathf.Max(GameSession.Black, menus != null ? menus.Black : 0f),
                         mode == GameMode.Boot || mode == GameMode.Menu || mode == GameMode.Paused, dt);
        }
    }
}
