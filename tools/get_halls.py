"""Source recordings from the OpenAIR library. Only the two selected rows
are required for a mix. The others can be used for comparisons."""
from pathlib import Path
import json,httpx,hashlib,soundfile as sf,io,concurrent.futures as cf
root=Path(__file__).resolve().parents[1]/'library/openair'
root.mkdir(parents=True,exist_ok=True)
base='https://webfiles.york.ac.uk/OPENAIR/IRs/'
HALL='jack-lyons-concert-hall-university-york/'
CLUB='spokane-womans-club/'
urls=[HALL+f'b-format/rir_jack_lyons_lp{n}_96k.wav'for n in range(1,5)]+[CLUB+'stereo/spokane_womans_club_ir.wav']
def fetch(src):
    f=root/Path(src).name
    if not f.exists():
        r=client.get(base+src).raise_for_status()
        info=sf.info(io.BytesIO(r.content))
        assert info.channels in [2,4] and info.frames>100000
        f.write_bytes(r.content)
    info=sf.info(f)
    row=dict(name=f.name,source=base+src,readme=base+src.split('/')[0]+'/Read%20Me.txt',rate=info.samplerate,
             channels=info.channels,frames=info.frames,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    print(f.name,row['frames'])
    return row
if __name__=='__main__':
    with httpx.Client(timeout=55,follow_redirects=True) as client,cf.ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(fetch,urls))
    out=root/'sources.json'
    if out.exists():assert json.loads(out.read_bytes())==rows
    out.write_text(json.dumps(rows,indent=2))

