from pathlib import Path
import json,base64, numpy as np,io
from PIL import Image
P=Path(__file__).resolve().parent; root=P.parent.parent
d=json.loads((P/'rounded-carton.json').read_text())
# Transform to conventional Y-up (x,z,-y), making the preview front +Z.
verts=[];idx=[];offset=0
for g in d['mesh_groups']:
 v=np.array(g['verts']); n=np.array(g['normals']);uv=np.array(g['uv']);f=np.array(g['faces']);m=np.array(g['mat'])
 for k in range(3):
  fs=f[m==k]
  if not len(fs):continue
  used, inds=np.unique(fs,return_inverse=True)
  v2=v[used][:,[0,2,1]].copy()*1000;v2[:,2]*=-1;v2[:,1]-=16
  n2=n[used][:,[0,2,1]].copy();n2[:,2]*=-1
  arr=np.c_[v2,n2,uv[used],np.full(len(used),k)].astype('<f4')
  verts.append(arr);idx.append((inds.flatten()+offset).astype('<u4'));offset+=len(used)
vb=np.concatenate(verts).tobytes();ib=np.concatenate(idx).tobytes()
payload={k:base64.b64encode(v).decode() for k,v in {'verts':vb,'indices':ib,'atlas':(P/'atlas.png').read_bytes(),'poster':(P/'poster-no-shadow.png').read_bytes()}.items()}
studio=json.loads((P/'lighting.json').read_text())
payload.update(diffuse=studio['diffuse'],specular=studio['specular'])
src=(P/'template.html').read_text();out=P/(P.name+'-realism-preview.html')
out.write_text(src.replace('/*__CPU__*/',(P/'cpu.js').read_text()).replace('/*__PAYLOAD__*/',json.dumps(payload,separators=(',',':'))))
print(out,len(out.read_bytes()))
