import bpy,json
from pathlib import Path
p=Path(bpy.data.filepath);source=p.with_name(p.parent.name+'-closed.glb')
expected=json.loads((p.parent/'geometry-qa.json').read_text())['panel_count']
meshes=[x for x in bpy.context.scene.objects if x.type=='MESH' and x.name!='Studio floor']
assert len(meshes)==expected
assert all(len(x.data.uv_layers)>0 for x in meshes)
assert bpy.data.images.get('atlas.png').packed_file
assert bpy.context.scene.objects.get('Studio floor').hide_render
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(source))
mesh=[x for x in bpy.context.scene.objects if x.type=='MESH' and x.name!='Studio floor']
assert len(mesh)==expected
assert all(len(x.data.uv_layers)>0 for x in mesh)
print('CHECK PASS',p.parent.name,expected,'panels, Blender + GLB reopened, packed image and UV')
