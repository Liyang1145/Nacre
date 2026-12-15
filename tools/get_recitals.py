"""Read University of Iowa original chromatic-scale performances from public source pages."""
from pathlib import Path
import sys,time,json,hashlib,re,os
from lxml import html
from urllib.parse import urljoin,unquote,urlparse
from collections import defaultdict,Counter
import httpx,concurrent.futures as cf,soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'library'/'recitals'
D.mkdir(exist_ok=True,parents=True)
BASE='https://theremin.music.uiowa.edu/'
def fetch(url):
    for t in range(4):
        try:
            r=client.get(url)
            if r.status_code==404:return None
            r.raise_for_status();return r.content
        except Exception as e:
            if t==3:print('failed',url,str(e)[:130],flush=True);return None
            time.sleep(1+t*2)
def discover(part):
    website=BASE+'MIS'+part+'.html'
    data=fetch(website)
    if not data:raise RuntimeError(website)
    tree=html.fromstring(data)
    paths=sorted(set(urljoin(website,s.strip())for s in tree.xpath('//a/@href') if re.search(r'\.aiff?$',s.strip(),re.I)))
    rows=[dict(part=part,website=website,url=p,filename=unquote(urlparse(p).path.split('/')[-1]))for p in paths if urlparse(p).netloc=='theremin.music.uiowa.edu']
    print(part,len(rows),[r['filename'] for r in rows[:2]],flush=True)
    (D/(part+'.json')).write_text(json.dumps(rows,indent=1),encoding='utf8')
    return rows
def get(row):
    f=D/'raw'/row['part']/row['filename']
    f.parent.mkdir(parents=True,exist_ok=True)
    if not f.exists():
        raw=fetch(row['url'])
        if raw is None:return None
        if raw[:4]!=b'FORM' or raw[8:12]not in (b'AIFC',b'AIFF'):return None
        tmp=f.with_suffix('.part');tmp.write_bytes(raw)
        info=sf.info(tmp)
        assert info.frames>25000
        tmp.replace(f)
    info=sf.info(f)
    return dict(**row,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),size=f.stat().st_size,
                rate=info.samplerate,channels=info.channels,seconds=round(info.frames/info.samplerate,3))
def wanted(r):
    n=r['filename'].lower()
    if r['part']in ('violin','viola','cello','doublebass'):return '.arco.'in n
    return any('.'+q+'.'in n for q in ['pp','mf','ff','p','f','mp'])
if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser()
    a.add_argument('parts',nargs='+');a.add_argument('--listing',action='store_true')
    args=a.parse_args()
    with httpx.Client(timeout=70,follow_redirects=True)as client,cf.ThreadPoolExecutor(4) as pool:
        lists=list(pool.map(discover,args.parts))
        if not args.listing:
            for group in lists:
                if not group:continue
                chosen=sorted([r for r in group if wanted(r)],key=lambda x:('.mf.' not in x['filename'],'.pp.' not in x['filename'],x['filename']))
                part=group[0]['part']
                matched=[]
                for j,(r,q) in enumerate(zip(chosen,pool.map(get,chosen)),1):
                    if q:matched.append(q)
                    else:print('missing',r['filename'],flush=True)
                    if j%10==0:print(part,j,'/',len(chosen),flush=True)
                out=D/(part+'-sources.json')
                out.write_text(json.dumps(matched,indent=1,ensure_ascii=False),encoding='utf8')
                print(part,'OK',len(matched),'/',len(chosen),sum(q['size']for q in matched)//1000000,'MB',flush=True)

