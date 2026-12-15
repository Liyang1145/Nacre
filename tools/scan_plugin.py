"""One isolated scanner process per installed plug-in."""
import sys, json
from engine import plugins
if __name__=='__main__':
    p=plugins.open_vst(sys.argv[1])
    print('NACRE_RESULT='+json.dumps(dict(name=sys.argv[1],instrument=p.is_instrument)),flush=True)

