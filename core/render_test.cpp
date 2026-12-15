#include "render.hpp"
#include <cassert>
#include <cmath>
using namespace outdoor;
int main() {
    Transform m={{0,0,-1,400,0,1,0,0,1,0,0,784}};
    Transform before=m;
    assert(alignFloor(m,32,32) && m.m[7]==32);
    for(int i=0;i<12;++i) if(i!=7) assert(m.m[i]==before.m[i]);
    assert(!alignFloor(m,32,32));
    assert(!alignFloor(m,64,32));
    assert(!alignFloor(m,16,16));
    assert(!alignFloor(m,248,248));
    assert(!alignFloor(m,NAN,0));
    assert(collapsed({0,0,0}) && collapsed({.01f,.01f,.01f}));
    assert(!collapsed({1,1,1}) && !collapsed({0,1,0}) && !collapsed({NAN,0,0}));
    assert(fixed(32)==3200 && fixed(NAN)==-2147483647);
}
