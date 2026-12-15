"""Additional recorded spaces for Nacre. Same FIR in the VST-free path and the preview.
Input channels keep separate early and diffuse responses to preserve seating.
"""
from functools import lru_cache
from . import RATE,LIB
from scipy import fft,signal,ndimage
import numpy as np
import soundfile as sf
import soxr
ROOMS={'Lyons':'Jack Lyons Concert Hall','Spokane':"Spokane Woman’s Club"}
DIR=LIB/'openair'
def source(k):
    name='spokane_womans_club_ir.wav'if k==0 else f'rir_jack_lyons_lp{k}_96k.wav'
    y,s=sf.read(DIR/name,dtype='float32',always_2d=True)
    return soxr.resample(y,s,RATE,quality='VHQ')
def diffuse(q):
    v=abs(q).max(1)
    start=int(np.argmax(v>v.max()*.21))
    y=q[start:]
    # Exclude direct sound. The source samples already contain it.
    i=int(.005*RATE)
    y=y[i:].copy();m=min(len(y),round(.013*RATE))
    y[:m]*=np.sin(np.linspace(0,np.pi/2,m))[:,None]**2
    return y
def stable_gain(ir):
    # Pool the response on logarithmic bands. Avoid the thin low and
    # midrange resonances typical of raw convolution with four walls.
    length=fft.next_fast_len(2*len(ir))
    h=fft.rfft(ir,length,axis=0)
    f=fft.rfftfreq(length,1/RATE)
    edges=54*2**(np.arange(-1,28)/3)
    freq=(edges[:-1]*edges[1:])**.5
    power=np.abs(h)**2
    avg=np.array([np.mean(power[(f>=lo)&(f<hi)]) for lo,hi in zip(edges,edges[1:])])
    level=10*np.log10(np.maximum(1e-12,avg))
    smooth=ndimage.gaussian_filter1d(level,1.2)
    tilt=np.clip(.68*(np.median(smooth[5:17])-smooth),-9.,3.6)
    h*=10**(np.interp(f,freq,tilt)/20.)[:,None]
    y=fft.irfft(h,length,axis=0)[:len(ir)].astype('f')
    y=signal.sosfilt(signal.butter(2,[92,10800],btype='bandpass',fs=RATE,output='sos'),y,axis=0)
    for x in y.T:
        ps=abs(fft.rfft(x,length))**2
        x*=.805/np.sqrt(np.mean(ps[(f>210)&(f<3800)]))
    return y
@lru_cache(5)
def response(algorithm,rt,pre):
    if algorithm=='Lyons':
        # A coincident virtual stereo pair decoded from first-order B format
        # plus two distant seat responses. All microphone channels are from
        # the same room and a single central orchestral excitation position.
        a,b,c=(diffuse(source(n)) for n in [1,3,4])
        n=min(len(a),len(b),len(c))
        w,x,y,z=a[:n].T
        left=.73*w+.35*x+.52*y
        right=.73*w+.35*x-.52*y
        ir=np.column_stack([left,right])
        other=np.column_stack([c[:n,0],b[:n,0]])
        ir/=np.linalg.norm(ir,axis=0)
        other/=np.linalg.norm(other,axis=0)
        ir=.69*ir+.77*other
        base=1.94
    elif algorithm=='Spokane':
        ir=diffuse(source(0))
        # Preserve the direct field in the pan positions. Widen the later
        # X/Y reflections slightly above the bass range, keeping mono sum.
        side=(ir[:,0]-ir[:,1])*.5
        side=signal.sosfilt(signal.butter(2,235,fs=RATE,btype='highpass',output='sos'),side)
        side*=.54*np.minimum(1.,np.arange(len(side))/(RATE*.055))
        ir[:,0]+=side
        ir[:,1]-=side
        base=2.32
    else:raise ValueError(algorithm)
    size=min(len(ir),int(RATE*(rt*1.33+.18)))
    ir=ir[:size]
    t=np.arange(size)/RATE
    ir*=np.exp(np.minimum(.85,-6.9078*t*(1/rt-1/base)))[:,None]
    ir=stable_gain(ir)
    m=min(len(ir)//2,int(.16*RATE))
    ir[-m:]*=np.cos(np.linspace(0,np.pi/2,m))[:,None]**2
    ir=np.pad(ir,((int(round(pre*.001*RATE)),0),(0,0))).astype('f')
    ir.setflags(write=False)
    return ir
@lru_cache(5)
def preview_response(algorithm,rt,pre):
    """Independent stereo reflections with a damped RT60 tail."""
    from zlib import crc32
    rng=np.random.default_rng(crc32(algorithm.encode()))
    t=np.arange(round(RATE*rt*1.15))/RATE
    noise=rng.standard_normal((len(t),2))
    bands=signal.butter(2,[150,6600],fs=RATE,btype='bandpass',output='sos')
    ir=signal.sosfilt(bands,noise,axis=0)
    ir*=((1-np.exp(-t/.012))*np.exp(-6.908*t/rt))[:,None]
    ir*=.32/np.linalg.norm(ir,axis=0)
    for ch in range(2):
        for ms,amp in [(7,.21),(16,-.15),(29,.10)]:
            ir[round(RATE*.001*(ms+rng.uniform(-2,2))),ch]+=amp
    ir=np.pad(ir,((round(pre*.001*RATE),0),(0,0))).astype('f')
    ir.setflags(write=False)
    return ir

class MeasuredRoom:
    def __init__(self,rt,delay,algorithm,preview=False):
        self.preview=preview
        self.ir=(preview_response if preview else response)(algorithm,rt,delay)
        self.tail=np.zeros((len(self.ir)-1,2),'f')
        self.H={}
    def __call__(self,x,sr,buffer_size=1024,reset=True):
        if sr!=RATE:raise ValueError('实测空间使用 48 kHz 渲染')
        if reset:self.tail.fill(0)
        n=x.shape[-1];total=n+len(self.tail)
        fftlen=fft.next_fast_len(total)
        if fftlen not in self.H:self.H[fftlen]=fft.rfft(self.ir,fftlen,axis=0)
        y=fft.irfft(fft.rfft(np.ascontiguousarray(x.T),fftlen,axis=0)*self.H[fftlen],fftlen,axis=0)[:total]
        y[:len(self.tail)]+=self.tail
        self.tail[:]=y[n:]
        return y[:n].T

