"""Regenerate the two test inputs without touching the release or the FL installation."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine import fl_bridge as fl
from engine.fl_live import native
from engine.flp_binary import build,make_clip,pack_note
from engine.project import Project
from tools.check_fl_roll import alter_roll
WORK=ROOT/'_work/flbridge/live'

def store(name,data):
    dest=WORK/name
    if dest.exists():
        if dest.read_bytes()!=data:raise FileExistsError(dest)
    else:
        with dest.open('xb')as f:f.write(data)
def test():
    src=ROOT/'exports/Sumeru/v2.2'
    p=Project.model_validate_json(next(src.glob('*.nacre')).read_bytes())
    raw=(src/'FL Studio/Live/Nacre_Live.flp').read_bytes()
    store('FinalTest.flp',raw)
    store('AfterTest.flp',alter_roll(raw,p)[0])
    ch=dict(name='Long flute',color='#d39750')
    events=b''.join(fl.EVENT.pack(int(960*t),fl.ctrl(0,4),v)for t,v in [(0,0),(2,200),(4,-100),(6,0)])
    raw=build('Bends',120,'4/4',[ch],[dict(**ch,notes=pack_note(80,0,7120,69,93),controllers=events)],[make_clip(0,1,7680,0)])
    store('Bends-test.flp',native(raw,{0:4}))
if __name__=='__main__':test()
