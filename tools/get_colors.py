"""Fetch the selected CC0 timbres only, checking the upstream Git blob IDs."""
import concurrent.futures, hashlib, json, pathlib, urllib.parse, time
import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
PIN = 'c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e'
def chosen(p):
    return p.lower().endswith('.wav') and any(f'/{tag}/' in p for tag in (
        'Wine Glasses/Sustains','Harpsichord, French/Sustains','Ocean Drum','Concert Harp',
        'Mark Trees','Clash Cymbals 2','Suspended Cymbal 1','Baroque Soprano Recorder',
        'Grand Piano, Steinway B/NoSus','Grand Piano, Steinway B/Sus',
        'Triangles','Snare Drum, Modern 1','Bass Drum 1','Tambourine 1','Hand Chimes',
        'Bell Tree','Vibraphone','Gong 1','Tubular Bells 1','Glockenspiel','Finger Cymbals',
        'Sleigh Bells','Suspended Cymbal 2','Folk Harp','Baroque Alto Recorder','Woodblock'
    )) and ('/Legacy/' not in p or 'windchimes_' in p)

def run():
    cache = ROOT / '_work' / 'VCSL.json'
    cache.parent.mkdir(exist_ok=True)
    if not cache.exists():
        url = 'https://api.github.com/repos/sgossner/VCSL/git/trees/'+PIN+'?recursive=1'
        cache.write_bytes(httpx.get(url,timeout=40).raise_for_status().content)
    index = json.loads(cache.read_bytes())
    assert index['sha'] == PIN
    work = [x for x in index['tree'] if chosen(x['path'])]
    print('Total',len(work),sum(x['size'] for x in work)//1000000,'MB', flush=True)
    base = (ROOT / 'library' / 'colors').resolve()
    base.mkdir(exist_ok=True,parents=True)
    # Avoid concurrent GetFinalPathNameByHandle calls while creating a parent.
    for x in work:
        dest=base/x['path']
        if '..' in dest.parts or not dest.is_relative_to(base):
            raise ValueError(x['path'])
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.resolve().is_relative_to(base):
            raise ValueError(dest)
    def check(data,x):
        return len(data) == x['size'] and hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==x['sha']
    def fetch(x):
        p=x['path']
        file=base/p
        if file.exists() and check(file.read_bytes(),x):
            return True
        file.parent.mkdir(exist_ok=True,parents=True)
        for attempt in range(5):
            try:
                data=client.get('https://raw.githubusercontent.com/sgossner/VCSL/'+PIN+'/'+urllib.parse.quote(p)).raise_for_status().content
                if check(data,x):
                    file.write_bytes(data)
                    return True
                err='checksum'
            except Exception as e:
                err=str(e)
            time.sleep(1+attempt)
        print('failed',p,err,flush=True)
        return False
    with httpx.Client(timeout=55,follow_redirects=True) as client, concurrent.futures.ThreadPoolExecutor(5) as pool:
        ok=0
        for i,r in enumerate(pool.map(fetch,work),1):
            ok+=int(r)
            if i%25==0: print('Verified',ok,'of',i,flush=True)
    print('Verified',ok,'/',len(work))
    (base/'sources.json').write_text(json.dumps({'commit':PIN,'files':work},ensure_ascii=False,indent=1),encoding='utf8')
    if ok!=len(work):raise SystemExit(1)

if __name__=='__main__':run()
