from pathlib import Path
from datetime import datetime
import sys,struct,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine.flp_binary import frame,HEADER,enc,fl_homes
from engine.fl_live import NAME,CID,BINARY,wrap
def preset_dir():
    for home in fl_homes():
        folder=home/'Misc/Shared Data/FL Studio/Presets/Plugin database/Installed/Generators'
        if folder.is_dir():return folder/'VST3'
    raise FileNotFoundError('未找到 FL 20 插件数据库，请设置 NACRE_FL_HOME 指向安装目录')

def fst(payload,name=NAME):
    data=b''.join(frame(k,v)for k,v in [(199,b'11.5.5\0'),(28,3),(201,enc('Fruity Wrapper')),
        (212,struct.pack('<13I',0,0,2,0,16,0,0,0,0,0,0,0,0)),(203,enc(name)),(213,payload)])
    return HEADER.pack(b'FLhd',6,0x30,2,48,b'FLdt',len(data))+data
def dbfiles(path=BINARY):
    dt=struct.unpack('<Q',struct.pack('<d', (datetime.fromtimestamp(path.stat().st_mtime)-datetime(1899,12,30)).total_seconds()/86400))[0]
    info=dict(fileversion=2,iconindex=48,color='$40B6F6',tip='VST3 / 64 bit',ps_name=NAME,
        ps_presetfilename='%FLPluginDBPath%\\Installed\\Generators\\VST3\\'+NAME+'.fst',
        ps_files=1,ps_file_name_0=NAME,ps_file_filename_0=str(path.resolve()),ps_file_plugclass_0=8,ps_file_type_0=2,
        ps_file_bitsize_0=64,ps_file_guid_0='{'+str(CID).upper()+'}',ps_file_date_0=dt,ps_file_size_0=path.stat().st_size,
        ps_file_scanflags_0=1,ps_file_vendorname_0='Nacre',ps_file_category_0='Instrument|Sampler')
    return {NAME+'.fst':fst(wrap()),NAME+'.nfo':''.join(f'{k}={v}\r\n'for k,v in info.items()).encode('mbcs')}
def register(path=BINARY):
    items=dbfiles(path)
    folder=preset_dir()
    folder.mkdir(exist_ok=True)
    for key,data in items.items():
        f=folder/key
        if f.exists()and f.read_bytes()!=data:raise FileExistsError(f)
    for key,data in items.items():
        f=folder/key
        if not f.exists():
            with f.open('xb')as fp:fp.write(data)
        print(f,hashlib.sha256(data).hexdigest())
if __name__=='__main__':register()

