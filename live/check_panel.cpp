// No desktop capture: invoke the graphics code directly into a DIB.
#define NACRE_VIEW
#include "plugin.cpp"
#include <fstream>
#include <cassert>
int main(){
    using namespace nacre;
    auto live=new Live;
    auto panel=new Panel(live);
    assert(live->engine.bank.valid);
    panel->select(19);assert(live->engine.slot()==19);
    live->engine.update();live->engine.start(0,71,.7f,1,0);
    float l[2048],r[2048];live->engine.mix(l,r,0,2048);
    constexpr int W=Panel::W,H=Panel::H;
    BITMAPINFO header{};auto& b=header.bmiHeader;
    b.biSize=sizeof(b);b.biWidth=W;b.biHeight=H;b.biPlanes=1;b.biBitCount=32;
    void* data=nullptr;
    HDC dc=CreateCompatibleDC(nullptr);auto bitmap=CreateDIBSection(dc,&header,DIB_RGB_COLORS,&data,nullptr,0);
    auto old=SelectObject(dc,bitmap);
    panel->draw(dc);GdiFlush();
    BITMAPFILEHEADER fh{0x4d42,54+W*H*4,0,0,54};
    std::ofstream stream("panel.bmp",std::ios::binary);
    stream.write((const char*)&fh,sizeof(fh));stream.write((const char*)&b,sizeof(b));
    stream.write((const char*)data,W*H*4);
    SelectObject(dc,old);DeleteObject(bitmap);DeleteDC(dc);
    panel->release();live->release();
}
