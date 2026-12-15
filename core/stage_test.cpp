#include "stage.hpp"
#include <cassert>
using namespace outdoor;
int main() {
    StageInfo info{2,0x88B3F0,0,0x88B400,0};
    Command src[]={{2,1,0x95A8F4},{0,15,villageList}}, out[4]{};
    assert(extend(info,src,out));
    assert(out[0].id==2 && out[0].data==src[0].data && out[0].count==1);
    unsigned n=0, managers=0;
    for(unsigned i=1;i<4;++i) {
        assert(out[i].id==0);
        for(unsigned j=0;j<out[i].count;++j) {
            auto addr=out[i].data+8*j;
            if(addr==campManager) { assert(n==1); ++managers; }
            else { assert(addr==villageList+8*n); ++n; }
        }
    }
    assert(n==15 && managers==1 && src[1].count==15);
    assert(!extend(info,nullptr,out));
    src[1].count=16;
    assert(!extend(info,src,out));
    src[1].count=15;
    info.modules=campModules;
    assert(!extend(info,src,out));
}
