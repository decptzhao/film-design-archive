# Bake the common environment once, keeping the viewer's dynamic lighting intact.
import base64, hashlib, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
hdr=here/'studio-environment.hdr'
# Decode the existing HDR RGBE, preserving its extended range before convolution.
with hdr.open('rb') as f:
 while (line:=f.readline()):
  if line.startswith(b'-Y '):
   _,H,_,W=line.split();H=int(H);W=int(W);break
 a=np.empty((H,W,4),np.uint8)
 for y in range(H):
  assert f.read(4)==bytes([2,2,W>>8,W&255])
  for c in range(4):
   x=0
   while x<W:
    b=f.read(1)[0]
    if b>128:a[y,x:x+b-128,c]=f.read(1)[0];x+=b-128
    else:a[y,x:x+b,c]=np.frombuffer(f.read(b),np.uint8);x+=b
rgb=(a[:,:,:3].astype(np.float32)+.5)*np.exp2(a[:,:,3:].astype(np.float32)-136)
# Integrate the same studio's HDR over each surface hemisphere and a broad
# specular lobe. Maps store linear values; shader reconstructs range using scale.
def dirs(w,h):
 theta=(np.arange(h)+.5)*np.pi/h;phi=(np.arange(w)+.5)*2*np.pi/w
 th,ph=np.meshgrid(theta,phi,indexing='ij')
 return np.stack([np.sin(th)*np.cos(ph),np.cos(th),-np.sin(th)*np.sin(ph)],-1).reshape(-1,3).astype(np.float32),np.sin(th).reshape(-1).astype(np.float32)
sw,sh=128,64;tw,th=96,48
ld,wt=dirs(sw,sh);nd,_=dirs(tw,th)
co=rgb[((np.arange(sh)+.5)*H/sh).astype(int)[:,None],((np.arange(sw)+.5)*W/sw).astype(int)[None,:],:].reshape(-1,3)
# Blender environment lookup has its horizontal origin at -X, so test and preserve intended lighting axes.
# HDR was generated in Blender coordinates and converted above to WebGL Y-up.
weighted=co*wt[:,None];D=[];S=[]
for off in range(0,len(nd),256):
 dots=np.maximum(nd[off:off+256]@ld.T,0)
 D.append((dots@weighted)/np.maximum((dots@wt)[:,None],1e-6))
 sp=dots**10
 S.append((sp@weighted)/np.maximum((sp@wt)[:,None],1e-6))
def embed(a,scale):
 a=np.concatenate(a).reshape(th,tw,3); im=Image.fromarray(np.uint8(np.round(np.clip(a/scale,0,1)*255)),'RGB');b=io.BytesIO();im.save(b,format='PNG');return base64.b64encode(b.getvalue()).decode()

cache=dict(sha256=hashlib.sha256(hdr.read_bytes()).hexdigest(),baker=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),diffuse=embed(D,3.),specular=embed(S,6.))
Path(sys.argv[1]).write_text(json.dumps(cache,separators=(',',':')))
