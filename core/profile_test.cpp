#include "profile.hpp"
#include <cassert>
#include <map>
using namespace outdoor;
int main() {
    ProfileFailures failures;
    assert(failures.passed(true) && !failures.passed(false));
    for (unsigned i=0;i<20;++i) {
        failures.record(i,1,2);
        assert(!failures.passed(true) && !failures.passed(false));
    }
    assert(failures.count==16 && failures.entries[0].site==0 && failures.entries[15].site==15);
    Edition e;
    std::map<uint32_t,uint32_t> mem;
    auto matches=[&](uint32_t a,uint32_t v) { return mem.count(a) && mem[a]==v; };
    assert(!e.select(0x0004000000086300ULL,matches));
    assert(!e.select(eurOriginal,matches));
    for (unsigned mode=0;mode<3;++mode) {
        unsigned a=mode==2 ? 40 : 0, s=mode ? 40 : 0;
        mem={{0x6B1FFC+a,a ? 0xEBF114E6u : 0xEBF114F0u},{0x6B202C+a,0x94CD20},
             {0x6B8478+s,0xE92D4070},{0x6B847C+s,0xE1A04000}};
        assert(e.select(eurOriginal,matches));
        assert(e.site(0x6B1FFC)==0x6B1FFC+a && e.site(0x6B8478)==0x6B8478+s);
        assert(e.site(0x6E5218)==0x6E5240 && e.site(0x906028)==0x906028);
        assert(e.expected(0x2D2A48,0xEB153702)==0xEB15370C);
        assert(e.expected(0x58CEFC,0xEB049E25)==0xEB049E2F);
        assert(e.site(0x6B4090)==0x6B40B8 && e.site(0x6B40F0)==0x6B4118);
        assert(e.site(0x6B4100)==0x6B4128 && e.site(0x6B4104)==0x6B412C);
        assert(e.expected(0x611E84,0xEB034ACF)==0xEB034AD9);
        assert(e.expected(0x6E5218,0xEBF04869)==0xEBF0485F);
        assert(e.expected(0x6B1FFC,0xEBF114F0)==0xEBF114F0-a/4);
        assert(e.expected(0x751260,0xEBFFDC4F)==0xEBFFDC4F);
        assert(e.expected(0x928590,0x727446)==0x727446);
        assert(e.expected(0x90602C,0x74FB2C)==0x74FB54);
        assert(e.expected(0x7F2008,0x7B1C68)==0x7B1C90);
        mem[0x6B8478+40-s]=0xE92D4070;
        mem[0x6B847C+40-s]=0xE1A04000;
        assert(!e.select(eurOriginal,matches));
    }
    assert(e.select(eurWelcome,matches) && e.site(0x7F2008)==0x7F2008);
    assert(e.expected(0x611E84,0xEB034ACF)==0xEB034ACF);
    assert(e.expected(0x58CEFC,0xEB049E25)==0xEB049E25);
    assert(e.site(0x6B40F0)==0x6B40F0);
    assert(testLimit("24\r\n",4,12,24)==24);
    assert(testLimit("17",2,12,24)==17);
    assert(testLimit("0",1,12,24)==12);
    assert(testLimit("25",2,16,24)==16);
    assert(testLimit("32",2,16,24)==16);
    assert(testLimit("32",2,16,32)==32);
    assert(testLimit("33",2,16,32)==16);
    assert(testLimit("1z",2,16,24)==16);
    assert(testLimit("",0,16,24)==16);
}
