// MessengerModel.cs  -  the state machine of the messenger ことづて (Kotozute) without any UI (PLAN C3, RP R2), so it can be
// tested in an editor batch (Game.EditorTools.PhoneTests). The live state IS the save section GameState.Data.phone
// (PhoneSave: per thread the delivered ids, read ids, answers; the pending list with remaining seconds), so saving needs no
// copy step and a loaded save resumes timers where they were.
// Conventions inside ThreadSave (SaveData.cs is the lead's; no schema change needed):
//   delivered  message ids in arrival order; the player's reply to message X is the token "re:X" at the moment it was sent
//   read       incoming ids the player has seen; "seen:X" = the contact has read the player's reply to X (既読)
//   pending    PendingMessage.messageId = a message id (delay includes its typing time) or "seen:X" (read-mark timer)
//   threads    in the order of their last activity (a delivery or a reply moves the thread to the end; DECISIONS FR-104)
// Typing indicator (RP R2 [P]): an incoming message is "being typed" during the last clamp(0.8 + 0.035 * chars, 1, 4) s of its delay.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public sealed class MessengerModel
    {
        public const string ReplyPrefix = "re:", SeenPrefix = "seen:", ExpirePrefix = "exp:", ExpiredChoice = "expired";
        /// <summary>Town life M1: the player has walked outdoors for 5 s at more than 0.5 m/s (set every frame by PhoneController).
        /// A delivery.prefer = "walking" message waits for it before its typing time starts.</summary>
        public bool WalkingOutdoors { get; set; }

        public MessagesFile File { get; private set; }
        public PhoneSave Save { get; private set; }

        /// <summary>(threadId, message) when an incoming or scripted message arrives; silent = history at the start.</summary>
        public event Action<string, Msg, bool> Delivered;
        /// <summary>(threadId, messageId, choiceId) when the player sent a reply (PLAN C3 MessageAnswered).</summary>
        public event Action<string, string, string> Answered;
        /// <summary>Anything visible changed (delivery, read, typing start, seen mark).</summary>
        public event Action Changed;

        readonly Dictionary<string, MsgThread> threads = new Dictionary<string, MsgThread>();
        readonly Dictionary<string, MsgThread> threadOfMsg = new Dictionary<string, MsgThread>();
        readonly Dictionary<string, Msg> msgs = new Dictionary<string, Msg>();
        readonly List<PendingMessage> due = new List<PendingMessage>(8);

        public MessengerModel(MessagesFile file, PhoneSave save)
        {
            File = file ?? new MessagesFile();
            foreach (var t in File.threads)
            {
                if (t == null || string.IsNullOrEmpty(t.id)) continue;
                threads[t.id] = t;
                foreach (var m in t.messages) if (m != null && !string.IsNullOrEmpty(m.id)) { msgs[m.id] = m; threadOfMsg[m.id] = t; }
            }
            Bind(save);
        }

        public void Bind(PhoneSave save) { Save = save ?? new PhoneSave(); }

        public static float TypingSeconds(string text) { return Mathf.Clamp(0.8f + 0.035f * (text != null ? text.Length : 0), 1f, 4f); }

        // ------------------------------------------------------------------ lookups
        public MsgThread Thread(string id) { MsgThread t; return id != null && threads.TryGetValue(id, out t) ? t : null; }
        public Msg Message(string id) { Msg m; return id != null && msgs.TryGetValue(id, out m) ? m : null; }
        public string ThreadOf(string msgId) { MsgThread t; return msgId != null && threadOfMsg.TryGetValue(msgId, out t) ? t.id : null; }

        public ThreadSave State(string threadId, bool create)
        {
            var list = Save.threads;
            for (int i = 0; i < list.Count; i++) if (list[i].threadId == threadId) return list[i];
            if (!create) return null;
            var ts = new ThreadSave { threadId = threadId };
            list.Add(ts);
            return ts;
        }

        public bool IsDelivered(string msgId)
        {
            var tid = ThreadOf(msgId); var ts = tid != null ? State(tid, false) : null;
            return ts != null && ts.delivered.Contains(msgId);
        }

        public string AnswerOf(string msgId)
        {
            var tid = ThreadOf(msgId); var ts = tid != null ? State(tid, false) : null;
            if (ts == null) return null;
            for (int i = 0; i < ts.answers.Count; i++) if (ts.answers[i].messageId == msgId) return ts.answers[i].choiceId;
            return null;
        }
        public bool IsAnswered(string msgId) { return AnswerOf(msgId) != null; }

        public bool IsPending(string msgId)
        {
            var p = Save.pending;
            for (int i = 0; i < p.Count; i++) if (p[i].messageId == msgId) return true;
            return false;
        }

        public int UnreadCount(string threadId)
        {
            var ts = State(threadId, false); if (ts == null) return 0;
            int n = 0;
            for (int i = 0; i < ts.delivered.Count; i++)
            {
                var id = ts.delivered[i];
                if (id.StartsWith(ReplyPrefix, StringComparison.Ordinal)) continue;
                var m = Message(id);
                if (m != null && m.Incoming && !ts.read.Contains(id)) n++;
            }
            return n;
        }

        public int TotalUnread()
        {
            int n = 0;
            foreach (var t in File.threads) if (t != null) n += UnreadCount(t.id);
            return n;
        }

        /// <summary>True while the contact of this thread is "typing" (a pending incoming message is in its typing window).</summary>
        public bool TypingIn(string threadId)
        {
            var p = Save.pending;
            for (int i = 0; i < p.Count; i++)
            {
                if (p[i].threadId != threadId) continue;
                var m = Message(p[i].messageId);
                if (m != null && m.Incoming && p[i].delaySeconds <= TypingSeconds(m.text)) return true;
            }
            return false;
        }

        /// <summary>The newest delivered message of the thread that waits for the player's answer, or null.</summary>
        public Msg OpenChoice(string threadId)
        {
            var ts = State(threadId, false); if (ts == null) return null;
            for (int i = ts.delivered.Count - 1; i >= 0; i--)
            {
                var m = Message(ts.delivered[i]);
                if (m != null && m.HasChoices && !IsAnswered(m.id)) return m;
            }
            return null;
        }

        /// <summary>既読: the contact has read the player's reply to msgId (or the player's own scripted message msgId).</summary>
        public bool SeenByContact(string threadId, string msgId)
        {
            var ts = State(threadId, false); return ts != null && ts.read.Contains(SeenPrefix + msgId);
        }

        /// <summary>Preview line of the thread list: the last delivered text (the player's replies included).</summary>
        public string LastText(string threadId)
        {
            var ts = State(threadId, false); if (ts == null || ts.delivered.Count == 0) return "";
            var id = ts.delivered[ts.delivered.Count - 1];
            if (id.StartsWith(ReplyPrefix, StringComparison.Ordinal))
            {
                var src = id.Substring(ReplyPrefix.Length); var c = ChoiceOf(src, AnswerOf(src));
                return c != null ? "You: " + c.replyText : "";
            }
            var m = Message(id); if (m == null) return "";
            return (m.Incoming ? "" : "You: ") + (string.IsNullOrEmpty(m.text) && !string.IsNullOrEmpty(m.attachClip) ? "[video]" : m.text);
        }

        public MsgChoice ChoiceOf(string msgId, string choiceId)
        {
            var m = Message(msgId); if (m == null || choiceId == null) return null;
            foreach (var c in m.choices) if (c != null && c.id == choiceId) return c;
            return null;
        }

        /// <summary>Order of the thread list: threads with any delivered message, newest activity first (Save.threads backwards, Touch).</summary>
        public void VisibleThreads(List<string> into)
        {
            into.Clear();
            for (int i = Save.threads.Count - 1; i >= 0; i--)
            {
                var ts = Save.threads[i];
                if (ts.delivered.Count > 0 && Thread(ts.threadId) != null) into.Add(ts.threadId);
            }
        }

        // ------------------------------------------------------------------ story API
        /// <summary>New game: delivers the history silently and schedules every message with after = "start". Runs once per save
        /// (it does nothing when the save already has phone threads).</summary>
        public void StartIfFresh()
        {
            if (Save.threads.Count > 0 || Save.pending.Count > 0) return;
            foreach (var t in File.threads)
            {
                if (t == null) continue;
                foreach (var m in t.messages) if (m != null && m.history) DeliverNow(t, m, true);
            }
            Trigger("start");
            Raise();
        }

        /// <summary>Delivers a message at once (with notification), whatever its delivery rule says. False if unknown or already there.</summary>
        public bool Deliver(string threadId, string msgId)
        {
            var t = Thread(threadId) ?? Thread(ThreadOf(msgId)); var m = Message(msgId);
            if (t == null || m == null || IsDelivered(msgId)) return false;
            RemovePending(msgId);
            DeliverNow(t, m, false);
            Raise();
            return true;
        }

        /// <summary>Schedules a message: arrives after delaySeconds (+ its typing time). False if unknown, delivered or pending.</summary>
        public bool Schedule(string threadId, string msgId, float delaySeconds)
        {
            var m = Message(msgId); var tid = ThreadOf(msgId);
            if (m == null || tid == null || (threadId != null && threadId != tid) || IsDelivered(msgId) || IsPending(msgId)) return false;
            if (m.delivery != null && !string.IsNullOrEmpty(m.delivery.cancelOn) && IsAnswered(m.delivery.cancelOn)) return false;   // it will never come: no "typing" for it
            float typing = m.Incoming && !m.history ? TypingSeconds(m.text) : 0f;
            Save.pending.Add(new PendingMessage { threadId = tid, messageId = msgId, delaySeconds = Mathf.Max(0f, delaySeconds) + typing });
            return true;
        }

        /// <summary>Story beat fired: schedules the messages with after = "beat:id".</summary>
        public void FireBeat(string beatId) { if (!string.IsNullOrEmpty(beatId)) { Trigger("beat:" + beatId); Raise(); } }

        /// <summary>A story flag changed: schedules the messages with after = "flag:key" (when the value is not 0).</summary>
        public void OnFlag(string key, int value) { if (value != 0 && !string.IsNullOrEmpty(key)) { Trigger("flag:" + key); Raise(); } }

        /// <summary>The player chose an answer (after the reply was "typed"): records it, sets the choice's flag, schedules what follows.</summary>
        public bool Answer(string threadId, string msgId, string choiceId)
        {
            var t = Thread(threadId); var m = Message(msgId); var c = ChoiceOf(msgId, choiceId);
            if (t == null || m == null || c == null || IsAnswered(msgId) || !IsDelivered(msgId)) return false;
            var ts = State(t.id, true);
            ts.answers.Add(new ChoiceSave { messageId = msgId, choiceId = choiceId });
            ts.delivered.Add(ReplyPrefix + msgId);
            Touch(ts);
            Cancel(msgId);
            if (!string.IsNullOrEmpty(c.setFlag)) GameState.SetFlag(c.setFlag, 1);
            if (t.readsReplies) Save.pending.Add(new PendingMessage { threadId = t.id, messageId = SeenPrefix + msgId, delaySeconds = Mathf.Max(0f, t.readDelay) });
            foreach (var f in t.messages) if (f != null && f.delivery != null && f.delivery.after == msgId && (string.IsNullOrEmpty(f.delivery.choice) || f.delivery.choice == choiceId)) Schedule(t.id, f.id, f.delivery.delaySeconds);
            var h = Answered; if (h != null) h(t.id, msgId, choiceId);
            Raise();
            return true;
        }

        /// <summary>The player looked at the thread: every incoming message counts as read.</summary>
        public void MarkThreadRead(string threadId)
        {
            var ts = State(threadId, false); if (ts == null) return;
            bool any = false;
            for (int i = 0; i < ts.delivered.Count; i++)
            {
                var id = ts.delivered[i];
                if (id.StartsWith(ReplyPrefix, StringComparison.Ordinal) || ts.read.Contains(id)) continue;
                var m = Message(id); if (m == null || !m.Incoming) continue;
                ts.read.Add(id); any = true;
            }
            if (any) Raise();
        }

        /// <summary>Advances the pending timers (game time keeps running while the phone is up, RP R2). No allocation.</summary>
        public void Tick(float dt)
        {
            var p = Save.pending;
            if (p.Count == 0) return;
            bool typingEdge = false;
            due.Clear();
            for (int i = p.Count - 1; i >= 0; i--)
            {
                var e = p[i];
                if (e.messageId.StartsWith(ExpirePrefix, StringComparison.Ordinal) && !ChoiceSeen(e)) continue;   // review M5: the reply clock
                                                                                                                     // starts when the player has seen the question
                var m = Message(e.messageId);
                float typing = m != null && m.Incoming ? TypingSeconds(m.text) : 0f;
                bool wasTyping = m != null && m.Incoming && e.delaySeconds <= typing;
                if (!wasTyping && m != null && m.delivery != null && m.delivery.PrefersWalking && !WalkingOutdoors
                    && e.heldSeconds < m.delivery.maxWaitSeconds && e.delaySeconds - dt <= typing)
                {   // Town life M1: hold just before the typing time until the player walks (or maxWaitSeconds passed)
                    e.heldSeconds += dt;
                    if (e.delaySeconds > typing + 0.001f) e.delaySeconds = typing + 0.001f;
                    continue;
                }
                e.delaySeconds -= dt;
                if (e.delaySeconds <= 0f) { due.Add(e); p.RemoveAt(i); continue; }
                if (!wasTyping && m != null && m.Incoming && e.delaySeconds <= TypingSeconds(m.text)) typingEdge = true;
            }
            for (int i = due.Count - 1; i >= 0; i--) Fire(due[i]);
            if (typingEdge && due.Count == 0) Raise();
            due.Clear();
        }

        /// <summary>Slots of the messages that fell due during skipped time: the first after SkipFirst seconds, then one every SkipStep.</summary>
        public const float SkipFirst = 3f, SkipStep = 4f, SkipSeen = 0.5f;

        /// <summary>The clock jumped ahead (GameState.Skipped: waiting, a skipped ride, a taxi): the timers lose the same time. What fell due
        /// meanwhile arrives one after the other in its order, not all in one frame; the rest just comes sooner (DECISIONS FR-105).</summary>
        public void Skip(float seconds)
        {
            var p = Save.pending;
            if (p.Count == 0 || !(seconds > 0f)) return;
            var order = new List<PendingMessage>(p);                          // not `due`: a flag set by a delivery (Tick) may skip time
            order.Sort((a, b) => { int c = a.delaySeconds.CompareTo(b.delaySeconds); return c != 0 ? c : p.IndexOf(a) - p.IndexOf(b); });
            float slot = SkipFirst;
            for (int i = 0; i < order.Count; i++)
            {
                var e = order[i];
                if (e.messageId.StartsWith(ExpirePrefix, StringComparison.Ordinal)) { if (ChoiceSeen(e)) e.delaySeconds = Mathf.Max(0f, e.delaySeconds - seconds); continue; }
                var m = Message(e.messageId);
                if (m == null) { e.delaySeconds = Mathf.Min(e.delaySeconds, Mathf.Max(SkipSeen, e.delaySeconds - seconds)); continue; }   // "seen:" mark
                if (m.delivery != null && m.delivery.PrefersWalking && e.heldSeconds < m.delivery.maxWaitSeconds)
                {   // the wait for a walk is part of the skipped time, too
                    float typing = m.Incoming ? TypingSeconds(m.text) : 0f, over = seconds - Mathf.Max(0f, e.delaySeconds - typing);
                    if (over > 0f)
                    {
                        e.heldSeconds += over;
                        if (e.heldSeconds < m.delivery.maxWaitSeconds) { e.delaySeconds = Mathf.Min(e.delaySeconds, typing + 0.001f); continue; }
                    }
                }
                float left = e.delaySeconds - seconds;
                if (left < slot) { left = Mathf.Min(slot, Mathf.Max(e.delaySeconds, 0f)); slot += SkipStep; }
                e.delaySeconds = left;
            }
            Raise();
        }

        // ------------------------------------------------------------------ internals
        /// <summary>The thread had activity: it goes to the end of the save's list (the top of the thread list).</summary>
        void Touch(ThreadSave ts)
        {
            var l = Save.threads; int i = l.IndexOf(ts);
            if (i >= 0 && i < l.Count - 1) { l.RemoveAt(i); l.Add(ts); }
        }

        /// <summary>Question answeredId is answered or lapsed: messages with delivery.cancelOn = answeredId are dropped at once, so their
        /// "typing" dots stop too.</summary>
        void Cancel(string answeredId)
        {
            var p = Save.pending;
            for (int i = p.Count - 1; i >= 0; i--)
            {
                var m = Message(p[i].messageId);
                if (m != null && m.delivery != null && m.delivery.cancelOn == answeredId) p.RemoveAt(i);
            }
        }

        void Fire(PendingMessage e)
        {
            if (e.messageId.StartsWith(SeenPrefix, StringComparison.Ordinal))
            {
                var ts = State(e.threadId, true);
                if (!ts.read.Contains(e.messageId)) ts.read.Add(e.messageId);
                Raise();
                return;
            }
            if (e.messageId.StartsWith(ExpirePrefix, StringComparison.Ordinal)) { Expire(e.threadId, e.messageId.Substring(ExpirePrefix.Length)); return; }
            var t = Thread(e.threadId); var m = Message(e.messageId);
            if (t == null || m == null || IsDelivered(m.id)) return;
            if (m.delivery != null && !string.IsNullOrEmpty(m.delivery.cancelOn) && IsAnswered(m.delivery.cancelOn)) { Raise(); return; }
            DeliverNow(t, m, false);
            Raise();
        }

        void DeliverNow(MsgThread t, Msg m, bool silent)
        {
            var ts = State(t.id, true);
            ts.delivered.Add(m.id);
            if (!silent) Touch(ts);
            if (silent && m.Incoming && !ts.read.Contains(m.id)) ts.read.Add(m.id);
            if (!m.Incoming && t.readsReplies && !ts.read.Contains(SeenPrefix + m.id)) ts.read.Add(SeenPrefix + m.id);
            if (!string.IsNullOrEmpty(m.deliverFlag)) GameState.SetFlag(m.deliverFlag, 1);
            var h = Delivered; if (h != null) h(t.id, m, silent);
            if (!m.HasChoices) Trigger(m.id);
            else if (!silent && m.expiresAfter > 0f) Save.pending.Add(new PendingMessage { threadId = t.id, messageId = ExpirePrefix + m.id, delaySeconds = m.expiresAfter });
        }

        /// <summary>Town life M1: the choices of msgId lapsed unanswered. Recorded as the answer "expired" (no reply row, no flag);
        /// follow-ups with delivery.after = msgId and delivery.choice = "expired" are scheduled.</summary>
        void Expire(string threadId, string msgId)
        {
            var t = Thread(threadId); var m = Message(msgId);
            if (t == null || m == null || !IsDelivered(msgId) || IsAnswered(msgId)) return;
            State(t.id, true).answers.Add(new ChoiceSave { messageId = msgId, choiceId = ExpiredChoice });
            Cancel(msgId);
            foreach (var f in t.messages) if (f != null && f.delivery != null && f.delivery.after == msgId && f.delivery.choice == ExpiredChoice) Schedule(t.id, f.id, f.delivery.delaySeconds);
            Raise();
        }

        /// <summary>Town life (review M5): an expiry timer "exp:&lt;id&gt;" only runs once the player has seen message id (the thread was open
        /// in hand or in Focus, MarkThreadRead). No allocation.</summary>
        bool ChoiceSeen(PendingMessage e)
        {
            var ts = State(e.threadId, false); if (ts == null) return false;
            int off = ExpirePrefix.Length, len = e.messageId.Length - off;
            for (int i = 0; i < ts.read.Count; i++)
            {
                var r = ts.read[i];
                if (r.Length == len && string.CompareOrdinal(r, 0, e.messageId, off, len) == 0) return true;
            }
            return false;
        }

        /// <summary>True when msgId's choices lapsed (Town life M1).</summary>
        public bool IsExpired(string msgId) { return AnswerOf(msgId) == ExpiredChoice; }

        void Trigger(string key)
        {
            foreach (var t in File.threads)
            {
                if (t == null) continue;
                foreach (var f in t.messages)
                {
                    if (f == null || f.history || f.delivery == null || f.delivery.after != key) continue;
                    if (!string.IsNullOrEmpty(f.delivery.choice)) continue;     // waits for that answer (Answer schedules it)
                    Schedule(t.id, f.id, f.delivery.delaySeconds);
                }
            }
        }

        void RemovePending(string msgId)
        {
            var p = Save.pending;
            for (int i = p.Count - 1; i >= 0; i--) if (p[i].messageId == msgId) p.RemoveAt(i);
        }

        void Raise() { var h = Changed; if (h != null) h(); }
    }
}
