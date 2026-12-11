// MenuHitArea.cs  -  an invisible uGUI Graphic that only catches pointer raycasts (Phase C menus, PLAN C5). A transparent Image would
// still build and draw a quad; this one emits no vertices, so a menu row costs nothing to render but still receives hover / click.
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class MenuHitArea : Graphic
    {
        protected override void OnPopulateMesh(VertexHelper vh) { vh.Clear(); }
    }
}
