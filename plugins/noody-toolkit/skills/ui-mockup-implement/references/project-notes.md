# This project (Supermarket management, Unity 6, UI Toolkit)

## Where things are
- HUD: `Assets/_Project/UI/UXML/Main.uxml`, styles in `Assets/_Project/UI/USS/` (imported by `app.uss`).
  Mockup-matched rules go in their own USS imported **last** in `app.uss` (first run: `hud-layout.uss`), so they win
  over `layout.uss` / `skin-cozy.uss` without editing those.
- PanelSettings: scale with screen, reference 1920x1080, match 0.5. A 1280x720 capture: 1 capture px = 1.5 UI px.
- Store world (2D sprites, baked into `Scenes/Main.unity`): `Scripts/Presentation/Store/` - `StoreBackdrop.cs`
  (roof, sign, sky), `SceneLayout.cs` (design-unit constants), `World.cs` (Panel / Sprite / Text helpers;
  1 design unit = 0.01 world unit), `StoreAssets.asset` (`Data/StoreAssets.asset`) holds sprite and font refs.
- Art: `Art/Imported/` (sheets the user imports; `ui-layout-items.png`, `ui-layout-item-fixed.png`),
  `Art/Imported/ui-layout-extra/` (pieces drawn or cut by the agent), `Art/Skin/` (user art - never regenerate over it).
- Fonts: `Assets/_Project/Fonts/` - BeVietnamPro Regular/Medium/SemiBold/Bold (SDF for UITK, TMP for world),
  ChakraPetch, dearpix (pixel font). BeVietnamPro cap height = 0.744 em.

## Capture loop (exact steps that worked)
1. Back up the save once: `~/Library/Application Support/Vinody/My Supermarket/thukho-save.json` -> scratchpad.
   Restore it before **every** play run and again after exiting play (exiting can write it).
2. `mcp__unity-editor-mcp__start`, then wait for the bridge: `for i in $(seq 1 30); do nc -z 127.0.0.1 7800 && break; perl -e 'select(undef,undef,undef,2)'; done`
3. Put the game in the mockup's state and freeze it:
   ```csharp
   var boot = UnityEngine.Object.FindAnyObjectByType<ThuKho.App.GameBootstrap>();
   var view = (ThuKho.Presentation.UIToolkit.MainView)typeof(ThuKho.App.GameBootstrap).GetField("_view",
       System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(boot);
   view.Panels.Show(ThuKho.Presentation.UIToolkit.StorePanel.Stock);
   // Game time runs on unscaled time x speed: Time.timeScale = 0 does NOT stop it. Fader/Sheet/Popup/Confirm pause
   // reasons are reset every frame by GameBootstrap; Dialogue holds.
   boot.GameTime.PushPause(ThuKho.Presentation.PauseReason.Dialogue);
   boot.GameTime.SetSpeed(ThuKho.Presentation.GameSpeed.X1);
   return "ok";
   ```
   Wait ~3 s after `Panels.Show` before capturing: the store camera eases to the new stage size.
4. `mcp__unity-editor-mcp__game_view` width/height = the reference size, **without** `save_path` (it resolves under
   Assets/ and rejects absolute paths). The result is too big and is saved to a tool-results .txt; decode it:
   `python3 scripts/decode.py "$(ls -t ~/.claude/projects/<project>/<session>/tool-results/mcp-unity-editor-mcp-game_view-*.txt | head -1)" <out.png>`
5. USS/UXML edits apply in play mode after `AssetDatabase.Refresh(ForceSynchronousImport)` - no restart needed.
   C# changes need stop -> `recompile` -> (rebuild baked world pieces) -> restore save -> start.
   `game_view` with `save_path: "Screenshots/_cap.png"` also works (it writes under Assets/): move the file out and
   delete Assets/Screenshots + its .meta right after.
- **Never refresh while a .cs file has unsaved-to-domain edits in play mode**: `AssetDatabase.Refresh` imports the
  script, reloads the domain and breaks the UI state ("Opens 08:00", HUD missing). Edit C# only out of play mode.
- To find which world object sits under a capture pixel use `cam.WorldToViewportPoint(bounds) x (1280, 720)`;
  `Screen.width/height` in an eval is the editor's game view size, not the capture size.
- `screenshot` is camera-only (no UI Toolkit): don't use it for HUD checks.
- If a capture suddenly fails many probes: check the picture first. Game time moves (sky turns evening) and customers
  walk over the UI; restart from the restored save instead of chasing numbers.

## Lessons from the first run (top-left HUD, 2026-12)
- `LocalizedTextBinding` (GameCore) won't replace authored UXML text that isn't a value of its key: change the UXML
  text and the `en.xml` value together.
- A custom element that switches between a painted fallback and a USS background image: `CustomStyleResolvedEvent`
  did not fire; checking `resolvedStyle.backgroundImage` in `GeometryChangedEvent` works.
- `TimeController.IsPaused` is also true while a side panel is open (pause reason "Sheet"): UI that shows "Paused"
  must look at the player's speed, not `IsPaused`.
- The imported sheets are drawn at mockup scale -> `-unity-slice-scale: 1.5px` keeps their frames at drawn thickness.
- Sheets can contain the right object in the wrong style (the wood sign had metal brackets the mockup lacks): compare
  against the mockup, not the name.

## Lessons from the second run (full navy HUD, 2026-12)
- The skill covers the whole screen: list every piece (HUD, side panel, notes, world art) and add its probes to one spec
  (`examples/navy-hud.spec.json`). Mapping: ref = (mockup - (30,18)) x 0.9961; UI = ref x 1.5; world store
  ~1.147-1.17 capture px per design unit.
- Sheet sprites of new-layout-v2 are drawn at ~3x the mockup: UI slice-scale 0.5px (cards 0.6px); in the world, 0.288
  design units per sprite px. Sprites cut from the mockup: UI 1.4942px, world 0.8685.
- The mockup's sans is narrower than Be Vietnam Pro (the only sans with Vietnamese here). Match cap height with the
  size, then width with `scale: 0.85..0.9 1` + `transform-origin` (layout box unchanged) or letter-spacing; scale
  can't fix text that wraps (tooltip): use a smaller size there.
- Inline `style="width: auto"` in Items/ItemCard.uxml beats USS: cards follow the scroll content width.
- A coloured `.unity-base-slider__tracker` spills over the panel's right outline: keep it transparent.
- Probe pitfalls seen: navy outlines are anti-aliased (use sums < 450, not < 300); calendar pads carry weather/event
  icons the mockup lacks; live text (tooltip, totals, clock chip) differs from the mockup's sample text.
