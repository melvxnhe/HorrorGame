// CarDevCommands.cs  -  "ride" commands for the developer console (Design/CarRides/BUILD_PROMPT.md 6.5). Debug tooling only: the console
// exists in the Editor, development and GAME_DEV builds (IwDevConsole); the release build never shows it.
//   ride list            the rides in rides.json (id, enabled, stops)
//   ride <id>            starts that ride, even a disabled placeholder
//   ride here            a lift from the lane next to the player to the nearest lot 120 m or more away
//   ride skip            skips to the last stop in a fade (the running ride)
//   ride end             ends the running ride now (the player is put down beside the car if seated)
//   ride info            phase, stop, route metres / length, speed, seated, stuck
// Registered into IwDevConsole.Extra after the first scene load (Iwatsuki never references the game).
using System.Collections.Generic;
using System.Globalization;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public static class CarDevCommands
    {
        static bool added;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        public static void Register()
        {
            if (added) return;
            added = true;
            IwDevConsole.Extra.Add(Run);
            IwDevConsole.ExtraHelp.Add("ride list|<id>|here|skip|end|info  car lifts: list, start one (also disabled), a lift from here, skip, end, state");
        }

        static string F(float x) { return x.ToString("0.0", CultureInfo.InvariantCulture); }

        /// <summary>(verb, rest) -> lines, or null when the verb is not "ride". Public for the tests.</summary>
        public static string[] Run(string verb, string rest)
        {
            if (verb != "ride") return null;
            var d = CarRideDirector.Current;
            if (d == null) return new[] { "no car ride director in this scene" };
            var parts = (rest ?? "").Trim().Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
            string a = parts.Length > 0 ? parts[0] : "info";
            switch (a.ToLowerInvariant())
            {
                case "list":
                    {
                        var lines = new List<string>();
                        foreach (var r in d.Content.rides)
                            lines.Add(r.id + (r.enabled ? " (enabled)" : " (disabled)") + ", " + r.stops.Length + " stop(s), body " + r.body + (string.IsNullOrEmpty(r.label) ? "" : ": " + r.label));
                        if (lines.Count == 0) lines.Add("rides.json has no rides");
                        return lines.ToArray();
                    }
                case "here":
                    {
                        string why = d.StartHere();
                        return new[] { why == null ? "ride requested: a car is on its way to the lane next to you" : "ride here: " + why };
                    }
                case "skip":
                    {
                        var r = d.Ride;
                        if (r == null) return new[] { "no ride running" };
                        string why = d.SkipToLast();
                        return new[] { why == null ? "skipping to the last stop" : "ride skip: " + why };
                    }
                case "end":
                    {
                        if (d.Ride == null) return new[] { "no ride running" };
                        d.EndNow();
                        return new[] { "ride ended" };
                    }
                case "info":
                    {
                        var r = d.Ride;
                        if (r == null) return new[] { "no ride running (phase " + d.Phase + ")" };
                        var f = r.Veh;
                        string pos = f != null && f.active ? F(f.pos.x) + ", " + F(f.pos.z) : "-";
                        return new[] {
                            "ride " + (d.Def != null ? d.Def.id : "?") + ": phase " + d.Phase + ", stop " + r.CurrentStop + " of " + r.Request.stops.Length + (r.AtStop ? " (standing there)" : ""),
                            "route " + F(r.RouteMetres) + " / " + F(r.RouteLength) + " m, speed " + F(r.Speed) + " m/s, at " + pos + ", seated " + d.Seated + (r.Stuck ? ", STUCK" : "") };
                    }
                default:
                    {
                        string id = parts[0];
                        string why = d.StartRide(id, true);
                        return new[] { why == null ? "ride " + id + " requested: the car drives to the pick-up" : "ride " + id + ": " + why };
                    }
            }
        }
    }
}
