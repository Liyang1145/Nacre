"""Install original piano and release recordings from the same pinned performance project."""
from pathlib import Path
import json,hashlib,httpx,concurrent.futures as cf,urllib.parse as up,shutil,time
HOME=Path(__file__).resolve().parent
DEST=HOME/'piano'
index=HOME.parent/'_work/sala.json'
if not index.exists():index=DEST/'source-tree.json'
if index.exists():tree=json.loads(index.read_bytes())
else:
    tree=httpx.get('https://api.github.com/repos/sfzinstruments/SalamanderGrandPiano/git/trees/3382bf9496bba2486f5ab0de55a264d1dfc38404?recursive=1',timeout=45).raise_for_status().json()
assert tree['sha']=='3382bf9496bba2486f5ab0de55a264d1dfc38404'
sources=[s for s in tree['tree'] if s['type']=='blob' and s['path']!='.gitattributes']
def fits(data,s):
    return len(data)==s['size'] and hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()==s['sha']
def get(s):
    p=(DEST/s['path']).resolve()
    assert p.is_relative_to(DEST)
    q=HOME/'carnet/library/salamander'/p.name
    for f in (p,q):
        if f.exists() and fits(f.read_bytes(),s):
            if f!=p:shutil.copyfile(f,p)
            return 1
    for i in range(4):
        try:
            x=client.get('https://raw.githubusercontent.com/sfzinstruments/SalamanderGrandPiano/'+tree['sha']+'/'+up.quote(s['path'])).raise_for_status()
            if fits(x.content,s):
                p.write_bytes(x.content);return 1
            err='digest'
        except Exception as ex:err=str(ex)[:80]
        time.sleep(1+i)
    print('failed',s['path'],err,flush=True)
    return 0
if __name__=='__main__':
    for s in sources:(DEST/s['path']).parent.mkdir(exist_ok=True,parents=True)
    with httpx.Client(follow_redirects=True,timeout=50) as client,cf.ThreadPoolExecutor(6) as pool:
        total=0
        for i,ok in enumerate(pool.map(get,sources)):
            total+=ok
            if i%50==49:print(total,'of',i+1,flush=True)
    print(total,len(sources))
    assert len(sources)==total
    (DEST/'source-tree.json').write_text(json.dumps(tree,indent=2))
    installed=HOME.parent/'library/salamander'
    for row in sources:
        f=DEST/row['path'];copy=installed/row['path']
        copy.parent.mkdir(exist_ok=True,parents=True)
        if not copy.exists():
            try:copy.hardlink_to(f)
            except OSError:shutil.copyfile(f,copy)
        assert f.samefile(copy) or fits(copy.read_bytes(),row)
    print('Registered',installed)

