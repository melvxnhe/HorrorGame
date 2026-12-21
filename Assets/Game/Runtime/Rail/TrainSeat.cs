// TrainSeat.cs  -  sit on a long seat in the carriage (Design/Train/BUILD_PROMPT.md R5: "seat interaction"). E: sit at the nearest
// seat anchor (eye at the crouched height ~ seated, walking off, looking free); move = stand up. No skip on the train (real time).
using UnityEngine;

namespace Game
{
    public sealed class TrainSeat : Interactable
    {
        public Transform seat;                       // Seats/S{n}: at eye height, facing across the car
        static TrainSeat seated;
        bool cooldown;
        Interactor interactor;
        SaveSystem hooked;
        float lineT; string line;                                                 // the prompt, written once a second: the keys may be another device's by now

        public static bool AnySeated { get { return seated != null; } }
        protected override string DefaultVerb { get { return "Sit"; } }
        public override bool CanInteract { get { return base.CanInteract && seated == null && !RideController.Riding; } }

        public override void Interact(Interactor who)
        {
            var p = InteractionUtil.Player(who); if (p == null || seat == null) return;
            interactor = who;
            seated = this;
            Vector3 feet = seat.position; feet.y = seat.parent != null ? seat.parent.parent.position.y + RailLayout.CarFloorY : RailLayout.CarFloorY;
            feet += seat.forward * 0.2f;
            p.Teleport(feet, seat.eulerAngles.y, 5f);
            p.Controller.enabled = false;
            p.SetCrouched(true, true);
            if (interactor != null) interactor.enabled = false;
            cooldown = true; lineT = 0f;
            GameState.Reset += Stand;                                             // another game was loaded into this scene: nobody sits here any more
            hooked = SaveSystem.Instance;
            if (hooked != null) hooked.Capturing += OnCapturing;
            Raise("sit");
        }

        /// <summary>The next scene has no seat under the player: he arrives standing, not crouched (finding 06-5; RideController.Place puts
        /// him into the aisle).</summary>
        static void OnCapturing(SaveData d) { d.crouched = false; }

        void Stand()
        {
            GameState.Reset -= Stand;
            if (hooked != null) hooked.Capturing -= OnCapturing;
            hooked = null;
            var p = InteractionUtil.Player();
            if (p != null) { p.Controller.enabled = true; p.SetCrouched(false, false); }
            if (interactor != null) interactor.enabled = true;
            if (GameHud.I != null) GameHud.I.SetTarget(false, null);
            seated = null;
        }

        void Update()
        {
            if (seated != this) return;
            var r = GameRoot.I;
            if (r != null && !r.Live) return;
            var p = InteractionUtil.Player();
            if (p == null) { Stand(); return; }
            if (!p.Crouched) p.SetCrouched(true, true);
            bool move = r == null || r.MoveAllowed;                               // not with the phone in use, the pockets open or a menu
            GameInput.Ensure();
            if ((lineT -= Time.deltaTime) <= 0f) { lineT = 1f; line = GameInput.KeyLabel(GameInput.Move) + "  Stand up"; }
            if (GameHud.I != null) GameHud.I.SetTarget(false, move ? line : null);
            if (cooldown) { cooldown = false; return; }
            if (move && GameInput.Move != null && GameInput.Move.ReadValue<Vector2>().sqrMagnitude > 0.25f) Stand();
        }

        void OnDisable() { if (seated == this) Stand(); }
    }
}
