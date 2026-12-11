// GameAssembler.Interaction.cs  -  step "Interaction" of the game assembly (Phase C, PLAN C2; owner gameplay): the Interactor on the
// player (sphere cast 0.05 m, reach 2.0 m from the walking camera), the overlay HUD (crosshair, prompt, hold ring, toast, save
// indicator), the inspect view and the pockets list under GameRuntime/Gameplay; registered as GameRoot.Interactor.
// The café interactables themselves are built by the café step (StepCafe) with the classes of Assets/Game/Runtime/Interaction.
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        static partial void StepInteraction(Ctx c)
        {
            var gp = c.player != null ? c.player.GetComponent<GamePlayer>() : null;
            if (gp == null) { c.Check("interaction: GamePlayer present (step Player first)", false, "missing"); return; }
            var ui = GameplayBuild.GameplayRoot(c.root.transform);
            var it = GameplayBuild.AddInteraction(c.player, gp, c.walkingRig, ui, c.game);
            c.Check("interaction: items.json wired", it.itemsJson != null, GameplayBuild.ItemsPath);
            int n = it.itemsJson != null ? ItemDatabase.Load(it.itemsJson.text) : 0;
            c.Check("interaction: items.json has items", n > 0, n + " items");
            c.Check("interaction: fonts and sprites found", GameplayBuild.Regular != null && GameplayBuild.Medium != null && GameplayBuild.Bold != null
                && AssetDatabase.LoadAssetAtPath<Sprite>(GameplayBuild.RingSpritePath) != null, GameplayBuild.FontDir);
            c.Check("interaction: inspect dim shader found", it.inspect != null && it.inspect.dimShader != null, GameplayBuild.DimShaderPath);
            c.Check("interaction: eye is the walking camera", it.eye != null && it.eye.GetComponent<Camera>() != null, it.eye != null ? it.eye.name : "none");
            c.Log("interaction: Interactor + HUD (order " + GameplayBuild.HudOrder + "), inspect (" + GameplayBuild.InspectOrder + "), pockets (" + GameplayBuild.PocketsOrder + ") under " + c.root.name + "/" + GameplayBuild.RootName);
        }
    }
}
