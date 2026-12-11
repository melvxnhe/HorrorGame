// GameClock.cs  -  ticks the in-game clock while the game is live (PLAN C0).
using UnityEngine;

namespace Game
{
    /// <summary>Ticks the in-game clock while the game is live. Placeholder rate: real time (1 game minute per real minute).</summary>
    public sealed class GameClock : MonoBehaviour
    {
        [Tooltip("Game minutes per real second. 1/60 = real time.")] public float gameMinutesPerSecond = 1f / 60f;
        void Update()
        {
            var r = GameRoot.I;
            if (r != null && !r.Frozen && (r.Mode == GameMode.Playing || r.Mode == GameMode.Scripted)) GameState.Tick(Time.deltaTime, gameMinutesPerSecond);   // not on the death card (C1-A #13)
        }
    }
}
