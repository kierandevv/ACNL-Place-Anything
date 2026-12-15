#include "pocket.hpp"
#include <cassert>

int main() {
    using namespace outdoor;
    for (int i=0;i<4;++i) {
        auto chair=front(40,40,i<<14);
        float seat[]={0,112,0};
        assert(!seatAnchor(chair,chair.x,chair.z,31,seat));
        assert(!seatAnchor(chair,40,40,33,seat));
        assert(seatAnchor(chair,40,40,31,seat));
        assert(approach(chair.rotation)==i<<14);
        assert(seat[0]+(chair.x-40)*24==chair.x*32+16 && seat[1]==112);
        assert(seat[2]+(chair.z-40)*24==chair.z*32+16);
    }
    Choice display{1,0,1,22,0,0,0,2};
    Choice wall{1,0,1,49,0,0,42,2};
    Choice quit{1,0,1,11,0,0,41,1};
    Choice other{0,0,1,22,0,0,0,2};
    remap(display); remap(wall); remap(quit); remap(other);
    assert(display.label==22 && display.action==42);
    assert(wall.label==15 && wall.action==0);
    assert(quit.label==11 && quit.action==41 && other.action==0);
    // First near-cell search in BsFtrMgr::FindPlace, indexed by yaw.
    const int expected[][2]={{0,1},{1,1},{1,1},{1,0},{1,0},{1,-1},{1,-1},{0,-1},
        {0,-1},{-1,-1},{-1,-1},{-1,0},{-1,0},{-1,1},{-1,1},{0,1}};
    for (unsigned n=0;n<16;++n) {
        auto t=front(40,40,n<<12);
        auto end=front(40,40,(n<<12)|0xFFF);
        assert(t.x==40+expected[n][0] && t.z==40+expected[n][1]);
        assert(t.x==end.x && t.z==end.z && t.rotation==end.rotation);
        assert(t.x>=39 && t.x<=41 && t.z>=39 && t.z<=41);
        assert((t.x!=40 || t.z!=40) && t.rotation<4);
        auto opposite=front(40,40,((n+8)%16)<<12);
        assert(t.x+opposite.x==80 && t.z+opposite.z==80);
        assert((t.rotation+2)%4==opposite.rotation);
    }
    assert(front(40,40,0).z==41 && front(40,40,0x4000).x==41);
    assert(front(40,40,0x8000).z==39 && front(40,40,0xC000).x==39);
}
