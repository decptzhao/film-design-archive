import json, struct, numpy as np,sys
from pathlib import Path
P=Path(sys.argv[1]).resolve();s=json.loads((P/'rounded-carton.json').read_text());atlas=(P/'atlas.png').read_bytes()
name=P.name;j={'asset':{'version':'2.0','generator':'Film box static rounded carton'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'materials':[{'name':'Printed paperboard','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.64}},{'name':'Paperboard interior','pbrMetallicRoughness':{'baseColorFactor':[.70,.66,.56,1],'metallicFactor':0,'roughnessFactor':.93}},{'name':'Fine cut edge','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'baseColorFactor':[.83,.8,.75,1],'metallicFactor':0,'roughnessFactor':.89}}],'bufferViews':[],'accessors':[],'buffers':[]}
data=bytearray()
def view(b,target=None):
 i=len(data);data.extend(b);data.extend(b'\0'*((-len(data))%4));x={'buffer':0,'byteOffset':i,'byteLength':len(b)}
 if target:x['target']=target
 j['bufferViews'].append(x);return len(j['bufferViews'])-1
def acc(a,typ,target):
 a=np.ascontiguousarray(a);x={'bufferView':view(a.tobytes(),target),'componentType':5126 if a.dtype==np.float32 else 5125,'count':len(a),'type':typ}
 if typ=='VEC3':x.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
 j['accessors'].append(x);return len(j['accessors'])-1
for g in s['mesh_groups']:
 v=np.array(g['verts'])[:,[0,2,1]].astype('f4');v[:,2]*=-1;v[:,1]-=.016
 ns=np.array(g['normals'])[:,[0,2,1]].astype('f4');ns[:,2]*=-1
 uv=np.array(g['uv'],dtype='f4');f=np.array(g['faces'],dtype='u4');m=np.array(g['mat'])
 prim=[]
 for k in range(3):
  fs=f[m==k]
  if len(fs)==0:continue
  used,ind=np.unique(fs,return_inverse=True);prim.append({'attributes':{'POSITION':acc(v[used],'VEC3',34962),'NORMAL':acc(ns[used],'VEC3',34962),'TEXCOORD_0':acc(uv[used],'VEC2',34962)},'indices':acc(ind.flatten().astype('u4'),'SCALAR',34963),'material':k})
 j['nodes'].append({'name':g['name'],'mesh':len(j['meshes'])});j['scenes'][0]['nodes'].append(len(j['nodes'])-1);j['meshes'].append({'name':g['name'],'primitives':prim})
j.update(images=[{'bufferView':view(atlas),'mimeType':'image/png'}],textures=[{'source':0,'sampler':0}],samplers=[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],buffers=[{'byteLength':len(data)}])
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
p=P/(name+'-closed.glb');p.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(data))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data)
assert struct.unpack('<4sII',p.read_bytes()[:12])==(b'glTF',2,p.stat().st_size)
print(p,p.stat().st_size)
