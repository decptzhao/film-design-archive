from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from review import S,META
from review import review,F
import zipfile,json,hashlib,sys,html,io,re
ROOT=Path.cwd();D=ROOT.parent/'delivery'
r=int(sys.argv[1]);keys=list(S)
assert len(keys)==10
for k in keys:
 p=ROOT/k
 assert 'CHECK PASS' in (p/'blend-reopen.log').read_text(),k
 assert 'Rendered 11 views' in (p/'gpu.log').read_text() and 'Rendered 23 views' in (p/'gpu.log').read_text()
 assert 'PASS {' in (p/'cpu.log').read_text()
reviewfile=review(r,keys)
zf=D/f'Film-Round-{r:02d}-Models.zip'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[];cards=[]
with zipfile.ZipFile(zf,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 z.write(reviewfile,reviewfile.name)
 z.writestr('README.txt',f'Film / Round {r:02d} — 10 closed paper carton candidates.\n解压后打开 index.html，选择任意一款交互浏览。仅闭合纸盒；扫描贴图/混合 SVG 非完整矢量重绘，原扫描作为证据保留，展示材质按新品状态清理。残痕、细字和墨色待审。尺寸、厚度、隐藏胶翼与实际封合均为外观近似或未实测。公开授权 HOLD。Mac/iOS 实机未测试。')
 for k in keys:
  p=ROOT/k;title,iso,ref,code,*_=S[k];m=META[k];prefix=f'models/{k}/'
  c=json.loads((p/'input.json').read_text());q=json.loads((p/'geometry-qa.json').read_text());(p/'panel-map.json').write_text(json.dumps(dict(source=c['source_ref'],source_url=c['source_url'],normalized_regions=c['regions'],source_row_order=c['source_row_order'],source_rotation_degrees=c['source_rotation_degrees'],dimensions_mm=q['dimensions_mm'],paper_thickness_mm=q['front_flat_paperboard_measured_in_mesh_mm'],dimension_status='visual estimate only',layout='Four normalized body panels; sampled side wings, approximate hidden closure.'),ensure_ascii=False,indent=2))
  for f in ['source.jpg','source-outline.svg','dieline.svg','input.json','artwork.svg','atlas.png','print-cleanup.json',k+'-closed.glb',k+'-realism-v03.blend','panel-map.json',k+'-realism-preview.html','hero.jpg']:
   z.write(p/f,prefix+f,compress_type=zipfile.ZIP_STORED if f.endswith(('.png','.jpg')) else zipfile.ZIP_DEFLATED)
  for f in ['geometry-qa.json','gpu.log','cpu.log','blend-reopen.log']:
   z.write(p/f,prefix+'qa/'+f)
  z.write(p/'qa-34.jpg',prefix+'qa/34-views.jpg',compress_type=zipfile.ZIP_STORED)
  # artwork.svg embeds the real print PNG byte-for-byte. Store it again only if the SVG differs.
  import base64
  keep=['source-registration.jpg','atlas-before-cleanup.png']
  if (p/'artwork.png').exists() and base64.b64encode((p/'artwork.png').read_bytes()) not in (p/'artwork.svg').read_bytes():keep.append('artwork.png')
  for extra in keep:
   if (p/extra).exists():z.write(p/extra,prefix+extra,compress_type=zipfile.ZIP_STORED)
  url=m['links'][0]['href'];rows.append(dict(id=k,title=title,iso=iso,archive_ref=ref,source_url=url,source_metadata=m['meta'],source_sha256=sha(p/'source.jpg'),atlas_sha256=sha(p/'atlas.png'),model_sha256=sha(p/(k+'-closed.glb')),status='Pending Review: limited geometry, 34 offscreen GLSL views, Canvas interaction simulation, Blender+GLB reopen',rights='HOLD – rights for archive photo and package artwork not established separately',source_rotation_degrees=m['rotation_degrees']))
  esc=html.escape
  cards.append(f'<a class="card" href="{prefix}{k}-realism-preview.html"><img src="{prefix}hero.jpg" alt="{esc(title)}"><span>{esc(title)}</span><small>ISO {iso if iso else "—"} · {ref}</small></a>')
 z.writestr('manifest.json',json.dumps(rows,ensure_ascii=False,indent=2));z.writestr('index.html',f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Film Round {r:02d}</title><style>*{{box-sizing:border-box}}body{{margin:0;background:#acada9;color:#222;font:16px system-ui,sans-serif}}header{{padding:48px 5vw 30px}}h1{{font-size:36px;font-weight:500;margin:0 0 12px}}p{{color:#444;margin:0}}main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:32px;padding:20px 5vw 64px}}.card{{display:flex;align-items:center;flex-direction:column;color:inherit;text-decoration:none;padding:18px 12px;gap:10px;border:1px solid transparent;border-radius:6px}}.card:hover,.card:focus-visible{{border-color:#666}}img{{width:100%;height:235px;object-fit:contain}}small{{color:#52544e}}</style><header><h1>FILM / ROUND {r:02d}</h1><p>10 款 35mm 纸盒 · 点击进入旋转预览</p></header><main>{''.join(cards)}</main></html>''')
 # Include this engine independently of the previous rounds.
 base=Path(__file__).resolve().parent
 for f in sorted(base.iterdir()):
  if f.is_file():z.write(f,'generator/engine/'+f.name)
 for f in ['film.py','README.md','figma.js','sync.py','catalog.json','inspect_faces.py','START.md']:
  if (base.parent/f).is_file():z.write(base.parent/f,'generator/'+f)
 for f in ['sources.json','measurements.tsv','selection.json','provenance.json']:
  if (ROOT/f).is_file():z.write(ROOT/f,'generator/'+f)
with zipfile.ZipFile(zf) as z:
 if z.testzip() is not None:raise ValueError('ZIP CRC failed')
print(zf.name,zf.stat().st_size,'PASS',flush=True)
