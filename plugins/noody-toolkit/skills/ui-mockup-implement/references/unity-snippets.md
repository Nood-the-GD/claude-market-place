# Unity snippets (Unity MCP `eval`)

`eval` wraps code in a method body: no `using` lines, write fully qualified names, call extension methods as static
methods (`UnityEngine.UIElements.UQueryExtensions.Q(root, "name", null)`). Wrap the body in `try { } catch` and return
a log string so a failure tells you where.

## Import settings for pixel-art UI PNGs

```csharp
var ti = (UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(path);
ti.textureType = UnityEditor.TextureImporterType.Sprite; ti.spriteImportMode = UnityEditor.SpriteImportMode.Single;
ti.filterMode = UnityEngine.FilterMode.Point; ti.mipmapEnabled = false; ti.alphaIsTransparency = true;
ti.textureCompression = UnityEditor.TextureImporterCompression.Uncompressed; ti.wrapMode = UnityEngine.TextureWrapMode.Clamp;
var st = new UnityEditor.TextureImporterSettings(); ti.ReadTextureSettings(st);
st.spriteMeshType = UnityEngine.SpriteMeshType.FullRect; ti.SetTextureSettings(st);   // needed for Sliced/Tiled world sprites
ti.spriteBorder = new UnityEngine.Vector4(L, B, R, T);   // Unity order: left, bottom, right, top
ti.SaveAndReimport();
return UnityEditor.AssetDatabase.AssetPathToGUID(path);   // a Single sprite's fileID is 21300000
```
Run `UnityEditor.AssetDatabase.Refresh(UnityEditor.ImportAssetOptions.ForceSynchronousImport)` first when the PNG was
just written from outside Unity. A rope or strip that tiles needs `wrapMode = Repeat`.

## Add or edit slices in a sheet (Multiple mode) and set borders

Coordinates you measure on the PNG are top-down; Unity rects are bottom-up: `y = texH - top - h`.

```csharp
var log = new System.Text.StringBuilder();
try {
void Edit(string path, System.Action<System.Collections.Generic.List<UnityEditor.SpriteRect>> f) {
  var imp = UnityEditor.AssetImporter.GetAtPath(path);
  var fac = new UnityEditor.U2D.Sprites.SpriteDataProviderFactories(); fac.Init();
  var dp = fac.GetSpriteEditorDataProviderFromObject(imp); dp.InitSpriteEditorDataProvider();
  var rects = new System.Collections.Generic.List<UnityEditor.SpriteRect>(dp.GetSpriteRects());
  f(rects);
  dp.SetSpriteRects(rects.ToArray());
  var names = dp.GetDataProvider<UnityEditor.U2D.Sprites.ISpriteNameFileIdDataProvider>();
  var pairs = new System.Collections.Generic.List<UnityEditor.SpriteNameFileIdPair>();   // UnityEditor, not U2D.Sprites
  foreach (var r in rects) pairs.Add(new UnityEditor.SpriteNameFileIdPair(r.name, r.spriteID));
  names.SetNameFileIdPairs(pairs);
  dp.Apply(); ((UnityEditor.TextureImporter)imp).SaveAndReimport();
}
int texH = 756;   // the sheet's height in px
// name, x, top (top-down), w, h, border (l, b, r, t)
var add = new (string n, int x, int top, int w, int h, UnityEngine.Vector4 b)[] {
  ("speed_plank", 309, 28, 335, 58, new UnityEngine.Vector4(24, 18, 24, 18)),
};
Edit("Assets/_Project/Art/Imported/ui-layout-items.png", rs => {
  foreach (var a in add) {
    var s = rs.Find(r => r.name == a.n);
    if (s == null) {
      s = new UnityEditor.SpriteRect { name = a.n, alignment = UnityEngine.SpriteAlignment.Center, pivot = new UnityEngine.Vector2(0.5f, 0.5f) };
      var _ = s.spriteID;   // reading it generates the id (UnityEditor.GUID.Generate is not reachable from eval)
      rs.Add(s);
    }
    s.rect = new UnityEngine.Rect(a.x, texH - a.top - a.h, a.w, a.h); s.border = a.b;
  }
});
foreach (var o in UnityEditor.AssetDatabase.LoadAllAssetsAtPath("Assets/_Project/Art/Imported/ui-layout-items.png"))
  if (o is UnityEngine.Sprite sp) {
    UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sp, out string g, out long id);
    log.AppendLine($"{sp.name} rect {sp.rect} border {sp.border} fileID {id} guid {g}");
  }
} catch (System.Exception e) { log.AppendLine("EX " + e); }
return log.ToString();
```

USS reference to a slice:
`url("project://database/<path>.png?fileID=<fileID>&guid=<guid>&type=3#<sprite name>")`

## UI Toolkit: where an element really is

```csharp
var sb = new System.Text.StringBuilder();
foreach (var d in UnityEngine.Object.FindObjectsByType<UnityEngine.UIElements.UIDocument>()) {
  var e = UnityEngine.UIElements.UQueryExtensions.Q(d.rootVisualElement, "hud-pause", null);   // or (root, null, "class")
  if (e == null) continue;
  sb.AppendLine($"{e.name} world {e.worldBound} parent {e.parent.name} {e.parent.worldBound}");
}
return sb.ToString();
```
`worldBound` is in panel units (the 1920x1080 reference): divide by the ref→UI factor to get capture px. Use it to
turn a measured px offset into the exact margin/left value instead of guessing.

## World sprites: where a renderer lands on screen

```csharp
var cam = UnityEngine.Camera.main;
var sr = UnityEngine.GameObject.Find("StoreWorld/Backdrop/Sign").GetComponent<UnityEngine.SpriteRenderer>();
var b = sr.bounds;
return $"{cam.WorldToScreenPoint(new UnityEngine.Vector3(b.min.x, b.max.y))} {cam.WorldToScreenPoint(new UnityEngine.Vector3(b.max.x, b.min.y))} screen {UnityEngine.Screen.width}x{UnityEngine.Screen.height}";
```
Screen y is bottom-up. Simpler and exact: measure two known features in a capture (two rope centres, two edges) and
solve `screen = design * k + offset` for k and offset; then convert every target px back to design units.

## Rebuilding baked world objects

World pieces built by an editor baker (e.g. `StoreBackdrop.Editor_Build`) live in the saved scene: changing the build
code changes nothing until the scene is rebuilt. Add a narrow `Editor_Rebuild<Piece>` (destroy the piece's children
by name, call the shared build method, restore sibling order), call it from `eval` in edit mode, then
`EditorSceneManager.MarkSceneDirty` + `SaveScene`. Do it outside play mode, or the change is lost on exit.

## Text

- UI Toolkit: weight by font asset (`-unity-font-definition`), extra weight with `-unity-text-outline-width: 0.25-0.3px`
  in the text colour (state classes that recolour text must recolour the outline too), width with `letter-spacing`.
- TMP world text: `fontStyle = Bold` adds SDF weight; condensed lettering = lay the text out in a rect `w / s` wide and
  scale the transform x by `s` (pivot top-left keeps it centred).
- Compare candidate fonts offline before touching Unity: render the string with PIL `ImageFont.truetype` at the
  reference cap height and compare width (see SKILL.md, text).
