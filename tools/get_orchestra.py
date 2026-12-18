"""Download public archives directly from publishers. Only unpack validated data files locally."""
from pathlib import Path
import json, time, zipfile, shutil, hashlib, concurrent.futures
import httpx

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / '_work'
sources = {
    'vpo-waves': ('vpo', 'https://virtualplaying.com/go/virtual-playing-orchestra-v3-2-wave-files-archive/'),
    'vpo-standard': ('vpo', 'https://virtualplaying.com/go/virtual-playing-orchestra-v3-3-standard-scripts/'),
    'vpo-performance': ('vpo', 'https://virtualplaying.com/go/virtual-playing-orchestra-v3-3-performance-scripts/'),
    'philharmonia': ('philharmonia','https://philharmonia-assets.s3-eu-west-1.amazonaws.com/uploads/2020/02/12112005/all-samples.zip')
}

def download(item):
    key, (dest,url) = item
    p=TMP/(key+'.zip')
    for attempt in range(3):
        if p.exists() and zipfile.is_zipfile(p): break
        try:
            with httpx.stream("GET",url,follow_redirects=True,timeout=80) as r:
                print(key,r.status_code,str(r.url).split('?')[0],r.headers.get('content-length'),r.headers.get('content-type'),flush=True)
                r.raise_for_status()
                with p.with_suffix('.part').open('wb') as out:
                    for b in r.iter_bytes(262144):
                        if not out.tell() and b[:2]!=b'PK':raise IOError('not a zip: '+str(b[:100]))
                        out.write(b)
                p.with_suffix('.part').replace(p)
            if zipfile.is_zipfile(p):break
        except Exception as ex:
            print(key,str(ex)[:160],flush=True)
            if "403" in str(ex): return None
            time.sleep(3*(1+attempt))
    else:return None
    with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    return key,dict(source=url,folder=dest,bytes=p.stat().st_size,sha256=digest)

def extract(key,info):
    target=ROOT/'library'/info['folder']
    with zipfile.ZipFile(TMP/(key+'.zip')) as z:
        total=0
        for f in z.infolist():
            path=(target/f.filename).resolve()
            if not path.is_relative_to(target) or f.is_dir() or '__MACOSX' in path.parts: continue
            if path.name.lower()!='license.htm' and path.suffix.lower() not in ('.sfz','.sf2','.flac','.ogg','.mp3','.wav','.aiff','.aif','.txt','.md','.pdf','.inc','.sfh','.cfg','.rtf','.xml','.csv','.sfzinc',''): continue
            path.parent.mkdir(parents=True,exist_ok=True)
            with z.open(f) as src, path.open('wb') as dst: shutil.copyfileobj(src,dst,262144)
            total+=1
        info['files']=total
    print(key,total,'extracted',flush=True)

if __name__=='__main__':
    import sys
    TMP.mkdir(exist_ok=True)
    log=ROOT/'library'/'downloads.json'
    results=json.loads(log.read_bytes()) if log.exists() else {}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for result in pool.map(download, [(k,v) for k,v in sources.items() if len(sys.argv)==1 or k in sys.argv[1:]]):
            if result:
                key,info=result
                extract(key,info)
                results[key]=info
                log.write_text(json.dumps(results,indent=2), encoding='utf8')

