"""Non-destructive GN upgrade. Run using Blender --background --python.

The original shrub meshes remain in a hidden Legacy_Backup collection.
Shared leaf instances are generated along real branch curves, without realization.
"""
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
import math
import random
import json
import hashlib
import sys
from mathutils import Vector

ROOT=paths.PROJECT_ROOT
OUT=paths.ASSETS_DIR
RENDER_OUT=paths.render_dir('Shrubs')
if '--paths-only' in sys.argv:
    print('PATHS_OK', __file__, paths.PROJECT_ROOT)
    raise SystemExit(0)

NAME='Shrub_Japanese_01'
BLEND_INPUT=paths.model_input(NAME+'.blend')
BLEND=paths.asset_path(NAME+'.blend')
TREE=paths.model_input('Tree_Japanese_01.blend')
tree_hash=hashlib.sha256(TREE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(BLEND_INPUT))
scene=bpy.context.scene
stage=bpy.data.collections[NAME+'_PREVIEW_ONLY']
stage_snapshot=[(o.name,tuple(x for row in o.matrix_world for x in row)) for o in stage.objects]
rng=random.Random(4012)
asset=bpy.data.collections[NAME]
backup=bpy.data.collections.get(NAME+'_Legacy_Backup')
if backup is None:
    backup=bpy.data.collections.new(NAME+'_Legacy_Backup')
    scene.collection.children.link(backup)
    for suffix in ('Stems_Branches','Layered_Foliage'):
        obj=bpy.data.objects[NAME+'_'+suffix]
        for col in list(obj.users_collection): col.objects.unlink(obj)
        backup.objects.link(obj)
        obj.name=NAME+'_'+suffix+'_Legacy'
backup.hide_render=True
backup.hide_viewport=True
oldwood=bpy.data.objects[NAME+'_Stems_Branches_Legacy']
oldleaf=bpy.data.objects[NAME+'_Layered_Foliage_Legacy']
bark=oldwood.data.materials[0]

def object_data(name,data,collection=asset):
    obj=bpy.data.objects.get(name)
    if obj:
        for mod in list(obj.modifiers): obj.modifiers.remove(mod)
        old=obj.data
        obj.data=data
        if old.users==0:
            if isinstance(old,bpy.types.Mesh): bpy.data.meshes.remove(old)
            elif isinstance(old,bpy.types.Curve): bpy.data.curves.remove(old)
    else:
        obj=bpy.data.objects.new(name,data)
        collection.objects.link(obj)
    return obj

def curves(name,paths):
    data=bpy.data.curves.new(name+'_Curves','CURVE')
    data.dimensions='3D'
    data.resolution_u=3
    for coords,radii in paths:
        spline=data.splines.new('BEZIER')
        spline.bezier_points.add(len(coords)-1)
        for p,co,r in zip(spline.bezier_points,coords,radii):
            p.co=co
            p.handle_left_type='AUTO'
            p.handle_right_type='AUTO'
            p.radius=r
    return object_data(name,data)

# The entry script owns the botanical crown profile. Standalone upgrade runs
# load only that function, without executing the entry script recursively.
if 'CROWN_PATH_FACTORY' not in globals():
    import ast
    code=ast.parse((paths.script_path('create_shrub_japanese_01.py')).read_text(encoding='utf-8'))
    factory=next(n for n in code.body if isinstance(n,ast.FunctionDef) and n.name=='rounded_crown_paths')
    exec(compile(ast.Module(body=[factory],type_ignores=[]),str(paths.script_path('create_shrub_japanese_01.py')),'exec'))
    CROWN_PATH_FACTORY=rounded_crown_paths
main_paths,shoot_paths,crown_center=CROWN_PATH_FACTORY(rng)
core=curves(NAME+'_Branch_Curves',main_paths)
core.data.bevel_depth=1
core.data.bevel_resolution=1
core.data.resolution_u=3
core.data.materials.append(bark)

shoots=curves(NAME+'_Leaf_Shoot_Curves',shoot_paths)

# A small closed 3D leaf, local +X from petiole to pointed tip.
v=[]; f=[]
sections=7
for side in (1,-1):
    for i in range(sections):
        t=i/(sections-1)
        x=.008+.052*t
        width=.0115*math.sin(math.pi*t)**.85+.00012
        for cross in (-1,0,1):
            arch=.0038*math.sin(math.pi*t)+.002*t*t
            ridge=.0018*math.sin(math.pi*t)*(1-abs(cross))
            v.append((x,cross*width,arch+ridge+side*.00016))
for side in range(2):
    offset=side*sections*3
    for i in range(sections-1):
        for j in range(2):
            a=offset+i*3+j
            face=(a,a+3,a+4,a+1)
            f.append(face if side==0 else tuple(reversed(face)))
edge=[i*3 for i in range(sections)]+[(sections-1)*3+1]+[i*3+2 for i in reversed(range(sections))]+[1]
for a,b in zip(edge,edge[1:]+edge[:1]): f.append((a,b,b+21,a+21))
# Short tapered petiole, merged into the blade visually; shared with every leaf.
start=len(v)
for x,r,z in ((0,.0007,0),(.010,.00045,.0005)):
    for j in range(6):
        a=j*math.tau/6
        v.append((x,r*math.cos(a),z+r*math.sin(a)))
for j in range(6): f.append((start+j,start+(j+1)%6,start+(j+1)%6+6,start+j+6))
f.extend([tuple(start+j for j in reversed(range(6))),tuple(start+6+j for j in range(6))])
mesh=bpy.data.meshes.new(NAME+'_Pointed_Leaf_SharedMesh')
mesh.from_pydata(v,[],f); mesh.update()
source=object_data(NAME+'_Leaf_Source',mesh)
source.hide_render=True
source.hide_set(True)
source['description']='Closed curved oval pointed blade, raised midrib and petiole; shared instance source'
for p in mesh.polygons: p.use_smooth=True

group=bpy.data.node_groups.get('Leaf_Generator')
if group is None: group=bpy.data.node_groups.new('Leaf_Generator','GeometryNodeTree')
else:
    group.nodes.clear()
    group.interface.clear()
group.is_modifier=True
def socket(name,typ,default=None,minimum=None,maximum=None):
    s=group.interface.new_socket(name=name,in_out='INPUT',socket_type=typ)
    if default is not None:s.default_value=default
    if minimum is not None:s.min_value=minimum
    if maximum is not None:s.max_value=maximum
    return s
socket('Geometry','NodeSocketGeometry')
settings=[('Leaf Density',85.,0.,400.),('Leaf Scale',.93,.1,2.),
          ('Scale Variation',.28,0.,.8),('Rotation Randomness',.65,0.,1.5),
          ('Leaf Color Variation',.8,0.,1.),('Branch Density',1.,0.,1.)]
inputs={n:socket(n,'NodeSocketFloat',d,lo,hi) for n,d,lo,hi in settings}
group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
nodes=group.nodes; links=group.links
def node(typ,label,x,y):
    n=nodes.new(typ); n.label=label; n.location=(x,y); n.width=190
    return n
def link(a,out,b,inp):links.new(a.outputs[out],b.inputs[inp])
def mathnode(op,label,x,y):
    n=node('ShaderNodeMath',label,x,y);n.operation=op;return n
gin=node('NodeGroupInput','Exposed botanical controls',-1200,500)
gout=node('NodeGroupOutput','Instances + curve twigs',1450,450)
randbranch=node('FunctionNodeRandomValue','Stable per-branch selection',-1200,100)
randbranch.data_type='FLOAT';randbranch.inputs['Seed'].default_value=41
compare=mathnode('GREATER_THAN','Branch Density mask',-960,100)
link(randbranch,'Value',compare,0);link(gin,'Branch Density',compare,1)
delete=node('GeometryNodeDeleteGeometry','Keep selected shoot curves',-720,500)
delete.domain='CURVE';link(gin,'Geometry',delete,'Geometry');link(compare,0,delete,'Selection')
spacing=mathnode('DIVIDE','Metres between leaves = 1 / density',-960,-100)
safe_density=mathnode('MAXIMUM','Safe zero-density spacing',-1200,-130)
safe_density.inputs[1].default_value=.001;link(gin,'Leaf Density',safe_density,0)
spacing.inputs[0].default_value=1.;link(safe_density,0,spacing,1)
points=node('GeometryNodeCurveToPoints','Leaves distributed along real shoots',-460,500)
points.mode='LENGTH';link(delete,'Geometry',points,'Curve');link(spacing,0,points,'Length')
info=node('GeometryNodeObjectInfo','Single shared three-dimensional leaf',-180,80)
info.transform_space='ORIGINAL';info.inputs['Object'].default_value=source
info.inputs['As Instance'].default_value=False
position=node('GeometryNodeInputPosition','Radial outward direction',-720,-400)
radial=node('ShaderNodeVectorMath','Outward from shrub core',-460,-300)
radial.operation='SUBTRACT';radial.inputs[1].default_value=crown_center
link(position,'Position',radial,0)
align=node('FunctionNodeAlignEulerToVector','Leaf +X points outward',-180,-280)
align.axis='X';link(radial,'Vector',align,'Vector')
randscale=node('FunctionNodeRandomValue','Per-leaf scale',-460,-600)
randscale.data_type='FLOAT';randscale.inputs['Seed'].default_value=16
low=mathnode('SUBTRACT','Scale minimum',-960,-650);low.inputs[0].default_value=1
high=mathnode('ADD','Scale maximum',-960,-830);high.inputs[0].default_value=1
link(gin,'Scale Variation',low,1);link(gin,'Scale Variation',high,1)
link(low,0,randscale,'Min');link(high,0,randscale,'Max')
scale=mathnode('MULTIPLY','Master leaf scale',-180,-580)
link(randscale,'Value',scale,0);link(gin,'Leaf Scale',scale,1)
instance=node('GeometryNodeInstanceOnPoints','Shared mesh, no realization',120,500)
link(points,'Points',instance,'Points');link(info,'Geometry',instance,'Instance')
link(align,'Rotation',instance,'Rotation');link(scale,0,instance,'Scale')
enabled=mathnode('GREATER_THAN','Zero density disables leaves',-180,320)
enabled.inputs[1].default_value=0;link(gin,'Leaf Density',enabled,0)
link(enabled,0,instance,'Selection')
randrot=node('FunctionNodeRandomValue','Local roll / yaw / pitch',120,-250)
randrot.data_type='FLOAT_VECTOR'
randrot.inputs['Min'].default_value=(-2.5,-.8,-.8)
randrot.inputs['Max'].default_value=(2.5,.8,.8)
randrot.inputs['Seed'].default_value=67
rotamount=node('ShaderNodeVectorMath','Rotation Randomness amount',370,-200)
rotamount.operation='SCALE';link(randrot,'Value',rotamount,0);link(gin,'Rotation Randomness',rotamount,'Scale')
rotate=node('GeometryNodeRotateInstances','Natural local leaf rotation',620,500)
rotate.inputs['Local Space'].default_value=True
link(instance,'Instances',rotate,'Instances');link(rotamount,'Vector',rotate,'Rotation')
profile=node('GeometryNodeCurvePrimitiveCircle','Thin tapered twig profile',-450,900)
profile.inputs['Resolution'].default_value=6;profile.inputs['Radius'].default_value=1
tubes=node('GeometryNodeCurveToMesh','Spline radii taper each twig',-180,900)
link(delete,'Geometry',tubes,'Curve');link(profile,'Curve',tubes,'Profile Curve')
tubes.inputs['Fill Caps'].default_value=True
radius=node('GeometryNodeInputRadius','Blender 5.1 explicit spline radius',-450,1120)
link(radius,'Radius',tubes,'Scale')
setmat=node('GeometryNodeSetMaterial','Existing umber bark',120,900)
setmat.inputs['Material'].default_value=bark;link(tubes,'Mesh',setmat,'Geometry')
join=node('GeometryNodeJoinGeometry','Curve branches + retained instances',1160,500)
link(setmat,'Geometry',join,'Geometry');link(rotate,'Instances',join,'Geometry');link(join,'Geometry',gout,'Geometry')
mod=shoots.modifiers.new('Leaf_Generator','NODES');mod.node_group=group
for n,d,lo,hi in settings:mod[inputs[n].identifier]=d

# Per-instance Object Info Random is supported by Cycles; the variation driver
# reads the exposed GN input directly, without needing Realize Instances.
mat=bpy.data.materials.get(NAME+'_GN_Leaf_Material')
if mat is None:
    mat=bpy.data.materials.new(NAME+'_GN_Leaf_Material')
    mat.use_nodes=True
    mat.node_tree.nodes.clear(); mn=mat.node_tree.nodes; ml=mat.node_tree.links
    out=mn.new('ShaderNodeOutputMaterial');out.location=(650,0)
    p=mn.new('ShaderNodeBsdfPrincipled');p.location=(380,0)
    p.inputs['Roughness'].default_value=.7;p.inputs['Subsurface Weight'].default_value=.035
    oi=mn.new('ShaderNodeObjectInfo');oi.location=(-600,0)
    ramp=mn.new('ShaderNodeValToRGB');ramp.location=(-350,0)
    colors=[(.068,.125,.057,1),(.105,.175,.075,1),(.155,.225,.102,1),(.205,.270,.135,1),(.115,.190,.105,1)]
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i,color in enumerate(colors):
        e=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(i/4)
        e.position=i/4;e.color=color
    mix=mn.new('ShaderNodeMixRGB');mix.location=(50,0)
    mix.inputs[1].default_value=colors[1]
    ml.new(oi.outputs['Random'],ramp.inputs['Fac']);ml.new(ramp.outputs['Color'],mix.inputs[2])
    ml.new(mix.outputs[0],p.inputs['Base Color']);ml.new(p.outputs['BSDF'],out.inputs['Surface'])
else:
    mix=next(n for n in mat.node_tree.nodes if n.type=='MIX_RGB')
driver=mix.inputs[0].driver_add('default_value').driver
driver.type='AVERAGE'
for variable in list(driver.variables): driver.variables.remove(variable)
var=driver.variables.new();var.name='variation';var.type='SINGLE_PROP'
var.targets[0].id=shoots
var.targets[0].data_path='modifiers["Leaf_Generator"]["'+inputs['Leaf Color Variation'].identifier+'"]'
mesh.materials.append(mat)
group.use_fake_user=True
source.asset_mark();group.asset_mark()
source.asset_data.description='Shared 3D leaf with petiole, pointed oval blade, central ridge and curvature.'
shoots['units']='metres';shoots['system']='Leaf_Generator: retained instances along tapered branch curves'
for o in scene.objects:o.select_set(False)
shoots.select_set(True);bpy.context.view_layer.objects.active=shoots
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
instances=[(i.matrix_world.copy(),tuple(tuple(c) for c in i.object.bound_box))
           for i in dg.object_instances if i.is_instance and i.parent and i.parent.original==shoots
           and i.object.type=='MESH' and any(m and m.name==mat.name for m in i.object.data.materials)]
assert len(instances)>1000, len(instances)
bounds=[]
for matrix,box in instances:
    bounds.extend(matrix@Vector(c) for c in box)
lo=[min(v[i] for v in bounds) for i in range(3)];hi=[max(v[i] for v in bounds) for i in range(3)]
print('GN_RESULT='+json.dumps({'nodes':len(nodes),'links':len(links),'leaf_source_vertices':len(mesh.vertices),
    'leaf_instances':len(instances),'foliage_bounds_min':lo,'foliage_bounds_max':hi,
    'core_curves':len(main_paths),'shoot_curves':len(shoot_paths),
    'controls':{n:mod[inputs[n].identifier] for n,d,mi,ma in settings},'realize_nodes':sum(n.bl_idname=='GeometryNodeRealizeInstances' for n in nodes)}))
paths.prepare_asset_dirs('Shrubs')
bpy.context.preferences.filepaths.save_version=0
assert stage_snapshot==[(o.name,tuple(x for row in o.matrix_world for x in row)) for o in stage.objects]
scene.render.filepath=str(RENDER_OUT/(NAME+'.png'))
paths.save_model(filepath=str(BLEND))
if '--no-render' in sys.argv:
    print('UPGRADE_SAVED: default geometry unchanged; render skipped')
    raise SystemExit(0)
bpy.ops.render.render(write_still=True)
camera=scene.camera
scene.render.resolution_x=800;scene.render.resolution_y=800;scene.cycles.samples=24
camera.data.ortho_scale=1.95
for label,loc in [('front',(0,-5,1.0)),('side',(5,0,1.0)),('top',(0,0,5))]:
    camera.location=loc
    camera.rotation_euler=(Vector((0,0,.46))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(RENDER_OUT/(NAME+'_'+label+'.png'))
    bpy.ops.render.render(write_still=True)
assert hashlib.sha256(TREE.read_bytes()).hexdigest()==tree_hash
print('UPGRADE_OK: legacy meshes retained, tree unchanged, blend and four previews saved')
