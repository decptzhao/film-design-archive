"""Replace the legacy template's packed print image with a neutral original texture."""
import bpy,sys
from pathlib import Path
p=Path(__file__).resolve().parents[1]
img=bpy.data.images.get('atlas.png')
if img.packed_file:img.unpack(method='REMOVE')
img.filepath=str(p/'engine'/'neutral-atlas.png');img.reload();img.pack();img.filepath='//neutral-atlas.png'
for im in bpy.data.images:
 if im.name!='atlas.png' and im.packed_file:im.filepath='//'+Path(im.filepath).name
for block in [*bpy.data.objects,*bpy.data.scenes,*bpy.data.materials,*bpy.data.meshes]:
 for key in list(block.keys()):
  if key!='_RNA_UI':del block[key]
for txt in list(bpy.data.texts):bpy.data.texts.remove(txt)
bpy.context.scene.render.filepath='//render.png'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(p/'engine'/'studio-template.blend'),compress=True,relative_remap=False)
print([(x.name,x.filepath,bool(x.packed_file)) for x in bpy.data.images])
