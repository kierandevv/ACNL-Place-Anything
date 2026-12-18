#include "render.hpp"
#include <cassert>
#include <cmath>
using namespace outdoor;
int main() {
    LoopMix mix;
    constexpr unsigned fan=0x100082A;
    mix.voice(11,fan,fan);
    mix.voice(12,fan,fan);
    assert(!mix.yieldDuplicate(11,0));
    mix.voice(13,0x10007AE,fan);
    assert(mix.yieldDuplicate(11,0) && mix.yieldDuplicate(0,0));
    assert(!mix.yieldDuplicate(12,0) && !mix.yieldDuplicate(11,12));
    LoopMix single;
    single.voice(1,0x10007AE,fan);
    single.voice(2,0x10009BD,fan);
    assert(!single.yieldDuplicate(0,0));
    single.voice(3,fan,fan);
    assert(!single.yieldDuplicate(0,3) && single.yieldDuplicate(0,0));
    const Transform flat={{0,0,-1,2480,0,1,0,112,1,0,0,1776}};
    const Transform tilt={{1,0,0,2480,0,0,-1,-469,0,1,0,-213}};
    const Transform expected={{0,0,-1,2480,-1,0,0,-469,0,1,0,-213}};
    const Transform curved=curveModel(flat,tilt);
    const Transform level={{1,0,0,2480,0,1,0,112,0,0,1,1776}};
    const Transform unchanged=curveModel(flat,level);
    for(int i=0;i<12;++i) {
        assert(curved.m[i]==expected.m[i]);
        assert(unchanged.m[i]==flat.m[i]);
    }
    float detached[]={0,0,7};
    detachedRecord(detached,0.f);
    const auto depth=detached[1];
    assert(detached[0]==-240 && std::abs(depth-221.1659f)<.0001f && detached[2]==7);
    detachedRecord(detached);
    assert(detached[1]+50.f==depth);
    const float listener[]={1000,112,975};
    float source[]={1064,112,944},relative[]={0,0,7};
    furnitureListener(relative,source,listener);
    assert(relative[0]==64 && std::abs(relative[1]+50-28.458771)<0.00005 && relative[2]==7);
    source[1]+=24;
    furnitureListener(relative,source,listener,20.f);
    const float initial=relative[1]+20.f;
    furnitureListener(relative,source,listener);
    assert(std::abs(initial-48.119156)<.00002 && std::abs(initial-(relative[1]+50))<.00001);
    source[1]-=24;
    source[0]=936;
    source[2]=1038;
    furnitureListener(relative,source,listener);
    assert(relative[0]==-64 && std::abs((relative[1]+50)*1.7+25.453339)<0.00005);
    source[2]=912;
    furnitureListener(relative,source,listener);
    assert(std::abs(relative[1]+50-46.811829)<0.00005);
    source[0]=NAN;
    furnitureListener(relative,source,listener);
    assert(relative[0]==-64);
    Transform joint=tilt;
    int x=0,z=0;
    joint.m[3]-=64;
    joint.m[7]-=32;
    assert(projectileTile(joint,tilt,1776,x,z) && x==75 && z==56);
    assert(!projectileTile(joint,Transform{},1776,x,z));
    joint.m[3]=NAN;
    assert(!projectileTile(joint,tilt,1776,x,z));
    CurveCache cache{};
    CurveView view{5,1,2,3,4,5,6};
    Transform frame{};
    unsigned builds=0;
    auto build=[&](Transform& out) { ++builds; out=tilt; };
    float pivot[]={2480,112,1776};
    assert(!cache.resolve(frame,pivot,view,build));
    pivot[0]+=32;
    assert(cache.resolve(frame,pivot,view,build) && builds==1);
    for (int i=0;i<12;++i) assert(frame.m[i]==(i==3?pivot[0]:tilt.m[i]));
    pivot[1]+=0.125f;
    assert(!cache.resolve(frame,pivot,view,build));
    pivot[2]+=0.125f;
    assert(!cache.resolve(frame,pivot,view,build));
    pivot[2]+=512;
    assert(!cache.resolve(frame,pivot,view,build));
    pivot[2]-=512;
    assert(!cache.resolve(frame,pivot,view,build));
    float* inputs[]={&view.cameraZ,&view.radius,&view.scale,&view.slope,
                     &view.offset,&view.falloff,&view.depth};
    for (auto f:inputs) {
        *f+=0.125f;
        assert(!cache.resolve(frame,pivot,view,build));
        assert(cache.resolve(frame,pivot,view,build));
    }
    cache.valid=0;
    assert(!cache.resolve(frame,pivot,view,build));
    pivot[2]=NAN;
    assert(!cache.resolve(frame,pivot,view,build));
    assert(fixed(-469)==-46900 && fixed(NAN)==-2147483647);
}
