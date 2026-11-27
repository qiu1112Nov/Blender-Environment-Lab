"""Repeatable isolated acceptance. --classify classifies only after all tests pass."""
from pathlib import Path
import bpy,os,sys,subprocess,json,hashlib,datetime,shutil,ast
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'.project-root').exists())
sys.path.insert(0,str(ROOT/'01_Scripts'))
import project_paths as paths
run=ROOT/'06_Tests'/('accept_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
run.mkdir()
env=os.environ.copy();env['BLENDER_LAB_RUN_DIR']=str(run)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
originals={str(p):sha(p) for d in ('output','02_Assets','08_Backups') for p in (ROOT/d).rglob('*') if p.is_file()}
report={'run':str(run),'steps':[],'status':'RUNNING','originals_before':originals}
names=['create_tree_japanese_01.py','create_shrub_japanese_01.py','upgrade_shrub_geometry_nodes.py','verify_shrub_geometry_nodes.py']
def child(label,args):
    command=[bpy.app.binary_path,'-b','--factory-startup','--python-exit-code','1']+args
    p=subprocess.run(command,cwd=run,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    (run/(label+'.log')).write_text(p.stdout,encoding='utf-8')
    report['steps'].append({'name':label,'exit':p.returncode,'command':command})
    print(label,p.returncode,flush=True)
    if p.returncode or 'ERROR' in p.stdout or 'Traceback' in p.stdout:raise RuntimeError(label+' failed; see log')
    return p.stdout
try:
    for name in names:
        p=paths.script_path(name);compile(p.read_text(encoding='utf-8-sig'),str(p),'exec')
        child('import_'+name,['--python',str(p),'--','--paths-only'])
    for kind in ('tree','shrub'):
        child('generate_'+kind,['--python',str(paths.script_path('create_'+kind+'_japanese_01.py'))])
        asset=('Tree' if kind=='tree' else 'Shrub')+'_Japanese_01'
        model=run/'02_Assets'/(asset+'.blend')
        assert model.is_file()
        code="""import bpy,json
from mathutils import Vector
name=ASSET
objects=list(bpy.data.collections[name].objects)
assert objects and bpy.context.scene.camera
assert all(o.location.length<1e-6 for o in objects)
missing=[i.filepath for i in bpy.data.images if i.source=='FILE' and i.filepath and not __import__('pathlib').Path(bpy.path.abspath(i.filepath)).is_file()]
assert not missing,missing
if name.startswith('Tree'):
 f=bpy.data.objects[name+'_Leaf_Canopy']; assert abs(max(v.co.z for v in f.data.vertices)-3)<1e-4
else:
 g=bpy.data.node_groups['Leaf_Generator']; assert len(g.nodes)==26 and len(g.links)==33
 assert sum(n.bl_idname=='GeometryNodeRealizeInstances' for n in g.nodes)==0
 assert len([s for s in g.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT' and s.socket_type=='NodeSocketFloat'])==6
 source=bpy.data.objects[name+'_Leaf_Source']; assert len(source.data.vertices)==54 and source.data.materials
print('REOPEN_OK',name,[(o.name,o.type) for o in objects])
""".replace('ASSET',repr(asset))
        child('reopen_'+kind,[str(model),'--python-expr',code])
    child('verify_GN',['--python',str(paths.script_path('verify_shrub_geometry_nodes.py'))])
    pngs=list((run/'04_Renders').rglob('*.png'))
    assert len(pngs)==5
    for p in pngs:
        im=bpy.data.images.load(str(p),check_existing=False)
        assert min(im.size)>0 and im.has_data
        bpy.data.images.remove(im)
    assert all(Path(p).is_file() and sha(Path(p))==h for p,h in originals.items())
    report['originals_unchanged']=True
    report['generated']=[{'path':str(p.relative_to(run)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in run.rglob('*') if p.is_file()]
    report['status']='PASS'
    if '--classify' in sys.argv:
        # Exclusive copies: retain legacy originals, version different content.
        classified=[]
        def copy_version(src,dest):
            dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists():
                if sha(src)==sha(dest):return
                dest=dest.with_name(dest.stem+'__'+sha(src)[:12]+dest.suffix)
            if not dest.exists():
                with src.open('rb') as a,dest.open('xb') as b:shutil.copyfileobj(a,b)
            classified.append({'source':str(src),'destination':str(dest),'sha256':sha(dest)})
        for p in (ROOT/'output').glob('*'):
            if p.suffix=='.blend':copy_version(p,ROOT/'02_Assets'/p.name)
            elif p.suffix=='.png':copy_version(p,ROOT/'04_Renders'/('Trees' if p.name.startswith('Tree') else 'Shrubs')/p.name)
        # Preserve tested outputs as independently named validation versions.
        for p in (run/'02_Assets').glob('*.blend'):
            copy_version(p,ROOT/'02_Assets'/(p.stem+'__validated_'+sha(p)[:12]+p.suffix))
        for p in (run/'04_Renders').rglob('*.png'):
            copy_version(p,ROOT/'04_Renders'/p.parent.name/(p.stem+'__validated_'+sha(p)[:12]+p.suffix))
        # Back up exact source before relocating; never replace existing scripts.
        backup=ROOT/'08_Backups'/run.name;backup.mkdir()
        for name in names:
            src=ROOT/name
            dest=ROOT/('06_Tests' if name.startswith('verify') else '01_Scripts')/name
            if src.exists():
                if dest.exists():raise FileExistsError(dest)
                shutil.copy2(src,backup/name)
                shutil.move(str(src),str(dest))
        report['classification']=classified
        report['source_backup']=str(backup)
except Exception as error:
    report['status']='FAILED';report['error']=repr(error)
finally:
    report['originals_unchanged']=all(Path(p).is_file() and sha(Path(p))==h for p,h in originals.items())
    (run/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print('REPORT='+str(run/'report.json'),flush=True)
if report['status']!='PASS':raise SystemExit(1)
