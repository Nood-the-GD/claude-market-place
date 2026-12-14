"""Generate a Unity eval script that sets the sprite rects + names.
Usage: gen_apply_cs.py <asset_path.png> <rects.json> <names.txt> <out.cs> [prefix=ui_]
names.txt: one name per line, same order/count as rects.json (preview indices).
Converts top-left rects to Unity's bottom-left origin. Body-only C# (no 'using'),
fully-qualified types, because unity-editor-mcp eval wraps code in a method."""
import sys, json
asset,rj,nf,out=sys.argv[1:5]; prefix=sys.argv[5] if len(sys.argv)>5 else 'ui_'
d=json.load(open(rj)); H=d['height']; rects=d['rects']
names=[l.strip() for l in open(nf) if l.strip()]
assert len(names)==len(rects), f'{len(names)} names vs {len(rects)} rects'
assert len(set(names))==len(names), 'duplicate names'
e=',\n'.join(f'new UnityEditor.SpriteMetaData{{name="{prefix}{n}",rect=new UnityEngine.Rect({x},{H-y-h},{w},{h}),alignment=0,pivot=new UnityEngine.Vector2(0.5f,0.5f)}}' for n,(x,y,w,h) in zip(names,rects))
open(out,'w').write(f'''var path="{asset}";
UnityEditor.AssetDatabase.ImportAsset(path, UnityEditor.ImportAssetOptions.ForceUpdate);
var ti=(UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(path);
ti.textureType=UnityEditor.TextureImporterType.Sprite;
ti.spriteImportMode=UnityEditor.SpriteImportMode.Multiple;
ti.alphaIsTransparency=true;
ti.spritesheet=new UnityEditor.SpriteMetaData[]{{
{e}
}};
UnityEditor.EditorUtility.SetDirty(ti); ti.SaveAndReimport();
var subs=UnityEditor.AssetDatabase.LoadAllAssetRepresentationsAtPath(path);
return "sprites: "+subs.Length+" filter="+ti.filterMode+" compression="+ti.textureCompression+" ppu="+ti.spritePixelsPerUnit;
''')
print('wrote',out,len(rects),'sprites')
