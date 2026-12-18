#include "navigation.hpp"
#include <cassert>
using namespace outdoor::nav;
using acnl_outdoor::Placement;

// Compare the strip candidates with every exact test, including long
// diagonal walks, the last slot and rotated footprints on strip edges.
static void checkIndex() {
    acnl_outdoor::Registry<32> cells{};
    acnl_outdoor::Map map{96,80,[](void*,uint16_t,uint16_t){return true;},nullptr};
    FloorIndex index{};
    for (unsigned i=0;i<32;++i) {
        size_t slot=32;
        Placement p{1,uint16_t(16+i%8*11-(i%8==7)),uint16_t(16+i/8*20),3,4,uint8_t(i%4)};
        assert(cells.place(p,map,slot)==acnl_outdoor::Result::ok && slot==i);
    }
    index.refresh(1,cells,~0u);
    for (int z=16;z<80;++z) for (int x=16;x<96;++x) {
        int slot=cells.slotAt(x,z);
        if (slot>=0) assert(index.cell(x,z)&(1u<<slot));
        Point from=center(x,z);
        for (int j=0;j<4;++j) {
            Point to=center(16+(x*31+z*17+j*19)%80,16+(x*7+z*13+j*11)%64);
            to.x+=j&1?15.99f:-15.99f;
            to.z+=j&2?15.99f:-15.99f;
            auto bits=index.segment(from,to);
            assert(bits==index.segment(to,from));
            for (unsigned i=0;i<32;++i)
                if (crosses(from,to,*cells.get(i))) assert(bits&(1u<<i));
        }
    }
    assert(cells.remove(31)==acnl_outdoor::Result::ok);
    assert(cells.move(0,92,25,1,map)==acnl_outdoor::Result::ok);
    index.refresh(2,cells,0x7fffffff);
    assert(!(index.cell(16,16)&1) && (index.cell(95,27)&1));
    assert(!(index.cell(95,78)&(1u<<31)));
    index.refresh(3,cells,0);
    assert(!index.segment(center(16,16),center(95,79)));
}

int main() {
    checkIndex();
    static_assert(sizeof(Search)+16*sizeof(Route)+sizeof(FloorIndex)<5120,"Town route memory budget");
    Search scratch{};
    Route route{};
    Placement p{1,38,33,1,1,0};
    Point west=center(36,33),east=center(40,33),next{};
    assert(keepLanding(p,125,west) && keepLanding(p,126,east));
    assert(keepLanding(p,134,west) && keepLanding(p,135,east));
    assert(keepLanding(p,6,center(38,33)) && !keepLanding(p,6,east));
    assert(!keepLanding(p,6,{0,0}));
    const int released[]={13,124,127,130,131,132,133,196};
    for (int state:released) assert(!keepLanding(p,state,center(38,33)));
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
    assert(walk({west.x+10,west.z},east) && next.x>west.x);
    ++rev;
    assert(walk({west.x+10,west.z+5},east) && next.distance2(west)==0);
    ++rev;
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
    // One tile of clearance still fits. Sub-tile approaches do not.
    assert(!touches(center(37,33),p) && !touches(center(39,33),p));
    assert(touches({1201,1072},p) && touches({1263,1072},p));
    assert(touches({1232,1041},p) && touches({1232,1103},p));
    auto slide=sweep(p,{1,39,33,1,1,0});
    assert(slide.covers(38,33) && slide.covers(39,33) && !slide.covers(40,33));
    auto turn=sweep({1,38,33,2,1,0},{1,38,32,2,1,1});
    assert(turn.covers(39,32) && turn.covers(38,33) && !turn.covers(37,33));
    p=turn;
    ++rev;
    assert(walk(center(39,31),center(39,34)));
    p={1,38,32,2,1,1};
    ++rev;
    assert(!walk(center(39,31),center(39,34)));
    // Detours around a full active row exceed the local window.
    p={1,38,26,1,15,0};
    ++rev;
    assert(finish(west,east));
    p={1,38,17,1,32,0};
    ++rev;
    assert(finish(east,west));
    p={1,22,33,32,1,0};
    ++rev;
    assert(finish(center(38,34),center(38,32)));
    // Force more corners than a single cached leg can hold. The
    // staircase is the only exit to the return corridor below it.
    auto maze=[](int x,int z) {
        if (x<40 || x>54 || z<40 || z>55) return true;
        return !(x==z || x==z+1 || z==55 || (x==40 && z>=44));
    };
    Route winding{};
    Point cursor=center(40,40),exit=center(40,44);
    auto obstructed=[](Point a,Point b){ return a.distance2(b)>4; };
    auto flat=[](int,int){ return true; };
    winding.plan(scratch,cursor,exit,maze,flat);
    assert(winding.extend && winding.steps==Route::capacity-1);
    for (int j=0;j<600 && cursor.distance2(exit)>4;++j) {
        assert(winding.steer(scratch,2,1,cursor,exit,obstructed,maze,flat,next));
        assert(!winding.stop && (cursor.x==next.x || cursor.z==next.z));
        if (cursor.x!=next.x) cursor.x+=cursor.x<next.x?4:-4;
        else cursor.z+=cursor.z<next.z?4:-4;
        assert(!maze(cursor.col(),cursor.row()));
    }
    assert(cursor.distance2(exit)<=4);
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
