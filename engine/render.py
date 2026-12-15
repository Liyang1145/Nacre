"""Block-based stereo mixer and 48 kHz bounce. Buses live on disk, not in the Python heap."""
from . import CACHE, RATE, EXPORTS
from .voices import voice, synth, db, clear_audio
from .project import Project, Track, save_atomic, slug,uid
from .plugins import open_vst, hall, LOCK, render_midi
from .midi import export_midi
from .bank import lookup
from pathlib import Path
from contextlib import contextmanager
from tempfile import TemporaryDirectory
import time, math, shutil, json, os, hashlib
import numpy as np
import soundfile as sf
import soxr, lameenc
import pedalboard as pb
from scipy.signal import sosfilt,lfilter
from scipy.ndimage import maximum_filter1d

BLOCK=48000*4
@contextmanager
def scratch(path,n):
    buf=np.memmap(path,dtype='float32',mode='w+',shape=(n,2))
    try:yield buf
    finally:
        buf.flush()
        buf._mmap.close()
        path.unlink(missing_ok=True)

def chunks(n,size=BLOCK):
    for a in range(0,n,size):yield a,min(a+size,n)

def automation(track,key,clock,start,stop):
    points=track.auto.get(key)
    if not points:return getattr(track,key)
    return np.interp(np.arange(start,stop),[clock.seconds(b)*RATE for b,v in points],[v for b,v in points]).astype('f')[:,None]

def play_notes(track,clock,x,progress=lambda p:None):
    if track.instrument.startswith('vst:'):
        events=[(clock.seconds(b),p,clock.seconds(b+d)-clock.seconds(b),v) for b,p,d,v in track.notes]
        if not events:return
        with LOCK:
            plug=open_vst(track.instrument[4:],track.controls)
            if not plug.is_instrument:raise ValueError(track.instrument+' 不是乐器')
            if len(x)>RATE*480:raise ValueError('单次 VSTi 音轨渲染上限为 8 分钟')
            wave=render_midi(plug,events,len(x)/RATE)
            x[:min(len(wave),len(x))]=wave[:len(x)]
    else:
        for i,n in enumerate(track.notes):
            if i%32==0:progress(i/max(1,len(track.notes)))
            spec=voice(track,n,i,clock)
            start=round(spec['start']*RATE)
            if start>=len(x):break
            y=synth(spec)
            count=min(len(y),len(x)-start)
            x[start:start+count]+=y[:count]
    progress(1)

def effects(inserts):
    chain=[]
    for item in inserts:
        if item.bypass:continue
        plugin=open_vst(item.name,item.controls)
        if plugin.is_instrument:raise ValueError(item.name+' 不是效果器')
        chain.append(plugin)
    return chain

def process_track(tr,clock,x,bpm,inserts_only=False):
    chain=[]
    if not inserts_only:
        if tr.low:chain.append(pb.LowShelfFilter(180,tr.low,.707))
        if tr.mid:chain.append(pb.PeakFilter(1150,tr.mid,.85))
        if tr.high:chain.append(pb.HighShelfFilter(6300,tr.high,.707))
        if tr.comp:chain.append(pb.Compressor(-20,1+4*tr.comp,24,158))
        if tr.delay:chain.append(pb.Delay(45/bpm,.29,tr.delay*.54))
    chain+=effects(tr.inserts)
    if chain:
        board=pb.Pedalboard(chain)
        for a,b in chunks(len(x)):
            x[a:b]=board(x[a:b].T,RATE,buffer_size=1024,reset=a==0).T
    if inserts_only:return
    if tr.cutoff<19998 or tr.auto.get('cutoff'):
        lp=pb.LowpassFilter(tr.cutoff)
        pts=tr.auto.get('cutoff')
        if pts:xx,yy=zip(*[(clock.seconds(t)*RATE,v) for t,v in pts])
        for a,b in chunks(len(x),1024 if pts else BLOCK):
            if pts:lp.cutoff_frequency_hz=float(np.interp(a,xx,yy))
            x[a:b]=lp(x[a:b].T,RATE,reset=a==0).T
    for a,b in chunks(len(x)):
        y=x[a:b]
        gain=automation(tr,'gain',clock,a,b)
        pan=automation(tr,'pan',clock,a,b)
        y*=db(gain)
        # Equal-power stereo pan using the Web Audio stereo panner matrix.
        if isinstance(pan,np.ndarray) or pan!=0:
            p=pan[:,0] if isinstance(pan,np.ndarray) else pan
            left,right=y[:,0].copy(),y[:,1].copy()
            y[:,0]=left*np.cos(np.maximum(p,0)*np.pi/2)+right*np.sin(np.maximum(-p,0)*np.pi/2)
            y[:,1]=right*np.cos(np.maximum(-p,0)*np.pi/2)+left*np.sin(np.maximum(p,0)*np.pi/2)
        if not np.isfinite(y).all():raise ValueError(tr.name+' 轨输出异常')

def stats(x):
    peak=0.;e=0.;count=0
    for a,b in chunks(len(x)):
        y=x[a:b]
        peak=max(peak,float(abs(y).max(initial=0)))
        e+=float(np.sum(y*y,dtype='d'))
        count+=len(y)*2
    return dict(peak=round(20*math.log10(max(1e-9,peak)),3),rms=round(10*math.log10(max(1e-18,e/max(count,1))),3))

def loudness(x,truepeak=True):
    # ITU-R BS.1770 K-weighting, 400 ms windows at 75% overlap and dual gating.
    sos=np.array([[1.53512485958697,-2.69169618940638,1.19839281085285,1,-1.69065929318241,.73248077421585],
                  [1,-2,1,1,-1.99004745483398,.99007225036621]],float)
    zi=np.zeros((2,2,2))
    power=[];top=0.
    for a,b in chunks(len(x)):
        k,zi=sosfilt(sos,x[a:b],axis=0,zi=zi)
        n=len(k)//4800
        if n:power.extend(np.mean(np.sum(k[:n*4800].reshape(n,4800,2)**2,axis=2),axis=1))
        if truepeak:
            # Context on both sides keeps the oversampling filter continuous.
            start=max(0,a-128)
            over=soxr.resample(x[start:b+128],RATE,RATE*4,quality='HQ')
            top=max(top,float(abs(over[4*(a-start):4*(b-start)]).max(initial=0)))
    powers=np.convolve(power if len(power)>=4 else [1e-14]*4,np.ones(4)/4,'valid')
    mask=powers>10**((-70+.691)/10)
    absolute=powers[mask]
    if not len(absolute):return dict(lufs=-100.,truePeak=-180.,range=0.)
    filtered=absolute[absolute>=absolute.mean()*.1]
    value=-.691+10*math.log10(float(filtered.mean()))
    blocks=np.asarray(power)
    spread=0.
    if len(blocks)>30:
        short=-.691+10*np.log10(np.maximum(1e-14,np.convolve(blocks,np.ones(30)/30,'valid')[::10]))
        short=short[short>value-20]
        if len(short)>1:spread=float(np.diff(np.percentile(short,[10,95]))[0])
    return dict(lufs=round(value,3),truePeak=round(20*math.log10(max(top,1e-9)),3),range=round(spread,3))

def master_curve(bus,score,factor):
    # Linked stereo look-ahead limiter. 6 ms cosine-like transition and slow recovery.
    cap=db(-1.32)
    z=[0.]
    worst=0.
    history=None
    for a,b in chunks(len(bus)):
        start=max(0,a-720)
        # The previous block has already been gain-scaled. Preserve its
        # untouched peak envelope for the look-behind of the next block.
        peak=np.max(np.abs(bus[a:min(len(bus),b+720)]),axis=1)*factor
        if history is not None:peak=np.concatenate((history,peak))
        history=peak[max(0,b-start-720):b-start].copy()
        peak=maximum_filter1d(peak,721,mode='nearest')
        need=np.maximum(0,1-cap/np.maximum(cap,peak))
        # Smooth only within the neighborhood guaranteed by the peak hold.
        smoothed=np.convolve(need,np.hanning(449)/224,'same')[a-start:b-start]
        overs,z=lfilter([.00031],[1,-.99969],smoothed,zi=z)
        red=np.maximum(overs,smoothed)
        worst=max(worst,float(red.max(initial=0)))
        bus[a:b]*=((1-red)*factor).astype('f')[:,None]
    return round(-20*math.log10(max(.0001,1-worst)),2)

def mp3_write(path,bus):
    enc=lameenc.Encoder()
    enc.set_bit_rate(320);enc.set_in_sample_rate(RATE);enc.set_channels(2);enc.set_quality(0)
    with path.open('wb') as f:
        for a,b in chunks(len(bus)):
            pcm=np.rint(np.clip(bus[a:b],-1,1)*32767).astype('<i2')
            f.write(enc.encode(pcm.tobytes()))
        f.write(enc.flush())

def write_wave(path,bus,subtype='PCM_24'):
    with sf.SoundFile(path,mode='w',samplerate=RATE,channels=2,subtype=subtype,format='WAV') as f:
        rng=np.random.default_rng(6037)
        for a,b in chunks(len(bus)):
            x=bus[a:b]
            if subtype=='PCM_24':
                # TPDF before rounding to 24-bit values. Prevent a negative LSB bias.
                d=(rng.random(x.shape,dtype='f')-rng.random(x.shape,dtype='f'))
                x=np.rint(x*8388608+d)/8388608
            f.write(x)

def write_stem(folder,name,mix,mode):
    # Compact intermediate tracks for project exchange. Retain the original
    # rendered common time origin, including silence between phrases.
    if mode!='flac':
        return write_wave(folder/(name+'.wav'),mix,'FLOAT')
    with sf.SoundFile(folder/(name+'.flac'),mode='w',samplerate=RATE,channels=2,
                      format='FLAC',subtype='PCM_24') as f:
        for a,b in chunks(len(mix)):
            if np.max(np.abs(mix[a:b]))>=4:raise ValueError('分轨电平过高，请降低轨道增益')
            f.write(mix[a:b]*.25)

def write_stage(stage,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise FileExistsError(str(path))
    stage.replace(path)

def bounce(score:Project,path:Path,stems=False,mp3=True,progress=lambda p,msg:None):
    if not any(t.notes for t in score.audible()):raise ValueError('请先添加音符或取消静音')
    clock=score.clock()
    duration=clock.seconds(score.end)+max(3.5,score.master.decay*1.55+1.1)
    n=round(duration*RATE)
    tracks=[t for t in score.audible() if t.notes]
    if duration>3600:raise ValueError('单次渲染支持 60 分钟以内，请分段导出')
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise FileExistsError(str(path))
    # Stage the final directory on the destination volume for an atomic rename.
    scratch_need=n*8*3
    output_need=n*8*(2+(len(tracks)+1 if stems else 0))
    if os.stat(CACHE).st_dev==os.stat(path.parent).st_dev:scratch_need+=output_need
    if shutil.disk_usage(CACHE).free<scratch_need+128*1024*1024 or shutil.disk_usage(path.parent).free<output_need+128*1024*1024:
        raise ValueError('可用磁盘空间不足')
    t0=time.time()
    info=dict(title=score.title,seconds=round(duration,4),sampleRate=RATE,frames=n,bits=24,notes=0,
              tracks=[],instruments={},projectSHA256=hashlib.sha256(score.model_dump_json().encode()).hexdigest())
    base=slug(score.title)
    progress(.01,'准备乐谱')
    with TemporaryDirectory(dir=CACHE,prefix='bounce-') as td, TemporaryDirectory(dir=path.parent,prefix='.stage-') as output:
        tmp=Path(td)
        stage=Path(output)/'export'
        stage.mkdir()
        if stems:(stage/'Stems').mkdir()
        with scratch(tmp/'mix',n) as bus,scratch(tmp/'send',n) as sends:
            for j,tr in enumerate(tracks):
                def report(v):progress(.015+.70*(j+v*.8)/len(tracks),f'{j+1}/{len(tracks)}  {tr.name}')
                report(0)
                with scratch(tmp/'trk',n) as x:
                    play_notes(tr,clock,x,report)
                    process_track(tr,clock,x,score.bpm)
                    for a,b in chunks(n):
                        bus[a:b]+=x[a:b]
                        sends[a:b]+=x[a:b]*automation(tr,'send',clock,a,b)
                    if stems:write_stem(stage/'Stems',f'{j+1:02} {slug(tr.name)}',x,stems)
                    info['tracks'].append(dict(id=tr.id,name=tr.name,instrument=tr.instrument,notes=len(tr.notes),**stats(x)))
                    info['notes']+=len(tr.notes)
                    k=tr.instrument
                    lib=k.split(':')[0] if ':' in k else lookup(k).library
                    info['instruments'][lib]=info['instruments'].get(lib,0)+len(tr.notes)
            clear_audio()
            m=score.master
            verbname=('OpenAIR '+m.hall) if m.hall in ('Lyons','Spokane')else 'ArSonVerb'
            verb=hall(m.decay,m.pre,m.hall)
            if getattr(verb,'preview',False):verbname='Nacre 合成预览 '+m.hall
            progress(.72,verbname+' · 立体声空间')
            info['space']=verbname
            for a,b in chunks(n):
                sends[a:b]=verb(sends[a:b].T,RATE,buffer_size=1024,reset=a==0).T*m.reverb*2.45
                bus[a:b]+=sends[a:b]
            info['return']=stats(sends)
            if stems:write_stem(stage/'Stems','00 '+verbname,sends,stems)
            info['premaster']=stats(bus)
            if m.inserts:
                chain=pb.Pedalboard(effects(m.inserts))
                for a,b in chunks(n):bus[a:b]=chain(bus[a:b].T,RATE,reset=a==0).T
            progress(.78,'测量响度与动态')
            loud=loudness(bus,False)['lufs']
            if loud<=-99:raise ValueError('总线静音，请检查音域和自动化')
            gain=min(24,m.target-loud)+m.gain
            info['masterTrimDb']=round(gain,4)
            info['limitingDb']=master_curve(bus,score,db(gain))
            # Final fade protects long releases and external VST tails.
            bus[-int(.45*RATE):]*=np.linspace(1,0,int(.45*RATE),dtype='f')[:,None]
            metrics=loudness(bus)
            if metrics['truePeak']>-1.07:
                adjust=-1.1-metrics['truePeak']
                for a,b in chunks(n):bus[a:b]*=db(adjust)
                info['safetyTrimDb']=round(adjust,4)
                metrics=loudness(bus)
            info['master']=dict(**metrics,**stats(bus))
            if not np.isfinite(list(info['master'].values())).all():raise ValueError('无效的总线信号')
            progress(.88,'写入 48 kHz · 24 bit')
            write_wave(stage/(base+'.wav'),bus)
            if mp3:
                progress(.92,'编码 MP3 · 320 kbps')
                mp3_write(stage/(base+'.mp3'),bus)
        progress(.99,'保存 MIDI、工程与测量数据')
        (stage/(base+'.mid')).write_bytes(export_midi(score))
        save_atomic(stage/(base+'.nacre'),score)
        info['renderSeconds']=round(time.time()-t0,2)
        save_atomic(stage/'mix.json',info)
        write_stage(stage,path)
    progress(1.,'完成')
    return info

