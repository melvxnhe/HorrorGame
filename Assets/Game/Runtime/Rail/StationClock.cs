// StationClock.cs  -  the round clocks of the stations (graphics loop r1, IN-16) and the wall clocks of the café (C5D-6, FR-633): hands from the game's clock.
// Built by StationBuilder.Furniture.cs and GameAssembler.CafeClocks.cs; one component turns any number of faces. Each hand is a pivot at the face's centre, 12 o'clock = local up, seen from local -z.
using UnityEngine;

namespace Game
{
    public sealed class StationClock : MonoBehaviour
    {
        public Transform[] hour, minute;
        float shown = -1f;

        void Update()
        {
            float now = Mathf.Floor(GameState.Data.clockMinutes);          // the minute hand of a station clock jumps
            if (now != shown) Show(now);
        }

        public void Show(float minutes)
        {
            shown = minutes;
            foreach (var h in hour) h.localRotation = Quaternion.Euler(0f, 0f, -minutes * 0.5f);
            foreach (var m in minute) m.localRotation = Quaternion.Euler(0f, 0f, -minutes * 6f);
        }
    }
}
