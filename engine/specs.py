import json,re
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import median_filter
def measure(ROOT, selected, D):
 S={};META={}
 for line in selected:
  if not line.strip():continue
  n,a,b,*v=map(int,line.split());ys=v[:5];h=v[5];ext=v[6:14];x=D[n];slug=x['id'].removeprefix('35mm-').replace('-ref-','-');title=x['title'].split(' (ref:')[0].replace('[35mm] ','')
  iso=int(re.search(r'ISO\s*:\s*(\d+)',x['meta']).group(1)) if re.search(r'ISO\s*:\s*(\d+)',x['meta']) else 0
  ar=np.asarray(Image.open(ROOT/'thumbs'/f'{n}.jpg').convert('RGB'),dtype=float);bg=np.median(np.concatenate([ar[:,:3].reshape(-1,3),ar[:,-3:].reshape(-1,3)]),axis=0);m=median_filter(np.linalg.norm(ar-bg,axis=2),size=3)>24
  def wing(fold,edge,c,d,r,hero):
   w=abs(edge-fold)
   if w<3:return []
   # Sample the scan silhouette, constrained by manually marked furthest edge.
   f=[.018,.07,.18,.36,.64,.82,.93,.982]
   sign=1 if edge>fold else -1
   if hero: # end faces preserve the full original printed rectangle, soft outer edge
    return [(fold,c),(edge-sign*2,c),(edge,c+3),(edge,d-3),(edge-sign*2,d),(fold,d)]
   q=[]
   for t in f:
    yy=min(359,int(c+(d-c)*t));xs=np.arange(min(edge,fold),max(edge,fold))
    z=xs[m[yy,xs]]
    p=(max(z) if sign>0 else min(z)) if len(z)>w*.25 else edge-sign*min(4,w*.2)
    p=int(np.clip(p,min(edge,fold)+1,max(edge,fold)-1))
    if abs(p-fold)<w*.22:p=fold+int(sign*w*.35)
    q.append((p,c+(d-c)*t))
   return [(fold,c),*q,(fold,d)]
  rows=[]
  for i in range(4):
   c,d=ys[i:i+2];l,r=ext[i*2:i*2+2];rows.append((a,b,c,d,wing(a,l,c,d,i,i==h),wing(b,r,c,d,i,i==h)))
  order=[(h+i)%4 for i in [-1,0,1,2]]
  S[slug]=(title,iso,x['id'].rsplit('-',1)[1],x['links'][0]['href'].split('/')[-1].split('_')[0],(300,360),rows,order,False)
  META[slug]=x
 return S,META
