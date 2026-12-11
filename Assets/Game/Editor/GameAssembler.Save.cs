// GameAssembler.Save.cs  -  step "Save" of the game assembly (Phase C, PLAN C4; owner gameplay): SaveSystem + slot picker under
// GameRuntime/Gameplay/Save, registered as GameRoot.Saves. Save points (SavePoint components) are placed by the café step on the
// staff-room bench (CAFE_DESIGN §7 cafe_save_bench).
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        static partial void StepSave(Ctx c)
        {
            var gp = c.player != null ? c.player.GetComponent<GamePlayer>() : null;
            var s = GameplayBuild.AddSave(GameplayBuild.GameplayRoot(c.root.transform), gp, c.game);
            c.Check("save: SaveSystem wired (player, picker)", s.player != null && s.picker != null, (s.player != null) + "/" + (s.picker != null));
            c.Check("save: scene key set", !string.IsNullOrEmpty(c.game.sceneKey) && SaveSystem.ScenePathOf(c.game.sceneKey) == c.scene.path, c.game.sceneKey + " -> " + SaveSystem.ScenePathOf(c.game.sceneKey));
            c.Log("save: SaveSystem (3 manual slots, 2 rolling autosaves) under " + c.root.name + "/" + GameplayBuild.RootName + "/Save");
        }
    }
}
