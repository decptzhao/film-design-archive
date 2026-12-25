from PIL import Image,ImageDraw
from pathlib import Path
import numpy as np,json,base64,shutil
from scipy.ndimage import distance_transform_edt,binary_erosion
from xml.sax.saxutils import escape
ROOT=Path.cwd()
BASE=Path(__file__).resolve().parent
# Coordinates are on the labelled 300 x 360 registration thumbnail, then mapped back to original scan.
# Each row lists: left fold, right fold, start/end, left contour (local source), right contour.
S,META=json.loads((ROOT/'selection.json').read_text())
import sys
def poly_path(poly):return 'M '+' L '.join(f'{x:.2f} {y:.2f}' for x,y in [*poly,poly[0]])+' Z'
for slug,(title,iso,node,code,(tw,th),rows,order,tongue) in S.items():
 if len(sys.argv)>1 and slug not in sys.argv[1:]:continue
 P=ROOT/slug;P.mkdir(exist_ok=True)
 x=META[slug];shutil.copyfile(ROOT/'original.jpg',P/'source.jpg')
 I=Image.open(P/'source.jpg').convert('RGB')
 if x['rotation_degrees']:I=I.rotate(x['rotation_degrees'],expand=True)
 # Use pixel-preserving source mapping through independent panel rows. Print and
 # evidence of prior damage stay in the artwork; do not invent missing letters.
 xs=I.width/tw;ys=I.height/th
 W,H=540,360;side=360;X0=side+20;X1=X0+W;Y0=85 if tongue else 12
 cw=X1+side+20;ch=Y0+4*H+20
 dest=Image.new('RGB',(cw,ch),'white'); mask=Image.new('L',(cw,ch));md=ImageDraw.Draw(mask)
 regions={};origpolys=[];folds=[];svgparts=[]
 x0,x1,y0,y1,left,right=rows[order[1]]
 # Determine actual outer end-flap width at the fold. CT18 has tabs beyond this end face.
 lwidth=x0-min(x for x,y in left);rwidth=max(x for x,y in right)-x1
 ls=side/lwidth;rs=side/rwidth
 for j,k in enumerate(order):
  a,b,c,d,l,r=rows[k];Y=Y0+j*H
  # source normalization per panel: correct scanning skew with per-row crop and map
  for col,sp in [(-1,l),(0,[(a,c),(b,c),(b,d),(a,d)]),(1,r)]:
   if not sp:continue
   origpolys.append(sp)
   if col==0:scale=W/(b-a);offset=X0-a*scale;lo,hi=X0,X1
   elif col<0:scale=ls;offset=X0-a*scale;lo,hi=20,X0
   else:scale=rs;offset=X1-b*scale;lo,hi=X1,X1+side
   sy=H/(d-c)
   # Clip only closure tab outside structural end (CT18). All other areas preserve real shape.
   poly=[(max(lo,min(hi,x*scale+offset)),max(Y,min(Y+H,Y+(y-c)*sy))) for x,y in sp]
   # collapse consecutive duplicates, close left/right polygons along true hinges
   p=[]
   for point in poly:
    if not p or np.linalg.norm(np.array(point)-np.array(p[-1]))>.01:p.append(point)
   if len(p)>1 and p[-1]==p[0]:p.pop()
   if len(p)<3:continue
   regions[f'{j},{col}']=p
   patch=I.transform((hi-lo,H),Image.Transform.AFFINE,(xs/scale,0,(lo-offset)*xs/scale,0,ys/sy,c*ys),Image.Resampling.BICUBIC)
   dest.paste(patch,(lo,Y))
   md.polygon(p,fill=255)
   folds.append(f'M {X0 if col<0 else X1} {Y} L {X0 if col<0 else X1} {Y+H}') if col else None
 for j in range(1,4):folds.append(f'M {X0} {Y0+j*H} L {X1} {Y0+j*H}')
 T=None
 if tongue:
  # Porst top glue tab: original scan shows the real folded tongue.
  p=[(X0+22,13),(X1-22,13),(X1,Y0),(X0,Y0)]
  regions['-1,0']=p;T=[13,Y0];md.polygon(p,fill=255)
  patch=I.crop((int(rows[0][0]*xs),int(6*ys),int(rows[0][1]*xs),int(rows[0][2]*ys))).resize((W,Y0-13),Image.Resampling.LANCZOS)
  dest.paste(patch,(X0,13));folds.append(f'M {X0} {Y0} L {X1} {Y0}')
 # Bleed all cut edges from an eroded interior region instead of sampling white scanner bed.
 arr=np.asarray(dest);m=np.asarray(mask)>0
 inside=binary_erosion(m,iterations=3)
 inds=distance_transform_edt(~inside,return_distances=False,return_indices=True)
 arr2=arr[inds[0],inds[1]]
 dest.save(P/'artwork.png');Image.fromarray(arr2).save(P/'atlas.png',optimize=True)
 cut=' '.join(poly_path(p) for p in regions.values())
 # Actual source evidence separate from normalized closure geometry.
 origcut=' '.join(poly_path(p) for p in origpolys)
 config=dict(id=slug,title=title,iso=iso,artboard_px=[cw,ch],cut_path=poly_path([(20,Y0),(X1+side,Y0),(X1+side,Y0+H*4),(20,Y0+H*4)]),cut_origin_px=[0,0],fold_path=' '.join(folds),fold_grid_x=[X0,X1],fold_grid_y=[Y0+i*H for i in range(5)],side_max_px=side,dimensions_mm=[48,32,32,.18],source_ref='Film Packaging Archive 35mm ref '+node,source_url=x['links'][0]['href'],top_sealing_tongue=T,regions=regions,source_row_order=order,source_thumb_px=[tw,th],source_notes='Manually measured panel boundaries with scan silhouette sampling; approximate cut contours, stock dimensions and closure. Scan print retained, not full vector restoration. Original archival wear remains. Interior glue seam and actual size unverified.')
 config['source_rotation_degrees']=x['rotation_degrees'];config['source_metadata']=x['meta'];config['rights_status']='HOLD: archive source; redistribution permission not verified'
 (P/'input.json').write_text(json.dumps(config,ensure_ascii=False,indent=2))
 (P/'dieline.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw} {ch}"><g id="CUT-panels" fill="none" stroke="#d33" stroke-width="1.5"><path d="{cut}"/></g><g id="FOLD" fill="none" stroke="#1681c4" stroke-dasharray="6 3"><path d="{config["fold_path"]}"/></g></svg>')
 (P/'source-outline.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {tw} {th}"><g id="source-panel-contours" fill="none" stroke="#d33" stroke-width="1"><path d="{origcut}"/></g></svg>')
 # Hybrid editable SVG: exact scan-based print layers, each panel independently movable; not full vector tracing.
 buff=base64.b64encode((P/'artwork.png').read_bytes()).decode();defs=[];layers=[]
 for key,p in regions.items():
  k=key.replace(',','_');defs.append(f'<clipPath id="clip{k}"><path d="{poly_path(p)}"/></clipPath>')
  layers.append(f'<g id="panel{k}" clip-path="url(#clip{k})"><use href="#print" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="#print"/></g>')
 (P/'artwork.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {cw} {ch}" width="{cw}" height="{ch}"><defs><image id="print" width="{cw}" height="{ch}" xlink:href="data:image/png;base64,{buff}"/>{"".join(defs)}</defs>{"".join(layers)}</svg>')
 # Seed poster before GPU rendering, final overwritten by real hero
 Image.new('RGB',(100,100),(172,173,169)).save(P/'poster-no-shadow.png')
 print(slug,len(regions),dest.size)
