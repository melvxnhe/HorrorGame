// Interactable.cs  -  base of everything the player can use with the interact key (Phase C, PLAN C2; TEAM_BRIEF interaction contract;
// RESEARCH_PHONE_INTERACTION R5). The Interactor (on the player) sphere-casts from the camera, picks the nearest Interactable
// whose CanInteract is true, shows the crosshair dot + one prompt line "E  <Prompt>" and calls Interact(who) on a press (or after
// a 0.6 s hold when holdToUse is set and the holdToPress option is off). Needs a collider on itself or a child (trigger colliders
// count too, so thin props can use a larger trigger box). No outlines or glow on objects (RP R5.2).
using System;
using UnityEngine;

namespace Game
{
    public abstract class Interactable : MonoBehaviour
    {
        [Tooltip("Verb of the prompt line (\"E  Open\"). \"Use\" = the type's own default verb (Open, Take, Rest, ...).")]
        public string verb = "Use";
        [Tooltip("Consequential act: hold the interact key 0.6 s (fill ring) unless the player turned holds into presses (RP R5.3).")]
        public bool holdToUse;
        [Tooltip("False = ignored by the Interactor (no dot, no prompt); a solid collider still blocks the view ray.")]
        public bool interactable = true;
        [Tooltip("Prompt shown while Locked is true (pressing still gives the locked feedback).")]
        public string lockedPrompt = "Locked";

        /// <summary>Raised after any interaction or state change worth a sound or a story hook: (who, what) with what =
        /// open, close, locked, unlock, take, inspect, keep, putback, on, off, rest, blocked. The audio / story side subscribes.</summary>
        public static event Action<Interactable, string> Feedback;
        protected void Raise(string what) { var h = Feedback; if (h != null) h(this, what); }

        /// <summary>Type default for the prompt verb when `verb` is left at "Use".</summary>
        protected virtual string DefaultVerb { get { return "Use"; } }
        protected string Verb { get { return string.IsNullOrEmpty(verb) || verb == "Use" ? DefaultVerb : verb; } }

        /// <summary>True when the Interactor may pick this object.</summary>
        public virtual bool CanInteract { get { return interactable && enabled && gameObject.activeInHierarchy; } }
        /// <summary>Locked objects show lockedPrompt (no key glyph) and give feedback on a press.</summary>
        public virtual bool Locked { get { return false; } }
        /// <summary>Text after the key glyph, e.g. "Open" / "Close" / "Take". Constant strings only (no per-frame allocation).</summary>
        public virtual string Prompt { get { return Locked ? lockedPrompt : Verb; } }

        /// <summary>False = the prompt is a plain statement ("In use") and gets no key in front of it, because a press does nothing useful (04-14).</summary>
        public virtual bool PromptHasKey { get { return true; } }

        public abstract void Interact(Interactor who);
    }
}
