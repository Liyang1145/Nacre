// Nacre Live. VST3 combined component for Windows x64, no external runtime.
#include "location.h"
#include "player.hpp"
#include "pluginterfaces/base/ipluginbase.h"
#include "pluginterfaces/base/ibstream.h"
#include "pluginterfaces/vst/ivstcomponent.h"
#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "pluginterfaces/vst/ivsteditcontroller.h"
#include "pluginterfaces/vst/ivstparameterchanges.h"
#include "pluginterfaces/vst/ivstevents.h"
#include "pluginterfaces/vst/ivstmidicontrollers.h"
#include "pluginterfaces/gui/iplugview.h"

namespace nacre {
using namespace Steinberg;
using namespace Steinberg::Vst;
static const TUID componentId=INLINE_UID(0x6E414352,0x4C563031,0xAF91BA4E,0x074C23AE);
static bool same(const char* x,const char* y){return x&&y&&std::memcmp(x,y,16)==0;}
static void str16(Steinberg::char16* buf,const wchar_t* text,int cap=128){
    int j=0;while(text[j]&&j<cap-1){buf[j]=Steinberg::char16(text[j]);j++;}buf[j]=0;
}
constexpr const wchar_t* paramNames[Count]={L"Part",L"Level",L"Attack",L"Release",L"Expression",L"Pitch Bend",L"Sustain",L"Bypass"};
constexpr const wchar_t* units[Count]={L"",L"dB",L"ms",L"ms",L"%",L"st",L"",L""};
constexpr int steps[Count]={Slots-1,0,0,0,0,0,1,1};
struct Saved{uint32_t signature,version;double values[Count];};
struct Live final : IComponent, IAudioProcessor, IEditController, IMidiMapping {
    std::atomic<uint32> refs{1};Player engine;
    IComponentHandler* handler=nullptr;
    std::atomic<int> preview{-1};
    int audition=-1;
    Live()=default;
    ~Live(){if(handler)handler->release();}
    tresult PLUGIN_API queryInterface(const TUID id,void** out)override{
        if(!out)return kInvalidArgument;
        *out=nullptr;
        if(same(id,FUnknown_iid)||same(id,IPluginBase_iid)||same(id,IComponent_iid))*out=static_cast<IComponent*>(this);
        else if(same(id,IAudioProcessor_iid))*out=static_cast<IAudioProcessor*>(this);
        else if(same(id,IEditController_iid))*out=static_cast<IEditController*>(this);
        else if(same(id,IMidiMapping_iid))*out=static_cast<IMidiMapping*>(this);
        if(!*out)return kNoInterface;addRef();return kResultOk;
    }
    uint32 PLUGIN_API addRef()override{return ++refs;}
    uint32 PLUGIN_API release()override{const auto n=--refs;if(!n)delete this;return n;}
    tresult PLUGIN_API initialize(FUnknown*)override{return kResultOk;}
    tresult PLUGIN_API terminate()override{setComponentHandler(nullptr);return kResultOk;}
    tresult PLUGIN_API getControllerClassId(TUID)override{return kResultFalse;}
    tresult PLUGIN_API setIoMode(IoMode)override{return kResultOk;}
    int32 PLUGIN_API getBusCount(MediaType type,BusDirection dir)override{return (type==kAudio&&dir==kOutput)||(type==kEvent&&dir==kInput);}
    tresult PLUGIN_API getBusInfo(MediaType type,BusDirection dir,int32 index,BusInfo& bus)override{
        if(index!=0||!getBusCount(type,dir))return kInvalidArgument;
        bus={};bus.mediaType=type;bus.direction=dir;bus.channelCount=type==kAudio?2:16;
        bus.busType=kMain;bus.flags=BusInfo::kDefaultActive;str16(bus.name,type==kAudio?L"Orchestra":L"MIDI");
        return kResultOk;
    }
    tresult PLUGIN_API getRoutingInfo(RoutingInfo&,RoutingInfo&)override{return kNotImplemented;}
    tresult PLUGIN_API activateBus(MediaType type,BusDirection dir,int32 i,TBool)override{return (i==0 && getBusCount(type,dir))?kResultOk:kInvalidArgument;}
    tresult PLUGIN_API setActive(TBool)override{engine.reset();audition=-1;return kResultOk;}
    tresult PLUGIN_API setState(IBStream* stream)override{
        if(!stream)return kInvalidArgument;
        Saved state{};int32 n=0;stream->read(&state,sizeof(state),&n);
        if(n!=sizeof(state)||state.signature!=format||(state.version!=1 && state.version!=2))return kResultFalse;
        if(state.version==1)state.values[Preset]=std::round(safe(state.values[Preset])*56.)/(Slots-1);
        for(int i=0;i<Count;i++)engine.params[i]=safe(state.values[i],defaults[i]);
        return kResultOk;
    }
    tresult PLUGIN_API getState(IBStream* stream)override{
        if(!stream)return kInvalidArgument;
        Saved state{format,2,{}};
        for(int i=0;i<Count;i++)state.values[i]=engine.params[i].load();
        int32 n=0;stream->write(&state,sizeof(state),&n);
        return n==sizeof(state)?kResultOk:kResultFalse;
    }
    tresult PLUGIN_API setBusArrangements(SpeakerArrangement*,int32 nin,SpeakerArrangement* out,int32 nout)override{
        return nin==0&&nout==1&&out&&out[0]==SpeakerArr::kStereo?kResultOk:kResultFalse;
    }
    tresult PLUGIN_API getBusArrangement(BusDirection dir,int32 i,SpeakerArrangement& out)override{
        if(dir!=kOutput||i)return kInvalidArgument;
        out=SpeakerArr::kStereo;return kResultOk;
    }
    tresult PLUGIN_API canProcessSampleSize(int32 n)override{return n==kSample32||n==kSample64?kResultOk:kResultFalse;}
    uint32 PLUGIN_API getLatencySamples()override{return 0;}
    tresult PLUGIN_API setupProcessing(ProcessSetup& setup)override{
        if(!(setup.sampleRate>=8000&&setup.sampleRate<=384000))return kResultFalse;
        engine.fs=setup.sampleRate;engine.reset();return canProcessSampleSize(setup.symbolicSampleSize);
    }
    tresult PLUGIN_API setProcessing(TBool state)override{
        if(!state){engine.reset();preview=-1;audition=-1;}return kResultOk;
    }
    struct Lane{IParamValueQueue* q=nullptr;int32 i=0,total=0,next=INT32_MAX;double value=0;
        void advance(){if(i>=total||q->getPoint(i++,next,value)!=kResultOk)next=INT32_MAX;}
    };
    tresult PLUGIN_API process(ProcessData& d)override{
        Lane lanes[Count];
        if(d.inputParameterChanges)for(int i=0;i<d.inputParameterChanges->getParameterCount();i++){
            auto* q=d.inputParameterChanges->getParameterData(i);
            if(!q||q->getParameterId()>=Count)continue;
            auto& lane=lanes[q->getParameterId()];lane.q=q;lane.total=q->getPointCount();lane.advance();
        }
        int time=0,e=0,total=d.inputEvents?d.inputEvents->getEventCount():0;
        Event ev{};int eventTime=INT32_MAX;
        auto fetch=[&](){
            eventTime=INT32_MAX;
            while(e<total){
                if(d.inputEvents->getEvent(e++,ev)==kResultOk){eventTime=ev.sampleOffset;break;}
            }
        };
        fetch();
        const bool audio=d.outputs&&d.numOutputs>0&&d.outputs[0].numChannels>=2;
        if(audio)d.outputs[0].silenceFlags=0;
        for(;;){
            int next=d.numSamples;
            for(int i=0;i<Count;i++){
                auto& lane=lanes[i];
                while(lane.next<=time && lane.next!=INT32_MAX){
                    engine.params[i]=safe(lane.value,defaults[i]);lane.advance();
                }
                next=std::min(next,lane.next);
            }
            engine.update();
            int key=preview.load();
            if(key!=audition){
                if(audition>=0)engine.stop(0,audition,0x630000);
                if(key>=0)engine.start(0,key,.75,0x630000,0);
                audition=key;
            }
            while(eventTime<=time && eventTime!=INT32_MAX){
                if(ev.type==Event::kNoteOnEvent){
                    auto& n=ev.noteOn;
                    if(n.velocity>0)engine.start(n.channel,n.pitch,n.velocity,n.noteId,n.tuning);
                    else engine.stop(n.channel,n.pitch,n.noteId);
                }else if(ev.type==Event::kNoteOffEvent){
                    auto& n=ev.noteOff;engine.stop(n.channel,n.pitch,n.noteId);
                }
                fetch();
            }
            if(time>=d.numSamples)break;
            next=std::min(next,eventTime);
            if(audio){
                auto& out=d.outputs[0];
                if(d.symbolicSampleSize==kSample32){
                    if(out.channelBuffers32&&out.channelBuffers32[0]&&out.channelBuffers32[1])
                       engine.mix(out.channelBuffers32[0],out.channelBuffers32[1],time,next);
                }else if(out.channelBuffers64&&out.channelBuffers64[0]&&out.channelBuffers64[1])
                    engine.mix(out.channelBuffers64[0],out.channelBuffers64[1],time,next);
            }
            time=next;
        }
        return kResultOk;
    }
    uint32 PLUGIN_API getTailSamples()override{return uint32(engine.fs*6.4);}
    tresult PLUGIN_API setComponentState(IBStream* s)override{return setState(s);}
    int32 PLUGIN_API getParameterCount()override{return Count;}
    tresult PLUGIN_API getParameterInfo(int32 i,ParameterInfo& info)override{
        if(i<0||i>=Count)return kInvalidArgument;
        info={};info.id=i;str16(info.title,paramNames[i]);str16(info.shortTitle,paramNames[i]);str16(info.units,units[i]);
        info.defaultNormalizedValue=defaults[i];info.stepCount=steps[i];info.unitId=0;
        info.flags=ParameterInfo::kCanAutomate;
        if(i==Preset)info.flags|=ParameterInfo::kIsList;
        if(i==Bypass)info.flags|=ParameterInfo::kIsBypass;
        return kResultOk;
    }
    tresult PLUGIN_API getParamStringByValue(ParamID k,ParamValue v,String128 buf)override{
        if(k>=Count||!buf)return kInvalidArgument;
        wchar_t s[128]{};v=safe(v);double p=display(k,v);
        if(k==Preset&&engine.bank.valid)swprintf(s,128,L"%02d %ls",int(p),engine.bank.parts[int(p)-1].title);
        else if(k==Damper||k==Bypass)swprintf(s,128,L"%ls",p>.5?L"On":L"Off");
        else swprintf(s,128,L"%.2f",p);
        str16(buf,s);return kResultOk;
    }
    tresult PLUGIN_API getParamValueByString(ParamID k,TChar* s,ParamValue& out)override{
        if(k>=Count||!s)return kInvalidArgument;
        wchar_t x[129]{};for(int i=0;i<128&&s[i];i++)x[i]=wchar_t(s[i]);
        if(k==Damper||k==Bypass)out=(*x=='1'||!_wcsicmp(x,L"On"))?1.:0.;
        else{wchar_t* end=nullptr;double v=wcstod(x,&end);if(end==x)return kResultFalse;out=normalized(k,v);}
        return kResultOk;
    }
    ParamValue PLUGIN_API normalizedParamToPlain(ParamID k,ParamValue v)override{return k<Count?display(k,safe(v)):0.;}
    ParamValue PLUGIN_API plainParamToNormalized(ParamID k,ParamValue v)override{return k<Count?normalized(k,v):0.;}
    ParamValue PLUGIN_API getParamNormalized(ParamID k)override{return k<Count?engine.params[k].load():0.;}
    tresult PLUGIN_API setParamNormalized(ParamID k,ParamValue v)override{
        if(k>=Count)return kInvalidArgument;
        engine.params[k]=safe(v,defaults[k]);return kResultOk;
    }
    tresult PLUGIN_API setComponentHandler(IComponentHandler* h)override{
        if(h)h->addRef();
        if(handler)handler->release();
        handler=h;return kResultOk;
    }
    IPlugView* PLUGIN_API createView(FIDString name)override;
    tresult PLUGIN_API getMidiControllerAssignment(int32 bus,int16,CtrlNumber c,ParamID& out)override{
        if(bus!=0)return kResultFalse;
        if(c==kPitchBend)out=Wheel;else if(c==64)out=Damper;else if(c==11)out=Expression;else return kResultFalse;
        return kResultOk;
    }
};
#ifdef NACRE_VIEW
#include "panel.hpp"
#else
IPlugView* PLUGIN_API Live::createView(FIDString){return nullptr;}
#endif
struct Factory final:IPluginFactory2 {
    std::atomic<uint32> refs{1};
    tresult PLUGIN_API queryInterface(const TUID id,void** out)override{
        if(!out)return kInvalidArgument;
        *out=nullptr;
        if(same(id,FUnknown_iid)||same(id,IPluginFactory_iid)||same(id,IPluginFactory2_iid)){
            *out=static_cast<IPluginFactory2*>(this);addRef();return kResultOk;
        }
        return kNoInterface;
    }
    uint32 PLUGIN_API addRef()override{return ++refs;}
    uint32 PLUGIN_API release()override{if(refs.load()>1)return --refs;return 1;}
    tresult PLUGIN_API getFactoryInfo(PFactoryInfo* info)override{
        if(!info)return kInvalidArgument;
        *info=PFactoryInfo("Nacre","","",PFactoryInfo::kUnicode);return kResultOk;
    }
    int32 PLUGIN_API countClasses()override{return 1;}
    tresult PLUGIN_API getClassInfo(int32 i,PClassInfo* p)override{
        if(i||!p)return kInvalidArgument;
        *p=PClassInfo(componentId,PClassInfo::kManyInstances,kVstAudioEffectClass,"Nacre Live");
        return kResultOk;
    }
    tresult PLUGIN_API getClassInfo2(int32 i,PClassInfo2* p)override{
        if(i||!p)return kInvalidArgument;
        *p=PClassInfo2(componentId,PClassInfo::kManyInstances,kVstAudioEffectClass,"Nacre Live",0,"Instrument|Sampler","Nacre","2.0.0",kVstVersionString);
        return kResultOk;
    }
    tresult PLUGIN_API createInstance(FIDString cid,FIDString iid,void** out)override{
        if(!out)return kInvalidArgument;
        *out=nullptr;if(!same(cid,componentId))return kNoInterface;
        try{Live* live=new Live;auto x=live->queryInterface(iid,out);live->release();return x;}
        catch(...){return kOutOfMemory;}
    }
};
}
extern "C" __declspec(dllexport) bool InitDll(){return true;}
extern "C" __declspec(dllexport) bool ExitDll(){return true;}
extern "C" __declspec(dllexport) Steinberg::IPluginFactory* PLUGIN_API GetPluginFactory(){
    static nacre::Factory factory;
    factory.addRef();return &factory;
}

