# Creator rules (asset upgrade U1, lead)

Every creator agent follows these. Owner folders: WORLD.md table; U1 adds the vehicles owner (streets_cars.py, streets_cars_textures.py, car FBX Prop_KeiCar*/Prop_Minivan*/Prop_Car_*, Streets_Car* textures) and a layout owner for round 2 (Tools/world/layout/, Assets/Iwatsuki/Layout/).

Rules:
- Write ONLY in your owner's files (listed in your task). Read anything. Never run git commit/checkout/stash/reset/add (the lead does git). Other creators are editing other files in the same tree right now: do not touch theirs, do not "fix" theirs.
- Keep scripts deterministic (fixed seeds) and idempotent. Keep the existing public function names / hooks other scripts use. Keep every layout id and kit name working. Keep material names that runtime scripts switch by name (signal *_On/_Off, crossing lamps, lit windows / night emissives, vending fronts).
- Real-world sizes in metres from RESEARCH.md. No real brand names, logos, real plate numbers or house numbers. Signs stay Japanese.
- Brightness safety: big surfaces (asphalt, pavements, walls, roofs) keep their mean albedo within ±8 % of today's (measure old vs new _Color.png means and report them), because the game's brightness targets are tuned.
- Materials: Standard shader via the registry (`Tools/world/materials/<owner>.json`, written by your owner's script); fields: color (sRGB 0-1), albedo, normal (tangent-space normal map PNG, supported), smoothness, metallic, emission, emissionTex, tiling, cutout, and NEW "transparent": alpha 0-1 (Standard Transparent mode). Textures: power of two, 1024 typical, 2048 for large surfaces.
- Free assets: procedural is the default. You may download CC0 textures (ambientCG, Poly Haven) when clearly better; put each download in its own new empty folder first, inspect it, then copy only the needed maps (resized to <= 2048) into your owner's Assets/Iwatsuki/Art/Textures/<Prefix>_*/ folder, and list name, URL and licence in your report (the lead writes CREDITS.md). Nothing paid, nothing from the game "Fears to Fathom".
- Detail meshes inside world chunks that the player never walks on (sash frames, gutters, brackets, grilles, bolts, cables) go into separate objects whose name contains "detail" so Unity gives them no MeshCollider. Walls, floors, roofs, kerbs keep colliders.
- Budgets (PLAN.md): car kit piece 6-15 k tris; other kit pieces <= 8 k; world chunk FBX <= 300 k; whole world under ~4.5 M. Use bevels (5-20 mm) on hard edges; smooth shading where surfaces are curved (normals are imported by Unity, so set face smooth flags / use auto-smooth-like splitting correctly; avoid shading artefacts on flat panels).
- CPU: 4 cores shared with 3 other creators and a Unity import. Keep preview renders small (<= 960x540, low samples) and do not run the whole-world preview (Tools/world/blender/preview.py) more than twice.
- Time: aim to finish round 1 in about 60-90 minutes of work. Quality over quantity: do the top items of your list really well rather than everything half-way.

- Report: Tools/world/upgrade/<owner>_U1.md gets a section per round; renders Captures/world/upgrade/<owner>_*_r<round>.png.
