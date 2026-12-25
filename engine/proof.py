from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import io
F=lambda size:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
def proof(p,k):
  names=sorted(p.glob('view-*.png'))+sorted(p.glob('rotation-*.png'));assert len(names)==34,(k,len(names))
  sheet=Image.new('RGB',(1440,6*160),(172,173,169));d=ImageDraw.Draw(sheet)
  for i,f in enumerate(names):
   im=Image.open(f).convert('RGB');im.thumbnail((235,136),Image.Resampling.LANCZOS);x=(i%6)*240;y=(i//6)*160
   sheet.paste(im,(x+(240-im.width)//2,y));d.text((x+120,y+141),f.stem,font=F(11),anchor='mt',fill='#242522')
  b=io.BytesIO();sheet.save(b,format='JPEG',quality=83);(p/'qa-34.jpg').write_bytes(b.getvalue())
p=Path.cwd();proof(p,p.name)
