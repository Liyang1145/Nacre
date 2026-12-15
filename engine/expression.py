"""Opt-in phrasing planner shared by WebAudio preview and offline playback.

All time offsets are seconds in the source, except envelope coordinates, which
are on the performance clock. Sustain entries follow the recorded attack and
connected notes enter part-way through a stable portion of the next sample.
"""
from __future__ import annotations
import math
from functools import lru_cache
import numpy as np
from . import RATE,LIB
import json
from .voices import file_id,recorded,tuned
STEP=240
@lru_cache(1400)
def contour(key):
    y=recorded(key)
    n=len(y)//STEP
    if n<2:return np.array([.10]),.10,0.,len(y)/RATE
    a=np.sqrt(np.mean(y[:n*STEP].reshape(n,-1)**2,axis=1)).astype('f')
    rms=np.convolve(a,[.15,.7,.15],'same')
    ref=max(1.e-6,float(np.percentile(rms[:240],86)))
    at=int(np.argmax(rms>ref*.54))
    end=np.flatnonzero(rms>ref*.17)
    return rms,ref,at*.005,(int(end[-1])*.005 if len(end) else len(y)/RATE)
def join(left,right,clock):
    if left is None or right is None:return False
    a,q,d,_=left;b,p,l,_=right
    gap=clock.seconds(b)-clock.seconds(a+d)
    return 0<abs(p-q)<=12 and -.046<gap<.033 and b>a
def overlap(a,b,c,typ):
    return min(typ,(c.seconds(a[0]+a[2])-c.seconds(a[0]))*.37,(c.seconds(b[0]+b[2])-c.seconds(b[0]))*.4)
def segment(rms,body,at,finish,need,salt):
    # Choose by level stability and headroom, avoiding both entry noise and
    # the last half-second of the recorded natural diminuendo.
    beg=round((at+.095)*200);last=round(min(finish-.13-need,at+1.88)*200)
    if last<=beg:return min(at,max(0.,finish-need-.04))
    n=max(4,min(220,round(need*200)))
    best=1e10;pick=beg
    ideal=beg+(.12+.68*((salt*.61803398875)%1))*(last-beg)
    for j in range(beg,last+1,16):
        chunk=rms[j:j+n]
        if len(chunk)<4:break
        level=float(chunk.mean())
        score=abs(level/body-.88)+.75*float(chunk.std())/body+abs(ideal-j)*.0014
        if score<best:pick=j;best=score
    return pick/200
def points(values):
    # Coalesce control points where a release or a pickup is very short.
    out=[];last=-1
    for t,u in values:
        if t>last+1.e-7:out.append([float(t),float(u)]);last=t
    return out
@lru_cache(1)
def bow_sources():
    f=LIB/'recitals/bow.json'
    return json.loads(f.read_bytes()) if f.exists() else []
def solo_bow(i,p,v,lead,dur,end,prev,slur,carry,lower):
    # Actual frequency traces from unaccompanied long notes, mixed in
    # gradually and only on the dry, non-vibrato solo recordings.
    bows=bow_sources()
    if not bows:return None
    t=np.linspace(0.,end,max(6,math.ceil(end*100)+1))
    u=np.clip(t-lead,0,dur)
    motion=np.zeros(len(t))
    if dur>.235:
        q=bows[(i*5+p)%len(bows)]
        z=q['cents'];rate=.94 if lower else 1.03
        at=(i*37+p*11)%max(1,int(len(z)-rate*100*end))
        vibrato=np.interp(np.minimum(len(z)-1,at+t*100*rate),np.arange(len(z)),z)
        weight=np.sin(np.minimum(1.,u/(.26 if lower else .21))*np.pi/2)**2
        weight*=np.minimum(1.,np.maximum(0.,end-t)/.175)**.65
        weight*=np.minimum(1.,max(0.,(dur-.23)/.27))
        depth=min(13.,max(5.,q['depth']*.87+(v-15)*.109))
        motion+=vibrato*weight*depth
    if slur:
        interval=prev[1]-p
        width=min(.11,.021+.007*abs(interval),dur*.44)
        motion+=np.sign(interval)*min(43,abs(interval)*5.2)*np.clip(1.-(t-.35*lead)/width,0.,1.)**1.62
    if not carry and dur>.45:
        motion-=4*np.clip((t-(lead+dur)*.89)/max(.06,end*.12),0,1)
    if abs(motion).max()<.1:return None
    return np.column_stack((np.round(t,6),np.round(np.clip(motion,-47,47),2))).tolist()
def plan(track,nt,i,clock,patch):
    t,p,d,v=nt;notes=track.notes
    member=0<=i<len(notes) and tuple(nt)==tuple(notes[i])
    prev=notes[i-1] if member and i>0 else None
    nxt=notes[i+1] if member and i+1<len(notes) else None
    on=clock.seconds(t);up=clock.seconds(t+d);dur=up-on
    sustained=patch.style=='sustain'
    # Local score edits need not reshuffle takes in the following phrases.
    # Keep the real index for neighbours and the recital sequence lookup.
    variation=i
    if sustained and member:
        for beat,adjustment in reversed(getattr(track,'variationOffsets',())):
            if t>=beat:
                variation=max(0,i+adjustment)
                break
    slur=sustained and join(prev,nt,clock)
    carry=sustained and join(nt,nxt,clock)
    if carry:dur=clock.seconds(nxt[0])-on
    # Velocity controls loudness for every note. The player's timbre moves
    # towards the phrase average across a slur to avoid register jumps.
    vel=round(v*.64+(prev[3] if slur else v)*.18+(nxt[3] if carry else v)*.18)
    phase=variation if sustained else sum(q==p for _,q,_,_ in notes[max(0,i-23):i])
    if not sustained and member and getattr(track,'roundRobinTakes',None):
        phase=next((take for beat,pitch,take in track.roundRobinTakes
                    if pitch==p and abs(beat-t)<1.e-6),phase)
    if patch.id.startswith('recital-') and member:
        from .recitals import sequence
        r=sequence(patch.id,tuple(notes))[i]
    elif patch.id in ('ly2-zheng','ly2-pipa','ly2-dizi','ly2-harmonic'):
        r=patch.pick(p,vel,phase,dur)
    else:r=patch.choose(p,vel,phase)
    pinned=False
    if member and patch.id in ('ly2-dizi','ly2-zheng','ly2-pipa','ly3-upper'):
        take=next((idx for beat,keynote,idx in track.roundRobinTakes if keynote==p and abs(t-beat)<1.e-6 and idx>=4096),None)
        if take is not None and take-4096<len(patch.regions):
            chosen=patch.regions[take-4096]
            if abs(chosen.root-p)<=1:
                r=chosen;pinned=True
    key=file_id(r.file);shift=0 if r.fixed else p-r.root
    rate=2**((shift+tuned(r,patch.id)/100)/12)
    rms,body,rise,finish=contour(key)
    native=len(rms)*.005
    amp=(v/91)**1.56
    string=patch.family=='弦乐';brass=patch.family=='铜管'
    base=dict(k=key,rate=rate,root=r.root,velocityLayer=r.v0,joined=slur,carry=carry)
    if not sustained:
        # Use the recorded onset. The body of a short arco stroke may
        # start tens of milliseconds after the start of the WAV file.
        quick=patch.style=='short'
        attack=np.flatnonzero(rms[:70]>max(rms[:70])*(.42 if quick else .22))
        delay=min(on,(.088 if quick else .03),float(attack[0])*.005/rate if len(attack) else 0.)
        length={'pluck':.71 if string else 1.6,'bell':1.92,'hit':2.18,'short':.37}[patch.style]
        if patch.id in ('cym-rise','cym-rise4','suspended','cymbal','gong'):length=4.8
        if patch.style=='pluck' and string:
            # Remove the player's after-noise on a quickly dying pluck.
            peak=float(rms[:45].max());last=np.flatnonzero(rms>peak*.056)
            if len(last):
                last_active=int(last[-1])
                gaps=np.flatnonzero(np.diff(last)>15)
                if len(gaps):last_active=int(last[gaps[0]])
                length=min(length,max(.25,last_active*.005/rate+.19))
        end=min(native/rate,delay+dur+length)
        if string and patch.style in ('pluck','short'):end=min(end,length+delay+.09)
        if patch.id=='ly-gong':end=min(native/rate,delay+dur+4.3)
        if patch.id in ('ly2-zheng','ly2-pipa'):
            # Slow the real string decay only by allowing the tail to ring.
            # Repeated plucks stop the same course, never the neighbouring strings.
            zheng=patch.id=='ly2-zheng'
            solo=patch.id=='ly2-pipa' and 86.8<=on<90.42
            end=min(native/rate,delay+dur+(.85 if zheng else .37 if solo else .154))
            if member:
                gap=next((clock.seconds(b)-on for b,q,_,_ in notes[i+1:] if q==p),None)
                if gap is not None:end=min(end,delay+gap+(.058 if zheng else .038))
            rel=min(.27 if zheng else .129,end*.42)
            attack=min(.006 if zheng else .0036,end*.06)
            env=points([(0,0),(attack*.32,.39),(attack,.96),(min(.045,.17*end),1.),(end-rel,.92),(end-.51*rel,.53),(end-.12*rel,.078),(end,0)])
            return dict(**base,start=on-delay,duration=end,env=env,loop=False,offset=0.,amp=amp)
        if patch.id in ('ly-guzheng','ly-pipa'):
            # Plucks have independent resonance. Only a new strike on the
            # same string damps the previous tail.
            zheng=patch.id=='ly-guzheng'
            end=min(native/rate,delay+dur+(.89 if zheng else .235))
            if member:
                gap=next((clock.seconds(b)-on for b,q,_,_ in notes[i+1:] if q==p),None)
                if gap is not None:end=min(end,delay+gap+(.092 if zheng else .041))
            rel=min(.28 if zheng else .085,end*.54)
            env=points([(0,0),(.0016,1.),(end-rel,.99),(end-.56*rel,.65),(end-.17*rel,.15),(end,0)])
            return dict(**base,start=on-delay,duration=end,env=env,loop=False,offset=0.,amp=amp)
        if patch.id=='fcerim-saz':
            # Retain the sharp pick. A repeated stroke damps the preceding
            # course, while an isolated strum keeps its sympathetic tail.
            end=min(native/rate,delay+dur+.235)
            if nxt:
                gap=clock.seconds(nxt[0])-on
                if gap>0:end=min(end,delay+gap+(.027 if nxt[1]==p else .095))
            release=min(.14,.36*end)
            env=points([(0,0),(.001,1.),(end-release,.97),(end-.51*release,.41),(end-.20*release,.115),(end,0)])
            return dict(**base,start=on-delay,duration=end,env=env,loop=False,offset=0.,amp=amp)
        if patch.id=='nylon-stopped':
            # The left hand damps the string before the next attack.
            end=min(native/rate,delay+dur+.095)
            if nxt:end=min(end,delay+clock.seconds(nxt[0])-on+.049)
            release=min(.095,end*.34)
            env=points([(0,0),(.001,1.),(end-release,.92),(end-.45*release,.24),(end,0)])
            return dict(**base,start=on-delay,duration=end,env=env,loop=False,offset=0.,amp=amp)
        if patch.id in ('raikar-sitar','raikar-meend'):
            # Dampen the main string on its next attack, allowing a short
            # sympathetic tail. Long meends retain the whole recorded body.
            end=min(native/rate,delay+dur+.22)
            if nxt:end=min(end,delay+clock.seconds(nxt[0])-on+.074)
        if patch.id=='raikar-meend':
            # Protect structural re-plucks. Consecutive stepwise ornaments
            # can be stopped or hammered on with the left hand.
            light=(prev and 0<abs(prev[1]-p)<=3 and on-clock.seconds(prev[0]+prev[2])<.037
                   and on-clock.seconds(prev[0])<.32 and v<78)
            if light:
                offset=.057+.007*(i%3)
                lead=min(.023,on)
                end=min(native/rate-offset,lead+dur+.108)
                release=min(.085,.41*end)
                env=points([(0,0),(lead,.58),(lead+.017,.97),(end-release,.91),(end-.5*release,.38),(end,0)])
                return dict(**base,start=on-lead,duration=end,env=env,loop=False,offset=offset,amp=amp*1.15)
        if patch.id=='gtown-mandolin':
            # Sample tails already contain the room. Release at a left-hand
            # change and stop a repeating course before its next pick.
            ring=min(.32,max(.12,dur*1.05))
            end=min(end,delay+dur+ring)
            if member:
                again=next((clock.seconds(b)-on for b,n,_,_ in notes[i+1:] if n==p),None)
                if again is not None:end=min(end,delay+again+.017)
            amp*=10**({61:.5,64:1.0,67:-1.0,70:-1.,75:1.7,78:-.6,81:-.8,84:2.1}.get(r.root,0.)/20.)
        if quick:end=min(end,delay+dur+.16)
        if nxt and string and patch.style=='short':
            end=min(end,max(.11,clock.seconds(nxt[0])-on+delay+.029))
        release=min(end*.42,.103 if quick else .18 if string else .38)
        amp*=1.07 if quick else .91 if patch.style=='bell' else 1.0
        env=points([(0,0),(.0008,1.),(end-release,1.),(end-.48*release,.46),(end-.17*release,.08),(end,0)])
        return dict(**base,start=on-delay,duration=end,env=env,loop=False,offset=0.,amp=amp)
    width=.106 if string else .082 if brass else .055
    cross=overlap(prev,nt,clock,width) if slur else 0.
    out=overlap(nt,nxt,clock,width) if carry else 0.
    lead=min(on,cross*.50) if slur else min(on,rise/rate,.245 if string or brass else .16,dur*.78)
    tail=out*.50 if carry else min(.305 if string else .24 if brass else .161,dur*.56)
    end=lead+dur+tail
    if slur:
        offset=segment(rms,body,rise,finish,end*rate,variation+p*.37)
        left=[(0,0),(.255*cross,.37),(.50*cross,.685),(.74*cross,.895),(cross,.968)]
        plateau=cross
    else:
        offset=max(0,rise-lead*rate-.004)
        plateau=lead+min(.085 if string or brass else .047,dur*.28)
        left=[(0,0),(min(.009,.30*plateau),.70 if lead>.021 else .20),(plateau*.68,.927),(plateau,.964)]
    if patch.id=='ly2-harmonic' and nxt and member and 0<clock.seconds(nxt[0])-up<.255:
        tail=min(.29,clock.seconds(nxt[0])-up+.04)
        end=lead+dur+tail
    if patch.id=='ly2-dizi':
        if slur and pinned:
            # Minimise the overlap between adjacent high flute takes.
            cross=min(cross,.031);lead=.50*cross
            end=lead+dur+tail
            left=[(0,0),(.25*cross,.34),(.50*cross,.697),(.78*cross,.936),(cross,.97)]
            plateau=cross
        if not slur:
            lead=min(on,.011,.12*dur)
            end=lead+dur+tail
            plateau=lead+min(.046,dur*.35)
            left=[(0,0),(.2*plateau,.16),(.55*plateau,.63),(plateau,.981)]
        spare=max(.0,finish-end*rate-.032)
        offset=min(spare,.025+(variation%7)*.022) if r.root<96 else min(spare,.14)
        if r.file.suffix.lower()=='.mp3':offset=min(spare,.55+(variation%3)*.17)
    if patch.id=='ly-dizi':
        # The first 100–210 ms of the recorded attacks contain a distinct
        # grace note. Start at a steady partial, then shape tongue / breath.
        offset=(.49 if slur else .32)+((variation*53+p*11)%123)*.008
        if slur:
            offset=min(offset,max(.32,finish-end*rate-.20))
        else:
            lead=min(.008,on,.1*dur)
            end=lead+dur+tail
            plateau=lead+min(.039,dur*.30)
            left=[(0,0),(plateau*.27,.28),(plateau*.69,.82),(plateau,.985)]
    # Connected passages keep a continuous bow. The end of a phrase has
    # a separate relaxation and a quiet conical tail.
    if carry:
        edge=lead+dur-out*.50
        right=[(edge,.965),(edge+.255*out,.896),(edge+.50*out,.685),(edge+.745*out,.37),(end,0)]
    else:
        edge=lead+dur
        right=[(edge,.72 if dur>.36 else .82),(edge+.22*tail,.56),(edge+.49*tail,.277),
               (edge+.74*tail,.079),(end,0)]
    middle=[(plateau+(edge-plateau)*(.61 if carry else .45),1.035)]
    if not carry and edge-plateau>.23:
        middle.append((plateau+(edge-plateau)*.78,.94))
    # Correct only the specific sustain region being used, retaining the
    # internal movement of the original player.
    lo=max(0,round((offset+lead*rate)*200))
    segment_rms=rms[lo:lo+max(3,round(dur*rate*200))]
    ref=float(np.sqrt(np.mean(segment_rms**2))) if len(segment_rms) else body
    amp*=.758*min(2.12,max(.68,(.114/max(.012,ref))**.92))
    env=points(left+middle+right)
    if patch.id in ('recital-violin','recital-cello','recital-viola','mis-Violin-arco','mis-Cello-arco','mis-Viola-arco'):
        bend=solo_bow(variation,p,v,lead,dur,end,prev,slur,carry,'cello' in patch.id.lower())
        if bend:base['bend']=bend
    return dict(**base,start=on-lead,offset=offset,duration=end,amp=amp,env=env,loop=(end*rate+offset>native))
