"""Small, offline handoff for the Figma connector. Keep signed URLs out of the manifest."""
import base64,sys,io,concurrent.futures,zipfile,mimetypes,subprocess,urllib.request,urllib.error,json,os,re,argparse,hashlib,tempfile
from pathlib import Path
from xml.etree import ElementTree as XML
from film import digest,read,sha,save,require,check_logs,newdir,validation,catload
RASTER={'source':'source.jpg','atlas':'atlas.png','qa':'qa/34-views.jpg','hero':'hero.jpg'}
def artwork(z,prefix,f):
 if f!='@artwork':return z.read(prefix+f)
 m=re.search(rb'data:image/png;base64,([A-Za-z0-9+/=]+)',z.read(prefix+'artwork.svg'))
 require(m,'Missing embedded print raster')
 return base64.b64decode(m.group(1),validate=True)
def stage(zfile,root,r,inspect_only=False):
 from PIL import Image
 start=__import__('time').monotonic()
 require(r>0,'bad round')
 with zipfile.ZipFile(zfile) as z:
  names=set(z.namelist());require(len(names)==len(z.namelist()),'Duplicate ZIP entry')
  models=json.loads(z.read('manifest.json'));require(len(models)==10,'Expected 10')
  index=[];cards=[];existing=set();urls=set();inputs=set();combined=[]
  for m in models:
   k=m['id']; require(k not in existing and re.fullmatch('[a-z0-9][a-z0-9_-]{0,119}',k),'Duplicate or invalid ID')
   require(m['source_url'] not in urls and m['source_sha256'] not in inputs,'Duplicate asset '+k)
   existing.add(k);urls.add(m['source_url']);inputs.add(m['source_sha256'])
   prefix=f'models/{k}/'
   def get(name):return z.read(prefix+name)
   q=json.loads(get('qa/geometry-qa.json'));check_logs(q,*[get('qa/'+n).decode() for n in ['gpu.log','cpu.log','blend-reopen.log']],k)
   for n,prop in [('source.jpg','source_sha256'),('atlas.png','atlas_sha256'),(k+'-closed.glb','model_sha256')]:
    require(digest(get(n))==m[prop],'File digest mismatch '+k+' '+n)
   for f in [k+'-realism-v03.blend',k+'-realism-preview.html','source-outline.svg','artwork.svg','panel-map.json','input.json','print-cleanup.json']:
    require(z.getinfo(prefix+f).file_size>0,'Missing '+f)
   cfg=json.loads(get('input.json'));require(cfg['id']==k and cfg['source_url']==m['source_url'],k+' source')
   vec=get('dieline.svg').decode('utf-8-sig')
   tree=XML.fromstring(vec);tags=[n.tag.split('}')[-1] for n in tree.iter()]
   require(tags[0]=='svg' and set(tags)<={'svg','g','path','title','desc'} and tags.count('path')>=2 and 'CUT' in vec and 'FOLD' in vec and len(vec)<8500 and not re.search(r'on\w+=|href\s*=|url\(',vec,re.I),k+' unexpected vector layout')
   files=dict(RASTER)
   if prefix+'source-registration.jpg' in names:files['registration']='source-registration.jpg'
   if prefix+'artwork.png' in names:files['artwork']='artwork.png'
   elif prefix+'atlas-before-cleanup.png' in names:files['artwork']='@artwork'
   if prefix+'atlas-before-cleanup.png' in names:files['before']='atlas-before-cleanup.png'
   evidence={key:digest(artwork(z,prefix,f)) for key,f in files.items()}
   evidence.update(dieline=digest(vec.encode()),config=digest(get('input.json')),model=m['model_sha256'])
   sign=digest(json.dumps(evidence,sort_keys=True).encode())
   index.append(dict(round=r,id=k,title=m['title'],ref=m.get('archive_ref',''),url=m['source_url'],sha256=m['source_sha256'],version=sign))
   combined.append(sign)
   cards.append(dict(id=k,title=m['title'],source=m['source_url'],rotation=cfg.get('source_rotation_degrees',0),dieline=vec,files=files,signature=sign))
  sig=digest(('|'.join(combined)).encode());delta=dict(round=r,cards=10,views_in_logs=340,signature=sig[:12],files=sum(len(m['files']) for m in cards))
  if inspect_only:return delta
  root=root.resolve()/f'R{r:02}'/sig;root.mkdir(parents=True,exist_ok=True)
  def convert(row):
   k=row['id']; folder=root/k;folder.mkdir(exist_ok=True)
   for key,f in row['files'].items():
    original=artwork(z,'models/'+k+'/',f); name=key+('.png' if f=='@artwork' else Path(f).suffix)
    if key not in ['qa','hero','registration'] and len(original)>450000:
     name=key+'-display.jpg'
     # Technical viewing copies only. The ZIP and source remain untouched.
     original=subprocess.run(['magick','-limit','thread','1','-','-resize','2200x2200>','-quality',('92' if key=='source' else '95'),'jpg:-'],input=original,capture_output=True,check=True).stdout
    require(0<len(original)<10000000,k+' '+key+' exceeds connector limit')
    with Image.open(io.BytesIO(original)) as im:im.verify()
    dst=folder/name
    if dst.exists():require(sha(dst)==digest(original),'Staged file conflict '+str(dst))
    else:dst.write_bytes(original)
    row['files'][key]=dict(path=k+'/'+name,sha256=digest(original))
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(convert,cards))
  job=root/'queue.json'
  save(job,dict(round=r,signature=sig,cards=cards,index=index,archive=zfile.name,archive_sha256=sha(zfile)))
  return {**delta,'queue':str(job),'seconds':round(__import__('time').monotonic()-start,2)}
def post(job):
 # Called only by the authorized connector. Do not print URLs, receipts or binary payloads.
 data=read(job); table={(c['id'],k):entry for c in data['cards'] for k,entry in c['files'].items()}
 submissions=json.load(sys.stdin)
 require(0<len(submissions)<=60,'Connector batch size')
 def send(t):
  try:
   ent=table[t['id'],t['key']]; p=(job.parent/ent['path']).resolve()
   require(p.is_relative_to(job.parent.resolve()) and p.is_file() and sha(p)==ent['sha256'],'File changed')
   require(t['url'].startswith('https://'),'HTTPS required')
   req=urllib.request.Request(t['url'],data=p.read_bytes(),headers={'Content-Type':mimetypes.guess_type(p.name)[0]},method='POST')
   with urllib.request.urlopen(req,timeout=160) as response:response.read(64);return response.status
  except urllib.error.HTTPError as e:return e.code
  except Exception:return 0
 with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:status=list(pool.map(send,submissions))
 return dict(sent=len(submissions),failed=[(v['node'],s) for v,s in zip(submissions,status) if not (200<=s<300)])
def record(job,work,package_id):
 d=read(job);r=d['round'];receipt=json.load(sys.stdin)
 require(receipt.get('ok')==True and receipt.get('signature')==d['signature'] and receipt.get('round')==r and receipt.get('verified')==10 and re.fullmatch(r'\d+:\d+',receipt.get('board','')),'Missing complete connector audit')
 require(re.fullmatch(r'libfile[_-][A-Za-z0-9_-]+',package_id),'Use actual saved Library model ID')
 entries=[dict(x,board=receipt['board'],archive=package_id,archive_sha256=d['archive_sha256']) for x in d['index']]
 for x in entries:x['round']=r
 result=work/'catalog'/('R%02d-'%r+d['signature']+'.json')
 if result.exists():require(read(result)==entries,'Receipt conflict')
 else:save(result,entries)
 save(job.parent/'verified.json',receipt)
 # Accumulated index for the next workspace. Existing catalog versions remain in place.
 export=work/('Film-Index-R%02d-'%r+d['signature'][:12]+'.json')
 prior=catload(work)
 unique={(m['id'],m['round'],m.get('version','')):m for m in prior}
 save(export,list(unique.values()))
 return dict(round=r,verified=10,board=receipt['board'],index=str(export),status='visual and rights review separate')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('action',choices=['stage','inspect','post','record'])
 p.add_argument('path',type=Path);p.add_argument('--round',type=int);p.add_argument('--work',type=Path,default=Path('film-work'));p.add_argument('--package-id')
 a=p.parse_args()
 try:
  if a.action=='post':s=post(a.path)
  elif a.action=='record':s=record(a.path,a.work,a.package_id)
  else:s=stage(a.path,a.work/'figma',a.round,a.action=='inspect')
  print(json.dumps(s,ensure_ascii=False,separators=(',',':')))
 except Exception as e:print(str(e)[:400],file=sys.stderr);sys.exit(1)
