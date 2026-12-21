// SavePoint.cs  -  a diegetic save point (Phase C, PLAN C4; RESEARCH_MENUS C.4: the café staff-room bench now, the futon later;
// prompt "Rest and save", 13-10). Opens the save-slot picker of the SaveSystem. Not usable during a scripted sequence (it shows nothing then).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public class SavePoint : Interactable
    {
        [Tooltip("Place name written into the save header and shown on the load page.")] public string placeName = "Café staff room";

        protected override string DefaultVerb { get { return "Rest and save"; } }
        public override bool CanInteract
        {
            get
            {
                if (!base.CanInteract) return false;
                var r = GameRoot.I;
                return r == null || r.Mode == GameMode.Playing;
            }
        }

        public override void Interact(Interactor who)
        {
            var s = SaveSystem.Instance;
            if (s == null) { Debug.LogWarning("SavePoint: no SaveSystem in the scene"); return; }
            s.OpenPicker(placeName);
            Raise("rest");
        }
    }
}
