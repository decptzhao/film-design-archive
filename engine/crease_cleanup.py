import numpy as np,json,sys
from PIL import Image
from pathlib import Path
from scipy.ndimage import median_filter
P=Path(sys.argv[1]);c=json.loads((P/'input.json').read_text())
im=Image.open(P/'atlas.png').convert('RGB');a=np.array(im).astype(float);o=a.copy()
X0,X1=c['fold_grid_x'];ys=c['fold_grid_y'];S=c['side_max_px'];changes=0
# Confine corrections to the first/last 6 texture pixels at known continuous score boundaries.
# The original scan and raw panel atlas are kept unmodified in artwork.png/svg.
def repair(start,end,other0,other1,axis,startside):
 global changes
 # axis 0=y, 1=x; sample interior reference 9-13 px from the crease.
 b=a if axis==0 else a.transpose(1,0,2);v=o if axis==0 else o.transpose(1,0,2)
 center=start if startside else end-1;step=1 if startside else -1
 ref=np.median(np.stack([b[center+step*k,other0:other1] for k in range(9,14)]),axis=0)
 # Local reference variation avoids repairing explicit fine print within edge strips.
 mean=ref.mean(1);sat=ref.max(1)-ref.min(1);local=np.max(abs(ref-np.roll(ref,3,axis=0)),axis=1)
 for i in range(7):
  px=b[center+step*i,other0:other1];pm=px.mean(1);ps=px.max(1)-px.min(1)
  # Pale, desaturated anomalous crease pixels; do not overwrite a genuine dark printed stroke.
  diff=np.max(abs(px-ref),axis=1)
  m=(diff>18)&(pm>mean+5)&(ps<sat-8)&(local<24)
  m[:8]=False;m[-8:]=False
  w=np.where(m,1-i/8,0)[:,None]
  v[center+step*i,other0:other1]=px*(1-w)+ref*w
  changes+=int(m.sum())
for j in range(4):
 y0,y1=ys[j:j+2]
 if j>0:repair(y0,y1,X0,X1,0,True)
 if j<3:repair(y0,y1,X0,X1,0,False)
# The two continuous end folds; repair both adjoining face interiors independently.
y0,y1=ys[1:3]
repair(X0,X1,y0,y1,1,True);repair(X0,X1,y0,y1,1,False)
repair(X0-S,X0,y0,y1,1,False);repair(X1,X1+S,y0,y1,1,True)
Image.fromarray(np.uint8(np.round(o))).save(P/'atlas.png',optimize=True)
(P/'print-cleanup.json').write_text(json.dumps({'method':'Score-edge local anomaly cleanup, at most 7 texture pixels each side; independent source artwork preserved; non-edge wear retained; no fabricated letters','corrected_samples':changes}))
print(P.name,changes)
