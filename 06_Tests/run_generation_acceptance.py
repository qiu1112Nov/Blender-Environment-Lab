"""Actual generation acceptance; exclusive outputs, stop on first error.

Run via Blender --background --factory-startup --python-exit-code 1 --python.
No original script or model is repaired or modified by this runner.
"""
from pathlib import Path
from datetime import datetime
import subprocess
import hashlib
import json
import sys
import bpy

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'.project-root').is_file())
sys.path.insert(0,str(ROOT/'01_Scripts'))
import project_paths as paths
stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
report_file=ROOT/'06_Tests'/('actual_run_'+stamp+'.json')
log_file=ROOT/'06_Tests'/('actual_run_'+stamp+'.log')
expected=[paths.asset_path('Tree_Japanese_01.blend'),paths.TREE_RENDERS_DIR/'Tree_Japanese_01.png',
          paths.asset_path('Shrub_Japanese_01.blend')]
expected += [paths.SHRUB_RENDERS_DIR/('Shrub_Japanese_01'+s+'.png') for s in ('','_front','_side','_top')]
old=[paths.legacy_output_path(n+'.blend') for n in ('Tree_Japanese_01','Shrub_Japanese_01','Nature_Assets')]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before={str(p):digest(p) for p in old}
existing={str(p):digest(p) for d in (paths.ASSETS_DIR,paths.RENDERS_DIR) for p in d.rglob('*') if p.is_file()}
report={'project':str(ROOT),'blender':bpy.app.version_string,'cwd_for_child':str(ROOT.parent),
        'status':'RUNNING','old_sha256_before':before,'preexisting_new_files':existing,'steps':[],
        'report':str(report_file),'log':str(log_file)}
def run(label,args):
    command=[bpy.app.binary_path,'--background','--factory-startup','--python-exit-code','1']+args
    step={'label':label,'command':command};report['steps'].append(step)
    with log_file.open('a',encoding='utf-8') as log:
        log.write('\nSTEP '+label+'\n');log.flush()
        process=subprocess.Popen(command,cwd=ROOT.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                 text=True,encoding='utf-8',errors='replace')
        failure=None
        for line in process.stdout:
            log.write(line);log.flush()
            print(line.rstrip(),flush=True)
            if 'ERROR' in line or 'Traceback (most recent call last)' in line:
                failure=line.strip()
                process.terminate()
                break
        code=process.wait()
        step['exit_code']=code
        if failure:step['error']=failure
        if failure or code!=0:raise RuntimeError(label+': '+(failure or 'exit code '+str(code)))

try:
    conflicts=[str(p) for p in expected if p.exists()]
    report['preflight']={'expected_outputs':[str(p) for p in expected],'conflicts':conflicts}
    if conflicts:raise RuntimeError('Output conflict; nothing executed: '+repr(conflicts))
    log_file.open('x',encoding='utf-8').close()
    for kind in ('tree','shrub'):
        name='create_'+kind+'_japanese_01.py'
        # Recheck destinations immediately before each generation step.
        relevant=expected[:2] if kind=='tree' else expected[2:]
        if any(p.exists() for p in relevant):raise RuntimeError('Destination appeared before '+name)
        run(name,['--python',str(paths.script_path(name))])
        if not all(p.is_file() and p.stat().st_size>0 for p in relevant):
            raise RuntimeError('Missing or empty output after '+name)
        model=paths.asset_path(('Tree' if kind=='tree' else 'Shrub')+'_Japanese_01.blend')
        # Read-only inspection in a fresh Blender process, no saves or repairs.
        inspect="""import bpy,json
from mathutils import Vector
name='Tree_Japanese_01' if KIND=='tree' else 'Shrub_Japanese_01'
c=bpy.data.collections[name]
objects=list(c.objects)
assert objects and bpy.context.scene.camera
assert all(o.location.length<1e-6 for o in objects)
result={'asset':name,'objects':[(o.name,o.type) for o in objects],
        'engine':bpy.context.scene.render.engine,'render_path':bpy.context.scene.render.filepath}
if KIND=='tree':
    f=bpy.data.objects[name+'_Leaf_Canopy']
    assert len(f.data.vertices)>1000
    assert abs(max(v.co.z for v in f.data.vertices)-3)<1e-4
    assert all(o.data.materials for o in objects if o.type=='MESH')
    result['height_m']=max(v.co.z for v in f.data.vertices)
else:
    g=bpy.data.node_groups['Leaf_Generator']
    result['nodes']=len(g.nodes);result['links']=len(g.links)
    result['interface']=[(s.name,s.in_out,s.socket_type) for s in g.interface.items_tree if s.item_type=='SOCKET']
    assert not any(n.bl_idname=='GeometryNodeRealizeInstances' for n in g.nodes)
    assert bpy.data.objects[name+'_Leaf_Source'].data.materials
    result['instances']=sum(i.is_instance for i in bpy.context.evaluated_depsgraph_get().object_instances)
    assert result['instances']>1000
print('REOPEN_RESULT='+json.dumps(result))
""".replace('KIND',repr(kind))
        run('reopen_'+kind,[str(model),'--python-expr',inspect])
    run('verify_shrub_geometry_nodes.py',['--python',str(paths.script_path('verify_shrub_geometry_nodes.py'))])
    report['status']='PASS'
except Exception as error:
    report['status']='STOPPED_ON_ERROR'
    report['error']=str(error)
finally:
    after={str(p):digest(p) for p in old}
    report['old_sha256_after']=after
    report['old_models_unchanged']=before==after
    report['preexisting_new_files_unchanged']=all(Path(p).is_file() and digest(Path(p))==h for p,h in existing.items())
    report['generated_files']=[{'path':str(p),'exists':p.is_file(),'bytes':p.stat().st_size if p.is_file() else 0,
                               'sha256':digest(p) if p.is_file() else None} for p in expected]
    with report_file.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print('ACCEPTANCE_REPORT='+str(report_file),flush=True)
    print('ACCEPTANCE_STATUS='+report['status'],flush=True)
    print('OLD_MODELS_UNCHANGED='+str(report['old_models_unchanged']),flush=True)
if report['status']!='PASS':raise SystemExit(1)
