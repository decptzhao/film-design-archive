"""Generate completely fictional, rights-cleared calibration fixtures."""
from pathlib import Path
from PIL import Image, ImageDraw
import json
p=Path(__file__).resolve().parent/'input'
(p/'thumbs').mkdir(parents=True,exist_ok=True)
rows=[]; sources=[]
colors=['#9e2b25','#255b8b','#347663','#b25f18','#70558a','#1b5a6e','#a63b65','#4a653a','#a95b2a','#385c98']
for i,col in enumerate(colors,1):
 im=Image.new('RGB',(900,1080),'#efefea');d=ImageDraw.Draw(im)
 for r in range(4):
  y=20+80*r
  d.rectangle((270,3*y,630,3*(y+80)),fill=col)
  w=80 if r==1 else 36
  for a,b in [(90-w,90),(210,210+w)]:
   d.rounded_rectangle((3*a,3*y,3*b,3*(y+80)),radius=6,fill=col)
  d.rectangle((276,3*y+40,624,3*y+105),fill='#eee9df')
  d.text((285,3*y+50),f'FIELD / {i:02} - {r+1}',fill='#212121')
  d.text((285,3*y+132),'DEMO CARTON  /  ISO 100',fill='white')
 raw=p/'raw'/str(i);raw.mkdir(parents=True,exist_ok=True)
 im.save(raw/'source.jpg',quality=97);im.resize((300,360),Image.Resampling.LANCZOS).save(p/'thumbs'/f'{i}.jpg',quality=96)
 rows.append(f'{i} 90 210 20 100 180 260 340 1 54 246 10 290 54 246 54 246')
 sources.append(dict(n=i,id=f'35mm-field-demo-ref-{i:02}',title=f'Field Demo {i:02}',meta='Format: 35mm; ISO: 100; synthetic demo, not historical',links=[dict(href=f'https://example.invalid/film-demo/{i:02}')],rotation_degrees=0,rights='Original synthetic fixture; may be distributed with code'))
(p/'sources.json').write_text(json.dumps(sources,indent=2))
(p/'measurements.tsv').write_text('\n'.join(rows)+'\n')
print(p)
