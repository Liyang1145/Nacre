// Included inside namespace nacre. The view is a child of the DAW's HWND.
struct Panel final:IPlugView {
    std::atomic<uint32> refs{1};
    Live* fx;
    HWND wnd=nullptr;
    WNDPROC standard=nullptr;
    static constexpr int W=682,H=384;
    static constexpr COLORREF bg=RGB(16,26,30),white=RGB(239,238,219),mint=RGB(126,215,185),
        copper=RGB(240,180,118),edge=RGB(50,70,74),panel=RGB(24,39,44),grey=RGB(155,176,175);
    HFONT fonts[6]{};
    int adjusting=-1,anchorY=0;
    double anchorValue=0;
    bool keyDown=false;
    int firstKey=48;
    int oldPart=-1;
    Panel(Live* p):fx(p){
        fx->addRef();
        const int sizes[]={13,15,23,26,12,17};
        for(int i=0;i<6;i++)
            fonts[i]=CreateFontW(-sizes[i],0,0,0,i==1||i==2?600:400,FALSE,FALSE,FALSE,DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,
                   CLIP_DEFAULT_PRECIS,CLEARTYPE_QUALITY,DEFAULT_PITCH,i==3?L"Georgia":i==4?L"Consolas":L"Microsoft YaHei UI");
    }
    ~Panel(){removed();for(auto f:fonts)if(f)DeleteObject(f);fx->release();}
    tresult PLUGIN_API queryInterface(const TUID id,void** o)override{
        if(!o)return kInvalidArgument;*o=nullptr;
        if(!same(id,IPlugView_iid)&&!same(id,FUnknown_iid))return kNoInterface;
        *o=static_cast<IPlugView*>(this);addRef();return kResultOk;
    }
    uint32 PLUGIN_API addRef()override{return ++refs;}
    uint32 PLUGIN_API release()override{auto n=--refs;if(!n)delete this;return n;}
    tresult PLUGIN_API isPlatformTypeSupported(FIDString s)override{return s&&!strcmp(s,kPlatformTypeHWND)?kResultOk:kResultFalse;}
    tresult PLUGIN_API attached(void* owner,FIDString type)override{
        if(!owner||wnd||isPlatformTypeSupported(type)!=kResultOk)return kResultFalse;
        wnd=CreateWindowExW(0,L"STATIC",L"Nacre Live",WS_CHILD|WS_CLIPSIBLINGS|SS_NOTIFY,0,0,W,H,
            static_cast<HWND>(owner),nullptr,reinterpret_cast<HMODULE>(&__ImageBase),nullptr);
        if(!wnd)return kResultFalse;
        SetWindowLongPtrW(wnd,GWLP_USERDATA,reinterpret_cast<LONG_PTR>(this));
        standard=reinterpret_cast<WNDPROC>(SetWindowLongPtrW(wnd,GWLP_WNDPROC,reinterpret_cast<LONG_PTR>(procedure)));
        SetTimer(wnd,1,60,nullptr);
        ShowWindow(wnd,SW_SHOWNOACTIVATE);return kResultOk;
    }
    tresult PLUGIN_API removed()override{
        if(wnd&&IsWindow(wnd)){finish();KillTimer(wnd,1);SetWindowLongPtrW(wnd,GWLP_WNDPROC,reinterpret_cast<LONG_PTR>(standard));DestroyWindow(wnd);}
        wnd=nullptr;return kResultOk;
    }
    tresult PLUGIN_API onWheel(float)override{return kResultFalse;}
    tresult PLUGIN_API onKeyDown(Steinberg::char16,int16,int16)override{return kResultFalse;}
    tresult PLUGIN_API onKeyUp(Steinberg::char16,int16,int16)override{return kResultFalse;}
    tresult PLUGIN_API getSize(ViewRect* r)override{if(!r)return kInvalidArgument;*r=ViewRect(0,0,W,H);return kResultOk;}
    tresult PLUGIN_API onSize(ViewRect* r)override{if(r&&wnd)MoveWindow(wnd,0,0,W,H,TRUE);return kResultOk;}
    tresult PLUGIN_API onFocus(TBool)override{return kResultOk;}
    tresult PLUGIN_API setFrame(IPlugFrame*)override{return kResultOk;}
    tresult PLUGIN_API canResize()override{return kResultFalse;}
    tresult PLUGIN_API checkSizeConstraint(ViewRect* r)override{return getSize(r);}
    static void fill(HDC dc,int x,int y,int w,int h,COLORREF c){
        RECT r{x,y,x+w,y+h};auto b=CreateSolidBrush(c);FillRect(dc,&r,b);DeleteObject(b);
    }
    void text(HDC dc,int x,int y,int w,int h,const wchar_t* txt,int font,COLORREF color,UINT align=DT_LEFT){
        auto old=SelectObject(dc,fonts[font]);SetTextColor(dc,color);SetBkMode(dc,TRANSPARENT);
        RECT r{x,y,x+w,y+h};
        DrawTextW(dc,txt,-1,&r,align|DT_VCENTER|DT_SINGLELINE|DT_END_ELLIPSIS|DT_NOPREFIX);
        SelectObject(dc,old);
    }
    static void stroke(HDC dc,int x,int y,int X,int Y,int width,COLORREF c){
        auto pen=CreatePen(PS_SOLID,width,c);auto old=SelectObject(dc,pen);
        MoveToEx(dc,x,y,nullptr);LineTo(dc,X,Y);SelectObject(dc,old);DeleteObject(pen);
    }
    static int pitch(int n){constexpr int keys[]={0,2,4,5,7,9,11};return keys[n%7]+12*(n/7);}
    static int keyAt(int x,int y){
        if(x<19||x>=663||y<281||y>361)return -1;
        int i=(x-19)/23;
        if(y<329)for(int j=0;j<27;j++)
            if(pitch(j+1)-pitch(j)>1&&std::abs(x-(42+23*j))<7)return pitch(j)+1;
        return pitch(i);
    }
    void draw(HDC dst){
        HDC dc=CreateCompatibleDC(dst);auto bm=CreateCompatibleBitmap(dst,W,H);
        auto keep=SelectObject(dc,bm);fill(dc,0,0,W,H,bg);
        wchar_t txt[128];
        for(int i=0;i<7;i++){
            int h=6+int(20*std::sin(.48*i));
            stroke(dc,22+i*4,26-h/2,22+i*4,27+h/2,2,i==3?copper:mint);
        }
        text(dc,60,7,88,37,L"Nacre",3,white);text(dc,144,10,64,32,L"L I V E",4,mint);
        text(dc,363,7,299,36,L"NACRE    /    144 PARTS     ·     2.0",4,grey,DT_RIGHT);
        fill(dc,19,54,644,78,panel);
        auto& p=fx->engine;int selected=p.slot();
        if(selected!=oldPart&&p.bank.valid){
            int mid=0;auto& x=p.bank.parts[selected];
            for(unsigned j=0;j<x.count;j++)mid+=p.bank.regions[x.offset+j].root;
            firstKey=clamp((int(mid/x.count)-16)/12*12,12,72);oldPart=selected;
        }
        swprintf(txt,128,L"%02d",selected+1);text(dc,26,64,59,52,txt,3,copper,DT_CENTER);
        fill(dc,86,69,1,46,edge);
        text(dc,105,60,390,38,p.bank.valid?p.bank.parts[selected].title:L"请检查 NacreLive.ncb",2,white);
        if(p.bank.valid){
            auto& data=p.bank.parts[selected];
            swprintf(txt,128,L"%hs    /    %u zones",data.id,data.count);
            text(dc,106,96,379,23,txt,4,grey);
        }
        text(dc,490,66,55,52,L"选择",0,mint,DT_CENTER);
        fill(dc,556,64,1,56,edge);fill(dc,610,64,1,56,edge);
        for(int i=0;i<2;i++){
            int x=i==0?580:640,sign=i?-1:1;
            stroke(dc,x+sign*4,85,x-sign*4,93,2,mint);stroke(dc,x-sign*4,93,x+sign*4,101,2,mint);
        }
        constexpr int indices[]={Gain,Attack,Release,Expression};
        const wchar_t* names[]={L"音量",L"起音",L"松键",L"表情"};
        for(int j=0;j<4;j++){
            int x=20+167*j,k=indices[j];
            double f=fx->getParamNormalized(k);
            text(dc,x,149,66,22,names[j],1,white);
            swprintf(txt,128,k==Gain?L"%+.1f dB":k==Expression?L"%.0f %%":L"%.0f ms",display(k,f));
            text(dc,x+57,149,83,22,txt,4,mint,DT_RIGHT);
            fill(dc,x,192,140,3,edge);fill(dc,x,192,int(f*140),3,mint);
            fill(dc,x+int(f*138)-2,185,5,17,copper);
        }
        fill(dc,19,222,644,1,edge);
        int zone=p.lastZone.load(),last=p.lastKey.load(),vel=p.lastVel.load();
        swprintf(txt,128,L"VOICES  %02d",p.sounding.load());text(dc,20,227,86,32,txt,4,grey);
        if(zone>=0&&p.bank.valid&&last>=0){
            auto& reg=p.bank.regions[zone];
            swprintf(txt,128,L"KEY %03d   VEL %03d   ROOT %03d   LAYER %d–%d",last,vel,reg.root,reg.v0,reg.v1);
            text(dc,123,227,321,32,txt,4,white);
        }else text(dc,123,227,320,32,L"等待 MIDI  /  拖动滑块调节音色",0,grey);
        float bar=clamp((float(std::log10(std::max(1e-5f,p.meter.load())))+2.5f)/2.5f,0.f,1.f);
        for(int i=0;i<37;i++)fill(dc,478+5*i,239,3,9,i<bar*37?(i<30?mint:copper):edge);
        text(dc,19,251,98,27,L"试听键盘",0,grey);
        text(dc,558,252,104,24,L"− 8       + 8",1,mint,DT_RIGHT);
        int note=p.sounding.load()?last:-1;
        if(keyDown)note=fx->preview.load();
        for(int k=0;k<28;k++){
            int m=firstKey+pitch(k),x=19+23*k;
            fill(dc,x,281,22,80,m==note?copper:RGB(220,227,217));
            if(m%12==0){swprintf(txt,128,L"C%d",m/12-1);text(dc,x,337,22,22,txt,4,bg,DT_CENTER);}
        }
        for(int k=0;k<27;k++)if(pitch(k+1)-pitch(k)>1){
            int m=firstKey+pitch(k)+1;fill(dc,35+23*k,281,13,48,m==note?mint:RGB(26,39,43));
        }
        BitBlt(dst,0,0,W,H,dc,0,0,SRCCOPY);SelectObject(dc,keep);DeleteObject(bm);DeleteDC(dc);
    }
    void send(int k,double value){
        value=safe(value);fx->setParamNormalized(k,value);
        if(fx->handler)fx->handler->performEdit(k,value);
        if(wnd)InvalidateRect(wnd,nullptr,FALSE);
    }
    void select(int i){
        if(fx->handler)fx->handler->beginEdit(Preset);
        send(Preset,double((i+Slots)%Slots)/(Slots-1));
        if(fx->handler)fx->handler->endEdit(Preset);
    }
    void choose(){
        if(!fx->engine.bank.valid)return;
        auto root=CreatePopupMenu();wchar_t t[92];
        constexpr int from[]={0,10,16,22,32,40,51,57,60,86,103,120,123,129,137,Slots};
        const wchar_t* group[]={L"木管与气鸣",L"铜管",L"竖琴与弹拨",L"弦乐长奏",L"弦乐分弓与拨奏",L"打击乐",L"独奏与色彩",
            L"合唱",L"弦乐 II",L"打击乐 II",L"木管 II",L"竖琴",L"色彩",L"铜管 II",L"键盘"};
        for(int j=0;j<int(std::size(group));j++){
            auto sub=CreatePopupMenu();
            for(int i=from[j];i<from[j+1];i++){
                swprintf(t,92,L"%02d   %ls",i+1,fx->engine.bank.parts[i].title);
                AppendMenuW(sub,MF_STRING|(fx->engine.slot()==i?MF_CHECKED:0),i+1,t);
            }
            AppendMenuW(root,MF_POPUP,reinterpret_cast<UINT_PTR>(sub),group[j]);
        }
        POINT pt{90,130};ClientToScreen(wnd,&pt);
        int id=TrackPopupMenu(root,TPM_NONOTIFY|TPM_RETURNCMD,pt.x,pt.y,0,wnd,nullptr);
        DestroyMenu(root);if(id>0&&id<=Slots)select(id-1);
    }
    void finish(){
        if(adjusting>=0&&fx->handler)fx->handler->endEdit(adjusting);
        adjusting=-1;keyDown=false;fx->preview=-1;
    }
    void move(int x,int y){
        if(keyDown){int k=keyAt(x,y);fx->preview=k<0?-1:k+firstKey;InvalidateRect(wnd,nullptr,FALSE);}
        if(adjusting>=0){
            int i=adjusting-1;
            send(adjusting,double(x-20-i*167)/140.);
        }
    }
    static LRESULT CALLBACK procedure(HWND hw,UINT m,WPARAM w,LPARAM l){
        auto self=reinterpret_cast<Panel*>(GetWindowLongPtrW(hw,GWLP_USERDATA));
        if(!self)return DefWindowProcW(hw,m,w,l);
        int x=short(LOWORD(l)),y=short(HIWORD(l));
        switch(m){
        case WM_ERASEBKGND:return 1;
        case WM_PAINT:{PAINTSTRUCT ps{};auto dc=BeginPaint(hw,&ps);self->draw(dc);EndPaint(hw,&ps);return 0;}
        case WM_PRINTCLIENT:self->draw(reinterpret_cast<HDC>(w));return 0;
        case WM_TIMER:InvalidateRect(hw,nullptr,FALSE);return 0;
        case WM_LBUTTONDOWN:case WM_LBUTTONDBLCLK:{
            if(x>18&&x<664&&y>54&&y<132){
                if(x<556)self->choose();else self->select(self->fx->engine.slot()+(x<610?-1:1));return 0;
            }
            if(y>144&&y<210&&x>=18&&x<=664){
                int j=(x-18)/167;if(x-18-167*j>146)return 0;
                self->adjusting=j+1;
                if(self->fx->handler)self->fx->handler->beginEdit(j+1);
                if(m==WM_LBUTTONDBLCLK){self->send(j+1,defaults[j+1]);self->finish();return 0;}
                SetCapture(hw);self->move(x,y);return 0;
            }
            if(y>=254&&y<280&&x>563){self->firstKey=clamp(self->firstKey+(x<624?-12:12),0,72);return 0;}
            if(keyAt(x,y)>=0){SetCapture(hw);self->keyDown=true;self->move(x,y);return 0;}
            break;
        }
        case WM_MOUSEMOVE:self->move(x,y);break;
        case WM_LBUTTONUP:if(GetCapture()==hw)ReleaseCapture();self->finish();return 0;
        case WM_CAPTURECHANGED:case WM_CANCELMODE:self->finish();return 0;
        case WM_NCDESTROY:self->wnd=nullptr;break;
        }
        return CallWindowProcW(self->standard,hw,m,w,l);
    }
};
IPlugView* PLUGIN_API Live::createView(FIDString name){
    if(!name||strcmp(name,ViewType::kEditor))return nullptr;
    return new Panel(this);
}
