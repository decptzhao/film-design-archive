#!/usr/bin/env python3
"""Film closed-carton batch runner. No network, deletion, auto-approval or publishing."""
import argparse,base64,concurrent.futures,hashlib,importlib.metadata,json,os,platform,re,shutil,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
E=ROOT/'engine'
os.environ.update(OPENBLAS_NUM_THREADS='1',LP_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',FILM_ENGINE=str(E),PYTHONDONTWRITEBYTECODE='1')
os.environ.pop('PYTHONOPTIMIZE',None)
sys.dont_write_bytecode=True
sys.path.insert(0,str(E))
FACES=['hero','rear','rearclose','front','back','right','left','top','bottom','bottomtilt','bottom-rot']
VIEWS=['view-'+f+'.png' for f in FACES]+['rotation-%s-%02d.png'%(k,i) for k,n in [('orbit',12),('pitch',11)] for i in range(n)]
BASE=['source.jpg','source-outline.svg','input.json','dieline.svg','artwork.svg','atlas.png','print-cleanup.json']
QA=['geometry-qa.json','gpu.log','cpu.log','blend-reopen.log']
def required(k):return [*BASE,k+'-realism-preview.html',k+'-closed.glb',k+'-realism-v03.blend',*QA,'qa-34.jpg',*VIEWS]
def enc(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text())
def save(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile('w',dir=p.parent,delete=False) as f:json.dump(obj,f,ensure_ascii=False,indent=1)
 os.replace(f.name,p)
def require(ok,why):
 if not ok:raise ValueError(why)
def newdir(p):
 p.mkdir(parents=True,exist_ok=True)
 return Path(tempfile.mkdtemp(prefix='v-',dir=p))
def slug(x):
 s=x['id'].removeprefix('35mm-').replace('-ref-','-')
 require(re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,119}',s),f'Unsafe ID {s!r}')
 return s
def filecheck(p,files):
 return bool(files) and all((p/n).is_file() and sha(p/n)==h for n,h in files.items())
def check_logs(q,gpu,cpu,blend,k):
 t=q['triangle_count']
 require(t>0 and q['status'].startswith('PASS') and len(q['crease_joins'])==5 and q['front_flat_paperboard_measured_in_mesh_mm']>0,k+' geometry')
 require(all(f'Rendered {n} views; {t} triangles, shader GL errors zero' in gpu for n in (11,23)),k+' GPU')
 require('PASS {' in cpu and 'error: 0' in cpu and 'ready: true' in cpu and 'triangleCount: '+str(t) in cpu,k+' CPU')
 require('CHECK PASS '+k+' '+str(q['panel_count'])+' panels, Blender + GLB reopened' in blend,k+' reopen')
def catload(work):
 fixed=read(ROOT/'catalog.json')
 more=work/'catalog'
 if more.is_dir():
  for f in sorted(more.glob('*.json')):fixed.extend(read(f))
 return list({(x['id'],x['round'],x.get('version','')):x for x in fixed}.values())
def validation(items,r,cat,mode):
 require(len(items)==10,'Exactly ten different cartons required')
 seen=set(); same=[]; errors=[]
 for m in items:
  k=m['id']
  require(re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,119}',k),'ID '+k)
  require(urlparse(m['url']).scheme in ('http','https') and urlparse(m['url']).netloc,'Missing source: '+k)
  for key in ('id','sha256','url','ref'):
   value=m.get(key)
   if not value:continue
   if (key,value) in seen:errors.append(k+' duplicate '+key)
   seen.add((key,value))
  matched=[x for x in cat if x['round']==r and x['id']==k]
  if mode=='replay' and not any(x['sha256']==m['sha256'] for x in matched):errors.append(k+' not in archived round')
  for x in cat:
   if x['round']==r and x['id']==k:continue
   if x['id']==k or x['url']==m['url'] or x['sha256']==m['sha256']:
    errors.append(k+' already in R%02d'%x['round']);break
   if x['title'].lower().strip()==m['title'].lower().strip() or (x.get('ref') and x['ref']==m.get('ref')):same.append(k)
 if mode=='new' and any(x['round']==r for x in cat):errors.append('Round already registered. Use a new round or explicit --revision.')
 if mode=='revision' and not any(x['round']==r for x in cat):errors.append('No prior round to revise')
 require(not errors,', '.join(dict.fromkeys(errors)))
 return sorted(set(same))
def raw_inputs(src):
 selected=[l for l in (src/'measurements.tsv').read_text().splitlines() if l.strip()]
 entries=read(src/'sources.json');tab={x['n']:x for x in entries}
 require(len(entries)==len(tab),'Non-unique scan numbers')
 require(len(selected)==10,'Select ten rows in measurements.tsv')
 jobs=[]
 for line in selected:
  vals=list(map(int,line.split()));require(len(vals)==17,'17 numbers per measurement row')
  n,a,b,*v=vals;y=v[:5];hero=v[5];edges=v[6:]
  require(0<=a<b<=300 and 0<=y[0]<y[1]<y[2]<y[3]<y[4]<=360 and 0<=hero<4,'Check fold order on scan '+str(n))
  require(all(0<=l<=a and b<=rr<=300 for l,rr in zip(edges[::2],edges[1::2])) and edges[hero*2]<a-2 and edges[hero*2+1]>b+2,'Check side wings on scan '+str(n))
  x={k:v for k,v in tab[n].items() if k not in ('path','local_path')}; k=slug(x)
  require('35mm' in (x['id']+' '+x['meta']).lower() and x['rotation_degrees'] in (0,90,-90,180,270),'Check format / rotation '+k)
  ref=src/'thumbs'/f'{n}.jpg';raw=src/'raw'/str(n)/'source.jpg'
  require(raw.is_file() and ref.is_file(),'Missing registered input '+k)
  from PIL import Image
  with Image.open(ref) as im:require(im.size==(300,360),'Registration grid must be 300 x 360');im.verify()
  with Image.open(raw) as im:im.verify()
  item=dict(id=k,title=x['title'].split(' (ref:')[0].replace('[35mm] ',''),ref=x['id'].rsplit('-',1)[1],url=x['links'][0]['href'],sha256=sha(raw),thumb=sha(ref),measurement=vals,source=x)
  jobs.append(item)
 return jobs
def from_zip(src):
 with zipfile.ZipFile(src) as z:
  rows=json.loads(z.read('manifest.json'));jobs=[]
  require(len(rows)==10,'Expected 10 entries')
  for m in rows:
   k=m['id']; base='models/'+k+'/';cfg=json.loads(z.read(base+'input.json'))
   ds={f:digest(z.read(base+f)) for f in BASE}
   require(cfg['id']==k and m['source_sha256']==ds['source.jpg'] and m['atlas_sha256']==ds['atlas.png'],k+' archive mismatch')
   item=dict(id=k,title=m['title'],ref=m['archive_ref'],url=m['source_url'],sha256=ds['source.jpg'],prepared=ds,iso=m['iso'],source={'id':k,'meta':m.get('source_metadata',''),'rotation_degrees':m.get('source_rotation_degrees',0),'links':[{'href':m['source_url']}]})
   jobs.append(item)
 return jobs
def engine_version():
 libs={k:importlib.metadata.version(k) for k in ['numpy','scipy','pillow']}
 libs['python']=platform.python_version()
 for cmd in ['node','blender']:
  loc=Path(shutil.which(cmd) or 'MISSING')
  require(loc.is_file(),cmd+' missing')
  libs[cmd]=[loc.name,loc.stat().st_size,loc.stat().st_mtime_ns]
 libs['canvas']=subprocess.check_output(['node','-p','require("@napi-rs/canvas/package.json").version'],cwd=ROOT,text=True).strip()
 for f in ['/usr/lib/x86_64-linux-gnu/libEGL.so.1','/usr/lib/x86_64-linux-gnu/dri/swrast_dri.so','/usr/lib/x86_64-linux-gnu/libGLESv2.so.2']:
  p=Path(f)
  if p.is_file():libs[p.name]=[p.stat().st_size,p.stat().st_mtime_ns]
 return dict(runtime=libs,files={p.name:sha(p) for p in sorted(E.iterdir()) if p.is_file() and p.name not in ['package.py','review.py']},builder=digest((Path(__file__).read_text().split('def pack(')[0]).encode()))
def lighting(work,version):
 cache=E/'lighting.json';d=read(cache)
 hdr=version['files']['studio-environment.hdr'];baker=version['files']['bake_studio.py']
 if (d['sha256'],d['baker'])!=(hdr,baker):
  cache=work/('lighting-'+hdr[:16]+'-'+baker[:16]+'.json')
  if not cache.exists():subprocess.run([sys.executable,E/'bake_studio.py',cache],check=True)
  d=read(cache);require(d['sha256']==hdr and d['baker']==baker,'Rebuild lighting cache')
 return cache
def stage_one(p,k,cmd,log):
 with open(p/log,'ab') as out:
  res=subprocess.run(cmd,cwd=p,stdout=out,stderr=out)
  if res.returncode:raise RuntimeError(f'{k}: {Path(cmd[0]).name} failed, see {p/log}')
def run_one(m,src,tmp,template,studio):
 k=m['id'];p=tmp/k;p.mkdir();now=time.monotonic()
 py=sys.executable
 if 'prepared' in m:
  with zipfile.ZipFile(src) as z:
   for f in BASE:
    d=z.read(f'models/{k}/'+f);require(digest(d)==m['prepared'][f],k+' source changed');(p/f).write_bytes(d)
   import re
   art=re.search(rb'data:image/png;base64,([A-Za-z0-9+/=]+)',(p/'artwork.svg').read_bytes())
   if art:(p/'artwork.png').write_bytes(base64.b64decode(art.group(1),validate=True))
 else:
  save(tmp/'selection.json',[{k:template[k]},{k:m['source']}])
  n=m['source']['n']
  shutil.copyfile(src/'raw'/str(n)/'source.jpg',tmp/'original.jpg')
  shutil.copyfile(src/'thumbs'/f'{n}.jpg',p/'source-registration.jpg')
  require(sha(tmp/'original.jpg')==m['sha256'] and sha(p/'source-registration.jpg')==m['thumb'],k+' input changed')
  stage_one(tmp,k,[py,E/'prepare.py',k],'registration.log')
  shutil.copyfile(p/'atlas.png',p/'atlas-before-cleanup.png')
  stage_one(p,k,[py,E/'crease_cleanup.py','.'],'build.log')
  stage_one(p,k,['node',E/'stock.cjs'],'build.log')
 cfg=read(p/'input.json')
 require(cfg['source_url']==m['url'] and cfg['id']==k and cfg['title']==m['title'],k+' wrong source or title')
 for n in ['build_box.py','rounded_carton.py','measure_geometry.py','make_preview.py','gpu_check.py','test_cpu.cjs','create_blend.py','cpu.js']:
  shutil.copyfile(E/n,p/n)
 import html
 (p/'template.html').write_text((E/'template.html').read_text().replace('Film carton',html.escape(m['title'])))
 shutil.copyfile(studio,p/'lighting.json')
 if not (p/'poster-no-shadow.png').exists():shutil.copyfile(p/'atlas.png',p/'poster-no-shadow.png')
 target=p/(k+'-realism-preview.html')
 for prog,log in [('rounded_carton.py','build.log'),('measure_geometry.py','build.log'),('make_preview.py','preview.log')]:
  stage_one(p,k,[py,prog],log)
 stage_one(p,k,[py,'gpu_check.py',target.name],'gpu.log')
 old=base64.b64encode((p/'poster-no-shadow.png').read_bytes());new=base64.b64encode((p/'view-hero.png').read_bytes())
 data=target.read_bytes();token=b'"poster":"'+old+b'"'
 require(data.count(token)==1,'Preview payload mismatch')
 target.write_bytes(data.replace(token,b'"poster":"'+new+b'"'))
 shutil.copyfile(p/'view-hero.png',p/'poster-no-shadow.png')
 stage_one(p,k,['node','test_cpu.cjs'],'cpu.log')
 stage_one(p,k,[py,E/'export_static.py','.'],'build.log')
 stage_one(p,k,['blender','-b','-t','1','--python-exit-code','42','-P',p/'create_blend.py'],'blend-reopen.log')
 stage_one(p,k,[py,E/'proof.py'],'build.log')
 q=read(p/QA[0]);check_logs(q,*[(p/n).read_text() for n in QA[1:]],k)
 files=required(k)+[n for n in ['artwork.png','source-registration.jpg','atlas-before-cleanup.png'] if (p/n).exists()]
 require(all((p/f).stat().st_size>0 for f in files),k+' empty member')
 checks={n:sha(p/n) for n in files}
 save(tmp/'done.json',dict(id=k,files=checks,seconds=round(time.monotonic()-now,3)))
 return p
def reuse(root,k):
 if root.is_dir():
  for proof in root.glob('v-*/done.json'):
   try:
    d=read(proof);p=proof.parent/k
    if d['id']==k and set(required(k))<=set(d['files']) and filecheck(p,d['files']):return p
   except (OSError,KeyError,ValueError):pass
def pack(args,items,paths,keys,eng):
 r=args.round
 signature=digest(enc([r,keys,[sha(paths[k].parent/'done.json') for k in paths],sha(E/'package.py'),sha(E/'review.py'),sha(Path(__file__)),[(n,sha(ROOT/n)) for n in ('sync.py','figma.js','catalog.json','README.md','START.md','inspect_faces.py') if (ROOT/n).exists()],args.mode]))
 folder=args.work/'rounds'/f'{r:02}'/signature
 for f in folder.glob('v-*/packed.json'):
  rec=read(f)
  if len(rec.get('files',{}))==2 and filecheck(f.parent/'delivery',rec['files']):return f.parent,True
 tmp=newdir(folder);run=tmp/'input';run.mkdir();(tmp/'delivery').mkdir()
 st={};meta={}
 for m in items:
  k=m['id'];p=paths[k];cfg=read(p/'input.json')
  st[k]=[m['title'],cfg['iso'],m['ref'],m['url'].split('/')[-1].split('_')[0]]
  meta[k]=m['source']
  d=run/k;d.mkdir()
  for name in [*BASE,*QA,k+'-closed.glb',k+'-realism-v03.blend',k+'-realism-preview.html','qa-34.jpg','view-hero.png','artwork.png','source-registration.jpg','atlas-before-cleanup.png']:
   if (p/name).is_file():shutil.copyfile(p/name,d/name)
 save(run/'selection.json',[st,meta]); save(run/'sources.json',list(meta.values()))
 if 'prepared' not in items[0]:
  (run/'measurements.tsv').write_text(''.join(' '.join(map(str,m['measurement']))+'\n' for m in items))
 elif args.input.is_file():
  with zipfile.ZipFile(args.input) as orig:
   for n in ['sources.json','measurements.tsv']:
    if 'generator/'+n in orig.namelist():(run/n).write_bytes(orig.read('generator/'+n))
 save(run/'provenance.json',dict(engine=eng,jobs=keys,mode=args.mode,round=r))
 stage_one(run,'pack',[sys.executable,E/'package.py',str(r)],'pack.log')
 files={p.name:sha(p) for p in (tmp/'delivery').iterdir() if p.is_file()}
 require(len(files)==2,'Package or review missing')
 save(tmp/'packed.json',dict(round=r,files=files,mode=args.mode,cache=keys))
 return tmp,False
def run(a):
 start=time.monotonic()
 a.input=a.input.resolve();a.work=a.work.resolve();a.work.mkdir(parents=True,exist_ok=True)
 if a.input.is_file():require(a.mode=='replay','Archives require --replay')
 items=from_zip(a.input) if a.input.is_file() else raw_inputs(a.input)
 warnings=validation(items,a.round,catload(a.work),a.mode)
 if a.check:return dict(round=a.round,unique=len(items),review_same_title=warnings,scope='preflight only')
 engine=engine_version();studio=lighting(a.work,engine)
 keys={m['id']:digest(enc([engine,m,sha(studio)])) for m in items}
 paths={k:reuse(a.work/'cache'/v,k) for k,v in keys.items()}
 todo=[m for m in items if paths[m['id']] is None]
 template={}
 if todo and a.input.is_dir():
  from specs import measure
  template,_=measure(a.input,[' '.join(map(str,m['measurement'])) for m in todo],{m['source']['n']:m['source'] for m in todo})
  require(len(template)==len(todo),'Registration count')
 errors=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=min(10,max(1,a.jobs))) as pool:
  workers={pool.submit(run_one,m,a.input,newdir(a.work/'cache'/keys[m['id']]),template,studio):m['id'] for m in todo}
  for f in concurrent.futures.as_completed(workers):
   k=workers[f]
   try:paths[k]=f.result()
   except Exception as e:errors.append([k,str(e)])
 if errors:raise RuntimeError(json.dumps({'failed':errors,'kept':sum(bool(x) for x in paths.values())},ensure_ascii=False))
 middle=time.monotonic()
 tmp,hit=pack(a,items,paths,keys,engine)
 result=dict(round=a.round,mode=a.mode,rebuilt=len(todo),reused=10-len(todo),pack_reused=hit,views_verified=340,seconds=round(time.monotonic()-start,3),build_seconds=round(middle-start,3),same_title=warnings,result=str(tmp/'delivery'),visual='Pending Review',rights='HOLD',figma='unverified')
 save(a.work/f'R{a.round:02}-{a.mode}.json',result)
 return result
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('input',type=Path,help='calibrated input directory, or a prepared Models.zip with --replay')
 ap.add_argument('--round',type=int,required=True);ap.add_argument('--work',type=Path,default=Path('film-work'))
 ap.add_argument('--jobs',type=int,default=min(4,max(1,(os.cpu_count() or 2)//2)))
 opt=ap.add_mutually_exclusive_group()
 opt.add_argument('--replay',dest='mode',action='store_const',const='replay')
 opt.add_argument('--revision',dest='mode',action='store_const',const='revision')
 ap.set_defaults(mode='new');ap.add_argument('--check',action='store_true')
 a=ap.parse_args()
 try:require(a.round>0,'round must be positive');print(json.dumps(run(a),ensure_ascii=False,separators=(',',':')))
 except Exception as e:print(str(e)[:1600],file=sys.stderr);sys.exit(1)
