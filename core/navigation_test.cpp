#include "navigation.hpp"
#include <cassert>
using namespace outdoor::nav;
using acnl_outdoor::Placement;

int main() {
    static_assert(sizeof(Search)+16*sizeof(Route)<5120,"Town route memory budget");
    Search scratch{};
    Route route{};
    Placement p{1,38,33,1,1,0};
    Point west=center(36,33),east=center(40,33),next{};
    auto blocked=[&](Point a,Point b){ return crosses(a,b,p); };
    auto occupied=[&](int x,int z){ return p.covers(x,z); };
    int probes=0;
    bool wall=false;
    auto open=[&](int x,int z){
        assert(x>=16 && z>=16 && x<96 && z<80 && !occupied(x,z));
        ++probes;
        return !wall || z>=33;
    };
    unsigned rev=1;
    auto walk=[&](Point from,Point goal) {
        return route.steer(scratch,1,rev,from,goal,blocked,occupied,open,next);
    };
    assert(blocked(west,east) && blocked(east,west));
    assert(blocked(center(37,32),center(39,34)));
    assert(!walk(center(36,32),center(40,32)) && probes==0);
    assert(!walk({0,0},east));
    assert(walk(west,east) && !route.stop && probes==6);
    assert(walk(west,east) && probes==6);
    auto finish=[&](Point from,Point goal) {
        for (int i=0;i<count*16;++i) {
            if (!walk(from,goal)) { assert(!blocked(from,goal)); return true; }
            if (route.stop) return false;
            assert(!blocked(from,next));
            assert(!wall || next.row()>=33);
            // Simulate small native steps so a teleport cannot invalidate
            // and silently rebuild the cached route on every waypoint.
            if (from.distance2(next)<=16) from=next;
            else if (from.x==next.x) from.z+=from.z<next.z?4:-4;
            else if (from.z==next.z) from.x+=from.x<next.x?4:-4;
            else {
                from.x+=(next.x-from.x)/4;
                from.z+=(next.z-from.z)/4;
            }
        }
        assert(false);
        return false;
    };
    assert(finish(west,east) && finish(east,west));
    ++rev;
    assert(finish(center(26,33),east));
    wall=true;
    ++rev;
    assert(finish(west,east));
    wall=false;
    ++rev;
    assert(!finish(east,center(38,33)));
    assert(next.col()==39 && next.row()==33);
    // A pickup, a different footprint and a quarter turn invalidate a walk.
    ++rev;
    assert(walk(west,east));
    p.y=34;
    ++rev;
    assert(!walk(west,east));
    p={1,38,32,3,1,1};
    ++rev;
    assert(finish(west,east));
    p.quarterTurns=0;
    ++rev;
    assert(!walk(west,east));
    p={1,38,33,1,1,0};
    ++rev;
    assert(finish({1195,1079},east));
    assert(finish(center(36,31),center(40,35)));
    // No route through a sealed barrier. Do not loop or cross it.
    p={1,38,16,1,64,0};
    ++rev;
    assert(!finish(west,east));
    assert(next.col()==37);
    p={1,17,16,1,1,0};
    ++rev;
    assert(finish(center(16,16),center(18,16)));
    ++rev;
    for (int i=0;i<100;++i) assert(walk(center(16,16),center(18,16)));
    assert(route.stop);
}
