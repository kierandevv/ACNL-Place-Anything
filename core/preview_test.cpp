#include "preview.hpp"
#include <cassert>
#include <cmath>
using namespace outdoor;
int main() {
    const unsigned expected[]={1,2,4,6,9};
    for (unsigned n=0;n<256;++n) {
        unsigned shape=n&15;
        assert(footprintCells(n)==(shape<5 ? expected[shape] : 0));
    }
    const acnl_outdoor::Map map{96,80,[](void*,uint16_t x,uint16_t){return x!=18;},nullptr};
    Previews state{};
    size_t a=previewSlots,b=previewSlots;
    assert(!state.reserve(16,{1,20,20,1,1,0},map,a));
    assert(!state.reserve(14,{1,18,20,1,1,0},map,a));
    assert(state.reserve(14,{1,20,20,1,1,0},map,a));
    assert(!state.reserve(12,{2,20,20,1,1,0},map,b));
    assert(state.reserve(12,{2,21,20,1,1,0},map,b) && a!=b);
    size_t c=previewSlots;
    assert(state.reserve(10,{3,22,20,1,1,0},map,c) && c!=a && c!=b);
    assert(!state.reserve(11,{4,23,20,1,1,0},map,c));
    assert(state.cells.remove(b)==acnl_outdoor::Result::ok);
    assert(!state.cells.get(b) && state.cells.get(a));
    assert(state.reserve(12,{1,21,20,1,1,0},map,b));
    state=Previews{};
    assert(!state.cells.get(a) && !state.cells.get(b));
    float y=16,vy=10;
    assert(!liftFlight(NAN,20,y,vy) && !liftFlight(112,0,y,vy));
    assert(liftFlight(112,20,y,vy) && y==128);
    assert(std::abs(y+20*vy-216)<0.001f);
    assert(!liftFlight(112,20,y,vy));
}
