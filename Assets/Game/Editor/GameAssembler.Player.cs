// GameAssembler.Player.cs  -  step "Player" of the game assembly (Phase C, PLAN C1; owner gameplay): IwWalker -> GamePlayer on
// IwatsukiRuntime/Player (same hierarchy, numbers and footsteps; GamePlayer reads GameInput and the GameRoot gates), registered as
// GameRoot.Player. Generator code only.
// Note: Iwatsuki.EditorTools.IwWorldValidate checks "one IwWalker" (line ~101): run it on the world build before this step, or let
// it accept GamePlayer (request to the lead in Design/PhaseC/reports/gameplay.md).
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        static partial void StepPlayer(Ctx c)
        {
            if (c.player == null || c.head == null) { c.Check("player: Player/Head present", false, c.player == null ? "no player" : "no Head"); return; }
            var gp = GameplayBuild.AddPlayer(c.player, c.head, c.walkingRig, c.game);
            bool noWalker = c.player.GetComponent<Iwatsuki.IwWalker>() == null;
            c.Check("player: IwWalker removed", noWalker, c.player.name);
            c.Check("player: GamePlayer wired (head, walking rig, CharacterController 1.8 m)",
                gp.head == c.head && gp.walkingRig == c.walkingRig && c.player.GetComponent<CharacterController>() != null
                && Mathf.Approximately(c.player.GetComponent<CharacterController>().height, 1.8f), "eye " + gp.eyeHeight);
            c.Check("player: footsteps still on the player", c.player.GetComponent<FtfFootsteps>() != null, "FtfFootsteps");
            c.Log("player: GamePlayer on " + c.player.name + " (walk " + gp.walkSpeed + " / sprint " + gp.sprintSpeed + " m/s, crouch eye " + gp.crouchEyeHeight + " m)");
        }
    }
}
