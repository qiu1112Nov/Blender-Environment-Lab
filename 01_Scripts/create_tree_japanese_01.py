"""BLEND ARCHIVE / Tree_Japanese_01. Run with Blender --background --python.

Deterministic, metre-scale tree. Asset geometry is separate from preview staging.
Re-running regenerates only this asset's named outputs.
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
import math
import random
import json
import bpy
from mathutils import Vector

ROOT = paths.PROJECT_ROOT
OUT = paths.ASSETS_DIR
RENDER_OUT = paths.render_dir('Trees')
if '--paths-only' in sys.argv:
    print('PATHS_OK', __file__, paths.PROJECT_ROOT)
    raise SystemExit(0)

NAME = 'Tree_Japanese_01'
# Root-only editing loads the saved asset and evaluates only the root function;
# none of the procedural canopy/branch generation below is executed.
import sys
if '--roots-only' in sys.argv or '--trunk-only' in sys.argv:
    import ast
    import hashlib
    import struct
    parsed=ast.parse(Path(__file__).read_text(encoding='utf-8'))
    functions=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name in ('rebuild_root_collar','strengthen_trunk')]
    exec(compile(ast.Module(body=functions,type_ignores=[]),__file__,'exec'))
    bpy.ops.wm.open_mainfile(filepath=str(paths.model_input(NAME+'.blend')))
    wood=bpy.data.objects[NAME+'_Trunk_Branches']
    foliage=bpy.data.objects[NAME+'_Leaf_Canopy']
    def geometry_hash(obj, upper=False):
        return hashlib.sha256(b''.join(struct.pack('3f',*v.co) for v in obj.data.vertices
                                      if not upper or v.co.z>.45)).hexdigest()
    trunk_only='--trunk-only' in sys.argv
    def branches_hash():
        return hashlib.sha256(b''.join(struct.pack('3f',*v.co) for v in list(wood.data.vertices)[160:wood['root_upper_vertex_count']])).hexdigest()
    before=(geometry_hash(foliage),branches_hash() if trunk_only else geometry_hash(wood,True))
    stage_before=[(o.name,tuple(v for row in o.matrix_world for v in row)) for o in bpy.data.collections['PREVIEW_ONLY'].objects]
    if trunk_only:
        strengthen_trunk(wood)
    rebuild_root_collar(wood)
    assert before==(geometry_hash(foliage),branches_hash() if trunk_only else geometry_hash(wood,True))
    assert stage_before==[(o.name,tuple(v for row in o.matrix_world for v in row)) for o in bpy.data.collections['PREVIEW_ONLY'].objects]
    assert -.08 < min(v.co.z for v in wood.data.vertices) < 0
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    paths.prepare_asset_dirs('Trees')
    bpy.context.preferences.filepaths.save_version=0
    scene.render.filepath=str(RENDER_OUT/(NAME+'.png'))
    paths.save_model(filepath=str(OUT/(NAME+'.blend')))
    bpy.ops.render.render(write_still=True)
    print('EDIT_OK: canopy, branch vertices and preview transforms unchanged' if trunk_only else 'ROOT_ONLY_OK: canopy and upper trunk hashes unchanged')
    raise SystemExit(0)
random.seed(4817)
paths.prepare_asset_dirs('Trees')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'METERS'
scene.unit_settings.scale_length = 1.0
asset = bpy.data.collections.new(NAME)
scene.collection.children.link(asset)
stage = bpy.data.collections.new('PREVIEW_ONLY')
scene.collection.children.link(stage)

def material(name, color, roughness=0.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = roughness
    m.diffuse_color = (*color, 1)
    return m

bark = material('Bark_Deep_Umber', (0.095, 0.053, 0.030), 0.86)
nodes = bark.node_tree.nodes
links = bark.node_tree.links
p = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
tex = nodes.new('ShaderNodeTexNoise')
tex.inputs['Scale'].default_value = 35
tex.inputs['Detail'].default_value = 3
coord = nodes.new('ShaderNodeTexCoord')
mapping = nodes.new('ShaderNodeVectorMath')
mapping.operation = 'MULTIPLY'
mapping.inputs[1].default_value = (3.0, 3.0, 0.35)
links.new(coord.outputs['Object'], mapping.inputs[0])
links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
bump = nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value = 0.35
bump.inputs['Distance'].default_value = 0.012
links.new(tex.outputs['Fac'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], p.inputs['Normal'])
greens = [material('Foliage_' + str(i + 1), c) for i, c in enumerate([
    (0.068, 0.125, 0.057), (0.105, 0.175, 0.075),
    (0.155, 0.225, 0.102), (0.205, 0.270, 0.135),
    (0.115, 0.190, 0.105)])]
for m in greens:
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Subsurface Weight'].default_value = 0.035

wood_v, wood_f = [], []
leaf_v, leaf_f, leaf_m = [], [], []

def tube(points, radii, sides=10):
    points = [Vector(v) for v in points]
    base = len(wood_v)
    for i, (v, r) in enumerate(zip(points, radii)):
        tangent = points[min(i + 1, len(points)-1)] - points[max(0, i-1)]
        tangent.normalize()
        axis = tangent.cross(Vector((0, 1, 0)))
        if axis.length < 0.01:
            axis = tangent.cross(Vector((1, 0, 0)))
        axis.normalize()
        other = tangent.cross(axis).normalized()
        for j in range(sides):
            a = 2 * math.pi * j / sides
            # Subtle irregularity provides a non-machined bark silhouette.
            rr = r * (1 + 0.045 * math.sin(j * 5 + i * 0.7))
            wood_v.append(tuple(v + rr * (axis * math.cos(a) + other * math.sin(a))))
    for i in range(len(points)-1):
        for j in range(sides):
            a = base + i*sides+j
            b = base + i*sides+(j+1)%sides
            wood_f.append((a,b,b+sides,a+sides))
    wood_f.append(tuple(base+j for j in reversed(range(sides))))
    wood_f.append(tuple(base+(len(points)-1)*sides+j for j in range(sides)))

def branch(start, end, radius, bend=0.08):
    start, end = Vector(start), Vector(end)
    points = []
    for i in range(9):
        t = i/8
        v = start.lerp(end,t)
        v.x += math.sin(t*math.pi)*bend
        v.z -= math.sin(t*math.pi)*0.045
        points.append(v)
    tube(points,[radius*(1-i/9)**1.25+0.0015 for i in range(9)])

trunk = [(0,0,0),(.025,-.012,.16),(.075,.018,.38),(.10,.028,.64),
         (.05,.01,.9),(-.04,.025,1.18),(-.075,.015,1.45),
         (-.015,.015,1.70),(.075,.035,1.96),(.12,.02,2.22),(.08,.04,2.55),(.12,.02,2.82)]
tube(trunk,[.105,.09,.075,.065,.056,.048,.039,.032,.025,.017,.009,.0025],16)
# The root collar is rebuilt as a continuous surface after metre-scale fitting.
# No independent radial root tubes are generated.

clusters=[]
# Alternating open tiers, asymmetrical lateral spread, compact rounded apex.
for z, radius, count, rx, rz, offset in [
    (1.60,.66,5,.36,.22,.1),
    (2.03,.59,6,.37,.24,.65),
    (2.39,.43,5,.34,.25,.2),
    (2.68,.23,4,.31,.25,.8),
    (2.82,.03,1,.32,.24,0)]:
    for j in range(count):
        a = offset+j*2*math.pi/count
        center=Vector((radius*math.cos(a)+.04,radius*math.sin(a),z+random.uniform(-.10,.08)))
        clusters.append((center,Vector((rx,rx*.80,rz))))
        anchor=min(trunk,key=lambda v:abs(v[2]-(center.z-.40)))
        end=center-Vector((0,0,.055))
        branch(anchor,end,.021 if z<2.1 else .014,random.uniform(-.10,.10))
        for k in range(4):
            aa=a+k*1.7
            tip=center+Vector((rx*.62*math.cos(aa),rx*.5*math.sin(aa),random.uniform(0,.12)))
            branch(Vector(anchor).lerp(end,.72),tip,.006,0.025)

def leaf(pos, size):
    angle=random.uniform(0,2*math.pi)
    tilt=random.uniform(-.5,.5)
    long=Vector((math.cos(angle),math.sin(angle),tilt)).normalized()*size
    wide=Vector((-math.sin(angle),math.cos(angle),0))*size*.34
    ridge=Vector((0,0,size*.12))
    # Folded pointed broadleaf, real geometry rather than opaque canopy balls.
    coords=[pos-long*.5,pos-long*.15+wide,pos+long*.30+wide*.65,
            pos+long*.5,pos+long*.30-wide*.65,pos-long*.15-wide,pos+ridge]
    n=len(leaf_v)
    leaf_v.extend(tuple(v) for v in coords)
    index=random.choices(range(5),weights=(16,30,25,12,17))[0]
    for i in range(6):
        leaf_f.append((n+i,n+(i+1)%6,n+6))
        leaf_m.append(index)

for center, extent in clusters:
    for j in range(1000):
        # Irregular ellipsoid volumes overlap gently; gaps expose the branching.
        direction=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized()
        r=random.random()**.30
        ripple=1+.11*math.sin(direction.x*11+direction.y*8)
        pos=center+Vector((direction.x*extent.x,direction.y*extent.y,direction.z*extent.z))*r*ripple
        leaf(pos,random.uniform(.043,.078))

def mesh_obj(name, verts, faces, materials):
    mesh=bpy.data.meshes.new(name+'_Mesh')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    asset.objects.link(obj)
    for m in materials: mesh.materials.append(m)
    return obj

wood=mesh_obj(NAME+'_Trunk_Branches',wood_v,wood_f,[bark])
foliage=mesh_obj(NAME+'_Leaf_Canopy',leaf_v,leaf_f,greens)
for poly in wood.data.polygons: poly.use_smooth=True
for poly,idx in zip(foliage.data.polygons,leaf_m): poly.material_index=idx
# Fit the designed silhouette to 3 m tall and 2 m wide. Origins remain at (0,0,0).
all_coords=[v.co for obj in (wood,foliage) for v in obj.data.vertices]
bottom=min(v.z for v in all_coords)
height=max(v.z for v in all_coords)-bottom
width=max(max(v.x for v in all_coords)-min(v.x for v in all_coords),
          max(v.y for v in all_coords)-min(v.y for v in all_coords))
for obj in (wood,foliage):
    for v in obj.data.vertices:
        v.co.x*=2/width
        v.co.y*=2/width
        v.co.z=(v.co.z-bottom)*3/height
    obj['asset_name']=NAME
    obj['units']='metres'
    obj['origin']='bottom center'
    obj.asset_mark()
    obj.asset_data.description='Japanese inspired natural ornamental tree; paired trunk and canopy meshes.'

def strengthen_trunk(obj):
    """Thicken the primary trunk in-place; never scale branches or foliage."""
    if obj.get('trunk_revision') == 'mature_v1':
        return
    rings=10 if obj.get('root_upper_vertex_count') else 12
    groups=[[obj.data.vertices[i*16+j] for j in range(16)] for i in range(rings)]
    centers=[sum((v.co for v in group),Vector())/16 for group in groups]
    for i,group in enumerate(groups):
        center=centers[i]
        z=center.z
        # Strong lower bole; average trunk diameter rises about thirty percent.
        factor=1.30+.10*max(0,1-z/1.35)
        # Attenuate the S-bend and smooth the centerline without moving forks.
        smooth=center.copy()
        if 0<i<rings-1:
            smooth=centers[i-1]*.20+center*.60+centers[i+1]*.20
        attenuation=.45+.55*max(0,min(1,(z-1.45)/1.0))
        target=Vector((smooth.x*attenuation,smooth.y*attenuation,center.z))
        for v in group:
            delta=v.co-center
            v.co.x=target.x+delta.x*factor
            v.co.y=target.y+delta.y*factor
            # Keep longitudinal height and natural cross-section irregularity.
    obj['root_neck_scale']=1.36
    obj['trunk_revision']='mature_v1'
    obj['trunk_design']='Diameter +30%, reinforced lower bole, reduced S curvature'

def rebuild_root_collar(obj):
    """Fuse swept elliptical roots locally, retaining the exact upper mesh."""
    import bmesh
    old=obj.data
    cut=obj.get('root_upper_vertex_count',len(old.vertices)-640)
    # Fresh builds still have the two original lower trunk spans.
    if not obj.get('root_upper_vertex_count') and not old.name.endswith('Continuous_RootCollar_Mesh'):
        verts=[tuple(v.co) for v in old.vertices][32:]
        faces=[tuple(i-32 for i in p.vertices) for p in old.polygons if all(i>=32 for i in p.vertices)]
    else:
        verts=[tuple(v.co) for v in old.vertices][:cut]
        faces=[tuple(p.vertices) for p in old.polygons if all(i<cut for i in p.vertices)]
    obj['root_upper_vertex_count']=len(verts)
    rim=[Vector(v) for v in verts[:16]]
    center=sum(rim,Vector())/16
    pv,pf=[],[]
    def sweep(points, widths, heights, sides=24):
        start=len(pv)
        for i,c in enumerate(points):
            tangent=points[min(i+1,len(points)-1)]-points[max(0,i-1)]
            across=Vector((-tangent.y,tangent.x,0))
            if across.length<1e-6: across=Vector((1,0,0))
            across.normalize()
            for j in range(sides):
                a=j*2*math.pi/sides
                pv.append(tuple(c+across*(widths[i]*math.cos(a))+Vector((0,0,heights[i]*math.sin(a)))))
        for i in range(len(points)-1):
            for j in range(sides):
                a=start+i*sides+j
                b=start+i*sides+(j+1)%sides
                pf.append((a,b,b+sides,a+sides))
        pf.append(tuple(start+j for j in reversed(range(sides))))
        pf.append(tuple(start+(len(points)-1)*sides+j for j in range(sides)))
    # Closed collar volume; union below 0.20m only, never remesh the tree.
    for i in range(14):
        z=-.045+i*.025
        t=max(0,z)/center.z
        neck_scale=obj.get('root_neck_scale',1.0)
        r=(.09*(1-t)+.073*t)*neck_scale
        for j in range(48):
            a=j*2*math.pi/48
            c=center*t
            pv.append((c.x+r*math.cos(a),c.y+r*math.sin(a),z))
    for i in range(13):
        for j in range(48):
            q=(j+1)%48
            pf.append((i*48+j,i*48+q,(i+1)*48+q,(i+1)*48+j))
    pf.append(tuple(reversed(range(48))))
    pf.append(tuple(13*48+j for j in range(48)))
    specs=[(-2.78,.51,.053,.040,.075),(-1.06,.57,.061,.047,-.065),
           (.48,.45,.044,.033,.055),(2.06,.54,.050,.038,-.085)]
    for angle,length,width,height,bend in specs:
        points=[]; widths=[]; heights=[]
        direction=Vector((math.cos(angle),math.sin(angle),0))
        across=Vector((-direction.y,direction.x,0))
        for i in range(35):
            t=i/34
            c=direction*(.035+(length-.035)*t)+across*(bend*math.sin(t*math.pi)*(.6+.4*t))
            c.z=.039*(1-t)-.024*t+.010*math.sin(t*math.pi*2+angle)*math.sin(math.pi*t)
            points.append(c)
            widths.append(width*(1-t)**.82+.001)
            heights.append(height*(1-t)**.94+.001)
        sweep(points,widths,heights)
    patch_mesh=bpy.data.meshes.new('Temporary_Root_Volumes')
    patch_mesh.from_pydata(pv,[],pf)
    patch_mesh.update()
    bm=bmesh.new(); bm.from_mesh(patch_mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(patch_mesh); bm.free()
    patch=bpy.data.objects.new('Temporary_Root_Fusion',patch_mesh)
    obj.users_collection[0].objects.link(patch)
    for o in list(bpy.context.selected_objects): o.select_set(False)
    patch.select_set(True); bpy.context.view_layer.objects.active=patch
    mod=patch.modifiers.new('Local volumetric union','REMESH')
    mod.mode='VOXEL'; mod.voxel_size=.0025; mod.use_smooth_shade=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    smooth=patch.modifiers.new('Root junction smoothing','SMOOTH')
    smooth.factor=.65; smooth.iterations=5
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    bm=bmesh.new(); bm.from_mesh(patch.data)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                          plane_co=(0,0,.20),plane_no=(0,0,1),clear_outer=True,dist=1e-6)
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    boundary=[v for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
    assert boundary and all(abs(v.co.z-.20)<1e-5 for v in boundary)
    offset=len(verts)
    verts.extend(tuple(v.co) for v in bm.verts)
    faces.extend(tuple(offset+v.index for v in f.verts) for f in bm.faces)
    bc=sum((v.co for v in boundary),Vector())/len(boundary)
    angle0=math.atan2(rim[0].y-center.y,rim[0].x-center.x)
    boundary.sort(key=lambda v:(math.atan2(v.co.y-bc.y,v.co.x-bc.x)-angle0)%(2*math.pi))
    # Zipper triangulation welds the remeshed patch to the original 16-sided rim.
    ids=[offset+v.index for v in boundary]
    angles=[(math.atan2(v.co.y-bc.y,v.co.x-bc.x)-angle0)%(2*math.pi) for v in boundary]
    i=j=0
    while i<len(ids) or j<16:
        next_low=angles[i+1] if i+1<len(ids) else 2*math.pi
        next_high=(j+1)*2*math.pi/16
        if i<len(ids) and (j>=16 or next_low<next_high):
            faces.append((ids[i%len(ids)],ids[(i+1)%len(ids)],j%16)); i+=1
        else:
            faces.append((ids[i%len(ids)],(j+1)%16,j%16)); j+=1
    bm.free()
    data=patch.data
    bpy.data.objects.remove(patch,do_unlink=True)
    bpy.data.meshes.remove(data)
    mesh=bpy.data.meshes.new(NAME+'_Volumetric_Roots_Mesh')
    mesh.from_pydata(verts,[],faces)
    for mat in old.materials: mesh.materials.append(mat)
    mesh.update()
    # Reconcile orientation across the welded local patch.
    bm=bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh); bm.free()
    obj.data=mesh
    bpy.data.meshes.remove(old)
    for p in mesh.polygons: p.use_smooth=True
    obj['root_structure']='Four curved elliptical solid roots, locally fused and partially buried'
    obj.select_set(True); bpy.context.view_layer.objects.active=obj

strengthen_trunk(wood)
rebuild_root_collar(wood)

def stage_link(obj):
    for col in list(obj.users_collection): col.objects.unlink(obj)
    stage.objects.link(obj)

bpy.ops.mesh.primitive_plane_add(size=200)
ground=bpy.context.object
ground.name='Preview_Ground'
ground.location.z=0
ground.data.materials.append(material('Preview_Warm_Stone',(.25,.265,.235),.9))
stage_link(ground)
bpy.ops.object.camera_add(location=(4.1,-6.6,3.15))
camera=bpy.context.object
camera.name='Preview_Camera'
camera.rotation_euler=(Vector((0,0,1.5))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO'
camera.data.ortho_scale=3.85
scene.camera=camera
stage_link(camera)
for name,loc,power,size,color in [
    ('Preview_Key',(-3,-4,6),800,4,(1,.89,.75)),
    ('Preview_Fill',(4,-1,4),450,3,(.80,.90,1)),
    ('Preview_Rim',(1,3,5),1000,3,(1,.96,.85))]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    light=bpy.context.object
    light.name=name
    light.data.energy=power
    light.data.shape='DISK'
    light.data.size=size
    light.data.color=color
    light.rotation_euler=(Vector((0,0,1.5))-light.location).to_track_quat('-Z','Y').to_euler()
    stage_link(light)
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.30,.36,.43,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.35
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.cycles.use_denoising=True
scene.render.resolution_x=1100
scene.render.resolution_y=1100
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(RENDER_OUT/(NAME+'.png'))
for obj in scene.objects: obj.select_set(False)
wood.select_set(True)
foliage.select_set(True)
bpy.context.view_layer.objects.active=wood
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.context.view_layer.update()
blend=OUT/(NAME+'.blend')
paths.prepare_asset_dirs('Trees')
bpy.context.preferences.filepaths.save_version=0
paths.save_model(filepath=str(blend))
bpy.ops.render.render(write_still=True)
report={'asset':NAME,'height_m':3.0,'canopy_width_m':2.0,
        'leaf_count':len(clusters)*1000,'leaf_clusters':len(clusters),
        'objects':[{'name':o.name,'vertices':len(o.data.vertices),'origin':list(o.location)} for o in (wood,foliage)],
        'blend':str(blend),'preview':scene.render.filepath}
print('ASSET_RESULT='+json.dumps(report))
assert blend.is_file() and Path(scene.render.filepath).is_file()
