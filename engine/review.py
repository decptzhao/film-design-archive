from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,sys
import json
ROOT=Path.cwd();out=ROOT.parent/'delivery';S,META=json.loads((ROOT/'selection.json').read_text());font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
F=lambda s:ImageFont.truetype(font,s)
BG=(172,173,169)
def crop(p):
 im=Image.open(p).convert('RGB');a=np.asarray(im,dtype=int);bg=a[0,0];mask=np.max(abs(a-bg),axis=2)>7
 yy,xx=np.where(mask)
 if len(xx):im=im.crop((max(0,xx.min()-15),max(0,yy.min()-15),min(im.width,xx.max()+16),min(im.height,yy.max()+16)))
 return im
def review(r,keys,save=True):
 sheet=Image.new('RGB',(1800,940),BG);d=ImageDraw.Draw(sheet)
 d.text((35,29),f'FILM / ROUND {r:02d}',font=F(42),fill='#242522');d.text((36,89),'35 mm closed paper cartons  /  Internal visual review',font=F(23),fill='#474843')
 for i,k in enumerate(keys):
  p=ROOT/k;x=i%5*360;y=150+i//5*390
  if (p/'view-hero.png').exists():
   im=crop(p/'view-hero.png');im.thumbnail((290,270),Image.Resampling.LANCZOS);sheet.paste(im,(x+(360-im.width)//2,y+(285-im.height)//2))
   if save and not (p/'hero.jpg').exists():im.save(p/'hero.jpg',quality=93)
  title,iso,*_=S[k];words=title.split();lines=['']
  for w in words:
   if d.textlength(lines[-1]+' '+w,font=F(19))>310:lines.append(w)
   else:lines[-1]=(lines[-1]+' '+w).strip()
  for z,l in enumerate(lines):d.text((x+180,y+300+z*24),l,font=F(19),fill='#232420',anchor='mt')
  d.text((x+180,y+354),f'{f"ISO {iso}" if iso else "ISO —"}  ·  ref {META[k]["id"].rsplit("-",1)[1]}',font=F(15),fill='#555650',anchor='mt')
 path=out/f'Film-Round-{r:02d}-Review.jpg' if save else ROOT/f'check-{r:02d}.jpg'
 sheet.save(path,quality=94);return path
