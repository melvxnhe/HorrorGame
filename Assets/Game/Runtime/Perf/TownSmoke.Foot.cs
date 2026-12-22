// TownSmoke.Foot.cs  -  the steps of the town smoke run on foot: title, first steps, phone, café, save, pause, skip, loads, the way to the
// station and back, the chime, midnight. The list and the rules: TownSmoke.cs.
using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Kb = UnityEngine.InputSystem.Key;

namespace Game
{
    public sealed partial class TownSmoke
    {
        // ================================================================== menus
        static MenuController Menu { get { return MenuController.Current; } }
        static string PageNow { get { var m = MenuController.Current; return m != null && m.Top != null ? m.Top.pageId : ""; } }
        static bool PageReady(string id) { var m = MenuController.Current; return m != null && !m.Busy && PageNow == id; }

        /// <summary>Arrow keys until the row has the focus (left / right on the confirm box).</summary>
        IEnumerator FocusRow(string id)
        {
            doing = "focus row " + id + " on page " + PageNow; got = false;
            var page = Menu.Top;
            for (int i = 0; i < 50 && page != null && page == Menu.Top; i++)
            {
                if (page.Focused != null && page.Focused.id == id) { got = true; yield break; }
                var row = page.Find(id); if (row == null || !row.Focusable) yield break;
                bool on = page.items.IndexOf(row) > page.FocusIndex;
                yield return Press(page.leftRightMoves ? (on ? Kb.RightArrow : Kb.LeftArrow) : on ? Kb.DownArrow : Kb.UpArrow);
            }
        }
        /// <summary>Goes to a row and presses Enter on it.</summary>
        IEnumerator PressRow(string id)
        {
            yield return FocusRow(id);
            if (!Check("menu row '" + id + "' can be reached", got, "page " + PageNow + ", focus " + (Menu.Top != null && Menu.Top.Focused != null ? Menu.Top.Focused.id : "none"))) { got = false; yield break; }
            yield return Press(Kb.Enter);
            got = true;
        }

        IEnumerator MenuStep()
        {
            clockSet = true;
            Check("the game starts in the evening town with its menu", Key == "evening" && G.hostsMainMenu);
            string cards = "";
            for (int i = 0; i < 8; i++)
            {
                yield return UntilReal("a first-launch card or the title", () => Menu.Top != null && !Menu.Busy && (Menu.FirstLaunchActive || PageNow == "main"), 10f);
                if (!got || !Menu.FirstLaunchActive) break;
                string card = PageNow; cards += (cards == "" ? "" : ", ") + card;
                yield return UntilReal("the button of card " + card, () => { var c = Menu.Top.Find(card == "fl_mic" ? "keepoff" : "continue"); return c != null && c.Focusable; }, 10f);
                if (card == "fl_notice")                                                      // the option against the flicker is on the first card (R2P-9)
                {
                    bool was = GameSettings.Current.reduceScreenEffects;
                    yield return PressRow("reduceScreenEffects"); bool changed = got && GameSettings.Current.reduceScreenEffects != was;
                    if (changed) yield return Press(Kb.Enter);
                    Check("the first card switches the screen effects, and back", changed && GameSettings.Current.reduceScreenEffects == was);
                }
                yield return PressRow(card == "fl_mic" ? "keepoff" : "continue");
                if (!got) yield break;
                yield return UntilReal("card " + card + " to go", () => PageNow != card || !Menu.FirstLaunchActive, 6f);
            }
            Check("first launch: notice, brightness, subtitles, then the title", cards.StartsWith("fl_notice, fl_brightness, fl_subtitles") && PageReady("main") && GameSettings.Current.firstLaunchDone, cards + " -> " + PageNow);
            if (!PageReady("main")) yield break;
            var main = Menu.Top;
            Check("title without saves: New Game has the focus, no Continue, no Load", main.Focused != null && main.Focused.id == "newgame" && !main.Find("continue").Focusable && !main.Find("load").Focusable);
            yield return PressRow("newgame");
            yield return UntilReal("the loading card", () => G.Mode == GameMode.Loading, 5f);
            Check("New Game starts at once (nothing to overwrite)", got, "page " + PageNow);
            yield return UntilReal("play after the loading card", () => G.Mode == GameMode.Playing && !Menu.Busy, 30f);
            Check("... and hands over control", got && G.switcher.Active == G.walkingRig, "rig " + (G.switcher.Active != null ? G.switcher.Active.name : "none"));
            Time.timeScale = speed;
        }

        // ================================================================== first steps
        IEnumerator StartStep()
        {
            var p = Player;
            Check("New Game: 17:58 in the evening town", Key == "evening" && Mathf.Abs(Clock - SaveData.StartClock) < 2f, GameState.ClockText());
            Check("... with the money and the card", IcCard.Cash == RailSave.StartCash && IcCard.Balance == RailSave.StartBalance && IcCard.HasCard, IcCard.Cash + " yen, card " + IcCard.Balance);
            var spawn = SpawnPoint("start");
            Check("... at the start of the street", spawn != null && Flat(spawn.Feet, p.transform.position) < 3f, spawn != null ? F(Flat(spawn.Feet, p.transform.position)) + " m away" : "no spawn 'start'");
            yield return UntilReal("the first autosave", () => SaveSystem.Info(SaveKind.Auto, 0).exists, 15f);
            Check("... and a first autosave", got || !Wants(only, "menu"), SaveSystem.Dir);

            float yaw = p.Yaw, pitch = p.Pitch;
            yield return MoveMouse(new Vector2(240f, 0f));
            float turned = Mathf.DeltaAngle(yaw, p.Yaw);
            Check("the mouse turns the view to the right", turned > 3f && Mathf.Abs(p.Pitch - pitch) < 1f, F(turned) + " deg");
            p.SetLook(yaw, 0f);
            Vector3 at = p.transform.position;
            yield return MeasureWalk(6f, Kb.None);
            float walk = got ? measured : 0f;
            Check("W walks up the street", got && Mathf.Abs(walk - p.walkSpeed) < 0.35f, F(walk, "0.00") + " m/s, " + F(Flat(at, p.transform.position)) + " m");
            yield return MeasureWalk(6f, Kb.LeftShift);
            Check("Shift is faster", got && measured > walk + 0.2f, F(measured, "0.00") + " m/s");
            yield return Press(Kb.C); yield return Wait(0.6f);
            bool down = p.Crouched && p.EyeHeightNow < 1.2f;
            yield return Press(Kb.C); yield return Wait(0.6f);
            Check("C crouches and stands up again", down && !p.Crouched && p.EyeHeightNow > 1.55f, "eye " + F(p.EyeHeightNow, "0.00"));
        }
        static Iwatsuki.IwSpawnPoint SpawnPoint(string id)
        {
            foreach (var s in FindObjectsByType<Iwatsuki.IwSpawnPoint>(FindObjectsSortMode.None)) if (s.id == id) return s;
            return null;
        }

        float measured;
        IEnumerator MeasureWalk(float metres, Kb with)
        {
            var p = Player; Vector3 at = p.transform.position; float t0 = Time.time;
            Hold(Kb.W, true); if (with != Kb.None) Hold(with, true);
            yield return Until("walk " + metres + " m", () => Flat(at, p.transform.position) >= metres, metres);
            bool ok = got; measured = Flat(at, p.transform.position) / Mathf.Max(0.01f, Time.time - t0);
            Hold(Kb.W, false); if (with != Kb.None) Hold(with, false);
            yield return Frames(3); got = ok;
        }

        // ================================================================== phone
        static PhoneController Phone { get { return PhoneController.Current; } }
        static T App<T>() where T : PhoneApp { foreach (var a in PhoneController.Current.apps) if (a is T) return (T)a; return null; }

        /// <summary>Tab until the phone is in the hand, and an app by its number key.</summary>
        IEnumerator PhoneUp(string appId)
        {
            if (G.PhoneMode == PhoneState.Down) yield return Press(Kb.Tab);
            yield return UntilReal("the phone in the hand", () => G.PhoneMode == PhoneState.InHand, 3f);
            if (!Check("Tab takes the phone out", got)) yield break;
            yield return UntilReal("the phone to rise", () => Phone.CurrentApp != null && Phone.CurrentApp.Visible, 3f);
            int i = Array.FindIndex(Phone.apps, a => a != null && a.appId == appId);
            yield return Press(Kb.Digit1 + i);
            got = Phone.CurrentApp != null && Phone.CurrentApp.appId == appId;
            Check("key " + (i + 1) + " opens the app '" + appId + "'", got, Phone.CurrentApp != null ? Phone.CurrentApp.appId : "none");
        }
        IEnumerator PhoneDown()
        {
            if (G.PhoneMode != PhoneState.Down) yield return Press(Kb.Tab);
            yield return UntilReal("the phone back in the pocket", () => G.PhoneMode == PhoneState.Down && !Phone.IsUp, 3f);
            Check("Tab puts the phone away", got);
        }

        /// <summary>Focus on: the phone close up while V is held; the arrow keys then walk over its buttons.</summary>
        IEnumerator FocusPhone(bool on)
        {
            Hold(Kb.V, on);
            yield return UntilReal(on ? "the phone close up" : "the phone back in the hand", () => G.PhoneMode == (on ? PhoneState.Use : PhoneState.InHand), 3f);
            Check(on ? "V held: the phone close up" : "V let go: back in the hand", got);
            yield return UntilReal("the phone to settle", () => false, 0.6f);
            got = G.PhoneMode == (on ? PhoneState.Use : PhoneState.InHand);
        }

        /// <summary>Arrow keys until a phone button is selected, then Enter: a keyboard player's way (C2-A #6).</summary>
        IEnumerator PressButton(Button b, string what)
        {
            doing = "select " + what; got = false;
            var target = b != null ? b.gameObject : null;
            string path = "";
            for (int i = 0; i < 24 && target != null && target.activeInHierarchy && b.interactable; i++)
            {
                var es = EventSystem.current; var now = es != null ? es.currentSelectedGameObject : null;
                if (now == target) { got = true; break; }
                Kb k = Kb.DownArrow;                                    // the first arrow only turns the selection on
                if (now != null)
                {
                    Vector3 d = target.transform.position - now.transform.position;
                    bool upDown = Mathf.Abs(d.y) > 6f;
                    // the same key twice without a step: try the other axis (rows side by side with another height)
                    if (path.EndsWith("!") && Mathf.Abs(d.x) > 6f) upDown = !upDown;
                    k = upDown ? (d.y > 0f ? Kb.UpArrow : Kb.DownArrow) : d.x > 0f ? Kb.RightArrow : Kb.LeftArrow;
                }
                yield return Press(k);
                var next = es != null ? es.currentSelectedGameObject : null;
                path += " " + (next != null ? next.name : "-") + (next == now ? "!" : "");
            }
            if (!Check("the arrow keys reach " + what, got, target == null ? "no such button" : !target.activeInHierarchy ? "not shown" : !b.interactable ? "not active" : "way:" + path))
            {
                if (target == null || !target.activeInHierarchy || !b.interactable || EventSystem.current == null) yield break;
                EventSystem.current.SetSelectedGameObject(target);                       // go on with the rest of the step
                yield return Frames(3);
            }
            yield return Press(Kb.Enter);
            yield return Frames(4);
            got = true;
        }

        /// <summary>Picks a place in the map's list (close up). Phone up with the map open before; V is held afterwards.</summary>
        IEnumerator PickPlace(string placeId)
        {
            var map = App<MapApp>();
            yield return FocusPhone(true);
            yield return PressButton(map.destButton, "the search field of the map");
            Check("Enter opens the list of places", map.picker.gameObject.activeSelf);
            Button row = null;
            foreach (var b in map.pickerContent.GetComponentsInChildren<Button>(true)) if (b.name == "Place_" + placeId) row = b;
            yield return PressButton(row, "the row '" + placeId + "'");
            got = map.HasDestination && Phone.Save.destinationId == placeId && !map.picker.gameObject.activeSelf;
            Check("'" + placeId + "' is the destination", got, "destination '" + Phone.Save.destinationId + "'");
        }

        IEnumerator PhoneStep()
        {
            var m = Phone.Messages;
            yield return Until("a question from the manager", () => m.OpenChoice("tencho") != null, 60f);
            if (!Check("a message with a question comes within the first minute", got, "unread " + m.TotalUnread())) yield break;
            var q = m.OpenChoice("tencho");
            yield return Wait(5f);                                                           // past the banner's shortcut
            yield return PhoneUp("messages");
            var app = App<MessengerApp>();
            if (app.OpenThreadId != null && app.OpenThreadId != "tencho") yield return Press(Kb.Enter);      // another thread left open: back to the list
            if (app.OpenThreadId == null)
            {
                var list = new List<string>(); m.VisibleThreads(list);
                for (int i = 0; i < list.IndexOf("tencho"); i++) yield return Press(Kb.DownArrow);
                yield return Press(Kb.Enter); yield return Frames(3);
            }
            Check("Enter opens the thread, and it counts as read", app.OpenThreadId == "tencho" && m.UnreadCount("tencho") == 0, "open " + app.OpenThreadId + ", unread " + m.UnreadCount("tencho"));
            Check("the last message has its text", !string.IsNullOrEmpty(m.LastText("tencho")), m.LastText("tencho"));
            yield return Press(Kb.Enter);                                                    // the first answer
            yield return Until("the answer to be typed", () => m.IsAnswered(q.id), 15f);
            Check("Enter sends the first answer", got && m.AnswerOf(q.id) == q.choices[0].id, m.AnswerOf(q.id) + " of " + q.id);

            yield return PhoneUp("feed");
            var feed = App<FeedApp>(); int clip = feed.Index, likes = Phone.Save.likedClips.Count;
            yield return Press(Kb.DownArrow); yield return Wait(0.8f);
            Check("down shows the next clip", feed.ClipCount > 1 && feed.Index != clip, clip + " -> " + feed.Index + " of " + feed.ClipCount);
            yield return Press(Kb.Enter);
            Check("Enter likes it", Phone.Save.likedClips.Count == likes + 1, likes + " -> " + Phone.Save.likedClips.Count);

            yield return PhoneUp("map");
            yield return PickPlace("cafe");
            var map = App<MapApp>();
            Check("a route to the café is drawn", map.RouteLength > 50f && map.RoutePath.Count > 1 && !string.IsNullOrEmpty(map.remaining.text), F(map.RouteLength, "0") + " m, " + map.RoutePath.Count + " points, '" + map.remaining.text + "'");
            yield return FocusPhone(false);
            Vector3 at = Player.transform.position;
            Player.SetLook(290f, 0f);
            Hold(Kb.W, true);
            yield return Until("walk with the phone", () => Flat(at, Player.transform.position) > 2f, 4f);
            bool walked = got; Hold(Kb.W, false); yield return Frames(2);
            Check("walking with the phone in the hand", walked && G.PhoneMode == PhoneState.InHand);
            yield return PhoneDown();
        }

        // ---- phone, pockets and pause while something else owns the player (13-18): each tries E there and must change nothing below
        /// <summary>untouched: what a press of E would have changed. Used in the seats and on the bike.</summary>
        IEnumerator Overlays(string where, Func<bool> untouched, bool pockets)
        {
            yield return Press(Kb.Tab);
            yield return Until("the phone in the hand " + where, () => G.PhoneMode == PhoneState.InHand, 6f);
            if (Check(where + ": the phone comes out", got))
            {
                Check(where + ": with the phone in the hand the line says what E does with it", (Line == "" || Line.EndsWith(PhoneAway)) && SafeTrue(untouched), Line);
                yield return Press(Kb.Tab);
                Check(where + ": the phone goes away again", G.PhoneMode == PhoneState.Down);
            }
            if (pockets)
            {
                yield return Press(Kb.I);
                if (Check(where + ": the pockets open", G.PocketsOpen))
                {
                    yield return Press(Kb.E);                                              // looks at the first thing in the list
                    Check(where + ": E in the pockets does nothing else", SafeTrue(untouched));
                    if (G.Inspecting) { yield return Press(Kb.Q); yield return Until("the thing put back", () => !G.Inspecting, 3f); yield return Frames(3); }
                    if (G.PocketsOpen) yield return Press(Kb.I);
                    yield return Frames(3);
                    Check(where + ": the pockets close again", !G.PocketsOpen && !G.Inspecting);
                }
            }
            yield return PauseHere(where, untouched);
        }

        IEnumerator PauseHere(string where, Func<bool> untouched)
        {
            yield return Press(Kb.Escape);
            yield return UntilReal("the pause menu " + where, () => G.Mode == GameMode.Paused && PageNow == "pause", 3f);
            if (!Check(where + ": Esc pauses", got && Time.timeScale == 0f)) yield break;
            float c = Clock; Vector3 at = Player.transform.position;
            yield return Wait(0.7f);
            Check(where + ": clock and player stand still", Clock == c && Vector3.Distance(at, Player.transform.position) < 0.01f, F(Clock - c, "0.000") + " min");
            yield return Press(Kb.Escape);
            Check(where + ": Esc goes on where it was", G.Mode == GameMode.Playing && Mathf.Abs(Time.timeScale - speed) < 0.01f && !AudioListener.pause && SafeTrue(untouched));
        }

        // ================================================================== the phone in the hand at a door (R2P-1)
        IEnumerator HandStep()
        {
            const string id = "cafe_door_staff"; var door = ById<DoorHinged>(id);
            yield return FaceTarget(door, CafeFloor);
            if (!Check("the view finds '" + id + "'", got && !door.Locked, door == null ? "not in the scene" : P(door.transform.position))) yield break;
            string down = Line; bool open = door.IsOpen;
            yield return Press(Kb.Tab);
            yield return Until("the phone in the hand", () => G.PhoneMode == PhoneState.InHand, 3f);
            Check("with the phone in the hand the line still names the door, and what happens to the phone", got && down.StartsWith("E  ") && Line == down + PhoneAway, "'" + down + "' -> '" + Line + "'");
            yield return Press(Kb.E);
            Check("one E puts the phone away and uses the door", G.PhoneMode == PhoneState.Down && door.IsOpen != open, G.PhoneMode + ", open " + open + " -> " + door.IsOpen);
            yield return Until("the door to come to rest", () => !door.IsMoving, 3f);
            if (!got) { Hold(Kb.S, true); yield return Until("the door to go on after a step back", () => !door.IsMoving, 3f); Hold(Kb.S, false); }
        }

        // ================================================================== café
        static readonly Vector3 CafeIn = new Vector3(-0.574f, 0f, 0.819f);                // into the café (it faces 145)
        const float CafeFloor = 0.18f;
        IEnumerator CafeStep()
        {
            var outer = ById<AutoDoor>("cafe_door_outer"); var inner = ById<AutoDoor>("cafe_door_inner");
            if (!Check("the café has its two automatic doors", outer != null && inner != null)) yield break;
            Vector3 a = outer.transform.position, b = inner.transform.position;
            Stand(a - CafeIn * 3.2f, 325f);
            yield return Frames(5);
            Check("outside, both doors are shut", outer.OpenAmount < 0.01f && inner.OpenAmount < 0.01f);
            float mostOuter = 0f, mostInner = 0f;
            Hold(Kb.W, true);
            foreach (var to in new[] { a + CafeIn * 0.5f, b + CafeIn * 1.6f })
            {
                doing = "walk in to " + P(to);
                for (float t = 0f; t < 8f && Flat(Player.transform.position, to) > 0.25f; t += Time.deltaTime)
                {
                    Player.SetLook(YawTo(Player.transform.position, to), 0f);
                    mostOuter = Mathf.Max(mostOuter, outer.OpenAmount); mostInner = Mathf.Max(mostInner, inner.OpenAmount);
                    yield return null;
                }
            }
            Hold(Kb.W, false); yield return Frames(2);
            float past = Vector3.Dot(Player.transform.position - b, CafeIn);
            Check("both doors open by themselves and the player walks in", past > 1f && mostOuter > 0.9f && mostInner > 0.9f, F(past) + " m inside, doors " + F(mostOuter) + " / " + F(mostInner));
            Check("inside counts as indoors", Iwatsuki.IwIndoorZone.Inside(Player.transform.position + Vector3.up));
            yield return Until("the doors to shut behind", () => outer.OpenAmount < 0.01f, 12f);
            Check("... and the outer one shuts behind him", got, F(outer.OpenAmount));

            foreach (var id in new[] { "cafe_door_staff", "cafe_door_staffroom", "cafe_locker_3" })
            {
                var door = ById<DoorHinged>(id);
                yield return UseById(id, CafeFloor);
                if (!got) continue;
                yield return Until(id + " to swing", () => door.IsOpen && !door.IsMoving, 2f);
                bool waited = !got && door.IsOpen;
                if (waited)                                              // the leaf never pushes the player (RP R5.4): it waits until he steps back
                {
                    Hold(Kb.S, true); yield return Until(id + " to go on after a step back", () => !door.IsMoving, 3f); bool open = got;
                    Hold(Kb.S, false); yield return Frames(3); got = open;
                }
                Check("E opens '" + id + "'", got, "angle " + F(door.Angle, "0") + ", locked " + door.Locked + (waited ? ", waited for a step back" : ""));
            }

            // read, turn to the transcript, keep
            int n = GameState.Data.pockets.Count;
            yield return UseById("cafe_staff_notice", CafeFloor);
            if (got)
            {
                Check("the notice comes up to the eyes", G.Inspecting && !G.MoveAllowed);
                yield return Wait(0.5f);
                yield return Press(Kb.R);
                Check("R shows its text", InspectView.I.TranscriptShown && InspectView.I.transcriptText.text.Length > 20);
                yield return Press(Kb.E); yield return Frames(3);
                Check("E keeps it", !G.Inspecting && GameState.HasItem("staff_notice"), string.Join(", ", GameState.Data.pockets));
            }
            yield return UseById("cafe_apron", CafeFloor);
            if (got)
            {
                Check("the apron comes up to the eyes", G.Inspecting);
                yield return Wait(0.5f);
                yield return Press(Kb.E); yield return Frames(3);
                Check("E takes it", !G.Inspecting && GameState.HasItem("apron"), string.Join(", ", GameState.Data.pockets));
            }
            yield return Press(Kb.I);
            Check("I lists what he has", G.PocketsOpen && PocketsView.I.ShownCount == GameState.Data.pockets.Count && GameState.Data.pockets.Count == n + 2, PocketsView.I.ShownCount + " rows, " + n + " -> " + GameState.Data.pockets.Count);
            yield return Press(Kb.I); yield return Frames(3);
            Check("... and closes the list", !G.PocketsOpen);
        }

        // ================================================================== save, pause
        /// <summary>The staff-room bench: E, the slot, Enter; a slot in use asks first.</summary>
        IEnumerator SaveStep(int slot)
        {
            var picker = SaveSystem.Instance.picker;
            yield return UseById("cafe_save_bench", CafeFloor);
            if (!got) yield break;
            Check("the bench offers the slots", picker.IsOpen && G.UiModal);
            if (!picker.IsOpen) yield break;
            bool used = SaveSystem.Info(SaveKind.Manual, slot).exists;
            for (int i = 1; i < slot; i++) yield return Press(Kb.DownArrow);
            float c = Clock; var pockets = new List<string>(GameState.Data.pockets);
            yield return Press(Kb.Enter);
            if (used && picker.Confirming) { yield return Press(Kb.RightArrow); yield return Press(Kb.Enter); }
            yield return UntilReal("the save to be written", () => !SaveSystem.Instance.RitualRunning && !picker.IsOpen && G.Mode == GameMode.Playing && SaveSystem.Info(SaveKind.Manual, slot).exists, 12f);
            Check("slot " + slot + " is written and the game goes on", got, SaveSystem.PathOf(SaveKind.Manual, slot));
            var d = SaveSystem.Read(SaveKind.Manual, slot);
            if (!Check("the file can be read", d != null)) yield break;
            Check("the file holds clock, place, pockets and money of now", Mathf.Abs(d.clockMinutes - c) < 0.5f && Flat(d.playerPos, Player.transform.position) < 0.5f && string.Join(",", d.pockets) == string.Join(",", pockets)
                  && d.rail.cash == IcCard.Cash && d.rail.icBalance == IcCard.Balance, d.ClockLabel() + " (now " + GameState.ClockText() + "), " + string.Join(",", d.pockets) + ", " + d.rail.cash + " / " + d.rail.icBalance);
        }

        IEnumerator PauseStep()
        {
            yield return PauseHere("on foot", () => Free);
            yield return Press(Kb.Escape);
            yield return UntilReal("the pause menu", () => PageReady("pause"), 3f);
            if (!Check("Esc opens the pause menu, sounds stop", got && AudioListener.pause)) yield break;
            Check("it says when the game was last saved", Menu.lastSavedText != null && Menu.lastSavedText.text.Length > 0, Menu.lastSavedText != null ? Menu.lastSavedText.text.Replace("\n", " | ") : "");
            yield return PressRow("options");
            yield return UntilReal("the options", () => PageReady("options"), 3f);
            yield return PressRow(MenuSettingsTable.Subtitles);
            yield return UntilReal("the subtitle page", () => PageReady(MenuSettingsTable.Subtitles), 3f);
            yield return FocusRow("subtitleSize");
            var size = GameSettings.Current.subtitleSize;
            if (Check("the row 'subtitleSize' can be reached", got, "page " + PageNow))
            {
                yield return Press(Kb.RightArrow);
                Check("Right changes it", GameSettings.Current.subtitleSize != size, size + " -> " + GameSettings.Current.subtitleSize);
                yield return Wait(0.8f);
                Check("... and it is stored", GameSettings.LoadFrom(GameSettings.FilePath).subtitleSize == GameSettings.Current.subtitleSize, GameSettings.FilePath);
                yield return Press(Kb.LeftArrow);
            }
            yield return Press(Kb.Escape); yield return Press(Kb.Escape);
            Check("Esc twice leads back to the pause page", PageNow == "pause", PageNow);
            yield return PressRow("resume");
            Check("Resume: play, time and sounds go on", G.Mode == GameMode.Playing && Mathf.Abs(Time.timeScale - speed) < 0.01f && !AudioListener.pause);
            yield return Press(Kb.Escape); yield return Press(Kb.Escape);
            Check("Esc twice at once ends in play", G.Mode == GameMode.Playing);
        }

        // ================================================================== leaving saves (R2P-3)
        IEnumerator LeaveStep()
        {
            clockSet = true;
            float c = Clock; Vector3 at = Player.transform.position; string pockets = string.Join(",", GameState.Data.pockets), town = GameScenes.Town(RailTravel.TimeIn());
            yield return Press(Kb.Escape);
            yield return UntilReal("the pause menu", () => PageReady("pause"), 3f);
            yield return PressRow("title");
            yield return UntilReal("the question", () => PageReady("confirm"), 3f);
            Check("\"Return to title\" says that the progress is saved", got && Menu.confirmText.text.Contains("Your progress will be saved."), Menu.confirmText.text.Replace("\n", " | "));
            yield return PressRow("yes");
            yield return UntilReal("the title", () => G != null && Player != null && G.Mode == GameMode.Menu && PageReady("main"), 60f);
            if (!Check("yes leads to the title", got, G != null ? G.Mode.ToString() : "no root")) yield break;
            var n = SaveSystem.Newest();
            Check("... and the newest save is this moment", n != null && n.kind == SaveKind.Auto && n.slot == 0 && Mathf.Abs(n.header.clockMinutes - c) < 0.5f && Flat(n.header.playerPos, at) < 0.5f && string.Join(",", n.header.pockets) == pockets,
                  n != null ? n.Title + ", " + n.Detail : "none");
            Check("Continue has the focus", Menu.Top.Focused != null && Menu.Top.Focused.id == "continue");
            yield return PressRow("continue");
            yield return UntilReal("play again", () => G != null && Key == town && Player != null && G.Mode == GameMode.Playing && Menu != null && !Menu.Busy, 60f);
            Check("Continue goes on there", got && Mathf.Abs(Clock - c) < 1f && Flat(Player.transform.position, at) < 2.2f && string.Join(",", GameState.Data.pockets) == pockets, Key + " " + GameState.ClockText() + ", " + F(Flat(Player.transform.position, at)) + " m off");
            Time.timeScale = speed;
        }

        // ================================================================== skip, loads
        IEnumerator SkipStep()
        {
            float to = GameScenes.NightFrom + 5f, by = to - Clock;
            if (!(by > 0f)) { Note("the clock is past 19:20 already"); by = 1f; }
            GameState.SkipMinutes(by);
            yield return Wait(2f);
            Check("a skip past 19:20 moves the clock once", Mathf.Abs(skipped - by) < 0.01f && Clock >= to, GameState.ClockText());
            Check("... and the light stays until the next load", Key == "evening" && GameScenes.TimeForClock(Clock) == "night" && Free);
            yield return SaveStep(2);
            var i = SaveSystem.Info(SaveKind.Manual, 2);
            Check("slot 2 is offered as the night town", i.exists && i.header.scene == "night", i.exists ? i.header.scene : "empty");
        }

        IEnumerator LoadStep()
        {
            clockSet = true;
            yield return LoadFromPause(2, "night");
            if (!got) yield break;
            yield return LoadFromPause(1, "evening");
        }

        /// <summary>Esc, Load, the row of that slot, yes; then everything the file holds must be there.</summary>
        IEnumerator LoadFromPause(int slot, string scene)
        {
            var d = SaveSystem.Read(SaveKind.Manual, slot);
            if (!Check("slot " + slot + " to load", d != null)) { got = false; yield break; }
            yield return Press(Kb.Escape);
            yield return UntilReal("the pause menu", () => PageReady("pause"), 3f);
            yield return PressRow("load");
            yield return UntilReal("the load page", () => PageReady("load"), 3f);
            int row = MenuSaveBridge.ListSaves().FindIndex(x => x.kind == SaveKind.Manual && x.slot == slot);
            if (!Check("the load page lists slot " + slot, row >= 0 && Menu.Top.Find("save_" + row) != null, "row " + row)) { got = false; yield break; }
            yield return PressRow("save_" + row);
            yield return UntilReal("the question", () => PageReady("confirm"), 3f);
            Check("it asks first, with 'No' in focus", got && Menu.Top.Focused != null && Menu.Top.Focused.id == "no");
            yield return PressRow("yes");
            yield return UntilReal("the load", () => G != null && Key == scene && Player != null && G.Mode == GameMode.Playing && Menu != null && !Menu.Busy, 60f);
            bool there = got;
            if (!Check("slot " + slot + " loads into the " + scene + " town", there, Key)) { got = false; yield break; }
            yield return UntilReal("the fade in", () => FadeLeft() == null, 6f);
            var now = GameState.Data;
            Check("clock and place as saved", now.clockMinutes >= d.clockMinutes - 0.01f && now.clockMinutes < d.clockMinutes + 1f && Flat(Player.transform.position, d.playerPos) < 2.2f,
                  d.ClockLabel() + " -> " + GameState.ClockText() + ", " + F(Flat(Player.transform.position, d.playerPos), "0.00") + " m off");
            Check("pockets, money and phone as saved", string.Join(",", now.pockets) == string.Join(",", d.pockets) && now.rail.cash == d.rail.cash && now.rail.icBalance == d.rail.icBalance
                  && now.phone.likedClips.Count == d.phone.likedClips.Count && now.transit.taxiRides == d.transit.taxiRides, string.Join(",", now.pockets) + ", " + now.rail.cash + " / " + now.rail.icBalance);
            var bike = PlayerBike.Main;
            Check("the bike stands where it was left", bike != null && Flat(bike.transform.position, d.bike.pos) < 0.5f && !bike.Ridden, bike != null ? P(bike.transform.position) + ", saved " + P(d.bike.pos) : "no bike");
            var apron = PickupItem.Find("apron");
            Check("the apron he took is not there a second time", !GameState.HasItem("apron") || apron == null || apron.Taken);
            Check("the speed of time as before", Mathf.Abs(Time.timeScale - speed) < 0.01f, F(Time.timeScale));
            Time.timeScale = speed; got = true;
        }

        // ================================================================== station edge
        IEnumerator StationStep()
        {
            clockSet = true;
            int cash = IcCard.Cash, card = IcCard.Balance;
            yield return WalkOver(false, () => GameScenes.Station(RailNames.Iwatsuki, RailTravel.TimeIn()), "fromtown");
            if (!got) yield break;
            Check("the station has its timetable and trains", RailStation.Current != null && RailStation.Current.Timetable != null);
            yield return WalkOver(true, () => GameScenes.Town(RailTravel.TimeIn()), "fromstation");
            Check("money and card untouched by the way", IcCard.Cash == cash && IcCard.Balance == card && !IcCard.Inside);
        }

        /// <summary>Walks into the edge between town and station (from the inner side, where the way from the other scene arrives).</summary>
        IEnumerator WalkOver(bool toTown, Func<string> dest, string spawnId)
        {
            StationEdge edge = null;
            foreach (var e in FindObjectsByType<StationEdge>(FindObjectsSortMode.None)) { edge = e; if (e.isActiveAndEnabled) break; }
            if (!Check((toTown ? "station" : "town") + " has a way out", edge != null, Key)) { got = false; yield break; }
            yield return Wait(StationEdge.ArmSeconds + 0.5f);
            var bc = edge.GetComponent<BoxCollider>(); var inner = RailSpawn.Find(toTown ? "fromtown" : "fromstation");
            Vector3 c = edge.transform.TransformPoint(bc.center), dir = inner != null ? Vector3.ProjectOnPlane(inner.transform.position - c, Vector3.up).normalized : -edge.transform.forward;
            Vector3 half = bc.size * 0.5f;
            Vector3 from = c + dir * (Mathf.Abs(Vector3.Dot(edge.transform.right, dir)) * half.x + Mathf.Abs(Vector3.Dot(edge.transform.forward, dir)) * half.z + 2f);
            from.y = inner != null ? inner.transform.position.y : Player.transform.position.y;
            Stand(from, YawTo(from, c));
            string key = dest();
            Hold(Kb.W, true);
            yield return Until("walk into the edge", () => GameSession.IsLoading || Key == key, 10f);
            Hold(Kb.W, false);
            yield return UntilReal("the scene " + key, () => Key == key && !GameSession.IsLoading && Player != null && G.Mode == GameMode.Playing, 60f);
            if (!Check("the edge leads to " + key, got, Key)) { got = false; yield break; }
            yield return UntilReal("the fade in", () => FadeLeft() == null, 6f);
            var s = RailSpawn.Find(spawnId);
            Check("... to where the way comes out", s != null && Flat(s.transform.position, Player.transform.position) < 2.5f, s != null ? F(Flat(s.transform.position, Player.transform.position), "0.00") + " m" : "no " + spawnId);
            if (Mathf.Abs(Time.timeScale - speed) > 0.01f) Check("the speed of time as before", false, F(Time.timeScale));
            got = true;
        }

        // ================================================================== clock: the 17:00 chime, midnight
        void SetClock(float minutes) { clockSet = true; GameState.Data.clockMinutes = minutes; Iwatsuki.IwTownClock.MarkJump(); }

        IEnumerator ChimeStep()
        {
            var town = Iwatsuki.IwTownSoundscape.Current;
            if (!audible) { Note("no sound output here: left out"); yield break; }
            if (!Check("the town has its sounds", town != null && town.Profile != null && town.Profile.chimeClip != null, Key)) yield break;
            float back = Clock;
            SetClock(17 * 60 - 0.2f);
            yield return Until("the chime at 17:00", () => town.EventPlaying && Clock >= 17 * 60 - 0.01f, 40f);
            Check("the chime plays at 17:00", got, town.Describe().Replace("\n", " | "));
            yield return Wait(3f);
            Check("... and is not cut off", town.EventPlaying, GameState.ClockText());
            SetClock(Mathf.Max(back, 17 * 60 + 5f));
        }

        IEnumerator MidnightStep()
        {
            int day = GameState.Data.DayNow; float back = Clock;
            SetClock(Mathf.Floor(back / 1440f) * 1440f + 1439.7f);
            Check("23:59 on the clock", GameState.ClockText() == "23:59" && GameState.Data.DayNow == day, GameState.ClockText());
            yield return Until("midnight", () => GameState.ClockText() == "00:00", 40f);
            yield return Wait(4f);
            Check("00:00, the next day, and the game goes on", got && GameState.Data.DayNow == day + 1 && Free, GameState.ClockText() + ", day " + day + " -> " + GameState.Data.DayNow);
            yield return PhoneUp("messages");
            Check("the phone shows the new time", Phone.clockText.text.Contains("0:0"), Phone.clockText.text);
            yield return PhoneDown();
        }
    }
}
