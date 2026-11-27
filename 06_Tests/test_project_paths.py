"""Blender background path acceptance tests. Never saves or renders a model."""
from pathlib import Path
import sys
import ast
import os
import json
import runpy
import tempfile
import hashlib
from unittest.mock import patch
import bpy

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'.project-root').is_file())
sys.path.insert(0,str(ROOT/'01_Scripts'))
import project_paths as paths
scripts=['create_tree_japanese_01.py','create_shrub_japanese_01.py',
         'upgrade_shrub_geometry_nodes.py','verify_shrub_geometry_nodes.py']
models=list(ROOT.rglob('*.blend'))
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in models}
report={'blender':bpy.app.version_string,'syntax':{},'imports':{},'paths':{},'interfaces':{}}
for name in scripts+['01_Scripts/project_paths.py']:
    p=(ROOT/name) if (ROOT/name).is_file() else paths.script_path(name)
    compile(p.read_text(encoding='utf-8-sig'),str(p),'exec')
    report['syntax'][name]='PASS'

# Execute every real import/bootstrap from two unrelated working directories.
old_cwd=Path.cwd(); old_argv=sys.argv[:]
with tempfile.TemporaryDirectory(prefix='blender_paths_') as temp:
    sandbox=Path(temp)
    try:
        for cwd in (sandbox,ROOT/'06_Tests'):
            os.chdir(cwd)
            for name in scripts:
                sys.argv=[str(paths.script_path(name)),'--paths-only']
                try: runpy.run_path(str(paths.script_path(name)),run_name='__main__')
                except SystemExit as exc: assert exc.code==0
                else: raise AssertionError(f'Path-only guard missing: {name}')
                assert paths.find_project_root(paths.script_path(name))==ROOT
                report['imports'][name]='PASS from two CWDs'
        # Test new-first, old fallback, and missing-input destination semantics
        # with isolated temporary fixtures, never touching real asset files.
        assets=sandbox/'02_Assets'; legacy=sandbox/'output'; scriptsdir=sandbox/'01_Scripts'
        assets.mkdir();legacy.mkdir();scriptsdir.mkdir()
        (sandbox/'.project-root').write_text('fixture')
        nested=scriptsdir/'nested';nested.mkdir()
        assert paths.find_project_root(nested/'example.py')==sandbox
        with patch.multiple(paths,ASSETS_DIR=assets,LEGACY_OUTPUT_DIR=legacy,
                            PROJECT_ROOT=sandbox,SCRIPTS_DIR=scriptsdir):
            assert paths.model_input('test.blend')==assets/'test.blend'
            (legacy/'test.blend').write_bytes(b'legacy fixture')
            assert paths.model_input('test.blend')==legacy/'test.blend'
            (assets/'test.blend').write_bytes(b'new fixture')
            assert paths.model_input('test.blend')==assets/'test.blend'
            (sandbox/'example.py').write_text('# root script')
            assert paths.script_path('example.py')==sandbox/'example.py'
            (scriptsdir/'example.py').write_text('# migrated script')
            assert paths.script_path('example.py')==scriptsdir/'example.py'
        report['compatibility']='PASS new-first / legacy fallback / missing / migrated scripts / nested marker'
    finally:
        os.chdir(old_cwd);sys.argv=old_argv

for name,category in [('Tree_Japanese_01','Trees'),('Shrub_Japanese_01','Shrubs')]:
    inp=paths.model_input(name+'.blend')
    assert inp.is_file()
    report['paths'][name]={'input':str(inp),'output':str(paths.asset_path(name+'.blend')),
                         'render':str(paths.render_dir(category)/(name+'.png'))}
    bpy.ops.wm.open_mainfile(filepath=str(inp))
    assert bpy.context.scene.objects
    if category=='Shrubs':
        g=bpy.data.node_groups['Leaf_Generator']
        interface=[{'name':s.name,'direction':s.in_out,'type':s.socket_type,
                    'default':s.default_value if s.socket_type=='NodeSocketFloat' else None}
                   for s in g.interface.items_tree if s.item_type=='SOCKET']
        expected=['Leaf Density','Leaf Scale','Scale Variation','Rotation Randomness','Leaf Color Variation','Branch Density']
        assert [s['name'] for s in interface if s['direction']=='INPUT' and s['type']=='NodeSocketFloat']==expected
        assert any(s['direction']=='OUTPUT' and s['name']=='Geometry' for s in interface)
        assert not any(n.bl_idname=='GeometryNodeRealizeInstances' for n in g.nodes)
        report['interfaces']={'sockets':interface,'nodes':len(g.nodes),'links':len(g.links),'realize_nodes':0}

# The existing verifier exercises the actual GN controls in memory only.
runpy.run_path(str(paths.script_path('verify_shrub_geometry_nodes.py')),run_name='__main__')
assert hashes=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in models}
assert set(models)==set(ROOT.rglob('*.blend'))
report['model_integrity']={'status':'PASS','sha256':hashes}
report['geometry_nodes_functional']='PASS (existing verifier)'
report['generation']='Not run: protects existing assets; no save/render during tests'
(ROOT/'06_Tests'/'path_refactor_results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('PATH_ACCEPTANCE_PASS='+json.dumps(report))
