from pathlib import Path
import bpy,subprocess,json,os,datetime
root=next(p for p in Path(__file__).resolve().parents if (p/'.project-root').exists())
base=root/'06_Tests'/('thumbnail_probe_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
base.mkdir()
results=[]
for mode,local in [('AUTO',False),('AUTO',True),('NONE',False)]:
    target=base/(mode+str(local)+'.blend')
    env=os.environ.copy()
    if local:
        cache=base/'cache';cache.mkdir(exist_ok=True)
        env['XDG_CACHE_HOME']=str(cache)
    code="import bpy; bpy.context.preferences.filepaths.file_preview_type="+repr(mode)+"; bpy.ops.wm.save_as_mainfile(filepath="+repr(str(target))+")"
    p=subprocess.run([bpy.app.binary_path,'-b','--factory-startup','--python-exit-code','1','--python-expr',code],cwd=base,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
    text=p.stdout+p.stderr
    (base/(mode+str(local)+'.log')).write_text(text,encoding='utf-8')
    results.append({'mode':mode,'local_cache':local,'exit':p.returncode,'error':'ERROR' in text,'saved':target.exists(),'log':text})
(base/'results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps(results));print('DIAGNOSTIC_DIR='+str(base))
