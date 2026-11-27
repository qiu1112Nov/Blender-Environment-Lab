"""BLEND ARCHIVE: deterministic natural shrub; Blender 5.1 background entry.

Copies staging and shader settings from Tree_Japanese_01 without saving it.
Only Shrub_Japanese_01 outputs are written. Units are metres.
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
import random
import math
import json
import hashlib
import bpy
from mathutils import Vector

ROOT=paths.PROJECT_ROOT
OUT=paths.ASSETS_DIR
RENDER_OUT=paths.render_dir('Shrubs')
if '--paths-only' in sys.argv:
    print('PATHS_OK', __file__, paths.PROJECT_ROOT)
    raise SystemExit(0)

NAME='Shrub_Japanese_01'
REFERENCE=paths.model_input('Tree_Japanese_01.blend')
reference_hash=hashlib.sha256(REFERENCE.read_bytes()).hexdigest()
import sys
import runpy

def rounded_crown_paths(rng):
    """Layered, slightly oblate organic crown; curves only, no leaf-ball mesh.

    Metre-scale envelope, independent of the old tiered canopy. Fibonacci
    directions avoid a privileged apex; nested shells fill the crown volume.
    """
    center=Vector((0,0,.57))
    radii=Vector((.70,.66,.50))
    golden=math.pi*(3-math.sqrt(5))
    def point(direction,depth):
        d=direction
        a=math.atan2(d.y,d.x)
        # Broad low-amplitude undulations, never a separate peaked top lobe.
        wave=1+.022*math.sin(3*a+.8)*(1-d.z*d.z)+.015*math.cos(2*a-1)*d.z
        lower=.86+.14*max(0,min(1,(d.z+.85)/1.2))
        return center+Vector((d.x*radii.x*lower,d.y*radii.y*lower,d.z*radii.z))*depth*wave
    core_paths=[]
    supports=[]
    for i in range(24):
        z=-.65+1.50*(i+.5)/24
        a=i*golden+.3
        d=Vector((math.sqrt(1-z*z)*math.cos(a),math.sqrt(1-z*z)*math.sin(a),z))
        tip=point(d,.64)
        root=Vector((.025*math.cos(a),.025*math.sin(a),.006))
        shoulder=Vector((tip.x*.30,tip.y*.30,.22+tip.z*.20))
        mid=shoulder.lerp(tip,.55)+Vector((.025*math.sin(a),-.02*math.cos(a),.012))
        coords=[root,shoulder,mid,tip]
        core_paths.append((coords,[.013,.008,.004,.0018]))
        supports.extend(coords[1:])
    shoots=[]
    for layer,(count,depth) in enumerate(((96,.12),(144,.34),(144,.55),(192,.78),(240,.96))):
        for i in range(count):
            z=1-2*(i+.5)/count
            a=i*golden+layer*.83
            d=Vector((math.sqrt(1-z*z)*math.cos(a),math.sqrt(1-z*z)*math.sin(a),z))
            end=point(d,depth+rng.uniform(-.018,.018))
            anchor=min(supports,key=lambda p:(p-end).length).copy()
            sideways=Vector((-d.y,d.x,.12)).normalized()*rng.uniform(.015,.035)
            coords=[anchor,anchor.lerp(end,.30)+sideways,
                    anchor.lerp(end,.68)+sideways*.7,end]
            shoots.append((coords,[.0017,.0012,.00065,.00018]))
    return core_paths,shoots,tuple(center)

# Existing assets now use the non-destructive Geometry Nodes upgrade path.
# --legacy explicitly rebuilds the former mesh version when needed for comparison.
if '--legacy' not in sys.argv and paths.model_input(NAME+'.blend').exists():
    runpy.run_path(str(paths.script_path('upgrade_shrub_geometry_nodes.py')),run_name='__main__',
                   init_globals={'CROWN_PATH_FACTORY':rounded_crown_paths})
    raise SystemExit(0)
bpy.ops.wm.open_mainfile(filepath=str(REFERENCE))
scene=bpy.context.scene
scene.name=NAME+'_Scene'
random.seed(20941)

# Keep the reference's actual shader graphs, colour management and light rig.
bark=bpy.data.materials['Bark_Deep_Umber'].copy()
bark.name=NAME+'_Bark_Umber'
greens=[]
for i in range(5):
    mat=bpy.data.materials['Foliage_'+str(i+1)].copy()
    mat.name=NAME+'_Leaves_'+['DeepGreen','MossGreen','SageGreen','LightGreen','GrayGreen'][i]
    greens.append(mat)
stage=bpy.data.collections['PREVIEW_ONLY']
stage.name=NAME+'_PREVIEW_ONLY'
for obj in list(scene.objects):
    if obj not in list(stage.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
for col in list(bpy.data.collections):
    if col != stage:
        bpy.data.collections.remove(col)
for obj in stage.objects:
    obj.name=NAME+'_'+obj.name
    if obj.data:
        obj.data.name=NAME+'_'+obj.data.name
    if obj.type=='MESH':
        for slot in obj.material_slots:
            if slot.material:
                m=slot.material.copy()
                m.name=NAME+'_Preview_Ground_Material'
                slot.material=m
scene.world=scene.world.copy()
scene.world.name=NAME+'_Preview_World'
asset=bpy.data.collections.new(NAME)
scene.collection.children.link(asset)

wood_v,wood_f=[],[]
leaf_v,leaf_f,leaf_material=[],[],[]

def branch(start,end,radius,bend):
    start,end=Vector(start),Vector(end)
    points=[]
    for i in range(10):
        t=i/9
        p=start.lerp(end,t)
        p+=Vector((bend*math.sin(math.pi*t),-.4*bend*math.sin(math.pi*t),-.025*math.sin(math.pi*t)))
        points.append(p)
    first=len(wood_v)
    sides=8
    for i,c in enumerate(points):
        tangent=(points[min(i+1,9)]-points[max(0,i-1)]).normalized()
        x=tangent.cross(Vector((0,1,0))).normalized()
        y=tangent.cross(x).normalized()
        r=radius*(1-i/10)**1.25+.0008
        for j in range(sides):
            a=j*math.tau/sides
            wood_v.append(tuple(c+r*(x*math.cos(a)+y*math.sin(a))))
    for i in range(9):
        for j in range(sides):
            a=first+i*sides+j
            b=first+i*sides+(j+1)%sides
            wood_f.append((a,b,b+sides,a+sides))
    wood_f.append(tuple(first+j for j in reversed(range(sides))))
    wood_f.append(tuple(first+9*sides+j for j in range(sides)))

clusters=[]
# Broad, low outline, with unequal lobes and a displaced, softly rounded crown.
for ring,count,base_z,rx,rz,phase in [
    (.39,8,.35,.28,.24,.23),
    (.25,7,.62,.27,.23,.66),
    (.08,3,.78,.26,.20,.1)]:
    for i in range(count):
        a=phase+i*math.tau/count+random.uniform(-.16,.16)
        r=ring*random.uniform(.88,1.12)
        c=Vector((r*math.cos(a),r*.83*math.sin(a),base_z+random.uniform(-.055,.045)))
        extent=Vector((rx*random.uniform(.90,1.10),rx*random.uniform(.77,.94),rz*random.uniform(.87,1.08)))
        clusters.append((c,extent))
        root=Vector((.035*math.cos(a),.035*math.sin(a),.008))
        fork=Vector((c.x*.43,c.y*.43,c.z*.56))
        branch(root,fork,.015 if base_z>.5 else .011,random.uniform(-.045,.045))
        branch(fork,c,.007,random.uniform(-.045,.045))
        for j in range(3):
            aa=a+j*2.1
            tip=c+Vector((extent.x*.65*math.cos(aa),extent.y*.65*math.sin(aa),random.uniform(-.06,.10)))
            branch(fork.lerp(c,.65),tip,.0033,.018)

def leaf(pos,size):
    a=random.uniform(0,math.tau)
    long=Vector((math.cos(a),math.sin(a),random.uniform(-.55,.55))).normalized()*size
    wide=Vector((-math.sin(a),math.cos(a),0))*size*.31
    first=len(leaf_v)
    # Five-vertex folded broadleaf: four triangles, no textures or alpha planes.
    leaf_v.extend(tuple(v) for v in (pos-long*.5,pos+wide,pos+long*.5,pos-wide,pos+Vector((0,0,size*.10))))
    color=random.choices(range(5),weights=(20,27,22,12,19))[0]
    for j in range(4):
        leaf_f.append((first+j,first+(j+1)%4,first+4))
        leaf_material.append(color)

for c,extent in clusters:
    for j in range(550):
        d=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized()
        # Distribute throughout the volume, with a soft denser outer layer.
        r=random.random()**(.38 if j%3 else .65)
        irregularity=1+.075*math.sin(d.x*8+d.y*11)
        p=c+Vector((d.x*extent.x,d.y*extent.y,d.z*extent.z))*r*irregularity
        leaf(p,random.uniform(.036,.063))

def mesh(name,vs,fs,materials):
    data=bpy.data.meshes.new(name+'_Mesh')
    data.from_pydata(vs,[],fs)
    data.update()
    obj=bpy.data.objects.new(name,data)
    asset.objects.link(obj)
    for m in materials: data.materials.append(m)
    return obj

wood=mesh(NAME+'_Stems_Branches',wood_v,wood_f,[bark])
foliage=mesh(NAME+'_Layered_Foliage',leaf_v,leaf_f,greens)
for p in wood.data.polygons: p.use_smooth=True
for p,idx in zip(foliage.data.polygons,leaf_material): p.material_index=idx
coords=[v.co for o in (wood,foliage) for v in o.data.vertices]
lo=[min(v[i] for v in coords) for i in range(3)]
hi=[max(v[i] for v in coords) for i in range(3)]
scale_xy=1.5/max(hi[0]-lo[0],hi[1]-lo[1])
scale_z=1/(hi[2]-lo[2])
for obj in (wood,foliage):
    for v in obj.data.vertices:
        v.co.x*=scale_xy
        v.co.y*=scale_xy
        v.co.z=(v.co.z-lo[2])*scale_z
    obj['asset_name']=NAME
    obj['units']='metres'
    obj['origin']='ground center'
    obj.asset_mark()
    obj.asset_data.description='Japanese natural mound shrub. Paired stems and layered foliage; 1m height, 1.5m width.'

# Unused reference datablocks are removed, preventing tree material-name leaks.
for data in list(bpy.data.meshes):
    if data.users==0: bpy.data.meshes.remove(data)
for mat in list(bpy.data.materials):
    if mat.users==0: bpy.data.materials.remove(mat)
camera=scene.camera
rotation=camera.rotation_euler.to_quaternion()
camera.location=Vector((0,0,.47))+rotation@Vector((0,0,7.5))
camera.data.ortho_scale=2.05
scene.render.resolution_x=1100
scene.render.resolution_y=1100
scene.render.resolution_percentage=100
scene.cycles.samples=32
scene.cycles.use_denoising=True
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(RENDER_OUT/(NAME+'.png'))
for obj in scene.objects: obj.select_set(False)
for obj in (wood,foliage): obj.select_set(True)
bpy.context.view_layer.objects.active=wood
bpy.context.view_layer.update()
paths.prepare_asset_dirs('Shrubs')
bpy.context.preferences.filepaths.save_version=0
blend=OUT/(NAME+'.blend')
paths.save_model(filepath=str(blend))
bpy.ops.render.render(write_still=True)

# Additional inspection views are transient; the saved camera remains unchanged.
scene.render.resolution_x=800
scene.render.resolution_y=800
scene.cycles.samples=24
camera.data.ortho_scale=1.95
for label,loc in [('front',(0,-5,1.0)),('side',(5,0,1.0)),('top',(0,0,5))]:
    camera.location=loc
    camera.rotation_euler=(Vector((0,0,.46))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(RENDER_OUT/(NAME+'_'+label+'.png'))
    bpy.ops.render.render(write_still=True)
assert hashlib.sha256(REFERENCE.read_bytes()).hexdigest()==reference_hash
coords=[v.co for o in (wood,foliage) for v in o.data.vertices]
bounds=[max(v[i] for v in coords)-min(v[i] for v in coords) for i in range(3)]
assert abs(bounds[2]-1)<1e-5 and abs(max(bounds[:2])-1.5)<1e-5
assert all(o.location.length==0 for o in (wood,foliage))
assert paths.asset_path(NAME+'.blend').is_file()
assert all((RENDER_OUT/(NAME+suffix)).is_file() for suffix in ('.png','_front.png','_side.png','_top.png'))
print('ASSET_RESULT='+json.dumps({'asset':NAME,'dimensions_m':bounds,'clusters':len(clusters),'leaves':len(clusters)*550,
    'leaf_triangles':len(leaf_f),'objects':[o.name for o in (wood,foliage)],'reference_unchanged':True,
    'blend':str(blend),'preview':str(RENDER_OUT/(NAME+'.png'))}))
if '--legacy' not in sys.argv:
    runpy.run_path(str(paths.script_path('upgrade_shrub_geometry_nodes.py')),run_name='__main__',
                   init_globals={'CROWN_PATH_FACTORY':rounded_crown_paths})
