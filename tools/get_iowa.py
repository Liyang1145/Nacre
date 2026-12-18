"""Selected stereo recordings from the University of Iowa, Lawrence Fritts."""
from get_orchestra import download, extract, ROOT, TMP
from urllib.parse import urljoin
import json, re, httpx, concurrent.futures

def discover(name):
    url = f'https://theremin.music.uiowa.edu/MIS-Pitches-2012/MIS{name}2012.html'
    page=TMP/(name+'.html')
    if not page.is_file():page.write_bytes(httpx.get(url,follow_redirects=True,timeout=55).raise_for_status().content)
    for i,loc in enumerate(re.findall(r'(?i)href="([^"]+\.zip)"',page.read_text(errors='ignore'))):
        yield f'iowa-{name}-{i}',('iowa/'+name,urljoin(url,loc))

if __name__=='__main__':
    TMP.mkdir(exist_ok=True)
    names=['altoflute','Cello','BbBassClarinet','BassFlute','Violin','Oboe','Horn','Flute','Viola','DoubleBass','Bassoon','BbClarinet','BbTrumpet','TenorTrombone','BassTrombone','Tuba']
    log=ROOT/'library'/'iowa.json'
    results=json.loads(log.read_bytes()) if log.exists() else {}
    items=[]
    for n in names:
        try:items.extend(list(discover(n)))
        except Exception as e: print(e)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for item in pool.map(download, items):
            if item:
                key,info=item
                extract(key,info)
                results[key]=info
                log.write_text(json.dumps(results,indent=2),encoding='utf8')
    print(len(results),'/',len(items))

