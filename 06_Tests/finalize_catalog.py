"""Create catalog copies with portable render destinations; keep all originals."""
from pathlib import Path
import sys,json,hashlib,bpy
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'.project-root').exists())
sys.path.insert(0,str(ROOT/'01_Scripts'))
import project_paths as paths
report_path=Path(sys.argv[sys.argv.index('--')+1]).resolve()
report=json.loads(report_path.read_text(encoding='utf-8'))
assert report['status']=='PASS'
result=[]
for kind in ('Tree','Shrub'):
    name=kind+'_Japanese_01'
    model=next(x for x in report['classification'] if Path(x['source']).name==name+'.blend' and '__validated_' in x['destination'])
    render=next(x for x in report['classification'] if Path(x['source']).name==name+'.png' and '__validated_' in x['destination'])
    src=Path(model['destination']);before=hashlib.sha256(src.read_bytes()).hexdigest()
    target=paths.asset_path(name+'__catalog_'+before[:12]+'.blend')
    if target.exists():raise FileExistsError(target)
    bpy.ops.wm.open_mainfile(filepath=str(src))
    missing=[i.filepath for i in bpy.data.images if i.source=='FILE' and i.filepath and not Path(bpy.path.abspath(i.filepath)).is_file()]
    assert not missing,missing
    assert not bpy.data.libraries,'Linked libraries require explicit migration'
    bpy.context.scene.render.filepath=bpy.path.relpath(render['destination'],start=str(paths.ASSETS_DIR))
    bpy.context.preferences.filepaths.save_version=0
    paths.save_model(target)
    bpy.ops.wm.open_mainfile(filepath=str(target))
    assert Path(bpy.path.abspath(bpy.context.scene.render.filepath)).is_file()
    assert hashlib.sha256(src.read_bytes()).hexdigest()==before
    result.append({'catalog':str(target),'preview_relative':bpy.context.scene.render.filepath,'missing_resources':missing,'linked_libraries':0})
(report_path.parent/'catalog_resources.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('CATALOG_OK='+json.dumps(result))
