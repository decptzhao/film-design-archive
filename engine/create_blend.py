import bpy,json,math,os
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parent
data=json.loads((P/'rounded-carton.json').read_text())
src=Path(os.environ['FILM_ENGINE'])/'studio-template.blend'
if not src.is_file():raise FileNotFoundError(src)
bpy.ops.wm.open_mainfile(filepath=str(src))
scene=bpy.context.scene;cam=scene.camera
assert scene.render.engine=='CYCLES' and cam is not None
names=[g['name'] for g in data['mesh_groups']]
before={o.name:o.type for o in scene.objects}
assert all(n in scene.objects and scene.objects[n].type=='MESH' for n in names)
materials=[bpy.data.materials[n] for n in ['Printed coated carton • satin ink','Unprinted board interior','Exposed actual paperboard cut edge']]
for g in data['mesh_groups']:
 ob=scene.objects[g['name']];old=ob.data
 mesh=bpy.data.meshes.new(g['name']+' v3 rounded board');mesh.from_pydata(g['verts'],[],g['faces'])
 if mesh.validate(clean_customdata=False):raise RuntimeError('Invalid mesh fixed unexpectedly: '+g['name'])
 mesh.update();ob.data=mesh
 for mat in materials:mesh.materials.append(mat)
 uv=mesh.uv_layers.new(name='Approved artwork')
 for k,poly in enumerate(mesh.polygons):
  poly.material_index=g['mat'][k];poly.use_smooth=True
  for li in poly.loop_indices:
   vi=mesh.loops[li].vertex_index;u,v=g['uv'][vi];uv.data[li].uv=(u,1-v)
 mesh.normals_split_custom_set_from_vertices(g['normals'])
 ob['paperboard_thickness_mm']=data['paper_thickness_mm'];ob['outer_bend_radius_mm']=data['radius_mm']
 bpy.data.meshes.remove(old)

for o in list(scene.objects):
 if o.type=='MESH' and o.name not in names and o.name!='Studio floor':bpy.data.objects.remove(o,do_unlink=True)
img=bpy.data.images.get('atlas.png');img.unpack(method='REMOVE') if img.packed_file else None;img.filepath=str(P/'atlas.png');img.reload();img.pack()
# Align the editable scene with the preview's softened, tinted cut section.
edge=materials[2];nodes=edge.node_tree.nodes;links=edge.node_tree.links
bs=nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.89;bs.inputs['Specular IOR Level'].default_value=.22
tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.get('atlas.png')
mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=.43;mix.inputs[1].default_value=(.43,.34,.23,1);links.new(tex.outputs['Color'],mix.inputs[2]);links.new(mix.outputs['Color'],bs.inputs['Base Color'])
printed=materials[0].node_tree.nodes.get('Principled BSDF');printed.inputs['Coat Weight'].default_value=.045
for m in [materials[0],materials[2]]:
 for n in m.node_tree.nodes:
  if n.type=='MAP_RANGE':
   rough=.64 if m==materials[0] else .86
   n.inputs['To Min'].default_value=rough-.018;n.inputs['To Max'].default_value=rough+.018
scene.objects['Studio floor'].hide_render=True;scene.objects['Studio floor'].hide_viewport=True
world=scene.world;wn=world.node_tree.nodes;wl=world.node_tree.links
orig=wn.get('Background');outw=wn.get('World Output');gray=wn.new('ShaderNodeBackground');gray.inputs['Color'].default_value=(.45,.46,.44,1);gray.inputs['Strength'].default_value=1
lp=wn.new('ShaderNodeLightPath');mx=wn.new('ShaderNodeMixShader');wl.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);wl.new(orig.outputs[0],mx.inputs[1]);wl.new(gray.outputs[0],mx.inputs[2]);wl.new(mx.outputs[0],outw.inputs['Surface'])
# Lighting in the interactive HTML follows the viewer, not baked textures.
scene['preview_dynamic_lighting']='WebGL uses observer-fixed studio lighting; Blender scene is editable static reference.'

cam.data.clip_start=.001;cam.data.clip_end=10
scene.cycles.use_denoising=False
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.025
scene.cycles.adaptive_min_samples=12
def setcam(target,direction,distance,lens,ortho=False):
 cam.location=Vector(target)+Vector(direction).normalized()*distance;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.type='ORTHO' if ortho else 'PERSP'
 if ortho:cam.data.ortho_scale=.064
 else:cam.data.lens=lens
def render(name,n,samples,clay=False):
 scene.render.resolution_x=n;scene.render.resolution_y=n;scene.cycles.samples=samples;scene.render.filepath=str(P/name)
 vl=bpy.context.view_layer
 if clay:
  m=bpy.data.materials.get('QA clay') or bpy.data.materials.new('QA clay')
  m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.62,.62,.62,1);bs.inputs['Roughness'].default_value=.72
  vl.material_override=m;scene.objects['Studio floor'].hide_render=True
 bpy.ops.render.render(write_still=True)
 if clay:vl.material_override=None;scene.objects['Studio floor'].hide_render=False
setcam((0,0,.0159),(.56,-1,.56),.137,67)
out=P/(P.name+'-realism-v03.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(out))

# Read the saved .blend back from disk, then independently re-import the exported GLB.
bpy.ops.wm.open_mainfile(filepath=str(out))
import runpy
runpy.run_path(str(Path(os.environ['FILM_ENGINE'])/'check_film_blend.py'),run_name='__main__')
