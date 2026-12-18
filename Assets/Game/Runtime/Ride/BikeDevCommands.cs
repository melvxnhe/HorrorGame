// BikeDevCommands.cs  -  "bike" commands for the developer console (Design/Bike/BUILD_PROMPT.md 9.2; DECISIONS BK-18). Debug tooling
// only: the console exists in the Editor, development and GAME_DEV builds (IwDevConsole); the release build never shows it.
//   bike                          state: on foot / riding / pushing, speed, condition, lock, profile, where the bike is, lamp
//   bike tp                       the player to the bike (beside it, facing the same way)
//   bike here                     the bike to the player (parked at the nearest valid spot in front of them)
//   bike off                      get off now (forced, like the story API)
//   bike condition <name>         ok | flat | chainoff | missing | moved | removed (moved: 5 m ahead of where it stands)
//   bike profile <id>             mamachari | mamachari_assist (any id in bike.json)
//   bike lock | unlock
// Registered into IwDevConsole.Extra after the first scene load (Iwatsuki never references the game).
using System.Globalization;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public static class BikeDevCommands
    {
        static bool added;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        public static void Register()
        {
            if (added) return;
            added = true;
            IwDevConsole.Extra.Add(Run);
            IwDevConsole.ExtraHelp.Add("bike [tp|here|off|lock|unlock]  bike state, go to it, bring it, get off, lock");
            IwDevConsole.ExtraHelp.Add("bike condition <ok|flat|chainoff|missing|moved|removed> / bike profile <id>");
        }

        static string F(float x) { return x.ToString("0.00", CultureInfo.InvariantCulture); }

        /// <summary>(verb, rest) -> lines, or null when the verb is not "bike". Public for the tests.</summary>
        public static string[] Run(string verb, string rest)
        {
            if (verb != "bike") return null;
            var b = PlayerBike.Main;
            var p = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
            var r = p != null ? p.rider : null;
            if (b == null) return new[] { "no player bike in this scene" };
            var parts = (rest ?? "").ToLowerInvariant().Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
            string a = parts.Length > 0 ? parts[0] : "", arg = parts.Length > 1 ? parts[1] : "";
            switch (a)
            {
                case "":
                    {
                        string st = r == null ? "no rider" : r.Active ? r.State.ToString().ToLowerInvariant() : r.Pushing ? "pushing" : "on foot";
                        var vm = b.GetComponent<BikeViewmodel>();
                        var pos = b.transform.position;
                        return new[] {
                            "bike: " + st + ", speed " + F(r != null && r.Active ? r.Speed : b.RollSpeed) + " m/s, condition " + b.condition.ToString().ToLowerInvariant()
                                + (b.locked ? ", locked" : ", unlocked") + ", profile " + b.profileId,
                            "at " + F(pos.x) + ", " + F(pos.z) + " (y " + F(pos.y) + "), yaw " + F(b.Yaw) + (vm != null ? ", lamp " + (vm.LampLit ? "lit" : "off") : "")
                                + (NoRideZone.NoRideAt(pos + Vector3.up * 0.5f) ? ", INSIDE a no-ride zone" : "") };
                    }
                case "tp":
                    {
                        if (p == null) return new[] { "no player" };
                        if (r != null && r.Active) r.ForceDismount(null, true);
                        if (r != null && r.Pushing) r.StopPush();
                        var right = Quaternion.Euler(0f, b.Yaw, 0f) * Vector3.right;
                        var feet = PlayerBike.GroundAt(b.transform.position - right * 0.8f);
                        p.Teleport(feet, b.Yaw);
                        return new[] { "next to the bike" };
                    }
                case "here":
                    {
                        if (p == null) return new[] { "no player" };
                        if (r != null && r.Active) return new[] { "already on it" };
                        if (r != null && r.Pushing) r.StopPush();
                        var fwd = Quaternion.Euler(0f, p.Yaw, 0f) * Vector3.forward;
                        var at = PlayerBike.GroundAt(p.transform.position + fwd * 1.6f);
                        float yaw = p.Yaw + 90f;
                        bool ok = RideParking.Find(ref at, yaw, p.transform, b.transform);
                        b.Park(at, yaw);
                        return new[] { ok ? "bike parked in front of you" : "bike placed in front of you (no valid parking spot within 3 m)" };
                    }
                case "off":
                    if (r == null || !r.Active) return new[] { "not riding" };
                    r.ForceDismount(null, false);
                    return new[] { "off" };
                case "lock": b.locked = true; b.holdToUse = true; return new[] { "locked" };
                case "unlock": b.locked = false; b.holdToUse = false; return new[] { "unlocked" };
                case "condition":
                    {
                        BikeCondition c;
                        switch (arg)
                        {
                            case "ok": c = BikeCondition.Ok; break;
                            case "flat": c = BikeCondition.Flat; break;
                            case "chainoff": case "chain": c = BikeCondition.ChainOff; break;
                            case "missing": c = BikeCondition.Missing; break;
                            case "moved":
                                {
                                    c = BikeCondition.Moved;
                                    var to = PlayerBike.GroundAt(b.transform.position + b.Forward * 5f);
                                    b.movedTo = new Vector4(to.x, to.y, to.z, b.Yaw);
                                    break;
                                }
                            case "removed": c = BikeCondition.Removed; break;
                            default: return new[] { "conditions: ok flat chainoff missing moved removed" };
                        }
                        b.SetCondition(c);
                        return new[] { "condition " + c.ToString().ToLowerInvariant() };
                    }
                case "profile":
                    {
                        if (string.IsNullOrEmpty(arg)) return new[] { "profile " + b.profileId };
                        var prof = BikeContent.Current.Profile(arg);
                        if (prof.id != arg) return new[] { "no profile '" + arg + "' in bike.json" };
                        b.profileId = prof.id;
                        if (r != null) r.SetProfile(prof.id);
                        return new[] { "profile " + prof.id };
                    }
                default:
                    return new[] { "bike: unknown '" + a + "'. bike [tp|here|off|lock|unlock|condition <c>|profile <id>]" };
            }
        }
    }
}
