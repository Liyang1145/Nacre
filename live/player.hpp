#pragma once
#include "location.h"
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cwchar>
#include <string>
#include <limits>

extern "C" IMAGE_DOS_HEADER __ImageBase;
namespace nacre {
using std::clamp;
constexpr int Slots=144,Poly=64;
constexpr uint32_t format=0x314c434e;
enum Param {Preset, Gain, Attack, Release, Expression, Wheel, Damper, Bypass, Count};
constexpr double defaults[Count]={22./(Slots-1),.625,.116,.28,1.,.5,0.,0.};
constexpr double minVal[Count]={1,-36,1,12,0,-12,0,0};
constexpr double maxVal[Count]={Slots,12,160,720,100,12,1,1};
inline double safe(double v,double fallback=0){return std::isfinite(v)?clamp(v,0.,1.):fallback;}
inline double display(int k,double v){
    if(k==Attack || k==Release)v*=v;
    double val=minVal[k]+v*(maxVal[k]-minVal[k]);
    return k==Preset?std::round(val):val;
}
inline double normalized(int k,double physical){
    double x=safe((physical-minVal[k])/(maxVal[k]-minVal[k]));
    return (k==Attack||k==Release)?std::sqrt(x):x;
}
struct Head {char sig[8];uint32_t version,rate,parts,regions;uint64_t length;};
struct Part {uint32_t offset,count,style,slot;wchar_t title[48];char id[48];};
struct Region {
    uint64_t data;uint32_t frames;int32_t root,lo,hi,v0,v1,fixed;float cents;uint32_t loopStart,loopEnd;
};
static_assert(sizeof(Head)==32 && sizeof(Part)==160 && sizeof(Region)==48);
struct Bank {
    HANDLE map=nullptr;
    const uint8_t* mem=nullptr;
    const Part* parts=nullptr;
    const Region* regions=nullptr;
    bool valid=false;
    bool open(const std::wstring& path){
        HANDLE h=CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(h==INVALID_HANDLE_VALUE)return false;
        LARGE_INTEGER size{};
        if(!GetFileSizeEx(h,&size)||size.QuadPart<32||size.QuadPart>4000000000LL){CloseHandle(h);return false;}
        map=CreateFileMappingW(h,nullptr,PAGE_READONLY,0,0,nullptr);CloseHandle(h);
        if(!map)return false;
        mem=static_cast<const uint8_t*>(MapViewOfFile(map,FILE_MAP_READ,0,0,0));
        if(!mem)return false;
        const auto& hdr=*reinterpret_cast<const Head*>(mem);
        if(memcmp(hdr.sig,"NACREL01",8)||hdr.rate!=48000||hdr.version!=1||hdr.parts!=Slots||
           hdr.length!=uint64_t(size.QuadPart)||hdr.regions>100000)return false;
        size_t base=sizeof(Head)+Slots*sizeof(Part)+hdr.regions*sizeof(Region);
        if(base>hdr.length)return false;
        parts=reinterpret_cast<const Part*>(mem+sizeof(Head));
        regions=reinterpret_cast<const Region*>(parts+Slots);
        for(int j=0;j<Slots;j++){
            const Part& p=parts[j];
            if(!p.count||uint64_t(p.offset)+p.count>hdr.regions||p.title[47]||p.slot!=unsigned(j+1)||p.id[47])return false;
        }
        for(uint32_t j=0;j<hdr.regions;j++){
            const Region& q=regions[j];
            if(q.frames<16||q.data<base||q.data>hdr.length||uint64_t(q.frames)*4>hdr.length-q.data||
               !std::isfinite(q.cents)||std::abs(q.cents)>7200||q.root<0||q.root>127||
               q.lo<0||q.lo>127||q.hi<0||q.hi>127||q.v0<0||q.v0>127||q.v1<0||q.v1>127||
               q.loopEnd>q.frames-3||(q.loopEnd && (q.loopStart<2||q.loopStart>=q.loopEnd-20)))return false;
        }
        return true;
    }
    void close(){if(mem)UnmapViewOfFile(mem);if(map)CloseHandle(map);mem=nullptr;map=nullptr;parts=nullptr;regions=nullptr;}
    Bank(){
        wchar_t file[32768]{};
        DWORD length=GetModuleFileNameW(reinterpret_cast<HMODULE>(&__ImageBase),file,32768);
        if(length && length<32768){
            std::wstring here(file,length);
            here.resize(here.find_last_of(L"\\/")+1);
            valid=open(here+NACRE_BANK_FILE);
        }
        if(!valid)close();
    }
    ~Bank(){close();}
    int choose(int patch,int key,int velocity,unsigned rr)const noexcept{
        const auto &p=parts[patch];
        int best=INT_MAX,which=-1;unsigned cnt=0;
        for(unsigned f=0;f<p.count;f++){
            int j=p.offset+f;auto& r=regions[j];
            int kd=std::max({0,r.lo-key,key-r.hi}),vd=std::max({0,r.v0-velocity,velocity-r.v1});
            int score=(kd*256+vd)*256+std::abs(r.root-key);
            if(score<best){best=score;cnt=1;which=j;}
            else if(score==best)cnt++;
        }
        if(cnt>1){
            unsigned index=rr%cnt;
            for(unsigned f=0;f<p.count;f++){
                int j=p.offset+f;auto& r=regions[j];
                int kd=std::max({0,r.lo-key,key-r.hi}),vd=std::max({0,r.v0-velocity,velocity-r.v1});
                if((kd*256+vd)*256+std::abs(r.root-key)==best && index--==0)return j;
            }
        }
        return which;
    }
};
inline Bank& library(){static Bank b;return b;}
struct Voice {
    const int16_t* source=nullptr;
    uint32_t frames=0,begin=0,end=0,fade=0;
    uint64_t order=0;
    int id=-1,note=0,channel=0,style=0,zone=0;
    bool sustained=false,release=false;
    double head=0,step=1;
    float envelope=0,attack=0,drop=1,amplitude=0;
    inline float cubic(int i,float t,int c)const noexcept{
        auto p=source+2*i+c;
        float a=p[-2],b=p[0],d=p[2],e=p[4];
        return (b+.5f*t*(d-a+t*(2*a-5*b+4*d-e+t*(3*(b-d)+e-a))))*(1.f/32768.f);
    }
    inline void read(double pos,float& l,float& r)const noexcept{
        int j=int(pos);float frac=float(pos-j);l=cubic(j,frac,0);r=cubic(j,frac,1);
    }
    inline void frame(double wheel,float& l,float& r)noexcept{
        if(!source)return;
        if(end && head>=end){
            double span=end-begin-fade;
            head=begin+fade+std::fmod(head-end,span);
        }
        if(head>=frames-3){source=nullptr;return;}
        float a,b;read(head,a,b);
        if(end && head>=end-fade){
            float q=float((head-end+fade)/fade);q=q*q*(3-2*q);
            float c,d;read(begin+head-end+fade,c,d);
            // Slight energy compensation while unrelated waveforms crossfade.
            float make=1.f+.95f*q*(1.f-q);
            a=(a+(c-a)*q)*make;b=(b+(d-b)*q)*make;
        }
        if(release)envelope*=drop;
        else envelope=std::min(1.f,envelope+attack);
        if(release && envelope<.00008f){source=nullptr;return;}
        l+=a*envelope*amplitude;r+=b*envelope*amplitude;
        head+=step*wheel;
    }
};
struct Player {
    const Bank& bank;
    std::array<std::atomic<double>,Count> params{};
    double fs=48000;
    uint64_t age=0;
    unsigned repeat[128]{};
    Voice voices[Poly]{};
    std::atomic<float> meter{0};
    std::atomic<int> sounding{0},lastKey{-1},lastZone{-1},lastVel{0};
    double wheel=1,level=.50,aimWheel=1,aimLevel=.50;
    int lastPreset=-1;
    Player():bank(library()){for(int j=0;j<Count;j++)params[j].store(defaults[j]);}
    int slot()const{return int(display(Preset,params[Preset].load()))-1;}
    void reset(){
        for(auto&v:voices)v.source=nullptr;
        std::fill(std::begin(repeat),std::end(repeat),0u);
        age=0;lastPreset=-1;lastKey=-1;sounding=0;lastZone=-1;meter=0;
        aimLevel=level=std::pow(10.,display(Gain,params[Gain])/20.)*params[Expression].load();
        aimWheel=wheel=std::exp2(display(Wheel,params[Wheel])/12.);
    }
    void update(){
        int patch=slot();
        if(patch!=lastPreset){
            for(auto& v:voices)if(v.source){v.release=true;v.drop=float(std::exp(-7./(.023*fs)));}
            lastPreset=patch;
        }
        if(params[Damper]<.5)
            for(auto&v:voices)if(v.sustained){v.release=true;v.sustained=false;}
        aimLevel=params[Bypass]>.5?0.:std::pow(10.,display(Gain,params[Gain])/20.)*params[Expression].load();
        aimWheel=std::exp2(display(Wheel,params[Wheel])/12.);
    }
    void start(int ch,int key,float vel,int id,float tune){
        if(!bank.valid||key<0||key>=128||!(vel>0)||!std::isfinite(vel))return;
        int slotIndex=slot(),velocity=clamp(int(std::round(127*safe(vel))),1,127);
        int idx=bank.choose(slotIndex,key,velocity,repeat[key]++);
        if(idx<0)return;
        auto& reg=bank.regions[idx];
        int style=bank.parts[slotIndex].style;
        Voice* vp=&voices[0];
        for(auto&v:voices){
            if(!v.source){vp=&v;break;}
            if((v.release&&!vp->release) || (v.release==vp->release && v.order<vp->order))vp=&v;
        }
        auto& v=*vp;v=Voice{};v.order=++age;
        v.id=id;v.note=key;v.channel=ch;v.style=style;v.zone=idx;
        v.source=reinterpret_cast<const int16_t*>(bank.mem+reg.data);v.frames=reg.frames;
        v.head=1.;v.begin=reg.loopStart;v.end=reg.loopEnd;
        v.fade=std::min(4400u,(v.end-v.begin)/4);
        double semis=(reg.fixed?0:key-reg.root)+(reg.cents+(std::isfinite(tune)?clamp(tune,-1200.f,1200.f):0.f))*.01;
        v.step=(48000./fs)*std::exp2(semis/12.);
        double att=style==1?display(Attack,params[Attack]):.2;
        double rel=display(Release,params[Release]);
        if(style==2)rel=std::max(185.,rel*1.75);
        if(style==5)rel=std::max(136.,rel);
        v.attack=float(1./std::max(1.,att*.001*fs));
        v.drop=float(std::exp(-6.9/(rel*.001*fs)));
        v.amplitude=float(std::pow(velocity/100.,1.45))*(style==1?.87f:.8f);
        lastZone=idx;lastKey=key;lastVel=velocity;
    }
    void stop(int ch,int key,int id){
        Voice* match=nullptr;
        for(auto&v:voices){
            if(!v.source||v.channel!=ch||v.release||v.sustained)continue;
            if(id>=0 && v.id>=0 ? id!=v.id : key!=v.note)continue;
            if(!match||v.order<match->order)match=&v;
        }
        if(!match||match->style==3||match->style==4)return;
        if(params[Damper]>=.5)match->sustained=true;
        else match->release=true;
    }
    static float limit(float x){float y=std::abs(x);return y<.86f?x:std::copysign(.86f+.138f*(1.f-1.f/(1.f+(y-.86f)/.138f)),x);}
    template<class T> void mix(T* l,T* r,int a,int b){
        if(a>=b)return;
        float peak=0;int count=0;
        Voice* active[Poly];for(auto&v:voices)if(v.source)active[count++]=&v;
        const double f=std::min(1.,1200./fs);
        for(int i=a;i<b;i++){
            float x=0,y=0;level+=(aimLevel-level)*f;wheel+=(aimWheel-wheel)*f;
            for(int j=0;j<count;j++)active[j]->frame(wheel,x,y);
            x=limit(float(x*level));y=limit(float(y*level));
            l[i]=x;r[i]=y;peak=std::max({peak,std::abs(x),std::abs(y)});
        }
        meter=std::max(meter.load()*.958f,peak);sounding=count;
    }
};
}

