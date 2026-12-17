#include "render.hpp"
#include <cassert>
#include <cmath>
using namespace outdoor;
int main() {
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
