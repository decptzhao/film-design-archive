"""Film box pipeline pilot. Source coordinates from approved Figma frame 28:977 and CUT/FOLD 31:15/16.
No external geometry package. PNG atlas rendered from SVG with Inkscape. Units are provisional.
"""
import json,struct,math,pathlib,re,hashlib
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as R
P=pathlib.Path(__file__).resolve().parent
C=json.loads((P/'input.json').read_text()); CUT=C['cut_path']; W,H,D,T=C['dimensions_mm']; X0,X1=C['fold_grid_x'];YS=C['fold_grid_y'];SIDE=C['side_max_px']; AWIDTH,AHEIGHT=C['artboard_px']; COFF=C['cut_origin_px']; SLUG=C['id'];TONGUE=C.get('top_sealing_tongue')
names=['Top','Front','Bottom','Back']
nodes=[]; parts=[]; spec=[]
def sample_path(s):
 tok=re.findall(r'[MLCZ]|[-+]?(?:\d*\.\d+|\d+)',s);p=[];i=0
 while i<len(tok):
  c=tok[i];i+=1
  if c in 'ML':
   p.append(np.array([float(tok[i]),float(tok[i+1])]));i+=2
  elif c=='C':
   a=p[-1];b,c1,d=np.array([float(q) for q in tok[i:i+6]]).reshape(3,2);i+=6
   for t in np.linspace(0,1,9)[1:]:p.append((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c1+t**3*d)
  elif c=='Z':break
 return np.array(p[:-1])+COFF
outline=sample_path(CUT)
def clean(p):
 out=[]
 for q in p:
  if not out or np.linalg.norm(q-out[-1])>1e-6:out.append(q)
 if len(out)>1 and np.linalg.norm(out[0]-out[-1])<1e-6:out.pop()
 return np.array(out)
def clip(p,axis,v,positive):
 if len(p)==0:return p
 inside=lambda q:(q[axis]-v)*(1 if positive else -1)>=-1e-7
 out=[]
 for a,b in zip(p,np.roll(p,-1,axis=0)):
  ia,ib=inside(a),inside(b)
  if ia:out.append(a)
  if ia!=ib:out.append(a+(b-a)*(v-a[axis])/(b[axis]-a[axis]))
 return clean(out)
def region(row,col):
 if "regions" in C:return np.array(C["regions"].get(f"{row},{col}",[]),dtype=float)
 y0,y1=TONGUE if row==-1 else YS[row:row+2]
 p=clip(clip(outline,1,y0,True),1,y1,False)
 if col==-1:p=clip(p,0,X0,False)
 if col==0:p=clip(clip(p,0,X0,True),0,X1,False)
 if col==1:p=clip(p,0,X1,True)
 return p
def signed_area(p):return .5*np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def triangulate(poly):
 ids=list(range(len(poly)))
 if signed_area(poly)<0:ids.reverse()
 tris=[]
 while len(ids)>3:
  found=False
  for j,b in enumerate(ids):
   a,c=ids[j-1],ids[(j+1)%len(ids)]
   if cross(poly[a],poly[b],poly[c])<=1e-9:continue
   def inside(k):
    q=poly[k];return min(cross(poly[a],poly[b],q),cross(poly[b],poly[c],q),cross(poly[c],poly[a],q))>=-1e-9
   if any(inside(k) for k in ids if k not in [a,b,c]):continue
   tris.append((a,b,c));ids.pop(j);found=True;break
  if not found:
   # Remove collinear vertices only; original boundary remains in wall.
   for j,b in enumerate(ids):
    if abs(cross(poly[ids[j-1]],poly[b],poly[ids[(j+1)%len(ids)]]))<1e-8:
     ids.pop(j);found=True;break
   if not found:raise RuntimeError('triangulation failed')
 if len(ids)==3:tris.append(tuple(ids))
 return tris
def node(name,parent,t,axis=(0,0,1),angle=0,stage=(0,1),endshift=(0,0,0)):
 i=len(nodes);nodes.append(dict(name=name,parent=parent,t=np.array(t),axis=axis,ang=angle,stage=stage,shift=np.array(endshift)));return i
def rel(n,p):
 a,b=n['stage'];s=np.clip((p-a)/(b-a),0,1);s=s*s*(3-2*s)
 ss=s
 if n['name'].startswith('Top / sealing tongue'):
  ss=np.clip((p-.20)/.10,0,1);ss=ss*ss*(3-2*ss)
 return R.from_rotvec(np.array(n['axis'])*math.radians(n['ang']*s)),n['t']+ss*n['shift']
def panel(n,row,col,origin):
 source_pix=region(row,col); assert len(source_pix)>2
 # True folds are continuous outer paper. Keep a microscopic numerical allowance
 # and mitre the inner thickness so each 90-degree turn is joined rather than cut.
 y0,y1=TONGUE if row==-1 else YS[row:row+2]
 sy=H/((YS[1]-YS[0]) if row==-1 else (y1-y0));sx=W/(X1-X0);wing_sx=D/SIDE
 folds=[]
 # fold tuple: pixel axis, original line, keep positive side, pixel/mm scale
 if col==0 and row>=0:
  if row>=1:folds.append((1,y0,True,1/sy))
  if row<=2:folds.append((1,y1,False,1/sy))
  if row==1:folds.extend([(0,X0,True,1/sx),(0,X1,False,1/sx)])
 if row==1 and col!=0:folds.append((0,X0 if col<0 else X1,col>0,1/wing_sx))
 isfold=lambda axis,v,pos:any(a==axis and abs(b-v)<1e-5 and c==pos for a,b,c,_ in folds)
 trims=[(1,y0,True,1/sy,.22),(1,y1,False,1/sy,.22)]
 if col==0:trims.extend([(0,X0,True,1/sx,.20),(0,X1,False,1/sx,.20)])
 elif col==-1:trims.extend([(0,X0,False,1/wing_sx,.25),(0,X0-SIDE,True,1/wing_sx,.25)])
 else:trims.extend([(0,X1,True,1/wing_sx,.25),(0,X1+SIDE,False,1/wing_sx,.25)])
 pix=source_pix.copy();hinge_lines=[]
 for axis,v,pos,scale,clearance in trims:
  linked=isfold(axis,v,pos)
  boundary=v+(1 if pos else -1)*(.004 if linked else clearance+.06)*scale
  pix=clip(pix,axis,boundary,pos)
  if linked:hinge_lines.append((axis,boundary,pos))
 assert len(pix)>2
 xx=(pix[:,0]-origin[0])*(sx if col==0 else wing_sx)
 if row==-1:xx*=.92
 yy=(origin[1]-pix[:,1])*sy
 xy=np.c_[xx,yy]
 foldmask=np.array([any(abs(q[a]-b)<1e-5 for a,b,_ in hinge_lines) for q in pix])
 # Keep the real crease boundary aligned. Non-fold edges retain the proven clearance.
 c=xy.mean(axis=0);delta=c-xy;xy+=delta*np.minimum(.065/np.maximum(np.linalg.norm(delta,axis=1),1e-9),.04)[:,None]*(~foldmask)[:,None]
 # Affine inward relief on the inside surface avoids self-intersection at
 # irregular scan vertices close to a hinge (not only vertices exactly on it).
 inner=xy.copy()
 for axis in [0,1]:
  low,high=xy[:,axis].min(),xy[:,axis].max();length=high-low
  if length<=T*3:continue
  signs=[(1 if pos else -1)*(1 if axis==0 else -1) for ax,b,pos in hinge_lines if ax==axis]
  dl=T*1.22 if 1 in signs else 0
  dh=T*1.22 if -1 in signs else 0
  inner[:,axis]=low+dl+(xy[:,axis]-low)*(length-dl-dh)/length
 uv=pix/[AWIDTH,AHEIGHT];tr=triangulate(xy)
 for mat,z,normal in [(0,0.,(0,0,1)),(1,-T,(0,0,-1))]:
  verts=np.c_[xy if mat==0 else inner,np.full(len(xy),z)]
  faces=np.array(tr if mat==0 else [q[::-1] for q in tr]);parts.append((n,mat,verts,faces,uv,np.tile(normal,(len(xy),1))))
 # Printed mitre faces remain ink-coloured; only actual cut/sealing edges use paper fibre colour.
 seq=list(range(len(xy)))
 if signed_area(xy)<0:seq.reverse()
 walls={0:[[],[],[],[]],2:[[],[],[],[]]}
 for a,b in zip(seq,seq[1:]+seq[:1]):
  hinge=any(abs(pix[a,ax]-v)<1e-5 and abs(pix[b,ax]-v)<1e-5 for ax,v,_ in hinge_lines)
  vv,ff,nn,tuv=walls[0 if hinge else 2]
  u,v=xy[a],xy[b];verts=np.array([(*u,0),(*inner[a],-T),(*inner[b],-T),(*v,0)])
  normal=np.cross(verts[1]-verts[0],verts[2]-verts[0]);normal=normal/max(np.linalg.norm(normal),1e-9);k=len(vv)
  vv.extend(verts);ff.extend([(k,k+1,k+2),(k,k+2,k+3)]);nn.extend([normal]*4);tuv.extend([uv[a],uv[a],uv[b],uv[b]])
 for mat,(vv,ff,nn,tuv) in walls.items():
  if vv:parts.append((n,mat,np.array(vv),np.array(ff),np.array(tuv),np.array(nn)))
 spec.append(dict(node=nodes[n]['name'],row=row,col=col,source_polygon_px=source_pix.round(4).tolist(),mesh_polygon_px=pix.round(4).tolist(),source_origin_px=list(origin),panel_width_mm=round(float(np.ptp(xy[:,0])),4),panel_height_mm=round(float(np.ptp(xy[:,1])),4)))
# Front is the stable reference; Top attaches to front, Bottom attaches below, Back follows Bottom.
front=node('Front / hero print',None,(0,0,0))
top=node('Top / multilingual',front,(0,H/2,0),(1,0,0),-90,(.55,.8))
bottom=node('Bottom / manufacturer copy',front,(0,-H/2,0),(1,0,0),90,(.22,.43))
back=node('Back / product code',bottom,(0,-D,0),(1,0,0),90,(.43,.64))
xmid=(X0+X1)/2
origins=[(xmid,YS[1]),(xmid,(YS[1]+YS[2])/2),(xmid,YS[2]),(xmid,YS[3])]
main=[top,front,bottom,back]
for r,n in enumerate(main):
 panel(n,r,0,origins[r])
 for col in (-1,1):
  if len(region(r,col))<3:continue
  pivotx=col*W/2;orig=(X0 if col==-1 else X1, origins[r][1])
  # Front wings are outer end closures; other wings stack inside at distinct offsets.
  inset={0:1.12,1:0,2:.42,3:.77}[r]; stage=(.81,1) if r==1 else (.0,.22)
  ni=node(names[r]+(' / left wing' if col<0 else ' / right wing'),n,(pivotx,0,0),(0,1,0),90*col,stage,(-col*inset,0,0))
  panel(ni,r,col,orig)
if TONGUE:
 nt=node('Top / sealing tongue (closure study)',top,(0,H,0),(1,0,0),-90,(.0,.2),(0,-1.25,0))
 panel(nt,-1,0,(xmid,TONGUE[1]))
def export(path,pose=1,animate=True):
 j=dict(asset=dict(version='2.0',generator='Film Carton Pilot 0.3.2 - print finish'),scene=0,scenes=[{'nodes':[front]}],nodes=[],meshes=[],materials=[
 {'name':'Paper / printed exterior','pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.72}},
 {'name':'Paper / unprinted interior (neutral approximation)','pbrMetallicRoughness':{'baseColorFactor':[.7,.66,.56,1],'metallicFactor':0,'roughnessFactor':.93}},
 {'name':'Paper / actual cut edge','pbrMetallicRoughness':{'baseColorFactor':[.79,.74,.64,1],'metallicFactor':0,'roughnessFactor':.9}}],bufferViews=[],accessors=[],buffers=[])
 data=bytearray()
 def view(b,target=None):
  offset=len(data);data.extend(b);data.extend(b'\0'*((-len(data))%4));v={'buffer':0,'byteOffset':offset,'byteLength':len(b)}
  if target:v['target']=target
  j['bufferViews'].append(v);return len(j['bufferViews'])-1
 def acc(x,typ,target=None):
  x=np.ascontiguousarray(x);a={'bufferView':view(x.tobytes(),target),'componentType':5126 if x.dtype==np.float32 else 5125,'count':len(x),'type':typ}
  if typ in ('SCALAR','VEC3'):a.update(min=np.atleast_1d(x.min(axis=0)).tolist(),max=np.atleast_1d(x.max(axis=0)).tolist())
  j['accessors'].append(a);return len(j['accessors'])-1
 for i,n in enumerate(nodes):
  rot,t=rel(n,pose);nn={'name':n['name'],'translation':(t/1000).tolist(),'rotation':rot.as_quat().tolist()}
  prims=[]
  for ni,mat,v,f,uv,norm in parts:
   if ni!=i:continue
   prims.append({'attributes':{'POSITION':acc((v/1000).astype('f4'),'VEC3',34962),'NORMAL':acc(norm.astype('f4'),'VEC3',34962),'TEXCOORD_0':acc(uv.astype('f4'),'VEC2',34962)},'indices':acc(f.ravel().astype('u4'),'SCALAR',34963),'material':mat})
  nn['mesh']=len(j['meshes']);j['meshes'].append({'name':n['name'],'primitives':prims})
  ch=[k for k,m in enumerate(nodes) if m['parent']==i]
  if ch:nn['children']=ch
  j['nodes'].append(nn)
 if animate:
  times=np.linspace(0,4,121,dtype='f4');ti=acc(times,'SCALAR');an=dict(name='Fold from actual dieline / study',samplers=[],channels=[])
  for i,n in enumerate(nodes):
   if not n['ang']:continue
   for prop in ['rotation','translation']:
    if prop=='translation' and not np.any(n['shift']):continue
    vals=np.array([rel(n,float(t/4))[0].as_quat() if prop=='rotation' else rel(n,float(t/4))[1]/1000 for t in times],dtype='f4');oi=acc(vals,'VEC4' if prop=='rotation' else 'VEC3')
    an['samplers'].append({'input':ti,'output':oi,'interpolation':'LINEAR'});an['channels'].append({'sampler':len(an['samplers'])-1,'target':{'node':i,'path':prop}})
  j['animations']=[an]
 j['images']=[{'bufferView':view((P/'print-finish.png').read_bytes()),'mimeType':'image/png','name':'Accepted artwork + subtle coated paper finish'}];j['textures']=[{'source':0,'sampler':0}];j['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]
 j['buffers']=[{'byteLength':len(data)}];js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);path.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(data))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data)
def transforms(p):
 ts=[]
 for n in nodes:
  rot,t=rel(n,p);a=np.eye(4);a[:3,:3]=rot.as_matrix();a[:3,3]=t;ts.append(a if n['parent'] is None else ts[n['parent']]@a)
 return ts
def bounds(p):
 ts=transforms(p);coords=np.concatenate([v@ts[n][:3,:3].T+ts[n][:3,3] for n,mat,v,f,uv,no in parts]);return coords.min(0),coords.max(0)
def main_export():
 from paper_finish import apply_finish
 apply_finish(P/'atlas.png',P/'print-finish.png')
 export(P/(SLUG+'.glb'),1,True);export(P/(SLUG+'-flat.glb'),0,False);export(P/(SLUG+'-closed.glb'),1,False)
 fold=C['fold_path']
 (P/'dieline.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{AWIDTH}" height="{AHEIGHT}" viewBox="0 0 {AWIDTH} {AHEIGHT}"><g id="CUT" stroke="#e44" stroke-width="2" fill="none"><path transform="translate({COFF[0]} {COFF[1]})" d="{CUT}"/></g><g id="FOLD" stroke="#087bd9" stroke-width="2" stroke-dasharray="9 5" fill="none"><path d="{fold}"/></g></svg>')
 (P/'panel-map.json').write_text(json.dumps(dict(source=C['source_ref'],source_image=C['source_url'],dimensions_mm=dict(width=W,height=H,depth=D,board=T),dimension_status='estimated, NOT measured',artboard_px=C["artboard_px"],panel_map=spec,fold_sequence='inner wings, bottom, back, top, outer side wings',source_normalization='Central rows normalized to 32mm, side max span normalized to depth 32mm; Continuous exterior creases mitred with 0.008mm total numerical allowance; actual cut/sealing edges retain clearance; interior wing offsets. When present, sealing tongue is 92% width with 1.25mm inward hinge relief (provisional digital approximation).'),ensure_ascii=False,indent=2))
 area0=abs(signed_area(outline));area1=sum(abs(signed_area(np.array(s['source_polygon_px']))) for s in spec)
 checks=dict(panels=len(spec),meshes=len(nodes),primitives=len(parts),source_area_px=area0,panel_area_px=area1,area_coverage=area1/area0,flat_bbox_mm=[x.round(3).tolist() for x in bounds(0)],closed_bbox_mm=[x.round(3).tolist() for x in bounds(1)],uv_min=float(min(uv.min() for _,mat,v,f,uv,n in parts if mat==0)),uv_max=float(max(uv.max() for _,mat,v,f,uv,n in parts if mat==0)),sha256={f:hashlib.sha256((P/f).read_bytes()).hexdigest() for f in ['artwork.svg','atlas.png','print-finish.png',SLUG+'.glb']})
 (P/'geometry-check.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
if __name__=='__main__':main_export()
