"""Read-only on-disk verification; control changes are in memory and not saved."""
from pathlib import Path
import sys
for _candidate in Path(__file__).resolve().parents:
    if (_candidate / '.project-root').is_file():
        sys.path.insert(0, str(_candidate / '01_Scripts'))
        break
else:
    raise RuntimeError(f'No .project-root found above {__file__}')
import project_paths as paths
import bpy
import json
import time

if '--paths-only' in sys.argv:
    print('PATHS_OK', __file__, paths.PROJECT_ROOT)
    raise SystemExit(0)
path=paths.model_input('Shrub_Japanese_01.blend')
bpy.ops.wm.open_mainfile(filepath=str(path))
o=bpy.data.objects['Shrub_Japanese_01_Leaf_Shoot_Curves']
m=o.modifiers['Leaf_Generator']; g=m.node_group
keys={s.name:s.identifier for s in g.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
def stats():
    o.update_tag(refresh={'OBJECT','DATA','TIME'})
    bpy.context.scene.frame_set(bpy.context.scene.frame_current+1)
    bpy.context.view_layer.update()
    start=time.perf_counter()
    d=bpy.context.evaluated_depsgraph_get()
    count=0; scales=[]
    for ins in d.object_instances:
        if ins.is_instance and ins.object.type=='MESH' and any(x and x.name=='Shrub_Japanese_01_GN_Leaf_Material' for x in ins.object.data.materials):
            count+=1; scales.append(ins.matrix_world.to_scale().x)
    return count, sum(scales)/max(1,count), round(time.perf_counter()-start,3)

base=stats()
m[keys['Leaf Density']]=42.5
half=stats(); assert 0<half[0]<base[0],half
m[keys['Leaf Density']]=0
zero=stats(); assert zero[0]==0,zero
m[keys['Leaf Density']]=85
m[keys['Branch Density']]=0
branches_zero=stats(); assert branches_zero[0]==0,branches_zero
m[keys['Branch Density']]=1
m[keys['Leaf Scale']]=.465
small=stats(); assert abs(small[1]/base[1]-.5)<.01,small
m[keys['Leaf Scale']]=.93
mat=bpy.data.materials['Shrub_Japanese_01_GN_Leaf_Material']
m[keys['Leaf Color Variation']]=.2
stats()
shader=mat.evaluated_get(bpy.context.evaluated_depsgraph_get())
mix=next(n for n in shader.node_tree.nodes if n.type=='MIX_RGB')
assert abs(mix.inputs[0].default_value-.2)<.001,mix.inputs[0].default_value
assert all(n.bl_idname!='GeometryNodeRealizeInstances' for n in g.nodes)
assert bpy.data.collections['Shrub_Japanese_01_Legacy_Backup'].hide_render
print('PARAMETER_TESTS='+json.dumps({'base':base,'half_density':half,'zero_density':zero,
    'zero_branch_density':branches_zero,'half_scale':small,'color_factor':mix.inputs[0].default_value,
    'realize_nodes':0,'legacy_backup_preserved':True}))
