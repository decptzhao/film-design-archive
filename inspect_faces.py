"""Build a single comparison sheet from the exact stored views. No inference of approval."""
import json,subprocess,sys,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
result=Path(json.loads(Path(sys.argv[1]).read_text())['result'])
tmp=result.parent
keys=json.loads((tmp/'packed.json').read_text())['cache']
order=list(json.loads((tmp/'input/selection.json').read_text())[0])
work=tmp.parents[3]
out=tmp/'proofs';out.mkdir(exist_ok=True)
names='hero front left right top bottom back'.split()
def one(pair):
 i,k=pair
 ps=[]
 for p in (work/'cache'/keys[k]).glob('v-*/done.json'):
  meta=json.loads(p.read_text())['files']
  if all((p.parent/k/n).is_file() and hashlib.sha256((p.parent/k/n).read_bytes()).hexdigest()==meta[n] for n in ['source.jpg']+['view-'+v+'.png' for v in names]):ps.append(p.parent/k)
 if not ps:raise RuntimeError('Missing stored views for '+k)
 files=[ps[0]/'source.jpg']+[ps[0]/('view-'+f+'.png') for f in names]
 view=out/f'{i:02}-{k}.jpg'
 if not view.exists():
  subprocess.run(['magick','montage','-limit','thread','1','-background','#acada9','-gravity','center',*files,'-tile','8x1','-geometry','242x168+3+3','-quality','95',view],check=True)
 return view
with ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(one,enumerate(order,1)))
sheet=out/'source-and-six-faces.jpg'
if not sheet.exists():subprocess.run(['magick',*rows,'-append','-quality','94',sheet],check=True)
print(json.dumps({'sheet':str(sheet),'row_order':order,'columns':['source',*names]},ensure_ascii=False))
