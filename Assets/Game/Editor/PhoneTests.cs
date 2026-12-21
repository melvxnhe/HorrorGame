// PhoneTests.cs  -  scene-free checks of the phone (Phase C, PLAN C3 / C7):
//   * the content JSON parses and every id resolves (messages: unique ids, delivery after / choice / cancelOn, attachClip, flags;
//     feed: unique ids, media files exist; places: unique ids, positions inside the map, snapped within 25 m of the walk graph);
//   * A* from P0 to the café (よたか珈琲店) is within 10 % of the walk along Route 122 (P0 -> r122 vertex 1 -> P7 -> café door);
//   * the world <-> map transform round-trips and gives the documented pixel for P7 (same formula as Tools/game/map/build_map.py);
//   * Town life M1: walking delivery (prefer walking, maxWaitSeconds), expiring choices, place triggers (file, ids, entry flag
//     and event), feed nearPlace ids, PhoneSave section migration;
//   * the messenger: a scripted Deliver updates the thread state (delivered, unread, notification event), Schedule + Tick
//     delivers after the typing time, Answer records the choice, sets its flag, schedules the follow-up and the 既読 timer;
//   * のりば (scooter rental app, Design/Scooter/BUILD_PROMPT.md 7, SC2): built by PhoneUiBuilder as the 4th app (index 3, dock of four),
//     key 4 opens it, "Service not available here" without a ShareSystem, sign-up with a wrong then a right quiz (and without the quiz
//     when the option is off), the ports list (3 core ports + the list-only station), Route sends a point destination to the map,
//     Rent only at the port, Reserve, and End ride disabled while the rental is not in a free slot.
// Prints FTF-CHECK lines; exit code 0 = no FAIL.  Run: Tools/unity/run_method.sh Game.EditorTools.PhoneTests.RunBatch
using System;
using System.Collections.Generic;
using System.IO;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static class PhoneTests
    {
        static int fails, passes;

        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK phone " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK phone exception: " + e); code = 1; }
            EditorApplication.Exit(code);
        }

        [MenuItem("Tools/Game/Phone Tests")]
        static void Menu() { Run(); }

        public static bool Run()
        {
            fails = passes = 0;
            TextAsset Load(string n) { return AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PhoneContentDir + "/" + n); }
            var msgA = Load("messages.json"); var feedA = Load("feed.json"); var placesA = Load("places.json"); var graphA = Load("walkgraph.json");
            Check("content files present", msgA != null && feedA != null && placesA != null && graphA != null,
                (msgA != null) + "/" + (feedA != null) + "/" + (placesA != null) + "/" + (graphA != null));
            if (msgA == null || feedA == null || placesA == null || graphA == null) return Finish();

            var msgs = PhoneContent.Parse<MessagesFile>(msgA);
            var feed = PhoneContent.Parse<FeedFile>(feedA);
            var places = PhoneContent.Parse<PlacesFile>(placesA);
            var gfile = PhoneContent.Parse<WalkGraphFile>(graphA);
            Check("JSON parses", msgs.threads.Length > 0 && feed.clips.Length > 0 && places.places.Length > 0 && gfile.nodes.Length > 0,
                msgs.threads.Length + " threads, " + feed.clips.Length + " clips, " + places.places.Length + " places, " + gfile.nodes.Length + " nodes, " + gfile.edges.Length + " edges");

            CheckMessages(msgs, feed);
            CheckFeed(feed);
            var graph = new WalkGraph(gfile);
            CheckPlaces(places, graph);
            CheckTransform(graph.map);
            CheckRoute(places, graph);
            CheckLayoutReadable();                                               // FR H
            CheckMessenger(msgs);
            CheckTownLife(feed);
            CheckShareApp();
            CheckMapTaxi();
            return Finish();
        }

        static bool Finish()
        {
            Debug.Log("FTF-CHECK phone summary: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        // ------------------------------------------------------------------ content ids
        static void CheckMessages(MessagesFile f, FeedFile feed)
        {
            var ids = new HashSet<string>(); var threadIds = new HashSet<string>(); int dup = 0;
            var choiceOf = new Dictionary<string, HashSet<string>>();
            foreach (var t in f.threads)
            {
                if (!threadIds.Add(t.id)) dup++;
                foreach (var m in t.messages)
                {
                    if (string.IsNullOrEmpty(m.id) || !ids.Add(m.id)) dup++;
                    var cs = new HashSet<string>(); foreach (var c in m.choices) if (!cs.Add(c.id)) dup++;
                    choiceOf[m.id] = cs;
                }
            }
            Check("messages: thread, message and choice ids unique", dup == 0, dup + " duplicates");
            var clipIds = new HashSet<string>(); foreach (var c in feed.clips) clipIds.Add(c.id);
            var bad = new List<string>();
            foreach (var t in f.threads)
                foreach (var m in t.messages)
                {
                    var d = m.delivery;
                    if (d != null && !string.IsNullOrEmpty(d.after) && d.after != "start" && !d.after.StartsWith("beat:") && !d.after.StartsWith("flag:") && !ids.Contains(d.after)) bad.Add(m.id + ".after=" + d.after);
                    if (d != null && !string.IsNullOrEmpty(d.choice) && (!choiceOf.ContainsKey(d.after ?? "") || !choiceOf[d.after].Contains(d.choice))) bad.Add(m.id + ".choice=" + d.choice);
                    if (d != null && !string.IsNullOrEmpty(d.cancelOn) && !ids.Contains(d.cancelOn)) bad.Add(m.id + ".cancelOn=" + d.cancelOn);
                    if (!string.IsNullOrEmpty(m.attachClip) && !clipIds.Contains(m.attachClip)) bad.Add(m.id + ".attachClip=" + m.attachClip);
                    if (m.from != "me" && m.from != "them") bad.Add(m.id + ".from=" + m.from);
                    if (m.HasChoices && m.from == "me") bad.Add(m.id + " choices on an outgoing message");
                    foreach (var c in m.choices) if (string.IsNullOrEmpty(c.replyText) && string.IsNullOrEmpty(c.text)) bad.Add(m.id + "." + c.id + " empty");
                }
            Check("messages: references resolve (after, choice, cancelOn, attachClip)", bad.Count == 0, bad.Count == 0 ? "all" : string.Join(", ", bad));
        }

        static void CheckFeed(FeedFile f)
        {
            var ids = new HashSet<string>(); int dup = 0; var missing = new List<string>();
            foreach (var c in f.clips)
            {
                if (!ids.Add(c.id)) dup++;
                if (c.media == null || !File.Exists("Assets/Game/" + c.media.path)) missing.Add(c.id);
            }
            Check("feed: clip ids unique", dup == 0, dup);
            Check("feed: media files exist", missing.Count == 0, missing.Count == 0 ? f.clips.Length + " files" : string.Join(", ", missing));
        }

        static void CheckPlaces(PlacesFile f, WalkGraph g)
        {
            var ids = new HashSet<string>(); int dup = 0; var far = new List<string>(); var outside = new List<string>();
            foreach (var p in f.places)
            {
                if (!ids.Add(p.id)) dup++;
                var px = g.map.ToPixel(p.Pos);
                if (px.x < 0 || px.y < 0 || px.x > g.map.width || px.y > g.map.height) outside.Add(p.id);
                var s = g.SnapTo(p.RouteTarget);
                if (s.distance > 25f) far.Add(p.id + " " + s.distance.ToString("0.0") + " m");
            }
            Check("places: ids unique", dup == 0, dup);
            Check("places: inside the map picture", outside.Count == 0, outside.Count == 0 ? "all" : string.Join(", ", outside));
            Check("places: route targets within 25 m of the walk graph", far.Count == 0, far.Count == 0 ? "all" : string.Join(", ", far));
            foreach (var need in new[] { "cafe", "station", "home", "shrine", "museum", "bell", "konbini" })
                if (!ids.Contains(need)) Check("places: has " + need, false, "missing");
        }

        // ------------------------------------------------------------------ map transform (build_map.py MapTransform)
        static void CheckTransform(MapTransform m)
        {
            Check("map: transform valid", m.Valid && m.ppm == 4f, "ppm " + m.ppm + ", " + m.width + "x" + m.height);
            float maxErr = 0f;
            var rnd = new System.Random(7);
            for (int i = 0; i < 200; i++)
            {
                var w = new Vector2(Mathf.Lerp(m.x0, m.x1, (float)rnd.NextDouble()), Mathf.Lerp(m.z0, m.z1, (float)rnd.NextDouble()));
                maxErr = Mathf.Max(maxErr, (m.ToWorld(m.ToPixel(w)) - w).magnitude);
            }
            Check("map: world -> pixel -> world round trip", maxErr < 1e-3f, maxErr.ToString("0.000000") + " m");
            var p7 = m.ToPixel(new Vector2(229f, -43f));
            var want = new Vector2((229f - m.x0) * m.ppm, (m.z1 + 43f) * m.ppm);
            Check("map: P7 pixel = ((229 - x0) * 4, (z1 + 43) * 4)", (p7 - want).magnitude < 1e-3f, p7 + " vs " + want);
            var uv = m.ToUv(new Vector2(m.x0, m.z1)); var corner = m.ToPixel(new Vector2(m.x0, m.z1));
            Check("map: top-left corner = pixel (0, 0), uv (0, 1)", corner.magnitude < 1e-3f && Mathf.Abs(uv.x) < 1e-5f && Mathf.Abs(uv.y - 1f) < 1e-5f, corner + " " + uv);
            Check("map: picture size = extent * ppm", Mathf.Abs((m.x1 - m.x0) * m.ppm - m.width) < 1f && Mathf.Abs((m.z1 - m.z0) * m.ppm - m.height) < 1f, m.width + "x" + m.height);
        }

        // ------------------------------------------------------------------ route
        static void CheckRoute(PlacesFile f, WalkGraph g)
        {
            PlaceDef cafe = null; foreach (var p in f.places) if (p.id == "cafe") cafe = p;
            if (cafe == null) { Check("route: café place present", false, "no 'cafe' in places.json"); return; }
            Vector2 p0 = Vector2.zero, v1 = new Vector2(0.45f, 2.37f), p7 = new Vector2(229f, -43f);   // fallback = layout values 2026-12-11
            try
            {
                var lay = IwLayout.Load();
                foreach (var r in lay.roads) if (r.id == "r122" && r.polyline != null && r.polyline.Count >= 3) { v1 = r.polyline[1]; p7 = r.polyline[2]; }
            }
            catch (Exception e) { Debug.LogWarning("FTF-CHECK WARN phone layout not readable, fallback reference points: " + e.Message); }
            float reference = (v1 - p0).magnitude + (p7 - v1).magnitude + (cafe.RouteTarget - p7).magnitude;
            var path = new List<Vector2>(); var kinds = new List<string>();
            float len = g.FindRoute(p0, cafe.RouteTarget, path, kinds);
            Check("route: A* P0 -> café found", len > 0f && path.Count >= 2, len.ToString("0.0") + " m, " + path.Count + " points");
            Check("route: within 10 % of the walk along Route 122", len > 0f && Mathf.Abs(len - reference) / reference < 0.10f, len.ToString("0.0") + " m vs " + reference.ToString("0.0") + " m");
            Check("route: polyline length matches", len > 0f && Mathf.Abs(RouteGuide.Length(path) - len) < 0.5f, RouteGuide.Length(path).ToString("0.0"));
            Check("route: remaining text", RouteGuide.RemainingText(240f) == "240 m · 3 min walk", RouteGuide.RemainingText(240f));
            string turn = RouteGuide.NextTurn(path, kinds, 0f, cafe.Label);
            Check("route: next-turn text in English", !string.IsNullOrEmpty(turn), turn);
            // a second call reuses the buffers and gives the same answer
            float len2 = g.FindRoute(p0, cafe.RouteTarget, path, kinds);
            Check("route: repeatable", Mathf.Abs(len2 - len) < 1e-3f, len2.ToString("0.0"));
        }

        // ------------------------------------------------------------------ messenger
        static void CheckMessenger(MessagesFile f)
        {
            var oldData = GameState.Data;
            try
            {
                GameState.Adopt(new SaveData());
                var save = new PhoneSave();
                var model = new MessengerModel(f, save);
                int delivered = 0, silent = 0, answered = 0;
                model.Delivered += (t, m, s) => { if (s) silent++; else delivered++; };
                model.Answered += (t, m, c) => answered++;
                model.StartIfFresh();
                int history = 0; foreach (var t in f.threads) foreach (var m in t.messages) if (m.history) history++;
                Check("messenger: history delivered silently at start", silent == history && model.TotalUnread() == 0, silent + "/" + history + ", unread " + model.TotalUnread());
                Check("messenger: start messages scheduled", save.pending.Count > 0, save.pending.Count + " pending");

                // scripted delivery: tencho_04 (back-door code) now
                MsgThread th = null; Msg target = null;
                foreach (var t in f.threads) foreach (var m in t.messages) if (target == null && m.Incoming && !m.history && !string.IsNullOrEmpty(m.deliverFlag)) { th = t; target = m; }
                if (target == null) foreach (var t in f.threads) foreach (var m in t.messages) if (target == null && m.Incoming && !m.history) { th = t; target = m; }
                if (target == null) { Check("messenger: a deliverable message exists", false, "none"); return; }
                int before = model.UnreadCount(th.id);
                bool ok = model.Deliver(th.id, target.id);
                Check("messenger: Deliver updates the thread", ok && model.IsDelivered(target.id) && model.UnreadCount(th.id) == before + 1 && delivered >= 1,
                    target.id + " delivered=" + model.IsDelivered(target.id) + ", unread " + before + " -> " + model.UnreadCount(th.id));
                if (!string.IsNullOrEmpty(target.deliverFlag)) Check("messenger: deliverFlag set", GameState.Flag(target.deliverFlag) == 1, target.deliverFlag);
                Check("messenger: Deliver twice is refused", !model.Deliver(th.id, target.id), "second call false");
                model.MarkThreadRead(th.id);
                Check("messenger: MarkThreadRead clears unread", model.UnreadCount(th.id) == 0, model.UnreadCount(th.id));

                // Schedule + Tick: arrives after delay + typing time
                Msg later = null; MsgThread lth = null;
                foreach (var t in f.threads) foreach (var m in t.messages) if (later == null && m.Incoming && !m.history && !model.IsDelivered(m.id) && !model.IsPending(m.id)) { later = m; lth = t; }
                if (later != null)
                {
                    float typing = MessengerModel.TypingSeconds(later.text);
                    model.Schedule(lth.id, later.id, 1f);
                    model.Tick(1f + typing - 0.05f);
                    bool notYet = !model.IsDelivered(later.id) && model.TypingIn(lth.id);
                    model.Tick(0.1f);
                    Check("messenger: Schedule + Tick delivers after delay + typing (" + typing.ToString("0.00") + " s)", notYet && model.IsDelivered(later.id), later.id);
                }

                // answer a message with choices
                Msg q = null; MsgThread qt = null;
                foreach (var t in f.threads) foreach (var m in t.messages) if (q == null && m.HasChoices) { q = m; qt = t; }
                if (q != null)
                {
                    model.Deliver(qt.id, q.id);
                    var c = q.choices[0];
                    int pendingBefore = save.pending.Count;
                    bool a = model.Answer(qt.id, q.id, c.id);
                    Check("messenger: Answer records the choice", a && model.AnswerOf(q.id) == c.id && answered == 1, q.id + " -> " + model.AnswerOf(q.id));
                    if (!string.IsNullOrEmpty(c.setFlag)) Check("messenger: choice flag set", GameState.Flag(c.setFlag) == 1, c.setFlag);
                    Check("messenger: 既読 timer / follow-ups scheduled", !qt.readsReplies || save.pending.Count > pendingBefore, pendingBefore + " -> " + save.pending.Count);
                    model.Tick(Mathf.Max(0f, qt.readDelay) + 0.1f);
                    Check("messenger: 既読 after readDelay", !qt.readsReplies || model.SeenByContact(qt.id, q.id), qt.readDelay + " s");
                    Check("messenger: second answer refused", !model.Answer(qt.id, q.id, c.id), "false");
                }
                // save round trip of the phone section
                var json = JsonUtility.ToJson(save);
                var back = JsonUtility.FromJson<PhoneSave>(json);
                Check("messenger: phone save JSON round trip", JsonUtility.ToJson(back) == json, json.Length + " chars");
            }
            finally { GameState.Adopt(oldData); }
        }

        // ------------------------------------------------------------------ Town life M1 (Design/TownLife/BUILD_PROMPT.md 5.4)
        static void CheckTownLife(FeedFile feed)
        {
            var oldData = GameState.Data;
            try
            {
                GameState.Adopt(new SaveData());
                // a synthetic thread: w (prefer walking, max 10 s), q (choices, expires after 5 s), e (follow-up to the silence)
                var f = new MessagesFile { threads = new[] { new MsgThread { id = "t", contact = "T", messages = new[] {
                    new Msg { id = "w", text = "hi", delivery = new MsgDelivery { after = "start", delaySeconds = 1f, prefer = "walking", maxWaitSeconds = 10f } },
                    new Msg { id = "q", text = "ok?", expiresAfter = 5f, choices = new[] { new MsgChoice { id = "y", text = "Yes", replyText = "Yes" } } },
                    new Msg { id = "e", text = "never mind", delivery = new MsgDelivery { after = "q", choice = MessengerModel.ExpiredChoice, delaySeconds = 0.5f } } } } } };
                var save = new PhoneSave();
                var m = new MessengerModel(f, save);
                m.StartIfFresh();
                float typing = MessengerModel.TypingSeconds("hi");
                m.WalkingOutdoors = false;
                for (int i = 0; i < 40; i++) m.Tick(0.1f);                                   // 4 s standing still
                Check("TL walking delivery: held while the player stands (4 s)", !m.IsDelivered("w") && !m.TypingIn("t"), "pending " + save.pending.Count + ", held " + (save.pending.Count > 0 ? save.pending[0].heldSeconds.ToString("0.0") : "-"));
                m.WalkingOutdoors = true;
                for (int i = 0; i < Mathf.CeilToInt((typing + 0.2f) / 0.1f); i++) m.Tick(0.1f);
                Check("TL walking delivery: arrives after the typing time once walking", m.IsDelivered("w"), "typing " + typing.ToString("0.00") + " s");
                var save2 = new PhoneSave(); var m2 = new MessengerModel(f, save2); m2.StartIfFresh(); m2.WalkingOutdoors = false;
                for (int i = 0; i < 130; i++) m2.Tick(0.1f);                                  // 13 s > 1 + maxWait 10 + typing
                Check("TL walking delivery: maxWaitSeconds ends the hold", m2.IsDelivered("w"), "13 s standing");

                m.Deliver("t", "q");
                Check("TL expiry: choice open after delivery", m.OpenChoice("t") != null, "q");
                m.Tick(5.1f);
                Check("TL expiry: the reply clock waits until the question was seen (review M5)", m.OpenChoice("t") != null && !m.IsExpired("q"), "answer " + m.AnswerOf("q"));
                m.MarkThreadRead("t");
                m.Tick(5.1f);
                Check("TL expiry: choices lapse after expiresAfter", m.OpenChoice("t") == null && m.IsExpired("q") && !m.Answer("t", "q", "y"), "answer " + m.AnswerOf("q"));
                m.Tick(0.5f + MessengerModel.TypingSeconds("never mind") + 0.1f);
                Check("TL expiry: the 'expired' follow-up arrives", m.IsDelivered("e"), "e");

                // place triggers
                var ta = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Game/Resources/place_triggers.json");
                var pf = PhoneContent.Parse<PlaceTriggerFile>(ta);
                var want = new[] { "crossing_p6", "cafe", "mound", "konbini", "plaza_p8" };
                var have = new HashSet<string>(); foreach (var p in pf.places) if (p != null) have.Add(p.id);
                var missing = new List<string>(); foreach (var w in want) if (!have.Contains(w)) missing.Add(w);
                Check("TL place triggers: file has the seeded real places", ta != null && missing.Count == 0, ta == null ? "no file" : missing.Count == 0 ? pf.places.Length + " places" : "missing " + string.Join(",", missing));
                var pt = new PlaceTriggers(pf); string entered = null; int enters = 0;
                pt.Entered += id => { entered = id; enters++; };
                var cafe = pt.Find("cafe");
                if (cafe != null)
                {
                    pt.Check(new Vector2(cafe.x + 200f, cafe.z), 0f, null);
                    pt.Check(new Vector2(cafe.x, cafe.z), 0f, null);
                    Check("TL place triggers: entry sets visited.cafe and raises Entered", GameState.Flag("visited.cafe") == 1 && entered == "cafe", "flag " + GameState.Flag("visited.cafe") + ", " + entered);
                    pt.Check(new Vector2(cafe.x + 1f, cafe.z), 0f, null);
                    Check("TL place triggers: staying inside is one entry", enters == 1, enters + " entries");
                }
                var badNear = new List<string>();
                foreach (var c in feed.clips) if (c != null && !string.IsNullOrEmpty(c.nearPlace) && !have.Contains(c.nearPlace)) badNear.Add(c.id + "->" + c.nearPlace);
                Check("TL feed: nearPlace ids are place triggers", badNear.Count == 0, badNear.Count == 0 ? "ok" : string.Join(", ", badNear));

                // PhoneSave section migration: an old file (no version, no heldSeconds) lifts to the current version
                var old = JsonUtility.FromJson<SaveData>("{\"saveVersion\":1,\"phone\":{\"battery\":50,\"pending\":[{\"threadId\":\"t\",\"messageId\":\"w\",\"delaySeconds\":2.0}]}}");
                var lifted = SaveSystem.Migrate(old);
                Check("TL save: old phone section migrates (version " + PhoneSave.CurrentVersion + ", heldSeconds 0)", lifted != null && lifted.phone.version == PhoneSave.CurrentVersion && lifted.phone.pending.Count == 1 && lifted.phone.pending[0].heldSeconds == 0f && lifted.phone.battery == 50,
                    lifted != null ? "v" + lifted.phone.version : "null");
                save.pending.Add(new PendingMessage { threadId = "t", messageId = "x", delaySeconds = 1f, heldSeconds = 3.5f });
                var back = JsonUtility.FromJson<PhoneSave>(JsonUtility.ToJson(save));
                Check("TL save: held time round-trips", back.pending.Count > 0 && Mathf.Approximately(back.pending[back.pending.Count - 1].heldSeconds, 3.5f), back.pending.Count);
            }
            finally { GameState.Adopt(oldData); }
        }

        // ------------------------------------------------------------------ のりば app (Design/Scooter/BUILD_PROMPT.md 7, SC2)
        static bool HasBinding(UnityEngine.InputSystem.InputAction a, string path)
        {
            if (a == null) return false;
            foreach (var b in a.bindings) if (string.Equals(b.path, path, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        static void CheckShareApp()
        {
            var oldData = GameState.Data;
            bool quiz0 = GameSettings.Current.shareQuiz, req0 = ShareModel.QuizRequired;
            GameObject phoneGo = null, shareGo = null;
            try
            {
                GameState.Adopt(new SaveData());
                GameSettings.Current.shareQuiz = true;
                var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.ShareJsonPath);
                var content = ShareContent.Load(ta != null ? ta.text : null);
                phoneGo = new GameObject("ShareAppTestPhone");
                var pc = phoneGo.AddComponent<PhoneController>();
                PhoneUiBuilder.Build(pc);
                var app = pc.apps != null && pc.apps.Length > 3 ? pc.apps[3] as ShareApp : null;
                Check("share app: built as the 4th app (index 3, id share, label " + content.appLabel + ")",
                    pc.apps.Length == 4 && app != null && app.appId == ShareApp.AppId && app.displayName == content.appLabel, pc.apps.Length + " apps");
                bool dock = pc.dockButtons.Length == 4 && pc.dockIcons.Length == 4;
                float gap = 0f; bool even = dock;
                for (int i = 0; dock && i < 4; i++)
                {
                    float x = ((RectTransform)pc.dockButtons[i].transform).anchoredPosition.x;
                    if (i == 1) gap = x - ((RectTransform)pc.dockButtons[0].transform).anchoredPosition.x;
                    if (i > 0 && Mathf.Abs(x - ((RectTransform)pc.dockButtons[i - 1].transform).anchoredPosition.x - gap) > 0.01f) even = false;
                }
                var letter = dock ? pc.dockButtons[3].GetComponentInChildren<TMPro.TextMeshProUGUI>(true) : null;
                Check("share app: dock of four icons, evenly spaced, N lettermark", dock && even && gap > 60f && letter != null && letter.text == content.appLetter,
                    "gap " + gap.ToString("0.0") + ", letter " + (letter != null ? letter.text : "-"));
                if (app == null) return;
                var map = pc.FindApp("map") as MapApp;
                if (map != null) map.Init(pc);
                app.Init(pc);

                GameInput.Ensure();
                bool key4 = HasBinding(GameInput.App4, "<Keyboard>/4");
                bool opened = pc.OpenAppAt(3) && pc.CurrentApp == app && GameState.Data.phone.lastApp == ShareApp.AppId;
                Check("share app: key 4 (App4 on <Keyboard>/4) switches to it (OpenAppAt(3))", key4 && opened, key4 + "/" + opened);

                app.Bind(null);
                Check("share app: no ShareSystem -> 'Service not available here'", app.Page == ShareAppPage.Unavailable && app.pageUnavailable.gameObject.activeSelf
                    && app.unavailableText.text == "Service not available here", app.Page);

                shareGo = new GameObject("ShareAppTestService");
                var sys = shareGo.AddComponent<ShareSystem>();
                sys.Init(content);
                var m = sys.Model;
                app.Bind(sys);
                Check("share app: sign-up first (age confirmation)", app.Page == ShareAppPage.SignUp && app.SignUpStep == ShareSignUpStep.Age && app.ageGroup.gameObject.activeSelf, app.Page + "/" + app.SignUpStep);
                app.ConfirmAge();
                int n = content.quiz.Count;
                Check("share app: the age tap starts the " + n + "-question quiz, one question per screen", app.SignUpStep == ShareSignUpStep.Quiz && n == 6
                    && app.quizProgress.text == "Question 1 of " + n && app.quizQuestion.text == content.quiz[0].q && app.answerTexts[2].text == content.quiz[0].a[2], app.quizProgress.text);
                for (int i = 0; i < n; i++) { var q = content.quiz[i]; app.Answer(i == 1 || i == 4 ? (q.correct + 1) % q.a.Length : q.correct); }
                Check("share app: a wrong set shows which were wrong and does not sign up", app.SignUpStep == ShareSignUpStep.Result && app.WrongCount == 2 && !m.SignedUp
                    && app.resultBody.text.Contains("2, 5") && app.retryButton.gameObject.activeInHierarchy, app.resultBody.text);
                app.RetryQuiz();
                Check("share app: retry starts again at question 1", app.SignUpStep == ShareSignUpStep.Quiz && app.QuizIndex == 0, app.QuizIndex);
                for (int i = 0; i < n; i++) app.Answer(content.quiz[i].correct);
                Check("share app: all answers right -> signed up (quiz passed), ports page", m.SignedUp && m.Data.quizPassed && app.Page == ShareAppPage.Ports, app.Page);

                int rows = 0, core = 0; for (int i = 0; i < app.portRows.Length; i++) if (app.portRows[i].gameObject.activeSelf) rows++;
                foreach (var d in content.ports) if (!d.listOnly) core++;
                int si = content.PortIndex("port_station");
                Check("share app: ports list shows the 3 core ports + the station", rows == 4 && core == 3 && si >= 0 && app.portRowName[si].text == content.Port("port_station").label, rows + " rows, " + core + " core");
                Check("share app: the station row is full with 0 scooters", si >= 0 && app.portRowInfo[si].text.Contains("Full") && app.portRowInfo[si].text.Contains("0 scooters"), si >= 0 ? app.portRowInfo[si].text : "-");
                int ai = content.PortIndex("port_a");
                Check("share app: a core row has free scooters, free slots and battery bars", ai >= 0 && app.portRowInfo[ai].text.Contains("3 free") && app.portRowInfo[ai].text.Contains("1 free slot")
                    && app.portRowBars[ai].text.Contains("■"), ai >= 0 ? app.portRowInfo[ai].text + " | " + app.portRowBars[ai].text : "-");

                var pb = content.Port("port_b");
                app.SelectPort("port_b");
                Check("share app: selecting a port opens its page", app.Page == ShareAppPage.Port && app.SelectedPort == "port_b" && app.portName.text.Contains(pb.label), app.portName.text);
                app.RouteTo("port_b");
                Check("share app: Route sends a point destination to the map and switches to it", map != null && map.HasPointDestination && (map.DestinationXZ - new Vector2(pb.x, pb.z)).sqrMagnitude < 1e-4f
                    && map.DestinationLabel.Contains(pb.label) && pc.CurrentApp == map && GameState.Data.phone.destinationId == "", map != null ? map.DestinationLabel : "no map");
                if (map != null) { map.SetDestination(null); Check("map: SetDestination(null) still clears a point destination", !map.HasDestination, map.DestinationLabel); }
                CheckStationRoute(app, map, pc);                                             // ---- FR C
                pc.OpenAppAt(3);
                Check("share app: Rent only within portRadius ('Go to the port' away from it)", !app.AtPort("port_b") && !app.RentEnabled && app.rentLabel.text == "Go to the port", app.rentLabel.text);
                var best = app.BestVehicle("port_b");
                bool reserved = app.ReserveAt("port_b");
                Check("share app: Reserve holds the best-battery free scooter and shows the minutes left", reserved && best != null && m.Data.reservedVehicle == best.id
                    && app.portStatus.text.Contains("min left"), (best != null ? best.id : "-") + ": " + app.portStatus.text);

                var r = sys.RentFromApp(best != null ? best.id : "");
                app.Refresh();
                Check("share app: a rental shows the ride page (minutes, fare, battery)", r == ShareRentResult.Ok && app.Page == ShareAppPage.Ride && app.rideMinutes.text == "0 min"
                    && app.rideFare.text.StartsWith("¥" + content.fareYen) && app.rideBattery.text.StartsWith("Battery "), r + " " + app.rideFare.text);
                app.EndRide();
                Check("share app: End ride disabled without a free slot (hint shown)", !sys.CanReturnNow && !app.EndRideEnabled && app.Page == ShareAppPage.Ride
                    && app.rideHint.gameObject.activeSelf && app.rideHint.text == "Park in a free slot at a port", app.rideHint.text);

                m.NewGame();
                GameSettings.Current.shareQuiz = false; ShareModel.QuizRequired = false;
                app.Rebind(); app.Refresh();
                bool atAge = app.Page == ShareAppPage.SignUp && app.SignUpStep == ShareSignUpStep.Age;
                app.ConfirmAge();
                Check("share app: quiz option off -> the age tap signs up without the quiz", atAge && m.SignedUp && !m.Data.quizPassed && app.Page == ShareAppPage.Ports, app.Page);
            }
            catch (Exception e) { Check("share app: no exception", false, e.ToString()); }
            finally
            {
                if (shareGo != null) UnityEngine.Object.DestroyImmediate(shareGo);
                if (phoneGo != null) UnityEngine.Object.DestroyImmediate(phoneGo);
                GameSettings.Current.shareQuiz = quiz0; ShareModel.QuizRequired = req0;
                GameState.Adopt(oldData);
            }
        }

        // ---- FR H
        /// <summary>15-12: CheckRoute falls back to fixed points when the layout cannot be read; that is a failure, not a warning.</summary>
        static void CheckLayoutReadable()
        {
            string d = "no road r122"; bool ok = false;
            try { foreach (var r in IwLayout.Load().roads) if (r.id == "r122" && r.polyline != null) { d = r.polyline.Count + " points"; ok = r.polyline.Count >= 3; } }
            catch (Exception e) { d = e.Message; }
            Check("route: the reference walk comes from the layout (Route 122)", ok, d);
        }

        // ---- FR C
        /// <summary>のりば app: Route on the station row names the map's own place; a bare point out there has no walking route (03-6).</summary>
        static void CheckStationRoute(ShareApp app, MapApp map, PhoneController pc)
        {
            if (map == null) return;
            var set = typeof(PhoneController).GetProperty("Places").GetSetMethod(true); var old = pc.Places;
            set.Invoke(pc, new object[] { PhoneContent.Parse<PlacesFile>(AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath)) });
            app.RouteTo("port_station");
            Check("share app: Route on the station row goes to the map's station place", !map.HasPointDestination && GameState.Data.phone.destinationId == "station" && pc.CurrentApp == map,
                "'" + GameState.Data.phone.destinationId + "', " + map.DestinationLabel);
            map.SetDestination(null);
            set.Invoke(pc, new object[] { old });
        }
        // ---- end FR C

        // ---- FR D
        // the map's taxi button and the green pin (Design/FullReview 05-4, 05-V1; FR-41, FR-42): the real places and walk graph, the phone as
        // PhoneUiBuilder makes it, a TaxiDirector whose phase is set by hand (the taxi itself: TransitGameTests)
        static void CheckMapTaxi()
        {
            const System.Reflection.BindingFlags Any = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public;
            var oldData = GameState.Data;
            GameObject phoneGo = null, taxiGo = null, camGo = null;
            var cur = typeof(TaxiDirector).GetProperty("Current", Any); var oldTaxi = TaxiDirector.Current;
            try
            {
                GameState.Adopt(new SaveData());
                TextAsset Load(string n) { return AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PhoneContentDir + "/" + n); }
                var places = PhoneContent.Parse<PlacesFile>(Load("places.json"));
                camGo = new GameObject("MapTaxiCamera") { tag = "MainCamera" }; camGo.AddComponent<Camera>();
                camGo.transform.position = new Vector3(278f, 1.6f, -2f);                    // the last bus lets the player out near here
                phoneGo = new GameObject("MapTaxiPhone");
                var pc = phoneGo.AddComponent<PhoneController>();
                PhoneUiBuilder.Build(pc);
                typeof(PhoneController).GetProperty("Graph", Any).SetValue(pc, new WalkGraph(PhoneContent.Parse<WalkGraphFile>(Load("walkgraph.json"))));
                typeof(PhoneController).GetProperty("Places", Any).SetValue(pc, places);
                var map = pc.FindApp("map") as MapApp;
                taxiGo = new GameObject("MapTaxiDirector");
                var taxi = taxiGo.AddComponent<TaxiDirector>();
                taxi.SetPlacesForTests(places); taxi.EnsureInit();
                void Set(string field, object v) { typeof(TaxiDirector).GetField(field, Any).SetValue(taxi, v); }
                if (map == null || map.taxiButton == null) { Check("map taxi: the map app has its button", false, map != null); return; }
                map.Init(pc);
                var b = map.taxiButton;
                bool Offered() { map.Tick(0.02f, true); return b.gameObject.activeSelf; }

                map.SetDestinationPoint(new Vector2(143f, -30f), "Somewhere"); bool point = Offered();
                map.SetDestination("bell"); bool bell = Offered();
                map.SetDestination(null); bool none = Offered();
                map.SetDestination("bus_museum"); bool busStop = Offered();
                map.SetDestination("station"); taxi.stationEnabled = false; bool noStation = Offered(); taxi.stationEnabled = true; bool station = Offered();
                map.SetDestination("home"); bool home = Offered();
                Check("map taxi: the button is there for a place taxis drive to, the station by its switch, and not for a bare point, the bell, a bus stop (its strip) or nothing",
                      home && station && !noStation && !point && !bell && !none && !busStop && map.taxiText.text == MapApp.TaxiCall && b.interactable,
                      "home " + home + ", station " + station + "/" + noStation + ", point " + point + ", bell " + bell + ", none " + none + ", bus " + busStop + ", \"" + map.taxiText.text + "\"");

                // on its way: the wait in minutes, then no number, and a press calls it off (not the second half of a double press)
                Set("phase", TaxiPhase.Called); Set("called", true); Set("callWait", 1.6f); Set("callElapsed", 0f);
                map.Tick(0.02f, true); string two = map.taxiText.text;
                Set("callElapsed", 0.9f); map.Tick(0.02f, true); string one = map.taxiText.text;
                map.SetDestination(null); bool stays = Offered() && b.interactable;          // the taxi can be called off without a destination
                Set("phase", TaxiPhase.Approaching); map.Tick(0.02f, true); string coming = map.taxiText.text;
                Set("phase", TaxiPhase.Called);
                var calledAt = typeof(MapApp).GetField("taxiCalledAt", Any);
                calledAt.SetValue(map, Time.unscaledTime); string twice = map.CallTaxi(); bool kept = taxi.Phase == TaxiPhase.Called;
                calledAt.SetValue(map, Time.unscaledTime - 5f); string off = map.CallTaxi();
                Check("map taxi: \"Taxi in 2 min\", \"in 1 min\", \"coming\", each with Cancel; a press calls it off, a double press does not",
                      two == "Taxi in 2 min · Cancel" && one == "Taxi in 1 min · Cancel" && coming == MapApp.TaxiComing && stays && twice != null && kept && off == null && taxi.Phase == TaxiPhase.Idle,
                      two + " / " + one + " / " + coming + ", stays " + stays + ", twice " + twice + ", off " + (off ?? "ok") + ", " + taxi.Phase);
                bool fits = map.taxiText.GetPreferredValues(two).x <= 196f && map.taxiText.GetPreferredValues(MapApp.TaxiComing).x <= 196f;
                Check("map taxi: both lines fit the wider button (212 less its margins)", fits, map.taxiText.GetPreferredValues(two).x.ToString("0"));

                // where it stops: green pin and route from the moment it is sent until the player sits in it, also with the phone in hand
                var stop = new Vector3(286f, 0f, -4f);
                map.Tick(0.02f, false); bool before = map.TaxiPinShown;
                Set("ride", new Iwatsuki.IwRide()); Set("pickupPoint", stop); Set("phase", TaxiPhase.Approaching);
                map.Tick(0.02f, false); bool shown = map.TaxiPinShown; int corners = map.TaxiPath.Count;
                Set("phase", TaxiPhase.AtPickup); map.Tick(0.02f, true); bool here = map.TaxiPinShown && map.taxiText.text == MapApp.TaxiHere && !b.interactable;
                Set("phase", TaxiPhase.Choosing); map.Tick(0.02f, true); bool after = map.TaxiPinShown || b.gameObject.activeSelf;
                Set("phase", TaxiPhase.Approaching); map.Tick(0.02f, false); bool again = map.TaxiPinShown;
                Set("ride", null); Set("phase", TaxiPhase.Idle); map.Tick(0.02f, false); bool gone = !map.TaxiPinShown;
                Check("map taxi: a green pin and a walking route to the taxi's stop while it comes and waits, gone once the player sits in it or it is off",
                      !before && shown && corners >= 2 && here && !after && again && gone, before + " " + shown + " " + corners + " corners, here " + here + ", after " + after + ", again " + again + ", gone " + gone);
            }
            catch (Exception e) { Check("map taxi: no exception", false, e.ToString()); }
            finally
            {
                cur.GetSetMethod(true).Invoke(null, new object[] { oldTaxi });
                if (taxiGo != null) UnityEngine.Object.DestroyImmediate(taxiGo);
                if (phoneGo != null) UnityEngine.Object.DestroyImmediate(phoneGo);
                if (camGo != null) UnityEngine.Object.DestroyImmediate(camGo);
                GameState.Adopt(oldData);
            }
        }
    }
}
