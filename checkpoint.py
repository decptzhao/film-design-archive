"""Independent, resumable round ledger. No network or implicit publication."""
import argparse,json,re,sys,zipfile
from pathlib import Path
from film import read,save,sha,require
from sync import stage

def checked(archive,round_no):
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None,'ZIP CRC failed')
    s=stage(archive,Path('.'),round_no,True)
    return dict(round=round_no,archive=archive.name,sha256=sha(archive),models=s['cards'],technical_views=s['views_in_logs'],signature=s['signature'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','record','resume','next'])
    p.add_argument('--round',type=int,required=True)
    p.add_argument('--archive',type=Path)
    p.add_argument('--ledger',type=Path,default=Path('private/checkpoints'))
    p.add_argument('--stage',choices=['library','figma','visual','rights'])
    p.add_argument('--receipt',type=Path)
    a=p.parse_args();require(a.round>0,'Positive round required')
    path=a.ledger/f'R{a.round:02}.json'
    old=read(path) if path.exists() else None
    if a.action=='prepare':
        require(a.archive and a.archive.is_file(),'Existing verified package required')
        data=checked(a.archive,a.round)
        if old:require(all(old[k]==v for k,v in data.items()),'Different package; retain old ledger and create explicit revision')
        else:old={**data,'library':None,'figma':None,'visual':None,'rights':None}
        save(path,old)
    else:
        require(old is not None,'Prepare ledger from existing archive, never resample')
        if a.action=='record':
            require(a.stage and a.receipt and a.receipt.is_file(),'Receipt file required')
            x=read(a.receipt)
            require(x.get('round')==a.round and x.get('archive_sha256')==old['sha256'],'Receipt must match round and package digest')
            if a.stage=='library':
                require(x.get('status')=='succeeded' and re.fullmatch(r'libfile[_-][a-zA-Z0-9_-]+',x.get('library_file_id','')),'Require successful actual storage receipt')
            if a.stage=='figma':
                require(x.get('ok') is True and x.get('verified')==10 and x.get('signature','').startswith(old['signature']) and re.fullmatch(r'\d+:\d+',x.get('board','')),'Require actual ten-card readback receipt')
            if a.stage in ('visual','rights'):
                require(x.get('status')=='approved' and x.get('reviewer') and x.get('evidence'),'Require explicit reviewer and evidence; do not infer approval')
            require(old[a.stage] is None or old[a.stage]==x,'Conflicting receipt: preserve prior evidence')
            old[a.stage]=x;save(path,old)
    missing=[s for s in ('library','figma','visual','rights') if not old[s]]
    archived=not any(s in missing for s in ('library','figma'))
    print(json.dumps(dict(round=a.round,models_technically_verified=old['models'],archive_verified=archived,review_complete=not missing,missing=missing,ledger=str(path)),indent=2))
    if a.action=='next':require(archived,'Round must be independently archived before starting the next')

if __name__=='__main__':
    try:main()
    except Exception as e:print(str(e),file=sys.stderr);sys.exit(1)
